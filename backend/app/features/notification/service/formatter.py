from __future__ import annotations

from app.features.alert.domain.models import Alert, AlertType
from app.features.notification.service.review_formatter import format_review_alert


def _display_text(value: str | None, *, missing: str = "—") -> str:
    """Keep master-data labels on one plain-text line; never infer missing identity."""
    return " ".join((value or "").split()) or missing


def _delay_text(context: dict[str, str | None]) -> str:
    # A provider name or a fresh HTTP retrieval alone is not proof of real time.
    raw = context.get("delay_seconds")
    if raw is not None and raw.isascii() and raw.isdigit():
        delay = int(raw)
        if delay == 0:
            return "Verzögerung laut Quelle: 0 s"
        if delay % 60 == 0:
            return f"Verzögerung laut Quelle: {delay // 60} Min."
        return f"Verzögerung laut Quelle: {delay} s"
    return "Verzögerung nicht belegt"


def format_position_alert(
    alert: Alert,
    *,
    symbol: str,
    warrant_name: str | None = None,
    warrant_isin: str | None = None,
    warrant_wkn: str | None = None,
) -> str:
    if alert.alert_type in {
        AlertType.INDICATIVE_ENTRY_LOSS,
        AlertType.POSITION_REVIEW_DUE,
        AlertType.PRODUCT_DEADLINE_REVIEW,
        AlertType.POSITION_DATA_UNAVAILABLE,
    }:
        return format_review_alert(
            alert,
            symbol=symbol,
            warrant_name=warrant_name,
            warrant_isin=warrant_isin,
            warrant_wkn=warrant_wkn,
        )
    if alert.observed_value is None or alert.threshold_value is None:
        raise ValueError("Price and risk alerts require both numeric values")
    title = {
        AlertType.STOP_REACHED: "🔴 Stop erreicht",
        AlertType.TARGET_REACHED: "🔔 Ziel erreicht",
        AlertType.RISK_TREND_CHANGED: "🟠 Trendverschlechterung (indikativ)",
        AlertType.RISK_VOLATILITY_HIGH: "🟠 Erhöhte realisierte Volatilität",
        AlertType.HEBELTRADER_B04_LOSS: "🔴 Hebeltrader · Verlust nach 20 Basiswertsitzungen",
    }[alert.alert_type]
    context = alert.price_context or {}
    identity = (
        f"Optionsschein: {_display_text(warrant_name, missing='Name nicht verfügbar')}\n"
        f"WKN: {_display_text(warrant_wkn)} | ISIN: {_display_text(warrant_isin)}\n"
    )
    if alert.alert_type is AlertType.HEBELTRADER_B04_LOSS:
        return (
            f"{title}\n{identity}"
            f"Original-Geldkurs: {alert.observed_value} "
            f"{_display_text(context.get('currency'))}\n"
            f"Persönlicher Bruttoeinstand je Stück: {alert.threshold_value} "
            f"{_display_text(context.get('currency'))}\n"
            f"Restmenge bei Auslösung: {_display_text(context.get('remaining_quantity'))}\n"
            "Abgeschlossene Basiswertsitzungen zur Geldkurszeit: "
            f"{_display_text(context.get('completed_sessions_at_bid'))}\n"
            f"Original-Geldkurszeit: {_display_text(context.get('observed_at'))}\n"
            f"Quelle: {_display_text(context.get('provider'))}\n"
            f"Regel: B04/B57 · {_display_text(context.get('rule_version'))}\n"
            "Im Trading Workspace und in der Bank-App prüfen; keine Orderfreigabe."
        )
    if alert.alert_type in {
        AlertType.RISK_TREND_CHANGED,
        AlertType.RISK_VOLATILITY_HIGH,
    }:
        return (
            f"{title}\n{identity}"
            f"Basiswert: {_display_text(symbol)}\n"
            f"Messwert: {alert.observed_value * 100}% | Regelparameter: "
            f"{alert.threshold_value * 100}%\n"
            f"Handelstag: {_display_text(context.get('trading_date'))} | "
            f"Quelle: {_display_text(context.get('provider'))}\n"
            "Risiko im Trading Workspace prüfen. Beschreibender Hinweis. Keine Orderfreigabe."
        )

    basis = context.get("basis")
    price_type = context.get("price_type")
    currency = _display_text(context.get("currency"))
    if basis == "WARRANT" and price_type == "BID":
        axis = "Optionsschein · Geldkurs (BID)"
    elif basis == "UNDERLYING" and price_type in {"DAILY_LOW", "DAILY_HIGH"}:
        axis = "Basiswert · " + ("Tagestief" if price_type == "DAILY_LOW" else "Tageshoch")
    else:
        # Legacy/incomplete context is not silently described as a valid BID.
        axis = "Kursbezug nicht eindeutig belegt"
        title = "🟠 Gespeicherter Regelhinweis (Kursbezug nicht belegt)"
    if (
        basis == "UNDERLYING"
        or context.get("warning")
        or context.get("evaluation_mode") == "INDICATIVE_ISSUER"
        or context.get("source_mode") == "OFFICIAL_ISSUER_INDICATION"
    ):
        title += " (indikativ)"
    lines = [
        title,
        identity.rstrip("\n"),
        f"Basiswert: {_display_text(symbol)}" if basis == "UNDERLYING" else "",
        f"Kursbezug: {axis}",
        f"Preis: {alert.observed_value} {currency} | Schwelle: {alert.threshold_value} {currency}",
        f"Quelle: {_display_text(context.get('provider'))}",
    ]
    if basis == "UNDERLYING":
        lines.append(f"Handelstag: {_display_text(context.get('trading_date'))}")
    # This is the timestamp supplied in the saved observation, not detected_at or
    # retrieved_at. Do not call a shared quote clock an independent original BID.
    lines.append(f"Kurszeit (Quelle): {_display_text(context.get('observed_at'))}")
    if context.get("quote_time_text") and not context.get("observed_at"):
        lines.append(
            "Originale Zeitangabe (nicht qualifiziert): "
            f"{_display_text(context.get('quote_time_text'))}"
        )
    lines += [
        _delay_text(context),
        f"Festgestellt: {alert.detected_at.isoformat()}",
        "Aktuellen Kurs in der Bank-App prüfen. Keine Orderfreigabe.",
    ]
    return "\n".join(line for line in lines if line)
