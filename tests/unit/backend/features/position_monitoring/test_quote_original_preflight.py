"""Original-BID acquisition reads B04's real calendar and unit owner contracts."""

from contextlib import asynccontextmanager, nullcontext
from dataclasses import asdict, replace
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from tests.unit.backend.features.market_data.test_quote_suitability import result_for
from tests.unit.backend.features.position_monitoring import (
    test_hebeltrader_loss_inputs as owners,
)

from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.domain.position_quote_source import PositionQuoteSourceCandidate
from app.features.market_data.domain.session_evidence import SessionDay, SessionWindow
from app.features.market_data.persistence.models import PositionQuoteSourceSelectionModel
from app.features.market_data.persistence.quote_identity import QuoteIdentity
from app.features.market_data.service.quote_suitability import QuotePurpose
from app.features.position_monitoring.service import quote_preflight as module
from app.features.product.persistence.models import WarrantModel
from app.features.trade_position.persistence.models import PositionModel, TradeModel

case = owners.case
context = owners.context
loss_inputs = owners.loss_inputs
NOW = owners.NOW


@pytest.fixture
def original_preflight(loss_inputs, monkeypatch):
    owner, _ = loss_inputs
    basis = owner.state.owner.execution_basis
    trade = TradeModel(**asdict(basis.trade))
    position = PositionModel(id=owner.scope["position_id"])
    warrant = WarrantModel(
        id=trade.product_id,
        workspace_id=trade.workspace_id,
        underlying_id=owner.state.owner.coverage.underlying_id,
        isin=owner.state.saved.quote.isin,
    )
    route = owner.state.saved.route
    candidate = PositionQuoteSourceCandidate(
        MarketDataProvider.FRANKFURT_QUOTES,
        route.warrant_listing_id,
        UUID(int=801),
        1,
        route.identity_key,
        route.currency,
        "XFRA",
        route.venue_mic,
    )
    selection = PositionQuoteSourceSelectionModel(
        id=route.selection_id,
        workspace_id=route.workspace_id,
        position_id=route.position_id,
        warrant_listing_id=route.warrant_listing_id,
        warrant_provider_mapping_id=candidate.mapping_id,
        provider=candidate.provider.value,
        identity_key=route.identity_key,
        mapping_version=1,
        selection_status="SELECTED",
        selection_reason="UNIQUE_VERIFIED_ROUTE",
        policy_version="POSITION_QUOTE_SOURCE_POLICY_V1",
        selected_at=route.selected_at,
    )
    owner.session.no_autoflush = nullcontext()
    owner.session.execute = AsyncMock(
        side_effect=lambda _: SimpleNamespace(one_or_none=lambda: (trade, position, warrant))
    )
    owner.session.scalar = AsyncMock(
        side_effect=lambda statement: (
            selection
            if statement.column_descriptions[0]["entity"] is PositionQuoteSourceSelectionModel
            else None
        )
    )

    @asynccontextmanager
    async def session_context():
        yield owner.session

    monkeypatch.setattr(
        module.PositionQuoteSourceSelectionRepository,
        "verified_candidates",
        AsyncMock(return_value=(candidate,)),
    )
    monkeypatch.setattr(module, "SessionEvidenceReader", owner.calendar_factory)
    monkeypatch.setattr(module, "RiskMarketDataReader", owner.quote_factory)
    monkeypatch.setattr(
        module,
        "read_quote_identity",
        AsyncMock(
            return_value=QuoteIdentity(
                route.identity_key,
                owner.state.saved.quote.isin,
                owner.state.saved.quote.wkn,
                route.currency,
                "XFRA",
                route.venue_mic,
                workspace_id=trade.workspace_id,
                warrant_id=trade.product_id,
                warrant_listing_id=route.warrant_listing_id,
            )
        ),
    )
    indicative = AsyncMock(
        side_effect=AssertionError("Original-BID does not consume review policy")
    )
    monkeypatch.setattr(module, "read_indicative_inputs", indicative)
    reader = module.PositionQuotePreflightReader(
        SimpleNamespace(session_context=session_context), {candidate.provider}
    )
    return SimpleNamespace(reader=reader, owner=owner, trade=trade, indicative=indicative)


async def read(value):
    return await value.reader.read(value.trade.id, purpose=QuotePurpose.ORIGINAL_BID, now=NOW)


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["WARRANT", "UNDERLYING"])
async def test_missing_original_owner_calendar_blocks_before_quote_work(original_preflight, kind):
    c = original_preflight
    c.owner.state.calendars[kind] = replace(
        c.owner.state.calendars[kind], status="MISSING", reasons=("SESSION_EVIDENCE_MISSING",)
    )
    result = await read(c)
    assert result.routes
    assert "SESSION_EVIDENCE_MISSING" in result.prerequisite_reasons
    c.indicative.assert_not_awaited()
    c.owner.session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_old_bid_does_not_disguise_current_product_calendar_gap(original_preflight):
    c = original_preflight
    c.owner.state.saved = owners.existing.scoped_quote(c.owner.state.owner, timedelta(seconds=901))
    c.owner.state.changes["WARRANT"] = {
        "status": "INCOMPLETE",
        "reasons": ("SESSION_DAYS_MISSING",),
    }
    result = await read(c)
    assert result.prerequisite_reasons == ("SESSION_DAYS_MISSING",)
    assert "ORIGINAL_BID_TOO_OLD" in result.quote_context_reasons
    assert any(
        call.kwargs["instrument_kind"] == "WARRANT"
        and call.kwargs["expected_listing_id"] == result.routes[0].listing_id
        for call in c.owner.period_read.await_args_list
    )


@pytest.mark.asyncio
async def test_old_bid_with_actual_calendar_and_scale_evidence_allows_targeted_fetch(
    original_preflight,
):
    c = original_preflight
    c.owner.state.saved = owners.existing.scoped_quote(c.owner.state.owner, timedelta(seconds=901))
    result = await read(c)
    assert result.prerequisite_reasons == ()
    assert "ORIGINAL_BID_TOO_OLD" in result.quote_context_reasons
    before = result_for(c.owner.state.saved)
    c.owner.state.saved = owners.existing.scoped_quote(c.owner.state.owner, timedelta(seconds=10))
    qualified = await c.reader.qualify(result, result.routes[0], before, NOW)
    assert qualified.eligible
    assert qualified.observed_at == NOW - timedelta(seconds=10)
    c.indicative.assert_not_awaited()


@pytest.mark.asyncio
async def test_product_session_at_old_bid_does_not_block_an_open_current_documented_interval(
    original_preflight,
):
    c = original_preflight

    def day(kind, day):
        if kind != "WARRANT" or day != NOW.date():
            return owners.existing.original_day(kind, day)
        return SessionDay(
            day,
            "SESSION",
            (SessionWindow(NOW - timedelta(seconds=30), NOW + timedelta(seconds=60)),),
            "Synthetic product session document",
        )

    c.owner.state.day = day
    result = await read(c)
    assert result.prerequisite_reasons == ()
    assert "OUTSIDE_DOCUMENTED_PRODUCT_SESSION" in result.quote_context_reasons


@pytest.mark.asyncio
async def test_missing_original_product_unit_cannot_be_repaired_by_another_provider(
    original_preflight,
):
    c = original_preflight
    c.owner.state.price_scale = owners.scales.scale_evidence(missing=True)
    result = await read(c)
    assert result.prerequisite_reasons
    assert any(reason.startswith("PRODUCT_") for reason in result.prerequisite_reasons)
