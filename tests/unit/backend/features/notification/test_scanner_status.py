"""No live market source or Telegram traffic in these tests."""

from datetime import UTC, date, datetime, timedelta
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.core.config.settings import TelegramSettings
from app.features.notification.service.scanner_status import (
    format_scanner_status,
    run_due_scanner_status,
    scanner_slot,
)
from app.features.scanner.gd50 import METHOD_VERSION

NOW = datetime(2027, 1, 1, 6, tzinfo=UTC)
DAY = date(2026, 12, 31)


def result(*, complete=True, stocks=True):
    return {
        "as_of": DAY.isoformat(),
        "model_version": METHOD_VERSION,
        "gd50": {
            "complete": complete,
            "benchmark_return_20": "-1.0",
            "sectors": [
                {
                    "etf": "XLV",
                    "evaluability": "VALID",
                    "selected": True,
                    "return_20": "2.5",
                    "membership_complete": stocks,
                    "expected": 4 if stocks else None,
                    "checked": 4 if stocks else 0,
                }
            ],
            "stocks": (
                [
                    {
                        "symbol": "TEST1",
                        "name": "Sample Health",
                        "status": "RECOVERY",
                        "signal_date": DAY.isoformat(),
                        "distance": "1.25",
                        "recovery": "4.5",
                    },
                    {
                        "symbol": "TEST2",
                        "name": "Sample Two",
                        "status": "CROSS_ONLY",
                        "signal_date": "2026-12-30",
                        "distance": "1.5",
                        "recovery": "2",
                    },
                    {"symbol": "MISSING", "status": "NOT_EVALUABLE"},
                ]
                if stocks
                else []
            ),
        },
    }


def test_dated_morning_slot_and_holiday_boundaries():
    slot = scanner_slot(NOW)
    assert slot and slot.market_day == DAY and slot.day == NOW.date()
    assert scanner_slot(NOW - timedelta(seconds=1)) is None
    assert scanner_slot(NOW + timedelta(hours=5)) is None
    assert scanner_slot(NOW + timedelta(days=1)) is None  # US New Year
    friday = scanner_slot(datetime(2027, 1, 9, 6, tzinfo=UTC))
    assert friday and friday.market_day == date(2027, 1, 8)
    assert scanner_slot(datetime(2028, 1, 4, 6, tzinfo=UTC)) is None
    assert scanner_slot(NOW.replace(tzinfo=None)) is None


def test_summary_separates_recovery_cross_and_unavailable():
    body = format_scanner_status(DAY, result(complete=False))
    assert "Gesundheit: +2,50 %" in body
    assert "Erholung nach Tief: 1" in body and "Nur GD50-Ausbruch: 1" in body
    assert "TEST1 Sample Health · neu" in body
    assert "TEST2 Sample Two · weiterhin im 5-Tage-Fenster" in body
    assert "MISSING" not in body
    assert "Datenlücken" in body
    with pytest.raises(ValueError):
        format_scanner_status(DAY + timedelta(days=1), result())


def test_sector_only_or_old_is_not_a_complete_negative():
    body = format_scanner_status(DAY, result(complete=False, stocks=False))
    assert "0/?" in body and "Keine frischen GD50-Treffer" not in body
    body = format_scanner_status(DAY, None, previous_day=date(2026, 12, 30))
    assert "30.12.2026" in body and "Keine Aussage zu neuen Signalen" in body


def test_private_opt_in_is_independent(tmp_path):
    scanner = tmp_path / "scanner"
    depot = tmp_path / "depot"
    config = TelegramSettings(
        enabled=True,
        bot_token="test",
        chat_id="test",
        daily_status_opt_in_file=str(depot),
        scanner_status_opt_in_file=str(scanner),
    )
    depot.write_text("enabled\n")
    depot.chmod(0o600)
    assert config.daily_status_opted_in and not config.scanner_status_opted_in
    scanner.write_text("enabled\n")
    scanner.chmod(0o600)
    assert config.scanner_status_opted_in
    depot.unlink()
    assert config.scanner_status_opted_in and not config.daily_status_opted_in
    scanner.chmod(0o644)
    assert not config.scanner_status_opted_in


async def test_default_opt_out_no_db_or_transport():
    database = AsyncMock()
    adapter = AsyncMock()
    await run_due_scanner_status(
        database=database,
        workspace_id=uuid4(),
        settings=TelegramSettings(),
        adapter=adapter,
        now=lambda: NOW,
    )
    database.session_context.assert_not_called()
    adapter.deliver.assert_not_awaited()
