"""Date-specific cutoff and opt-in contracts, only synthetic credentials."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import SecretStr

from app.core.config.settings import TelegramSettings
from app.features.notification.domain.models import DeliveryResult, DeliveryStatus
from app.features.notification.service.daily_status import (
    _outcome,
    current_status_slot,
    run_due_daily_status,
)
from app.features.notification.service.status_formatter import format_daily_status
from app.features.operational_workspace.api.dtos import OperationalPositionsResponse

NOW = datetime(2026, 12, 30, 21, 45, tzinfo=UTC)


def settings(path: Path) -> TelegramSettings:
    return TelegramSettings(
        enabled=True,
        bot_token=SecretStr("synthetic"),
        chat_id="synthetic",
        daily_status_opt_in_file=str(path),
    )


def test_cutoff_today_is_not_gettex_early_close_or_a_common_market_close():
    assert current_status_slot(NOW - timedelta(seconds=1)) is None
    slot = current_status_slot(NOW)
    assert slot is not None
    assert slot.cutoff == NOW
    assert slot.gettex_close == datetime(2026, 12, 30, 13, tzinfo=UTC)
    body = format_daily_status(
        OperationalPositionsResponse(generated_at=NOW, positions=[]),
        cutoff=slot.cutoff,
        gettex_close=slot.gettex_close,
    )
    assert "planmäßiger Schluss 14:00" in body
    assert "kein gemeinsamer Börsenschluss" in body
    assert "Tagesimporte und Schlussabrufe nicht vollständig nachgewiesen" in body
    assert "Daten können noch ausstehen" in body
    assert "22:45:00+01:00" in body
    assert "Vorschau" not in body


@pytest.mark.parametrize(
    "value",
    [
        datetime(2026, 12, 31, 22, tzinfo=UTC),
        datetime(2027, 1, 1, 22, tzinfo=UTC),
        datetime(2027, 1, 2, 22, tzinfo=UTC),
        datetime(2028, 1, 3, 22, tzinfo=UTC),
        datetime(2026, 12, 30, 22),
    ],
)
def test_no_replay_after_closed_day_or_unknown_calendar(value):
    assert current_status_slot(value) is None


def test_explicit_opt_in_private_marker_and_revoke(tmp_path):
    path = tmp_path / "private-status"
    telegram = settings(path)
    assert not telegram.daily_status_opted_in
    path.write_text("enabled\n")
    path.chmod(0o644)
    assert not telegram.daily_status_opted_in
    path.chmod(0o600)
    assert telegram.daily_status_opted_in
    path.unlink()
    assert not telegram.daily_status_opted_in
    other = tmp_path / "other"
    other.write_text("enabled\n")
    other.chmod(0o600)
    path.symlink_to(other)
    assert not telegram.daily_status_opted_in
    assert not TelegramSettings(daily_status_enabled=True).daily_status_opted_in


async def test_default_opt_out_performs_no_database_provider_or_transport_work(tmp_path):
    database = AsyncMock()
    reader = AsyncMock()
    adapter = AsyncMock()
    await run_due_daily_status(
        database=database,
        workspace_id=uuid4(),
        settings=settings(tmp_path / "absent"),
        adapter=adapter,
        read_snapshot=reader,
        now=lambda: NOW,
    )
    database.session_context.assert_not_called()
    reader.assert_not_awaited()
    adapter.deliver.assert_not_awaited()


@pytest.mark.parametrize(
    "delivery,expected",
    [
        (
            DeliveryResult(DeliveryStatus.DELIVERED, False, provider_message_id="12"),
            ("ACCEPTED", "12", None),
        ),
        (
            DeliveryResult(DeliveryStatus.DELIVERED, False),
            ("UNCONFIRMED", None, "TELEGRAM_DELIVERY_UNKNOWN"),
        ),
        (
            DeliveryResult(DeliveryStatus.FAILED, True, error_code="TELEGRAM_HTTP_503"),
            ("UNCONFIRMED", None, "TELEGRAM_HTTP_503"),
        ),
        (
            DeliveryResult(DeliveryStatus.FAILED, True, error_code="TELEGRAM_RATE_LIMIT"),
            ("REJECTED", None, "TELEGRAM_RATE_LIMIT"),
        ),
        (
            DeliveryResult(DeliveryStatus.FAILED, True, error_code="sensitive detail"),
            ("UNCONFIRMED", None, "TELEGRAM_DELIVERY_UNKNOWN"),
        ),
    ],
)
def test_result_classifies_api_acceptance_not_user_read(delivery, expected):
    assert _outcome(delivery) == expected
