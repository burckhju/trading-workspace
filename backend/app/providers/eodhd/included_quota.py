"""Validate the included EODHD allowance without retaining the /user response."""

import re
from datetime import date
from decimal import Decimal

from app.providers.eodhd.dto import EodhdUserDto


def _counter(value: object) -> int | None:
    # The transport decodes JSON decimal numbers as Decimal. Never round a
    # fractional unit, coerce a boolean or interpret localized number formats.
    if isinstance(value, Decimal):
        if not value.is_finite() or not 0 <= value < 10**15 or value != value.to_integral_value():
            return None
        return int(value)
    if isinstance(value, int) and not isinstance(value, bool):
        return value if 0 <= value < 10**15 else None
    if isinstance(value, str) and 1 <= len(value) <= 15 and value.isascii() and value.isdigit():
        return int(value)
    return None


def included_quota(payload: object, today: date) -> EodhdUserDto | str:
    """Return only validated counters or a non-sensitive diagnostic code."""
    if not isinstance(payload, dict):
        return "EODHD_INCLUDED_QUOTA_UNCONFIRMED"
    raw_day = payload.get("apiRequestsDate")
    if not isinstance(raw_day, str) or len(raw_day) != 10:
        return "EODHD_QUOTA_DAY_INVALID"
    try:
        day = date.fromisoformat(raw_day)
    except ValueError:
        return "EODHD_QUOTA_DAY_INVALID"
    if day.isoformat() != raw_day or day > today:
        return "EODHD_QUOTA_DAY_INVALID"
    if day < today:
        return "EODHD_QUOTA_DAY_STALE"
    used = _counter(payload.get("apiRequests"))
    if used is None:
        return "EODHD_QUOTA_USAGE_INVALID"
    limit = _counter(payload.get("dailyRateLimit"))
    if limit is None:
        return "EODHD_QUOTA_LIMIT_INVALID"
    if limit < 100_000:
        return "EODHD_QUOTA_PLAN_INSUFFICIENT"
    # Never use the DTO's default zero for a missing balance. An explicit
    # decimal zero is also unambiguous when returned as a fixed-point string.
    balance = payload.get("extraLimit")
    if isinstance(balance, str) and re.fullmatch(r"0\.0{1,13}", balance):
        balance = 0
    extra = _counter(balance)
    if extra is None:
        return "EODHD_QUOTA_EXTRA_INVALID"
    # This is a separate fallback balance. It never increases the included
    # ceiling and is never evidence that the daily allocation is exhausted.
    return EodhdUserDto(
        apiRequests=used, apiRequestsDate=day, dailyRateLimit=limit, extraLimit=extra
    )
