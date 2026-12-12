"""Synthetic, passive review inventories: no market request or Telegram send."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import UUID, uuid4

import pytest
from sqlalchemy.dialects import postgresql

from app.core.config import Settings
from app.features.alert.domain.models import AlertSeverity, AlertStatus, AlertType
from app.features.alert.persistence.models import AlertModel
from app.features.alert.persistence.read_repository import SqlAlchemyAlertReadRepository
from app.features.alert.service.read_models import AlertView, DeliveryAttemptView, NotificationView
from app.features.alert.service.review_delivery_preview import (
    DESTINATION_KEY,
    REVIEW_ALERT_TYPES,
    build_review_delivery_preview,
)
from app.features.notification.domain.models import (
    DeliveryStatus,
    NotificationChannel,
    NotificationStatus,
)
from app.features.position_monitoring.domain.product_deadline_review import RULE_SCOPE
from app.tools import monitoring_resume

NOW = datetime(2026, 12, 12, 12, tzinfo=UTC)
POSITION = UUID("00000000-0000-4000-8000-000000000101")
TRADE = UUID("00000000-0000-4000-8000-000000000102")


def alert(*, scope: str = "INDICATIVE_ENTRY_V2") -> AlertView:
    return AlertView(
        id=uuid4(),
        position_id=POSITION,
        trade_id=TRADE,
        alert_type=AlertType.POSITION_DATA_UNAVAILABLE,
        severity=AlertSeverity.WARNING,
        rule_key=f"{scope}:synthetic-data-problem",
        reason="Synthetic missing premise",
        observed_value=None,
        threshold_value=None,
        market_data_observed_at=None,
        detected_at=NOW - timedelta(days=2),
        status=AlertStatus.OPEN,
        resolved_at=None,
        notifications=(),
        price_context={"scope": scope, "rule_version": "synthetic-preview-v1"},
    )


def notification(status: NotificationStatus = NotificationStatus.PENDING) -> NotificationView:
    return NotificationView(
        id=uuid4(),
        channel=NotificationChannel.TELEGRAM,
        destination_key=DESTINATION_KEY,
        status=status,
        created_at=NOW - timedelta(days=1),
        last_delivery=None,
    )


def preview(*alerts: AlertView, now: datetime = NOW):
    return build_review_delivery_preview(
        alerts, now=now, review_scope="INDICATIVE_ENTRY_V2", notifications_enabled=False
    )


def test_two_families_of_data_problem_remain_separate_for_same_position() -> None:
    result = preview(alert(), alert(scope=RULE_SCOPE))
    assert result.scope == "PROCESS_LOCAL_ALL_WORKSPACES"
    assert result.summary.open_episodes == 2
    assert result.summary.without_notification == 2
    assert result.families["ENTRY"].without_notification == 1
    assert result.families["DEADLINE"].without_notification == 1
    assert result.summary.oldest_detected_at == (NOW - timedelta(days=2)).isoformat()
    assert result.read_only and not result.message_sent


def test_read_time_order_and_loaded_delivery_flag_do_not_change_stored_fingerprint() -> None:
    first, second = alert(), alert(scope=RULE_SCOPE)
    before = preview(first, second)
    later = build_review_delivery_preview(
        (second, first),
        now=NOW + timedelta(minutes=15),
        review_scope="INDICATIVE_ENTRY_V2",
        notifications_enabled=True,
    )
    assert before.fingerprint == later.fingerprint
    assert before.checked_at != later.checked_at


@pytest.mark.parametrize("change", ("episode", "context", "notification", "delivery"))
def test_meaningful_stored_changes_invalidate_inventory_fingerprint(change: str) -> None:
    original = alert()
    pending = notification()
    if change == "episode":
        changed = replace(original, id=uuid4())
    elif change == "context":
        changed = replace(original, price_context={"scope": "INDICATIVE_ENTRY_V2", "unit": "NEW"})
    elif change == "notification":
        changed = replace(original, notifications=(pending,))
    else:
        original = replace(original, notifications=(pending,))
        changed = replace(
            original,
            notifications=(replace(pending, status=NotificationStatus.DELIVERED),),
        )
    assert preview(original).fingerprint != preview(changed).fingerprint


def test_pending_terminal_alerts_are_disclosed_but_not_counted_as_open_episodes() -> None:
    closed = replace(alert(), status=AlertStatus.RESOLVED, notifications=(notification(),))
    result = preview(closed)
    assert result.summary.open_episodes == result.summary.without_notification == 0
    assert result.summary.pending == result.summary.pending_terminal_alerts == 1
    assert result.items[0].alert_status == "RESOLVED"
    assert result.summary.oldest_detected_at is None
    assert preview(replace(closed, notifications=())).items == ()


def test_existing_delivery_and_failure_are_visible_without_requesting_a_new_notification() -> None:
    sent = replace(
        notification(NotificationStatus.DELIVERED),
        last_delivery=DeliveryAttemptView(
            status=DeliveryStatus.DELIVERED,
            attempted_at=NOW,
            completed_at=NOW,
            retryable=False,
            error_code=None,
            error_message="private transport message must not be copied",
        ),
    )
    result = preview(
        replace(alert(), notifications=(sent,)),
        replace(alert(scope=RULE_SCOPE), notifications=(notification(NotificationStatus.FAILED),)),
    )
    assert result.summary.delivered == result.summary.failed == 1
    assert result.summary.without_notification == 0
    assert "private transport message" not in json.dumps(asdict(result))
    assert any(item.last_delivery and item.last_delivery.completed_at for item in result.items)


@pytest.mark.parametrize("status", (NotificationStatus.DELIVERED, NotificationStatus.FAILED))
def test_terminal_other_destinations_do_not_count_as_the_default_outbox(
    status: NotificationStatus,
) -> None:
    other = replace(notification(status), destination_key="different-synthetic-destination")
    result = preview(replace(alert(), notifications=(other,)))
    assert result.summary.without_notification == 1
    assert result.summary.pending == 0
    assert "different-synthetic-destination" not in json.dumps(asdict(result))


@pytest.mark.parametrize(
    "status", (AlertStatus.OPEN, AlertStatus.RESOLVED, AlertStatus.INVALIDATED)
)
@pytest.mark.parametrize("alongside_default", (False, True))
def test_unexpected_pending_destination_fails_closed_without_revealing_the_target(
    status: AlertStatus, alongside_default: bool
) -> None:
    other = replace(notification(), destination_key="different-synthetic-destination")
    notifications = (notification(), other) if alongside_default else (other,)
    with pytest.raises(
        ValueError, match=r"^MONITORING_REVIEW_PREVIEW_UNEXPECTED_DESTINATION$"
    ) as failure:
        preview(replace(alert(), status=status, notifications=notifications))
    assert "different-synthetic-destination" not in str(failure.value)


def test_duplicates_unsupported_scope_and_naive_time_fail_closed() -> None:
    value = alert()
    with pytest.raises(ValueError, match="DUPLICATE_ALERT"):
        preview(value, value)
    with pytest.raises(ValueError, match="DUPLICATE_NOTIFICATION"):
        preview(replace(value, notifications=(notification(), notification())))
    with pytest.raises(ValueError, match="SCOPE_INVALID"):
        preview(value, now=NOW.replace(tzinfo=None))
    with pytest.raises(ValueError, match="ALERT_INVALID"):
        preview(replace(value, alert_type=AlertType.STOP_REACHED))


@pytest.mark.asyncio
async def test_repository_has_no_workspace_filter_and_bounds_the_whole_inventory() -> None:
    session = SimpleNamespace(scalars=AsyncMock(return_value=SimpleNamespace(all=lambda: [])))
    repository = SqlAlchemyAlertReadRepository(session)  # type: ignore[arg-type]
    assert (
        await repository.list_for_delivery_preview(
            alert_types=REVIEW_ALERT_TYPES,
        )
        == ()
    )
    statement = session.scalars.await_args.args[0]
    compiled = statement.compile(dialect=postgresql.dialect())
    query = str(compiled)
    assert "EXISTS" in query and "notifications.status" in query
    assert "alerts.status" in query and "workspace_id" not in query
    assert "notifications.destination_key" not in query
    assert "notifications.channel" not in query
    assert NotificationStatus.PENDING.value in compiled.params.values()
    assert 10001 in compiled.params.values()
    session.scalars.return_value = SimpleNamespace(all=lambda: [AlertModel(), AlertModel()])
    with pytest.raises(ValueError, match="TOO_LARGE"):
        await repository.list_for_delivery_preview(
            alert_types=REVIEW_ALERT_TYPES,
            limit=1,
        )


@pytest.mark.asyncio
async def test_tool_uses_one_read_only_snapshot_without_http_or_commit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings(_env_file=None)
    settings.position_monitoring.review_scope = "INDICATIVE_ENTRY_V2"
    monkeypatch.setattr(monitoring_resume, "get_settings", lambda: settings)
    session = SimpleNamespace(execute=AsyncMock(), commit=AsyncMock(), flush=AsyncMock())

    @asynccontextmanager
    async def session_context():
        yield session

    database = SimpleNamespace(session_context=session_context, dispose=AsyncMock())
    monkeypatch.setattr(monitoring_resume, "DatabaseManager", Mock(return_value=database))
    repository = SimpleNamespace(list_for_delivery_preview=AsyncMock(return_value=(alert(),)))
    monkeypatch.setattr(
        monitoring_resume, "SqlAlchemyAlertReadRepository", Mock(return_value=repository)
    )
    http = Mock(side_effect=AssertionError("No external client permitted"))
    monkeypatch.setattr(monitoring_resume.httpx, "AsyncClient", http)
    result = await monitoring_resume.review_preview()
    assert result["schema_version"] == "REVIEW_NOTIFICATION_PREVIEW_V1"
    assert result["status"] == "PREVIEW_READY" and result["message_sent"] is False
    assert str(session.execute.await_args.args[0]) == (
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
    )
    session.commit.assert_not_awaited()
    session.flush.assert_not_awaited()
    http.assert_not_called()
    database.dispose.assert_awaited_once()


@pytest.mark.asyncio
async def test_tool_does_not_open_database_for_an_unsupported_scope(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings(_env_file=None)
    settings.position_monitoring.review_scope = "DISABLED"
    monkeypatch.setattr(monitoring_resume, "get_settings", lambda: settings)
    database = Mock(side_effect=AssertionError("Must fail before database access"))
    monkeypatch.setattr(monitoring_resume, "DatabaseManager", database)
    with pytest.raises(ValueError, match="SCOPE_INVALID"):
        await monitoring_resume.review_preview()
    database.assert_not_called()
