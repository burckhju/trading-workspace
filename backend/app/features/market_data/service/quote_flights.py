"""Share active exact-route quote requests without changing provider caches or limits."""

from __future__ import annotations

import asyncio
import math
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from time import monotonic
from uuid import UUID

from app.features.market_data.domain.enums import MarketDataProvider, QualityStatus
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.service.errors import MarketDataError, MarketDataUnavailableError
from app.features.market_data.service.types import MarketDataResult, WarrantQuoteRequest

type QuoteResult = MarketDataResult[WarrantQuoteSnapshot | None]
type FlightKey = tuple[UUID, MarketDataProvider, str]


@dataclass(frozen=True, slots=True)
class QuoteFlightStatus:
    workspace_id: UUID
    warrant_listing_id: UUID
    provider: MarketDataProvider
    identity_key: str
    started_at: datetime
    elapsed_seconds: float
    participants: int


@dataclass(slots=True)
class _Flight:
    task: asyncio.Task[QuoteResult]
    warrant_listing_id: UUID
    started_at: datetime
    started_tick: float
    participants: int = 0
    owners: set[object] = field(default_factory=set)
    active_owners: dict[object | None, int] = field(default_factory=dict)
    operation_started: bool = False


@dataclass(frozen=True, slots=True)
class _Retry:
    deadline_tick: float
    at: datetime


class WarrantQuoteFlights:
    """Share active requests and bounded failures, without a successful-result TTL.

    All registry access is synchronous on the application's event loop. A cancelled
    caller leaves shared work running, while container shutdown explicitly joins it.
    Existing adapters continue to own timeouts, shared scans, backoff and rate limits.
    Optional shared pacing and negative retry windows cover adapters that cache
    only successful responses. A stored-price read never enters this registry.
    """

    def __init__(
        self,
        *,
        max_active: int = 256,
        max_cooldowns: int = 1024,
        failure_retry_seconds: float = 0,
        timer: Callable[[], float] = monotonic,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        if max_active < 1 or max_cooldowns < 1:
            raise ValueError("Quote request registry capacities must be positive")
        if not math.isfinite(failure_retry_seconds) or failure_retry_seconds < 0:
            raise ValueError("failure_retry_seconds must be finite and nonnegative")
        self._max_active = max_active
        self._max_cooldowns = max_cooldowns
        self._failure_retry_seconds = failure_retry_seconds
        self._timer = timer
        self._clock = clock or (lambda: datetime.now(UTC))
        self._flights: dict[FlightKey, _Flight] = {}
        self._cooldowns: OrderedDict[FlightKey, _Retry] = OrderedDict()
        self._pacing: dict[MarketDataProvider, Callable[[], Awaitable[None]]] = {}
        self._owner: ContextVar[object | None] = ContextVar(
            "warrant_quote_flight_owner", default=None
        )

    @contextmanager
    def owner(self, owner: object) -> Iterator[None]:
        """Associate lifecycle-managed callers with an explicit scheduler owner."""
        token = self._owner.set(owner)
        try:
            yield
        finally:
            self._owner.reset(token)

    async def cancel_owner(self, owner: object) -> None:
        """Join stopped-owner work without cancelling another active participant.

        Owners remain attached after a caller timeout so stopping a scheduler
        also joins its detached shared work. Manual requests have owner None;
        their ordinary timeouts keep the existing shielded-flight semantics.
        """
        cancelled: list[asyncio.Task[QuoteResult]] = []
        for flight in tuple(self._flights.values()):
            if owner not in flight.owners:
                continue
            flight.owners.discard(owner)
            if not flight.task.done() and not any(
                participant != owner and count > 0
                for participant, count in flight.active_owners.items()
            ):
                flight.task.cancel()
                cancelled.append(flight.task)
        await asyncio.gather(*cancelled, return_exceptions=True)

    def set_pacing(
        self, provider: MarketDataProvider, pacing: Callable[[], Awaitable[None]]
    ) -> None:
        """Use the existing provider pacing inside newly created shared work."""
        self._pacing[provider] = pacing

    def retry_at(
        self, workspace_id: UUID, provider: MarketDataProvider, identity_key: str
    ) -> datetime | None:
        """Inspect an exact-route retry window without starting or waiting for work."""
        pending = self._cooldowns.get((workspace_id, provider, identity_key))
        return pending.at if pending is not None and self._timer() < pending.deadline_tick else None

    def defer_failure(
        self,
        workspace_id: UUID,
        provider: MarketDataProvider,
        identity_key: str,
        *,
        retry_after: timedelta,
    ) -> None:
        """Preserve a provider wait when a retained-result boundary absorbs its error."""
        self._defer((workspace_id, provider, identity_key), retry_after=retry_after)

    async def run(
        self,
        *,
        request: WarrantQuoteRequest,
        provider: MarketDataProvider,
        identity_key: str,
        operation: Callable[[], Awaitable[QuoteResult]],
    ) -> QuoteResult:
        key = (request.workspace_id, provider, identity_key)
        # A concurrent owner stop may be joining cancellation/transport cleanup.
        # New callers must neither inherit that cancellation nor overlap its I/O.
        while (stopping := self._flights.get(key)) is not None and stopping.task.cancelling():
            await asyncio.shield(asyncio.gather(stopping.task, return_exceptions=True))
        flight = self._flights.get(key)
        if flight is None or flight.task.done():
            if flight is not None:
                self._flights.pop(key)
            pending = self._cooldowns.get(key)
            if pending is not None and self._timer() < pending.deadline_tick:
                raise MarketDataUnavailableError(
                    "WARRANT_QUOTE_RETRY_PENDING",
                    provider=provider,
                    retryable=True,
                    retry_after=timedelta(seconds=max(0.0, pending.deadline_tick - self._timer())),
                )
            self._cooldowns.pop(key, None)
            if len(self._flights) >= self._max_active:
                raise MarketDataUnavailableError(
                    "WARRANT_QUOTE_REQUEST_CAPACITY_REACHED", provider=provider, retryable=True
                )

            async def execute() -> QuoteResult:
                try:
                    pacing = self._pacing.get(provider)
                    if pacing is not None:
                        await pacing()
                    active = self._flights.get(key)
                    if active is None or active.participants == 0:
                        raise asyncio.CancelledError
                    active.operation_started = True
                    result = await operation()
                except asyncio.CancelledError:
                    raise
                except Exception as error:
                    # Preserve provider errors for the existing safe boundary;
                    # retain only a bounded time here, never exception contents.
                    self._defer(
                        key,
                        retry_after=(
                            error.retry_after if isinstance(error, MarketDataError) else None
                        ),
                    )
                    raise
                quote = result.data
                if (
                    quote is None
                    or result.quality_status is not QualityStatus.VALID
                    or quote.refresh_error
                    or quote.retained
                    or (quote.bid is None and quote.reference_price is None)
                ):
                    self._defer(key)
                return result

            task = asyncio.create_task(execute())
            flight = _Flight(task, request.warrant_listing_id, self._clock(), self._timer())
            self._flights[key] = flight
            task.add_done_callback(lambda completed: self._finished(key, completed))
        owner = self._owner.get()
        if owner is not None:
            flight.owners.add(owner)
        flight.active_owners[owner] = flight.active_owners.get(owner, 0) + 1
        flight.participants += 1
        try:
            result = await asyncio.shield(flight.task)
            return replace(result, correlation_id=request.correlation_id)
        finally:
            flight.participants -= 1
            remaining = flight.active_owners[owner] - 1
            if remaining:
                flight.active_owners[owner] = remaining
            else:
                flight.active_owners.pop(owner)
            if flight.participants == 0 and not flight.operation_started and not flight.task.done():
                # A spent caller budget must not create new I/O after a long
                # pacing wait. Already started/shared provider work stays bounded
                # by its adapter and survives another participant's timeout.
                flight.task.cancel()

    def _defer(self, key: FlightKey, *, retry_after: timedelta | None = None) -> None:
        delay = self._failure_retry_seconds
        if retry_after is not None:
            delay = max(delay, retry_after.total_seconds())
        if delay == 0:
            return
        now = self._timer()
        for expired in [
            item for item, value in self._cooldowns.items() if value.deadline_tick <= now
        ]:
            self._cooldowns.pop(expired)
        pending = self._cooldowns.get(key)
        if pending is None or pending.deadline_tick < now + delay:
            self._cooldowns[key] = _Retry(now + delay, self._clock() + timedelta(seconds=delay))
        self._cooldowns.move_to_end(key)
        while len(self._cooldowns) > self._max_cooldowns:
            self._cooldowns.popitem(last=False)

    def _finished(self, key: FlightKey, task: asyncio.Task[QuoteResult]) -> None:
        flight = self._flights.get(key)
        if flight is not None and flight.task is task:
            self._flights.pop(key)
        # A caller's timeout may leave nobody awaiting a later provider failure.
        # Retrieve it without exposing provider bodies or inventing a success.
        if not task.cancelled():
            task.exception()

    def is_running(
        self,
        workspace_id: UUID,
        warrant_listing_id: UUID,
        provider: MarketDataProvider | None = None,
    ) -> bool:
        return any(
            key[0] == workspace_id
            and flight.warrant_listing_id == warrant_listing_id
            and (provider is None or key[1] == provider)
            and not flight.task.done()
            for key, flight in self._flights.items()
        )

    def status(self) -> tuple[QuoteFlightStatus, ...]:
        """Read bounded process-local activity; never start or await provider work."""
        now = self._timer()
        return tuple(
            QuoteFlightStatus(
                workspace_id=key[0],
                warrant_listing_id=flight.warrant_listing_id,
                provider=key[1],
                identity_key=key[2],
                started_at=flight.started_at,
                elapsed_seconds=round(max(0.0, now - flight.started_tick), 3),
                participants=flight.participants,
            )
            for key, flight in self._flights.items()
            if not flight.task.done()
        )

    async def close(self) -> None:
        tasks = tuple(flight.task for flight in self._flights.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._flights.clear()
        self._cooldowns.clear()
        self._pacing.clear()
