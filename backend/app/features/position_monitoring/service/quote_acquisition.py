"""Purpose-specific position commands composed from existing market-data owners."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from app.core.exceptions import ApplicationError
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.service.provider_eligibility import allowed_warrant_quote_providers
from app.features.market_data.service.quote_acquisition import (
    QuoteAcquisitionResult,
    QuoteAcquisitionRoute,
    TargetedQuoteAcquisition,
)
from app.features.market_data.service.quote_suitability import QuotePurpose, QuoteSuitability
from app.features.market_data.service.types import MarketDataResult
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductPositionValuationService,
    matches_acquired_quote,
    matches_closed_gettex_pause,
)
from app.features.position_monitoring.service.quote_preflight import PositionQuotePreflightReader
from app.features.position_monitoring.service.quote_runtime import build_warrant_quote_resolver

if TYPE_CHECKING:
    from app.core.di import ApplicationContainer

type AcquisitionKey = tuple[UUID, QuotePurpose]


class PositionQuoteAcquisitionService:
    """Share manual/background commands; GETs inspect stored evidence only.

    Last command outcomes are bounded process diagnostics, never economic facts
    or evidence that a source is qualified. Every read rechecks stored prices and
    the current exact route before displaying a former attempt's failure.
    """

    def __init__(
        self,
        container: ApplicationContainer,
        *,
        scheduler: Callable[[], dict[str, Any]] | None = None,
    ) -> None:
        self._container = container
        self._scheduler = scheduler
        stored = build_warrant_quote_resolver(container, stored_only=True)
        self._preflight = PositionQuotePreflightReader(
            container.database,
            allowed_warrant_quote_providers(container),
            source_order=tuple(name for name, _ in stored.source_configuration()),
        )
        self._acquisition = TargetedQuoteAcquisition(
            stored=stored, active=build_warrant_quote_resolver(container), retry_at=self._retry_at
        )
        self._products = ProductPositionValuationService(
            database=container.database, quote_resolver=stored
        )
        self._latest: OrderedDict[
            AcquisitionKey, tuple[tuple[QuoteAcquisitionRoute, ...], QuoteAcquisitionResult]
        ] = OrderedDict()
        self._running: dict[AcquisitionKey, int] = {}

    def _retry_at(self, workspace_id: UUID, route: QuoteAcquisitionRoute) -> datetime | None:
        flights = self._container.quote_flights
        provider = MarketDataProvider(route.provider)
        if flights.is_running(workspace_id, route.listing_id, provider):
            return None  # Join the already paced request instead of postponing it.
        deadlines = []
        retry = flights.retry_at(workspace_id, provider, route.identity_key)
        if retry is not None:
            deadlines.append(retry)
        scheduler = self._scheduler() if self._scheduler is not None else {}
        now = datetime.now(UTC)
        if str(scheduler.get("workspace_id")) == str(workspace_id):
            for job in scheduler.get("jobs", []):
                next_run = job.get("next_run_at")
                if (
                    not isinstance(next_run, datetime)
                    or next_run.utcoffset() is None
                    or next_run <= now
                ):
                    continue
                for attempt in job.get("source_attempts", []):
                    if (
                        attempt.get("source") == route.provider
                        and str(attempt.get("warrant_listing_id")) == str(route.listing_id)
                        and attempt.get("identity_verified") is True
                        and attempt.get("identity_key") == route.identity_key
                        and (attempt.get("status") != "AVAILABLE" or attempt.get("refresh_error"))
                    ):
                        deadlines.append(next_run)
        return max(deadlines, default=None)

    @property
    def default_purpose(self) -> QuotePurpose:
        scope = self._container.settings.position_monitoring.review_scope
        if scope in {"INDICATIVE_ENTRY_V1", "INDICATIVE_ENTRY_V2"}:
            return QuotePurpose(scope)
        return QuotePurpose.INDICATIVE_DISPLAY

    def products(self, purpose: QuotePurpose) -> AcquiringProductValuations:
        return AcquiringProductValuations(self, purpose)

    async def inspect(
        self, trade_id: UUID, *, purpose: QuotePurpose | None = None
    ) -> QuoteAcquisitionResult:
        return await self._run(trade_id, purpose or self.default_purpose, fetch=False)

    async def acquire(
        self, trade_id: UUID, *, purpose: QuotePurpose | None = None
    ) -> QuoteAcquisitionResult:
        return await self._run(trade_id, purpose or self.default_purpose, fetch=True)

    async def _run(
        self, trade_id: UUID, purpose: QuotePurpose, *, fetch: bool
    ) -> QuoteAcquisitionResult:
        preflight = await self._preflight.read(trade_id, purpose=purpose)
        if preflight is None:
            raise ApplicationError(
                code="QUOTE_ACQUISITION_POSITION_NOT_FOUND",
                message="Keine offene Optionsscheinposition vorhanden.",
                status_code=404,
            )
        routes = tuple(
            QuoteAcquisitionRoute(
                route.provider, route.listing_id, route.currency, route.identity_key
            )
            for route in preflight.routes
        )
        routes_by_key = {(route.provider, route.listing_id): route for route in preflight.routes}

        async def qualify(
            route: QuoteAcquisitionRoute,
            result: MarketDataResult[WarrantQuoteSnapshot | None],
            now: datetime,
        ) -> QuoteSuitability:
            return await self._preflight.qualify(
                preflight, routes_by_key[(route.provider, route.listing_id)], result, now
            )

        key = (trade_id, purpose)
        if fetch:
            self._running[key] = self._running.get(key, 0) + 1
        try:
            operation = self._acquisition.acquire if fetch else self._acquisition.inspect
            result = await operation(
                workspace_id=preflight.workspace_id,
                purpose=purpose.value,
                routes=routes,
                qualify=qualify,
                prerequisite_reasons=preflight.prerequisite_reasons,
            )
            result = replace(
                result,
                trade_id=trade_id,
                position_id=preflight.position_id,
                warrant_id=preflight.warrant_id,
                selection_status=preflight.selection_status,
                selection_reason=preflight.selection_reason,
            )
            previous = self._latest.get(key)
            last = previous[1] if previous is not None and previous[0] == routes else None
            live_attempts = (
                tuple(
                    item
                    for item in last.attempts
                    if item.phase == "FETCH"
                    and item.status != "USABLE"
                    and item.reasons != ("WARRANT_QUOTE_RETRY_PENDING",)
                )
                if last is not None
                else ()
            )
            if fetch:
                # A suppressed call is not a new provider attempt. Keep the
                # causal failure for passive diagnostics on this exact route.
                if (
                    result.reason == "WARRANT_QUOTE_RETRY_PENDING"
                    and result.attempted_route_count == 0
                    and live_attempts
                ):
                    return result
                self._latest[key] = (routes, result)
                self._latest.move_to_end(key)
                while len(self._latest) > 1024:
                    self._latest.popitem(last=False)
                return result
            if result.status in {"USABLE", "BLOCKED", "NO_CONFIRMED_ROUTE"}:
                return result
            # A qualified closing BID is valuation-only. Process-local retry
            # state must not turn a scheduled trading break into an outage.
            if result.reason == "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE":
                return result
            in_flight = any(
                flight.workspace_id == preflight.workspace_id
                and any(
                    flight.provider.value == route.provider
                    and flight.identity_key == route.identity_key
                    for route in routes
                )
                for flight in self._container.quote_flights.status()
            )
            if self._running.get(key, 0) or in_flight:
                return replace(result, status="RUNNING", reason="QUOTE_ACQUISITION_IN_PROGRESS")
            retries = tuple(self._retry_at(preflight.workspace_id, route) for route in routes)
            pending = tuple(item for item in retries if item is not None)
            if routes and len(pending) == len(routes):
                return replace(
                    result,
                    status="PROVIDER_ERROR",
                    reason="WARRANT_QUOTE_RETRY_PENDING",
                    next_retry_at=min(pending),
                    attempts=(*result.attempts, *live_attempts),
                )
            if last is not None:
                if last.status == "PROVIDER_ERROR" and last.reason != "WARRANT_QUOTE_RETRY_PENDING":
                    return replace(
                        result,
                        status="PROVIDER_ERROR",
                        reason=last.reason,
                        attempts=(*result.attempts, *live_attempts),
                        next_retry_at=min(pending, default=None),
                    )
                return replace(result, attempts=(*result.attempts, *live_attempts))
            return result
        finally:
            if fetch:
                remaining = self._running[key] - 1
                if remaining:
                    self._running[key] = remaining
                else:
                    self._running.pop(key)


class AcquiringProductValuations:
    """Active monitoring boundary; passive valuation services remain passive."""

    def __init__(self, service: PositionQuoteAcquisitionService, purpose: QuotePurpose) -> None:
        self._service = service
        self._purpose = purpose

    async def for_trade(self, trade_id: UUID) -> ProductPositionValuation | None:
        outcome = await self._service.acquire(trade_id, purpose=self._purpose)
        value = await self._service._products.for_trade(
            trade_id,
            quote_source=outcome.selected_source if outcome.status == "USABLE" else None,
            quote_listing_id=outcome.listing_id if outcome.status == "USABLE" else None,
        )
        if (
            value is not None
            and outcome.status == "USABLE"
            and not matches_acquired_quote(value, outcome)
        ):
            outcome = replace(outcome, status="BLOCKED", reason="WARRANT_QUOTE_ACQUISITION_CHANGED")
        if (
            value is not None
            and outcome.reason == "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE"
            and not matches_closed_gettex_pause(value, outcome)
        ):
            outcome = replace(outcome, status="BLOCKED", reason="WARRANT_QUOTE_ACQUISITION_CHANGED")
        if value is not None:
            value = replace(
                value,
                quote_acquisition_usable=outcome.status == "USABLE",
                quote_acquisition_reason=(outcome.reason if outcome.status != "USABLE" else None),
            )
        if value is not None and outcome.status != "USABLE":
            # A reference value may still be displayed by GET, but it cannot
            # make this command's missing purpose-specific input evaluable.
            value = replace(
                value,
                monitoring_usable=False,
                reason=outcome.reason,
                quote_refresh_error=(
                    outcome.reason
                    if outcome.status == "PROVIDER_ERROR"
                    else value.quote_refresh_error
                ),
            )
        return value
