"""A purpose-qualified route cannot drift at the following passive price read."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.features.market_data.domain.enums import (
    CacheStatus,
    MarketDataCapability,
    MarketDataProvider,
    QualityStatus,
)
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.service.quote_acquisition import QuoteAcquisitionResult
from app.features.market_data.service.quote_suitability import QuotePurpose
from app.features.market_data.service.types import MarketDataResult
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuationService,
    _ValuationContext,
    _ValuationListing,
)
from app.features.position_monitoring.service.quote_acquisition import AcquiringProductValuations
from app.features.position_monitoring.service.quote_sources import (
    MultiSourceWarrantQuoteResolver,
    NamedWarrantQuoteSource,
)
from app.features.trade_position.domain.models import Position
from app.features.trade_position.service.valuation_basis import PositionValuationBasis

NOW = datetime(2026, 12, 11, 12, tzinfo=UTC)


def context_and_providers():
    trade, position, warrant, first, chosen = (uuid4() for _ in range(5))
    basis = PositionValuationBasis(
        "position-unrealized-gross-v1",
        "synthetic-only-basis",
        Position(
            position,
            trade,
            warrant,
            10,
            Decimal("10"),
            Decimal("1"),
            NOW - timedelta(days=1),
            NOW - timedelta(days=1),
        ),
        "EUR",
        "KNOWN",
        (),
        (),
    )
    listings = tuple(_ValuationListing(item, "SYNTHETIC", "EUR") for item in (first, chosen))
    context = _ValuationContext(
        uuid4(), basis, listings[0], listings, first, None, None, None, None
    )

    def provider(name, bid):
        async def read(request):
            return MarketDataResult(
                WarrantQuoteSnapshot(
                    request.warrant_listing_id,
                    Decimal(bid),
                    Decimal(bid) + Decimal("0.02"),
                    "EUR",
                    "DE000TEST001",
                    "XSTU",
                    NOW - timedelta(seconds=5),
                ),
                name,
                MarketDataCapability.WARRANT_LISTING_QUOTE,
                request.correlation_id,
                NOW,
                CacheStatus.HIT,
                QualityStatus.VALID,
                (),
                0,
                0,
            )

        return SimpleNamespace(get_warrant_listing_quote=AsyncMock(side_effect=read))

    preferred = provider(MarketDataProvider.EODHD, "2.90")
    selected = provider(MarketDataProvider.FRANKFURT_QUOTES, "1.20")
    service = ProductPositionValuationService(
        database=SimpleNamespace(),
        quote_resolver=MultiSourceWarrantQuoteResolver(
            (
                NamedWarrantQuoteSource("EODHD", preferred),
                NamedWarrantQuoteSource("FRANKFURT_QUOTES", selected),
            )
        ),
    )
    service._read_context = AsyncMock(return_value=context)
    outcome = QuoteAcquisitionResult(
        purpose=QuotePurpose.INDICATIVE_DISPLAY.value,
        status="USABLE",
        reason="QUOTE_SUITABLE_FOR_PURPOSE",
        assessed_at=NOW,
        route_count=2,
        selected_source="FRANKFURT_QUOTES",
        listing_id=chosen,
        observed_at=NOW - timedelta(seconds=5),
        retrieved_at=NOW,
        time_basis="SOURCE_QUOTE_TIME",
        bid=Decimal("1.20"),
        currency="EUR",
        trade_id=trade,
        position_id=position,
        warrant_id=warrant,
    )
    return SimpleNamespace(
        service=service, context=context, outcome=outcome, preferred=preferred, selected=selected
    )


@pytest.mark.asyncio
async def test_active_consumer_keeps_qualified_route_despite_better_ranked_other_quote():
    c = context_and_providers()
    acquisition = SimpleNamespace(acquire=AsyncMock(return_value=c.outcome), _products=c.service)
    result = await AcquiringProductValuations(
        acquisition, QuotePurpose.INDICATIVE_DISPLAY
    ).for_trade(c.outcome.trade_id)
    assert result.quote_acquisition_usable is True
    assert result.selected_source == c.outcome.selected_source
    assert result.quote_listing_id == c.outcome.listing_id and result.bid == Decimal("1.20")
    c.preferred.get_warrant_listing_quote.assert_not_awaited()
    c.selected.get_warrant_listing_quote.assert_awaited_once()
    assert (
        c.selected.get_warrant_listing_quote.call_args.args[0].warrant_listing_id
        == c.outcome.listing_id
    )


@pytest.mark.parametrize("source,other_listing", [("FRANKFURT_QUOTES", False), ("EODHD", True)])
@pytest.mark.asyncio
async def test_transient_valuation_request_cannot_override_a_fixed_source_or_listing(
    source, other_listing
):
    c = context_and_providers()
    fixed = replace(
        c.context,
        candidate_listings=(c.context.listing,),
        bound_source_name="EODHD",
        selection_status="SELECTED",
    )
    c.service._read_context.return_value = fixed
    result = await c.service.for_trade(
        c.outcome.trade_id,
        quote_source=source,
        quote_listing_id=c.outcome.listing_id if other_listing else fixed.listing.id,
    )
    assert result.reason == "WARRANT_QUOTE_ACQUISITION_CHANGED"
    assert result.monitoring_usable is False
    c.preferred.get_warrant_listing_quote.assert_not_awaited()
    c.selected.get_warrant_listing_quote.assert_not_awaited()


@pytest.mark.asyncio
async def test_quote_replaced_after_qualification_remains_not_evaluable_until_requalified():
    c = context_and_providers()
    outcome = replace(c.outcome, bid=Decimal("1.19"))
    acquisition = SimpleNamespace(acquire=AsyncMock(return_value=outcome), _products=c.service)
    result = await AcquiringProductValuations(
        acquisition, QuotePurpose.INDICATIVE_DISPLAY
    ).for_trade(c.outcome.trade_id)
    assert result.bid == Decimal("1.20")
    assert result.monitoring_usable is False and result.quote_acquisition_usable is False
    assert result.quote_acquisition_reason == "WARRANT_QUOTE_ACQUISITION_CHANGED"


@pytest.mark.asyncio
async def test_partial_transient_route_is_rejected_before_any_read():
    c = context_and_providers()
    with pytest.raises(ValueError, match="QUOTE_VALUATION_ROUTE_INCOMPLETE"):
        await c.service.for_trade(c.outcome.trade_id, quote_source="EODHD")
    c.service._read_context.assert_not_awaited()
