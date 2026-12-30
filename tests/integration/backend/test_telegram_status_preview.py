"""Exercise the local status entry point without provider calls or a Telegram bot."""

from importlib import import_module
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
from tests.unit.backend.features.notification.test_status_formatter import NOW, row, rule

import app.main as main_module
from app.core.config import Settings
from app.features.notification.service.status_formatter import TelegramStatusInput
from app.features.operational_workspace.api.dtos import OperationalPositionsResponse


def test_telegram_preview_reuses_the_passive_depot_read_and_sends_nothing(monkeypatch):
    router_module = import_module("app.features.operational_workspace.api.router")
    snapshot = OperationalPositionsResponse(
        generated_at=NOW,
        positions=[
            row(rules=(rule("STOP"), rule("TARGET"))),
            row(rules=(rule("STOP"),), valuation_status="INDICATIVE"),
        ],
    )
    read = AsyncMock(return_value=TelegramStatusInput(snapshot, {}))
    send = AsyncMock(side_effect=AssertionError("preview must never contact Telegram"))
    monkeypatch.setattr(router_module, "read_telegram_status_input", read)
    from app.features.notification.providers.telegram import TelegramDeliveryAdapter

    monkeypatch.setattr(TelegramDeliveryAdapter, "deliver", send)
    with TestClient(
        main_module.create_application(Settings(_env_file=None, environment="test"))
    ) as client:
        response = client.get("/api/v1/operational-workspace/telegram-status-preview")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/plain")
        assert "Mit Bewertungswert: 2/2" in response.text
        assert "Stop UND Ziel vollständig geprüft: 1/2" in response.text
        assert "kein Telegram-Versand" in response.text
        assert "Tagesänderung nicht belegbar" in response.text
        assert "9876.54" not in response.text
        assert (
            client.get("/api/v1/operational-workspace/telegram-status-preview").text
            == response.text
        )
    assert read.await_count == 2
    send.assert_not_awaited()
