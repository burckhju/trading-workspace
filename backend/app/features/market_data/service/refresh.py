"""Catalog-driven refresh using existing quote providers, mappings and daily imports."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from functools import partial
from time import monotonic
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select

from app.core.config.frankfurt import FrankfurtSourceMode
from app.features.market.persistence.chart_watchlist import ChartWatchlistMemberModel
from app.features.market.persistence.models import TradingVenueModel
from app.features.market.service.types import Actor
from app.features.market_data.domain.enums import MappingStatus, MarketDataProvider
from app.features.market_data.domain.gettex_sessions import (
    gettex_certificate_session_active,
    gettex_closed_day_last_session_close,
    gettex_last_session_bid,
)
from app.features.market_data.persistence.instruments import MarketDataInstrumentModel
from app.features.market_data.persistence.models import (
    DailyPriceModel,
    ProviderInstrumentMappingModel,
    WarrantProviderMappingModel,
)
from app.features.market_data.persistence.quote_identity import (
    QuoteIdentity,
    read_quote_identity,
)
from app.features.market_data.service.errors import MarketDataError, MarketDataRateLimitError
from app.features.market_data.service.gettex_discovery import discover_gettex_route
from app.features.market_data.service.held_reference import read_held_reference
from app.features.market_data.service.held_stocks import (
    HeldStockDiscovery,
    held_import_issue,
    stock_catalog_proof,
    valid_eod_dates,
)
from app.features.market_data.service.issuer_discovery import discover_issuer_route
from app.features.market_data.service.quote_suitability import (
    assess_indicative_rule_quote,
)
from app.features.market_data.service.reference_market_data import (
    ReferenceMappingExpectation,
)
from app.features.market_data.service.refresh_catalog import (
    ISSUER_PROVIDERS,
    RefreshInstrument,
    read_catalog,
    read_gettex_setup_requests,
    read_issuer_route_groups,
)
from app.features.market_data.service.refresh_diagnostics import (
    exception_reason,
    job_diagnostics,
    safe_reason,
)
from app.features.market_data.service.refresh_discovery import discover_underlying
from app.features.market_data.service.source_reconciliation import (
    reconcile_warrant_positions,
)
from app.features.market_data.service.types import (
    DailyPriceRequest,
    WarrantQuoteRequest,
)
from app.features.position_monitoring.service.product_valuation import (
    DEFAULT_MAX_PRODUCT_QUOTE_AGE_SECONDS,
)
from app.features.position_monitoring.service.quote_runtime import (
    build_warrant_quote_resolver,
)
from app.features.product.domain.models import WarrantLifecycle
from app.features.product.persistence.models import (
    GettexSetupRequestModel,
    WarrantListingModel,
)
from app.providers.frankfurt_quotes.configure import (
    configure_warrant as configure_frankfurt,
)
from app.providers.frankfurt_quotes.schema import FrankfurtSourceError
from app.providers.issuer_pages import (
    DiscoveryDeferred,
    IssuerHttpError,
    IssuerPageClient,
    provider_for_issuer,
)
from app.providers.issuer_rendered import RenderedPageError
from app.providers.vontobel_markets.configure import VontobelSetupBlocked
from app.providers.vontobel_markets.configure import (
    configure_warrant as configure_vontobel,
)
from app.providers.vontobel_markets.issuer import supports_issuer_probe

if TYPE_CHECKING:
    from app.core.di import ApplicationContainer

logger = logging.getLogger(__name__)


class RefreshLane(StrEnum):
    WARRANTS = "WARRANTS"
    ISSUER_QUOTES = "ISSUER_QUOTES"
    WARRANT_DISCOVERY = "WARRANT_DISCOVERY"
    ISSUER_DISCOVERY = "ISSUER_DISCOVERY"
    UNDERLYINGS = "UNDERLYINGS"


_DIRECT_QUOTE_SOURCES = ISSUER_PROVIDERS | {MarketDataProvider.VONTOBEL_MARKETS}
_GETTEX_BAD_ASK = "GETTEX_ROW_ASK_NOT_POSITIVE"
_GETTEX_WINDOW_SECONDS = 15 * 60
_REUSABLE_QUOTE_SOURCES = _DIRECT_QUOTE_SOURCES | {
    MarketDataProvider.GETTEX_DELAYED,
    MarketDataProvider.BOERSE_STUTTGART_DELAYED,
}

type ScheduledJob = tuple[str, RefreshInstrument, int, Callable[[], Awaitable[dict[str, Any]]]]


def _job_lane(key: str) -> RefreshLane:
    if key.startswith("ISSUER_MAPPING:"):
        return RefreshLane.ISSUER_DISCOVERY
    if key.startswith("ISSUER_QUOTES:"):
        return RefreshLane.ISSUER_QUOTES
    if key.startswith(("FRANKFURT_MAPPING:", "VONTOBEL_MAPPING:", "GETTEX_MAPPING:")):
        return RefreshLane.WARRANT_DISCOVERY
    if key.startswith(
        (
            "EODHD_MAPPING:",
            "UNDERLYING_EOD:",
            "REFERENCE_EOD:",
            "CHART_SETUP:",
            "HELD_REFERENCE_EOD:",
        )
    ):
        return RefreshLane.UNDERLYINGS
    return RefreshLane.WARRANTS


class MarketDataRefreshRuntime:
    """One process-local job schedule; the runner owns the deployment leader lock."""

    def __init__(
        self, container: ApplicationContainer, *, timer: Callable[[], float] = monotonic
    ) -> None:
        self.container = container
        self.settings = container.settings.market_data.refresh
        self.workspace_id = self.settings.workspace_id
        self.timer = timer
        self._held_stocks = HeldStockDiscovery(timer)
        self.jobs: dict[str, dict[str, Any]] = {}
        self._due: dict[str, float] = {}
        self._scheduled_jobs: dict[str, ScheduledJob] = {}
        self._lock = asyncio.Lock()
        self._next_request = 0.0
        self._next_underlying_request = 0.0
        self._next_other_request = 0.0
        self._frankfurt_pacing = asyncio.Lock()
        self._other_pacing = asyncio.Lock()
        self._lane_tasks: dict[RefreshLane, asyncio.Task[None]] = {}
        self._current_jobs: dict[RefreshLane, str | None] = dict.fromkeys(RefreshLane)
        self._lane_errors: dict[RefreshLane, str | None] = dict.fromkeys(RefreshLane)
        self._active_jobs: dict[str, tuple[datetime, float]] = {}
        self.last_scan_at: datetime | None = None
        self.last_error: str | None = None
        self.leader = False
        self.wake = asyncio.Event()
        self._resolver = build_warrant_quote_resolver(container)
        self._stored_resolver = build_warrant_quote_resolver(container, stored_only=True)
        flights = getattr(container, "quote_flights", None)
        self._coordinated_pacing = flights is not None
        if flights is not None:
            if (
                container.frankfurt is not None
                and container.frankfurt.settings.source_mode is FrankfurtSourceMode.PUBLIC_WEBSITE
            ):
                flights.set_pacing(MarketDataProvider.FRANKFURT_QUOTES, lambda: self._pace())
            if container.vontobel is not None:
                flights.set_pacing(MarketDataProvider.VONTOBEL_MARKETS, lambda: self._pace_other())
        self._issuer_pages = IssuerPageClient(
            timer=timer, renderer_enabled=self.settings.issuer_renderer_enabled
        )

    @property
    def running(self) -> bool:
        return self._lock.locked() or any(not task.done() for task in self._lane_tasks.values())

    @property
    def current_job(self) -> str | None:
        # Compatibility with clients displaying one job. The complete status is
        # in lanes/current_jobs, since multiple lanes may be active at the same time.
        return next((job for job in self._current_jobs.values() if job is not None), None)

    def _schedule_counts(self, keys: Iterable[str], now: float) -> dict[str, int | float]:
        # Pending is a first-check counter. Completed jobs can still be due or
        # overdue; exclude work already in flight from the waiting backlog.
        waiting = [key for key in keys if key not in self._current_jobs.values()]
        overdue = [now - self._due[key] for key in waiting if self._due.get(key, now) < now]
        return {
            "due_jobs": sum(self._due.get(key, now) <= now for key in waiting),
            "overdue_jobs": len(overdue),
            "max_overdue_seconds": max(overdue, default=0.0),
            "deferred_jobs": sum(self.jobs[key]["status"] == "DEFERRED" for key in waiting),
        }

    def status(self) -> dict[str, Any]:
        now = self.timer()
        return {
            "enabled": self.settings.enabled,
            "running": self.running,
            "leader": self.leader,
            "workspace_id": self.workspace_id,
            "settings": {
                **self.settings.model_dump(mode="json"),
                "gettex_setup_enabled": self.settings.gettex_setup_enabled,
                "held_eodhd_enabled": self.settings.held_eodhd_enabled,
                "held_references_enabled": self.settings.held_references_enabled,
                "vontobel_setup_enabled": self.settings.vontobel_setup_enabled,
            },
            "last_scan_at": self.last_scan_at,
            "last_error": self.last_error
            or next(
                (error for error in self._lane_errors.values() if error is not None),
                None,
            ),
            "single_instance_only": True,
            "quote_storage": "DATABASE_LAST_SUCCESS_WITH_ORIGINAL_TIMESTAMPS",
            "underlying_price_type": "COMPLETED_EOD",
            "current_job": self.current_job,
            "current_jobs": dict(self._current_jobs),
            "scheduling_mode": "INDEPENDENT_ISSUER_EXCHANGE_DISCOVERY_UNDERLYING_LANES",
            "lanes": {
                lane.value: {
                    "running": lane in self._lane_tasks and not self._lane_tasks[lane].done(),
                    "current_job": self._current_jobs[lane],
                    "last_error": self._lane_errors[lane],
                    "pending_jobs": sum(
                        job["status"] == "PENDING"
                        for key, job in self.jobs.items()
                        if _job_lane(key) == lane
                    ),
                    **self._schedule_counts(
                        (key for key in self.jobs if _job_lane(key) == lane), now
                    ),
                }
                for lane in RefreshLane
            },
            "pending_jobs": sum(job["status"] == "PENDING" for job in self.jobs.values()),
            **self._schedule_counts(self.jobs, now),
            "jobs": [
                {
                    **job,
                    "execution": {
                        "running": key in self._active_jobs,
                        "started_at": (
                            self._active_jobs[key][0] if key in self._active_jobs else None
                        ),
                        "elapsed_seconds": (
                            round(max(0.0, now - self._active_jobs[key][1]), 3)
                            if key in self._active_jobs
                            else None
                        ),
                    },
                    "diagnostics": job.get("diagnostics", {"scope": "PROCESS_LOCAL", "checks": []}),
                }
                for key, job in self.jobs.items()
            ],
        }

    async def run_once(self, *, wait_for_completion: bool = True) -> None:
        """Refresh the catalog and dispatch each idle lane without duplicating workers.

        The leader calls with wait_for_completion=False so the next catalog scan,
        lock heartbeat and a completed lane never wait for the other lane's batch.
        Awaiting all lanes remains useful for explicit one-shot runs and tests.
        """
        if not self.settings.enabled:
            await self.stop()
            return
        if self._lock.locked():
            return
        async with self._lock:
            try:
                warrants, underlyings = await read_catalog(
                    self.container.database, self.workspace_id
                )
                issuer_ids: set[UUID] = set()
                issuer_only_ids: set[UUID] = set()
                if any(
                    getattr(self.container, name, None) is not None
                    for name in ("jpmorgan", "morganstanley")
                ):
                    issuer_ids, issuer_only_ids = await read_issuer_route_groups(
                        self.container.database, self.workspace_id
                    )
                self.last_scan_at = datetime.now(UTC)
                self.last_error = None
                schedule: list[ScheduledJob] = []
                # Each file scan can cover all pending targets for its MIC and window.
                gettex_requests = (
                    await read_gettex_setup_requests(self.container.database, self.workspace_id)
                    if self.settings.gettex_setup_enabled
                    and getattr(self.container, "gettex", None) is not None
                    else {}
                )
                gettex_isins = frozenset(gettex_requests.values())
                # The quote and discovery lanes run concurrently. Whichever
                # starts a full file first should scan for the whole workspace.
                gettex = getattr(self.container, "gettex", None)
                register = getattr(gettex, "set_pending_targets", None)
                if register is not None:
                    register(self.workspace_id, gettex_isins)
                # Refresh all active master data, including products without a position.
                for item in warrants:
                    issuer_provider = provider_for_issuer(item.issuer)
                    issuer_adapter = getattr(
                        self.container,
                        {
                            "JPMORGAN": "jpmorgan",
                            "MORGAN_STANLEY": "morganstanley",
                        }.get(issuer_provider or "", "_no_issuer"),
                        None,
                    )
                    if (
                        self.settings.auto_discover_issuer_routes
                        and issuer_adapter is not None
                        and issuer_provider is not None
                    ):
                        schedule.append(
                            (
                                f"ISSUER_MAPPING:{issuer_provider}:{item.id}",
                                item,
                                self.settings.discovery_interval_seconds,
                                partial(
                                    self._configure_issuer,
                                    item,
                                    MarketDataProvider(issuer_provider),
                                ),
                            )
                        )
                    # A user-enabled Frankfurt setup can establish the first verified
                    # quotation currency required by Vontobel. Keep Vontobel ahead of gettex.
                    if (
                        self.settings.auto_configure
                        and self.container.frankfurt is not None
                        and self.container.frankfurt.settings.source_mode
                        is FrankfurtSourceMode.PUBLIC_WEBSITE
                    ):
                        key = f"FRANKFURT_MAPPING:{item.id}"
                        schedule.append(
                            (
                                key,
                                item,
                                self.settings.discovery_interval_seconds,
                                partial(self._configure_frankfurt, item),
                            )
                        )
                    if (
                        self.settings.vontobel_setup_enabled
                        and self.container.vontobel is not None
                        and supports_issuer_probe(item.issuer)
                    ):
                        key = f"VONTOBEL_MAPPING:{item.id}"
                        schedule.append(
                            (
                                key,
                                item,
                                self.settings.discovery_interval_seconds,
                                partial(self._configure_vontobel, item),
                            )
                        )
                    if item.isin and gettex_requests.get(item.id) == item.isin:
                        schedule.append(
                            (
                                f"GETTEX_MAPPING:{item.id}:{item.isin}",
                                item,
                                self.settings.discovery_interval_seconds,
                                partial(self._configure_gettex, item, gettex_isins),
                            )
                        )
                    if item.id in issuer_ids:
                        schedule.append(
                            (
                                f"ISSUER_QUOTES:{item.id}",
                                item,
                                self.settings.warrants_interval_seconds,
                                partial(self._warrant, item, issuers_only=True),
                            )
                        )
                    if item.id not in issuer_only_ids:
                        schedule.append(
                            (
                                f"WARRANT_QUOTES:{item.id}",
                                item,
                                self.settings.warrants_interval_seconds,
                                partial(self._warrant, item),
                            )
                        )
                held_stocks = self.settings.held_eodhd_enabled
                references = held_stocks and self.settings.held_references_enabled
                for item in underlyings:
                    if item.setup_code is not None:
                        schedule.append(
                            (
                                f"CHART_SETUP:{item.setup_code}",
                                item,
                                self.settings.discovery_interval_seconds,
                                partial(self._setup_chart, item),
                            )
                        )
                        continue
                    if item.reference_id is not None:
                        schedule.append(
                            (
                                f"REFERENCE_EOD:{item.reference_id}",
                                item,
                                self.settings.underlyings_interval_seconds,
                                partial(self._reference, item),
                            )
                        )
                        continue
                    if item.listing_id is not None and (
                        self.settings.auto_configure or (held_stocks and item.held)
                    ):
                        key = f"EODHD_MAPPING:{item.id}:{item.listing_id}"
                        schedule.append(
                            (
                                key,
                                item,
                                self.settings.discovery_interval_seconds,
                                partial(self._configure_underlying, item),
                            )
                        )
                    key = f"UNDERLYING_EOD:{item.id}:{item.listing_id}"
                    schedule.append(
                        (
                            key,
                            item,
                            self.settings.underlyings_interval_seconds,
                            partial(self._underlying, item),
                        )
                    )
                    if references and item.held and item.listing_id is not None:
                        mapping_job = f"EODHD_MAPPING:{item.id}:{item.listing_id}"
                        if self.jobs.get(mapping_job, {}).get("status") != "AVAILABLE":
                            schedule.append(
                                (
                                    f"HELD_REFERENCE_EOD:{item.id}:{item.listing_id}",
                                    item,
                                    max(3600, self.settings.underlyings_interval_seconds),
                                    partial(self._stock_reference, item),
                                )
                            )
                schedule.sort(key=lambda job: not job[1].held)
                self._scheduled_jobs = {job[0]: job for job in schedule}
                self.jobs = {
                    key: {
                        "job": key,
                        "instrument_id": item.id,
                        "listing_id": item.listing_id,
                        "market_reference_id": item.reference_id,
                        "chart_setup_code": item.setup_code,
                        "name": item.name,
                        "isin": item.isin,
                        "status": "PENDING",
                        "reason": "AWAITING_FIRST_REFRESH",
                        "checked_at": None,
                        "last_success_at": None,
                        "next_run_at": None,
                        **self.jobs.get(key, {}),
                        "held": item.held,
                        "lane": _job_lane(key).value,
                    }
                    for key, item, _interval, _operation in schedule
                }
                self._due = {key: value for key, value in self._due.items() if key in self.jobs}
                for lane in RefreshLane:
                    previous = self._lane_tasks.get(lane)
                    if previous is not None and not previous.done():
                        continue
                    lane_schedule = [job for job in schedule if _job_lane(job[0]) == lane]
                    if lane is RefreshLane.WARRANT_DISCOVERY and not self.settings.auto_configure:
                        # Without Frankfurt setup, a held issuer can be checked
                        # before the first slow gettex file. Keep catalog order.
                        lane_schedule.sort(
                            key=lambda job: not (
                                job[1].held and job[0].startswith("VONTOBEL_MAPPING:")
                            )
                        )
                    if lane_schedule:
                        self._lane_tasks[lane] = asyncio.create_task(
                            self._run_lane(lane, lane_schedule),
                            name=f"market-data-{lane.value.lower()}",
                        )
                if wait_for_completion:
                    await asyncio.gather(*self._lane_tasks.values())
            except asyncio.CancelledError:
                await self.stop()
                raise
            except Exception as exc:
                await self.stop()
                self.last_error = type(exc).__name__
                logger.exception("market_data_catalog_refresh_failed")

    async def _run_lane(self, lane: RefreshLane, schedule: list[ScheduledJob]) -> None:
        self._lane_errors[lane] = None
        discoveries: dict[UUID, tuple[RefreshInstrument, datetime]] = {}
        flights = getattr(self.container, "quote_flights", None)
        with flights.owner(self) if flights is not None else nullcontext():
            try:
                for key, _item, _interval, _operation in schedule:
                    # A later catalog scan can remove queued inactive instruments.
                    current = self._scheduled_jobs.get(key)
                    if current is not None:
                        completed = await self._job(*current, catalog_job=True)
                        if lane is RefreshLane.WARRANT_DISCOVERY and completed is not None:
                            # Acknowledging a gettex setup removes its job on the
                            # next scan, possibly before this lane has drained.
                            discoveries[current[1].id] = (current[1], completed)
                        if lane in {
                            RefreshLane.WARRANTS,
                            RefreshLane.ISSUER_QUOTES,
                        } and not (self.jobs.get(key, {}).get("held", False)):
                            await self._recheck_due_held_quotes(lane)
                if discoveries:
                    await self._retry_quotes_after_discovery(discoveries)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self._lane_errors[lane] = type(exc).__name__
                logger.exception("market_data_lane_failed", extra={"lane": lane.value})

    async def _recheck_due_held_quotes(self, lane: RefreshLane) -> None:
        """Revisit due positions between catalog jobs without restarting the catalog tail.

        One finite snapshot per completed catalog job keeps both groups progressing.
        The latest catalog owns held membership; _job retains all deadlines and the
        single active job per lane, including same-cycle discovery retries.
        """
        now = self.timer()
        due = sorted(
            (self._due.get(key, 0), key)
            for key in self._scheduled_jobs
            if _job_lane(key) is lane
            and self.jobs.get(key, {}).get("held", False)
            and self._due.get(key, 0) <= now
        )
        for _deadline, key in due:
            current = self._scheduled_jobs.get(key)
            if current is not None and self.jobs.get(key, {}).get("held", False):
                await self._job(*current, catalog_job=True)

    async def _retry_quotes_after_discovery(
        self, discoveries: dict[UUID, tuple[RefreshInstrument, datetime]]
    ) -> None:
        """Retry quotes that missed a route before same-cycle discovery succeeded."""

        quote_task = self._lane_tasks.get(RefreshLane.WARRANTS)
        current_task = asyncio.current_task()
        if quote_task is not None and quote_task is not current_task and not quote_task.done():
            await quote_task

        for item, discovery_checked_at in discoveries.values():
            quote_key = f"WARRANT_QUOTES:{item.id}"
            quote_job = self.jobs.get(quote_key)
            current = self._scheduled_jobs.get(quote_key)
            if (
                quote_job is None
                or current is None
                or current[1].isin != item.isin
                or current[1].held != item.held
                or quote_job.get("isin") != item.isin
                or quote_job.get("status") != "MISSING"
                or quote_job.get("reason") != "NO_USABLE_WARRANT_QUOTE"
                or quote_job.get("retry_after_seconds") is not None
                or quote_job.get("attempted_route_count", 0) > 0
            ):
                continue

            quote_started_at = quote_job.get("started_at", quote_job.get("checked_at"))
            if quote_started_at is None or quote_started_at >= discovery_checked_at:
                continue

            self._due.pop(quote_key, None)
            await self._job(*current, catalog_job=True)

    def _release_first_daily_import(self, item: RefreshInstrument, result: dict[str, Any]) -> None:
        """Only lift the old missing-mapping deadline for this newly verified stock."""
        key = f"UNDERLYING_EOD:{item.id}:{item.listing_id}"
        scheduled = self._scheduled_jobs.get(key)
        daily = self.jobs.get(key)
        if (
            item.held
            and item.isin
            and item.listing_id is not None
            and result.get("reason") == "EODHD_MAPPING_ACTIVE"
            and result.get("mapping_id")
            and result.get("isin") == item.isin
            and scheduled is not None
            and scheduled[1].held
            and scheduled[1].isin == item.isin
            and daily is not None
            and daily.get("isin") == item.isin
            and daily.get("status") == "BLOCKED"
            and daily.get("reason") == "VALIDATED_EODHD_MAPPING_REQUIRED"
            and daily.get("retry_after_seconds") is None
        ):
            # Its ordinary job follows on the same lane. It rechecks the active
            # mapping and applies the normal provider budget and pacing.
            self._due.pop(key, None)
            daily["next_run_at"] = None

    async def stop(self) -> None:
        """Cancel and join all workers before the runner releases its leader lock."""
        tasks = tuple(self._lane_tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._lane_tasks.clear()
        flights = getattr(self.container, "quote_flights", None)
        if flights is not None:
            await flights.cancel_owner(self)

    def _gettex_minimum_delay(self) -> int:
        gettex = self.container.settings.market_data.gettex_delayed
        return max(
            _GETTEX_WINDOW_SECONDS,
            self.settings.warrants_interval_seconds,
            gettex.feed_delay_seconds,
            gettex.unavailable_retry_seconds,
        )

    def _gettex_ask_delay(
        self, interval: int, previous: dict[str, Any], completed: datetime
    ) -> int:
        """Try one later publication via the normal shared scan and strict discovery."""
        earliest = self._gettex_minimum_delay()
        # Preserve deliberately slower discovery and never accelerate repeat failures.
        if (
            earliest < interval <= 3600
            and previous.get("reason") != _GETTEX_BAD_ASK
            and previous.get("retry_after_seconds") is None
            and gettex_certificate_session_active(completed)
            and gettex_certificate_session_active(completed + timedelta(seconds=earliest))
        ):
            return earliest
        return max(interval, _GETTEX_WINDOW_SECONDS)

    def _new_gettex_hit(self, key: str, item: RefreshInstrument, interval: int) -> bool:
        """Only revisit an ordinary miss if a later shared file already contains a quote."""
        if not item.held or not item.isin or key != f"GETTEX_MAPPING:{item.id}:{item.isin}":
            return False
        job = self.jobs.get(key, {})
        checked = job.get("checked_at")
        if (
            job.get("status") != "BLOCKED"
            or job.get("reason") != "GETTEX_DISCOVERY_NO_MATCH"
            or job.get("retry_after_seconds") is not None
            or job.get("isin") != item.isin
            or checked is None
            or not self.settings.gettex_setup_enabled
            or interval > 3600
        ):
            return False
        adapter = self.container.gettex
        now = datetime.now(UTC)
        minimum = self._gettex_minimum_delay()
        return (
            adapter is not None
            and self.timer() >= self._due[key] - interval + minimum
            and now >= checked + timedelta(seconds=minimum)
            and gettex_certificate_session_active(now)
            and adapter.has_pending_hit(self.workspace_id, item.isin, checked_at=checked, as_of=now)
        )

    async def _job(
        self,
        key: str,
        item: RefreshInstrument,
        interval: int,
        operation: Callable[[], Awaitable[dict[str, Any]]],
        *,
        catalog_job: bool = False,
    ) -> datetime | None:
        """Return the completion time only for a successful run in this pass."""
        lane = _job_lane(key)
        # Discovery can retry a quote after its original lane worker finishes.
        # Rescans must leave new work due while that retry owns the quote lane.
        if self._current_jobs[lane] is not None:
            return None
        if self.timer() < self._due.get(key, 0) and not self._new_gettex_hit(key, item, interval):
            return None
        previous = self.jobs.get(key, {})
        if (
            key.startswith("GETTEX_MAPPING:")
            and previous.get("status") == "BLOCKED"
            and previous.get("reason") == _GETTEX_BAD_ASK
            and (delay := previous.get("retry_after_seconds")) is not None
            and delay < interval
            and (not item.held or not gettex_certificate_session_active(datetime.now(UTC)))
        ):
            # A rescan can drop the holding, or another job can run past the close.
            # Restore the original deadline instead of starting another interval.
            self._due[key] += interval - delay
            previous["next_run_at"] = previous["checked_at"] + timedelta(seconds=interval)
            previous.pop("retry_after_seconds")
            if self.timer() < self._due[key]:
                return None
        retry_delay: float = interval
        diagnostic_reason: str | None = None
        self._current_jobs[lane] = key
        started = self.timer()
        started_at = datetime.now(UTC)
        self._active_jobs[key] = (started_at, started)
        try:
            details = dict(await operation())
            status = details.pop("status", "AVAILABLE")
            if (
                key.startswith("EODHD_MAPPING:")
                and item.held
                and status == "BLOCKED"
                and details.get("reason") == "EODHD_QUOTA_DAY_STALE"
                and previous.get("reason") != "EODHD_QUOTA_DAY_STALE"
                and details.get("retry_after_seconds") is None
                and 300 < interval <= 3600
            ):
                # The free account read does not advance the provider's day.
                # Recheck once after cache expiry, never issue a paid reset probe.
                retry_delay = 300
                details["retry_after_seconds"] = retry_delay
            if (
                key.startswith("GETTEX_MAPPING:")
                and details.get("reason") == "GETTEX_DISCOVERY_WINDOWS_DIFFER"
                and previous.get("retry_after_seconds") is None
            ):
                # A slower MIC can miss the same publication on every hourly pass.
                # Recheck once after the normal file-miss cooldown, then resume
                # the regular interval if the publications still differ.
                gettex = self.container.settings.market_data.gettex_delayed
                cooldown = gettex.unavailable_retry_seconds
                if cooldown < interval:
                    retry_delay = cooldown
                    details["retry_after_seconds"] = cooldown
            if status == "DEFERRED" and details.get("reason") in {
                "GETTEX_MARKET_CLOSED_WAITING",
                "GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE",
                "GETTEX_DISCOVERY_LAST_SESSION_NO_MATCH",
            }:
                # No repeated probes of the same closing files during a full
                # closed day. Other source lanes and master-data jobs continue.
                retry_delay = max(retry_delay, 3600)
                details["retry_after_seconds"] = retry_delay
            if status == "DEFERRED" and details.get("reason") == "EODHD_HELD_IMPORT_RECENT":
                retry_delay = details["retry_after_seconds"]
            success_at = (
                datetime.now(UTC) if status == "AVAILABLE" else previous.get("last_success_at")
            )
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            # Never expose transport URLs or credentials in operational diagnostics.
            diagnostic_reason = exception_reason(exc)
            details = {
                "reason": (
                    safe_reason(str(exc), type(exc).__name__)
                    if isinstance(exc, (ValueError, FrankfurtSourceError))
                    else type(exc).__name__
                )
            }
            status = "ERROR"
            success_at = previous.get("last_success_at")
            if isinstance(exc, DiscoveryDeferred):
                retry_delay = exc.retry_after_seconds
                status = "DEFERRED"
                details["retry_after_seconds"] = retry_delay
                cause = safe_reason(exc.cause_reason)
                if cause is not None:
                    details["cause_reason"] = cause
            elif (
                key.startswith("GETTEX_MAPPING:")
                and isinstance(exc, MarketDataRateLimitError)
                and exc.provider == MarketDataProvider.GETTEX_DELAYED
                and str(exc) != "GETTEX_DELAYED_REQUEST_THROTTLED"
            ):
                provider_wait = exc.retry_after.total_seconds() if exc.retry_after else 0.0
                retry_delay = max(retry_delay, provider_wait)
                status = "DEFERRED"
                details = {
                    "reason": "GETTEX_DISCOVERY_RATE_LIMITED",
                    "retry_after_seconds": retry_delay,
                }
            elif (
                isinstance(exc, (IssuerHttpError, RenderedPageError))
                and exc.retry_after_seconds is not None
            ):
                if isinstance(exc, IssuerHttpError):
                    details["reason"] = exc.reason
                    diagnostic_reason = exc.reason
                # An actual failed request retains its ordinary retry policy,
                # extended only when the provider or renderer requires a longer cooldown.
                retry_delay = max(retry_delay, exc.retry_after_seconds)
                details["retry_after_seconds"] = retry_delay
            elif isinstance(exc, MarketDataError):
                # Provider-wide transport pauses also apply to initial discovery.
                # A local cooldown is not another failed HTTP request and must
                # not restart an hourly failure window for each product.
                provider_wait = exc.retry_after.total_seconds() if exc.retry_after else 0.0
                # Preserve the existing generic error label for unsafe messages,
                # while exposing bounded provider codes such as HTTP_403.
                details["reason"] = safe_reason(str(exc)) or details["reason"]
                if diagnostic_reason in {
                    "EODHD_REQUEST_THROTTLED",
                    "GETTEX_DELAYED_REQUEST_THROTTLED",
                    "VONTOBEL_REQUEST_THROTTLED",
                    "STUTTGART_REQUEST_THROTTLED",
                }:
                    status = "DEFERRED"
                    retry_delay = max(self.settings.request_spacing_seconds, provider_wait)
                    cause = safe_reason(getattr(exc, "cause_reason", None))
                    if cause is not None:
                        details["cause_reason"] = cause
                else:
                    retry_delay = max(retry_delay, provider_wait)
                if provider_wait > 0:
                    details["retry_after_seconds"] = retry_delay
            if isinstance(exc, FrankfurtSourceError) and str(exc) == "FRANKFURT_REQUEST_THROTTLED":
                # A competing API request may consume the slot after _pace().
                # No provider request failed: retry after the shared cooldown,
                # rather than waiting the full (normally hourly) discovery interval.
                retry_delay = max(
                    1.0,
                    self.settings.request_spacing_seconds,
                    self._next_request - self.timer(),
                    (
                        self.container.frankfurt.snapshots.request_delay_seconds()
                        if self.container.frankfurt is not None
                        else 0.0
                    ),
                )
                status = "DEFERRED"
                details["retry_after_seconds"] = retry_delay
        finally:
            self._current_jobs[lane] = None
            self._active_jobs.pop(key, None)
        completed = datetime.now(UTC)
        success = completed if status == "AVAILABLE" else None
        if catalog_job and key not in self.jobs:
            return success if key.startswith("GETTEX_MAPPING:") else None
        if success is not None and key.startswith("EODHD_MAPPING:"):
            self._release_first_daily_import(item, details)
            other = f"HELD_REFERENCE_EOD:{item.id}:{item.listing_id}"
            self.jobs.pop(other, None)
            self._due.pop(other, None)
            self._scheduled_jobs.pop(other, None)
        if key.startswith("HELD_REFERENCE_EOD:"):
            primary = self.jobs.get(f"EODHD_MAPPING:{item.id}:{item.listing_id}", {})
            for field in ("listing_mic", "listing_currency"):
                details.setdefault(field, primary.get(field))
        held = self.jobs.get(key, {}).get("held", item.held)
        if (
            key.startswith("GETTEX_MAPPING:")
            and held
            and status == "BLOCKED"
            and details.get("reason") == _GETTEX_BAD_ASK
            and details.get("retry_after_seconds") is None
        ):
            retry_delay = self._gettex_ask_delay(interval, previous, completed)
            if retry_delay != interval:
                details["retry_after_seconds"] = retry_delay
        self._due[key] = self.timer() + retry_delay
        self.jobs[key] = {
            "job": key,
            "instrument_id": item.id,
            "listing_id": item.listing_id,
            "market_reference_id": item.reference_id,
            "chart_setup_code": item.setup_code,
            "name": item.name,
            "isin": item.isin,
            "held": held,
            "lane": lane.value,
            "status": status,
            "checked_at": completed,
            "started_at": started_at,
            "duration_seconds": round(max(0.0, self.timer() - started), 3),
            "last_success_at": success_at,
            "next_run_at": completed + timedelta(seconds=retry_delay),
            **details,
            "diagnostics": job_diagnostics(
                previous.get("diagnostics"),
                status,
                ({**details, "reason": diagnostic_reason} if diagnostic_reason else details),
                completed,
            ),
        }

        return success

    async def _pace(self) -> None:
        async with self._frankfurt_pacing:
            delay = self._next_request - self.timer()
            if self.container.frankfurt is not None:
                delay = max(delay, self.container.frankfurt.snapshots.request_delay_seconds())
            if delay > 0:
                await asyncio.sleep(delay)
            spacing = self.settings.request_spacing_seconds
            if self.container.frankfurt is not None:
                spacing = max(spacing, self.container.frankfurt.settings.refresh_interval_seconds)
            self._next_request = self.timer() + spacing

    async def _pace_other(self) -> None:
        # Local snapshots and issuer batch streams have their own caches/limits.
        # Vontobel's public HTTP reads use a separate spacing clock.
        async with self._other_pacing:
            delay = self._next_other_request - self.timer()
            if delay > 0:
                await asyncio.sleep(delay)
            self._next_other_request = self.timer() + self.settings.request_spacing_seconds

    async def _pace_underlying(self) -> None:
        # Licensed EODHD work is independent of the public Frankfurt cooldown.
        # Adapter-internal requests still share EODHD's limiter, quota and retries.
        delay = self._next_underlying_request - self.timer()
        if delay > 0:
            await asyncio.sleep(delay)
        self._next_underlying_request = self.timer() + self.settings.request_spacing_seconds

    async def _configure_issuer(
        self, item: RefreshInstrument, provider: MarketDataProvider
    ) -> dict[str, object]:
        settings = getattr(self.container.settings.market_data, "jpmorgan", None)
        result = await discover_issuer_route(
            self.container.database,
            self._issuer_pages,
            self.workspace_id,
            item.id,
            provider,
            jpmorgan_usage_confirmed=getattr(settings, "discovery_usage_confirmed", False) is True,
        )
        if result.get("mapping_created"):
            adapter = getattr(
                self.container,
                ("jpmorgan" if provider == MarketDataProvider.JPMORGAN else "morganstanley"),
            )
            adapter.invalidate_routes()
            # Next catalog pass schedules the dedicated issuer job. No exchange-lane wait.
            self._due.pop(f"ISSUER_QUOTES:{item.id}", None)
            self.wake.set()
        if result.get("status") == "AVAILABLE" and self.settings.auto_select_position_sources:
            result["source_selection"] = await reconcile_warrant_positions(
                self.container, self.workspace_id, item.id
            )
        return result

    async def _configure_gettex(
        self, item: RefreshInstrument, discovery_isins: frozenset[str]
    ) -> dict[str, Any]:
        result = await discover_gettex_route(
            self.container,
            self.workspace_id,
            item.id,
            expected_isin=item.isin,
            discovery_isins=discovery_isins,
        )
        if result["status"] == "DEFERRED":
            # Keep the pending setup request and the scheduled-closure reason.
            # The scheduler applies its bounded retry delay to this state.
            return result
        if result["status"] not in {"CONFIGURED", "EXISTING"}:
            return {**result, "status": "BLOCKED"}
        # A concurrent identifier correction owns a new request. A crash before
        # this acknowledgement only rechecks the already configured route.
        async with self.container.database.session_context() as session:
            await session.execute(
                delete(GettexSetupRequestModel).where(
                    GettexSetupRequestModel.warrant_id == item.id,
                    GettexSetupRequestModel.isin == item.isin,
                )
            )
            await session.commit()
        return {**result, "status": "AVAILABLE"}

    async def _configure_frankfurt(self, item: RefreshInstrument) -> dict[str, Any]:
        assert self.container.frankfurt is not None
        await self._pace()
        async with self.container.database.session_context() as session:
            result = await configure_frankfurt(
                session,
                self.container.frankfurt.snapshots,
                workspace_id=self.workspace_id,
                warrant_id=item.id,
                apply=True,
            )
        return {
            "reason": "FRANKFURT_IDENTITY_VERIFIED",
            "mapping_id": result["mapping_id"],
            "warrant_listing_id": result["warrant_listing_id"],
        }

    async def _configure_vontobel(self, item: RefreshInstrument) -> dict[str, Any]:
        assert self.container.vontobel is not None
        await self._pace_other()
        try:
            async with self.container.database.session_context() as session:
                listing_id = await configure_vontobel(
                    session,
                    self.container.vontobel,
                    workspace_id=self.workspace_id,
                    warrant_id=item.id,
                )
        except VontobelSetupBlocked as exc:
            return {"status": "BLOCKED", "reason": safe_reason(str(exc), "VONTOBEL_SETUP_BLOCKED")}
        return {"reason": "ISSUER_IDENTITY_VERIFIED", "warrant_listing_id": listing_id}

    async def _warrant(
        self, item: RefreshInstrument, *, issuers_only: bool = False
    ) -> dict[str, Any]:
        selection = None
        if self.settings.auto_select_position_sources:
            selection = await reconcile_warrant_positions(
                self.container, self.workspace_id, item.id
            )
        async with self.container.database.session_context() as session:
            listings = list(
                await session.scalars(
                    select(WarrantListingModel)
                    .join(
                        TradingVenueModel,
                        TradingVenueModel.id == WarrantListingModel.trading_venue_id,
                    )
                    .where(
                        WarrantListingModel.workspace_id == self.workspace_id,
                        WarrantListingModel.warrant_id == item.id,
                        WarrantListingModel.lifecycle_status == WarrantLifecycle.ACTIVE,
                        TradingVenueModel.is_active.is_(True),
                    )
                    .order_by(WarrantListingModel.id)
                )
            )
            mappings = list(
                await session.scalars(
                    select(WarrantProviderMappingModel).where(
                        WarrantProviderMappingModel.workspace_id == self.workspace_id,
                        WarrantProviderMappingModel.warrant_listing_id.in_(
                            [listing.id for listing in listings]
                        ),
                    )
                )
            )
        observations: list[dict[str, Any]] = []
        quotes: list[dict[str, Any]] = []
        attempted_routes = 0
        reused_routes = 0
        idle_issuer_routes = 0
        deferred_closed_routes = 0
        for listing in listings:
            # No delay or network probing for an unmapped/inactive route. The
            # retained provider still performs full identity validation itself.
            providers = sorted(
                {
                    mapping.provider
                    for mapping in mappings
                    if mapping.warrant_listing_id == listing.id
                    and mapping.status == MappingStatus.ACTIVE
                    and mapping.validated_at is not None
                    and (mapping.provider in ISSUER_PROVIDERS) == issuers_only
                }
            )
            for provider in providers:
                if provider in _DIRECT_QUOTE_SOURCES and not item.held:
                    # Onboarding still discovers the route. A catalog entry alone
                    # does not justify recurring requests to its issuer.
                    idle_issuer_routes += 1
                    continue
                request = WarrantQuoteRequest(
                    self.workspace_id,
                    listing.id,
                    uuid4(),
                    datetime.now(UTC),
                    expected_currency=listing.quotation_currency_code,
                )
                identity = await self._quote_identity(request, provider)
                resolution = None
                reused = False
                closed_gettex = (
                    provider is MarketDataProvider.GETTEX_DELAYED
                    and identity is not None
                    and identity.mic in {"MUND", "MUNC"}
                    and gettex_closed_day_last_session_close(request.as_of) is not None
                )
                historical_reuse = False
                if identity is not None and provider in _REUSABLE_QUOTE_SOURCES:
                    saved = await self._stored_resolver.resolve_selected(provider.value, request)
                    observed_now = datetime.now(UTC)
                    # Reserve enough source-time freshness to reach the next
                    # refresh slot. Do not equate retrieval time with BID time
                    # or reuse an ambiguous, retained or old source observation.
                    monitoring_interval = (
                        self.container.settings.position_monitoring.interval_seconds
                    )
                    saved_quote = saved.result.data if saved.result is not None else None
                    if (
                        closed_gettex
                        and saved_quote is not None
                        and saved_quote.bid is not None
                        and saved_quote.observed_at is not None
                        and saved_quote.trading_status in {None, "UNKNOWN"}
                        and not saved_quote.refresh_error
                        and not saved_quote.retained
                        and gettex_last_session_bid(
                            observed_at=saved_quote.observed_at,
                            as_of=observed_now,
                            max_age_seconds=min(
                                DEFAULT_MAX_PRODUCT_QUOTE_AGE_SECONDS,
                                (
                                    saved_quote.max_quote_age_seconds
                                    if saved_quote.max_quote_age_seconds is not None
                                    else DEFAULT_MAX_PRODUCT_QUOTE_AGE_SECONDS
                                ),
                            ),
                        )
                    ):
                        resolution = saved
                        reused = historical_reuse = True
                        reused_routes += 1
                    elif (
                        saved.result is not None
                        and (observed_now - saved.result.retrieved_at).total_seconds()
                        < monitoring_interval
                        and assess_indicative_rule_quote(
                            saved.result,
                            identity=identity,
                            provider=provider.value,
                            now=observed_now,
                            max_age_seconds=DEFAULT_MAX_PRODUCT_QUOTE_AGE_SECONDS,
                        ).eligible
                        and assess_indicative_rule_quote(
                            saved.result,
                            identity=identity,
                            provider=provider.value,
                            now=observed_now
                            + timedelta(seconds=self.settings.warrants_interval_seconds),
                            max_age_seconds=DEFAULT_MAX_PRODUCT_QUOTE_AGE_SECONDS,
                        ).eligible
                    ):
                        resolution = saved
                        reused = True
                        reused_routes += 1
                if resolution is None:
                    if (
                        not self._coordinated_pacing
                        and provider == MarketDataProvider.FRANKFURT_QUOTES
                        and self.container.frankfurt is not None
                        and self.container.frankfurt.settings.source_mode
                        is FrankfurtSourceMode.PUBLIC_WEBSITE
                    ):
                        await self._pace()
                    elif (
                        not self._coordinated_pacing
                        and provider == MarketDataProvider.VONTOBEL_MARKETS
                        and self.container.vontobel is not None
                    ):
                        await self._pace_other()
                    attempted_routes += 1
                    resolution = await self._resolver.resolve_selected(provider.value, request)
                current_identity = await self._quote_identity(request, provider)
                # Reuse the persisted-price identity contract without changing a
                # provider interface or holding a database lock over network I/O.
                identity_details = {
                    "identity_key": identity.key if identity is not None else None,
                    "identity_verified": identity is not None and identity == current_identity,
                    "identity_changed": identity != current_identity,
                    "attempt_started_at": (
                        resolution.result.retrieved_at
                        if reused and not historical_reuse and resolution.result is not None
                        else request.as_of
                    ),
                    "attempt_completed_at": (
                        resolution.result.retrieved_at
                        if reused and not historical_reuse and resolution.result is not None
                        else datetime.now(UTC)
                    ),
                }
                for attempt in resolution.attempts:
                    observation = {**asdict(attempt), **identity_details}
                    if (
                        closed_gettex
                        and identity == current_identity
                        and (
                            historical_reuse
                            or attempt.reason == "GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE"
                            or attempt.refresh_error
                            == "GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE"
                            or (
                                attempt.status == "AVAILABLE"
                                and not attempt.refresh_error
                                and resolution.result is not None
                                and resolution.result.data is not None
                            )
                        )
                    ):
                        # Waiting is not a successful fresh quote or a failure.
                        # Preserve the returned quote and any original error.
                        observation.update(
                            status="DEFERRED",
                            reason=(
                                "GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE"
                                if attempt.reason
                                == "GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE"
                                or attempt.refresh_error
                                == "GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE"
                                else "GETTEX_MARKET_CLOSED_LAST_AVAILABLE"
                            ),
                        )
                        deferred_closed_routes += 1
                    elif reused:
                        observation["reason"] = "SAVED_FRESH_BID_REUSED"
                    observations.append(observation)
                if resolution.result is not None and resolution.result.data is not None:
                    quotes.append(
                        {
                            **asdict(resolution.result.data),
                            "provider": resolution.result.provider,
                            "retrieved_at": resolution.result.retrieved_at,
                            "quality_status": resolution.result.quality_status,
                            "cache_status": resolution.result.cache_status,
                            **identity_details,
                        }
                    )
        # The resolver can still display the previous success after a
        # transport failure. That must not advance the job's last_success_at.
        available = any(
            row["status"] == "AVAILABLE"
            and not row.get("retained")
            and not row.get("refresh_error")
            for row in observations
        )
        idle = idle_issuer_routes > 0 and not observations
        closed_wait = deferred_closed_routes > 0 and all(
            row["status"] == "DEFERRED" for row in observations
        )
        return {
            "status": (
                "AVAILABLE" if available else "DEFERRED" if idle or closed_wait else "MISSING"
            ),
            "reason": (
                "QUOTE_OBSERVATIONS_AVAILABLE"
                if available
                else (
                    "ISSUER_REFRESH_NOT_HELD"
                    if idle
                    else (
                        "GETTEX_MARKET_CLOSED_WAITING" if closed_wait else "NO_USABLE_WARRANT_QUOTE"
                    )
                )
            ),
            "source_attempts": observations,
            "quotes": quotes,
            "mappings": [
                {
                    "provider": m.provider,
                    "status": m.status,
                    "listing_id": m.warrant_listing_id,
                }
                for m in mappings
            ],
            "active_listing_count": len(listings),
            "attempted_route_count": attempted_routes,
            "reused_saved_route_count": reused_routes,
            "idle_issuer_route_count": idle_issuer_routes,
            "closed_deferred_route_count": deferred_closed_routes,
            "source_selection": selection,
        }

    async def _quote_identity(
        self, request: WarrantQuoteRequest, provider: MarketDataProvider
    ) -> QuoteIdentity | None:
        async with self.container.database.session_context() as session:
            return await read_quote_identity(session, request, provider)

    async def _configure_underlying(self, item: RefreshInstrument) -> dict[str, Any]:
        assert item.listing_id is not None
        await self._pace_underlying()
        if not self.settings.auto_configure:
            if not item.held or not self.settings.held_eodhd_enabled:
                return {"status": "BLOCKED", "reason": "HELD_STOCK_DISCOVERY_DISABLED"}
            return await discover_underlying(
                self.container, self.workspace_id, item.listing_id, held_only=self._held_stocks
            )
        return await discover_underlying(self.container, self.workspace_id, item.listing_id)

    async def _setup_chart(self, item: RefreshInstrument) -> dict[str, Any]:
        assert item.setup_code is not None
        await self._pace_underlying()
        async with self.container.chart_watchlist_service(self.workspace_id) as service:
            result = await service.configure_item(
                item.setup_code, actor=Actor(None, "Chart overview background setup")
            )
        if result.setup_status == "CONFIGURED":
            # The next scan schedules persisted price imports, without a browser request.
            self.wake.set()
        return {
            "status": "AVAILABLE" if result.setup_status == "CONFIGURED" else "BLOCKED",
            "reason": result.setup_reason or "CHART_SETUP_COMPLETE",
            "target_key": result.target_key,
        }

    async def _reference(self, item: RefreshInstrument) -> dict[str, Any]:
        if self.container.eodhd is None:
            return {"status": "BLOCKED", "reason": "EODHD_DISABLED"}
        assert item.reference_id is not None
        async with self.container.database.session_context() as session:
            mapping = await session.scalar(
                select(ProviderInstrumentMappingModel)
                .join(
                    MarketDataInstrumentModel,
                    MarketDataInstrumentModel.id
                    == ProviderInstrumentMappingModel.market_data_instrument_id,
                )
                .join(
                    ChartWatchlistMemberModel,
                    ChartWatchlistMemberModel.market_reference_id
                    == MarketDataInstrumentModel.market_reference_id,
                )
                .where(
                    ChartWatchlistMemberModel.workspace_id == self.workspace_id,
                    ChartWatchlistMemberModel.setup_completed_at.is_not(None),
                    ChartWatchlistMemberModel.verified_mapping_id
                    == ProviderInstrumentMappingModel.id,
                    ChartWatchlistMemberModel.verified_mapping_version
                    == ProviderInstrumentMappingModel.version,
                    ChartWatchlistMemberModel.verified_provider_symbol
                    == ProviderInstrumentMappingModel.provider_symbol,
                    ChartWatchlistMemberModel.verified_provider_exchange_code
                    == ProviderInstrumentMappingModel.provider_exchange_code,
                    MarketDataInstrumentModel.workspace_id == self.workspace_id,
                    MarketDataInstrumentModel.market_reference_id == item.reference_id,
                    MarketDataInstrumentModel.listing_id.is_(None),
                    ProviderInstrumentMappingModel.workspace_id == self.workspace_id,
                    ProviderInstrumentMappingModel.provider == MarketDataProvider.EODHD,
                    ProviderInstrumentMappingModel.listing_id.is_(None),
                )
            )
            if (
                mapping is None
                or mapping.status != MappingStatus.ACTIVE
                or mapping.validated_at is None
            ):
                return {
                    "status": "BLOCKED",
                    "reason": "VALIDATED_EODHD_MAPPING_REQUIRED",
                }
            last_day = await session.scalar(
                select(func.max(DailyPriceModel.trading_date)).where(
                    DailyPriceModel.workspace_id == self.workspace_id,
                    DailyPriceModel.market_data_instrument_id == mapping.market_data_instrument_id,
                    DailyPriceModel.listing_id.is_(None),
                )
            )
        await self._pace_underlying()
        end = datetime.now(UTC).date() - timedelta(days=1)
        start = (
            max(end - timedelta(days=400), last_day - timedelta(days=7))
            if last_day
            else end - timedelta(days=400)
        )
        async with self.container.reference_market_data_service() as service:
            result = await service.import_daily_prices(
                workspace_id=self.workspace_id,
                market_reference_id=item.reference_id,
                start_date=start,
                end_date=end,
                expected_mapping=ReferenceMappingExpectation(
                    mapping.id,
                    mapping.version,
                    mapping.provider_symbol,
                    mapping.provider_exchange_code,
                ),
            )
        processed = result.inserted + result.updated + result.unchanged
        return {
            "status": "AVAILABLE" if processed else "MISSING",
            "reason": ("COMPLETED_EOD_IMPORTED" if processed else "NO_COMPLETED_EOD_RETURNED"),
            "provider": MarketDataProvider.EODHD,
            "provider_identity": mapping.provider_symbol,
            "provider_exchange_code": mapping.provider_exchange_code,
            "processed": processed,
            "price_type": "EOD",
            "execution_usable": False,
        }

    async def _stock_reference(self, item: RefreshInstrument) -> dict[str, Any]:
        primary = self.jobs.get(f"EODHD_MAPPING:{item.id}:{item.listing_id}", {})
        if (
            primary.get("status") != "BLOCKED"
            or primary.get("isin") != item.isin
            or primary.get("reason")
            not in {
                "EODHD_ISIN_NOT_FOUND_ON_VENUE",
                "HELD_STOCK_VENUE_OR_CURRENCY_UNSUPPORTED",
            }
        ):
            return {"status": "BLOCKED", "reason": "EODHD_REFERENCE_PRIMARY_PRESERVED"}
        await self._pace_underlying()
        return await read_held_reference(self.container, self.workspace_id, item, self._held_stocks)

    async def _underlying(self, item: RefreshInstrument) -> dict[str, Any]:
        if self.container.eodhd is None:
            return {"status": "BLOCKED", "reason": "EODHD_DISABLED"}
        if item.listing_id is None:
            return {"status": "BLOCKED", "reason": "ACTIVE_UNDERLYING_LISTING_REQUIRED"}
        async with self.container.database.session_context() as session:
            mapping = await session.scalar(
                select(ProviderInstrumentMappingModel).where(
                    ProviderInstrumentMappingModel.workspace_id == self.workspace_id,
                    ProviderInstrumentMappingModel.listing_id == item.listing_id,
                    ProviderInstrumentMappingModel.provider == MarketDataProvider.EODHD,
                )
            )
            if (
                mapping is None
                or mapping.status != MappingStatus.ACTIVE
                or mapping.validated_at is None
            ):
                return {
                    "status": "BLOCKED",
                    "reason": "VALIDATED_EODHD_MAPPING_REQUIRED",
                }
            proof = stock_catalog_proof(mapping.validation_message)
            if proof is not None and not proof.requires_opt_in(
                held=item.held, general_enabled=self.settings.auto_configure
            ):
                proof = None
            if proof is not None:
                if not self.settings.held_eodhd_enabled or not item.held:
                    return {
                        "status": "BLOCKED",
                        "reason": "HELD_STOCK_DISCOVERY_DISABLED",
                    }
                issue = await held_import_issue(
                    session,
                    self.workspace_id,
                    mapping,
                    stock_id=item.id,
                    isin=item.isin,
                    proof=proof,
                )
                if issue:
                    return {"status": "BLOCKED", "reason": issue}
            now = datetime.now(UTC)
            dates = valid_eod_dates(mapping, now)
            if proof is not None:
                # A restart loses the monotonic timer. Only a valid receipt for
                # this mapping since validation can defer the next request.
                received = await session.scalar(
                    dates.with_only_columns(func.max(DailyPriceModel.retrieved_at))
                )
                if received is not None and received >= mapping.validated_at:
                    age = (now - received).total_seconds()
                    remaining = self.settings.underlyings_interval_seconds - age
                    if remaining > 0:
                        return {
                            "status": "DEFERRED",
                            "reason": "EODHD_HELD_IMPORT_RECENT",
                            "retry_after_seconds": remaining,
                            "execution_usable": False,
                        }
            last_day = await session.scalar(
                dates.order_by(DailyPriceModel.trading_date.desc()).limit(1)
            )
        await self._pace_underlying()
        scope: AbstractContextManager[None] = nullcontext()
        if proof is not None:
            issue = await self._held_stocks.import_issue(self.container)
            if issue:
                return {"status": "BLOCKED", "reason": issue}
            budget = self.container.eodhd.call_budget
            scope = budget.restrict_calls(self._held_stocks.charge_check(self.container))
            # Pacing and checking the account both yield to other tasks. Recheck
            # the position, original proof and mapping version in a fresh snapshot.
            async with self.container.database.session_context() as session:
                issue = await held_import_issue(
                    session,
                    self.workspace_id,
                    mapping,
                    stock_id=item.id,
                    isin=item.isin,
                    proof=proof,
                )
            if issue or not self.settings.held_eodhd_enabled:
                return {"status": "BLOCKED", "reason": issue or "HELD_STOCK_DISCOVERY_DISABLED"}
        end = datetime.now(UTC).date() - timedelta(days=1)
        start = (
            max(end - timedelta(days=400), last_day - timedelta(days=7))
            if last_day
            else end - timedelta(days=400)
        )
        with scope:
            async with self.container.daily_price_import_service() as service:
                result = await service.import_daily_prices(
                    DailyPriceRequest(
                        self.workspace_id,
                        item.listing_id,
                        mapping.id,
                        start,
                        end,
                        uuid4(),
                    )
                )
        return {
            "status": "AVAILABLE" if result.processed else "MISSING",
            "reason": (
                "COMPLETED_EOD_IMPORTED" if result.processed else "NO_COMPLETED_EOD_RETURNED"
            ),
            "provider": result.provider,
            "provider_identity": mapping.provider_symbol,
            "provider_exchange_code": mapping.provider_exchange_code,
            "retrieved_at": result.retrieved_at,
            "processed": result.processed,
            "price_type": "EOD",
            "execution_usable": False,
        }
