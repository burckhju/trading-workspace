"""Bounded acquisition of a suitable quote through already confirmed routes.

This command owns ordering and a request budget, not price qualification. Each
consumer supplies its existing purpose-specific qualification. Passive callers
use ``inspect``; only ``acquire`` can reach the shared provider resolver.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from math import isfinite
from time import monotonic
from typing import Protocol
from uuid import UUID, uuid4

from app.features.market_data.domain.gettex_sessions import gettex_last_session_bid
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.service.types import MarketDataResult, WarrantQuoteRequest
from app.features.position_monitoring.service.quote_sources import (
    MultiSourceWarrantQuoteResolution,
    MultiSourceWarrantQuoteResolver,
    QuoteSourceAttemptStatus,
)


@dataclass(frozen=True, slots=True)
class QuoteAcquisitionRoute:
    provider: str
    listing_id: UUID
    currency: str
    identity_key: str


class QuoteAssessment(Protocol):
    @property
    def eligible(self) -> bool: ...

    @property
    def reasons(self) -> tuple[str, ...]: ...

    @property
    def observed_at(self) -> datetime | None: ...

    @property
    def retrieved_at(self) -> datetime | None: ...

    @property
    def time_basis(self) -> str | None: ...

    @property
    def bid(self) -> Decimal | None: ...

    @property
    def currency(self) -> str | None: ...

    @property
    def reference_price(self) -> Decimal | None: ...

    @property
    def reference_price_type(self) -> str | None: ...


type QuoteQualifier = Callable[
    [QuoteAcquisitionRoute, MarketDataResult[WarrantQuoteSnapshot | None], datetime],
    Awaitable[QuoteAssessment],
]


@dataclass(frozen=True, slots=True)
class QuoteAcquisitionAttempt:
    source: str
    listing_id: UUID
    phase: str
    status: str
    reasons: tuple[str, ...]
    observed_at: datetime | None = None
    retrieved_at: datetime | None = None
    time_basis: str | None = None
    bid: Decimal | None = None
    currency: str | None = None
    next_retry_at: datetime | None = None
    reference_price: Decimal | None = None
    reference_price_type: str | None = None


@dataclass(frozen=True, slots=True)
class QuoteAcquisitionResult:
    purpose: str
    status: str
    reason: str
    assessed_at: datetime
    route_count: int
    selected_source: str | None = None
    listing_id: UUID | None = None
    observed_at: datetime | None = None
    retrieved_at: datetime | None = None
    time_basis: str | None = None
    from_store: bool = False
    attempts: tuple[QuoteAcquisitionAttempt, ...] = ()
    prerequisite_reasons: tuple[str, ...] = ()
    attempted_route_count: int = 0
    budget_exhausted: bool = False
    # Acquisition does not establish order permission or complete rule readiness.
    execution_usable: bool = False
    bid: Decimal | None = None
    currency: str | None = None
    stored_bid_suitable: bool = False
    trade_id: UUID | None = None
    position_id: UUID | None = None
    warrant_id: UUID | None = None
    selection_status: str | None = None
    selection_reason: str | None = None
    next_retry_at: datetime | None = None
    reference_price: Decimal | None = None
    reference_price_type: str | None = None


class TargetedQuoteAcquisition:
    """Use stored evidence first, then a fixed number of ordered allowed routes.

    The route owner must supply only confirmed routes allowed for this purpose,
    already narrowed by fixed source/venue constraints. No mapping discovery,
    source selection write, new provider, retry loop or consent occurs here.
    Provider caches, cooldowns and in-flight work are shared by both resolvers.
    """

    def __init__(
        self,
        *,
        stored: MultiSourceWarrantQuoteResolver,
        active: MultiSourceWarrantQuoteResolver,
        max_routes: int = 3,
        total_seconds: float = 20.0,
        route_seconds: float = 8.0,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        timer: Callable[[], float] = monotonic,
        retry_at: Callable[[UUID, QuoteAcquisitionRoute], datetime | None] | None = None,
    ) -> None:
        if (
            max_routes < 1
            or not isfinite(total_seconds)
            or not isfinite(route_seconds)
            or total_seconds <= 0
            or route_seconds <= 0
        ):
            raise ValueError("Quote acquisition requires positive finite budgets")
        self._stored = stored
        self._active = active
        self._max_routes = max_routes
        self._total_seconds = total_seconds
        self._route_seconds = route_seconds
        self._clock = clock
        self._timer = timer
        self._retry_at = retry_at

    async def inspect(
        self,
        *,
        workspace_id: UUID,
        purpose: str,
        routes: tuple[QuoteAcquisitionRoute, ...],
        qualify: QuoteQualifier,
        prerequisite_reasons: tuple[str, ...] = (),
    ) -> QuoteAcquisitionResult:
        """Inspect persisted observations only, including when none is suitable."""
        return await self._run(
            workspace_id=workspace_id,
            purpose=purpose,
            routes=routes,
            qualify=qualify,
            prerequisite_reasons=prerequisite_reasons,
            fetch=False,
        )

    async def acquire(
        self,
        *,
        workspace_id: UUID,
        purpose: str,
        routes: tuple[QuoteAcquisitionRoute, ...],
        qualify: QuoteQualifier,
        prerequisite_reasons: tuple[str, ...] = (),
    ) -> QuoteAcquisitionResult:
        """The same command is used by manual and automatic callers."""
        return await self._run(
            workspace_id=workspace_id,
            purpose=purpose,
            routes=routes,
            qualify=qualify,
            prerequisite_reasons=prerequisite_reasons,
            fetch=True,
        )

    async def _run(
        self,
        *,
        workspace_id: UUID,
        purpose: str,
        routes: tuple[QuoteAcquisitionRoute, ...],
        qualify: QuoteQualifier,
        prerequisite_reasons: tuple[str, ...],
        fetch: bool,
    ) -> QuoteAcquisitionResult:
        routes = tuple(dict.fromkeys(routes))
        if prerequisite_reasons:
            return QuoteAcquisitionResult(
                purpose,
                "BLOCKED",
                prerequisite_reasons[0],
                self._clock(),
                len(routes),
                prerequisite_reasons=prerequisite_reasons,
            )
        if not routes:
            return QuoteAcquisitionResult(
                purpose, "NO_CONFIRMED_ROUTE", "NO_CONFIRMED_QUOTE_ROUTE", self._clock(), 0
            )
        attempts: list[QuoteAcquisitionAttempt] = []
        deadline = self._timer() + self._total_seconds
        for route in routes:
            remaining = deadline - self._timer()
            if remaining <= 0:
                return self._unavailable(purpose, routes, attempts, 0, True)
            try:
                async with asyncio.timeout(remaining):
                    resolution = await self._stored.resolve_selected(
                        route.provider, self._request(workspace_id, route)
                    )
                    attempt = await self._assess(route, resolution, "STORED", qualify)
            except TimeoutError:
                return self._unavailable(purpose, routes, attempts, 0, True)
            attempts.append(attempt)
            if attempt.status == "USABLE":
                return self._success(purpose, routes, attempts, 0)
            # The purpose-specific preflight and current-route qualification
            # above must have accepted everything except age. Do not mask missing
            # product documents, unit/currency/venue conflicts or provider errors.
            quote = resolution.result.data if resolution.result is not None else None
            if (
                purpose == "INDICATIVE_RULE"
                and len(routes) == 1
                and route.provider == "GETTEX_DELAYED"
                and attempt.status == "UNSUITABLE"
                and attempt.reasons == ("WARRANT_QUOTE_STALE",)
                and attempt.observed_at is not None
                and quote is not None
                and quote.venue_mic in {"MUND", "MUNC"}
                and quote.trading_status in {None, "UNKNOWN"}
                and gettex_last_session_bid(
                    observed_at=attempt.observed_at,
                    as_of=self._clock(),
                    max_age_seconds=min(
                        3600,
                        (
                            quote.max_quote_age_seconds
                            if quote.max_quote_age_seconds is not None
                            else 3600
                        ),
                    ),
                )
            ):
                return QuoteAcquisitionResult(
                    purpose,
                    "UNSUITABLE",
                    "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE",
                    self._clock(),
                    len(routes),
                    attempts=tuple(attempts),
                    from_store=True,
                )
        if not fetch:
            return self._unavailable(purpose, routes, attempts, 0, False)

        fetched = 0
        for route in routes:
            remaining = deadline - self._timer()
            if fetched >= self._max_routes or remaining <= 0:
                return self._unavailable(purpose, routes, attempts, fetched, True)
            retry_at = self._retry_at(workspace_id, route) if self._retry_at else None
            if retry_at is not None and retry_at > self._clock():
                attempts.append(
                    QuoteAcquisitionAttempt(
                        route.provider,
                        route.listing_id,
                        "FETCH",
                        "PROVIDER_ERROR",
                        ("WARRANT_QUOTE_RETRY_PENDING",),
                        next_retry_at=retry_at,
                    )
                )
                continue
            fetched += 1
            try:
                # The shared flight shields provider work needed by other callers.
                # A timed-out waiter can try another route within the total budget.
                async with asyncio.timeout(min(remaining, self._route_seconds)):
                    resolution = await self._active.resolve_selected(
                        route.provider, self._request(workspace_id, route)
                    )
                    attempt = await self._assess(route, resolution, "FETCH", qualify)
            except TimeoutError:
                attempt = QuoteAcquisitionAttempt(
                    route.provider,
                    route.listing_id,
                    "FETCH",
                    "RUNNING",
                    ("QUOTE_ROUTE_WAIT_BUDGET_EXHAUSTED",),
                )
            attempts.append(attempt)
            if attempt.status == "USABLE":
                return self._success(purpose, routes, attempts, fetched)
        return self._unavailable(purpose, routes, attempts, fetched, self._timer() >= deadline)

    def _request(self, workspace_id: UUID, route: QuoteAcquisitionRoute) -> WarrantQuoteRequest:
        return WarrantQuoteRequest(
            workspace_id=workspace_id,
            warrant_listing_id=route.listing_id,
            correlation_id=uuid4(),
            as_of=self._clock(),
            # Transport is shared; consumer policy is applied after retrieval.
            max_quote_age_seconds=3600,
            expected_currency=route.currency,
            expected_identity_key=route.identity_key,
        )

    async def _assess(
        self,
        route: QuoteAcquisitionRoute,
        resolution: MultiSourceWarrantQuoteResolution,
        phase: str,
        qualify: QuoteQualifier,
    ) -> QuoteAcquisitionAttempt:
        result = resolution.result
        if result is None or result.data is None:
            reasons = tuple(dict.fromkeys(item.reason for item in resolution.attempts))
            provider_error = any(
                item.status == QuoteSourceAttemptStatus.ERROR for item in resolution.attempts
            )
            return QuoteAcquisitionAttempt(
                route.provider,
                route.listing_id,
                phase,
                "PROVIDER_ERROR" if provider_error and phase == "FETCH" else "UNSUITABLE",
                reasons or ("NO_STORED_QUOTE" if phase == "STORED" else "NO_QUOTE_RETURNED",),
            )
        assessment = await qualify(route, result, self._clock())
        return QuoteAcquisitionAttempt(
            route.provider,
            route.listing_id,
            phase,
            (
                "USABLE"
                if assessment.eligible
                else ("PROVIDER_ERROR" if result.data.refresh_error else "UNSUITABLE")
            ),
            assessment.reasons or ("QUOTE_SUITABLE_FOR_PURPOSE",),
            assessment.observed_at,
            assessment.retrieved_at,
            assessment.time_basis,
            assessment.bid,
            assessment.currency,
            reference_price=assessment.reference_price,
            reference_price_type=assessment.reference_price_type,
        )

    def _success(
        self,
        purpose: str,
        routes: tuple[QuoteAcquisitionRoute, ...],
        attempts: list[QuoteAcquisitionAttempt],
        fetched: int,
    ) -> QuoteAcquisitionResult:
        chosen = attempts[-1]
        return QuoteAcquisitionResult(
            purpose,
            "USABLE",
            "QUOTE_SUITABLE_FOR_PURPOSE",
            self._clock(),
            len(routes),
            selected_source=chosen.source,
            listing_id=chosen.listing_id,
            observed_at=chosen.observed_at,
            retrieved_at=chosen.retrieved_at,
            time_basis=chosen.time_basis,
            from_store=chosen.phase == "STORED",
            attempts=tuple(attempts),
            attempted_route_count=fetched,
            bid=chosen.bid,
            currency=chosen.currency,
            stored_bid_suitable=chosen.bid is not None,
            reference_price=chosen.reference_price,
            reference_price_type=chosen.reference_price_type,
        )

    def _unavailable(
        self,
        purpose: str,
        routes: tuple[QuoteAcquisitionRoute, ...],
        attempts: list[QuoteAcquisitionAttempt],
        fetched: int,
        exhausted: bool,
    ) -> QuoteAcquisitionResult:
        live = [item for item in attempts if item.phase == "FETCH"]
        status = (
            "RUNNING"
            if any(item.status == "RUNNING" for item in live)
            else (
                "PROVIDER_ERROR"
                if live and all(item.status == "PROVIDER_ERROR" for item in live)
                else "UNSUITABLE"
            )
        )
        reason = (
            "QUOTE_ACQUISITION_BUDGET_EXHAUSTED"
            if exhausted
            else (
                "QUOTE_ACQUISITION_IN_PROGRESS"
                if status == "RUNNING"
                else attempts[-1].reasons[0] if attempts else "NO_SUITABLE_QUOTE"
            )
        )
        return QuoteAcquisitionResult(
            purpose,
            status,
            reason,
            self._clock(),
            len(routes),
            attempts=tuple(attempts),
            attempted_route_count=fetched,
            budget_exhausted=exhausted,
            next_retry_at=min(
                (item.next_retry_at for item in attempts if item.next_retry_at is not None),
                default=None,
            ),
        )
