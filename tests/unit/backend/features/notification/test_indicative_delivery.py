"""Synthetic indicative delivery boundary: pause before attempt and external transport."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from tests.unit.backend.features.notification import (
    test_product_deadline_delivery as deadlines,
)
from tests.unit.backend.features.notification.test_hebeltrader_b04 import (
    NOW,
    executions,
    store_fixture,
)
from tests.unit.backend.features.position_monitoring.test_runner import Runtime

from app.features.alert.domain.models import AlertType
from app.features.notification.domain.models import DeliveryResult, DeliveryStatus
from app.features.notification.persistence.durable_delivery import (
    SqlAlchemyDurableNotificationDeliveryStore,
)
from app.features.notification.service.hebeltrader_lifecycle import (
    REVIEW_SUPPRESSION_CODES,
)
from app.features.position_monitoring.domain.indicative_policy import (
    V1_POLICY,
    V2_POLICY,
)
from app.features.position_monitoring.service import (
    indicative_entry_delivery as recheck,
)
from app.features.position_monitoring.service import runtime as runtime_module
from app.features.trade_position.persistence.repositories import (
    SqlAlchemyExecutionRecordRepository,
)

no_external_http = deadlines.no_external_http
prepare_values = deadlines.prepare_values
open_owner = deadlines.open_owner


def indicative_fixture(kind=AlertType.INDICATIVE_ENTRY_LOSS, **options):
    fixture = store_fixture(**options)
    fixture.store._review_scope = V2_POLICY.scope
    fixture.alert.alert_type = kind.value
    fixture.alert.price_context = {
        "scope": V1_POLICY.scope,
        "rule_version": V1_POLICY.version,
    }
    return fixture


@pytest.mark.parametrize("enabled,scope", [(False, V2_POLICY.scope), (True, "DISABLED")])
async def test_paused_delivery_never_rechecks_or_consumes_attempt(monkeypatch, enabled, scope):
    fixture = indicative_fixture()
    fixture.store._review_delivery_enabled = enabled
    fixture.store._review_scope = scope
    open_owner(monkeypatch, fixture)
    verify = AsyncMock(side_effect=AssertionError("Disabled delivery cannot read source premises"))
    monkeypatch.setattr(recheck, "indicative_review_delivery_problem", verify)
    prepare_values(fixture)
    result = await fixture.delivery.deliver(fixture.notification.id)
    assert result.error_code == "REVIEW_DELIVERY_DISABLED" and result.retryable
    assert fixture.notification.status == "PENDING"
    fixture.session.add.assert_not_called()
    fixture.session.commit.assert_not_awaited()
    fixture.adapter.deliver.assert_not_awaited()
    verify.assert_not_awaited()


def test_unconfigured_scope_defaults_to_disabled_and_unknown_configuration_fails_closed():
    fixture = store_fixture()
    assert fixture.store._review_scope == "DISABLED"
    with pytest.raises(ValueError, match="Unknown indicative review activation scope"):
        SqlAlchemyDurableNotificationDeliveryStore(fixture.store._database, review_scope="UNKNOWN")


@pytest.mark.parametrize("scope", ["DISABLED", V1_POLICY.scope, V2_POLICY.scope])
async def test_full_sale_is_terminal_before_current_premises_even_when_disabled(monkeypatch, scope):
    fixture = indicative_fixture()
    fixture.store._review_scope = scope
    monkeypatch.setattr(
        SqlAlchemyExecutionRecordRepository,
        "list_effective_for_trade",
        AsyncMock(return_value=executions(fixture.trade)),
    )
    verify = AsyncMock(side_effect=AssertionError("Full sale needs no current price premise"))
    monkeypatch.setattr(recheck, "indicative_review_delivery_problem", verify)
    prepare_values(fixture, None)
    result = await fixture.delivery.deliver(fixture.notification.id)
    assert result.error_code == "REVIEW_POSITION_CLOSED" and not result.retryable
    assert fixture.notification.status == "FAILED"
    assert fixture.session.add.call_args.args[0].attempt_number == 1
    fixture.adapter.deliver.assert_not_awaited()
    verify.assert_not_awaited()


@pytest.mark.parametrize("kind", [AlertType.INDICATIVE_ENTRY_LOSS, AlertType.POSITION_REVIEW_DUE])
@pytest.mark.parametrize(
    "pause_reason",
    ["REVIEW_INDICATIVE_INPUTS_UNAVAILABLE", "REVIEW_INDICATIVE_CONDITION_NOT_CURRENT"],
)
async def test_changed_or_unknown_premise_pauses_then_resumes_same_outbox_under_trade_lock(
    monkeypatch, kind, pause_reason
):
    fixture = indicative_fixture(kind)
    open_owner(monkeypatch, fixture)
    checks = []

    async def check(session, **kwargs):
        assert session is fixture.session
        assert kwargs["trade_id"] == fixture.trade.id
        assert kwargs["alert_id"] == fixture.alert.id
        assert kwargs["alert_type"] == kind.value
        assert kwargs["scope"] == V2_POLICY.scope
        assert kwargs["known_at"] == NOW
        statements = [str(call.args[0]) for call in session.scalar.call_args_list]
        assert any("trades" in statement and "FOR UPDATE" in statement for statement in statements)
        assert any(
            "notifications" in statement and "FOR UPDATE" in statement for statement in statements
        )
        fixture.adapter.deliver.assert_not_awaited()
        checks.append(kwargs)
        return pause_reason if len(checks) == 1 else None

    monkeypatch.setattr(recheck, "indicative_review_delivery_problem", check)
    prepare_values(fixture)
    paused = await fixture.delivery.deliver(fixture.notification.id)
    assert paused.error_code == pause_reason and paused.retryable
    assert pause_reason not in REVIEW_SUPPRESSION_CODES
    assert fixture.notification.status == "PENDING"
    fixture.session.add.assert_not_called()
    fixture.session.commit.assert_not_awaited()
    fixture.adapter.deliver.assert_not_awaited()

    async def external_boundary(*, body):
        assert body == fixture.notification.body
        fixture.session.commit.assert_awaited_once()
        attempt = fixture.session.add.call_args.args[0]
        assert attempt.notification_id == fixture.notification.id
        assert attempt.status == "IN_PROGRESS" and attempt.attempt_number == 1
        return DeliveryResult(status=DeliveryStatus.DELIVERED, retryable=False)

    fixture.adapter.deliver.side_effect = external_boundary
    complete = AsyncMock()
    monkeypatch.setattr(fixture.store, "complete", complete)
    prepare_values(fixture, None, None)
    delivered = await fixture.delivery.deliver(fixture.notification.id)
    assert delivered.status is DeliveryStatus.DELIVERED
    assert len(checks) == 2
    fixture.session.add.assert_called_once()
    fixture.adapter.deliver.assert_awaited_once()
    assert complete.await_args.kwargs["notification_id"] == fixture.notification.id

    fixture.notification.status = "DELIVERED"
    prepare_values(fixture)
    repeated = await fixture.delivery.deliver(fixture.notification.id)
    assert repeated.status is DeliveryStatus.DELIVERED
    assert len(checks) == 2
    fixture.session.add.assert_called_once()
    fixture.adapter.deliver.assert_awaited_once()


@pytest.mark.parametrize("reason", ["REVIEW_ALERT_RESOLVED", "REVIEW_ALERT_INVALIDATED"])
async def test_owner_resolved_or_invalid_identity_uses_existing_terminal_lifecycle(
    monkeypatch, reason
):
    fixture = indicative_fixture()
    open_owner(monkeypatch, fixture)
    monkeypatch.setattr(
        recheck, "indicative_review_delivery_problem", AsyncMock(return_value=reason)
    )
    prepare_values(fixture, 2)
    result = await fixture.delivery.deliver(fixture.notification.id)
    assert result.error_code == reason and not result.retryable
    assert fixture.notification.status == "FAILED"
    assert fixture.session.add.call_args.args[0].attempt_number == 3
    fixture.adapter.deliver.assert_not_awaited()


async def test_unknown_original_scope_is_terminal_without_reading_or_sending(
    monkeypatch,
):
    fixture = indicative_fixture()
    fixture.alert.price_context["scope"] = "UNRECOGNIZED"
    open_owner(monkeypatch, fixture)
    reader = AsyncMock(side_effect=AssertionError("Unknown scope must not read current premises"))
    monkeypatch.setattr(recheck, "read_indicative_inputs", reader)
    prepare_values(fixture, None)
    result = await fixture.delivery.deliver(fixture.notification.id)
    assert result.error_code == "REVIEW_ALERT_INVALIDATED" and not result.retryable
    assert fixture.notification.status == "FAILED"
    fixture.adapter.deliver.assert_not_awaited()
    reader.assert_not_awaited()


async def test_unreadable_snapshot_preserves_pending_without_attempt_or_transport(
    monkeypatch,
):
    fixture = indicative_fixture()
    open_owner(monkeypatch, fixture)
    monkeypatch.setattr(
        recheck,
        "indicative_review_delivery_problem",
        AsyncMock(side_effect=RuntimeError("Synthetic snapshot unavailable")),
    )
    prepare_values(fixture)
    with pytest.raises(RuntimeError, match="Synthetic snapshot unavailable"):
        await fixture.delivery.deliver(fixture.notification.id)
    assert fixture.notification.status == "PENDING"
    fixture.session.add.assert_not_called()
    fixture.session.commit.assert_not_awaited()
    fixture.adapter.deliver.assert_not_awaited()


@pytest.mark.parametrize(
    "reason",
    [
        "REVIEW_DELIVERY_DISABLED",
        "REVIEW_DEADLINE_INPUTS_UNAVAILABLE",
        "REVIEW_INDICATIVE_INPUTS_UNAVAILABLE",
        "REVIEW_INDICATIVE_CONDITION_NOT_CURRENT",
    ],
)
async def test_runtime_does_not_count_review_pause_as_delivery_or_transport_failure(
    monkeypatch, reason
):
    if reason == "REVIEW_DEADLINE_INPUTS_UNAVAILABLE":
        fixture = deadlines.deadline_fixture()
        fixture.store._deadline_delivery_enabled = True
        monkeypatch.setattr(
            deadlines.recheck, "deadline_review_delivery_problem", AsyncMock(return_value=reason)
        )
    else:
        fixture = indicative_fixture()
        if reason == "REVIEW_DELIVERY_DISABLED":
            fixture.store._review_scope = "DISABLED"
        else:
            monkeypatch.setattr(
                recheck, "indicative_review_delivery_problem", AsyncMock(return_value=reason)
            )
    open_owner(monkeypatch, fixture)
    prepare_values(fixture)
    monkeypatch.setattr(
        fixture.store,
        "list_pending_notification_page",
        AsyncMock(side_effect=[((NOW, fixture.notification.id),), ()]),
    )
    cleanup = SimpleNamespace(suppress_terminal_review_notifications=AsyncMock(return_value=0))
    stores = Mock(side_effect=[cleanup, fixture.store])
    monkeypatch.setattr(runtime_module, "SqlAlchemyDurableNotificationDeliveryStore", stores)
    monkeypatch.setattr(runtime_module, "invalidate_unbound_alerts", AsyncMock(return_value=0))
    runtime = runtime_module.PositionMonitoringRuntimeService(
        database=fixture.store._database,
        market_data=None,
        delivery_adapter=fixture.adapter,
        review_notifications_enabled=True,
        deadline_notifications_enabled=True,
        review_scope=fixture.store._review_scope,
    )
    monkeypatch.setattr(
        runtime, "_run_monitoring_cycle", AsyncMock(return_value=(await Runtime().run()).cycle)
    )
    result = await runtime.run()
    assert result.notifications_delivered == result.notification_failures == 0
    assert fixture.notification.status == "PENDING"
    fixture.session.add.assert_not_called()
    fixture.session.commit.assert_not_awaited()
    fixture.adapter.deliver.assert_not_awaited()
