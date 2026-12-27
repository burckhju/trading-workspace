"""Renderer cooldowns remain shared deadlines rather than new hourly failures."""

from datetime import timedelta
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from tests.unit.backend.features.market_data.test_refresh import runtime

from app.features.market_data.service.errors import (
    MarketDataRateLimitError,
    MarketDataUnavailableError,
)
from app.features.market_data.service.refresh_catalog import RefreshInstrument
from app.providers.issuer_pages import DiscoveryDeferred
from app.providers.issuer_rendered import RenderedPageError

pytestmark = pytest.mark.asyncio


@pytest.mark.parametrize("prefix", ["VONTOBEL", "STUTTGART"])
async def test_http_failure_and_local_provider_pause_keep_deadline_and_failure_evidence(prefix):
    value = runtime()
    item = RefreshInstrument(uuid4(), "Synthetic provider pause", None)
    key = f"VONTOBEL_MAPPING:{item.id}"
    error = MarketDataRateLimitError(f"{prefix}_HTTP_429", retry_after=timedelta(seconds=7200))
    await value._job(key, item, 3600, AsyncMock(side_effect=error))
    first = value.jobs[key]
    assert first["reason"] == f"{prefix}_HTTP_429"
    assert first["status"] == "ERROR"
    assert value._due[key] == 8200
    assert first["next_run_at"] - first["checked_at"] == timedelta(seconds=7200)
    # A new product encounters the remaining provider pause without another HTTP call.
    second = RefreshInstrument(uuid4(), "Synthetic second paused product", None)
    second_key = f"VONTOBEL_MAPPING:{second.id}"
    value.timer = lambda: 1300
    pause = MarketDataUnavailableError(
        f"{prefix}_REQUEST_THROTTLED", retry_after=timedelta(seconds=6900)
    )
    await value._job(second_key, second, 3600, AsyncMock(side_effect=pause))
    waiting = value.jobs[second_key]
    assert waiting["status"] == "DEFERRED"
    assert value._due[second_key] == 8200
    check = waiting["diagnostics"]["checks"][0]
    assert check["waiting"] is True
    assert check["consecutive_failures"] == 0
    assert check["qualified_success"] is False
    value.timer = lambda: 8200
    await value._job(second_key, second, 3600, AsyncMock(return_value={"status": "AVAILABLE"}))
    assert value.jobs[second_key]["status"] == "AVAILABLE"
    assert "retry_after_seconds" not in value.jobs[second_key]


@pytest.mark.parametrize("interval", [60, 3600])
async def test_terms_failure_and_later_product_wait_share_the_provider_deadline(interval):
    value = runtime()
    clock = [1000.0]
    value.timer = lambda: clock[0]
    first = RefreshInstrument(uuid4(), "Synthetic first product", None, held=True)
    second = RefreshInstrument(uuid4(), "Synthetic second product", None, held=True)
    first_key = f"ISSUER_MAPPING:JPMORGAN:{first.id}"
    second_key = f"ISSUER_MAPPING:JPMORGAN:{second.id}"
    await value._job(
        first_key,
        first,
        interval,
        AsyncMock(
            side_effect=RenderedPageError("ISSUER_RENDER_TERMS_REQUIRED", retry_after_seconds=3600)
        ),
    )
    assert value.jobs[first_key]["status"] == "ERROR"
    assert value._due[first_key] == 4600
    assert value.jobs[first_key]["diagnostics"]["checks"][0]["consecutive_failures"] == 1

    clock[0] += 300
    operation = AsyncMock(
        side_effect=[
            DiscoveryDeferred(
                3300,
                reason="ISSUER_RENDERER_THROTTLED",
                cause_reason="ISSUER_RENDER_TERMS_REQUIRED",
            ),
            {"status": "AVAILABLE", "reason": "ISSUER_IDENTITY_VERIFIED"},
        ]
    )
    await value._job(second_key, second, interval, operation)
    waiting = value.jobs[second_key]
    assert waiting["status"] == "DEFERRED"
    assert waiting["reason"] == "ISSUER_RENDERER_THROTTLED"
    assert waiting["cause_reason"] == "ISSUER_RENDER_TERMS_REQUIRED"
    assert waiting["next_run_at"] - waiting["checked_at"] == timedelta(seconds=3300)
    assert value._due[second_key] == value._due[first_key]
    check = waiting["diagnostics"]["checks"][0]
    assert check["waiting"] is True
    assert check["qualified_success"] is False
    assert check["category"] is None
    assert check["consecutive_failures"] == 0
    assert check["cause_reason"] == "ISSUER_RENDER_TERMS_REQUIRED"

    clock[0] = 4599
    await value._job(second_key, second, interval, operation)
    operation.assert_awaited_once()
    clock[0] = 4600
    await value._job(second_key, second, interval, operation)
    assert operation.await_count == 2
    assert value.jobs[second_key]["status"] == "AVAILABLE"
    assert "cause_reason" not in value.jobs[second_key]
    assert "retry_after_seconds" not in value.jobs[second_key]


async def test_real_render_failure_keeps_longer_existing_retry_interval():
    value = runtime()
    item = RefreshInstrument(uuid4(), "Synthetic timed out product", None)
    key = f"ISSUER_MAPPING:JPMORGAN:{item.id}"
    await value._job(
        key,
        item,
        3600,
        AsyncMock(side_effect=RenderedPageError("ISSUER_RENDER_TIMEOUT", retry_after_seconds=300)),
    )
    assert value.jobs[key]["status"] == "ERROR"
    assert value._due[key] == 4600


@pytest.mark.parametrize("reason", ["ISSUER_RENDERER_BUSY", "ISSUER_RENDERER_THROTTLED"])
async def test_local_renderer_wait_does_not_increment_or_erase_previous_failure(reason):
    value = runtime()
    item = RefreshInstrument(uuid4(), "Synthetic previously failed product", None)
    key = f"ISSUER_MAPPING:JPMORGAN:{item.id}"
    await value._job(key, item, 300, AsyncMock(side_effect=ValueError("ISSUER_RENDER_TIMEOUT")))
    previous = value.jobs[key]["diagnostics"]["checks"][0]
    value.timer = lambda: 1300
    await value._job(
        key,
        item,
        3600,
        AsyncMock(
            side_effect=DiscoveryDeferred(
                15, reason=reason, cause_reason="private https://example.invalid/?token=SECRET"
            )
        ),
    )
    check = value.jobs[key]["diagnostics"]["checks"][0]
    assert value._due[key] == 1315
    assert check["waiting"] is True
    assert check["consecutive_failures"] == previous["consecutive_failures"] == 1
    assert check["last_failure_at"] == previous["last_failure_at"]
    assert check["recovered_at"] is None
    assert "cause_reason" not in check
    assert "SECRET" not in str(value.status())
