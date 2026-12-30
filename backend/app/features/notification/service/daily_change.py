"""Indicative day-to-day price comparison exclusively from persisted source history."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market_data.domain.gettex_sessions import (
    GETTEX_FILE_SECONDS,
    gettex_closing_file_end,
)
from app.features.market_data.domain.review_calendars import ReviewDay
from app.features.market_data.service.review_calendars import read_xstu_original_days
from app.features.market_data.service.warrant_price_history import (
    HistoricalPricePoint,
    WarrantPriceHistory,
    include_sparcero_history,
    read_price_series,
)
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
)

if TYPE_CHECKING:
    from app.features.operational_workspace.api.dtos import OperationalPositionsResponse
    from app.features.position_monitoring.service.rule_prices import (
        CycleProductValuations,
    )

BERLIN = ZoneInfo("Europe/Berlin")


@dataclass(frozen=True, slots=True)
class PriceWindow:
    start: datetime
    end: datetime

    def includes(self, value: datetime) -> bool:
        return value.utcoffset() is not None and self.start <= value < self.end


@dataclass(frozen=True, slots=True)
class DayWindows:
    current: PriceWindow
    previous: PriceWindow
    label: str


@dataclass(frozen=True, slots=True)
class DailyPriceChange:
    percent: Decimal
    difference: Decimal
    currency: str
    current: Decimal
    current_at: datetime
    previous_at: datetime
    provider: str
    venue_mic: str
    label: str


def gettex_windows(as_of: datetime) -> DayWindows | None:
    if as_of.utcoffset() is None:
        return None
    local_day = as_of.astimezone(BERLIN).date()
    close = gettex_closing_file_end(as_of)
    previous = gettex_closing_file_end(datetime.combine(local_day, time.min, BERLIN))
    if (
        close is None
        or previous is None
        or close.astimezone(BERLIN).date() != local_day
    ):
        return None
    margin = timedelta(seconds=GETTEX_FILE_SECONDS)
    return DayWindows(
        PriceWindow(close - margin, close),
        PriceWindow(previous - margin, previous),
        "gettex-Schlussfenster BID",
    )


def _previous_session(day: date, days: tuple[ReviewDay, ...]) -> date | None:
    lookup = {item.session_date: item.status for item in days}
    if lookup.get(day) != "SESSION":
        return None
    # Do not silently skip an unknown day (including across the calendar year).
    for i in range(1, 15):
        prior = day - timedelta(days=i)
        state = lookup.get(prior)
        if state == "SESSION":
            return prior
        if state != "CLOSED":
            return None
    return None


def _day_window(day: date) -> PriceWindow:
    return PriceWindow(
        datetime.combine(day, time.min, BERLIN),
        datetime.combine(day + timedelta(days=1), time.min, BERLIN),
    )


def xstu_windows(
    as_of: datetime, days: tuple[ReviewDay, ...], *, kind: str
) -> DayWindows | None:
    if as_of.utcoffset() is None:
        return None
    today = as_of.astimezone(BERLIN).date()
    prior = _previous_session(today, days)
    if prior is None:
        return None
    if kind == "LAST_TRADE":
        label = "letzter gespeicherter Umsatz"
    elif kind == "PREVIOUS_CLOSE":
        label = "Schluss-Referenz"
    else:
        return None
    return DayWindows(_day_window(today), _day_window(prior), label)


def _single_latest(points: list[HistoricalPricePoint]) -> HistoricalPricePoint | None:
    if not points:
        return None
    latest = max(p.observed_at for p in points)
    candidates = [p for p in points if p.observed_at == latest]
    return candidates[0] if len({p.price for p in candidates}) == 1 else None


def _gettex_final_file_point(
    point: HistoricalPricePoint,
    window: PriceWindow,
    *,
    venue_mic: str,
    wkn: str | None,
) -> bool:
    evidence = point.source_file_evidence
    # The closing file arrives after the delayed window; the last quote may
    # correctly be STALE for Stop/Ziel (e.g. 901s). Only this retrospective
    # comparison can use the checked final-file evidence.
    expected_name = f"pretrade.{window.end:%Y%m%d.%H.%M}.{venue_mic.lower()}.csv.gz"
    return (
        point.status in {"TWO_SIDED_WITHIN_AGE_LIMIT", "STALE"}
        and point.verified_two_sided
        and point.quote_wkn == wkn
        and window.includes(point.observed_at)
        and evidence is not None
        and evidence.file_name == expected_name
        and evidence.window_start == window.start
        and evidence.window_end == window.end
        and evidence.instrument_result == "QUOTE_FOUND"
        and evidence.scan_completed_at == point.retrieved_at
        and window.end + timedelta(seconds=GETTEX_FILE_SECONDS) <= point.retrieved_at
        and point.captured_at is not None
        and point.retrieved_at <= point.captured_at
        and point.captured_at.astimezone(BERLIN).date()
        == window.end.astimezone(BERLIN).date()
    )


def compare_daily_prices(
    value: ProductPositionValuation,
    history: WarrantPriceHistory,
    windows: DayWindows,
    as_of: datetime,
) -> DailyPriceChange | None:
    """Never bridge a provider, listing/venue, mapping identity, currency or price kind.

    Compare two stored observations, not the current retained display or receipt
    time by itself. A displayed price must match exactly the newer observation.
    No reference value is recast as a BID and no performance vs entry is inferred.
    """
    observed = value.quote_original_bid_at or value.quote_observed_at
    current = value.reference_price
    if (
        history.truncated
        or value.quote_refresh_error
        or not value.isin
        or history.isin != value.isin
        or not value.currency
        or not value.selected_source
        or not value.quote_venue_mic
        or observed is None
        or not windows.current.includes(observed)
        or current is None
        or not current.is_finite()
        or current <= 0
    ):
        return None
    matching = []
    for series in history.series:
        if not (
            bool(series.identity_key)
            and series.provider == value.selected_source
            and series.isin == value.isin
            and series.currency == value.currency
            and series.warrant_listing_id == value.quote_listing_id
            and series.venue_mic == value.quote_venue_mic
            and series.source_mode == value.source_mode
            and series.provider_exchange_code == value.provider_exchange_code
            and series.price_kind == value.reference_price_type
        ):
            continue
        points = []
        for p in series.points:
            if (
                p.storage != "SAMPLE"  # never use retained-only quote evidence
                or not p.price.is_finite()
                or p.price <= 0
                or p.observed_at.utcoffset() is None
                or p.retrieved_at.utcoffset() is None
                or not p.observed_at <= p.retrieved_at <= as_of
            ):
                continue
            if (
                series.provider == "GETTEX_DELAYED"
                and series.price_kind == "BID"
                and series.venue_mic in {"MUND", "MUNC"}
                and series.source_mode == "OFFICIAL_DELAYED_PRETRADE"
                and series.provider_exchange_code == series.venue_mic
                and (
                    _gettex_final_file_point(
                        p, windows.current, venue_mic=series.venue_mic, wkn=value.wkn
                    )
                    or _gettex_final_file_point(
                        p, windows.previous, venue_mic=series.venue_mic, wkn=value.wkn
                    )
                )
            ) or (
                series.provider == "SPARCERO"
                and series.venue_mic == "XSTU"
                and series.price_kind in {"LAST_TRADE", "PREVIOUS_CLOSE"}
                and p.status == "REFERENCE_ONLY"
                and p.quote_time_basis == "ORIGINAL_TRADE_TIME"
            ):
                points.append(p)
        newest = _single_latest(
            [p for p in points if windows.current.includes(p.observed_at)]
        )
        if (
            newest is not None
            and newest.observed_at == observed
            and newest.price == current
        ):
            matching.append(
                (
                    newest,
                    _single_latest(
                        [p for p in points if windows.previous.includes(p.observed_at)]
                    ),
                )
            )
    # Ambiguous history may contain multiple exact-current mappings. Don't select
    # the one that happens to have a prior sample or a desirable percent change.
    if len(matching) != 1:
        return None
    newest, prior = matching[0]
    if prior is None or newest.quote_time_basis != prior.quote_time_basis:
        return None
    try:
        difference = newest.price - prior.price
        percent = (difference / prior.price * Decimal(100)).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None
    return DailyPriceChange(
        percent,
        difference,
        value.currency,
        newest.price,
        newest.observed_at,
        prior.observed_at,
        value.selected_source,
        value.quote_venue_mic,
        windows.label,
    )


async def read_daily_changes(
    session: AsyncSession,
    workspace_id: UUID,
    snapshot: OperationalPositionsResponse,
    valuations: CycleProductValuations,
) -> dict[UUID, DailyPriceChange]:
    """Use the already materialized passive display, no additional price request."""
    changes: dict[UUID, DailyPriceChange] = {}
    histories: dict[tuple[UUID, bool], WarrantPriceHistory | None] = {}
    calendars: dict[int, tuple[ReviewDay, ...] | None] = {}
    now = snapshot.generated_at
    for position in snapshot.positions:
        value = valuations.snapshot_for_trade(position.trade_id)
        if (
            value is None
            or position.product_id is None
            or value.position_id != position.position_id
            or position.market_value is None
            or position.valuation_price != value.reference_price
            or position.quote_observed_at
            != (value.quote_original_bid_at or value.quote_observed_at)
        ):
            continue
        windows = None
        if (
            value.selected_source == "GETTEX_DELAYED"
            and value.quote_venue_mic in {"MUND", "MUNC"}
            and value.reference_price_type == "BID"
        ):
            windows = gettex_windows(now)
        elif (
            value.selected_source == "SPARCERO"
            and value.quote_venue_mic == "XSTU"
            and value.reference_price_type in {"LAST_TRADE", "PREVIOUS_CLOSE"}
        ):
            today = now.astimezone(BERLIN).date()
            for year in {today.year, (today - timedelta(days=14)).year}:
                if year not in calendars:
                    try:
                        calendars[year] = await read_xstu_original_days(
                            session, workspace_id=workspace_id, year=year, known_at=now
                        )
                    except (ValueError, TypeError, KeyError):
                        calendars[year] = None
            days = tuple(
                day for yearly in calendars.values() if yearly for day in yearly
            )
            windows = xstu_windows(now, days, kind=value.reference_price_type)
        if windows is None:
            continue
        reference = value.selected_source == "SPARCERO"
        history_key = (position.product_id, reference)
        if history_key not in histories:
            history = await read_price_series(
                session, workspace_id, position.product_id, now=now, days=15
            )
            if history is not None and reference:
                history = await include_sparcero_history(session, workspace_id, history)
            histories[history_key] = history
        history = histories[history_key]
        if history is not None:
            change = compare_daily_prices(value, history, windows, now)
            if change is not None:
                changes[position.position_id] = change
    return changes
