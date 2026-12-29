"""Passive EODHD equity coverage on XETR and XFRA. Never used as a rule clock.

Deutsche Börse FWB trading calendars 2026 and 2027, equity hours and
Bekanntmachung zur Jahresschlussbörse 2026 (30 December), reviewed 2026-12-28.
https://cashmarket.deutsche-boerse.com/cash-de/Handel/handelskalender-und-zeiten
https://live.deutsche-boerse.com/handelszeiten
"""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.features.market_data.domain.enums import MarketDataProvider, PriceType
from app.features.market_data.domain.models import DailyPrice

_BERLIN = ZoneInfo("Europe/Berlin")
_CLOSED = {
    date(2026, 1, 1),
    date(2026, 4, 3),
    date(2026, 4, 6),
    date(2026, 5, 1),
    date(2026, 12, 24),
    date(2026, 12, 25),
    date(2026, 12, 31),
    date(2027, 1, 1),
    date(2027, 3, 26),
    date(2027, 3, 29),
    date(2027, 12, 24),
}
_HOLIDAY_TRADING = {
    date(2026, 5, 14),
    date(2026, 5, 25),
    date(2026, 6, 4),
    date(2027, 5, 6),
    date(2027, 5, 17),
    date(2027, 5, 27),
}
_YEAR_END = date(2026, 12, 30)


def _session(day: date) -> bool:
    return day.weekday() < 5 and day not in _CLOSED


def _cutoff(day: date, mic: str) -> time:
    # Stop accepting the prior day at the start of the Xetra closing auction.
    # This boundary does not assert that a new final price is already available.
    if day == _YEAR_END:
        return time(14)
    if mic == "XETR":
        return time(17, 30)
    return time(20) if day in _HOLIDAY_TRADING else time(22)


def covers_last_stock_session(price: DailyPrice, *, mic: str, now: datetime) -> bool:
    """Only recognize an exact previous session with no intervening trading day."""
    if (
        mic not in {"XFRA", "XETR"}
        or price.provider is not MarketDataProvider.EODHD
        or price.price_type is not PriceType.EOD
        or now.utcoffset() is None
        or price.retrieved_at > now
    ):
        return False
    day = price.trading_date
    local = now.astimezone(_BERLIN)
    today = local.date()
    # Special hours for the final 2027 session have not yet been verified.
    if not date(2026, 1, 1) <= day < today < date(2027, 12, 30) or not _session(day):
        return False
    # The importer requests previous dates. Reject ambiguous intraday receipts
    # even during the Xetra auction or the extended retail session.
    end = time(15) if day == _YEAR_END else time(20) if day in _HOLIDAY_TRADING else time(22)
    earliest = datetime.combine(day, end, _BERLIN)
    if not earliest <= (price.source_updated_at or price.retrieved_at) <= price.retrieved_at:
        return False
    if _session(today) and local.time() >= _cutoff(today, mic):
        return False
    previous = today - timedelta(days=1)
    while not _session(previous):
        previous -= timedelta(days=1)
    return previous == day


def previous_import_sessions(*, mic: str, today: date) -> tuple[date, ...] | None:
    """Twenty prior dates covered by this passive FWB calendar, never a V2 clock."""
    if mic not in {"XETR", "XFRA"} or today > date(2027, 12, 30):
        return None
    days: list[date] = []
    while len(days) < 20:
        if today <= date(2026, 1, 1):
            return None
        today -= timedelta(days=1)
        if _session(today):
            days.append(today)
    return tuple(reversed(days))
