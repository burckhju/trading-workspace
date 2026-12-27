"""HTTP wait semantics use fixed clocks and synthetic response headers only."""

from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import pytest

from app.providers.shared.http_cooldown import (
    MAX_RETRY_AFTER_SECONDS,
    retry_after_seconds,
)

NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)


@pytest.mark.parametrize("value", [None, "", "0", "-1", "garbage", "1.5", "NaN", "Infinity"])
def test_missing_invalid_or_short_retry_after_keeps_minimum(value):
    assert retry_after_seconds(value, now=NOW) == 3600


@pytest.mark.parametrize(
    "value",
    [
        "7200",
        " 007200 ",
        format_datetime(NOW + timedelta(hours=2), usegmt=True),
        format_datetime((NOW + timedelta(hours=2)).astimezone()),
    ],
)
def test_delta_seconds_and_aware_http_dates_preserve_longer_wait(value):
    assert retry_after_seconds(value, now=NOW) == 7200


@pytest.mark.parametrize("value", ["000" * 5000 + "7200", "9" * 5000, "99999999999"])
def test_unusually_long_numeric_headers_remain_bounded_and_representable(value):
    expected = 7200 if value.endswith("7200") else MAX_RETRY_AFTER_SECONDS
    seconds = retry_after_seconds(value, now=NOW)
    assert seconds == expected
    assert NOW + timedelta(seconds=seconds) > NOW


def test_past_and_timezone_missing_dates_do_not_cancel_the_minimum_pause():
    assert retry_after_seconds(format_datetime(NOW - timedelta(days=1)), now=NOW) == 3600
    assert retry_after_seconds("Sun, 27 Dec 2026 14:00:00", now=NOW) == 3600
    assert retry_after_seconds("120", now=NOW, minimum=300) == 300


def test_naive_clock_is_rejected():
    with pytest.raises(ValueError, match="HTTP_COOLDOWN_CLOCK_REQUIRES_TIMEZONE"):
        retry_after_seconds("7200", now=NOW.replace(tzinfo=None))
