"""Durable observations behind the existing warrant quote provider contract."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.manager import DatabaseManager
from app.features.market_data.domain.enums import (
    CacheStatus,
    MarketDataCapability,
    MarketDataProvider,
    QualityStatus,
)
from app.features.market_data.domain.gettex_sessions import gettex_closed_day_last_session_close
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.persistence.models import (
    WarrantQuoteObservationModel,
)
from app.features.market_data.persistence.quote_identity import QuoteIdentity, read_quote_identity
from app.features.market_data.service.contracts import WarrantListingQuoteProvider
from app.features.market_data.service.errors import (
    MarketDataConfigurationError,
    MarketDataCurrencyConflictError,
    MarketDataError,
    MarketDataInvalidResponseError,
    MarketDataMappingError,
    MarketDataNotFoundError,
)
from app.features.market_data.service.quote_flights import WarrantQuoteFlights
from app.features.market_data.service.quote_history import capture_quote_sample
from app.features.market_data.service.status_observations import capture_market_status
from app.features.market_data.service.types import MarketDataResult, WarrantQuoteRequest
from app.features.product.persistence.models import WarrantListingModel

QuoteResult = MarketDataResult[WarrantQuoteSnapshot | None]
_RESULT = TypeAdapter(QuoteResult)


def _bid_time(quote: WarrantQuoteSnapshot) -> datetime | None:
    if quote.bid is None:
        return None
    if quote.original_evidence is not None:
        side = quote.original_evidence.bid
        return side.observed_at if side is not None else None
    return quote.observed_at


class RetainedWarrantQuoteProvider:
    """Keep successful data indefinitely; revalidate the current route on every read.

    Provider budgets/caches remain shared. Network I/O never holds a DB lock.
    Listing row locks serialize writers, including the first observation.
    """

    def __init__(
        self,
        database: DatabaseManager,
        provider: WarrantListingQuoteProvider,
        name: MarketDataProvider,
        *,
        capture_clock: Callable[[], datetime] | None = None,
        flights: WarrantQuoteFlights | None = None,
    ) -> None:
        self._database = database
        self._provider = provider
        self._name = name
        self._capture_clock = capture_clock or (lambda: datetime.now(UTC))
        self._flights = flights

    async def read_saved(self, request: WarrantQuoteRequest) -> QuoteResult | None:
        """Read current-route evidence without transport, locks, captures or writes."""
        async with self._database.session_context() as session:
            identity = await self._identity(session, request)
            if identity is None or (
                request.expected_identity_key is not None
                and identity.key != request.expected_identity_key
            ):
                return None
            row = await session.get(
                WarrantQuoteObservationModel,
                (request.workspace_id, request.warrant_listing_id, self._name.value),
            )
            if row is None or row.identity_key != identity.key:
                return None
            try:
                result = _RESULT.validate_python(row.payload)
            except ValidationError:
                return None
            if self._invalid_reason(result, request, identity) is not None:
                return None
            assert result.data is not None
            return replace(
                result,
                correlation_id=request.correlation_id,
                cache_status=CacheStatus.HIT,
                data=replace(
                    result.data,
                    assessed_at=self._capture_clock(),
                    retained=row.last_refresh_error is not None,
                    refresh_error=row.last_refresh_error,
                ),
            )

    async def get_warrant_listing_quote(self, request: WarrantQuoteRequest) -> QuoteResult:
        async with self._database.session_context() as session:
            identity = await self._identity(session, request)
        if identity is None:
            raise MarketDataNotFoundError("WARRANT_ACTIVE_QUOTE_IDENTITY_NOT_FOUND")
        if (
            request.expected_identity_key is not None
            and identity.key != request.expected_identity_key
        ):
            raise MarketDataMappingError("WARRANT_QUOTE_IDENTITY_CHANGED_BEFORE_REFRESH")
        if request.expected_currency is not None and request.expected_currency != identity.currency:
            # A participant's incompatible expectation must not start or join
            # shared work for the otherwise valid confirmed route.
            raise MarketDataCurrencyConflictError(
                "WARRANT_QUOTE_CURRENCY_MISMATCH", provider=self._name
            )
        if self._flights is None:
            return await self._refresh(request, identity)
        result = await self._flights.run(
            request=request,
            provider=self._name,
            identity_key=identity.key,
            operation=lambda: self._refresh(request, identity),
        )
        async with self._database.session_context() as session:
            if await self._identity(session, request) != identity:
                raise MarketDataMappingError("WARRANT_QUOTE_IDENTITY_CHANGED_DURING_REFRESH")
        return result

    async def _refresh(self, request: WarrantQuoteRequest, identity: QuoteIdentity) -> QuoteResult:

        result = None
        error = None
        fatal_error = None
        retry_after: timedelta | None = None
        try:
            # Acquisition is shared across purposes. Caller age limits belong to
            # qualification, not to the first participant's persisted observation.
            result = await self._provider.get_warrant_listing_quote(
                replace(request, max_quote_age_seconds=3600)
            )
        except (
            MarketDataConfigurationError,
            MarketDataMappingError,
            MarketDataNotFoundError,
        ) as exc:
            # A disabled/unmapped source is not an outage of a verified route.
            fatal_error = exc
            error = type(exc).__name__
            retry_after = exc.retry_after
        except Exception as exc:  # preserve bounded diagnostics, never response bodies/secrets
            error = type(exc).__name__
            if isinstance(exc, MarketDataError):
                retry_after = exc.retry_after
                if re.fullmatch(
                    r"(?:JPMORGAN|MORGAN_STANLEY|FRANKFURT|VONTOBEL|STUTTGART|WARRANT|GETTEX)"
                    r"_[A-Z0-9_]{1,100}",
                    str(exc),
                ):
                    error = str(exc)

        if self._flights is not None and retry_after is not None:
            self._flights.defer_failure(
                request.workspace_id, self._name, identity.key, retry_after=retry_after
            )

        async with self._database.session_context() as session:
            # Lock the existing parent even when no observation has been inserted yet.
            listing = await session.scalar(
                select(WarrantListingModel)
                .where(
                    WarrantListingModel.id == request.warrant_listing_id,
                    WarrantListingModel.workspace_id == request.workspace_id,
                )
                .with_for_update()
            )
            if await self._identity(session, request) != identity:
                raise MarketDataMappingError("WARRANT_QUOTE_IDENTITY_CHANGED_DURING_REFRESH")
            assert listing is not None
            # Status facts have their own journal and clocks. Price rejection,
            # last-success fallback and first-capture-per-slot cannot erase them.
            await capture_market_status(
                session,
                request=request,
                warrant_id=listing.warrant_id,
                provider=self._name,
                identity=identity,
                result=result,
                error=error,
                captured_at=self._capture_clock(),
            )
            key = (request.workspace_id, request.warrant_listing_id, self._name.value)
            row = await session.get(WarrantQuoteObservationModel, key)
            previous = (
                _RESULT.validate_python(row.payload)
                if row is not None and row.identity_key == identity.key
                else None
            )
            reason = error or self._invalid_reason(result, request, identity)
            historical_side_sample = False
            if reason is None and result is not None:
                assert result.data is not None
                if previous is not None and previous.data is not None:
                    old_at, new_at = previous.data.observed_at, result.data.observed_at
                    old_bid = _bid_time(previous.data)
                    new_bid = _bid_time(result.data)
                    if old_bid and new_bid and new_bid < old_bid:
                        # Keep a valid side observation in the immutable sample
                        # journal, without replacing the newer current BID.
                        historical_side_sample = result.data.original_evidence is not None
                        reason = "WARRANT_QUOTE_OLDER_THAN_LAST_SUCCESS"
                    elif (
                        row is not None
                        and (
                            row.last_refresh_error is not None
                            or previous.data.trading_status == "CLOSED"
                        )
                        and old_bid is not None
                        and result.data.bid is not None
                        and (new_bid is None or new_bid == old_bid)
                        # A separately evidenced CLOSED point remains a
                        # legitimate saved valuation. It cannot reopen a rule.
                        and not (
                            result.data.trading_status == "CLOSED"
                            and result.data.original_market_status is not None
                            and result.data.original_market_status.observed_at > old_bid
                        )
                    ):
                        # An HTTP success with the same original BID is still
                        # the pre-outage observation, even on a cache miss.
                        reason = row.last_refresh_error or "WARRANT_NEW_BID_REQUIRED"
                    elif (old_at is not None and (new_at is None or new_at < old_at)) or (
                        result.retrieved_at < previous.retrieved_at
                    ):
                        reason = "WARRANT_QUOTE_OLDER_THAN_LAST_SUCCESS"
                    elif (
                        row is not None
                        and row.last_refresh_error is not None
                        and result.cache_status is CacheStatus.HIT
                        and result.retrieved_at == previous.retrieved_at
                    ):
                        # Replaying the same cached success cannot prove recovery.
                        reason = row.last_refresh_error
                if reason is None:
                    # Persist only provider success, never the result of a fallback.
                    payload = _RESULT.dump_python(result, mode="json")
                    if row is None:
                        session.add(
                            WarrantQuoteObservationModel(
                                workspace_id=request.workspace_id,
                                warrant_listing_id=request.warrant_listing_id,
                                provider=self._name.value,
                                identity_key=identity.key,
                                payload=payload,
                            )
                        )
                    else:
                        row.identity_key, row.payload = identity.key, payload
                        row.last_refresh_error = None
                    await capture_quote_sample(
                        session,
                        request=request,
                        warrant_id=listing.warrant_id,
                        provider=self._name.value,
                        identity=identity,
                        result=result,
                        reason=None,
                        captured_at=self._capture_clock(),
                    )
                    await session.commit()
                    return result
            if (
                row is not None
                and previous is not None
                and reason is not None
                and not (
                    self._name is MarketDataProvider.GETTEX_DELAYED
                    and reason == "GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE"
                    and gettex_closed_day_last_session_close(request.as_of) is not None
                )
            ):
                # Preserve the last successful payload and its original clocks. The
                # separate marker belongs only to this exact verified identity.
                row.last_refresh_error = (
                    reason
                    if re.fullmatch(r"[A-Za-z0-9_]{1,140}", reason)
                    else "UNCLASSIFIED_PROVIDER_ERROR"
                )
            await capture_quote_sample(
                session,
                request=request,
                warrant_id=listing.warrant_id,
                provider=self._name.value,
                identity=identity,
                result=result,
                reason=None if historical_side_sample else reason,
                captured_at=self._capture_clock(),
            )
            await session.commit()
            if fatal_error is not None:
                raise fatal_error
            if previous is not None and previous.data is not None:
                return replace(
                    previous,
                    correlation_id=request.correlation_id,
                    data=replace(
                        previous.data,
                        assessed_at=datetime.now(UTC),
                        refresh_error=reason,
                        retained=True,
                    ),
                    cache_status=CacheStatus.HIT,
                    provider_call_cost=result.provider_call_cost if result is not None else None,
                    retry_count=result.retry_count if result is not None else 0,
                )
        if result is not None and result.data is None:
            return result
        raise MarketDataInvalidResponseError(
            reason or "WARRANT_NO_QUOTE_RETURNED",
            provider=self._name,
            retryable=retry_after is not None,
            retry_after=retry_after,
        )

    def _invalid_reason(
        self, result: QuoteResult | None, request: WarrantQuoteRequest, identity: QuoteIdentity
    ) -> str | None:
        if result is None or result.data is None:
            return "WARRANT_NO_QUOTE_RETURNED"
        quote = result.data
        if quote.refresh_error:
            return quote.refresh_error
        if (
            result.provider != self._name
            or result.capability is not MarketDataCapability.WARRANT_LISTING_QUOTE
            or result.quality_status != QualityStatus.VALID
            or quote.retained
            or (
                quote.bid is None
                and quote.reference_price is None
                and self._name
                not in {MarketDataProvider.JPMORGAN, MarketDataProvider.MORGAN_STANLEY}
            )
        ):
            return "WARRANT_QUOTE_NOT_VALIDATED"
        if (
            quote.warrant_listing_id != request.warrant_listing_id
            or quote.provider_symbol != identity.isin
            or quote.provider_exchange_code != identity.exchange
            or (quote.venue_mic is not None and quote.venue_mic != identity.mic)
            or (quote.isin is not None and quote.isin != identity.isin)
            or (quote.wkn is not None and identity.wkn is not None and quote.wkn != identity.wkn)
            or quote.currency != identity.currency
            or (request.expected_currency and quote.currency != request.expected_currency)
        ):
            return "WARRANT_QUOTE_IDENTITY_MISMATCH"
        assessed_at = quote.assessed_at or result.retrieved_at
        if (
            (quote.observed_at is not None and quote.observed_at > result.retrieved_at)
            or result.retrieved_at > datetime.now(UTC)
            or assessed_at < result.retrieved_at
            or assessed_at > self._capture_clock()
        ):
            return "WARRANT_QUOTE_TIME_INCONSISTENT"
        return None

    async def _identity(
        self, session: AsyncSession, request: WarrantQuoteRequest
    ) -> QuoteIdentity | None:
        return await read_quote_identity(session, request, self._name)
