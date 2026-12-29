"""The regular runtime commits a single logical outbox item per new price episode."""

from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from tests.unit.backend.features.notification.test_creation import Repo
from tests.unit.backend.features.position_monitoring.test_cycle import Subjects
from tests.unit.backend.features.position_monitoring.test_monitoring_application import (
    AlertRepo,
    StateRepo,
)

from app.features.alert.domain.models import AlertStatus
from app.features.position_monitoring.domain.models import (
    MonitoringRule,
    MonitoringRuleType,
    PriceObservation,
)
from app.features.position_monitoring.service import cycle, processor, runtime
from app.features.position_monitoring.service.rule_prices import RulePriceResult
from app.features.position_monitoring.service.subjects import (
    MonitoringSubject,
    MonitoringSubjectResolution,
)
from app.features.trade_position.domain.price_binding import PriceBasis, PriceBinding


@pytest.mark.parametrize("enabled", [False, True])
async def test_restart_after_gap_preserves_the_episode_and_original_delivery_permission(
    monkeypatch, enabled
):
    binding = PriceBinding(PriceBasis.WARRANT, uuid4(), "EUR")
    rule = MonitoringRule("stop", MonitoringRuleType.STOP_REACHED, Decimal("0.50"), binding)
    subject = MonitoringSubject(
        uuid4(), uuid4(), uuid4(), None, None, "SYNTHETIC", (rule,), warrant_name="Test name"
    )
    subjects = Subjects((MonitoringSubjectResolution(subject.position_id, subject),))
    states, alerts, outbox = StateRepo(), AlertRepo(), Repo()
    session = AsyncMock()
    session.scalar.return_value = subject.trade_id

    @asynccontextmanager
    async def session_context():
        yield session

    def price(seconds):
        return RulePriceResult(
            "CHECKED",
            "SYNTHETIC",
            PriceObservation(
                Decimal("0.42"),
                datetime(2026, 9, 3, 10, tzinfo=UTC) + timedelta(seconds=seconds),
                binding,
            ),
        )

    gap = RulePriceResult("BLOCKED", "SYNTHETIC_DATA_GAP")
    monkeypatch.setattr(cycle, "rule_price", AsyncMock(side_effect=[price(0), gap, price(60)]))
    monkeypatch.setattr(runtime, "SqlAlchemyMonitoringSubjectReader", lambda *a, **kw: subjects)
    monkeypatch.setattr(processor, "SqlAlchemyMonitoringRuleStateRepository", lambda s: states)
    monkeypatch.setattr(processor, "SqlAlchemyAlertRepository", lambda s: alerts)
    monkeypatch.setattr(processor, "SqlAlchemyNotificationRepository", lambda s: outbox)
    monkeypatch.setattr(runtime, "invalidate_unbound_alerts", AsyncMock(return_value=0))
    monkeypatch.setattr(
        runtime.SqlAlchemyDurableNotificationDeliveryStore,
        "suppress_terminal_review_notifications",
        AsyncMock(return_value=0),
    )
    dispatch = AsyncMock(return_value=())
    monkeypatch.setattr(runtime.DurableNotificationDeliveryService, "deliver_pending", dispatch)
    late_creation = AsyncMock()
    monkeypatch.setattr(
        runtime.PositionMonitoringRuntimeService, "_create_notification", late_creation
    )

    async def run(allow):
        return await runtime.PositionMonitoringRuntimeService(
            database=SimpleNamespace(session_context=session_context),
            market_data=None,
            delivery_adapter=AsyncMock() if allow else None,
        ).run()

    first = await run(enabled)
    assert first.cycle.alerts_created == 1
    assert first.notifications_created == len(outbox.values) == int(enabled)
    assert dispatch.await_count == int(enabled)
    alert = first.cycle.alerts[0]
    if enabled:
        assert outbox.values[0].alert_id == alert.id
        assert "Test name" in outbox.values[0].body

    blocked = await run(False)
    assert blocked.cycle.blocked_rules == 1 and blocked.cycle.alerts_resolved == 0
    assert dispatch.await_count == int(enabled)
    assert alerts.values[alert.id].status is AlertStatus.OPEN
    returned = await run(True)
    assert returned.cycle.alerts_deduplicated == 1
    assert returned.notifications_created == 0
    assert len(outbox.values) == int(enabled)
    assert states.values[subject.position_id, rule.rule_key].active_alert_id == alert.id
    assert len(alerts.values) == 1
    late_creation.assert_not_awaited()
    session.commit.assert_awaited()
    assert session.commit.await_count == 2
