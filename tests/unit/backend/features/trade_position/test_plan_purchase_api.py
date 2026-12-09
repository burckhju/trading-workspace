from dataclasses import replace
from datetime import date
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from tests.unit.backend.features.trade_position.test_rest_api import (
    NOW,
    FakeService,
    _app,
    _initial_result,
)

from app.features.trade_position.api.router import LOCAL_ACTOR_ID, WORKSPACE_ID
from app.features.trade_position.domain.currency import ExecutionCurrencyDeclaration
from app.features.trade_position.domain.enums import TradeOrigin

BASE = "/api/v1/trade-position/purchases/from-plan"


def fixture():
    service = FakeService()
    trade, execution, position = _initial_result(origin=TradeOrigin.EXTERNAL)
    trade = replace(
        trade,
        origin=TradeOrigin.WORKSPACE_PLAN,
        trade_plan_id=uuid4(),
        trade_plan_version_id=uuid4(),
    )
    service.record_purchase_from_plan = AsyncMock(return_value=(trade, execution, position))
    payload = {
        "trade_plan_id": str(trade.trade_plan_id),
        "trade_plan_version_id": str(trade.trade_plan_version_id),
        "product_id": str(trade.product_id),
        "quantity": execution.quantity,
        "price_per_unit": str(execution.price_per_unit),
        "executed_on": "2026-08-17",
        "execution_timezone": "UTC",
        "request_id": str(uuid4()),
    }
    return TestClient(_app(service)), service, payload


def test_plan_capture_transmits_exact_ids_actual_fields_and_explicit_currency():
    client, service, payload = fixture()
    payload["currency_confirmation"] = {
        "currency_code": "CHF",
        "source": "USER_CONFIRMED",
        "note": "Synthetic receipt",
    }
    response = client.post(BASE, json=payload)
    assert response.status_code == 201, response.text
    result = response.json()
    assert result["trade"]["origin"] == "WORKSPACE_PLAN"
    assert result["trade"]["product_selection_id"] is None
    assert result["trade"]["product_evaluation_id"] is None
    args = service.record_purchase_from_plan.await_args.kwargs
    for field in ("product_id", "trade_plan_id", "trade_plan_version_id", "request_id"):
        assert str(args[field]) == payload[field]
    assert args["executed_on"] == date(2026, 8, 17)
    assert args["executed_at"] == NOW.replace(hour=0)
    assert args["workspace_id"] == WORKSPACE_ID
    assert args["actor"] == LOCAL_ACTOR_ID
    assert args["currency_confirmation"] == ExecutionCurrencyDeclaration(
        currency_code="CHF", source="USER_CONFIRMED", note="Synthetic receipt"
    )
    service.record_initial_purchase.assert_not_awaited()
    service.record_external_purchase.assert_not_awaited()


def test_plan_capture_does_not_invent_a_currency_declaration():
    client, service, payload = fixture()
    assert client.post(BASE, json=payload).status_code == 201
    assert "currency_confirmation" not in service.record_purchase_from_plan.await_args.kwargs


@pytest.mark.parametrize(
    "field", ["product_id", "trade_plan_id", "trade_plan_version_id", "quantity", "price_per_unit"]
)
def test_missing_expected_identity_or_actual_values_cannot_capture(field):
    client, service, payload = fixture()
    del payload[field]
    assert client.post(BASE, json=payload).status_code == 422
    service.record_purchase_from_plan.assert_not_awaited()


@pytest.mark.parametrize("field", ["entry_price", "market_price", "product_selection_id"])
def test_plan_capture_rejects_plan_quote_and_fabricated_selection_fields(field):
    client, service, payload = fixture()
    payload[field] = "7.77"
    assert client.post(BASE, json=payload).status_code == 422
    service.record_purchase_from_plan.assert_not_awaited()
