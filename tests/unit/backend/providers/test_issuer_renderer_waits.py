"""Synthetic renderer/backend wait contract; no public provider or consent interaction."""

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from app.features.market_data.domain.issuer_route_evidence import product_url
from app.providers.issuer_pages import DiscoveryDeferred, IssuerPageClient
from app.providers.issuer_rendered import (
    RenderedPageError,
    RendererDeferred,
    fetch_rendered_page,
)
from app.providers.issuer_renderer import api
from app.providers.issuer_renderer.browser import IssuerRenderer, RenderFailure
from tests.unit.backend.features.market_data.test_issuer_route_discovery import (
    ISIN,
    page,
)

OTHER_ISIN = "DE000AB12CE6"  # Synthetic identity; every transport is intercepted.


@pytest.mark.parametrize("reason", ["ISSUER_RENDER_TERMS_REQUIRED", "ISSUER_RENDER_ACCESS_BLOCKED"])
async def test_shared_renderer_wait_retains_cause_and_does_not_extend(reason):
    clock = [100.0]
    renderer = IssuerRenderer(timer=lambda: clock[0])
    renderer.browser = SimpleNamespace(is_connected=lambda: True)
    renderer._capture = AsyncMock(side_effect=[RenderFailure(reason), {"recovered": True}])

    with pytest.raises(RenderFailure, match=reason) as failure:
        await renderer.render("JPMORGAN", ISIN)
    assert failure.value.retry_after_seconds == 3600
    assert renderer.next_request["JPMORGAN"] == 3700

    for now, expected_wait in [(400.25, 3300), (3699.75, 1)]:
        clock[0] = now
        with pytest.raises(RenderFailure, match="ISSUER_RENDERER_THROTTLED") as waiting:
            await renderer.render("JPMORGAN", OTHER_ISIN)
        assert waiting.value.retry_after_seconds == expected_wait
        assert waiting.value.cause_reason == reason
        assert renderer.next_request["JPMORGAN"] == 3700
        assert renderer._capture.await_count == 1

    clock[0] = 3700
    assert await renderer.render("JPMORGAN", OTHER_ISIN) == {"recovered": True}
    assert renderer._capture.await_count == 2
    assert "JPMORGAN" not in renderer.cooldown_reason


async def test_renderer_contention_returns_only_a_short_retry_and_starts_no_capture():
    renderer = IssuerRenderer(timer=lambda: 100)
    renderer._capture = AsyncMock()
    async with renderer.lock:
        with pytest.raises(RenderFailure, match="ISSUER_RENDERER_BUSY") as waiting:
            await renderer.render("JPMORGAN", ISIN)
    assert waiting.value.retry_after_seconds == 15
    assert waiting.value.cause_reason is None
    assert renderer.next_request == {}
    renderer._capture.assert_not_awaited()


@pytest.mark.parametrize(
    "reason,retry,cause",
    [
        ("ISSUER_RENDER_TERMS_REQUIRED", 3600, None),
        ("ISSUER_RENDERER_THROTTLED", 317, "ISSUER_RENDER_TERMS_REQUIRED"),
        ("ISSUER_RENDERER_BUSY", 15, None),
    ],
)
async def test_private_api_preserves_safe_wait_metadata(monkeypatch, reason, retry, cause):
    monkeypatch.setattr(
        api,
        "renderer",
        SimpleNamespace(
            render=AsyncMock(
                side_effect=RenderFailure(reason, retry_after_seconds=retry, cause_reason=cause)
            )
        ),
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api.app),
        base_url="http://issuer-renderer:8091",
    ) as client:
        response = await client.post("/render", json={"provider": "JPMORGAN", "isin": ISIN})
    expected = {"reason": reason, "retry_after_seconds": retry}
    if cause:
        expected["cause_reason"] = cause
    assert response.status_code == 503
    assert response.json() == expected


@pytest.mark.parametrize(
    "change",
    [
        {"retry_after_seconds": 0},
        {"retry_after_seconds": -1},
        {"retry_after_seconds": 3601},
        {"retry_after_seconds": True},
        {"retry_after_seconds": "15"},
        {"retry_after_seconds": 15.5},
        {"retry_after_seconds": float("nan")},
        {"cause_reason": "arbitrary server message"},
        {"cause_reason": "ISSUER_RENDERER_BUSY"},
        {"cause_reason": False},
        {"retry_after_seconds": None, "cause_reason": "ISSUER_RENDER_TERMS_REQUIRED"},
    ],
)
async def test_untrusted_wait_metadata_cannot_control_retry_scheduling(change):
    payload = {
        "reason": "ISSUER_RENDERER_THROTTLED",
        "retry_after_seconds": 15,
        **change,
    }
    with pytest.raises(RenderedPageError, match="ISSUER_RENDER_RESPONSE_INVALID") as rejected:
        await fetch_rendered_page(
            "JPMORGAN",
            ISIN,
            client_factory=lambda **kw: httpx.AsyncClient(
                transport=httpx.MockTransport(
                    lambda request: httpx.Response(503, content=json.dumps(payload))
                ),
                **kw,
            ),
        )
    assert not isinstance(rejected.value, RendererDeferred)
    assert rejected.value.retry_after_seconds is None


def rendered_payload(isin):
    return {
        "schema_version": "ISSUER_RENDERED_DOM_V1",
        "provider": "JPMORGAN",
        "isin": isin,
        "source_url": product_url("JPMORGAN", isin),
        "html": page(isin=isin).decode(),
        "captured_at": datetime.now(UTC).isoformat(),
    }


async def test_terms_cooldown_stops_all_backend_requests_until_exact_shared_deadline():
    clock, calls, renders = [100.0], [], []

    def respond(request):
        calls.append(request.url)
        if request.method == "GET":
            return httpx.Response(200, headers={"Content-Type": "text/html"}, text="<html/>")
        renders.append(request)
        if len(renders) == 1:
            return httpx.Response(
                503,
                json={
                    "reason": "ISSUER_RENDER_TERMS_REQUIRED",
                    "retry_after_seconds": 3600,
                },
            )
        return httpx.Response(200, json=rendered_payload(json.loads(request.content)["isin"]))

    pages = IssuerPageClient(
        renderer_enabled=True,
        timer=lambda: clock[0],
        client_factory=lambda **kw: httpx.AsyncClient(transport=httpx.MockTransport(respond), **kw),
    )
    with pytest.raises(RenderedPageError, match="ISSUER_RENDER_TERMS_REQUIRED") as failed:
        await pages.fetch("JPMORGAN", ISIN)
    assert not isinstance(failed.value, RendererDeferred)
    assert failed.value.retry_after_seconds == 3600
    assert len(calls) == 2

    for now, expected in [(400, 3300), (3699, 1)]:
        clock[0] = now
        with pytest.raises(DiscoveryDeferred, match="ISSUER_RENDERER_THROTTLED") as waiting:
            await pages.fetch("JPMORGAN", OTHER_ISIN)
        assert waiting.value.retry_after_seconds == expected
        assert waiting.value.cause_reason == "ISSUER_RENDER_TERMS_REQUIRED"
        assert len(calls) == 2
        assert pages.next_request["JPMORGAN"] == 3700

    clock[0] = 3700
    proof = await pages.fetch("JPMORGAN", OTHER_ISIN)
    assert proof.isin == OTHER_ISIN
    assert proof.acquisition_mode == "RENDERED_DOM"
    assert len(calls) == 4


@pytest.mark.parametrize(
    "reason,retry,cause,expected",
    [
        ("ISSUER_RENDERER_BUSY", 15, None, 15),
        ("ISSUER_RENDERER_THROTTLED", 73, "ISSUER_RENDER_TERMS_REQUIRED", 73),
        ("ISSUER_RENDERER_THROTTLED", 1, None, 15),
    ],
)
async def test_renderer_deferral_reaches_discovery_with_provider_spacing(
    reason, retry, cause, expected
):
    calls = []

    def respond(request):
        calls.append(request.url)
        if request.method == "GET":
            return httpx.Response(200, headers={"Content-Type": "text/html"}, text="<html/>")
        return httpx.Response(
            503,
            json={
                "reason": reason,
                "retry_after_seconds": retry,
                "cause_reason": cause,
            },
        )

    pages = IssuerPageClient(
        renderer_enabled=True,
        timer=lambda: 100,
        client_factory=lambda **kw: httpx.AsyncClient(transport=httpx.MockTransport(respond), **kw),
    )
    with pytest.raises(DiscoveryDeferred, match=reason) as waiting:
        await pages.fetch("JPMORGAN", ISIN)
    assert waiting.value.retry_after_seconds == expected
    assert waiting.value.cause_reason == cause
    with pytest.raises(DiscoveryDeferred, match=reason):
        await pages.fetch("JPMORGAN", OTHER_ISIN)
    assert len(calls) == 2


async def test_busy_renderer_does_not_shorten_existing_http_error_backoff():
    def respond(request):
        if request.method == "GET":
            raise httpx.ConnectError("synthetic transport failure")
        return httpx.Response(
            503, json={"reason": "ISSUER_RENDERER_BUSY", "retry_after_seconds": 15}
        )

    pages = IssuerPageClient(
        renderer_enabled=True,
        timer=lambda: 100,
        client_factory=lambda **kw: httpx.AsyncClient(transport=httpx.MockTransport(respond), **kw),
    )
    with pytest.raises(DiscoveryDeferred, match="ISSUER_DISCOVERY_COOLDOWN") as waiting:
        await pages.fetch("JPMORGAN", ISIN)
    assert waiting.value.retry_after_seconds == 300
    assert waiting.value.cause_reason == "ISSUER_PAGE_TRANSPORT_ERROR"


async def test_legacy_renderer_error_does_not_invent_remaining_wait():
    with pytest.raises(RenderedPageError, match="ISSUER_RENDERER_THROTTLED") as failure:
        await fetch_rendered_page(
            "JPMORGAN",
            ISIN,
            client_factory=lambda **kw: httpx.AsyncClient(
                transport=httpx.MockTransport(
                    lambda request: httpx.Response(
                        503, json={"reason": "ISSUER_RENDERER_THROTTLED"}
                    )
                ),
                **kw,
            ),
        )
    assert not isinstance(failure.value, RendererDeferred)
    assert failure.value.retry_after_seconds is None
