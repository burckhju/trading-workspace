"""Passive local Leeway close-reference status. GET cannot cause provider traffic."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select

from app.core.di import ApplicationContainer, get_container
from app.features.market_data.persistence.models import (
    LeewayClosePollModel,
    LeewayCloseReferenceModel,
)
from app.features.market_data.service.leeway_close import MAX_REQUESTS, open_warrants

router = APIRouter()
WORKSPACE_ID = UUID("00000000-0000-4000-8000-000000000001")


class LeewayReference(BaseModel):
    isin: str
    mic: str
    currency: str
    price: Decimal
    observed_at: datetime
    retrieved_at: datetime
    trading_date: date
    delayed: bool
    stale: bool | None
    price_kind: str = "LAST_PROVIDER_PRICE_REFERENCE_ONLY"


class LeewayCloseStatus(BaseModel):
    configured: bool
    price_scope: str = "CLOSE_WINDOW_LAST_PROVIDER_PRICE_REFERENCE_ONLY"
    reason: str | None = None
    limit: int = MAX_REQUESTS
    trading_date: date | None = None
    session_close: datetime | None = None
    status: str | None = None
    requested: int = 0
    attempted: int = 0
    observed: int = 0
    references: list[LeewayReference] = []


@router.get("/leeway/close-status", response_model=LeewayCloseStatus)
async def leeway_close_status(
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> LeewayCloseStatus:
    settings = container.settings.market_data.leeway_close
    if not settings.configured:
        return LeewayCloseStatus(configured=False, reason="FREE_ACCESS_AND_RETENTION_UNCONFIRMED")
    owners = await open_warrants(container.database)
    async with container.database.session_context() as session:
        poll = await session.scalar(
            select(LeewayClosePollModel).order_by(LeewayClosePollModel.trading_date.desc()).limit(1)
        )
        if poll is None:
            return LeewayCloseStatus(configured=True, reason="WAITING_FOR_FIRST_CLOSE")
        refs = (
            await session.scalars(
                select(LeewayCloseReferenceModel)
                .where(
                    LeewayCloseReferenceModel.workspace_id == WORKSPACE_ID,
                    LeewayCloseReferenceModel.trading_date == poll.trading_date,
                )
                .order_by(LeewayCloseReferenceModel.isin)
            )
        ).all()
        if not settings.configured:
            return LeewayCloseStatus(
                configured=False, reason="FREE_ACCESS_AND_RETENTION_UNCONFIRMED"
            )
        return LeewayCloseStatus(
            configured=True,
            trading_date=poll.trading_date,
            session_close=poll.session_close,
            status=poll.status,
            requested=poll.requested,
            attempted=poll.attempted,
            observed=poll.observed,
            references=[
                LeewayReference(
                    isin=row.isin,
                    mic=row.mic,
                    currency=row.currency,
                    price=row.price,
                    observed_at=row.observed_at,
                    retrieved_at=row.retrieved_at,
                    trading_date=row.trading_date,
                    delayed=row.delayed,
                    stale=row.stale,
                )
                for row in refs
                if (row.workspace_id, row.warrant_id, row.isin) in owners
            ],
        )
