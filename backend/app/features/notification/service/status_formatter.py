"""Passive, aggregate-only Telegram status. Never fetch markets or send messages."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID
from zoneinfo import ZoneInfo

from app.features.notification.service.daily_change import DailyPriceChange

if TYPE_CHECKING:
    from app.features.operational_workspace.api.dtos import OperationalPositionsResponse
    from app.features.operational_workspace.service.rule_summary import RuleSummary

# Only the explicit, documented expected pause code is not a data defect.
_PLANNED_PAUSE = "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE"
_BERLIN = ZoneInfo("Europe/Berlin")


def _proven(rule: RuleSummary, at: datetime) -> bool:
    return (
        rule.status in {"CHECKED", "TRIGGERED"}
        and rule.basis in {"WARRANT", "UNDERLYING"}
        and bool(rule.currency)
        and bool(rule.source)
        and rule.checked_at is not None
        and rule.checked_at.utcoffset() is not None
        and rule.checked_at <= at
        and rule.valid_until is not None
        and rule.valid_until.utcoffset() is not None
        and rule.valid_until >= at
    )


@dataclass(frozen=True, slots=True)
class TelegramStatusInput:
    snapshot: OperationalPositionsResponse
    changes: dict[UUID, DailyPriceChange]


def format_status_preview(
    snapshot: OperationalPositionsResponse, changes: dict[UUID, DailyPriceChange] | None = None
) -> str:
    return _format_status(snapshot, changes=changes)


def format_daily_status(
    snapshot: OperationalPositionsResponse,
    *,
    cutoff: datetime,
    gettex_close: datetime,
    changes: dict[UUID, DailyPriceChange] | None = None,
) -> str:
    return _format_status(snapshot, cutoff=cutoff, gettex_close=gettex_close, changes=changes)


def _format_status(
    snapshot: OperationalPositionsResponse,
    *,
    cutoff: datetime | None = None,
    gettex_close: datetime | None = None,
    changes: dict[UUID, DailyPriceChange] | None = None,
) -> str:
    """Use the same validated rule summaries as the depot, not the quote count.

    One sampled position counts once per metric. A missing Stop or Target, unknown
    binding, repeated rule, or stale/cross-instrument reading never counts as full.
    No market state, portfolio value, notification success, or all-clear is inferred.
    """
    positions = snapshot.positions
    total = len(positions)
    if (
        snapshot.generated_at.utcoffset() is None
        or len({position.position_id for position in positions}) != total
    ):
        return "⚪ Depotstatus nicht beurteilbar: Stand oder Positionen nicht eindeutig."
    valued = full = partial = triggered = dated = no_checks = 0
    position_data_notices = 0
    ages: list[int] = []
    groups: Counter[str] = Counter()
    for position in positions:
        if "POSITION_DATA_UNAVAILABLE" in position.open_alert_types:
            position_data_notices += 1
        if position.market_value is not None:
            valued += 1
            observed = position.quote_observed_at
            if (
                position.valuation_status == "AVAILABLE"
                and position.quote_age_limit_exceeded is False
                and not position.analysis_warning
                and observed is not None
                and observed.utcoffset() is not None
                and observed <= snapshot.generated_at
                and position.quote_delay_seconds == 0
            ):
                dated += 1
            if (
                observed is not None
                and observed.utcoffset() is not None
                and observed <= snapshot.generated_at
            ):
                ages.append(int((snapshot.generated_at - observed).total_seconds()))
        kinds = Counter(rule.kind for rule in position.rule_checks)
        checked = [rule for rule in position.rule_checks if _proven(rule, snapshot.generated_at)]
        both = kinds == {"STOP": 1, "TARGET": 1} and len(checked) == 2
        if both:
            full += 1
        elif checked:
            partial += 1
        if not position.rule_checks:
            no_checks += 1
        if any(rule.status == "TRIGGERED" for rule in checked):
            triggered += 1
        if both:
            continue
        reasons = {
            rule.reason for rule in position.rule_checks if not _proven(rule, snapshot.generated_at)
        }
        # Multiple rule gaps on the same position contribute only once per category.
        if kinds != {"STOP": 1, "TARGET": 1}:
            groups["Stop-/Zielregel fehlt oder ist nicht eindeutig"] += 1
        if reasons and reasons == {_PLANNED_PAUSE} and kinds == {"STOP": 1, "TARGET": 1}:
            groups["Planmäßige Handelspause"] += 1
        elif reasons or kinds == {"STOP": 1, "TARGET": 1}:
            categories = set()
            for reason in reasons:
                if reason == _PLANNED_PAUSE:
                    categories.add("Planmäßige Handelspause")
                elif reason in {
                    "RULE_PRICE_BASIS_UNCONFIRMED",
                    "RULE_INSTRUMENT_MISMATCH",
                    "RULE_CURRENCY_MISMATCH",
                }:
                    categories.add("Regelbezug prüfen")
                elif reason in {
                    "WARRANT_QUOTE_STALE",
                    "COMPLETED_DAILY_PRICE_STALE",
                    "OUT_OF_ORDER_RULE_OBSERVATION",
                }:
                    categories.add("Kurs zu alt")
                elif reason in {
                    "WARRANT_RULE_BID_REQUIRED",
                    "NO_USABLE_WARRANT_QUOTE",
                    "NO_ACTIVE_UNDERLYING_MAPPING",
                    "NO_COMPLETED_DAILY_PRICE",
                }:
                    categories.add("Kursdaten fehlen oder sind ungeeignet")
                else:
                    categories.add("Kein belastbarer Prüfstand")
            for label in categories or {"Kein belastbarer Prüfstand"}:
                groups[label] += 1
    lines = [
        (
            "📋 Depotstatus · Vorschau (kein Telegram-Versand)"
            if cutoff is None
            else "📋 Tagesstatus · Depot"
        ),
        f"Stand: {snapshot.generated_at.astimezone(_BERLIN).isoformat()}",
        f"Offene Positionen: {total}",
        f"Mit Bewertungswert: {valued}/{total} "
        f"(davon {valued - dated} verzögert, indikativ, älter oder Zeitbezug offen)",
        f"Stop UND Ziel vollständig geprüft: {full}/{total}",
        f"Eingeschränkte oder fehlende Regelprüfung: {total - full}/{total} "
        f"(davon teilweise geprüft {partial}, ohne Regeln im Prüfstand {no_checks})",
        f"Positionen mit festgestellter Regelauslösung: {triggered}/{total}",
        f"Positionen mit offenen Datenhinweisen: {position_data_notices}/{total}",
    ]
    if cutoff is not None and gettex_close is not None:
        lines[2:2] = [
            f"Stichtag: {cutoff.astimezone(_BERLIN).isoformat()} (Berlin)",
            f"gettex-Zertifikate: planmäßiger Schluss {gettex_close.astimezone(_BERLIN):%H:%M}; "
            "kein gemeinsamer Börsenschluss aller Produkte.",
            "Heutige Basiswert-Tagesimporte und Schlussabrufe nicht vollständig nachgewiesen; "
            "Daten können noch ausstehen.",
        ]
    if ages:
        lines.append(
            f"Kursalter bei belegter Quellzeit: {min(ages) // 60} bis {max(ages) // 60} Min. "
            f"({len(ages)} Bewertungswerte)"
        )
    if groups:
        lines.append("Prüfbedarf (Positionen, Kategorien können sich überschneiden):")
        lines.extend(f"• {label}: {count}" for label, count in sorted(groups.items()))
    if positions:
        lines.append(
            "Tagesbewegung je Position (indikativ, Preisvergleich je Stück, kein persönlicher G/V):"
        )
        for number, position in enumerate(positions, 1):
            name = _short(position.product_name, 32)
            identifier = _short(
                position.product_wkn or position.product_isin or "Identität offen", 18
            )
            identity = f"{number}. {name} [{identifier}]"
            change = (changes or {}).get(position.position_id)
            if change is not None:
                pct = _signed(change.percent, places=2)
                delta = (
                    f", {_signed(change.difference)} EUR/Stk." if change.currency == "EUR" else ""
                )
                evidence = (
                    f"{change.venue_mic}/{_short(change.provider,20)} {change.label}; "
                    f"{change.previous_at.astimezone(_BERLIN):%d.%m. %H:%M} → "
                    f"{change.current_at.astimezone(_BERLIN):%d.%m. %H:%M}"
                )
                lines.append(f"{identity}: {pct}%{delta} ({evidence})")
            else:
                observed = position.quote_observed_at
                detail = ""
                if observed is not None and observed.utcoffset() is not None:
                    detail = f"; Stand {observed.astimezone(_BERLIN):%d.%m. %H:%M}"
                    if position.quote_source:
                        detail += f" {_short(position.quote_source, 20)}"
                lines.append(f"{identity}: Tagesänderung nicht belegbar{detail}")
    lines.append("Details im Trading Workspace. Bewertungswerte sind keine Ausführungskurse.")
    return "\n".join(lines)


def _short(value: str, limit: int) -> str:
    text = " ".join(value.split()) or "—"
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _signed(value: Decimal, *, places: int | None = None) -> str:
    if not value:
        rendered = f"{abs(value):.{places}f}" if places is not None else "0"
    else:
        rendered = f"{value:+.{places}f}" if places is not None else f"{value.normalize():+f}"
    return rendered.replace(".", ",")


def _units(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def telegram_chunks(
    text: str, *, limit: int = 4096, heading: str = "📋 Tagesstatus"
) -> tuple[str, ...]:
    """Keep every row; bound messages in UTF-16 units, no silent truncation."""
    if limit < 128 or _units(heading) > 40:
        raise ValueError("Invalid Telegram message limit")
    if _units(text) <= limit:
        return (text,)
    # Reserve room for the continuation header on every chunk. For a
    # pathological single long line, split at code-point boundaries too.
    budget = limit - 64
    chunks: list[str] = []
    current = ""
    for line in text.split("\n"):
        candidate = line if not current else current + "\n" + line
        if _units(candidate) <= budget:
            current = candidate
            continue
        if current:
            chunks.append(current)
            current = ""
        fragment = ""
        for char in line:
            if _units(fragment + char) > budget:
                chunks.append(fragment)
                fragment = ""
            fragment += char
        current = fragment
    if current:
        chunks.append(current)
    total = len(chunks)
    return tuple(
        f"{heading} · Teil {index}/{total}\n{body}" for index, body in enumerate(chunks, 1)
    )
