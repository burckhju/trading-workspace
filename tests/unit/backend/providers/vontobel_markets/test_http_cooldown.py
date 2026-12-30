"""Shared issuer pauses cover discovery and reads, with no external network I/O."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from unittest.mock import AsyncMock

import httpx
import pytest
from sqlalchemy import select

from app.core.config.settings import VontobelMarketsSettings
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.persistence.models import WarrantProviderMappingModel
from app.features.market_data.service.errors import (
    MarketDataAuthenticationError,
    MarketDataAuthorizationError,
    MarketDataRateLimitError,
    MarketDataUnavailableError,
)
from app.features.market_data.service.retained_quotes import (
    RetainedWarrantQuoteProvider,
)
from app.providers.vontobel_markets.adapter import VontobelMarketsWarrantQuoteAdapter
from tests.unit.backend.features.market_data import (
    test_retained_quotes as retained_tests,
)
from tests.unit.backend.providers.vontobel_markets.test_adapter import _html, _identity

NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)
context = retained_tests.context


class Clock:
    seconds = 0.0

    def monotonic(self):
        return self.seconds

    def utcnow(self):
        return NOW + timedelta(seconds=self.seconds)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, MarketDataAuthenticationError),
        (403, MarketDataAuthorizationError),
        (429, MarketDataRateLimitError),
        (500, MarketDataUnavailableError),
        (502, MarketDataUnavailableError),
        (503, MarketDataUnavailableError),
        (504, MarketDataUnavailableError),
    ],
)
@pytest.mark.parametrize("date_header", [False, True])
async def test_http_pause_is_shared_by_products_and_preserves_retry_after(
    status, error, date_header
):
    clock, calls = Clock(), []
    retry = format_datetime(NOW + timedelta(hours=2), usegmt=True) if date_header else "7200"

    def handler(request):
        calls.append(request.url.path)
        if len(calls) == 1:
            return httpx.Response(status, headers={"Retry-After": retry}, text="private-body")
        return httpx.Response(200, text=_html())

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = VontobelMarketsWarrantQuoteAdapter(
            database=object(),
            settings=VontobelMarketsSettings(enabled=True),
            client=client,
            clock=clock,
        )
        with pytest.raises(error, match=f"^VONTOBEL_HTTP_{status}$") as failure:
            await adapter.probe(_identity())
        assert failure.value.retry_after == timedelta(hours=2)
        assert failure.value.provider is MarketDataProvider.VONTOBEL_MARKETS
        assert failure.value.retryable == (status == 429 or status >= 500)

        # A separate exact instrument cannot reset the provider's deadline.
        other = replace(_identity(), isin="DE000VH2LU39", provider_symbol="DE000VH2LU39")
        clock.seconds = 7199
        for identity in (_identity(), other):
            with pytest.raises(
                MarketDataUnavailableError, match=r"^VONTOBEL_REQUEST_THROTTLED$"
            ) as waiting:
                await adapter.probe(identity)
            assert waiting.value.retry_after == timedelta(seconds=1)
        assert len(calls) == 1

        clock.seconds = 7200
        quote, retrieved, hit = await adapter.probe(_identity())
        assert quote.observed_at == datetime(2026, 9, 11, 19, 59, 13, tzinfo=UTC)
        assert retrieved == clock.utcnow() and not hit
        assert len(calls) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status,minimum",
    [(401, 3600), (403, 3600), (429, 3600), (500, 300), (502, 300), (503, 300), (504, 300)],
)
async def test_missing_retry_header_has_conservative_pause_even_without_quote_cache(
    status, minimum
):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(status)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = VontobelMarketsWarrantQuoteAdapter(
            database=object(),
            settings=VontobelMarketsSettings(enabled=True),
            client=client,
            clock=Clock(),
        )
        results = await asyncio.gather(
            adapter.probe(_identity()),
            adapter.probe(_identity()),
            return_exceptions=True,
        )
    assert str(results[0]) == f"VONTOBEL_HTTP_{status}"
    assert str(results[1]) == "VONTOBEL_REQUEST_THROTTLED"
    assert results[1].retry_after == timedelta(seconds=minimum)
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_discount_route_failure_uses_same_pause_and_never_switches_after_access_denial():
    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(404 if len(calls) == 1 else 403)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = VontobelMarketsWarrantQuoteAdapter(
            database=object(),
            settings=VontobelMarketsSettings(enabled=True),
            client=client,
            clock=Clock(),
        )
        with pytest.raises(MarketDataAuthorizationError, match="VONTOBEL_HTTP_403"):
            await adapter.probe(_identity())
        with pytest.raises(MarketDataUnavailableError, match="VONTOBEL_REQUEST_THROTTLED"):
            await adapter.probe(_identity())
    assert len(calls) == 2
    assert "/optionsscheine/" in calls[0]
    assert "/discount-optionsscheine/" in calls[1]


@pytest.mark.asyncio
async def test_transport_failure_has_shared_pause_without_private_transport_details():
    calls = []

    def handler(request):
        calls.append(request)
        raise httpx.ReadTimeout("private transport URL and detail", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = VontobelMarketsWarrantQuoteAdapter(
            database=object(),
            settings=VontobelMarketsSettings(enabled=True),
            client=client,
            clock=Clock(),
        )
        with pytest.raises(MarketDataUnavailableError, match=r"^VONTOBEL_TRANSPORT_ERROR$"):
            await adapter.probe(_identity())
        with pytest.raises(MarketDataUnavailableError, match=r"^VONTOBEL_REQUEST_THROTTLED$"):
            await adapter.probe(_identity())
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_stored_original_quote_survives_failure_and_recovery_without_retimestamping(
    context,
):
    c, clock, calls = context, Clock(), []
    async with c.database.session_context() as session:
        mapping = await session.scalar(select(WarrantProviderMappingModel))
        mapping.provider = MarketDataProvider.VONTOBEL_MARKETS
        mapping.provider_exchange_code = "ISSUER"
        await session.commit()
    identity = replace(_identity(), listing_id=c.request.warrant_listing_id)

    def handler(request):
        calls.append(request)
        if len(calls) == 2:
            return httpx.Response(429, headers={"Retry-After": "7200"})
        page = _html()
        if len(calls) == 4:
            page = page.replace("2026-09-11T19:59:13+00:00", "2026-09-11T19:59:14+00:00")
        return httpx.Response(200, text=page)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = VontobelMarketsWarrantQuoteAdapter(
            database=c.database,
            settings=VontobelMarketsSettings(enabled=True),
            client=client,
            cache_seconds=60,
            clock=clock,
        )
        adapter._resolve_identity = AsyncMock(return_value=identity)
        retained = RetainedWarrantQuoteProvider(
            c.database, adapter, MarketDataProvider.VONTOBEL_MARKETS
        )
        first = await retained.get_warrant_listing_quote(c.request)
        assert not first.data.retained
        clock.seconds = 30
        cached = await retained.get_warrant_listing_quote(c.request)
        assert cached.retrieved_at == first.retrieved_at
        assert cached.data.observed_at == first.data.observed_at
        assert len(calls) == 1

        clock.seconds = 60
        failed = await retained.get_warrant_listing_quote(c.request)
        assert failed.data.retained and failed.data.refresh_error == "VONTOBEL_HTTP_429"
        assert failed.retrieved_at == first.retrieved_at
        assert failed.data.observed_at == first.data.observed_at
        clock.seconds = 61
        waiting = await retained.get_warrant_listing_quote(c.request)
        assert waiting.data.retained
        assert waiting.data.refresh_error == "VONTOBEL_REQUEST_THROTTLED"
        assert waiting.retrieved_at == first.retrieved_at
        assert waiting.data.observed_at == first.data.observed_at
        assert len(calls) == 2

        clock.seconds = 7260
        repeated = await retained.get_warrant_listing_quote(c.request)
        assert repeated.data.retained and repeated.data.refresh_error
        assert repeated.data.observed_at == first.data.observed_at
        assert repeated.retrieved_at == first.retrieved_at
        assert len(calls) == 3
        clock.seconds = 7319
        still_cached = await retained.get_warrant_listing_quote(c.request)
        assert still_cached.data.retained and len(calls) == 3

        clock.seconds = 7320
        recovered = await retained.get_warrant_listing_quote(c.request)
        assert not recovered.data.retained and not recovered.data.refresh_error
        assert recovered.data.observed_at == first.data.observed_at + timedelta(seconds=1)
        assert recovered.data.bid == first.data.bid
        assert recovered.retrieved_at == clock.utcnow()
        assert len(calls) == 4
