"""One exact-ISIN preview and atomic, replayable product confirmation."""

import base64
import hashlib
import json
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Protocol, TypedDict
from uuid import UUID, uuid4

from pydantic import TypeAdapter
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ApplicationError
from app.features.learning.application.product_onboarding import (
    ImportedProductIdentity,
    ProductImportIdentityError,
    ProductOnboardingImportReader,
    ProductOnboardingImportService,
)
from app.features.market.contracts import is_canonical_isin
from app.features.market.service.product_references import (
    ProductReferenceReader,
    ProductReferences,
)
from app.features.product.domain.models import OptionDirection
from app.features.product.domain.onboarding import (
    OnboardingCheck,
    OnboardingDocument,
    OnboardingEvidence,
    OnboardingFact,
    OnboardingPreview,
    OnboardingReadiness,
    OnboardingResult,
    OnboardingSource,
)
from app.features.product.persistence.models import WarrantModel
from app.features.product.persistence.onboarding import WarrantOnboardingProposalModel
from app.features.product.persistence.review_evidence import ProductReviewDocumentModel
from app.features.product.service.application import WarrantService
from app.features.product.service.errors import DuplicateWarrantIsin
from app.features.product.service.onboarding_fields import build_fields
from app.features.product.service.onboarding_listings import listing_additions
from app.features.product.service.onboarding_messages import explain_issue
from app.features.product.service.review_evidence import record_original_kid
from app.providers.product_review_documents import kid_source_matches

EVIDENCE = TypeAdapter(OnboardingEvidence)
PREVIEW = TypeAdapter(OnboardingPreview)
SOURCE = TypeAdapter(OnboardingSource)
REFERENCES = TypeAdapter(ProductReferences)


class ReviewedTerms(TypedDict):
    option_direction: OptionDirection
    strike: Decimal
    ratio: Decimal
    maturity_date: date
    strike_currency_code: str | None


class EvidenceCollector(Protocol):
    async def collect(
        self, workspace_id: UUID, isin: str, *, acquire: bool = True
    ) -> OnboardingEvidence: ...


def _error(code: str, message: str, status: int = 409) -> ApplicationError:
    return ApplicationError(code=code, message=message, status_code=status)


def _unverified_wkn() -> ApplicationError:
    return _error(
        "WARRANT_WKN_UNVERIFIED",
        "Diese WKN lässt sich keinem Optionsschein eindeutig zuordnen. "
        "Bitte die ISIN vom Beleg verwenden.",
        422,
    )


def _hash(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()


def _store_evidence(evidence: OnboardingEvidence) -> dict[str, Any]:
    payload: dict[str, Any] = EVIDENCE.dump_python(replace(evidence, documents=()), mode="json")
    payload["documents"] = [
        {
            "source": SOURCE.dump_python(document.source, mode="json"),
            "content": base64.b64encode(document.content).decode("ascii"),
        }
        for document in evidence.documents
    ]
    return payload


def _load_evidence(payload: dict[str, Any]) -> OnboardingEvidence:
    documents = tuple(
        OnboardingDocument(
            SOURCE.validate_python(item["source"]), base64.b64decode(item["content"], validate=True)
        )
        for item in payload.get("documents", [])
    )
    return replace(EVIDENCE.validate_python({**payload, "documents": []}), documents=documents)


def _default_readiness() -> OnboardingReadiness:
    return OnboardingReadiness(
        OnboardingCheck(
            "OPEN",
            "Noch kein bestätigter Kursweg; die Stammdatenanlage ist unabhängig davon möglich.",
        ),
        OnboardingCheck("OPEN", "Kein geeigneter aktueller Geldkurs belegt."),
        OnboardingCheck(
            "OPEN",
            "Einstandsvergleich benötigt eine tatsächliche Kaufbuchung und die jeweils "
            "erforderlichen Kurs-, Währungs- und Einheitenbelege.",
        ),
    )


class WarrantOnboardingService:
    def __init__(
        self,
        session: AsyncSession,
        sources: EvidenceCollector,
        *,
        references: ProductReferenceReader | None = None,
        imports: ProductOnboardingImportReader | None = None,
        import_writer: ProductOnboardingImportService | None = None,
        source_policy: str = "existing-allowed-sources-v1",
    ) -> None:
        self._session = session
        self._sources = sources
        self._references = references or ProductReferenceReader(session)
        self._imports = imports or ProductOnboardingImportReader(session)
        self._import_writer = import_writer or ProductOnboardingImportService(session)
        self._products = WarrantService(session)
        self._source_policy = source_policy

    async def prepare(
        self,
        workspace_id: UUID,
        *,
        isin: str | None = None,
        wkn: str | None = None,
        import_row_id: UUID | None = None,
    ) -> OnboardingPreview:
        if wkn is not None:
            wkn = wkn.strip().upper()
            if (
                isin is not None
                or import_row_id is not None
                or len(wkn) != 6
                or not wkn.isascii()
                or not wkn.isalnum()
            ):
                raise _error(
                    "WARRANT_WKN_INVALID",
                    "Bitte entweder die sechsstellige WKN oder die ISIN eingeben.",
                    422,
                )
            known = await self._session.scalar(
                select(WarrantModel).where(
                    WarrantModel.workspace_id == workspace_id, WarrantModel.wkn == wkn
                )
            )
            # DE000 + WKN + check digit is only a search key. It is never evidence.
            if known is not None:
                isin = known.isin
                if not is_canonical_isin(isin):
                    raise _unverified_wkn()
            else:
                isin = next(
                    candidate
                    for digit in range(10)
                    if is_canonical_isin(candidate := f"DE000{wkn}{digit}")
                )
        imported = await self._import(workspace_id, import_row_id, isin)
        identifier = imported.isin if imported else (isin or "").strip().upper()
        if not is_canonical_isin(identifier):
            raise _error(
                "WARRANT_ISIN_INVALID", "Bitte eine gültige, genaue Produkt-ISIN eingeben.", 422
            )
        evidence = await self._sources.collect(workspace_id, identifier)
        if wkn is not None:
            evidence = replace(evidence, requested_wkn=wkn)
        now = datetime.now(UTC)
        row = WarrantOnboardingProposalModel(
            id=uuid4(),
            workspace_id=workspace_id,
            isin=identifier,
            import_row_id=import_row_id,
            evidence=_store_evidence(evidence),
            decisions={},
            basis={},
            preview={},
            fingerprint="",
            created_at=now,
            updated_at=now,
            confirmed_at=None,
            product_id=None,
        )
        preview = await self._rebuild(row, imported=imported)
        self._session.add(row)
        await self._session.commit()
        return preview

    async def get(self, workspace_id: UUID, proposal_id: UUID) -> OnboardingPreview:
        row = await self._require(workspace_id, proposal_id)
        return PREVIEW.validate_python(row.preview)

    async def review(
        self,
        workspace_id: UUID,
        proposal_id: UUID,
        *,
        expected_fingerprint: str,
        decisions: dict[str, str],
    ) -> OnboardingPreview:
        row = await self._require(workspace_id, proposal_id, lock=True)
        if row.confirmed_at is not None:
            return PREVIEW.validate_python(row.preview)
        if row.fingerprint != expected_fingerprint:
            return PREVIEW.validate_python(row.preview)
        imported = await self._import(workspace_id, row.import_row_id, row.isin)
        basis, _ = await self._basis(row, imported)
        if basis != row.basis:
            # Reconsider stale choices against newly visible evidence; never save silently.
            preview = await self._refresh(row, imported)
        else:
            previous = row.decisions
            row.decisions = {**previous, **decisions}
            try:
                preview = await self._rebuild(row, imported=imported)
            except Exception:
                row.decisions = previous
                await self._session.rollback()
                raise
        await self._session.commit()
        return preview

    async def confirm(
        self, workspace_id: UUID, proposal_id: UUID, *, expected_fingerprint: str
    ) -> OnboardingResult:
        initial = await self._require(workspace_id, proposal_id)
        await self._lock_identity(workspace_id, initial.isin)
        # Refresh after waiting for another process; an earlier identity-map value is stale.
        row = await self._require(workspace_id, proposal_id, lock=True)
        if row.product_id is not None:
            product = await self._products.get(workspace_id, row.product_id)
            return OnboardingResult("CONFIRMED", product.id, product.underlying_id, replayed=True)
        if row.fingerprint != expected_fingerprint:
            return OnboardingResult("REFRESHED", proposal=PREVIEW.validate_python(row.preview))
        try:
            imported = await self._import(workspace_id, row.import_row_id, row.isin, lock=True)
        except ApplicationError as error:
            return await self._import_problem(row, error)
        await self._lock_references(row)
        basis, _ = await self._basis(row, imported, lock=True)
        if basis != row.basis:
            refreshed = await self._refresh(row, imported)
            await self._session.commit()
            return OnboardingResult("REFRESHED", proposal=refreshed)
        preview = PREVIEW.validate_python(row.preview)
        if not preview.can_confirm:
            raise _error(
                "WARRANT_PROPOSAL_INCOMPLETE",
                "Bitte die offenen Pflichtangaben und Entscheidungen gemeinsam prüfen.",
            )
        values = {field.key: field.proposed_value for field in preview.fields}
        try:
            product = await self._apply(row, values, preview)
            await self._save_documents(row, product)
            if imported is not None:
                await self._import_writer.attach_confirmed(
                    workspace_id, imported, product.id, product.underlying_id
                )
            row.product_id = product.id
            row.confirmed_at = datetime.now(UTC)
            row.updated_at = row.confirmed_at
            await self._session.commit()
        except (IntegrityError, DuplicateWarrantIsin) as error:
            # A legacy/manual create can race without taking the proposal lock.
            # The unique ISIN remains authoritative; all proposal writes roll back.
            await self._session.rollback()
            if isinstance(error, IntegrityError) and not any(
                constraint in str(error.orig)
                for constraint in (
                    "uq_warrants_workspace_isin",
                    "warrants.workspace_id, warrants.isin",
                )
            ):
                raise
            row = await self._require(workspace_id, proposal_id, lock=True)
            imported = await self._import(workspace_id, row.import_row_id, row.isin, lock=True)
            refreshed = await self._refresh(row, imported)
            await self._session.commit()
            return OnboardingResult("REFRESHED", proposal=refreshed)
        except ProductImportIdentityError as error:
            await self._session.rollback()
            row = await self._require(workspace_id, proposal_id, lock=True)
            return await self._import_problem(row, _error(error.code, str(error)))
        except Exception:
            await self._session.rollback()
            raise
        return OnboardingResult("CONFIRMED", product.id, product.underlying_id)

    async def _import(
        self, workspace_id: UUID, row_id: UUID | None, isin: str | None, *, lock: bool = False
    ) -> ImportedProductIdentity | None:
        if row_id is None:
            return None
        try:
            return await self._imports.read(workspace_id, row_id, isin, lock=lock)
        except ProductImportIdentityError as error:
            raise _error(error.code, str(error), 422) from error

    async def _import_problem(
        self, row: WarrantOnboardingProposalModel, error: ApplicationError
    ) -> OnboardingResult:
        previous = PREVIEW.validate_python(row.preview)
        preview = replace(
            previous,
            can_confirm=False,
            fingerprint=_hash(
                {
                    "proposal_id": row.id,
                    "basis": row.basis,
                    "evidence": row.evidence,
                    "decisions": row.decisions,
                    "import_problem": error.code,
                }
            ),
            open_evidence=tuple(dict.fromkeys((*previous.open_evidence, error.message))),
        )
        row.preview = PREVIEW.dump_python(preview, mode="json")
        row.fingerprint = preview.fingerprint
        await self._session.commit()
        return OnboardingResult("REFRESHED", proposal=preview)

    async def _require(
        self, workspace_id: UUID, proposal_id: UUID, *, lock: bool = False
    ) -> WarrantOnboardingProposalModel:
        query = select(WarrantOnboardingProposalModel).where(
            WarrantOnboardingProposalModel.workspace_id == workspace_id,
            WarrantOnboardingProposalModel.id == proposal_id,
        )
        if lock:
            query = query.with_for_update().execution_options(populate_existing=True)
        row = await self._session.scalar(query)
        if row is None:
            raise _error(
                "WARRANT_PROPOSAL_NOT_FOUND", "Der Produktvorschlag ist nicht vorhanden.", 404
            )
        return row

    async def _lock_identity(self, workspace_id: UUID, isin: str) -> None:
        if self._session.get_bind().dialect.name == "postgresql":
            key = int.from_bytes(
                hashlib.sha256(f"{workspace_id}:{isin}".encode()).digest()[:8], "big", signed=True
            )
            await self._session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": key})

    async def _lock_references(self, row: WarrantOnboardingProposalModel) -> None:
        preview = PREVIEW.validate_python(row.preview)
        if not preview.can_confirm:
            return
        values = {field.key: field.proposed_value for field in preview.fields}
        issuer_id, underlying_id = values.get("issuer_id"), values.get("underlying_id")
        if issuer_id is None or underlying_id is None:
            return
        additions, _ = listing_additions(
            _load_evidence(row.evidence).listings,
            row.basis.get("listings", []),
            REFERENCES.validate_python(row.basis["references"]),
        )
        currencies = {item.quotation_currency_code for item in additions}
        if values.get("strike_currency_code"):
            currencies.add(str(values["strike_currency_code"]))
        await self._references.lock_selected(
            row.workspace_id,
            issuer_id=UUID(issuer_id),
            underlying_id=UUID(underlying_id),
            currency_codes=tuple(sorted(currencies)),
            venue_ids=tuple(sorted({item.trading_venue_id for item in additions})),
        )

    async def _refresh(
        self, row: WarrantOnboardingProposalModel, imported: ImportedProductIdentity | None
    ) -> OnboardingPreview:
        # Confirmation holds database locks. Only read retained evidence here;
        # active acquisition belongs to the explicit, unlocked prepare command.
        saved = _load_evidence(row.evidence)
        latest = await self._sources.collect(row.workspace_id, row.isin, acquire=False)
        replaced_sources = {fact.source.reference for fact in latest.facts} | {
            document.source.reference for document in latest.documents
        }
        documents = {
            document.source.reference: document
            for document in (*saved.documents, *latest.documents)
        }
        merged = OnboardingEvidence(
            facts=(
                *(fact for fact in saved.facts if fact.source.reference not in replaced_sources),
                *latest.facts,
            ),
            documents=tuple(documents.values()),
            listings=tuple(dict.fromkeys((*saved.listings, *latest.listings))),
            issues=tuple(dict.fromkeys((*saved.issues, *latest.issues))),
            readiness=latest.readiness or saved.readiness,
            requested_wkn=saved.requested_wkn,
        )
        row.evidence = _store_evidence(merged)
        previous = row.decisions
        row.decisions = {}
        await self._rebuild(row, imported=imported)
        retained: dict[str, str] = {}
        for key, value in previous.items():
            row.decisions = {**retained, key: value}
            try:
                await self._rebuild(row, imported=imported)
                retained[key] = value
            except ApplicationError as error:
                if error.code != "WARRANT_PROPOSAL_DECISION_INVALID":
                    raise
        row.decisions = retained
        return await self._rebuild(row, imported=imported)

    async def _basis(
        self,
        row: WarrantOnboardingProposalModel,
        imported: ImportedProductIdentity | None,
        *,
        lock: bool = False,
    ) -> tuple[dict[str, Any], ProductReferences]:
        query = select(WarrantModel)
        if lock:
            query = query.with_for_update()
        product = await self._session.scalar(
            query.where(
                WarrantModel.workspace_id == row.workspace_id, WarrantModel.isin == row.isin
            ).execution_options(populate_existing=True)
        )
        references = await self._references.read(row.workspace_id)
        current: dict[str, str | None] = {}
        basis: dict[str, Any] = {
            "product_id": str(product.id) if product else None,
            "current": current,
            "import": imported.source_fingerprint if imported else None,
            "references": REFERENCES.dump_python(references, mode="json"),
            "source_policy": self._source_policy,
        }
        if product is not None:
            terms = await self._products.current_terms(row.workspace_id, product.id)
            current.update(
                display_name=product.display_name,
                wkn=product.wkn,
                issuer_id=str(product.issuer_id),
                underlying_id=str(product.underlying_id),
                option_direction=terms.option_direction.value,
                strike=str(terms.strike),
                strike_currency_code=terms.strike_currency_code,
                ratio=str(terms.ratio),
                maturity_date=terms.maturity_date.isoformat(),
                underlying_isin=next(
                    (
                        item.isin
                        for item in references.underlyings
                        if item.id == str(product.underlying_id)
                    ),
                    None,
                ),
            )
            basis["product_version"] = product.version
            basis["lifecycle"] = product.lifecycle_status.value
            basis["terms_id"] = str(terms.id)
            basis["updated_at"] = product.updated_at.isoformat()
            basis["listings"] = [
                {
                    "id": str(item.id),
                    "version": item.version,
                    "venue": str(item.trading_venue_id),
                    "currency": item.quotation_currency_code,
                    "symbol": item.symbol,
                    "status": item.lifecycle_status.value,
                }
                for item in sorted(
                    await self._products.listings(row.workspace_id, product.id),
                    key=lambda item: str(item.id),
                )
            ]
            documents = await self._session.scalars(
                select(ProductReviewDocumentModel)
                .where(
                    ProductReviewDocumentModel.workspace_id == row.workspace_id,
                    ProductReviewDocumentModel.warrant_id == product.id,
                )
                .order_by(ProductReviewDocumentModel.id)
            )
            basis["documents"] = [
                {
                    "id": str(item.id),
                    "sha256": item.document_sha256,
                    "parser": item.parser_version,
                    "binding": item.binding,
                    "facts": item.facts,
                }
                for item in documents
            ]
            previous_review = await self._session.scalar(
                select(WarrantOnboardingProposalModel)
                .where(
                    WarrantOnboardingProposalModel.workspace_id == row.workspace_id,
                    WarrantOnboardingProposalModel.product_id == product.id,
                    WarrantOnboardingProposalModel.isin == row.isin,
                    WarrantOnboardingProposalModel.confirmed_at.is_not(None),
                )
                .order_by(
                    WarrantOnboardingProposalModel.confirmed_at.desc(),
                    WarrantOnboardingProposalModel.id,
                )
                .limit(1)
            )
            if previous_review is not None and previous_review.confirmed_at is not None:
                basis["reviewed_evidence_id"] = str(previous_review.id)
                basis["reviewed_evidence_at"] = previous_review.confirmed_at.isoformat()
                basis["reviewed_evidence_keys"] = []
                for field in PREVIEW.validate_python(previous_review.preview).fields:
                    if (
                        field.key not in current
                        and field.proposed_value is not None
                        and field.status != "CONFLICT"
                    ):
                        # Core values above come from their current owner. Optional
                        # accepted evidence can also be compared instead of showing
                        # the same unchanged findings again on every proposal.
                        current[field.key] = field.proposed_value
                        basis["reviewed_evidence_keys"].append(field.key)
        return basis, references

    async def _rebuild(
        self, row: WarrantOnboardingProposalModel, *, imported: ImportedProductIdentity | None
    ) -> OnboardingPreview:
        basis, references = await self._basis(row, imported)
        evidence = _load_evidence(row.evidence)
        facts = list(evidence.facts)
        if imported is not None:
            source = OnboardingSource(
                "IMPORT",
                imported.source_reference,
                "Bestehender Import",
                imported.observed_at,
                imported.source_sha256,
            )
            facts.append(OnboardingFact("isin", row.isin, source))
            if imported.wkn:
                facts.append(OnboardingFact("wkn", imported.wkn, source))
            if imported.underlying_id is not None:
                facts.append(OnboardingFact("underlying_id", str(imported.underlying_id), source))
        for fact in evidence.facts:
            if fact.key == "underlying_isin":
                for underlying in references.underlyings:
                    if underlying.isin == fact.value and underlying.active:
                        facts.append(OnboardingFact("underlying_id", underlying.id, fact.source))
        current = basis["current"]
        if requested := evidence.requested_wkn:
            printed = {fact.value for fact in evidence.facts if fact.key == "wkn"}
            # Check the retained, exact-ISIN original again on every proposal refresh.
            from_original = any(
                fact.key == "wkn"
                and fact.source.kind == "OFFICIAL_KID"
                and any(doc.source == fact.source for doc in evidence.documents)
                for fact in evidence.facts
            )
            if (
                current.get("wkn") not in (None, requested)
                or (printed and printed != {requested})
                or (current.get("wkn") is None and not from_original)
            ):
                raise _unverified_wkn()
        if basis["product_id"]:
            source = OnboardingSource(
                "MASTER_DATA",
                f"warrant:{basis['product_id']}/terms:{basis['terms_id']}",
                "Vorhandene Stammdaten",
                datetime.fromisoformat(basis["updated_at"]).replace(tzinfo=UTC),
            )
            facts.extend(
                OnboardingFact(key, value, source)
                for key, value in current.items()
                if value is not None and key not in basis.get("reviewed_evidence_keys", [])
            )
            if basis.get("reviewed_evidence_keys"):
                reviewed_source = OnboardingSource(
                    "CONFIRMED_PROPOSAL",
                    f"warrant-proposal:{basis['reviewed_evidence_id']}",
                    "Zuletzt bestätigter Produktvorschlag mit Originalbelegen",
                    datetime.fromisoformat(basis["reviewed_evidence_at"]).replace(tzinfo=UTC),
                )
                facts.extend(
                    OnboardingFact(key, str(current[key]), reviewed_source)
                    for key in basis["reviewed_evidence_keys"]
                    if not any(fact.key == key for fact in facts)
                )
        try:
            fields = build_fields(
                facts=tuple(facts),
                current=current,
                decisions=row.decisions,
                references=references,
                comparison_only_current=frozenset(basis.get("reviewed_evidence_keys", [])),
            )
            if imported is not None and imported.wkn:
                fields = tuple(
                    (
                        replace(
                            field,
                            required=True,
                            options=tuple(
                                option for option in field.options if option.value == imported.wkn
                            ),
                        )
                        if field.key == "wkn"
                        else field
                    )
                    for field in fields
                )
                if (
                    "wkn" in row.decisions
                    and next(field.proposed_value for field in fields if field.key == "wkn")
                    != imported.wkn
                ):
                    raise ValueError(
                        "Die WKN muss zur unveränderten Importkennung passen; eine Korrektur "
                        "erfolgt im ursprünglichen Import."
                    )
        except ValueError as error:
            raise _error("WARRANT_PROPOSAL_DECISION_INVALID", str(error), 422) from error
        missing = tuple(
            field.key
            for field in fields
            if field.required and field.proposed_value is None and field.status != "CONFLICT"
        )
        conflicts = tuple(field.key for field in fields if field.status == "CONFLICT")
        blocking = any(field.required and field.status == "CONFLICT" for field in fields)
        _, listing_reasons = listing_additions(
            evidence.listings, basis.get("listings", []), references
        )
        open_evidence = tuple(
            dict.fromkeys(
                (
                    *(explain_issue(issue) for issue in evidence.issues),
                    *listing_reasons,
                    *(
                        f"{field.label}: nicht belegt"
                        for field in fields
                        if not field.required and field.status == "MISSING"
                    ),
                    *(
                        f"{field.label}: widersprüchliche Belege bleiben offen"
                        for field in fields
                        if not field.required and field.status == "CONFLICT"
                    ),
                    "Tatsächliche Buchungswährung, Kaufpreis, Menge und Ausführungszeit "
                    "werden erst im Kaufablauf bestätigt.",
                )
            )
        )
        fingerprint = _hash({"basis": basis, "evidence": row.evidence, "decisions": row.decisions})
        existing_bindings = {
            (venue.name, listing["currency"])
            for listing in basis.get("listings", [])
            for venue in references.venues
            if venue.id == listing["venue"]
        }
        preview = OnboardingPreview(
            row.id,
            fingerprint,
            row.isin,
            UUID(basis["product_id"]) if basis["product_id"] else None,
            row.import_row_id,
            fields,
            missing,
            conflicts,
            open_evidence,
            evidence.readiness or _default_readiness(),
            not missing and not blocking,
            listings=tuple(
                listing
                for listing in evidence.listings
                if (listing.venue_mic, listing.quotation_currency) not in existing_bindings
            ),
        )
        row.basis = basis
        row.fingerprint = fingerprint
        row.preview = PREVIEW.dump_python(preview, mode="json")
        row.updated_at = datetime.now(UTC)
        return preview

    async def _apply(
        self,
        row: WarrantOnboardingProposalModel,
        values: dict[str, str | None],
        preview: OnboardingPreview,
    ) -> WarrantModel:
        def required(key: str) -> str:
            value = values.get(key)
            if value is None:
                raise _error("WARRANT_PROPOSAL_INCOMPLETE", "Eine Pflichtangabe fehlt.")
            return value

        terms: ReviewedTerms = {
            "option_direction": OptionDirection(required("option_direction")),
            "strike": Decimal(required("strike")),
            "ratio": Decimal(required("ratio")),
            "maturity_date": date.fromisoformat(required("maturity_date")),
            "strike_currency_code": values.get("strike_currency_code"),
        }
        listings, _ = listing_additions(
            _load_evidence(row.evidence).listings,
            row.basis.get("listings", []),
            REFERENCES.validate_python(row.basis["references"]),
        )
        if preview.existing_product_id is None:
            product = await self._products.create(
                row.workspace_id,
                issuer_id=UUID(required("issuer_id")),
                underlying_id=UUID(required("underlying_id")),
                display_name=required("display_name"),
                isin=row.isin,
                wkn=values.get("wkn"),
                initial_listing=listings[0] if listings else None,
                commit=False,
                **terms,
            )
            listings = listings[1:]
        else:
            product = await self._products.get(row.workspace_id, preview.existing_product_id)
            changed_terms = any(
                field.key in terms and field.current_value != field.proposed_value
                for field in preview.fields
            )
            if changed_terms:
                await self._products.add_terms_version(
                    row.workspace_id,
                    product.id,
                    expected_version=product.version,
                    commit=False,
                    **terms,
                )
            product = await self._products.apply_reviewed_labels(
                row.workspace_id,
                product.id,
                expected_version=product.version,
                display_name=required("display_name"),
                wkn=values.get("wkn"),
            )
        for listing in listings:
            self._session.add(
                await self._products.prepare_listing(
                    row.workspace_id,
                    product.id,
                    underlying_id=product.underlying_id,
                    trading_venue_id=listing.trading_venue_id,
                    quotation_currency_code=listing.quotation_currency_code,
                    symbol=listing.symbol,
                )
            )
        await self._session.flush()
        # gettex keeps its persistent, already implemented setup request and policy.
        return product

    async def _save_documents(
        self, row: WarrantOnboardingProposalModel, product: WarrantModel
    ) -> None:
        references = await self._references.read(row.workspace_id)
        issuer = next(item for item in references.issuers if item.id == str(product.issuer_id))
        for document in _load_evidence(row.evidence).documents:
            if not kid_source_matches(issuer.name, row.isin, document.source.reference):
                # Contradictory issuer evidence remains in the reviewed receipt;
                # it is never promoted into another issuer's authoritative record.
                continue
            await record_original_kid(
                self._session,
                workspace_id=row.workspace_id,
                warrant_id=product.id,
                source_reference=document.source.reference,
                document=document.content,
                retrieved_at=document.source.observed_at,
                now=datetime.now(UTC),
                proposal_id=row.id,
            )
