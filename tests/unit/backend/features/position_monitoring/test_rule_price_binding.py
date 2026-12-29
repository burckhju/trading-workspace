from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from tests.unit.backend.features.position_monitoring.test_cycle import Subjects
from tests.unit.backend.features.position_monitoring.test_health import (
    LISTING_ID,
    NOW,
    UNDERLYING_ID,
    _daily_result,
)
from tests.unit.backend.features.position_monitoring.test_monitoring_application import (
    AlertRepo,
    StateRepo,
)

from app.features.position_monitoring.domain.evaluator import PositionRuleEvaluator
from app.features.position_monitoring.domain.models import (
    MonitoringRule,
    MonitoringRuleType,
    PriceObservation,
)
from app.features.position_monitoring.service.application import (
    PositionMonitoringService,
)
from app.features.position_monitoring.service.cycle import (
    PositionMonitoringCycleService,
)
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductValuationStatus,
)
from app.features.position_monitoring.service.rule_prices import rule_price
from app.features.position_monitoring.service.subjects import (
    MonitoringSubject,
    MonitoringSubjectResolution,
)
from app.features.trade_position.domain.price_binding import PriceBasis, PriceBinding

WARRANT = uuid4()
BINDING = PriceBinding(PriceBasis.WARRANT, WARRANT, "EUR")
RULE = MonitoringRule("CURRENT_TARGET", MonitoringRuleType.TARGET_REACHED, Decimal("2.50"), BINDING)
SUBJECT = MonitoringSubject(
    uuid4(),
    uuid4(),
    uuid4(),
    LISTING_ID,
    uuid4(),
    "UNH",
    (RULE,),
    WARRANT,
    UNDERLYING_ID,
    "DE000VH2LU21",
    "EUR",
)


def valuation(**kwargs):
    value = ProductPositionValuation(
        SUBJECT.trade_id,
        SUBJECT.position_id,
        ProductValuationStatus.AVAILABLE,
        "WARRANT_BID_AVAILABLE",
        quote_listing_id=uuid4(),
        isin=SUBJECT.warrant_isin,
        currency="EUR",
        monitoring_usable=True,
        trading_status="OPEN",
        bid=Decimal("0.24"),
        reference_price=Decimal("0.24"),
        reference_price_type="BID",
        quote_observed_at=NOW - timedelta(minutes=20),
        quote_delay_seconds=900,
        max_quote_age_seconds=1200,
        quote_retrieved_at=NOW,
        selected_source="VONTOBEL_MARKETS",
        provider_identity=SUBJECT.warrant_isin,
    )
    return replace(value, **kwargs)


async def check(rule=RULE, subject=SUBJECT, value=None, daily=None, **kwargs):
    products = AsyncMock()
    products.for_trade.return_value = value or valuation()
    market = AsyncMock()
    market.get_latest_completed_daily_price.return_value = daily or _daily_result(
        trading_date=NOW.date() - timedelta(days=1)
    )
    return await rule_price(
        subject=subject,
        rule=rule,
        products=products,
        market_data=market,
        now=NOW,
        max_age_days=4,
        **kwargs,
    )


@pytest.mark.asyncio
async def test_unh_target_compares_product_bid_and_never_underlying_337():
    products = AsyncMock()
    products.for_trade.return_value = valuation()
    market = AsyncMock()
    states, alerts = StateRepo(), AlertRepo()
    app = PositionMonitoringService(states=states, alerts=alerts, new_id=uuid4, now=lambda: NOW)
    result = await PositionMonitoringCycleService(
        subjects=Subjects(
            (
                MonitoringSubjectResolution(
                    SUBJECT.position_id,
                    replace(
                        SUBJECT,
                        rules=(
                            RULE,
                            replace(
                                RULE,
                                rule_key="CURRENT_STOP",
                                rule_type=MonitoringRuleType.STOP_REACHED,
                                threshold=Decimal("0.16"),
                            ),
                        ),
                    ),
                ),
            )
        ),
        products=products,
        market_data=market,
        processor=type("Processor", (), {"process": app.evaluate})(),
        now=lambda: NOW,
        new_id=uuid4,
    ).run()
    assert result.positions_checked == 1 and result.rules_evaluated == 2
    assert result.alerts_created == 0
    assert result.rule_checks[0]["observed_value"] == "0.24"
    assert result.rule_checks[0]["delay_seconds"] == "900"
    assert result.rule_checks[0]["execution_usable"] == "false"
    products.for_trade.assert_awaited_once_with(SUBJECT.trade_id)
    market.get_latest_completed_daily_price.assert_not_awaited()


@pytest.mark.asyncio
async def test_warrant_rules_work_without_any_underlying_mapping():
    result = await check(subject=replace(SUBJECT, listing_id=None, mapping_id=None))
    assert result.observation.value == Decimal("0.24")
    assert result.observation.price_binding == BINDING


@pytest.mark.asyncio
async def test_unconfirmed_legacy_rules_do_not_request_prices_or_create_alerts():
    market, products, processor = AsyncMock(), AsyncMock(), AsyncMock()
    subject = replace(SUBJECT, rules=(replace(RULE, price_binding=None),))
    result = await PositionMonitoringCycleService(
        subjects=Subjects((MonitoringSubjectResolution(subject.position_id, subject),)),
        market_data=market,
        products=products,
        processor=processor,
        new_id=uuid4,
    ).run()
    assert result.blocked_rules == 1 and result.positions_checked == result.rules_evaluated == 0
    assert result.rule_checks[0]["reason"] == "RULE_PRICE_BASIS_UNCONFIRMED"
    market.get_latest_completed_daily_price.assert_not_awaited()
    products.for_trade.assert_not_awaited()
    processor.process.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "field,value",
    [
        ("trade_id", uuid4()),
        ("position_id", uuid4()),
        ("isin", "DE000VH4VNA6"),
        ("currency", "USD"),
        ("quote_listing_id", None),
        ("provider_identity", None),
        ("selected_source", None),
    ],
)
async def test_wrong_warrant_quote_provenance_never_matches(field, value):
    result = await check(value=valuation(**{field: value}))
    assert result.status == "BLOCKED" and result.observation is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "field,value",
    [
        ("quote_observed_at", None),
        ("quote_observed_at", NOW + timedelta(seconds=1)),
        ("monitoring_usable", False),
        ("reference_price", None),
    ],
)
async def test_invalid_or_missing_warrant_quote_is_rejected(field, value):
    result = await check(value=valuation(**{field: value}))
    assert result.observation is None


@pytest.mark.asyncio
async def test_frankfurt_last_trade_does_not_evaluate_stop_or_target():
    result = await check(
        value=valuation(
            selected_source="FRANKFURT_QUOTES",
            reference_price=Decimal("0.231"),
            reference_price_type="LAST_TRADE",
            analysis_warning=None,
        )
    )
    assert result.status == "MISSING" and result.observation is None
    assert result.reason == "WARRANT_RULE_BID_REQUIRED"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "change,status,reason",
    [
        ({"trading_status": "SUSPENDED"}, "BLOCKED", "WARRANT_TRADING_SUSPENDED"),
        ({"trading_status": "HALTED"}, "BLOCKED", "WARRANT_TRADING_HALTED"),
        ({"trading_status": "EXPIRED"}, "BLOCKED", "WARRANT_TRADING_EXPIRED"),
        ({"quote_retained": True}, "MISSING", "WARRANT_RULE_QUOTE_NOT_REFRESHED"),
        (
            {"quote_refresh_error": "TIMEOUT"},
            "MISSING",
            "WARRANT_RULE_QUOTE_NOT_REFRESHED",
        ),
        ({"quote_observed_at": None}, "MISSING", "WARRANT_RULE_SOURCE_TIME_REQUIRED"),
        (
            {"quote_observed_at": NOW.replace(tzinfo=None)},
            "ERROR",
            "INVALID_QUOTE_TIMESTAMP",
        ),
        ({"max_quote_age_seconds": None}, "BLOCKED", "WARRANT_RULE_AGE_LIMIT_REQUIRED"),
        ({"max_quote_age_seconds": 1199}, "STALE", "WARRANT_QUOTE_STALE"),
        (
            {"quote_original_bid_at": NOW - timedelta(minutes=21)},
            "STALE",
            "WARRANT_QUOTE_STALE",
        ),
        (
            {"quote_retrieved_at": NOW + timedelta(seconds=1)},
            "ERROR",
            "INVALID_QUOTE_TIMESTAMP",
        ),
        (
            {"status": ProductValuationStatus.LAST_AVAILABLE},
            "STALE",
            "WARRANT_QUOTE_STALE",
        ),
        (
            {"status": ProductValuationStatus.INDICATIVE},
            "MISSING",
            "WARRANT_RULE_QUOTE_NOT_QUALIFIED",
        ),
    ],
)
async def test_valuation_only_quote_does_not_trigger_rule(change, status, reason):
    result = await check(value=valuation(**change))
    assert result.status == status and result.reason == reason and result.observation is None


@pytest.mark.asyncio
async def test_quote_age_is_checked_after_the_cycle_fetch():
    result = await check(checked_at=lambda: NOW + timedelta(seconds=1))
    assert result.status == "STALE" and result.observation is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind,expected",
    [
        (MonitoringRuleType.STOP_REACHED, Decimal("23900")),
        (MonitoringRuleType.TARGET_REACHED, Decimal("24200")),
    ],
)
async def test_confirmed_underlying_rules_use_matching_daily_low_or_high(kind, expected):
    rule = replace(
        RULE,
        rule_type=kind,
        price_binding=PriceBinding(PriceBasis.UNDERLYING, UNDERLYING_ID, "EUR"),
    )
    result = await check(rule=rule)
    assert result.observation.value == expected
    assert (
        result.observation.context["trading_date"] == (NOW.date() - timedelta(days=1)).isoformat()
    )
    assert result.observation.context["observed_at"] == NOW.isoformat()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "change,reason",
    [
        ({"listing_id": uuid4()}, "UNDERLYING_PRICE_IDENTITY_OR_CURRENCY_MISMATCH"),
        ({"currency": "USD"}, "UNDERLYING_PRICE_IDENTITY_OR_CURRENCY_MISMATCH"),
        ({"trading_date": NOW.date()}, "DAILY_SESSION_NOT_COMPLETED"),
        (
            {"trading_date": NOW.date() - timedelta(days=5)},
            "COMPLETED_DAILY_PRICE_STALE",
        ),
        ({"retrieved_at": NOW + timedelta(minutes=1)}, "INVALID_QUOTE_TIMESTAMP"),
    ],
)
async def test_underlying_identity_currency_and_completed_session_guards(change, reason):
    rule = replace(RULE, price_binding=PriceBinding(PriceBasis.UNDERLYING, UNDERLYING_ID, "EUR"))
    daily = _daily_result(trading_date=NOW.date() - timedelta(days=1))
    result = await check(rule=rule, daily=replace(daily, data=replace(daily.data, **change)))
    assert result.observation is None and result.reason == reason


@pytest.mark.parametrize(
    "observation",
    [
        PriceObservation(Decimal("337"), NOW),
        PriceObservation(
            Decimal("337"),
            NOW,
            PriceBinding(PriceBasis.UNDERLYING, UNDERLYING_ID, "EUR"),
        ),
        PriceObservation(Decimal("3"), NOW, replace(BINDING, currency="USD")),
        PriceObservation(Decimal("3"), NOW, replace(BINDING, instrument_id=uuid4())),
        PriceObservation(Decimal("NaN"), NOW, BINDING),
        PriceObservation(Decimal("-1"), NOW, BINDING),
    ],
)
def test_evaluator_itself_rejects_unbound_or_mismatched_comparisons(observation):
    with pytest.raises(ValueError):
        PositionRuleEvaluator.evaluate(rule=RULE, observation=observation)


@pytest.mark.asyncio
async def test_basis_change_resets_dedup_and_keeps_exact_alert_provenance():
    states, alerts = StateRepo(), AlertRepo()
    app = PositionMonitoringService(states=states, alerts=alerts, new_id=uuid4, now=lambda: NOW)
    context = {
        "provider": "FRANKFURT_QUOTES",
        "price_type": "LAST_TRADE",
        "warning": "INDICATIVE_REFERENCE_PRICE",
    }
    observation = PriceObservation(Decimal("3"), NOW, BINDING, context)
    first = await app.evaluate(
        position_id=SUBJECT.position_id,
        trade_id=SUBJECT.trade_id,
        rule=RULE,
        observation=observation,
    )
    assert first.alert.price_context["basis"] == "WARRANT"
    assert first.alert.price_context["warning"] == "INDICATIVE_REFERENCE_PRICE"
    repeat = await app.evaluate(
        position_id=SUBJECT.position_id,
        trade_id=SUBJECT.trade_id,
        rule=RULE,
        observation=observation,
    )
    assert repeat.alert is None
    other = PriceBinding(PriceBasis.UNDERLYING, UNDERLYING_ID, "EUR")
    second = await app.evaluate(
        position_id=SUBJECT.position_id,
        trade_id=SUBJECT.trade_id,
        rule=replace(RULE, price_binding=other),
        observation=replace(observation, price_binding=other),
    )
    assert second.alert is not None
    assert alerts.values[first.alert.id].status.value == "RESOLVED"
    with pytest.raises(ValueError, match="OUT_OF_ORDER"):
        await app.evaluate(
            position_id=SUBJECT.position_id,
            trade_id=SUBJECT.trade_id,
            rule=replace(RULE, price_binding=other),
            observation=replace(
                observation, price_binding=other, observed_at=NOW - timedelta(days=1)
            ),
        )


@pytest.mark.asyncio
async def test_completed_daily_request_excludes_the_current_session():
    market = AsyncMock()
    market.get_latest_completed_daily_price.return_value = _daily_result(
        trading_date=NOW.date() - timedelta(days=1)
    )
    rule = replace(RULE, price_binding=PriceBinding(PriceBasis.UNDERLYING, UNDERLYING_ID, "EUR"))
    result = await rule_price(
        subject=SUBJECT,
        rule=rule,
        market_data=market,
        products=None,
        now=NOW,
        max_age_days=4,
    )
    assert result.observation is not None
    assert market.get_latest_completed_daily_price.call_args.args[
        0
    ].as_of_date == NOW.date() - timedelta(days=1)


@pytest.mark.asyncio
async def test_gettex_closed_day_defers_rules_without_creating_or_resolving_alerts():
    now = datetime(2026, 12, 27, 9, tzinfo=UTC)
    observed = datetime(2026, 12, 23, 20, 45, tzinfo=UTC)
    subject = replace(
        SUBJECT,
        rules=(
            RULE,
            replace(RULE, rule_key="CURRENT_STOP", rule_type=MonitoringRuleType.STOP_REACHED),
        ),
    )
    products, processor = AsyncMock(), AsyncMock()
    products.for_trade.return_value = valuation(
        selected_source="GETTEX_DELAYED",
        source_selection_status="SELECTED",
        quote_venue_mic="MUND",
        trading_status="UNKNOWN",
        status=ProductValuationStatus.LAST_AVAILABLE,
        reason="GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE",
        quote_acquisition_usable=False,
        quote_acquisition_reason="GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE",
        monitoring_usable=False,
        quote_observed_at=observed,
        quote_retrieved_at=observed + timedelta(minutes=15),
        max_quote_age_seconds=3600,
    )
    result = await PositionMonitoringCycleService(
        subjects=Subjects((MonitoringSubjectResolution(subject.position_id, subject),)),
        market_data=None,
        products=products,
        processor=processor,
        new_id=uuid4,
        now=lambda: now,
    ).run()
    assert result.deferred_market_closed == 2
    assert result.rules_evaluated == result.alerts_created == result.alerts_resolved == 0
    assert result.missing_market_data == result.stale_market_data == result.market_data_errors == 0
    assert all(check["status"] == "DEFERRED" for check in result.rule_checks)
    processor.process.assert_not_awaited()
    # The same old quote cannot be treated as a planned pause when trading resumes.
    checked = await rule_price(
        subject=subject,
        rule=RULE,
        market_data=None,
        products=products,
        now=datetime(2026, 12, 28, 9, tzinfo=UTC),
        max_age_days=4,
    )
    assert checked.status == "STALE" and checked.observation is None
    # An inconsistent identity is never disguised as a holiday.
    products.for_trade.return_value = replace(products.for_trade.return_value, currency="USD")
    invalid = await rule_price(
        subject=subject,
        rule=RULE,
        market_data=None,
        products=products,
        now=now,
        max_age_days=4,
    )
    assert invalid.status == "BLOCKED" and invalid.observation is None


@pytest.mark.asyncio
async def test_depot_requires_matching_completed_evaluation_and_unexpired_bid():
    from app.features.operational_workspace.service.rule_summary import summarize_rule

    products = AsyncMock()
    products.for_trade.return_value = valuation()
    service = PositionMonitoringService(
        states=StateRepo(), alerts=AlertRepo(), new_id=uuid4, now=lambda: NOW
    )
    result = await PositionMonitoringCycleService(
        subjects=Subjects((MonitoringSubjectResolution(SUBJECT.position_id, SUBJECT),)),
        products=products,
        market_data=AsyncMock(),
        processor=type("Processor", (), {"process": service.evaluate})(),
        now=lambda: NOW,
        new_id=uuid4,
    ).run()
    (proof,) = result.rule_checks

    def summary(rule=RULE, now=NOW, value=products.for_trade.return_value, **overrides):
        return summarize_rule(
            SUBJECT,
            rule,
            {**proof, **overrides},
            now=now,
            completed=NOW,
            max_age_days=4,
            valuation=value,
        )

    assert summary().status == "CHECKED"
    assert summary().valid_until == NOW
    assert summary(transition="ENTERED").status == "TRIGGERED"
    assert summary(now=NOW + timedelta(seconds=1)).reason == "WARRANT_QUOTE_STALE"
    assert summary(rule=replace(RULE, price_binding=None)).status == "UNCONFIRMED"
    for changes in (
        {"position_id": str(uuid4())},
        {"trade_id": str(uuid4())},
        {"currency": "USD"},
        {"threshold": "5"},
        {"basis": "UNDERLYING"},
        {"status": "INDICATIVE"},
        {"provider": "SPARCERO"},
        {"price_type": "LAST_TRADE"},
        {"transition": None},
        {"bid_valid_until": None},
        {"provider": "EODHD"},
        {"observed_value": "0.12"},
        {"observed_value": "invalid"},
        {"listing_id": str(uuid4())},
        {"provider": "GETTEX_DELAYED"},
        {"venue_mic": "XSTU"},
        {"value": None},
        {"value": replace(products.for_trade.return_value, quote_observed_at=NOW)},
        {"value": replace(products.for_trade.return_value, quote_retained=True)},
        {"bid_valid_until": "invalid"},
        {"observed_at": (NOW + timedelta(seconds=1)).isoformat()},
        {"observed_at": NOW.replace(tzinfo=None).isoformat()},
        {"observed_at": None},
        {"status": "ERROR"},
    ):
        assert summary(**changes).status == "UNCHECKED"
    products.for_trade.assert_awaited_once()


@pytest.mark.asyncio
async def test_depot_underlying_check_uses_only_the_matching_daily_session():
    from app.features.operational_workspace.service.rule_summary import summarize_rule

    binding = PriceBinding(PriceBasis.UNDERLYING, UNDERLYING_ID, "EUR")
    rule = replace(RULE, price_binding=binding)
    result = await check(rule)
    proof = {
        **result.observation.context,
        **binding.as_dict(),
        "rule_key": rule.rule_key,
        "threshold": str(rule.threshold),
        "status": result.status,
        "reason": result.reason,
        "position_id": str(SUBJECT.position_id),
        "trade_id": str(SUBJECT.trade_id),
        "isin": SUBJECT.warrant_isin,
        "mapping_id": str(SUBJECT.mapping_id),
        "transition": "STAYED_CLEAR",
    }

    active = replace(SUBJECT, mapping_symbol="DAX.INDX", mapping_valid_from=NOW)

    def summary(subject=active, now=NOW):
        return summarize_rule(
            subject, rule, proof, now=now, completed=NOW, max_age_days=4, valuation=None
        )

    assert summary().status == "CHECKED"
    assert summary(replace(active, mapping_id=uuid4())).status == "UNCHECKED"
    assert summary(replace(active, mapping_symbol="OTHER")).status == "UNCHECKED"
    assert (
        summary(replace(active, mapping_valid_from=NOW + timedelta(seconds=1))).status
        == "UNCHECKED"
    )
    assert summary(now=NOW + timedelta(days=5)).status == "UNCHECKED"
    proof["trading_date"] = "invalid"
    assert summary().status == "UNCHECKED"
