"""One independent, free-only delayed reference window after the reviewed gettex close."""

import asyncio
import logging
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from functools import partial
from uuid import UUID
from zoneinfo import ZoneInfo

import httpx
from pydantic import SecretStr
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert

from app.core.config.settings import LeewayCloseSettings
from app.database import DatabaseManager
from app.features.market_data.domain.gettex_sessions import gettex_closing_file_end
from app.features.market_data.persistence.models import (
    LeewayClosePollModel,
    LeewayCloseReferenceModel,
)
from app.features.product.domain.models import WarrantLifecycle
from app.features.product.persistence.models import WarrantModel
from app.features.trade_position.persistence.models import PositionModel, TradeModel
from app.providers.leeway.client import CloseReference, LeewayClient, LeewayError
from app.providers.sparcero.client import valid_isin

logger = logging.getLogger(__name__)
BERLIN = ZoneInfo("Europe/Berlin")
# 50 advertised free calls/day, reserve 10 for ordinary diagnostics. One symbol
# per request, no historical bootstrap, network retries or paid fallback.
MAX_REQUESTS = 40
PUBLICATION_DELAY = timedelta(minutes=20)
Owner = tuple[UUID, UUID, str]


def session_close_due(now: datetime) -> datetime | None:
    if now.utcoffset() is None:
        return None
    close = gettex_closing_file_end(now)
    if (
        close is None
        or close.astimezone(BERLIN).date() != now.astimezone(BERLIN).date()
        or now < close + PUBLICATION_DELAY
    ):
        return None
    return close


def daily_symbols(isins: set[str], day: date) -> list[str]:
    ordered = sorted(isins)
    # Large holdings rotate fairly across sessions, while no individual ISIN
    # consumes more than one query unit per slot.
    if len(ordered) <= MAX_REQUESTS:
        return ordered
    offset = day.toordinal() * MAX_REQUESTS % len(ordered)
    return (ordered[offset:] + ordered[:offset])[:MAX_REQUESTS]


async def open_warrants(database: DatabaseManager) -> set[Owner]:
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
    return {(w, p, i) for w, p, i in rows if isinstance(i, str) and valid_isin(i)}


async def _save(
    database: DatabaseManager, owners: set[Owner], day: date, ref: CloseReference
) -> bool:
    # Revalidate live membership before persistence. A former position or a
    # replacement ISIN is not silently assigned this observation.
    wanted = owners & await open_warrants(database)
    rows = [
        dict(
            workspace_id=w,
            warrant_id=p,
            isin=i,
            trading_date=day,
            mic=ref.mic,
            currency=ref.currency,
            price=ref.price,
            observed_at=ref.observed_at,
            retrieved_at=ref.retrieved_at,
            delayed=ref.delayed,
            stale=ref.stale,
        )
        for w, p, i in wanted
        if i == ref.isin
    ]
    if not rows:
        return False
    async with database.session_context() as session:
        await session.execute(
            insert(LeewayCloseReferenceModel).values(rows).on_conflict_do_nothing()
        )
        await session.execute(
            update(LeewayClosePollModel)
            .where(LeewayClosePollModel.trading_date == day)
            .values(observed=LeewayClosePollModel.observed + 1)
        )
        await session.commit()
    return True


async def run_due_leeway_close(
    database: DatabaseManager,
    client: LeewayClient,
    now: datetime,
    *,
    authorized: Callable[[], bool],
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> None:
    close = session_close_due(now)
    if close is None or not authorized():
        return
    day = close.astimezone(BERLIN).date()
    async with database.session_context() as session:
        if await session.get(LeewayClosePollModel, day) is not None:
            return

    owners = await open_warrants(database)
    isins = sorted({i[2] for i in owners})
    if not isins or not authorized():
        return
    selected = daily_symbols(set(isins), day)
    async with database.session_context() as session:
        claim = await session.scalar(
            insert(LeewayClosePollModel)
            .values(
                trading_date=day,
                claimed_at=now,
                session_close=close,
                status="RUNNING",
                requested=len(isins),
                attempted=0,
                observed=0,
            )
            .on_conflict_do_nothing()
            .returning(LeewayClosePollModel.trading_date)
        )
        await session.commit()
    if claim is None:
        return

    attempted, observed = 0, 0
    status = "COMPLETE"
    try:
        for index, isin in enumerate(selected):
            if index:
                await asyncio.sleep(0.25)
            if not authorized():
                status = "AUTHORIZATION_REVOKED"
                break
            if session_close_due(clock()) != close:
                status = "WINDOW_ENDED"
                break
            if not any(i[2] == isin for i in owners & await open_warrants(database)):
                continue
            # Reserve/count every attempt, even if the request times out.
            attempted += 1
            async with database.session_context() as session:
                await session.execute(
                    update(LeewayClosePollModel)
                    .where(LeewayClosePollModel.trading_date == day)
                    .values(attempted=attempted)
                )
                await session.commit()
            if not authorized():
                status = "AUTHORIZATION_REVOKED"
                break
            if session_close_due(clock()) != close:
                status = "WINDOW_ENDED"
                break
            ref = await client.closing_reference(isin, close)
            if not authorized():
                status = "AUTHORIZATION_REVOKED"
                break
            if ref is not None and ref.isin == isin and await _save(database, owners, day, ref):
                observed += 1
        if status == "COMPLETE" and observed < len(isins):
            status = "PARTIAL"
    except LeewayError as err:
        # 401/402/403/429 or other failures halt the slot. Never upgrade or retry.
        status = err.reason
    except asyncio.CancelledError:
        status = "INTERRUPTED"
        raise
    except Exception:
        status = "FAILED"
        raise
    finally:
        async with database.session_context() as session:
            await session.execute(
                update(LeewayClosePollModel)
                .where(LeewayClosePollModel.trading_date == day)
                .values(
                    status=status,
                    completed_at=clock(),
                    attempted=attempted,
                    observed=observed,
                )
            )
            await session.commit()


def _authorized(settings: LeewayCloseSettings, key: SecretStr) -> bool:
    return settings.resolve_key() == key


async def run_leeway_close_forever(
    database: DatabaseManager, settings: LeewayCloseSettings
) -> None:
    while True:
        key = settings.resolve_key()
        if key is not None:
            try:
                async with httpx.AsyncClient(
                    timeout=settings.timeout_seconds, follow_redirects=False
                ) as http:
                    await run_due_leeway_close(
                        database,
                        LeewayClient(http, key.get_secret_value()),
                        datetime.now(UTC),
                        authorized=partial(_authorized, settings, key),
                    )
            except Exception:
                # A provider exception may contain credentials, URL or holdings.
                logger.warning("leeway_close_refresh_failed")
        await asyncio.sleep(60)
