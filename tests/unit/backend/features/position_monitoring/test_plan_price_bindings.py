from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.features.position_monitoring.service.rule_prices import rule_price
from app.features.position_monitoring.service.subjects import SqlAlchemyMonitoringSubjectReader
from app.features.product.domain.models import OptionDirection
from app.features.trade_position.domain.enums import TradeManagementEventType
from app.features.trade_position.domain.models import TradeManagementEvent
from app.features.trade_position.domain.price_binding import PriceBasis, PriceBinding


@pytest.mark.asyncio
@pytest.mark.parametrize("direction", [OptionDirection.CALL, OptionDirection.PUT, None])
async def test_exact_plan_pair_falls_back_per_side_without_lending_bindings_across_events(
    direction,
):
    trade = SimpleNamespace(
        id=uuid4(),
        workspace_id=uuid4(),
        product_id=uuid4(),
        trade_plan_id=uuid4(),
        trade_plan_version_id=uuid4(),
    )
    warrant = SimpleNamespace(
        id=trade.product_id, underlying_id=uuid4(), isin=None, display_name="Test", wkn=None
    )
    opening = datetime.now(UTC)
    position = SimpleNamespace(id=uuid4(), opened_at=opening, opened_on=None)
    warrant_binding = PriceBinding(PriceBasis.WARRANT, warrant.id, "EUR")
    stock_binding = PriceBinding(PriceBasis.UNDERLYING, warrant.underlying_id, "USD")
    version = SimpleNamespace(
        id=trade.trade_plan_version_id,
        status="APPROVED",
        created_at=opening - timedelta(days=2),
        entry_valid_until=None,
        stop_price=Decimal("3.01"),
        stop_price_binding=warrant_binding.as_dict(),
    )
    plan = SimpleNamespace(warrant_id=warrant.id, underlying_id=warrant.underlying_id)
    first_target = SimpleNamespace(price=Decimal("120"), price_binding=stock_binding.as_dict())
    session = AsyncMock()
    session.execute.return_value = Mock(
        first=Mock(return_value=(version, plan, opening - timedelta(days=1), None, None))
    )
    session.scalar.side_effect = [first_target, None, None]
    session.scalars.return_value = [direction] if direction else []
    reader = SqlAlchemyMonitoringSubjectReader(session, for_rule_evaluation=True)
    reader._management_events = AsyncMock()
    reader._management_events.list_effective_for_trade.return_value = ()
    result = await reader._resolve(position, trade, warrant)
    assert result.subject is not None
    stop, target = result.subject.rules
    assert (stop.threshold, stop.price_binding, stop.binding_issue) == (
        Decimal("3.01"),
        warrant_binding,
        None,
    )
    assert (target.threshold, target.price_binding) == (Decimal("120"), stock_binding)
    if direction == OptionDirection.CALL:
        assert target.binding_issue is None
    else:
        blocked = await rule_price(
            subject=result.subject,
            rule=target,
            market_data=None,
            products=None,
            now=datetime.now(UTC),
            max_age_days=1,
        )
        assert (blocked.status, blocked.reason) == (
            "BLOCKED",
            "PLAN_UNDERLYING_RULE_DIRECTION_UNSUPPORTED",
        )

    # A legacy management override owns both the new value and its unknown binding.
    now = datetime.now(UTC)
    reader._management_events.list_effective_for_trade.return_value = (
        TradeManagementEvent(
            id=uuid4(),
            trade_id=trade.id,
            event_type=TradeManagementEventType.STOP_CHANGED,
            effective_at=now,
            recorded_at=now,
            recorded_by=uuid4(),
            numeric_value=Decimal("3.14"),
            price_binding=None,
        ),
    )
    session.scalar.side_effect = [first_target, None, None]
    updated = await reader._resolve(position, trade, warrant)
    assert updated.subject is not None
    current_stop, current_target = updated.subject.rules
    assert (current_stop.threshold, current_stop.price_binding) == (Decimal("3.14"), None)
    assert current_target == target
