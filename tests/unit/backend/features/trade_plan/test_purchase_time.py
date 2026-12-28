"""Neither capture time nor version creation time proves approval at execution."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.features.trade_plan.domain.purchase_time import ApprovalWindow

START = datetime(2026, 6, 1, 10, tzinfo=UTC)
END = START + timedelta(days=1)
WINDOW = ApprovalWindow("SUPERSEDED", START - timedelta(days=1), START, END, None)
STEP = timedelta(seconds=1)


@pytest.mark.parametrize(
    ("execution", "expected"),
    [
        (START - STEP, "BEFORE_APPROVAL"),
        (START.astimezone(ZoneInfo("Europe/Berlin")), "ORDER_UNPROVEN"),
        (START + STEP, "VALID_AT_EXECUTION"),
        (END - STEP, "VALID_AT_EXECUTION"),
        (END, "ORDER_UNPROVEN"),
        (END + STEP, "AFTER_SUPERSESSION"),
        (None, "TIME_UNKNOWN"),
        (START.replace(tzinfo=None), "TIME_UNKNOWN"),
    ],
)
def test_exact_historical_boundaries(execution, expected):
    assert WINDOW.assess(execution, None) == expected


def test_midnight_anchor_is_never_an_execution_instant():
    assert WINDOW.assess(START + STEP, START.date()) == "DATE_ONLY"
    assert WINDOW.assess(None, START.date()) == "DATE_ONLY"


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"approved_at": None}, "APPROVAL_MISSING"),
        ({"created_at": END}, "HISTORY_CONFLICT"),
        ({"status": "DRAFT"}, "HISTORY_CONFLICT"),
        ({"status": "APPROVED"}, "HISTORY_CONFLICT"),
        ({"superseded_at": START}, "HISTORY_CONFLICT"),
        ({"superseded_at": None}, "HISTORY_CONFLICT"),
        ({"superseded_at": None, "status": "APPROVED"}, "VALID_AT_EXECUTION"),
        ({"valid_until": START + STEP}, "ENTRY_EXPIRED"),
    ],
)
def test_incomplete_or_contradictory_evidence(change, expected):
    assert replace(WINDOW, **change).assess(START + 2 * STEP, None) == expected


def test_whole_local_day_requires_unique_boundaries_and_continuous_approval():
    day = datetime(2026, 3, 29, tzinfo=UTC).date()
    # Berlin advances from UTC+1 to UTC+2 on this date. The day lasts 23 hours.
    first = datetime(2026, 3, 28, 23, tzinfo=UTC)
    after = datetime(2026, 3, 29, 22, tzinfo=UTC)
    old = ApprovalWindow("SUPERSEDED", first - 2 * STEP, first - STEP, after, None)
    zone = "Europe/Berlin"
    assert old.assess(first, day, zone) == "VALID_AT_EXECUTION"
    assert old.assess(None, day, zone) == "VALID_AT_EXECUTION"
    assert old.assess(None, day, "Unknown/Zone") == "DATE_ONLY"
    assert old.assess(first + STEP, day, zone) == "HISTORY_CONFLICT"
    assert replace(old, approved_at=first).assess(None, day, zone) == "DATE_ONLY"
    assert replace(old, approved_at=first + STEP).assess(None, day, zone) == "DATE_ONLY"
    assert replace(old, superseded_at=after - STEP).assess(None, day, zone) == "DATE_ONLY"
    assert replace(old, valid_until=after - STEP).assess(None, day, zone) == "DATE_ONLY"
    assert old.assess(None, day - timedelta(days=2), zone) == "BEFORE_APPROVAL"
    assert old.assess(None, day + timedelta(days=2), zone) == "AFTER_SUPERSESSION"
