"""One opt-in daily status attempt, independent of alert episodes and price fetches."""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.core.config.settings import TelegramSettings
from app.database import DatabaseManager
from app.features.market_data.domain.gettex_sessions import gettex_closing_file_end
from app.features.notification.domain.models import DeliveryResult, DeliveryStatus
from app.features.notification.persistence.models import DailyTelegramStatusModel
from app.features.notification.service.delivery import NotificationDeliveryAdapter
from app.features.notification.service.status_formatter import (
    TelegramStatusInput,
    format_daily_status,
    telegram_chunks,
)

logger = logging.getLogger(__name__)
BERLIN = ZoneInfo("Europe/Berlin")
STATUS_CUTOFF = time(22, 45)
DESTINATION = "telegram_default"


@dataclass(frozen=True, slots=True)
class DailyStatusSlot:
    day: date
    cutoff: datetime
    gettex_close: datetime


def current_status_slot(now: datetime) -> DailyStatusSlot | None:
    """Use a named Berlin digest cutoff, not a purported global trading close.

    No old-day catch-up, weekend replays, or guessed exchange calendar years.
    On an early gettex close the digest still waits for the same daily cutoff.
    """
    if now.utcoffset() is None:
        return None
    local = now.astimezone(BERLIN)
    if local.time() < STATUS_CUTOFF:
        return None
    close = gettex_closing_file_end(now)
    if close is None or close.astimezone(BERLIN).date() != local.date():
        return None
    cutoff = datetime.combine(local.date(), STATUS_CUTOFF, BERLIN)
    return DailyStatusSlot(local.date(), cutoff, close)


@dataclass(frozen=True, slots=True)
class DailyStatusDelivery:
    local_date: date
    status: str
    snapshot_at: datetime
    completed_at: datetime | None
    chunks_total: int
    chunks_accepted: int
    chunks_without_result: int


async def latest_daily_status(
    database: DatabaseManager, workspace_id: UUID, *, destination: str = DESTINATION
) -> DailyStatusDelivery | None:
    """No body, chat ID, token or Telegram/market calls in the status response."""
    async with database.session_context() as session:
        row = await session.scalar(
            select(DailyTelegramStatusModel)
            .where(
                DailyTelegramStatusModel.workspace_id == workspace_id,
                DailyTelegramStatusModel.destination_key == destination,
            )
            .order_by(DailyTelegramStatusModel.local_date.desc())
            .limit(1)
        )
        return (
            DailyStatusDelivery(
                row.local_date,
                row.status,
                row.snapshot_at,
                row.completed_at,
                len(row.chunks),
                sum(chunk.get("status") == "ACCEPTED" for chunk in row.chunks),
                sum(chunk.get("status") in {"RESERVED", "CLAIMED"} for chunk in row.chunks),
            )
            if row is not None
            else None
        )


def _outcome(result: DeliveryResult) -> tuple[str, str | None, str | None]:
    """Only a real Telegram message ID confirms API acceptance, never user reading."""
    identifier = result.provider_message_id
    if (
        result.status is DeliveryStatus.DELIVERED
        and identifier
        and identifier.isascii()
        and identifier.isdigit()
        and len(identifier) <= 200
        and int(identifier) > 0
    ):
        return "ACCEPTED", identifier, None
    code = result.error_code or "TELEGRAM_DELIVERY_UNKNOWN"
    if not re.fullmatch(r"TELEGRAM_[A-Z0-9_]{1,80}", code):
        code = "TELEGRAM_DELIVERY_UNKNOWN"
    definitive = code in {
        "TELEGRAM_HTTP_400",
        "TELEGRAM_HTTP_401",
        "TELEGRAM_HTTP_403",
        "TELEGRAM_HTTP_404",
        "TELEGRAM_RATE_LIMIT",
    }
    # Timeouts, interrupted requests, 5xx and malformed replies may have arrived.
    # This noncritical daily lane never retries; alert transport is untouched.
    return ("REJECTED" if definitive else "UNCONFIRMED"), None, code


async def run_due_daily_status(
    *,
    database: DatabaseManager,
    workspace_id: UUID,
    settings: TelegramSettings,
    adapter: NotificationDeliveryAdapter,
    read_snapshot: Callable[[], Awaitable[TelegramStatusInput]],
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> None:
    if not settings.daily_status_opted_in:
        return
    slot = current_status_slot(now())
    if slot is None:
        return
    key = (workspace_id, slot.day, DESTINATION)
    async with database.session_context() as session:
        if await session.get(DailyTelegramStatusModel, key) is not None:
            return
    data = await read_snapshot()
    snapshot = data.snapshot
    claim_time = now()
    if (
        not settings.daily_status_opted_in
        or current_status_slot(claim_time) != slot
        or snapshot.generated_at.utcoffset() is None
        or not slot.cutoff <= snapshot.generated_at <= claim_time
    ):
        return
    body = format_daily_status(
        snapshot,
        cutoff=slot.cutoff,
        gettex_close=slot.gettex_close,
        changes=data.changes,
    )
    await dispatch_daily_digest(
        database=database,
        key=key,
        cutoff=slot.cutoff,
        snapshot_at=snapshot.generated_at,
        claim_time=claim_time,
        body=body,
        adapter=adapter,
        still_allowed=lambda: settings.daily_status_opted_in and current_status_slot(now()) == slot,
        now=now,
    )


async def dispatch_daily_digest(
    *,
    database: DatabaseManager,
    key: tuple[UUID, date, str],
    cutoff: datetime,
    snapshot_at: datetime,
    claim_time: datetime,
    body: str,
    adapter: NotificationDeliveryAdapter,
    still_allowed: Callable[[], bool],
    now: Callable[[], datetime],
    heading: str = "📋 Tagesstatus",
) -> None:
    """Shared at-most-once transport; independent immutable key per digest lane."""
    if not still_allowed():
        return
    chunks = telegram_chunks(body, heading=heading)
    # Commit the immutable day key and message before any transport. A restart
    # after this point cannot enqueue or send the same status a second time.
    async with database.session_context() as session:
        claim = await session.scalar(
            insert(DailyTelegramStatusModel)
            .values(
                workspace_id=key[0],
                local_date=key[1],
                destination_key=key[2],
                cutoff_at=cutoff,
                snapshot_at=snapshot_at,
                claimed_at=claim_time,
                status="CLAIMED",
                body=body,
                chunks=[{"body": chunk, "status": "RESERVED"} for chunk in chunks],
            )
            .on_conflict_do_nothing()
            .returning(DailyTelegramStatusModel.local_date)
        )
        await session.commit()
    if claim is None:
        return
    for index, chunk_body in enumerate(chunks):
        if not still_allowed():
            await _cancel_remaining(database, key, now(), "TELEGRAM_STATUS_DISABLED_OR_SLOT_CLOSED")
            return
        # Persist an individual prepared attempt before dispatch. The day claim
        # owns all chunks atomically; an interrupted worker cannot replay one.
        async with database.session_context() as session:
            row = await session.get(DailyTelegramStatusModel, key, with_for_update=True)
            if row is None or row.chunks[index].get("status") != "RESERVED":
                return
            parts = [dict(part) for part in row.chunks]
            parts[index].update(status="CLAIMED", claimed_at=now().isoformat())
            row.chunks = parts
            await session.commit()
        if not still_allowed():
            result: tuple[str, str | None, str | None] = (
                "CANCELLED",
                None,
                "TELEGRAM_STATUS_DISABLED_OR_SLOT_CLOSED",
            )
        else:
            try:
                result = _outcome(await adapter.deliver(body=chunk_body))
            except Exception:
                result = "UNCONFIRMED", None, "TELEGRAM_DELIVERY_UNKNOWN"
        status, provider_message_id, error_code = result
        async with database.session_context() as session:
            row = await session.get(DailyTelegramStatusModel, key, with_for_update=True)
            if row is None or row.chunks[index].get("status") != "CLAIMED":
                return
            parts = [dict(part) for part in row.chunks]
            parts[index].update(
                status=status,
                provider_message_id=provider_message_id,
                error_code=error_code,
                completed_at=now().isoformat(),
            )
            row.chunks = parts
            _complete_if_terminal(row, now())
            await session.commit()
        if status != "ACCEPTED":
            # Stop after a rejected/uncertain response. Later chunks were not
            # attempted. Preserve partial acceptance; never replay the day.
            await _cancel_remaining(database, key, now(), "TELEGRAM_PRIOR_CHUNK_NOT_ACCEPTED")
            return


def _complete_if_terminal(row: DailyTelegramStatusModel, now: datetime) -> None:
    statuses = {part.get("status") for part in row.chunks}
    if statuses & {"RESERVED", "CLAIMED"}:
        return
    if statuses == {"ACCEPTED"}:
        row.status = "ACCEPTED"
    elif "ACCEPTED" in statuses:
        row.status = "PARTIAL"
    elif statuses == {"CANCELLED"}:
        row.status = "CANCELLED"
    elif "UNCONFIRMED" in statuses:
        row.status = "UNCONFIRMED"
    else:
        row.status = "REJECTED"
    row.completed_at = now
    row.provider_message_id = (
        row.chunks[0].get("provider_message_id") if len(row.chunks) == 1 else None
    )
    row.error_code = next(
        (part.get("error_code") for part in row.chunks if part.get("error_code")), None
    )


async def _cancel_remaining(
    database: DatabaseManager, key: tuple[UUID, date, str], now: datetime, reason: str
) -> None:
    async with database.session_context() as session:
        row = await session.get(DailyTelegramStatusModel, key, with_for_update=True)
        if row is None:
            return
        parts = [dict(part) for part in row.chunks]
        for part in parts:
            if part.get("status") == "RESERVED":
                part.update(status="CANCELLED", error_code=reason, completed_at=now.isoformat())
        row.chunks = parts
        _complete_if_terminal(row, now)
        await session.commit()


async def run_daily_status_forever(
    *,
    database: DatabaseManager,
    workspace_id: UUID,
    settings: TelegramSettings,
    adapter: NotificationDeliveryAdapter,
    read_snapshot: Callable[[], Awaitable[TelegramStatusInput]],
) -> None:
    while True:
        try:
            await run_due_daily_status(
                database=database,
                workspace_id=workspace_id,
                settings=settings,
                adapter=adapter,
                read_snapshot=read_snapshot,
            )
        except Exception:
            logger.warning("daily_telegram_status_unavailable")
        await asyncio.sleep(60)
