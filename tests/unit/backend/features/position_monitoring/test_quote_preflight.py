"""Synthetic owner reads protect fixed constraints and non-price prerequisites."""

from contextlib import asynccontextmanager, nullcontext
from dataclasses import asdict, replace
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from tests.unit.backend.features.market_data.test_quote_suitability import result_for
from tests.unit.backend.features.position_monitoring import (
    test_hebeltrader_product_price_scale as scales,
)
from tests.unit.backend.features.position_monitoring.test_hebeltrader_original_bid import NOW
from tests.unit.backend.features.position_monitoring.test_indicative_entry_v2 import (
    current_unit,
    delayed_saved,
)
from tests.unit.backend.features.trade_position import test_hebeltrader_coverage as executions

from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.domain.position_quote_source import PositionQuoteSourceCandidate
from app.features.market_data.persistence.models import PositionQuoteSourceSelectionModel
from app.features.market_data.persistence.quote_identity import QuoteIdentity
from app.features.market_data.service.quote_suitability import QuotePurpose
from app.features.position_monitoring.domain.models import MonitoringRule, MonitoringRuleType
from app.features.position_monitoring.service import quote_preflight as module
from app.features.product.persistence.models import WarrantListingModel, WarrantModel
from app.features.product_selection.persistence.models import ProductEvaluationModel
from app.features.trade_position.domain.price_binding import PriceBasis, PriceBinding
from app.features.trade_position.persistence.models import PositionModel, TradeModel


@pytest.fixture
def context(monkeypatch):
    trade = TradeModel(**asdict(executions.TRADE))
    position = PositionModel(id=executions.POSITION_ID)
    warrant = WarrantModel(
        id=trade.product_id,
        workspace_id=trade.workspace_id,
        underlying_id=executions.UNDERLYING_ID,
        isin=scales.bids.ISIN,
    )
    saved = delayed_saved(age=1900)
    saved = replace(
        saved,
        route=replace(
            saved.route,
            workspace_id=trade.workspace_id,
            position_id=position.id,
            warrant_id=warrant.id,
        ),
    )
    first = PositionQuoteSourceCandidate(
        MarketDataProvider.GETTEX_DELAYED,
        saved.route.warrant_listing_id,
        UUID(int=11),
        1,
        saved.identity_key,
        "EUR",
        "MUND",
        "MUND",
    )
    other = PositionQuoteSourceCandidate(
        MarketDataProvider.FRANKFURT_QUOTES,
        UUID(int=22),
        UUID(int=23),
        1,
        "3" * 64,
        "EUR",
        "XFRA",
        "XFRA",
    )
    selection = PositionQuoteSourceSelectionModel(
        id=saved.route.selection_id,
        workspace_id=trade.workspace_id,
        position_id=position.id,
        warrant_listing_id=first.listing_id,
        warrant_provider_mapping_id=first.mapping_id,
        provider=first.provider.value,
        identity_key=first.identity_key,
        mapping_version=1,
        selection_status="SELECTED",
        selection_reason="UNIQUE_VERIFIED_ROUTE",
        policy_version="POSITION_QUOTE_SOURCE_POLICY_V1",
        selected_at=saved.route.selected_at,
    )
    state = SimpleNamespace(
        row=(trade, position, warrant),
        selection=selection,
        candidates=(other, first),
        choice=None,
        saved=saved,
        current_unit=current_unit(),
        scale=scales.scale_evidence(missing=True),
        inputs=SimpleNamespace(
            problems=(),
            review_count=None,
            material={"economic_basis": {"cost_basis_currency": "EUR", "currency_status": "KNOWN"}},
        ),
        rules=(
            MonitoringRule(
                "CURRENT_TARGET",
                MonitoringRuleType.TARGET_REACHED,
                Decimal("2"),
                PriceBinding(PriceBasis.WARRANT, warrant.id, "EUR"),
            ),
        ),
    )
    session = Mock(spec=AsyncSession)
    session.no_autoflush = nullcontext()

    async def execute(statement):
        return SimpleNamespace(one_or_none=lambda: state.row)

    async def scalar(statement):
        if statement.column_descriptions[0]["entity"] is PositionQuoteSourceSelectionModel:
            return state.selection
        return UUID(int=90) if state.choice is not None else None

    session.execute = AsyncMock(side_effect=execute)
    session.scalar = AsyncMock(side_effect=scalar)
    session.get = AsyncMock(return_value=None)
    session.rollback = AsyncMock()
    session.commit = AsyncMock()
    session.flush = AsyncMock()

    @asynccontextmanager
    async def session_context():
        yield session

    database = SimpleNamespace(session_context=session_context)
    monkeypatch.setattr(
        module.PositionQuoteSourceSelectionRepository,
        "verified_candidates",
        AsyncMock(side_effect=lambda *_: state.candidates),
    )
    monkeypatch.setattr(
        module,
        "read_product_deadline_exit_choice",
        AsyncMock(side_effect=lambda *_, **__: state.choice),
    )
    basis = executions.execution_basis([executions.fact(20, quantity=100)])
    monkeypatch.setattr(module, "read_position_execution_basis", AsyncMock(return_value=basis))
    monkeypatch.setattr(
        module.RiskMarketDataReader, "saved_quote", AsyncMock(side_effect=lambda **_: state.saved)
    )
    monkeypatch.setattr(
        module.ProductPriceScaleEvidenceReader,
        "current",
        AsyncMock(side_effect=lambda **_: state.scale),
    )
    monkeypatch.setattr(
        module.ProductReviewEvidenceReader,
        "current_for_review",
        AsyncMock(side_effect=lambda **_: state.current_unit),
    )
    inputs = AsyncMock(side_effect=lambda *_, **__: state.inputs)
    monkeypatch.setattr(module, "read_indicative_inputs", inputs)
    monkeypatch.setattr(
        module.SqlAlchemyMonitoringSubjectReader,
        "_resolve",
        AsyncMock(
            side_effect=lambda *_: SimpleNamespace(subject=SimpleNamespace(rules=state.rules))
        ),
    )
    identity = QuoteIdentity(
        first.identity_key,
        saved.quote.provider_symbol,
        saved.quote.wkn,
        first.currency,
        first.provider_exchange_code,
        first.mic,
        workspace_id=trade.workspace_id,
        warrant_id=warrant.id,
        warrant_listing_id=first.listing_id,
    )
    monkeypatch.setattr(module, "read_quote_identity", AsyncMock(return_value=identity))
    reader = module.PositionQuotePreflightReader(
        database,
        {first.provider, other.provider},
        source_order=(first.provider.value, other.provider.value),
    )
    return SimpleNamespace(
        reader=reader,
        state=state,
        session=session,
        first=first,
        other=other,
        trade=trade,
        inputs=inputs,
    )


async def read(context, purpose=QuotePurpose.INDICATIVE_DISPLAY):
    return await context.reader.read(context.trade.id, purpose=purpose, now=NOW)


@pytest.mark.asyncio
async def test_fixed_source_is_singleton_despite_an_independent_verified_candidate(context):
    result = await read(context)
    assert [item.provider for item in result.routes] == ["GETTEX_DELAYED"]
    assert result.selection_status == "SELECTED"
    assert result.selection_id == context.state.selection.id
    assert result.prerequisite_reasons == ()
    statements = [str(call.args[0]) for call in context.session.execute.await_args_list]
    assert statements[0] == "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
    assert all(value.startswith(("SET ", "SELECT ")) for value in statements)
    context.session.rollback.assert_awaited_once()
    context.session.commit.assert_not_awaited()
    context.session.flush.assert_not_awaited()
    context.session.add.assert_not_called()


@pytest.mark.asyncio
async def test_display_with_no_selection_uses_only_verified_product_routes_in_source_order(context):
    context.state.selection = None
    result = await read(context)
    assert [item.provider for item in result.routes] == ["GETTEX_DELAYED", "FRANKFURT_QUOTES"]
    assert result.selection_id is None
    assert result.selection_reason == "VERIFIED_PRODUCT_ROUTES"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "purpose",
    [QuotePurpose.INDICATIVE_ENTRY_V1, QuotePurpose.INDICATIVE_ENTRY_V2, QuotePurpose.ORIGINAL_BID],
)
async def test_rule_without_confirmed_source_does_not_invent_selection(context, purpose):
    context.state.selection = None
    result = await read(context, purpose)
    assert result.routes == ()
    assert result.prerequisite_reasons == ("NO_CONFIRMED_SAVED_QUOTE_SOURCE",)
    context.inputs.assert_not_awaited()


@pytest.mark.asyncio
async def test_changed_mapping_is_not_replaced_by_another_route(context):
    context.state.candidates = (context.other, replace(context.first, mapping_version=2))
    result = await read(context)
    assert result.routes == ()
    assert result.prerequisite_reasons == ("POSITION_QUOTE_SOURCE_IDENTITY_CHANGED_OR_DISABLED",)


@pytest.mark.asyncio
async def test_unit_document_gap_is_reported_before_any_price_acquisition(context):
    context.state.current_unit = replace(
        context.state.current_unit,
        status="MISSING",
        reasons=("PRODUCT_REVIEW_DOCUMENT_MISSING",),
        revision_id=None,
        recorded_at=None,
        binding=None,
        currency=None,
        unit=None,
    )
    result = await read(context)
    assert result.routes
    assert result.prerequisite_reasons == (
        "PRODUCT_REVIEW_DOCUMENT_MISSING",
        "REVIEW_CURRENT_PRODUCT_UNIT_MISSING",
    )


@pytest.mark.asyncio
async def test_old_bid_does_not_block_acquisition_when_unit_owner_proof_exists(context):
    assert context.state.saved.quote.observed_at < NOW - timedelta(seconds=1800)
    result = await read(context, QuotePurpose.INDICATIVE_DISPLAY)
    assert result.routes
    assert result.prerequisite_reasons == ()


@pytest.mark.asyncio
async def test_rule_preflight_separates_refreshable_quote_gap_from_owner_unit_gap(context):
    context.state.inputs = SimpleNamespace(
        problems=(
            "PRODUCT_SCALE_QUALIFIED_BID_MISSING",
            "REVIEW_PRICE_SUPPLY_INTERRUPTED",
            "PRODUCT_REVIEW_UNIT_UNPROVEN",
        ),
        review_count=None,
        material={"economic_basis": {"cost_basis_currency": "EUR", "currency_status": "KNOWN"}},
    )
    result = await read(context, QuotePurpose.INDICATIVE_ENTRY_V2)
    assert result.prerequisite_reasons == ("PRODUCT_REVIEW_UNIT_UNPROVEN",)


@pytest.mark.asyncio
async def test_explicit_venue_and_provenance_listing_cannot_be_bypassed(context):
    context.state.selection = None
    context.state.choice = SimpleNamespace(
        status="AVAILABLE", exit_listing_id=context.first.listing_id, exit_venue_mic="MUND"
    )
    result = await read(context)
    assert [item.listing_id for item in result.routes] == [context.first.listing_id]

    context.state.choice = None
    context.trade.product_evaluation_id = uuid4()
    context.trade.origin = "WORKSPACE_SELECTION"
    context.trade.trade_plan_id = uuid4()
    context.trade.trade_plan_version_id = uuid4()
    context.trade.product_selection_id = uuid4()
    evaluation = ProductEvaluationModel(warrant_listing_id=context.other.listing_id)
    listing = WarrantListingModel(
        id=context.other.listing_id,
        workspace_id=context.trade.workspace_id,
        warrant_id=context.trade.product_id,
    )
    context.session.get.side_effect = lambda cls, _: (
        evaluation if cls is ProductEvaluationModel else listing
    )
    result = await read(context)
    assert [item.listing_id for item in result.routes] == [context.other.listing_id]


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["selection", "exit_venue", "unit", "position"])
async def test_constraints_are_rechecked_after_provider_work(context, change):
    initial = await read(context)
    if change == "selection":
        context.state.selection.id = uuid4()
    elif change == "exit_venue":
        context.state.choice = SimpleNamespace(
            status="AVAILABLE", exit_listing_id=context.other.listing_id, exit_venue_mic="XFRA"
        )
    elif change == "unit":
        context.state.current_unit = replace(
            context.state.current_unit,
            status="UNSUITABLE",
            reasons=("PRODUCT_REVIEW_BINDING_CHANGED",),
        )
    else:
        context.state.row = None
    value = await context.reader.qualify(
        initial, initial.routes[0], result_for(context.state.saved), NOW
    )
    assert not value.eligible
    assert value.bid is None


@pytest.mark.asyncio
async def test_strict_verdict_returns_bid_and_time_from_the_same_newer_saved_snapshot(context):
    initial = await read(context, QuotePurpose.INDICATIVE_ENTRY_V2)
    before = result_for(context.state.saved)
    context.state.saved = replace(
        context.state.saved,
        quote=replace(
            context.state.saved.quote,
            bid=Decimal("2.00"),
            ask=Decimal("2.10"),
            observed_at=NOW - timedelta(seconds=60),
        ),
    )
    value = await context.reader.qualify(initial, initial.routes[0], before, NOW)
    assert value.eligible
    assert value.bid == Decimal("2.00")
    assert value.currency == "EUR"
    assert value.observed_at == NOW - timedelta(seconds=60)
    assert value.retrieved_at == context.state.saved.retrieved_at


def test_current_calendar_gap_stays_a_prerequisite_even_if_old_quote_problem_is_refreshable():
    inputs = SimpleNamespace(
        problems=("ENTRY_AFTER_EVALUATION",),
        review_count=SimpleNamespace(reasons=("ENTRY_AFTER_EVALUATION",)),
    )
    assert module.review_prerequisite_reasons(inputs) == ("ENTRY_AFTER_EVALUATION",)


@pytest.mark.asyncio
async def test_quote_dependent_scale_gap_allows_fetch_but_does_not_qualify_the_returned_bid(
    context,
):
    context.state.inputs.problems = ("PRODUCT_SCALE_BID_OUTSIDE_DOCUMENTED_PERIOD",)
    initial = await read(context, QuotePurpose.INDICATIVE_ENTRY_V2)
    assert initial.prerequisite_reasons == ()
    value = await context.reader.qualify(
        initial, initial.routes[0], result_for(context.state.saved), NOW
    )
    assert not value.eligible
    assert value.reasons == ("PRODUCT_SCALE_BID_OUTSIDE_DOCUMENTED_PERIOD",)


@pytest.mark.asyncio
async def test_fixed_route_currency_conflict_with_owner_buy_currency_is_not_a_provider_problem(
    context,
):
    context.state.inputs.material["economic_basis"]["cost_basis_currency"] = "USD"
    result = await read(context, QuotePurpose.INDICATIVE_ENTRY_V2)
    assert result.prerequisite_reasons == ("QUOTE_ROUTE_EXECUTION_CURRENCY_MISMATCH",)


@pytest.mark.asyncio
async def test_no_route_is_distinct_from_a_missing_unit_or_an_invented_selection(context):
    context.state.selection = None
    context.state.candidates = ()
    result = await read(context)
    assert result.routes == ()
    assert result.prerequisite_reasons == ()
    assert result.selection_id is None
    context.inputs.assert_not_awaited()


@pytest.mark.asyncio
async def test_closed_position_is_not_an_acquisition_subject(context):
    context.state.row = None
    assert await read(context) is None


@pytest.mark.asyncio
async def test_negative_selection_and_withdrawn_venue_keep_explicit_blockers(context):
    context.state.selection.selection_status = "AMBIGUOUS_SOURCE"
    context.state.selection.selection_reason = "MULTIPLE_VERIFIED_QUOTE_SOURCES"
    result = await read(context)
    assert result.routes == ()
    assert result.prerequisite_reasons == ("MULTIPLE_VERIFIED_QUOTE_SOURCES",)
    context.state.selection = None
    context.state.choice = SimpleNamespace(
        status="UNSUITABLE", reasons=("PRODUCT_EXIT_LISTING_WITHDRAWN",)
    )
    result = await read(context)
    assert result.routes == ()
    assert result.prerequisite_reasons == ("PRODUCT_EXIT_LISTING_WITHDRAWN",)


@pytest.mark.asyncio
async def test_bound_indicative_rule_uses_product_routes_and_units_without_review_prerequisites(
    context,
):
    context.state.selection = None
    result = await read(context, QuotePurpose.INDICATIVE_RULE)
    assert [item.provider for item in result.routes] == ["GETTEX_DELAYED", "FRANKFURT_QUOTES"]
    assert result.prerequisite_reasons == ()
    context.inputs.assert_not_awaited()
    qualified = await context.reader.qualify(
        result, result.routes[0], result_for(context.state.saved), NOW
    )
    assert qualified.eligible
    assert qualified.bid == context.state.saved.quote.bid
    assert qualified.observed_at == context.state.saved.quote.observed_at
    context.inputs.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("binding", ["missing", "underlying", "other_warrant", "currency"])
async def test_indicative_rule_requires_its_confirmed_exact_warrant_and_route_currency(
    context, binding
):
    old = context.state.rules[0]
    basis = PriceBasis.UNDERLYING if binding == "underlying" else PriceBasis.WARRANT
    context.state.rules = (
        replace(
            old,
            price_binding=(
                None
                if binding == "missing"
                else PriceBinding(
                    basis,
                    (
                        uuid4()
                        if binding in {"other_warrant", "underlying"}
                        else context.trade.product_id
                    ),
                    "USD" if binding == "currency" else "EUR",
                )
            ),
        ),
    )
    result = await read(context, QuotePurpose.INDICATIVE_RULE)
    assert result.routes == ()
    assert result.prerequisite_reasons == (
        (
            "RULE_PRICE_BASIS_UNCONFIRMED"
            if binding == "missing"
            else (
                "WARRANT_QUOTE_IDENTITY_OR_CURRENCY_MISMATCH"
                if binding == "currency"
                else "NO_CONFIRMED_WARRANT_RULE"
            )
        ),
    )
    context.inputs.assert_not_awaited()


@pytest.mark.asyncio
async def test_unbound_other_rule_does_not_block_a_confirmed_warrant_rule(context):
    context.state.rules += (
        MonitoringRule("CURRENT_STOP", MonitoringRuleType.STOP_REACHED, Decimal("1")),
    )
    result = await read(context, QuotePurpose.INDICATIVE_RULE)
    assert result.prerequisite_reasons == ()
    assert len(result.routes) == 1
    context.state.rules = (context.state.rules[1],)
    qualified = await context.reader.qualify(
        result, result.routes[0], result_for(context.state.saved), NOW
    )
    assert not qualified.eligible and qualified.bid is None


@pytest.mark.asyncio
async def test_invalid_purchase_window_cannot_authorize_quote_acquisition(context):
    original = context.state.rules[0]
    blocked = replace(original, binding_issue="PLAN_PURCHASE_BEFORE_APPROVAL")
    context.state.rules = (blocked,)
    result = await read(context, QuotePurpose.INDICATIVE_RULE)
    assert result.routes == ()
    assert result.prerequisite_reasons == ("PLAN_PURCHASE_BEFORE_APPROVAL",)

    # A second independently confirmed rule still gets its own routes.
    context.state.rules += (
        MonitoringRule(
            "CURRENT_STOP", MonitoringRuleType.STOP_REACHED, Decimal("1"), original.price_binding
        ),
    )
    qualified = await read(context, QuotePurpose.INDICATIVE_RULE)
    assert qualified.routes and not qualified.prerequisite_reasons
    context.inputs.assert_not_awaited()

    # An unblocked USD side does not authorize the blocked side's EUR quote.
    context.state.rules = (
        blocked,
        replace(
            context.state.rules[1], price_binding=replace(original.price_binding, currency="USD")
        ),
    )
    other = await read(context, QuotePurpose.INDICATIVE_RULE)
    assert not other.routes
    assert other.prerequisite_reasons == ("WARRANT_QUOTE_IDENTITY_OR_CURRENCY_MISMATCH",)
