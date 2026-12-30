"""Reproduce the two effective rules without real holdings or provider requests."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from tests.unit.backend.features.position_monitoring.test_cycle import Subjects
from tests.unit.backend.features.position_monitoring.test_health import _daily_result
from tests.unit.backend.features.position_monitoring.test_monitoring_application import (
    AlertRepo,
    StateRepo,
)
from tests.unit.backend.features.position_monitoring.test_rule_price_binding import (
    BINDING,
    NOW,
    RULE,
    SUBJECT,
    check,
    valuation,
)

from app.features.position_monitoring.domain.models import MonitoringRuleType
from app.features.position_monitoring.service.application import PositionMonitoringService
from app.features.position_monitoring.service.cycle import PositionMonitoringCycleService
from app.features.position_monitoring.service.subjects import (
    MonitoringSubjectResolution,
    SqlAlchemyMonitoringSubjectReader,
)
from app.features.product.domain.models import OptionDirection
from app.features.trade_position.domain.enums import TradeManagementEventType
from app.features.trade_position.domain.models import TradeManagementEvent
from app.features.trade_position.domain.price_binding import PriceBasis, PriceBinding

STOCK = PriceBinding(PriceBasis.UNDERLYING, SUBJECT.underlying_id, "EUR")


def cycle(subject, market, products):
    service = PositionMonitoringService(
        states=StateRepo(), alerts=AlertRepo(), now=lambda: NOW, new_id=uuid4
    )
    return PositionMonitoringCycleService(
        subjects=Subjects((MonitoringSubjectResolution(subject.position_id, subject),)),
        processor=SimpleNamespace(process=service.evaluate),
        market_data=market,
        products=products,
        now=lambda: NOW,
        new_id=uuid4,
    )


@pytest.mark.parametrize(
    "directions,binding,expected,reason",
    [
        (["CALL"], STOCK, 2, "COMPLETED_UNDERLYING_DAILY_PRICE_CHECKED"),
        (["PUT"], STOCK, 1, "MANAGEMENT_UNDERLYING_RULE_DIRECTION_UNSUPPORTED"),
        ([], STOCK, 1, "MANAGEMENT_UNDERLYING_RULE_DIRECTION_UNSUPPORTED"),
        (["CALL", "PUT"], STOCK, 1, "MANAGEMENT_UNDERLYING_RULE_DIRECTION_UNSUPPORTED"),
        (["PUT"], BINDING, 2, "WARRANT_BID_CHECKED"),
        ([], BINDING, 2, "WARRANT_BID_CHECKED"),
        (["CALL"], None, 1, "RULE_PRICE_BASIS_UNCONFIRMED"),
        (["CALL"], replace(STOCK, instrument_id=uuid4()), 1, "RULE_INSTRUMENT_MISMATCH"),
        (["CALL"], replace(STOCK, currency="USD"), 1, "RULE_CURRENCY_MISMATCH"),
    ],
)
async def test_management_stop_cannot_borrow_plan_binding_or_disable_product_target(
    directions, binding, expected, reason
):
    session = AsyncMock()
    trade = SimpleNamespace(
        id=SUBJECT.trade_id,
        workspace_id=SUBJECT.workspace_id,
        product_id=SUBJECT.warrant_id,
        trade_plan_id=uuid4(),
        trade_plan_version_id=uuid4(),
    )
    warrant = SimpleNamespace(
        id=SUBJECT.warrant_id,
        isin=SUBJECT.warrant_isin,
        underlying_id=SUBJECT.underlying_id,
        display_name="Test",
        wkn=None,
    )
    plan = SimpleNamespace(warrant_id=warrant.id, underlying_id=warrant.underlying_id)
    version = SimpleNamespace(
        id=trade.trade_plan_version_id,
        status="APPROVED",
        created_at=NOW - timedelta(days=10),
        entry_valid_until=None,
        stop_price=Decimal("2"),
        stop_price_binding=BINDING.as_dict(),
    )
    session.execute.return_value = Mock(
        first=Mock(return_value=(version, plan, NOW - timedelta(days=9), None, None))
    )
    session.scalar.side_effect = [
        SimpleNamespace(price=Decimal("2.50"), price_binding=BINDING.as_dict()),
        SimpleNamespace(id=SUBJECT.listing_id, ticker="Test", currency_code="EUR"),
        SimpleNamespace(
            id=SUBJECT.mapping_id, provider_symbol="Test", updated_at=NOW, validated_at=NOW
        ),
    ]
    session.scalars.return_value = [OptionDirection(d) for d in directions]
    reader = SqlAlchemyMonitoringSubjectReader(session, for_rule_evaluation=True)
    reader._management_events = AsyncMock()
    event = TradeManagementEvent(
        id=uuid4(),
        trade_id=trade.id,
        event_type=TradeManagementEventType.STOP_CHANGED,
        effective_at=NOW - timedelta(days=5),
        recorded_at=NOW,
        recorded_by=uuid4(),
        numeric_value=Decimal("1.10"),
        price_binding=binding,
    )
    reader._management_events.list_effective_for_trade.return_value = (event,)
    resolved = await reader._resolve(
        SimpleNamespace(id=SUBJECT.position_id, opened_at=NOW - timedelta(days=8), opened_on=None),
        trade,
        warrant,
    )
    subject = resolved.subject
    stop, target = subject.rules
    assert (stop.threshold, stop.price_binding) == (Decimal("1.10"), binding)
    assert (target.threshold, target.price_binding) == (Decimal("2.50"), BINDING)
    products, market = AsyncMock(), AsyncMock()
    products.for_trade.return_value = valuation()
    market.get_latest_completed_daily_price.return_value = _daily_result(
        trading_date=NOW.date() - timedelta(days=1)
    )
    result = await cycle(subject, market, products).run()
    first, second = result.rule_checks
    assert first["plan_version_id"] == second["plan_version_id"] == str(version.id)
    assert first["plan_purchase_timing"] == second["plan_purchase_timing"] == "VALID_AT_EXECUTION"
    assert first["management_event_id"] == str(event.id)
    assert first["rule_origin"] == "MANAGEMENT_EVENT" and first["plan_basis"] == "WARRANT"
    assert first["reason"] == reason
    assert first["status"] == ("AVAILABLE" if expected == 2 else "BLOCKED")
    assert second["rule_origin"] == "PLAN_VERSION" and second["status"] == "AVAILABLE"
    assert result.rules_evaluated == expected
    if reason != "COMPLETED_UNDERLYING_DAILY_PRICE_CHECKED":
        market.get_latest_completed_daily_price.assert_not_awaited()
    products.for_trade.assert_awaited_once()
    if binding == BINDING:
        assert result.alerts_created == 1 and result.alerts[0].rule_key == "CURRENT_STOP"


@pytest.mark.parametrize(
    "changes,expected",
    [
        ({"trading_status": "CLOSED"}, "DEFERRED"),
        ({"trading_status": "UNKNOWN"}, "BLOCKED"),
        ({"trading_status": None}, "BLOCKED"),
        ({"trading_status": "SUSPENDED"}, "BLOCKED"),
        ({"trading_status": "HALTED"}, "BLOCKED"),
        ({"selected_source": "SPARCERO"}, "BLOCKED"),
        ({"provider_identity": "OTHER"}, "BLOCKED"),
        ({"bid": Decimal("0"), "reference_price": Decimal("0")}, "MISSING"),
        ({"analysis_warning": "VALUATION_ONLY"}, "BLOCKED"),
        ({"quote_acquisition_usable": False}, "BLOCKED"),
    ],
)
async def test_freshness_alone_never_confirms_a_rule(changes, expected):
    result = await check(value=valuation(**changes))
    assert result.status == expected and result.observation is None


async def test_same_day_extremes_cannot_establish_intraday_order():
    stop = replace(
        RULE,
        rule_key="CURRENT_STOP",
        rule_type=MonitoringRuleType.STOP_REACHED,
        threshold=Decimal("23900"),
        price_binding=STOCK,
    )
    target = replace(RULE, threshold=Decimal("24200"), price_binding=STOCK)
    market = AsyncMock()
    market.get_latest_completed_daily_price.return_value = _daily_result(
        trading_date=NOW.date() - timedelta(days=1)
    )
    service = cycle(replace(SUBJECT, rules=(stop, target)), market, None)
    first, second = await service.run(), await service.run()
    assert first.alerts_created == 2 and second.alerts_created == 0
    assert second.alerts_deduplicated == 2
    for result in (first, second):
        assert [c["price_type"] for c in result.rule_checks] == ["DAILY_LOW", "DAILY_HIGH"]
        assert all(
            c["intraday_order"] == "STOP_AND_TARGET_ORDER_UNKNOWN" for c in result.rule_checks
        )


@pytest.mark.parametrize(
    "opening,only_date,zone,reason",
    [
        (NOW - timedelta(days=2), False, None, "BEFORE_APPROVAL"),
        (NOW - timedelta(days=1), False, None, "ORDER_UNPROVEN"),
        (NOW, True, None, "DATE_ONLY"),
        (NOW.replace(hour=0), True, "UTC", "VALID_AT_EXECUTION"),
        (NOW.replace(hour=0) - timedelta(days=1), True, "UTC", "DATE_ONLY"),
        (NOW, False, None, "VALID_AT_EXECUTION"),
    ],
)
@pytest.mark.parametrize(
    "event_type", [TradeManagementEventType.STOP_CHANGED, TradeManagementEventType.TARGET_CHANGED]
)
async def test_only_the_fallback_needs_approval_at_the_corrected_opening(
    opening, only_date, zone, reason, event_type
):
    trade = SimpleNamespace(
        id=SUBJECT.trade_id,
        workspace_id=SUBJECT.workspace_id,
        product_id=SUBJECT.warrant_id,
        trade_plan_id=uuid4(),
        trade_plan_version_id=uuid4(),
    )
    position = SimpleNamespace(
        id=SUBJECT.position_id, opened_at=opening, opened_on=opening.date() if only_date else None
    )
    warrant = SimpleNamespace(
        id=SUBJECT.warrant_id,
        underlying_id=SUBJECT.underlying_id,
        isin=SUBJECT.warrant_isin,
        display_name="Test",
        wkn=None,
    )
    version = SimpleNamespace(
        id=trade.trade_plan_version_id,
        status="APPROVED",
        created_at=NOW - timedelta(days=3),
        entry_valid_until=None,
        stop_price=Decimal("1.10"),
        stop_price_binding=BINDING.as_dict(),
    )
    plan = SimpleNamespace(warrant_id=warrant.id, underlying_id=warrant.underlying_id)
    session = AsyncMock()
    session.execute.return_value = Mock(
        first=Mock(return_value=(version, plan, NOW - timedelta(days=1), None, zone))
    )
    session.scalar.side_effect = [
        SimpleNamespace(price=Decimal("2.50"), price_binding=BINDING.as_dict()),
        None,
        None,
    ]
    event = TradeManagementEvent(
        id=uuid4(),
        trade_id=trade.id,
        event_type=event_type,
        effective_at=NOW,
        recorded_at=NOW,
        recorded_by=uuid4(),
        numeric_value=Decimal("1.25"),
        price_binding=BINDING,
    )
    reader = SqlAlchemyMonitoringSubjectReader(session, for_rule_evaluation=True)
    reader._management_events = AsyncMock()
    reader._management_events.list_effective_for_trade.return_value = (event,)
    subject = (await reader._resolve(position, trade, warrant)).subject
    products = AsyncMock()
    products.for_trade.return_value = valuation()
    report = await cycle(subject, None, products).run()
    (explicit,) = [c for c in report.rule_checks if c["rule_origin"] == "MANAGEMENT_EVENT"]
    (fallback,) = [c for c in report.rule_checks if c["rule_origin"] == "PLAN_VERSION"]
    assert explicit["status"] == "AVAILABLE"
    assert explicit["management_event_id"] == str(event.id)
    assert fallback["plan_purchase_timing"] == explicit["plan_purchase_timing"] == reason
    if reason == "VALID_AT_EXECUTION":
        assert report.rules_evaluated == 2 and fallback["status"] == "AVAILABLE"
    else:
        assert report.rules_evaluated == 1
        assert fallback["status"] == "BLOCKED"
        assert fallback["reason"] == f"PLAN_PURCHASE_{reason}"
