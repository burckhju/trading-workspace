from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from tests.unit.backend.features.trade_position.test_application import (
    FakeQuoteSourceSelector,
    FakeUow,
    FakeWorkspaceSelections,
)

from app.core.exceptions import ApplicationError
from app.features.trade_plan.service.purchase_context import BoundPlanPurchaseContext
from app.features.trade_position.domain.enums import TradeOrigin
from app.features.trade_position.domain.models import Trade
from app.features.trade_position.service.application import TradePositionService
from app.features.trade_position.service.resolvers import ResolvedProduct

NOW = datetime(2026, 8, 17, 8, tzinfo=UTC)


def setup():
    uow = FakeUow()
    uow.executions.find_request = AsyncMock(return_value=None)
    context = BoundPlanPurchaseContext(uuid4(), uuid4(), uuid4(), uuid4(), uuid4())
    plans = SimpleNamespace(resolve=AsyncMock(return_value=context))
    products = SimpleNamespace(
        resolve=AsyncMock(
            return_value=ResolvedProduct(
                context.workspace_id, context.product_id, context.underlying_id
            )
        )
    )
    selections = FakeWorkspaceSelections()
    quotes = FakeQuoteSourceSelector()
    service = TradePositionService(
        uow=uow,
        workspace_selections=selections,
        bound_plans=plans,
        products=products,
        quote_source_selector=quotes,
    )
    payload = {
        "workspace_id": context.workspace_id,
        "trade_plan_id": context.trade_plan_id,
        "trade_plan_version_id": context.trade_plan_version_id,
        "product_id": context.product_id,
        "quantity": 7,
        "price_per_unit": Decimal("2.35"),
        "executed_at": NOW,
        "actor": uuid4(),
        "request_id": uuid4(),
    }
    return service, uow, context, plans, products, selections, quotes, payload


@pytest.mark.asyncio
async def test_two_plans_same_underlying_capture_only_their_bound_product_and_actual_price():
    service, uow, context, plans, products, selections, quotes, payload = setup()
    for product_id, plan_id, version_id in (
        (context.product_id, context.trade_plan_id, context.trade_plan_version_id),
        (uuid4(), uuid4(), uuid4()),
    ):
        bound = replace(
            context,
            product_id=product_id,
            trade_plan_id=plan_id,
            trade_plan_version_id=version_id,
        )
        plans.resolve.return_value = bound
        products.resolve.return_value = ResolvedProduct(
            context.workspace_id, product_id, context.underlying_id
        )
        trade, execution, position = await service.record_purchase_from_plan(
            **(
                payload
                | {
                    "product_id": product_id,
                    "trade_plan_id": plan_id,
                    "trade_plan_version_id": version_id,
                    "request_id": uuid4(),
                }
            )
        )
        assert trade.origin is TradeOrigin.WORKSPACE_PLAN
        assert trade.product_id == execution.product_id == position.product_id == product_id
        assert (trade.trade_plan_id, trade.trade_plan_version_id) == (
            plan_id,
            version_id,
        )
        assert trade.product_selection_id is trade.product_evaluation_id is None
        assert execution.price_per_unit == position.average_entry_price == Decimal("2.35")
        assert position.cost_basis == Decimal("16.45")
        assert execution.currency_confirmation is None
        assert execution.currency_resolution.currency_code is None
        assert execution.executed_at == NOW
        quotes.select_once.assert_awaited_with(
            workspace_id=context.workspace_id,
            position_id=position.id,
            warrant_id=product_id,
            selected_at=trade.created_at,
        )
    selections.resolve.assert_not_awaited()
    assert uow.commit.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "field", ["workspace_id", "trade_plan_id", "trade_plan_version_id", "product_id"]
)
async def test_mismatched_bound_context_cannot_silently_change_product_or_plan(field):
    service, uow, context, plans, products, _, _, payload = setup()
    plans.resolve.return_value = replace(context, **{field: uuid4()})
    with pytest.raises(ApplicationError) as error:
        await service.record_purchase_from_plan(**payload)
    assert error.value.code == "TRADE_PLAN_PRODUCT_MISMATCH"
    products.resolve.assert_not_awaited()
    uow.trades.add.assert_not_awaited()
    uow.commit.assert_not_awaited()
    uow.rollback.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["workspace_id", "product_id", "underlying_id"])
async def test_mismatched_product_scope_is_rejected(field):
    service, uow, _, _, products, _, _, payload = setup()
    products.resolve.return_value = replace(products.resolve.return_value, **{field: uuid4()})
    with pytest.raises(ApplicationError) as error:
        await service.record_purchase_from_plan(**payload)
    assert error.value.code == "TRADE_PLAN_PRODUCT_MISMATCH"
    uow.executions.add.assert_not_awaited()


@pytest.mark.asyncio
async def test_retry_reuses_exact_purchase_before_current_approval_and_never_duplicates():
    service, uow, _, plans, _, _, _, payload = setup()
    first = await service.record_purchase_from_plan(**payload)
    uow.executions.find_request.return_value = first[1]
    uow.trades.get.return_value = first[0]
    uow.positions.get_for_trade.return_value = first[2]
    plans.resolve.side_effect = AssertionError("Approval may have changed since capture")
    second = await service.record_purchase_from_plan(**payload)
    assert (second[0].id, second[1].id, second[2].id) == (
        first[0].id,
        first[1].id,
        first[2].id,
    )
    uow.executions.add.assert_awaited_once()
    uow.commit.assert_awaited_once()
    for field in ("product_id", "trade_plan_id", "trade_plan_version_id"):
        with pytest.raises(ApplicationError) as error:
            await service.record_purchase_from_plan(**(payload | {field: uuid4()}))
        assert error.value.code == "CAPTURE_KEY_CONFLICT"


@pytest.mark.parametrize("missing", ["trade_plan_id", "trade_plan_version_id"])
def test_plan_origin_requires_complete_plan_identity(missing):
    values = {"trade_plan_id": uuid4(), "trade_plan_version_id": uuid4()}
    values[missing] = None
    with pytest.raises(ValueError, match="plan trade requires"):
        Trade(uuid4(), uuid4(), uuid4(), TradeOrigin.WORKSPACE_PLAN, NOW, uuid4(), **values)


@pytest.mark.parametrize("fabricated", ["product_selection_id", "product_evaluation_id"])
def test_plan_origin_must_not_fabricate_selection(fabricated):
    with pytest.raises(ValueError, match="plan trade requires"):
        Trade(
            uuid4(),
            uuid4(),
            uuid4(),
            TradeOrigin.WORKSPACE_PLAN,
            NOW,
            uuid4(),
            trade_plan_id=uuid4(),
            trade_plan_version_id=uuid4(),
            **{fabricated: uuid4()},
        )
