"""Synthetic product identities in the persisted, plain-text Telegram message."""

import json
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import httpx
import pytest
from pydantic import SecretStr
from tests.unit.backend.features.notification.test_creation import Repo

from app.features.alert.domain.models import Alert, AlertSeverity, AlertType
from app.features.notification.domain.models import DeliveryStatus
from app.features.notification.providers.telegram import (
    TelegramDeliveryAdapter,
    TelegramDeliveryConfig,
)
from app.features.notification.service.creation import AlertNotificationService
from app.features.notification.service.formatter import format_position_alert

NOW = datetime(2026, 9, 14, 10, tzinfo=UTC)
NAME = "SYNTHETIC Musterbank Call auf Beispiel AG 120 2028"
ISIN = "DE000SYN0010"
WKN = "SYN001"


def alert(kind: AlertType = AlertType.TARGET_REACHED) -> Alert:
    return Alert(
        id=uuid4(),
        position_id=uuid4(),
        trade_id=uuid4(),
        alert_type=kind,
        severity=AlertSeverity.INFO,
        rule_key="synthetic-rule",
        reason="threshold reached",
        observed_value=Decimal("121"),
        threshold_value=Decimal("120"),
        market_data_observed_at=NOW,
        detected_at=NOW,
        price_context={
            "basis": "UNDERLYING",
            "currency": "USD",
            "price_type": "DAILY_LOW" if kind is AlertType.STOP_REACHED else "DAILY_HIGH",
            "trading_date": "2026-09-13",
            "provider": "SYNTHETIC",
            "provider_identity": "EXAMPLE.US",
            "observed_at": NOW.isoformat(),
            "warning": "INDICATIVE_REFERENCE_PRICE",
        },
    )


@pytest.mark.parametrize("kind", [AlertType.STOP_REACHED, AlertType.TARGET_REACHED])
def test_product_name_does_not_replace_price_basis_or_warning(kind: AlertType) -> None:
    value = alert(kind)
    body = format_position_alert(
        value, symbol="EXAMPLE", warrant_name=NAME, warrant_isin=ISIN, warrant_wkn=WKN
    )
    assert body.splitlines()[:3] == [
        ("🔴 Stop erreicht" if kind is AlertType.STOP_REACHED else "🔔 Ziel erreicht")
        + " (indikativ)",
        f"Optionsschein: {NAME}",
        f"WKN: {WKN} | ISIN: {ISIN}",
    ]
    assert "EXAMPLE\n" in body
    assert ("Stop erreicht" if kind is AlertType.STOP_REACHED else "Ziel erreicht") in body
    for text in (
        "Kursbezug: Basiswert · "
        + ("Tagestief" if kind is AlertType.STOP_REACHED else "Tageshoch"),
        "Quelle: SYNTHETIC",
        "Handelstag: 2026-09-13",
        f"Kurszeit (Quelle): {NOW.isoformat()}",
        "indikativ",
        "Keine Orderfreigabe.",
        "Preis: 121 USD | Schwelle: 120 USD",
        "Aktuellen Kurs in der Bank-App prüfen.",
    ):
        assert text in body
    assert value.price_context["basis"] == "UNDERLYING"


@pytest.mark.parametrize("name", [None, "", " \t\n"])
def test_missing_name_is_explicit_and_not_the_underlying_symbol(name: str | None) -> None:
    body = format_position_alert(
        alert(), symbol="EXAMPLE", warrant_name=name, warrant_isin=ISIN, warrant_wkn=WKN
    )
    assert "Optionsschein: Name nicht verfügbar\n" in body
    assert f"WKN: {WKN} | ISIN: {ISIN}" in body
    assert "Optionsschein: EXAMPLE" not in body


def test_legacy_caller_without_identity_remains_supported() -> None:
    body = format_position_alert(alert(), symbol="EXAMPLE")
    assert "Optionsschein: Name nicht verfügbar\n" in body
    assert "WKN: — | ISIN: —\n" in body
    assert "None" not in body


def test_identity_fields_are_single_line_without_interpreting_markup() -> None:
    name = "  SYNTHETIC\nBank\t<A&B> [Call]_2028* 🚀  "
    body = format_position_alert(
        alert(), symbol="EXAMPLE", warrant_name=name, warrant_isin=f" {ISIN}\n", warrant_wkn=WKN
    )
    assert body.splitlines()[1] == "Optionsschein: SYNTHETIC Bank <A&B> [Call]_2028* 🚀"
    assert body.splitlines()[2] == f"WKN: {WKN} | ISIN: {ISIN}"


def test_full_valid_length_name_is_retained() -> None:
    name = "SYNTHETIC " + "Ä" * 190
    body = format_position_alert(
        alert(), symbol="EXAMPLE", warrant_name=name, warrant_isin=ISIN, warrant_wkn=WKN
    )
    assert name in body
    assert len(body) < 4096


@pytest.mark.asyncio
async def test_name_is_snapshotted_once_and_rename_does_not_recreate_notification() -> None:
    repo = Repo()
    service = AlertNotificationService(notifications=repo, new_id=uuid4, now=lambda: NOW)
    value = alert()
    first = await service.create_telegram(
        alert=value, symbol="EXAMPLE", warrant_name=NAME, warrant_isin=ISIN, warrant_wkn=WKN
    )
    repeated = await service.create_telegram(
        alert=value, symbol="EXAMPLE", warrant_name="SYNTHETIC Renamed", warrant_isin=ISIN
    )
    assert repeated is first
    assert len(repo.values) == 1
    assert NAME in first.body
    assert "Renamed" not in repeated.body


@pytest.mark.asyncio
async def test_real_adapter_sends_product_text_as_plain_json_without_network() -> None:
    body = format_position_alert(
        alert(),
        symbol="EXAMPLE",
        warrant_name="SYNTHETIC <A&B> [Call]_2028* 🚀",
        warrant_isin=ISIN,
        warrant_wkn=WKN,
    )
    requests = []

    async def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        requests.append(payload)
        assert payload["text"] == body
        assert "parse_mode" not in payload
        assert "entities" not in payload
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 42}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = TelegramDeliveryAdapter(
            config=TelegramDeliveryConfig(bot_token=SecretStr("synthetic-token"), chat_id="test"),
            client=client,
        )
        result = await adapter.deliver(body=body)
    assert result.status is DeliveryStatus.DELIVERED
    assert len(requests) == 1


@pytest.mark.parametrize("kind", [AlertType.RISK_TREND_CHANGED, AlertType.RISK_VOLATILITY_HIGH])
def test_risk_message_names_metric_fraction_version_and_no_execution(kind):
    from dataclasses import replace

    value = replace(
        alert(kind),
        observed_value=Decimal(".42"),
        threshold_value=Decimal(".4"),
        market_data_observed_at=None,
        price_context={
            "basis": "UNDERLYING_RISK_SIGNAL",
            "policy_version": "POSITION_RISK_V1",
            "configuration_revision": "2",
            "provider": "SYNTHETIC",
            "trading_date": "2026-09-23",
        },
    )
    body = format_position_alert(value, symbol="TEST", warrant_name=NAME)
    assert "Messwert: 42.00%" in body
    assert "POSITION_RISK_V1" not in body
    assert "Handelstag: 2026-09-23" in body and "Quelle: SYNTHETIC" in body
    assert "Keine Orderfreigabe" in body and NAME in body
    assert "Ziel erreicht" not in body and "Kurs: " not in body


def test_delayed_warrant_message_does_not_replace_missing_source_clock_with_receipt():
    from dataclasses import replace

    item = replace(
        alert(AlertType.STOP_REACHED),
        observed_value=Decimal("0.42"),
        threshold_value=Decimal("0.45"),
        price_context={
            "basis": "WARRANT",
            "currency": "EUR",
            "price_type": "BID",
            "provider": "GETTEX_DELAYED",
            "delay_seconds": "900",
            "observed_at": None,
            "retrieved_at": NOW.isoformat(),
        },
    )
    body = format_position_alert(item, symbol="SYNTHETIC", warrant_name=NAME)
    assert "Optionsschein · Geldkurs (BID)" in body
    assert "Preis: 0.42 EUR | Schwelle: 0.45 EUR" in body
    assert "Verzögerung laut Quelle: 15 Min." in body
    assert "Kurszeit (Quelle): —" in body
    assert "Original-Geldkurszeit:" not in body
    assert "Bank-App prüfen" in body
    assert "Festgestellt: " + NOW.isoformat() in body


def test_issuer_indication_keeps_warning_even_if_delay_is_missing():
    from dataclasses import replace

    item = replace(
        alert(),
        price_context={
            "basis": "WARRANT",
            "currency": "EUR",
            "price_type": "BID",
            "provider": "SYNTHETIC",
            "evaluation_mode": "INDICATIVE_ISSUER",
            "observed_at": None,
        },
    )
    body = format_position_alert(item, symbol="SYNTHETIC")
    assert "Ziel erreicht (indikativ)" in body
    assert "Verzögerung nicht belegt" in body
    assert "Kurszeit (Quelle): —" in body
