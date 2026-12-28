"""Integration tests for database readiness handling."""

from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient

from app.core.config import Environment, Settings
from app.main import create_application


def make_application():
    settings = Settings(
        environment=Environment.TEST,
        database_url="postgresql+asyncpg://localhost/trading_workspace_test",
    )
    return create_application(settings)


def test_readiness_returns_ready_when_database_ping_succeeds() -> None:
    application = make_application()
    application.state.container.database.ping = AsyncMock(return_value=None)

    with TestClient(application) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readiness_returns_service_unavailable_when_database_ping_fails() -> None:
    application = make_application()
    application.state.container.database.ping = AsyncMock(side_effect=RuntimeError("offline"))

    with TestClient(application) as client:
        response = client.get("/health/ready")

    assert response.status_code == 503
    payload = response.json()
    assert payload["code"] == "HTTP_503"
    assert payload["message"] == "Database is unavailable"


@pytest.mark.parametrize("workers", [False, True])
def test_schema_preflight_precedes_every_worker(monkeypatch, workers):
    settings = Settings(
        _env_file=None,
        environment=Environment.DEVELOPMENT,
        database_url="postgresql+asyncpg://localhost/trading_workspace_test",
        market_data={"refresh": {"enabled": workers}, "sparcero": {"key_file": "/dev/null"}},
        position_monitoring={"enabled": workers},
    )
    application = create_application(settings, verify_startup_schema=True)
    check = AsyncMock(return_value=False)
    application.state.container.database.verify_startup_schema = check
    blocked = Mock(side_effect=AssertionError("Worker started before schema verification"))
    for name in (
        "run_sparcero_forever",
        "run_refresh_forever",
        "build_position_monitoring_runtime",
    ):
        monkeypatch.setattr(f"app.main.{name}", blocked)
    if workers:
        check.side_effect = RuntimeError("Database schema mismatch")
        with pytest.raises(RuntimeError, match="Database schema mismatch"), TestClient(application):
            pytest.fail("Incompatible schema allowed startup")
    else:
        with TestClient(application) as client:
            assert client.get("/health").status_code == 200
    check.assert_awaited_once_with(allow_empty=not workers)
    blocked.assert_not_called()
