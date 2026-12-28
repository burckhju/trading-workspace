"""Independent twice-daily post-trade collection; no quote or alert registration."""

import asyncio
import logging
from datetime import UTC, date, datetime, time
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert

from app.core.config.settings import SparceroSettings
from app.database import DatabaseManager
from app.features.market_data.persistence.models import (
    SparceroObservationModel,
    SparceroPollSlotModel,
)
from app.features.product.domain.models import WarrantLifecycle
from app.features.product.persistence.models import WarrantModel
from app.features.trade_position.persistence.models import PositionModel, TradeModel
from app.providers.sparcero.client import (
    BATCH_SIZE,
    SparceroClient,
    SparceroError,
    TradePrice,
    valid_isin,
)

logger = logging.getLogger(__name__)
BERLIN = ZoneInfo("Europe/Berlin")
# A small offset avoids exactly-on-the-hour traffic; local clock follows DST.
SLOTS = (time(10, 0, 37), time(17, 30, 37))
HISTORY_VENUES = ("XSTU", "XMUN", "XFRA", "XHAN")
MAX_HISTORY_INSTRUMENTS = 30


def current_slot(now: datetime) -> tuple[date, int] | None:
    local = now.astimezone(BERLIN)
    if local.weekday() >= 5:
        return None
    eligible = [index for index, slot in enumerate(SLOTS, start=1) if local.time() >= slot]
    return (local.date(), eligible[-1]) if eligible else None


async def _open_warrants(database: DatabaseManager) -> tuple[tuple[UUID, UUID, str], ...]:
    async with database.session_context() as session:
        rows = (
            await session.execute(
                select(WarrantModel.workspace_id, WarrantModel.id, WarrantModel.isin)
                .join(PositionModel, PositionModel.product_id == WarrantModel.id)
                .join(
                    TradeModel,
                    (TradeModel.id == PositionModel.trade_id)
                    & (TradeModel.workspace_id == WarrantModel.workspace_id),
                )
                .where(
                    WarrantModel.lifecycle_status == WarrantLifecycle.ACTIVE,
                    TradeModel.cancelled_at.is_(None),
                    PositionModel.open_quantity > 0,
                    PositionModel.closed_at.is_(None),
                    WarrantModel.isin.is_not(None),
                )
                .distinct()
            )
        ).all()
    return tuple((w, p, i) for w, p, i in rows if isinstance(i, str) and valid_isin(i))


async def _claim(
    database: DatabaseManager, slot: tuple[date, int], now: datetime, count: int
) -> bool:
    async with database.session_context() as session:
        claimed = await session.scalar(
            insert(SparceroPollSlotModel)
            .values(
                trading_date=slot[0],
                slot=slot[1],
                claimed_at=now,
                status="RUNNING",
                instruments_requested=count,
                instruments_observed=0,
                recent_observed=0,
                historical_observed=0,
            )
            .on_conflict_do_nothing()
            .returning(SparceroPollSlotModel.slot)
        )
        await session.commit()
    return claimed is not None


async def _cached_isins(
    database: DatabaseManager, identities: tuple[tuple[UUID, UUID, str], ...]
) -> set[str]:
    # Each workspace/identity owns its evidence. A row for another workspace or
    # an earlier ISIN never suppresses a missing product's initial backfill.
    async with database.session_context() as session:
        ids = {i[1] for i in identities}
        rows = (
            await session.execute(
                select(
                    SparceroObservationModel.workspace_id,
                    SparceroObservationModel.warrant_id,
                    SparceroObservationModel.isin,
                )
                .where(SparceroObservationModel.warrant_id.in_(ids))
                .distinct()
            )
        ).all()
    existing = {tuple(r) for r in rows}
    return {i[2] for i in identities if all(j in existing for j in identities if j[2] == i[2])}


async def _save(
    database: DatabaseManager,
    identities: tuple[tuple[UUID, UUID, str], ...],
    prices: list[TradePrice],
) -> set[str]:
    # Revalidate after HTTP without touching product/venue mappings, even for
    # newly added or removed positions. The original source MIC remains a string.
    still_open = set(await _open_warrants(database))
    wanted = set(identities) & still_open
    rows = [
        dict(
            id=uuid4(),
            workspace_id=workspace,
            warrant_id=warrant,
            isin=isin,
            venue_mic=p.venue_mic,
            currency=p.currency,
            price=p.price,
            price_kind=p.price_kind,
            observed_at=p.observed_at,
            retrieved_at=p.retrieved_at,
        )
        for workspace, warrant, isin in wanted
        for p in prices
        if p.isin == isin
    ]
    if rows:
        async with database.session_context() as session:
            # Never refresh the original retrieval clock of an unchanged observation.
            for start in range(0, len(rows), 500):
                await session.execute(
                    insert(SparceroObservationModel)
                    .values(rows[start : start + 500])
                    .on_conflict_do_nothing(constraint="uq_sparcero_trade_observation")
                )
            await session.commit()
    return {str(r["isin"]) for r in rows}


async def run_due_sparcero_refresh(
    database: DatabaseManager, client: SparceroClient, now: datetime
) -> None:
    slot = current_slot(now)
    if slot is None:
        return
    # Avoid scanning holdings once a claimed slot exists, including across restart.
    async with database.session_context() as session:
        if await session.get(SparceroPollSlotModel, slot) is not None:
            return
    identities = await _open_warrants(database)
    isins = sorted({i[2] for i in identities})
    if not isins or not await _claim(database, slot, now, len(isins)):
        return
    found: set[str] = set()
    recent: set[str] = set()
    history_found: set[str] = set()
    status = "COMPLETE"
    try:
        for start in range(0, len(isins), BATCH_SIZE):
            batch = isins[start : start + BATCH_SIZE]
            recent |= await _save(database, identities, await client.latest(batch))
            found |= recent
        # A missing recent trade is not a failed route. Reuse stored history;
        # only never-observed products get the bounded historical bootstrap.
        existing = await _cached_isins(database, identities)
        missing = [isin for isin in isins if isin not in found and isin not in existing]
        # For a large rotating depot, a product cannot be forever excluded by
        # alphabetical ordering of the bounded initial historical bootstrap.
        if missing:
            offset = ((slot[0].toordinal() * 2 + slot[1]) * MAX_HISTORY_INSTRUMENTS) % len(missing)
            missing = missing[offset:] + missing[:offset]
        for isin in missing[:MAX_HISTORY_INSTRUMENTS]:
            for mic in HISTORY_VENUES:
                try:
                    history = await client.history(isin, mic, now)
                except SparceroError as err:
                    if err.status == "HTTP_404":
                        continue
                    raise
                if history:
                    history_found |= await _save(database, identities, history)
                    found |= history_found
                    break
                # No rapid retries: each next venue is a distinct, bounded lookup.
                await asyncio.sleep(0.25)
        if len(found | existing) < len(isins):
            status = "PARTIAL"
    except SparceroError as err:
        # Auth/limit/transport errors stop this lane until the next regular slot.
        status = err.status
        logger.warning("sparcero_refresh_stopped", extra={"reason": status})
    except asyncio.CancelledError:
        status = "INTERRUPTED"
        raise
    except Exception:
        status = "FAILED"
        raise
    finally:
        async with database.session_context() as session:
            await session.execute(
                update(SparceroPollSlotModel)
                .where(
                    SparceroPollSlotModel.trading_date == slot[0],
                    SparceroPollSlotModel.slot == slot[1],
                )
                .values(
                    status=status,
                    completed_at=datetime.now(UTC),
                    instruments_observed=len(found),
                    recent_observed=len(recent),
                    historical_observed=len(history_found),
                )
            )
            await session.commit()


async def run_sparcero_forever(database: DatabaseManager, settings: SparceroSettings) -> None:
    while True:
        key = settings.resolve_key()
        if key is not None:
            try:
                async with httpx.AsyncClient(
                    timeout=settings.timeout_seconds, follow_redirects=False
                ) as http:
                    client = SparceroClient(http, key.get_secret_value())
                    await run_due_sparcero_refresh(database, client, datetime.now(UTC))
            except Exception as err:
                # No provider payload, secret, positions or raw exceptions.
                logger.warning("sparcero_refresh_failed", extra={"error_type": type(err).__name__})
        await asyncio.sleep(60)
