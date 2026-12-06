"""Explicit scanner-to-Candidate handoff against registered US stock listings."""

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_database_session
from app.features.candidate.service.application import CandidateService
from app.features.market.service.stock_listing_identity import (
    RegisteredStockListing,
    match_active_us_stock_listing,
)
from app.features.scanner.persistence import ScannerDataset, ScannerHandoff, ScannerRun
from app.shared.utils.datetime import utc_now

router = APIRouter()
Session = Annotated[AsyncSession, Depends(get_database_session)]
WORKSPACE_ID = UUID("00000000-0000-4000-8000-000000000001")


class Matches(BaseModel):
    choices: list[RegisteredStockListing]
    candidate_id: UUID | None


class HandoffRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    underlying_id: UUID
    listing_id: UUID
    confirmed: Literal[True]


class HandoffResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    underlying_id: UUID
    listing_id: UUID
    candidate_id: UUID


async def _member(
    session: AsyncSession, run_id: UUID, symbol: str, *, lock: bool = False
) -> dict[str, Any]:
    query = (
        select(
            ScannerDataset.data_kind, ScannerDataset.payload["members"], ScannerRun.result["stocks"]
        )
        .join(ScannerRun, ScannerRun.dataset_id == ScannerDataset.id)
        .where(ScannerRun.id == run_id, ScannerDataset.workspace_id == WORKSPACE_ID)
    )
    if lock:
        query = query.with_for_update(of=ScannerRun)
    row = (await session.execute(query)).one_or_none()
    if row is None:
        raise HTTPException(404, "Unbekannter Scannerlauf.")
    kind, members, stocks = row
    if kind != "MARKET":
        raise HTTPException(409, "Synthetische Daten sind für eine Übergabe gesperrt.")
    stock = next((item for item in stocks if item["symbol"] == symbol), None)
    if not stock or stock["status"] not in {"WATCH", "PLANNING_SCENARIO"}:
        raise HTTPException(409, "Diese Aktie ist kein übergabefähiger Prüfkandidat.")
    member: dict[str, Any] = next(m for m in members if m["symbol"] == symbol)
    return member


async def _matches(
    session: AsyncSession, member: dict[str, Any], *, lock: bool = False
) -> list[RegisteredStockListing]:
    return await match_active_us_stock_listing(
        session,
        workspace_id=WORKSPACE_ID,
        isin=member.get("isin"),
        mic=member.get("mic"),
        ticker=member["symbol"],
        lock=lock,
    )


@router.get("/runs/{run_id}/stocks/{symbol}/matches")
async def matching_stocks(run_id: UUID, symbol: str, session: Session) -> Matches:
    member = await _member(session, run_id, symbol)
    previous = await session.get(ScannerHandoff, (run_id, symbol))
    return Matches(
        choices=await _matches(session, member),
        candidate_id=previous.candidate_id if previous else None,
    )


@router.post("/runs/{run_id}/stocks/{symbol}/handoff")
async def handoff(
    run_id: UUID,
    symbol: str,
    body: HandoffRequest,
    session: Session,
    actor: Annotated[
        str, Header(alias="X-Actor-Name", min_length=1, max_length=200)
    ] = "Trading Workspace User",
) -> HandoffResult:
    member = await _member(session, run_id, symbol, lock=True)
    previous = await session.get(ScannerHandoff, (run_id, symbol))
    if previous:
        if (previous.underlying_id, previous.listing_id) != (body.underlying_id, body.listing_id):
            raise HTTPException(
                409, "Für diesen Lauf wurde bereits ein anderer Basiswert bestätigt."
            )
        return HandoffResult.model_validate(previous)
    matches = await _matches(session, member, lock=True)
    if not any(
        m.listing_id == body.listing_id and m.underlying_id == body.underlying_id for m in matches
    ):
        raise HTTPException(409, "ISIN, aktives US-Aktienlisting und Ticker müssen übereinstimmen.")
    candidate = await CandidateService(session).create(
        WORKSPACE_ID, body.underlying_id, actor, commit=False
    )
    link = ScannerHandoff(
        run_id=run_id,
        symbol=symbol,
        underlying_id=body.underlying_id,
        listing_id=body.listing_id,
        candidate_id=candidate.id,
        created_at=utc_now(),
        created_by=actor,
    )
    session.add(link)
    result = HandoffResult.model_validate(link)
    await session.commit()
    return result
