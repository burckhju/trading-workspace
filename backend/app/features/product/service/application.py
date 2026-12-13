"""FT-004 warrant reference-data application service."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError
from sqlalchemy.sql.elements import ColumnElement

from app.features.market.contracts import is_canonical_isin, underlying_reference_eligibility
from app.features.market.domain.enums import (
    ActorType,
    AggregateType,
    ChangeType,
    DataOrigin,
)
from app.features.market.domain.normalization import normalize_isin, normalize_wkn
from app.features.market.persistence.models import (
    AuditEventModel,
    CurrencyModel,
    IssuerModel,
    ListingModel,
    TradingVenueModel,
    UnderlyingModel,
)
from app.features.market_data.domain.enums import MappingStatus
from app.features.market_data.persistence.models import WarrantProviderMappingModel
from app.features.product.domain.models import (
    OptionDirection,
    ProductFamily,
    WarrantLifecycle,
    normalize_strike_currency,
)
from app.features.product.persistence.identity_reader import read_identities
from app.features.product.persistence.models import (
    GettexSetupRequestModel,
    WarrantListingModel,
    WarrantModel,
    WarrantTermsVersionModel,
)
from app.features.product.service.errors import (
    DuplicateWarrantIsin,
    DuplicateWarrantListing,
    DuplicateWarrantWkn,
    InactiveWarrantReference,
    WarrantConcurrentModification,
    WarrantNotFound,
    WarrantServiceError,
)
from app.features.product.service.identities import WarrantIdentity


@dataclass(frozen=True, slots=True)
class InitialWarrantListing:
    """Explicit product quotation, never inferred from the underlying or strike."""

    trading_venue_id: UUID
    quotation_currency_code: str
    symbol: str | None = None


class WarrantService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def read_identities(
        self, *, workspace_id: UUID, warrant_ids: Collection[UUID]
    ) -> dict[UUID, WarrantIdentity]:
        """Return current labels for exact IDs in one batch, without resolving similar names."""
        return await read_identities(
            self._session, workspace_id=workspace_id, warrant_ids=warrant_ids
        )

    async def list(self, workspace_id: UUID) -> list[WarrantModel]:
        rows = await self._session.scalars(
            select(WarrantModel)
            .where(WarrantModel.workspace_id == workspace_id)
            .order_by(WarrantModel.display_name)
        )
        return list(rows)

    async def get(self, workspace_id: UUID, warrant_id: UUID) -> WarrantModel:
        model = await self._session.scalar(
            select(WarrantModel).where(
                WarrantModel.workspace_id == workspace_id, WarrantModel.id == warrant_id
            )
        )
        if model is None:
            raise WarrantNotFound("Warrant does not exist")
        return model

    async def create(
        self,
        workspace_id: UUID,
        *,
        issuer_id: UUID,
        underlying_id: UUID,
        display_name: str,
        isin: str | None,
        wkn: str | None,
        option_direction: OptionDirection,
        strike: Decimal,
        maturity_date: date,
        ratio: Decimal,
        strike_currency_code: str | None = None,
        initial_listing: InitialWarrantListing | None = None,
        commit: bool = True,
    ) -> WarrantModel:
        normalized_name = display_name.strip()
        if not normalized_name:
            raise WarrantServiceError("display_name must not be blank", field="display_name")
        await self._require_references(workspace_id, issuer_id, underlying_id)
        strike_currency = await self._require_strike_currency(strike_currency_code)
        normalized_isin, normalized_wkn = _up(isin), _up(wkn)
        await self._require_unique_identifiers(workspace_id, normalized_isin, normalized_wkn)
        now = datetime.now(UTC)
        model = WarrantModel(
            id=uuid4(),
            workspace_id=workspace_id,
            issuer_id=issuer_id,
            underlying_id=underlying_id,
            product_family=ProductFamily.WARRANT,
            display_name=normalized_name,
            isin=normalized_isin,
            wkn=normalized_wkn,
            lifecycle_status=WarrantLifecycle.ACTIVE,
            version=1,
            created_at=now,
            updated_at=now,
        )
        terms = WarrantTermsVersionModel(
            id=uuid4(),
            warrant_id=model.id,
            version_no=1,
            effective_from=now,
            effective_to=None,
            option_direction=option_direction,
            strike=strike,
            strike_currency_code=strike_currency,
            maturity_date=maturity_date,
            ratio=ratio,
            created_at=now,
        )
        self._validate_terms(strike, ratio)
        # Validate all references before staging anything. The existing commit/rollback
        # boundary persists the identity, terms and optional listing atomically.
        listing = (
            await self.prepare_listing(
                workspace_id,
                model.id,
                underlying_id=underlying_id,
                trading_venue_id=initial_listing.trading_venue_id,
                symbol=initial_listing.symbol,
                quotation_currency_code=initial_listing.quotation_currency_code,
            )
            if initial_listing is not None
            else None
        )
        self._session.add_all([model, terms] if listing is None else [model, terms, listing])
        request_setup = normalized_isin is not None and is_canonical_isin(normalized_isin)
        if request_setup:
            self._session.add(GettexSetupRequestModel(warrant_id=model.id, isin=normalized_isin))
        if commit:
            await self._commit(new_warrant=model if listing is not None or request_setup else None)
        else:
            # The proposal owner commits identity, provenance and receipt together.
            await self._session.flush([model])
            await self._session.flush()
        return model

    async def change_status(
        self, workspace_id: UUID, warrant_id: UUID, expected_version: int, status: WarrantLifecycle
    ) -> WarrantModel:
        model = await self.get(workspace_id, warrant_id)
        if model.version != expected_version:
            raise WarrantConcurrentModification(
                f"Expected version {expected_version}, found {model.version}"
            )
        if model.lifecycle_status is status:
            return model
        model.lifecycle_status = status
        model.version += 1
        model.updated_at = datetime.now(UTC)
        await self._commit()
        return model

    async def correct_identifiers(
        self,
        workspace_id: UUID,
        warrant_id: UUID,
        *,
        expected_version: int,
        isin: str,
        wkn: str | None,
        evidence: str,
    ) -> WarrantModel:
        """Correct reference data without recreating the held product or its history."""
        model = await self.get(workspace_id, warrant_id)
        if model.version != expected_version:
            raise WarrantConcurrentModification(
                "Warrant changed; reload before correcting identifiers"
            )
        normalized_isin, normalized_wkn = normalize_isin(isin), normalize_wkn(wkn)
        if normalized_isin is None or not evidence.strip():
            raise WarrantServiceError("Verified ISIN and correction evidence are required")
        if (model.isin, model.wkn) == (normalized_isin, normalized_wkn):
            return model
        await self._require_unique_identifiers(
            workspace_id,
            normalized_isin if normalized_isin != model.isin else None,
            normalized_wkn if normalized_wkn != model.wkn else None,
        )
        now = datetime.now(UTC)
        before = {"isin": model.isin, "wkn": model.wkn}
        mappings = await self._session.scalars(
            select(WarrantProviderMappingModel)
            .join(
                WarrantListingModel,
                WarrantListingModel.id == WarrantProviderMappingModel.warrant_listing_id,
            )
            .where(
                WarrantListingModel.warrant_id == warrant_id,
                WarrantListingModel.workspace_id == workspace_id,
                WarrantProviderMappingModel.workspace_id == workspace_id,
                WarrantProviderMappingModel.status == MappingStatus.ACTIVE,
            )
        )
        for mapping in mappings:
            mapping.status = MappingStatus.INVALID
            mapping.validated_at = None
            mapping.validation_message = "WARRANT_IDENTIFIERS_CORRECTED_REVALIDATION_REQUIRED"
            mapping.version += 1
            mapping.updated_at = now
        self._session.add(
            AuditEventModel(
                id=uuid4(),
                workspace_id=workspace_id,
                aggregate_type=AggregateType.WARRANT,
                aggregate_id=model.id,
                occurred_at=now,
                actor_type=ActorType.SYSTEM_USER,
                actor_id=None,
                actor_display_name="Workspace user",
                data_origin=DataOrigin.MANUAL,
                change_type=ChangeType.UPDATED,
                version_before=model.version,
                version_after=model.version + 1,
                field_changes={
                    "isin": {"old": before["isin"], "new": normalized_isin},
                    "wkn": {"old": before["wkn"], "new": normalized_wkn},
                    "correction_evidence": {"old": None, "new": evidence.strip()},
                },
            )
        )
        if model.isin != normalized_isin and is_canonical_isin(normalized_isin):
            await self._session.merge(
                GettexSetupRequestModel(warrant_id=model.id, isin=normalized_isin)
            )
        model.isin, model.wkn = normalized_isin, normalized_wkn
        model.version += 1
        model.updated_at = now
        await self._commit()
        return model

    async def current_terms(self, workspace_id: UUID, warrant_id: UUID) -> WarrantTermsVersionModel:
        await self.get(workspace_id, warrant_id)
        terms = await self._session.scalar(
            select(WarrantTermsVersionModel).where(
                WarrantTermsVersionModel.warrant_id == warrant_id,
                WarrantTermsVersionModel.effective_to.is_(None),
            )
        )
        if terms is None:
            raise WarrantServiceError("Warrant has no current terms")
        return terms

    async def terms_history(
        self, workspace_id: UUID, warrant_id: UUID
    ) -> Sequence[WarrantTermsVersionModel]:
        await self.get(workspace_id, warrant_id)
        rows = await self._session.scalars(
            select(WarrantTermsVersionModel)
            .where(WarrantTermsVersionModel.warrant_id == warrant_id)
            .order_by(WarrantTermsVersionModel.version_no)
        )
        return list(rows)

    async def add_terms_version(
        self,
        workspace_id: UUID,
        warrant_id: UUID,
        *,
        expected_version: int,
        option_direction: OptionDirection,
        strike: Decimal,
        maturity_date: date,
        ratio: Decimal,
        strike_currency_code: str | None = None,
        commit: bool = True,
    ) -> WarrantTermsVersionModel:
        self._validate_terms(strike, ratio)
        model = await self.get(workspace_id, warrant_id)
        if model.version != expected_version:
            raise WarrantConcurrentModification(
                f"Expected version {expected_version}, found {model.version}",
                field="expected_version",
            )
        strike_currency = await self._require_strike_currency(strike_currency_code)
        now = datetime.now(UTC)
        current = await self.current_terms(workspace_id, warrant_id)
        current.effective_to = now
        await self._session.flush([current])
        next_no = (
            int(
                (
                    await self._session.scalar(
                        select(func.max(WarrantTermsVersionModel.version_no)).where(
                            WarrantTermsVersionModel.warrant_id == warrant_id
                        )
                    )
                )
                or 0
            )
            + 1
        )
        terms = WarrantTermsVersionModel(
            id=uuid4(),
            warrant_id=warrant_id,
            version_no=next_no,
            effective_from=now,
            effective_to=None,
            option_direction=option_direction,
            strike=strike,
            strike_currency_code=strike_currency,
            maturity_date=maturity_date,
            ratio=ratio,
            created_at=now,
        )
        model.version += 1
        model.updated_at = now
        self._session.add(terms)
        if commit:
            await self._commit()
        else:
            await self._session.flush()
        return terms

    async def apply_reviewed_labels(
        self,
        workspace_id: UUID,
        warrant_id: UUID,
        *,
        expected_version: int,
        display_name: str,
        wkn: str | None,
    ) -> WarrantModel:
        """Stage explicitly reviewed labels; identity roles and mappings stay bound."""
        model = await self.get(workspace_id, warrant_id)
        if model.version != expected_version:
            raise WarrantConcurrentModification("Warrant changed during proposal confirmation")
        name = display_name.strip()
        if not name or len(name) > 200:
            raise WarrantServiceError("display_name is invalid", field="display_name")
        normalized_wkn = normalize_wkn(wkn)
        if normalized_wkn != model.wkn:
            await self._require_unique_identifiers(workspace_id, None, normalized_wkn)
        if (name, normalized_wkn) != (model.display_name, model.wkn):
            model.display_name = name
            model.wkn = normalized_wkn
            model.version += 1
            model.updated_at = datetime.now(UTC)
            await self._session.flush()
        return model

    async def add_listing(
        self,
        workspace_id: UUID,
        warrant_id: UUID,
        *,
        trading_venue_id: UUID,
        symbol: str | None,
        quotation_currency_code: str,
    ) -> WarrantListingModel:
        warrant = await self.get(workspace_id, warrant_id)
        listing = await self.prepare_listing(
            workspace_id,
            warrant_id,
            underlying_id=warrant.underlying_id,
            trading_venue_id=trading_venue_id,
            symbol=symbol,
            quotation_currency_code=quotation_currency_code,
        )
        self._session.add(listing)
        await self._commit()
        return listing

    async def prepare_listing(
        self,
        workspace_id: UUID,
        warrant_id: UUID,
        *,
        underlying_id: UUID,
        trading_venue_id: UUID,
        symbol: str | None,
        quotation_currency_code: str,
    ) -> WarrantListingModel:
        """One validation path for creation and later additional listings; no writes."""
        if symbol is not None and not symbol.strip():
            raise WarrantServiceError("symbol must not be blank", field="symbol")
        normalized_symbol = _up(symbol)
        normalized_currency = quotation_currency_code.strip().upper()
        venue = await self._session.get(TradingVenueModel, trading_venue_id)
        if venue is None:
            raise WarrantServiceError("Trading venue does not exist", field="trading_venue_id")
        if not venue.is_active:
            raise InactiveWarrantReference("Trading venue is inactive", field="trading_venue_id")
        currency = await self._session.get(CurrencyModel, normalized_currency)
        if currency is None:
            raise WarrantServiceError(
                "Quotation currency does not exist", field="quotation_currency_code"
            )
        if not currency.is_active:
            raise InactiveWarrantReference(
                "Quotation currency is inactive", field="quotation_currency_code"
            )
        duplicate_filter: list[ColumnElement[bool]]
        if normalized_symbol is not None:
            underlying_listing = await self._session.scalar(
                select(ListingModel.id).where(
                    ListingModel.workspace_id == workspace_id,
                    ListingModel.underlying_id == underlying_id,
                    ListingModel.trading_venue_id == trading_venue_id,
                    ListingModel.ticker == normalized_symbol,
                )
            )
            if underlying_listing is not None:
                raise WarrantServiceError(
                    "Warrant listing must not reuse the underlying venue and symbol",
                    field="symbol",
                )
            duplicate_filter = [
                WarrantListingModel.workspace_id == workspace_id,
                WarrantListingModel.trading_venue_id == trading_venue_id,
                WarrantListingModel.symbol == normalized_symbol,
            ]
        else:
            duplicate_filter = [
                WarrantListingModel.workspace_id == workspace_id,
                WarrantListingModel.warrant_id == warrant_id,
                WarrantListingModel.trading_venue_id == trading_venue_id,
                WarrantListingModel.symbol.is_(None),
            ]
        duplicate = await self._session.scalar(
            select(WarrantListingModel.id).where(*duplicate_filter)
        )
        if duplicate is not None:
            field = "symbol" if normalized_symbol is not None else "trading_venue_id"
            raise DuplicateWarrantListing(
                "A warrant listing with this identity already exists", field=field
            )
        now = datetime.now(UTC)
        listing = WarrantListingModel(
            id=uuid4(),
            workspace_id=workspace_id,
            warrant_id=warrant_id,
            trading_venue_id=trading_venue_id,
            symbol=normalized_symbol,
            quotation_currency_code=normalized_currency,
            lifecycle_status=WarrantLifecycle.ACTIVE,
            version=1,
            created_at=now,
            updated_at=now,
        )
        return listing

    async def deactivate_listing(
        self,
        workspace_id: UUID,
        warrant_id: UUID,
        listing_id: UUID,
        *,
        expected_version: int,
    ) -> WarrantListingModel:
        await self.get(workspace_id, warrant_id)
        listing = await self._session.scalar(
            select(WarrantListingModel).where(
                WarrantListingModel.id == listing_id,
                WarrantListingModel.workspace_id == workspace_id,
                WarrantListingModel.warrant_id == warrant_id,
            )
        )
        if listing is None:
            raise WarrantServiceError("Warrant listing does not exist", field="listing_id")
        if listing.version != expected_version:
            raise WarrantConcurrentModification(
                f"Expected listing version {expected_version}, found {listing.version}",
                field="expected_version",
            )
        if listing.lifecycle_status is WarrantLifecycle.INACTIVE:
            return listing
        listing.lifecycle_status = WarrantLifecycle.INACTIVE
        listing.version += 1
        listing.updated_at = datetime.now(UTC)
        await self._commit()
        return listing

    async def listings(self, workspace_id: UUID, warrant_id: UUID) -> Sequence[WarrantListingModel]:
        await self.get(workspace_id, warrant_id)
        rows = await self._session.scalars(
            select(WarrantListingModel)
            .where(
                WarrantListingModel.workspace_id == workspace_id,
                WarrantListingModel.warrant_id == warrant_id,
            )
            .order_by(WarrantListingModel.symbol.asc().nulls_last())
        )
        return list(rows)

    async def _require_references(
        self, workspace_id: UUID, issuer_id: UUID, underlying_id: UUID
    ) -> None:
        issuer = await self._session.get(IssuerModel, issuer_id)
        if issuer is None:
            raise WarrantServiceError("Issuer does not exist", field="issuer_id")
        if not issuer.is_active:
            raise InactiveWarrantReference("Issuer is inactive", field="issuer_id")
        underlying = await self._session.scalar(
            select(UnderlyingModel).where(
                UnderlyingModel.id == underlying_id, UnderlyingModel.workspace_id == workspace_id
            )
        )
        if underlying is None:
            raise WarrantServiceError(
                "Underlying does not exist in workspace", field="underlying_id"
            )
        eligibility = underlying_reference_eligibility(underlying.lifecycle_status)
        if not eligibility.eligible:
            raise InactiveWarrantReference(
                f"{eligibility.reason} {eligibility.next_step}", field="underlying_id"
            )

    async def _require_strike_currency(self, value: str | None) -> str | None:
        try:
            code = normalize_strike_currency(value)
        except ValueError as error:
            raise WarrantServiceError(str(error), field="strike_currency_code") from error
        if code is None:
            return None
        currency = await self._session.get(CurrencyModel, code)
        if currency is None:
            raise WarrantServiceError(
                "Strike currency does not exist", field="strike_currency_code"
            )
        if not currency.is_active:
            raise InactiveWarrantReference(
                "Strike currency is inactive", field="strike_currency_code"
            )
        return code

    async def _require_unique_identifiers(
        self, workspace_id: UUID, isin: str | None, wkn: str | None
    ) -> None:
        if (
            isin is not None
            and await self._session.scalar(
                select(WarrantModel.id).where(
                    WarrantModel.workspace_id == workspace_id, WarrantModel.isin == isin
                )
            )
            is not None
        ):
            raise DuplicateWarrantIsin("A warrant with this ISIN already exists", field="isin")
        if (
            wkn is not None
            and await self._session.scalar(
                select(WarrantModel.id).where(
                    WarrantModel.workspace_id == workspace_id, WarrantModel.wkn == wkn
                )
            )
            is not None
        ):
            raise DuplicateWarrantWkn("A warrant with this WKN already exists", field="wkn")

    @staticmethod
    def _validate_terms(strike: Decimal, ratio: Decimal) -> None:
        if strike < 0:
            raise WarrantServiceError("strike must be non-negative")
        if ratio <= 0:
            raise WarrantServiceError("ratio must be greater than zero")

    async def _commit(self, *, new_warrant: WarrantModel | None = None) -> None:
        try:
            if new_warrant is not None:
                # These owner models intentionally have no ORM relationship. Flush the
                # parent first so listing FKs are valid, without committing it separately.
                await self._session.flush([new_warrant])
            await self._session.commit()
        except StaleDataError as error:
            await self._session.rollback()
            raise WarrantConcurrentModification(
                "Warrant was changed concurrently; reload and retry", field="expected_version"
            ) from error
        except IntegrityError as error:
            await self._session.rollback()
            message = str(error.orig)
            if "uq_warrants_workspace_isin" in message:
                raise DuplicateWarrantIsin(
                    "A warrant with this ISIN already exists", field="isin"
                ) from error
            if "uq_warrants_workspace_wkn" in message:
                raise DuplicateWarrantWkn(
                    "A warrant with this WKN already exists", field="wkn"
                ) from error
            if (
                "uq_warrant_listings_workspace_venue_symbol" in message
                or "uq_warrant_listings_symbol_less_warrant_venue" in message
            ):
                raise DuplicateWarrantListing(
                    "A warrant listing identity already exists"
                ) from error
            if (
                "uq_warrant_terms_versions_open" in message
                or "uq_warrant_terms_versions_warrant_version" in message
            ):
                raise WarrantConcurrentModification(
                    "Warrant terms were changed concurrently; reload and retry",
                    field="expected_version",
                ) from error
            raise WarrantServiceError("Warrant data violates a persistence constraint") from error
        except Exception:
            await self._session.rollback()
            raise


def _up(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip().upper()
    return value or None
