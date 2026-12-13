"""Passive purpose diagnostics and the explicit targeted acquisition command."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from app.features.market_data.service.quote_acquisition import QuoteAcquisitionResult
from app.features.market_data.service.quote_suitability import QuotePurpose
from app.features.position_monitoring.service.quote_acquisition import (
    PositionQuoteAcquisitionService,
)

router = APIRouter()


def get_quote_acquisition(request: Request) -> PositionQuoteAcquisitionService:
    service: PositionQuoteAcquisitionService = request.app.state.position_quote_acquisition
    return service


@router.get("/trades/{trade_id}/quote-acquisition", response_model=QuoteAcquisitionResult)
async def inspect_position_quote(
    trade_id: UUID,
    service: Annotated[PositionQuoteAcquisitionService, Depends(get_quote_acquisition)],
    purpose: QuotePurpose | None = None,
) -> QuoteAcquisitionResult:
    """Reassess saved evidence only; never fetch, schedule or confirm a route."""
    return await service.inspect(trade_id, purpose=purpose)


@router.post("/trades/{trade_id}/quote-acquisition", response_model=QuoteAcquisitionResult)
async def acquire_position_quote(
    trade_id: UUID,
    service: Annotated[PositionQuoteAcquisitionService, Depends(get_quote_acquisition)],
    purpose: QuotePurpose | None = None,
) -> QuoteAcquisitionResult:
    """Use the same bounded acquisition command as automatic monitoring."""
    return await service.acquire(trade_id, purpose=purpose)
