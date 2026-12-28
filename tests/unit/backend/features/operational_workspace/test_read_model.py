"""Focused tests for the ephemeral operational workspace projection."""

from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.candidate.service.live_workflow import CandidateLiveWorkflow, WorkflowStep
from app.features.candidate.service.runtime_readiness import (
    RuntimeAwareCandidateLiveWorkflowService,
)
from app.features.operational_workspace.api.dtos import OperationalActionResponse
from app.features.operational_workspace.service.read_model import (
    OperationalAction,
    OperationalWorkspaceReadModel,
)


class _Rows:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def all(self) -> list[Any]:
        return self._rows


def _action(*, priority: str, occurred_at: datetime | None, suffix: str) -> OperationalAction:
    resource_id = uuid4()
    return OperationalAction(
        id=f"action:{suffix}",
        source_feature="test",
        action_type="TEST",
        priority=priority,
        state="ACTIONABLE",
        title="Test",
        detail="Test",
        resource_type="test",
        resource_id=resource_id,
        next_action="Test",
        target="/test",
        occurred_at=occurred_at,
    )


@pytest.mark.asyncio
async def test_candidate_projection_uses_authoritative_live_workflow() -> None:
    workspace_id = uuid4()
    now = datetime.now(UTC)
    ready_id = uuid4()
    blocked_id = uuid4()
    candidates = [
        SimpleNamespace(id=ready_id, created_at=now),
        SimpleNamespace(id=blocked_id, created_at=now + timedelta(seconds=1)),
    ]

    session = AsyncMock(spec=AsyncSession)
    session.scalars.return_value = _Rows(candidates)
    workflow = SimpleNamespace(
        inspect=AsyncMock(
            side_effect=[
                CandidateLiveWorkflow(
                    candidate_id=ready_id,
                    underlying_id=uuid4(),
                    as_of=now,
                    ready=True,
                    can_evaluate=True,
                    next_action=None,
                    steps=(),
                ),
                CandidateLiveWorkflow(
                    candidate_id=blocked_id,
                    underlying_id=uuid4(),
                    as_of=now,
                    ready=False,
                    can_evaluate=False,
                    next_action="ASSIGN_SECTOR",
                    steps=(
                        WorkflowStep(
                            code="SECTOR_ASSIGNMENT",
                            label="Sector assignment",
                            status="BLOCKED",
                            detail="No active sector assignment.",
                            action="ASSIGN_SECTOR",
                        ),
                    ),
                ),
            ]
        )
    )
    model = OperationalWorkspaceReadModel(
        cast(AsyncSession, session),
        cast(RuntimeAwareCandidateLiveWorkflowService, workflow),
    )

    actions = await model._candidate_actions(workspace_id)

    assert [action.priority for action in actions] == ["ACTION", "BLOCKED"]
    assert actions[0].id == f"candidate:{ready_id}:evaluation-ready"
    assert actions[1].next_action == "ASSIGN_SECTOR"
    assert all(action.target == "/candidates" for action in actions)
    assert workflow.inspect.await_count == 2


@pytest.mark.asyncio
async def test_open_alert_projection_uses_existing_alert_state() -> None:
    workspace_id = uuid4()
    now = datetime.now(UTC)
    stop_alert = SimpleNamespace(
        id=uuid4(),
        trade_id=uuid4(),
        alert_type="STOP_REACHED",
        reason="Effective stop reached.",
        detected_at=now,
    )
    target_alert = SimpleNamespace(
        id=uuid4(),
        trade_id=uuid4(),
        alert_type="TARGET_REACHED",
        reason="Target 1 reached.",
        detected_at=now + timedelta(seconds=1),
    )
    session = AsyncMock(spec=AsyncSession)
    session.execute.return_value = _Rows([(stop_alert, uuid4()), (target_alert, uuid4())])
    model = OperationalWorkspaceReadModel(cast(AsyncSession, session))

    actions = await model._alert_actions(workspace_id)

    assert [action.title for action in actions] == ["Stop erreicht", "Target erreicht"]
    assert [action.id for action in actions] == [
        f"alert:{stop_alert.id}:open",
        f"alert:{target_alert.id}:open",
    ]
    assert [action.detail for action in actions] == [stop_alert.reason, target_alert.reason]
    assert all(action.action_type == "POSITION_ALERT" for action in actions)
    assert actions[0].trade_id == stop_alert.trade_id
    assert actions[0].alert_type == "STOP_REACHED"
    assert actions[1].trade_id == target_alert.trade_id
    assert actions[1].alert_type == "TARGET_REACHED"
    assert all(action.priority == "ACTION" for action in actions)
    assert actions[0].target == f"/trade-management?trade_id={stop_alert.trade_id}"
    assert actions[1].target == f"/trade-management?trade_id={target_alert.trade_id}"
    assert [action.occurred_at for action in actions] == [
        stop_alert.detected_at,
        target_alert.detected_at,
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        ("DOCUMENTED_PRODUCT_DEADLINE_REVIEW_V1", "DEADLINE_DATA"),
        ("INDICATIVE_ENTRY_V1", "ENTRY_DATA"),
        ("INDICATIVE_ENTRY_V2", "ENTRY_DATA"),
        (None, "POSITION_DATA"),
    ],
)
async def test_data_alerts_keep_exact_trade_and_typed_review_reasons(scope, expected):
    alert = SimpleNamespace(
        id=uuid4(),
        trade_id=uuid4(),
        alert_type="POSITION_DATA_UNAVAILABLE",
        reason="Data missing",
        detected_at=datetime.now(UTC),
        price_context={"scope": scope, "data_problem_reasons": "SYNTHETIC_1,SYNTHETIC_2"},
    )
    session = AsyncMock(spec=AsyncSession)
    session.execute.return_value = _Rows([(alert, uuid4())])
    (action,) = await OperationalWorkspaceReadModel(session)._alert_actions(uuid4())
    response = OperationalActionResponse(**asdict(action)).model_dump(mode="json")
    assert response["trade_id"] == str(alert.trade_id)
    assert response["resource_id"] == str(alert.id)
    assert response["issues"] == [{"kind": expected, "reason": "SYNTHETIC_1,SYNTHETIC_2"}]
    session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_b04_alert_action_keeps_its_own_rule_label_and_existing_navigation() -> None:
    item = SimpleNamespace(
        id=uuid4(),
        trade_id=uuid4(),
        alert_type="HEBELTRADER_B04_LOSS",
        reason="Original-Geldkurs unter persönlichem Bruttoeinstand.",
        detected_at=datetime.now(UTC),
    )
    session = AsyncMock(spec=AsyncSession)
    session.execute.return_value = _Rows([(item, uuid4())])
    actions = await OperationalWorkspaceReadModel(cast(AsyncSession, session))._alert_actions(
        uuid4()
    )
    assert len(actions) == 1
    assert actions[0].title == "Hebeltrader · Verlust nach 20 Basiswertsitzungen"
    assert actions[0].detail == item.reason
    assert actions[0].target == f"/trade-management?trade_id={item.trade_id}"


@pytest.mark.asyncio
async def test_terminal_notification_failure_projection_links_to_trade_management() -> None:
    workspace_id = uuid4()
    notification_id = uuid4()
    trade_id = uuid4()
    created_at = datetime.now(UTC)
    session = AsyncMock(spec=AsyncSession)
    session.execute.return_value = _Rows(
        [(notification_id, "TELEGRAM", created_at, trade_id, uuid4(), True)]
    )
    model = OperationalWorkspaceReadModel(cast(AsyncSession, session))

    actions = await model._notification_failure_actions(workspace_id)

    assert len(actions) == 1
    action = actions[0]
    assert action.id == f"notification:{notification_id}:failed"
    assert action.action_type == "NOTIFICATION_DELIVERY_FAILURE"
    assert action.priority == "ACTION"
    assert action.title == "Benachrichtigung fehlgeschlagen"
    assert action.trade_id == trade_id
    assert "TELEGRAM" in action.detail
    assert action.target == f"/trade-management?trade_id={trade_id}"
    assert action.occurred_at == created_at


@pytest.mark.asyncio
async def test_trade_plan_review_projection_uses_only_latest_version() -> None:
    workspace_id = uuid4()
    trade_plan_id = uuid4()
    version_id = uuid4()
    created_at = datetime.now(UTC)
    session = AsyncMock(spec=AsyncSession)
    session.execute.return_value = _Rows([(trade_plan_id, version_id, 3, created_at)])
    model = OperationalWorkspaceReadModel(cast(AsyncSession, session))

    actions = await model._trade_plan_review_actions(workspace_id)

    assert len(actions) == 1
    action = actions[0]
    assert action.id == f"trade-plan:{trade_plan_id}:version:3:review"
    assert action.action_type == "TRADE_PLAN_REVIEW"
    assert action.priority == "REVIEW"
    assert action.title == "TradePlan freigeben"
    assert action.resource_id == trade_plan_id
    assert action.target == f"/trade-plans?trade_plan_id={trade_plan_id}"
    assert action.occurred_at == created_at

    statement = session.execute.await_args.args[0]
    sql = str(statement)
    assert "max(trade_plan_versions.version)" in sql
    assert "trade_plans.workspace_id" in sql


@pytest.mark.asyncio
async def test_product_selection_start_projection_requires_no_existing_run() -> None:
    workspace_id = uuid4()
    trade_plan_id = uuid4()
    version_id = uuid4()
    created_at = datetime.now(UTC)
    session = AsyncMock(spec=AsyncSession)
    product_id = uuid4()
    session.execute.return_value = _Rows([(trade_plan_id, version_id, 4, created_at, product_id)])
    model = OperationalWorkspaceReadModel(cast(AsyncSession, session))

    actions = await model._product_selection_start_actions(workspace_id)

    assert len(actions) == 1
    action = actions[0]
    assert action.id == f"trade-plan:{trade_plan_id}:version:4:product-selection-start"
    assert action.action_type == "PRODUCT_SELECTION_START"
    assert action.priority == "ACTION"
    assert action.title == "Kauf aus Tradeplan erfassen"
    assert action.product_id == product_id
    assert action.resource_id == trade_plan_id
    assert action.target == (
        f"/product-selection?trade_plan_id={trade_plan_id}&trade_plan_version_id={version_id}#purchase"
    )
    assert action.occurred_at == created_at

    statement = session.execute.await_args.args[0]
    sql = str(statement)
    assert "max(trade_plan_versions.version)" in sql
    assert "LEFT OUTER JOIN product_selection_runs" in sql
    assert "product_selection_runs.id IS NULL" in sql


@pytest.mark.asyncio
async def test_product_selection_choice_projection_requires_eligible_unselected_run() -> None:
    workspace_id = uuid4()
    run_id = uuid4()
    evaluated_at = datetime.now(UTC)
    session = AsyncMock(spec=AsyncSession)
    session.execute.return_value = _Rows([(run_id, evaluated_at)])
    model = OperationalWorkspaceReadModel(cast(AsyncSession, session))

    actions = await model._product_selection_choice_actions(workspace_id)

    assert len(actions) == 1
    action = actions[0]
    assert action.id == f"product-selection-run:{run_id}:choose-product"
    assert action.action_type == "PRODUCT_SELECTION_CHOICE"
    assert action.priority == "ACTION"
    assert action.title == "Produkt auswählen"
    assert action.resource_type == "product_selection_run"
    assert action.resource_id == run_id
    assert action.target == f"/product-selection?run_id={run_id}"
    assert action.occurred_at == evaluated_at

    statement = session.execute.await_args.args[0]
    sql = str(statement)
    assert "SELECT DISTINCT" in sql
    assert "JOIN product_evaluations" in sql
    assert "LEFT OUTER JOIN product_selections" in sql
    assert "product_selection_runs.workspace_id" in sql
    assert "product_evaluations.eligibility_status" in sql
    assert "product_selections.id IS NULL" in sql


@pytest.mark.asyncio
async def test_initial_purchase_projection_requires_selection_without_trade() -> None:
    workspace_id = uuid4()
    selection_id = uuid4()
    run_id = uuid4()
    selected_at = datetime.now(UTC)
    session = AsyncMock(spec=AsyncSession)
    session.execute.return_value = _Rows([(selection_id, run_id, selected_at, uuid4())])
    model = OperationalWorkspaceReadModel(cast(AsyncSession, session))

    actions = await model._initial_purchase_actions(workspace_id)

    assert len(actions) == 1
    action = actions[0]
    assert action.id == f"product-selection:{selection_id}:initial-buy"
    assert action.action_type == "INITIAL_PURCHASE"
    assert action.priority == "ACTION"
    assert action.title == "Kauf erfassen"
    assert action.resource_type == "product_selection"
    assert action.resource_id == selection_id
    assert action.target == f"/product-selection?run_id={run_id}"
    assert action.occurred_at == selected_at

    statement = session.execute.await_args.args[0]
    sql = str(statement)
    assert "JOIN product_selection_runs" in sql
    assert "LEFT OUTER JOIN trades" in sql
    assert "product_selection_runs.workspace_id" in sql
    assert "trades.product_selection_id" in sql
    assert "trades.id IS NULL" in sql


@pytest.mark.asyncio
async def test_open_position_projection_only_links_to_trade_management() -> None:
    workspace_id = uuid4()
    trade_id = uuid4()
    opened_at = datetime.now(UTC)
    session = AsyncMock(spec=AsyncSession)
    session.execute.return_value = _Rows([(trade_id, opened_at, uuid4())])
    model = OperationalWorkspaceReadModel(cast(AsyncSession, session))

    actions = await model._open_position_actions(workspace_id)

    assert len(actions) == 1
    action = actions[0]
    assert action.action_type == "OPEN_POSITION_MANAGEMENT"
    assert action.target == f"/trade-management?trade_id={trade_id}"
    assert action.occurred_at == opened_at


@pytest.mark.asyncio
async def test_post_trade_projection_follows_existing_review_lifecycle() -> None:
    workspace_id = uuid4()
    now = datetime.now(UTC)
    trades = [uuid4() for _ in range(6)]
    session = AsyncMock(spec=AsyncSession)
    session.execute.return_value = _Rows([(trade_id, now, uuid4()) for trade_id in trades])

    completed_a = SimpleNamespace(id=uuid4(), status="COMPLETED", completed_at=now)
    completed_b = SimpleNamespace(id=uuid4(), status="COMPLETED", completed_at=now)
    completed_c = SimpleNamespace(id=uuid4(), status="COMPLETED", completed_at=now)
    completed_d = SimpleNamespace(id=uuid4(), status="COMPLETED", completed_at=now)
    review_b = SimpleNamespace(id=uuid4())
    review_c = SimpleNamespace(id=uuid4())
    review_d = SimpleNamespace(id=uuid4())
    session.scalar.side_effect = [
        None,
        SimpleNamespace(id=uuid4(), status="ACTIVE", completed_at=None),
        completed_a,
        None,
        completed_b,
        review_b,
        SimpleNamespace(status="DRAFT"),
        completed_c,
        review_c,
        SimpleNamespace(status="FINALIZED"),
        completed_d,
        review_d,
        None,
    ]
    model = OperationalWorkspaceReadModel(cast(AsyncSession, session))

    actions = await model._post_trade_actions(workspace_id)

    assert [action.title for action in actions] == [
        "Nachbeobachtung starten",
        "Exit Review erstellen",
        "Exit Review abschließen",
        "Exit Review aktualisieren",
    ]
    assert all(action.priority == "REVIEW" for action in actions)
    assert all(action.target.startswith("/post-trade?trade_id=") for action in actions)


@pytest.mark.asyncio
async def test_list_actions_sorts_by_priority_time_then_id() -> None:
    now = datetime.now(UTC)
    model = OperationalWorkspaceReadModel(cast(AsyncSession, AsyncMock(spec=AsyncSession)))
    action_late = _action(priority="ACTION", occurred_at=now + timedelta(minutes=1), suffix="b")
    action_early = _action(priority="ACTION", occurred_at=now, suffix="a")
    review = _action(priority="REVIEW", occurred_at=now - timedelta(days=1), suffix="review")
    blocked = _action(priority="BLOCKED", occurred_at=None, suffix="blocked")
    model._candidate_actions = AsyncMock(return_value=[blocked])
    model._alert_actions = AsyncMock(return_value=[])
    model._notification_failure_actions = AsyncMock(return_value=[])
    model._trade_plan_review_actions = AsyncMock(return_value=[])
    model._product_selection_start_actions = AsyncMock(return_value=[])
    model._product_selection_choice_actions = AsyncMock(return_value=[])
    model._initial_purchase_actions = AsyncMock(return_value=[])
    model._open_position_actions = AsyncMock(return_value=[action_late, action_early])
    model._post_trade_actions = AsyncMock(return_value=[review])

    actions = await model.list_actions(workspace_id=uuid4())

    assert actions == (action_early, action_late, review, blocked)
