"""Passive diagnostics for the independent post-trade lane."""

from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select

from app.core.di import ApplicationContainer, get_container
from app.features.market_data.persistence.models import SparceroPollSlotModel

router = APIRouter()


class SparceroStatus(BaseModel):
    configured: bool
    price_scope: str = "POST_TRADE_REFERENCE_ONLY"
    attribution: str = "Data by Sparcero"
    last_slot_date: date | None = None
    last_slot: int | None = None
    last_status: str | None = None
    last_claimed_at: datetime | None = None
    last_completed_at: datetime | None = None
    requested: int = 0
    observed: int = 0
    recent_observed: int = 0
    historical_observed: int = 0


@router.get("/sparcero/status", response_model=SparceroStatus)
async def sparcero_status(
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> SparceroStatus:
    configured = container.settings.market_data.sparcero.configured
    async with container.database.session_context() as session:
        m = SparceroPollSlotModel
        latest = await session.scalar(
            select(m).order_by(m.trading_date.desc(), m.slot.desc()).limit(1)
        )
        if latest is None:
            return SparceroStatus(configured=configured)
        return SparceroStatus(
            configured=configured,
            last_slot_date=latest.trading_date,
            last_slot=latest.slot,
            last_status=latest.status,
            last_claimed_at=latest.claimed_at,
            last_completed_at=latest.completed_at,
            requested=latest.instruments_requested,
            observed=latest.instruments_observed,
            recent_observed=latest.recent_observed,
            historical_observed=latest.historical_observed,
        )
