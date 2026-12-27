"""Conservative HTTP retry deadlines without retaining response bodies or URLs."""

import re
from datetime import datetime
from email.utils import parsedate_to_datetime

# Keep the scheduler's UTC timestamps representable even for broken headers.
MAX_RETRY_AFTER_SECONDS = 99_999_999_999.0


def retry_after_seconds(value: str | None, *, now: datetime, minimum: float = 3600.0) -> float:
    """Respect seconds and HTTP dates, retaining a minimum pause for invalid values."""
    if now.utcoffset() is None:
        raise ValueError("HTTP_COOLDOWN_CLOCK_REQUIRES_TIMEZONE")
    delay = 0.0
    raw = value.strip() if value else ""
    if re.fullmatch(r"[0-9]+", raw):
        digits = raw.lstrip("0") or "0"
        delay = float(digits) if len(digits) <= 11 else MAX_RETRY_AFTER_SECONDS
    elif raw:
        try:
            until = parsedate_to_datetime(raw)
            if until.utcoffset() is not None:
                delay = (until - now).total_seconds()
        except (ValueError, TypeError, OverflowError):
            pass
    return max(minimum, min(delay, MAX_RETRY_AFTER_SECONDS))
