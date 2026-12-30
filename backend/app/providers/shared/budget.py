"""UTC-resetting provider call budget with a configurable safety reserve."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date

from app.features.market_data.domain.enums import (
    MarketDataCapability,
    MarketDataProvider,
)
from app.features.market_data.service.errors import MarketDataBudgetExhaustedError
from app.providers.shared.clock import Clock


@dataclass(slots=True)
class DailyCallBudget:
    """Protect a single process from exceeding an effective daily call budget."""

    configured_budget: int
    safety_reserve_percent: int
    clock: Clock
    provider: MarketDataProvider
    _used: int = field(init=False, repr=False)
    _charged: int = field(init=False, default=0, repr=False)
    _ceiling: int | None = field(init=False, default=None, repr=False)
    _guard: ContextVar[Callable[[], str | None] | None] = field(init=False, repr=False)
    _day: date = field(init=False, repr=False)
    _lock: asyncio.Lock = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if self.configured_budget < 1:
            raise ValueError("configured_budget must be positive")
        if not 0 <= self.safety_reserve_percent < 100:
            raise ValueError("safety_reserve_percent must be between 0 and 99")
        self._used = 0
        self._day = self.clock.utcnow().date()
        self._lock = asyncio.Lock()
        self._guard = ContextVar("provider_budget_guard", default=None)

    @property
    def effective_budget(self) -> int:
        """Return the usable budget after applying the configured reserve."""
        local = self.configured_budget * (100 - self.safety_reserve_percent) // 100
        if self._ceiling is not None and self._day == self.clock.utcnow().date():
            return min(local, self._ceiling)
        return local

    @property
    def charged(self) -> int:
        """Local charges since startup, excluding account reconciliations."""
        return self._charged

    @contextmanager
    def restrict_calls(self, check: Callable[[], str | None]) -> Iterator[None]:
        """Recheck a task's authorization at each debit, including after waits."""
        token = self._guard.set(check)
        try:
            yield
        finally:
            self._guard.reset(token)

    async def consume(self, cost: int, *, capability: MarketDataCapability) -> int:
        """Atomically consume call units and return the new daily usage."""
        if cost < 1:
            raise ValueError("cost must be positive")
        async with self._lock:
            self._reset_if_needed(self.clock.utcnow().date())
            check = self._guard.get()
            issue = check() if check is not None else None
            if issue or self._used + cost > self.effective_budget:
                raise MarketDataBudgetExhaustedError(
                    issue or "Daily provider call budget exhausted",
                    provider=self.provider,
                    capability=capability,
                    retryable=False,
                )
            self._used += cost
            self._charged += cost
            return self._used

    async def synchronize_usage(
        self,
        used: int,
        *,
        usage_day: date,
        ceiling: int | None = None,
        charged_before: int | None = None,
    ) -> int:
        """Raise usage and tighten the ceiling atomically for the same UTC day."""
        if used < 0:
            raise ValueError("used must not be negative")
        if ceiling is not None and ceiling < 0:
            raise ValueError("ceiling must not be negative")
        if charged_before is not None and not 0 <= charged_before <= self._charged:
            raise ValueError("invalid charge checkpoint")
        async with self._lock:
            self._reset_if_needed(self.clock.utcnow().date())
            if usage_day == self._day:
                # The remote sample may predate concurrent local requests.
                if charged_before is not None:
                    used += self._charged - charged_before
                self._used = max(self._used, used)
                if ceiling is not None:
                    self._ceiling = min(self.effective_budget, ceiling)
            return self._used

    async def usage(self) -> int:
        """Return today's consumed call units after applying a UTC reset."""
        async with self._lock:
            self._reset_if_needed(self.clock.utcnow().date())
            return self._used

    def _reset_if_needed(self, current_day: date) -> None:
        if current_day != self._day:
            self._day = current_day
            self._used = 0
            self._ceiling = None
