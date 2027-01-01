"""Private daily summary of archived market GD50 runs, with no price/provider calls."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import or_, select

from app.core.config.settings import TelegramSettings
from app.database import DatabaseManager
from app.features.notification.persistence.models import DailyTelegramStatusModel
from app.features.notification.service.daily_status import BERLIN, dispatch_daily_digest
from app.features.notification.service.delivery import NotificationDeliveryAdapter
from app.features.scanner.gd50 import METHOD_VERSION
from app.features.scanner.gd50_collect import PUBLISHING_LAG
from app.features.scanner.inputs import published_sessions
from app.features.scanner.persistence import ScannerDataset, ScannerRun

logger = logging.getLogger(__name__)
SCANNER_DESTINATION = "telegram_gd50"
CUTOFF = time(7)
END = time(12)
SECTOR_NAMES = {
    "XLE": "Energie",
    "XLB": "Grundstoffe",
    "XLI": "Industrie",
    "XLY": "Zyklischer Konsum",
    "XLP": "Basiskonsum",
    "XLV": "Gesundheit",
    "XLF": "Finanzen",
    "XLK": "Technologie",
    "XLC": "Kommunikation",
    "XLU": "Versorger",
    "XLRE": "Immobilien",
}


@dataclass(frozen=True, slots=True)
class ScannerSlot:
    day: date
    market_day: date
    cutoff: datetime


def scanner_slot(now: datetime) -> ScannerSlot | None:
    """One morning after each documented US session, including Saturdays."""
    if now.utcoffset() is None:
        return None
    local = now.astimezone(BERLIN)
    if not CUTOFF <= local.time() < END:
        return None
    market_day = local.date() - timedelta(days=1)
    close = published_sessions().get(market_day)
    if close is None or close + PUBLISHING_LAG > now:
        return None
    return ScannerSlot(local.date(), market_day, datetime.combine(local.date(), CUTOFF, BERLIN))


def _percent(raw: str | None) -> str:
    if raw is None:
        return "nicht belegt"
    n = Decimal(raw)
    if not n.is_finite():
        raise ValueError("Nicht endlicher Kennwert.")
    return f"{n:+.2f}".replace(".", ",") + " %"


def _coverage(result: dict[str, Any]) -> tuple[bool, int, int]:
    data = result["gd50"]
    return (
        data["complete"] is True,
        sum(s["checked"] for s in data["sectors"]),
        sum(s["evaluability"] == "VALID" for s in data["sectors"]),
    )


def format_scanner_status(
    market_day: date, result: dict[str, Any] | None, *, previous_day: date | None = None
) -> str:
    lines = ["📈 Aktien-Scanner · Tagesinfo", f"US-Handelstag: {market_day:%d.%m.%Y}"]
    if result is None:
        lines.append("Kein belegter Scannerlauf für diesen Handelstag.")
        if previous_day is not None:
            lines.append(f"Letzter gespeicherter Markt-Lauf: {previous_day:%d.%m.%Y}.")
        lines.append(
            "Aktualisierung im Trading Workspace erforderlich. Keine Aussage zu neuen Signalen."
        )
        return "\n".join(lines)
    if (
        result.get("as_of") != market_day.isoformat()
        or result.get("model_version") != METHOD_VERSION
    ):
        raise ValueError("Scannerstichtag oder Methode stimmt nicht.")
    data = result["gd50"]
    sectors = data["sectors"]
    stocks = data["stocks"]
    complete, checked, known = _coverage(result)
    selected = [s for s in sectors if s["selected"]]
    lines += [
        f"Sektoren geprüft: {known}/11 · positiv (20 Handelstage): {len(selected)}",
        f"Marktvergleich SPY (20 Handelstage): {_percent(data['benchmark_return_20'])}",
    ]
    for sector in selected:
        label = SECTOR_NAMES[sector["etf"]]
        expected = sector["expected"] if sector["membership_complete"] else "?"
        lines.append(
            f"• {label}: {_percent(sector['return_20'])} · {sector['checked']}/{expected} Aktien"
        )
    coverage_text = "vollständig im gewählten Umfang" if complete else "unvollständig"
    lines.append(f"Aktien geprüft: {checked} · {coverage_text}")
    candidates = [s for s in stocks if s["status"] in {"RECOVERY", "CROSS_ONLY"}]
    for status, label in (
        ("RECOVERY", "Erholung nach Tief"),
        ("CROSS_ONLY", "Nur GD50-Ausbruch"),
    ):
        subset = [s for s in candidates if s["status"] == status]
        lines.append(f"{label}: {len(subset)}")
        for stock in subset[:15]:
            signal = date.fromisoformat(stock["signal_date"])
            if signal > market_day:
                raise ValueError("Signal nach Stichtag.")
            age = "neu" if signal == market_day else "weiterhin im 5-Tage-Fenster"
            lines.append(
                f"• {stock['symbol']} {' '.join(str(stock['name']).split())[:60]} · {age}, "
                f"Ausbruch {signal:%d.%m.} · "
                f"GD50 {_percent(stock['distance'])} · seit Tief {_percent(stock['recovery'])}"
            )
        if len(subset) > 15:
            lines.append(f"Weitere {len(subset) - 15} Treffer im Scanner.")
    if not candidates:
        lines.append(
            "Keine Treffer im geprüften Teil." if not complete else "Keine frischen GD50-Treffer."
        )
    if not complete:
        lines.append("Datenlücken: Nicht geprüfte Aktien/Sektoren sind keine Negativsignale.")
    lines.append("Details und Charts: Marktanalyse → Sektor- und Aktienscanner. Nur Beobachtung.")
    return "\n".join(lines)


async def read_scanner_status(
    database: DatabaseManager, workspace_id: UUID, market_day: date, at: datetime
) -> str:
    """Select best exact-day coverage, never reuse a stale/synthetic run as current."""
    conditions = (
        ScannerDataset.workspace_id == workspace_id,
        ScannerDataset.data_kind == "MARKET",
        ScannerRun.method_version == METHOD_VERSION,
        ScannerRun.created_at <= at,
        ScannerDataset.known_at <= at,
        or_(
            ScannerDataset.source.startswith("GD50 · EODHD Sektoren ·"),
            ScannerDataset.source.startswith("GD50 · State Street Originale + EODHD ·"),
        ),
    )
    async with database.session_context() as session:
        rows = (
            await session.scalars(
                select(ScannerRun)
                .join(ScannerDataset, ScannerRun.dataset_id == ScannerDataset.id)
                .where(*conditions, ScannerDataset.as_of == market_day)
                .order_by(ScannerRun.created_at.desc(), ScannerRun.id.desc())
            )
        ).all()
        if rows:
            # A later sector-only preview must not replace an earlier full stock run.
            best = max(rows, key=lambda row: _coverage(row.result))
            return format_scanner_status(market_day, best.result)
        previous = await session.scalar(
            select(ScannerDataset.as_of)
            .join(ScannerRun, ScannerRun.dataset_id == ScannerDataset.id)
            .where(*conditions, ScannerDataset.as_of < market_day)
            .order_by(ScannerDataset.as_of.desc())
            .limit(1)
        )
        return format_scanner_status(market_day, None, previous_day=previous)


async def run_due_scanner_status(
    *,
    database: DatabaseManager,
    workspace_id: UUID,
    settings: TelegramSettings,
    adapter: NotificationDeliveryAdapter,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> None:
    if not settings.scanner_status_opted_in:
        return
    slot = scanner_slot(now())
    if slot is None:
        return
    key = (workspace_id, slot.day, SCANNER_DESTINATION)
    async with database.session_context() as session:
        if await session.get(DailyTelegramStatusModel, key) is not None:
            return
    at = now()
    body = await read_scanner_status(database, workspace_id, slot.market_day, at)
    claim_time = now()
    if not slot.cutoff <= at <= claim_time:
        return
    await dispatch_daily_digest(
        database=database,
        key=key,
        cutoff=slot.cutoff,
        snapshot_at=at,
        claim_time=claim_time,
        body=body,
        adapter=adapter,
        now=now,
        heading="📈 Aktien-Scanner",
        still_allowed=lambda: settings.scanner_status_opted_in and scanner_slot(now()) == slot,
    )


async def run_scanner_status_forever(
    *,
    database: DatabaseManager,
    workspace_id: UUID,
    settings: TelegramSettings,
    adapter: NotificationDeliveryAdapter,
) -> None:
    while True:
        try:
            await run_due_scanner_status(
                database=database,
                workspace_id=workspace_id,
                settings=settings,
                adapter=adapter,
            )
        except Exception:
            logger.warning("daily_scanner_telegram_status_unavailable")
        await asyncio.sleep(60)
