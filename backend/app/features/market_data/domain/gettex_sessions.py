"""Dated gettex certificate sessions for historical display and discovery scheduling.

This calendar describes expected venue publication, not instrument market status,
execution availability, or issuer-specific last trading times. Explicit dated
holidays and early closes must be maintained; outside the reviewed calendar no
historical session is inferred. Sources: gettex 2026/2027 trading calendars and
Börse München's 24 November 2026 year-end announcement (14:00 on 30 December).
"""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

_BERLIN = ZoneInfo("Europe/Berlin")
_HOLIDAYS = {
    2026: frozenset(
        date(2026, m, d) for m, d in ((1, 1), (4, 3), (4, 6), (5, 1), (12, 24), (12, 25), (12, 31))
    ),
    2027: frozenset(date(2027, m, d) for m, d in ((1, 1), (3, 26), (3, 29), (12, 24), (12, 31))),
}
_EARLY_CLOSES = {date(2026, 12, 30): time(14)}
GETTEX_FILE_SECONDS = 15 * 60


def _session_day(day: date) -> bool:
    return day.weekday() < 5 and day not in _HOLIDAYS[day.year]


def gettex_certificate_session_active(as_of: datetime) -> bool:
    """Allow an extra discovery attempt only inside reviewed certificate hours.

    The gettex trading-hours FAQ specifies 08:00 to 22:00 Berlin time for certificates.
    No individual product's tradability is implied.
    """
    if as_of.utcoffset() is None:
        return False
    local = as_of.astimezone(_BERLIN)
    day = local.date()
    return (
        day.year in _HOLIDAYS
        and _session_day(day)
        and time(8) <= local.time() < _EARLY_CLOSES.get(day, time(22))
    )


def gettex_closed_day_last_session_close(as_of: datetime) -> datetime | None:
    """Return the expected previous session end on verified full closure days.

    Do not guess missing calendar years or change the scan during a trading day.
    """
    if as_of.utcoffset() is None:
        return None
    today = as_of.astimezone(_BERLIN).date()
    if today.year not in _HOLIDAYS or _session_day(today):
        return None
    return _previous_close(today)


def _previous_close(today: date) -> datetime | None:
    candidate = today - timedelta(days=1)
    while candidate.year in _HOLIDAYS:
        if _session_day(candidate):
            end = _EARLY_CLOSES.get(candidate, time(22))
            return datetime.combine(candidate, end, _BERLIN).astimezone(UTC)
        candidate -= timedelta(days=1)
    return None


def gettex_closing_file_end(as_of: datetime) -> datetime | None:
    """Anchor a warrant scan outside certificate hours to a reviewed close.

    The first quarter after the close still uses the normal publication
    schedule. Once the final delayed window is due, subsequent files can
    contain other asset classes without any certificate quotations.
    """
    if as_of.utcoffset() is None:
        return None
    local = as_of.astimezone(_BERLIN)
    today = local.date()
    if today.year not in _HOLIDAYS:
        return None
    if not _session_day(today) or local.time() < time(8):
        return _previous_close(today)
    end = _EARLY_CLOSES.get(today, time(22))
    close = datetime.combine(today, end, _BERLIN).astimezone(UTC)
    return close if as_of >= close + timedelta(seconds=GETTEX_FILE_SECONDS) else None


def gettex_last_session_bid(
    *, observed_at: datetime, as_of: datetime, max_age_seconds: int
) -> bool:
    """A sufficiently late BID in the previous session, never a new quote.

    Only used for out-of-session display/reuse. The original source timestamp
    and market status are unchanged. Intraday/earlier or post-session quotes
    cannot be relabelled as the expected closing-session value.
    """
    close = gettex_closed_day_last_session_close(as_of)
    if close is None:
        # On trading days qualify only the half-open final certificate window.
        close = gettex_closing_file_end(as_of)
        if close is None or observed_at.utcoffset() is None:
            return False
        window = timedelta(seconds=min(max_age_seconds, GETTEX_FILE_SECONDS))
        return close - window <= observed_at < close
    return bool(
        close is not None
        and observed_at.utcoffset() is not None
        and close - timedelta(seconds=max_age_seconds) <= observed_at <= close
    )
