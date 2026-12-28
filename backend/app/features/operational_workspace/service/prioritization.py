"""Presentation-only prioritization for operational workspace actions."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from app.features.operational_workspace.service.read_model import ActionIssue, OperationalAction
from app.features.position_monitoring.service.health import (
    MonitoringHealthStatus,
    PositionMonitoringHealth,
)
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductValuationStatus,
)
from app.features.position_monitoring.service.quote_sources import QuoteSourceAttemptStatus

PositionHealthReader = Callable[[UUID], Awaitable[PositionMonitoringHealth | None]]
ProductValuationReader = Callable[[UUID], Awaitable[ProductPositionValuation | None]]

_PRIORITY_ORDER = {"ACTION": 0, "REVIEW": 1, "BLOCKED": 2}
_ACTION_TYPE_ORDER = {
    "POSITION_ALERT": 0,
    "POSITION_DATA_HEALTH": 1,
}


def _health_title(status: MonitoringHealthStatus) -> str:
    if status is MonitoringHealthStatus.STALE:
        return "Monitoring-Daten veraltet"
    if status is MonitoringHealthStatus.MISSING:
        return "Monitoring-Daten fehlen"
    return "Monitoring-Daten prüfen"


def _health_detail(health: PositionMonitoringHealth) -> str:
    if health.status is MonitoringHealthStatus.STALE:
        age = f" ({health.age_days} Tag(e) alt)" if health.age_days is not None else ""
        return (
            "Die letzten abgeschlossenen Tagesdaten des Basiswerts sind zu alt"
            f"{age}. Daraus wird kein Stop-/Target-Alert für den Basiswert abgeleitet."
        )
    if health.status is MonitoringHealthStatus.MISSING:
        return (
            "Für den Basiswert fehlen abgeschlossene Tagesdaten. "
            "Daraus wird kein Stop-/Target-Alert für den Basiswert abgeleitet."
        )
    return (
        "Die Tagesdaten des Basiswerts konnten nicht verlässlich ausgewertet werden. "
        "Regeln für den Optionsschein werden getrennt geprüft."
    )


def _stuttgart_quote_missing(value: ProductPositionValuation) -> bool:
    return any(
        attempt.source == "BOERSE_STUTTGART_DELAYED"
        and attempt.status is QuoteSourceAttemptStatus.MISSING
        for attempt in value.source_attempts
    )


def _product_title(value: ProductPositionValuation) -> str:
    if _currency_problem_detail(value) is not None:
        return "Kaufwährung der Position prüfen"
    if value.analysis_usable:
        return "Indikative Produktbewertung"
    if _stuttgart_quote_missing(value):
        return "Produkt nicht im Stuttgart-Feed enthalten"
    if value.status is ProductValuationStatus.STALE:
        return "Produktkurs veraltet"
    if value.status is ProductValuationStatus.MISSING:
        return "Produktkurs fehlt"
    if value.status is ProductValuationStatus.UNAVAILABLE:
        return "Produktbewertung nicht verfügbar"
    return "Produktbewertung prüfen"


def _pnl_reason(value: ProductPositionValuation) -> str:
    return (
        value.analysis_unrealized_pnl_reason
        if value.analysis_usable
        else value.unrealized_pnl_reason
    )


def _currency_problem_detail(value: ProductPositionValuation) -> str | None:
    return {
        "COST_BASIS_CURRENCY_UNKNOWN": (
            "Die Kaufwährung ist für mindestens einen wirksamen Kauf nicht belegt. "
            "Gewinn/Verlust ist nicht berechenbar."
        ),
        "COST_BASIS_CURRENCY_MIXED": (
            "Die Kostenbasis enthält unterschiedliche Kaufwährungen. "
            "Gewinn/Verlust ist nicht berechenbar."
        ),
        "COST_BASIS_CURRENCY_MISMATCH": (
            "Kaufkostenwährung und Kurswährung stimmen nicht überein. "
            "Gewinn/Verlust ist nicht berechenbar."
        ),
    }.get(_pnl_reason(value))


def _product_detail(value: ProductPositionValuation) -> str:
    currency_problem = _currency_problem_detail(value)
    if value.analysis_usable:
        price_type = {
            "LAST_TRADE": "Letzter Handelspreis",
            "PREVIOUS_CLOSE": "Schlusskurs",
            "BID": (
                "Letzter Geldkurs"
                if value.bid is not None and value.selected_source != "SPARCERO"
                else "Referenzkurs"
            ),
        }.get(value.reference_price_type or "", "Referenzkurs")
        age = (
            f"{value.quote_age_seconds} Sek. alt"
            if value.quote_age_seconds is not None
            else "Kurszeitpunkt unbekannt"
        )
        availability = (
            "Indikative Auswertung und Wert-/P&L-Überwachung sind verfügbar. "
            if value.analysis_unrealized_pnl_usable
            else "Indikative Marktwertanalyse ist verfügbar. "
            + (currency_problem or "Gewinn/Verlust ist nicht berechenbar.")
            + " "
        )
        if value.selected_source == "SPARCERO":
            return (
                f"Data by Sparcero · {price_type} ({age}). "
                "Nur indikative Depotbewertung. Keine Geldkurswarnung oder Orderfreigabe. "
                + (currency_problem or "")
            )
        return (
            f"{price_type} von {value.selected_source or 'unbekannter Quelle'} ({age}). "
            f"{availability}"
            "Quelle und Aktualität beurteilen Sie selbst. Keine automatische Orderfreigabe."
        )
    if currency_problem is not None:
        return currency_problem
    if _stuttgart_quote_missing(value):
        return (
            "Das dokumentierte WarrantListing wurde im aktuellen Börse-Stuttgart-Delayed-Feed "
            "nicht gefunden. Marktwert und unrealized P&L werden nicht geschätzt; die "
            "Underlying-Überwachung bleibt davon getrennt."
        )
    if value.status is ProductValuationStatus.STALE:
        age = ""
        if value.quote_age_seconds is not None:
            age = f" ({value.quote_age_seconds} Sek. alt)"
        return (
            "Der letzte Kurs des gehaltenen Produkts ist zu alt"
            f"{age}. Daraus werden kein aktueller Marktwert und kein unrealized P&L abgeleitet."
        )
    if value.status is ProductValuationStatus.MISSING:
        return (
            "Für das gehaltene Produkt liegt kein belastbarer Bid vor. "
            "Marktwert und unrealized P&L werden nicht geschätzt."
        )
    if value.status is ProductValuationStatus.UNAVAILABLE:
        return (
            "Die Produktbewertung ist für das dokumentierte WarrantListing derzeit nicht "
            "verfügbar. Das System rät keinen Ersatzkurs oder Börsenplatz."
        )
    return (
        "Die Datenbasis für die Produktbewertung konnte nicht verlässlich ausgewertet werden. "
        "Marktwert und unrealized P&L werden nicht als aktuell dargestellt."
    )


def _sort_key(action: OperationalAction) -> tuple[int, int, datetime, str]:
    occurred_at = action.occurred_at
    if occurred_at is None:
        occurred_at = datetime.max.replace(tzinfo=UTC)
    elif occurred_at.tzinfo is None:
        occurred_at = occurred_at.replace(tzinfo=UTC)
    action_order = _ACTION_TYPE_ORDER.get(action.action_type, 2)
    return (_PRIORITY_ORDER[action.priority], action_order, occurred_at, action.id)


async def prioritize_position_monitoring(
    actions: tuple[OperationalAction, ...],
    *,
    health_reader: PositionHealthReader,
    valuation_reader: ProductValuationReader | None = None,
) -> tuple[OperationalAction, ...]:
    """Surface existing alert and data-health facts before normal workspace actions."""

    prioritized: list[OperationalAction] = []
    for action in actions:
        if action.action_type != "OPEN_POSITION_MANAGEMENT":
            prioritized.append(action)
            continue
        if action.resource_type != "trade":
            prioritized.append(action)
            continue

        health = await health_reader(action.resource_id)
        valuation = None
        if valuation_reader is not None:
            valuation = await valuation_reader(action.resource_id)

        issues: list[ActionIssue] = []
        underlying_problem = health is not None and health.status is not MonitoringHealthStatus.OK
        if health is not None and underlying_problem:
            issues.append(ActionIssue("UNDERLYING_DATA", health.reason))
        product_problem = False
        if valuation is not None:
            if _currency_problem_detail(valuation) is not None:
                issues.append(ActionIssue("PURCHASE_CURRENCY", _pnl_reason(valuation)))
                product_problem = True
            if valuation.status is ProductValuationStatus.LAST_AVAILABLE:
                issues.append(ActionIssue("LAST_AVAILABLE", valuation.reason))
            elif valuation.status is not ProductValuationStatus.AVAILABLE:
                kind = "INDICATIVE" if valuation.analysis_usable else "PRODUCT_DATA"
                issues.append(ActionIssue(kind, valuation.reason))
                product_problem = True

        if issues:
            action = replace(action, issues=tuple(issues))
        if not underlying_problem and not product_problem:
            prioritized.append(action)
            continue

        if underlying_problem and product_problem:
            assert health is not None
            assert valuation is not None
            prioritized.append(
                replace(
                    action,
                    source_feature="Position Monitoring / Data Health",
                    action_type="POSITION_DATA_HEALTH",
                    title="Positionsdaten prüfen",
                    detail=(
                        f"Underlying-Monitoring: {_health_detail(health)} "
                        f"Produktbewertung: {_product_detail(valuation)}"
                    ),
                    next_action="Positionsdatenzustand prüfen",
                    occurred_at=(
                        health.market_data_observed_at
                        or valuation.quote_observed_at
                        or action.occurred_at
                    ),
                )
            )
            continue

        if underlying_problem:
            assert health is not None
            prioritized.append(
                replace(
                    action,
                    source_feature="Position Monitoring / Data Health",
                    action_type="POSITION_DATA_HEALTH",
                    title=_health_title(health.status),
                    detail=_health_detail(health),
                    next_action="Monitoring-Datenzustand prüfen",
                    occurred_at=health.market_data_observed_at or action.occurred_at,
                )
            )
            continue

        assert valuation is not None
        prioritized.append(
            replace(
                action,
                source_feature="Position Monitoring / Product Data Health",
                action_type="POSITION_DATA_HEALTH",
                title=_product_title(valuation),
                detail=_product_detail(valuation),
                next_action="Produktdatenzustand prüfen",
                occurred_at=valuation.quote_observed_at or action.occurred_at,
            )
        )

    return tuple(sorted(prioritized, key=_sort_key))
