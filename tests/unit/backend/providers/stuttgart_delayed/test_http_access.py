"""HTTP-only regression evidence; these fixtures do not establish live feed access."""

import asyncio
import gzip
import json
import traceback
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select
from tests.unit.backend.features.market_data import test_retained_quotes as retained_tests

from app.core.config.settings import StuttgartDelayedSettings, StuttgartDelayedSourceMode
from app.features.market.persistence.models import TradingVenueModel
from app.features.market_data.domain.enums import MarketDataCapability, MarketDataProvider
from app.features.market_data.persistence.models import WarrantQuoteObservationModel
from app.features.market_data.service.errors import (
    MarketDataAuthenticationError,
    MarketDataAuthorizationError,
    MarketDataRateLimitError,
    MarketDataTimeoutError,
    MarketDataUnavailableError,
)
from app.features.market_data.service.retained_quotes import RetainedWarrantQuoteProvider
from app.features.market_data.service.types import WarrantQuoteRequest
from app.features.product.persistence.models import WarrantModel
from app.providers.stuttgart_delayed import adapter as module
from app.providers.stuttgart_delayed.adapter import (
    StuttgartDelayedWarrantQuoteAdapter,
    _ListingIdentity,
)

_DIRECT_URL = "https://mirror.example/latest.json.gz?private=secret-query"
_DOWNLOAD_URL = "https://ddl.service.boerse-stuttgart.de/s/secret-download"
_OBSERVED_AT = datetime(2026, 12, 23, 20, 58, 8, tzinfo=UTC)
_NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)
context = retained_tests.context


class _Database:
    pass


class _Clock:
    seconds = 100.0

    def install(self, monkeypatch):
        clock = self

        class _DateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                value = _NOW + timedelta(seconds=clock.seconds - 100)
                return value if tz is None else value.astimezone(tz)

        monkeypatch.setattr(module, "monotonic", lambda: clock.seconds)
        monkeypatch.setattr(module, "datetime", _DateTime)


def _payload(observed_at=_OBSERVED_AT):
    return gzip.compress(
        json.dumps(
            [
                {
                    "Isin": isin,
                    "VenueOfPublication": "XSTU",
                    "PriceCurrency": "EUR",
                    "Bid": "2.40",
                    "Ask": "2.50",
                    "TransactionTime": observed_at.isoformat(),
                }
                for isin in ("DE000TEST123", "DE000TEST456")
            ]
        ).encode()
    )


def _adapter(client, *, cache_seconds=0, **settings):
    values = {
        "enabled": True,
        "source_mode": StuttgartDelayedSourceMode.DIRECT_URL,
        "direct_url": _DIRECT_URL,
    }
    values.update(settings)
    return StuttgartDelayedWarrantQuoteAdapter(
        database=_Database(),  # type: ignore[arg-type]
        settings=StuttgartDelayedSettings(**values),
        client=client,
        cache_seconds=cache_seconds,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "error_type", "retryable"),
    [
        (401, MarketDataAuthenticationError, False),
        (403, MarketDataAuthorizationError, False),
        (429, MarketDataRateLimitError, True),
        (503, MarketDataUnavailableError, True),
    ],
)
async def test_http_failure_classification_and_safe_error(
    monkeypatch, status, error_type, retryable
):
    clock = _Clock()
    clock.install(monkeypatch)

    def handler(request):
        return httpx.Response(status, headers={"Retry-After": "7200"}, text="private response body")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client)
        with pytest.raises(error_type) as caught:
            await adapter._load_latest_payload()

    error = caught.value
    assert str(error) == f"STUTTGART_HTTP_{status}"
    assert error.provider == MarketDataProvider.BOERSE_STUTTGART_DELAYED
    assert error.capability == MarketDataCapability.WARRANT_LISTING_QUOTE
    assert error.retryable is retryable
    assert error.retry_after == timedelta(hours=2)
    trace = "".join(traceback.format_exception(error))
    assert "secret-query" not in trace
    assert "private response body" not in trace
    assert "mirror.example" not in trace


@pytest.mark.asyncio
@pytest.mark.parametrize("retry_after", ["7200", format_datetime(_NOW + timedelta(hours=2))])
async def test_retry_after_seconds_and_http_date_are_not_shortened(monkeypatch, retry_after):
    clock = _Clock()
    clock.install(monkeypatch)
    calls = 0

    def handler(request):
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503, headers={"Retry-After": retry_after})
        return httpx.Response(200, content=_payload())

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client)
        with pytest.raises(MarketDataUnavailableError, match="STUTTGART_HTTP_503"):
            await adapter._load_latest_payload()

        clock.seconds += 7100
        with pytest.raises(MarketDataUnavailableError) as deferred:
            await adapter._load_latest_payload()
        assert str(deferred.value) == "STUTTGART_REQUEST_THROTTLED"
        assert deferred.value.retry_after == timedelta(seconds=100)
        assert deferred.value.cause_reason == "STUTTGART_HTTP_503"
        assert calls == 1

        clock.seconds += 100
        payload = await adapter._load_latest_payload()
        assert payload[0]["TransactionTime"] == _OBSERVED_AT.isoformat()
        assert calls == 2


@pytest.mark.asyncio
async def test_parallel_listings_share_pause_recover_and_preserve_cached_timestamps(monkeypatch):
    clock = _Clock()
    clock.install(monkeypatch)
    calls = 0

    async def handler(request):
        nonlocal calls
        calls += 1
        await asyncio.sleep(0)
        if calls == 1:
            return httpx.Response(403)
        return httpx.Response(200, content=_payload())

    requests = [
        WarrantQuoteRequest(
            workspace_id=uuid4(),
            warrant_listing_id=uuid4(),
            correlation_id=uuid4(),
            as_of=_NOW,
        )
        for _ in range(2)
    ]
    isins = dict(
        zip(
            [request.warrant_listing_id for request in requests],
            ["DE000TEST123", "DE000TEST456"],
            strict=True,
        )
    )

    async def resolve(request):
        return _ListingIdentity(
            listing_id=request.warrant_listing_id,
            symbol=None,
            currency="EUR",
            isin=isins[request.warrant_listing_id],
            mic="XSTU",
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client, cache_seconds=1800)
        monkeypatch.setattr(adapter, "_resolve_identity", resolve)
        errors = await asyncio.gather(
            *(adapter.get_warrant_listing_quote(request) for request in requests),
            return_exceptions=True,
        )
        assert isinstance(errors[0], MarketDataAuthorizationError)
        assert str(errors[0]) == "STUTTGART_HTTP_403"
        assert isinstance(errors[1], MarketDataUnavailableError)
        assert str(errors[1]) == "STUTTGART_REQUEST_THROTTLED"
        assert errors[1].cause_reason == "STUTTGART_HTTP_403"
        assert calls == 1

        clock.seconds += 600
        with pytest.raises(MarketDataUnavailableError) as deferred:
            await adapter._load_url_payload(_DOWNLOAD_URL)
        assert deferred.value.retry_after == timedelta(seconds=3000)
        assert calls == 1

        # Reading the pause must not move its deadline beyond the original hour.
        clock.seconds += 3000
        results = await asyncio.gather(
            *(adapter.get_warrant_listing_quote(request) for request in requests)
        )
        assert calls == 2
        assert {result.data.provider_symbol for result in results} == set(isins.values())
        assert all(result.data.observed_at == _OBSERVED_AT for result in results)
        assert results[0].retrieved_at == results[1].retrieved_at == _NOW + timedelta(hours=1)

        clock.seconds += 60
        cached = await adapter.get_warrant_listing_quote(requests[0])
        assert calls == 2
        assert cached.retrieved_at == results[0].retrieved_at
        assert cached.data.observed_at == _OBSERVED_AT


@pytest.mark.asyncio
@pytest.mark.parametrize("failure_at", ["index", "download"])
async def test_index_and_download_share_one_pause_and_recover(monkeypatch, failure_at):
    clock = _Clock()
    clock.install(monkeypatch)
    calls = []
    recovering = False

    def handler(request):
        endpoint = "download" if request.url.host == "ddl.service.boerse-stuttgart.de" else "index"
        calls.append(endpoint)
        if endpoint == failure_at and not recovering:
            return httpx.Response(429)
        if endpoint == "index":
            return httpx.Response(200, text=f'<a href="{_DOWNLOAD_URL}">Download</a>')
        return httpx.Response(200, content=_payload())

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client, source_mode=StuttgartDelayedSourceMode.INDEX)
        with pytest.raises(MarketDataRateLimitError, match="STUTTGART_HTTP_429"):
            await adapter._load_latest_payload()
        initial_calls = ["index"] if failure_at == "index" else ["index", "download"]
        assert calls == initial_calls

        # Calling either loader, including a different identity's direct URL, is paused.
        with pytest.raises(MarketDataUnavailableError, match="STUTTGART_REQUEST_THROTTLED"):
            await adapter._load_url_payload(_DOWNLOAD_URL)
        with pytest.raises(MarketDataUnavailableError, match="STUTTGART_REQUEST_THROTTLED"):
            await adapter._load_index_payload()
        assert calls == initial_calls

        clock.seconds += 3600
        recovering = True
        payload = await adapter._load_latest_payload()
        assert payload[0]["TransactionTime"] == _OBSERVED_AT.isoformat()
        assert calls == [*initial_calls, "index", "download"]


@pytest.mark.asyncio
async def test_parallel_index_and_direct_loaders_cannot_escape_new_pause():
    calls = []

    async def handler(request):
        calls.append(request.url.host)
        await asyncio.sleep(0)
        return httpx.Response(403)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client)
        errors = await asyncio.gather(
            adapter._load_index_payload(),
            adapter._load_url_payload(_DOWNLOAD_URL),
            return_exceptions=True,
        )

    assert len(calls) == 1
    assert isinstance(errors[0], MarketDataAuthorizationError)
    assert str(errors[0]) == "STUTTGART_HTTP_403"
    assert isinstance(errors[1], MarketDataUnavailableError)
    assert str(errors[1]) == "STUTTGART_REQUEST_THROTTLED"
    assert errors[1].cause_reason == "STUTTGART_HTTP_403"


@pytest.mark.asyncio
@pytest.mark.parametrize("transport_error", [httpx.ReadTimeout, httpx.ConnectError])
async def test_transport_failure_has_safe_error_and_shared_pause(monkeypatch, transport_error):
    clock = _Clock()
    clock.install(monkeypatch)
    calls = 0

    def handler(request):
        nonlocal calls
        calls += 1
        raise transport_error(f"secret transport details: {request.url}", request=request)

    expected = (
        MarketDataTimeoutError
        if transport_error is httpx.ReadTimeout
        else MarketDataUnavailableError
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client)
        with pytest.raises(expected) as caught:
            await adapter._load_latest_payload()
        assert str(caught.value) == "STUTTGART_TRANSPORT_ERROR"
        assert caught.value.retry_after == timedelta(minutes=5)
        trace = "".join(traceback.format_exception(caught.value))
        assert "secret-query" not in trace
        assert "secret transport details" not in trace
        with pytest.raises(MarketDataUnavailableError) as deferred:
            await adapter._load_url_payload(_DOWNLOAD_URL)
        assert deferred.value.cause_reason == "STUTTGART_TRANSPORT_ERROR"
        assert calls == 1


@pytest.mark.asyncio
async def test_missing_file_does_not_pause_other_downloads():
    calls = 0

    def handler(request):
        nonlocal calls
        calls += 1
        return httpx.Response(404) if calls == 1 else httpx.Response(200, content=_payload())

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client)
        with pytest.raises(MarketDataUnavailableError, match="STUTTGART_HTTP_404"):
            await adapter._load_url_payload(_DIRECT_URL)
        payload = await adapter._load_url_payload(_DOWNLOAD_URL)
        assert payload[0]["TransactionTime"] == _OBSERVED_AT.isoformat()
        assert calls == 2


@pytest.mark.asyncio
async def test_missing_download_retains_stored_original_quote_and_allows_recovery(context):
    c, calls = context, 0
    async with c.database.session_context() as session:
        venue = await session.get(TradingVenueModel, c.venue)
        venue.mic = "XSTU"
        warrant = await session.get(WarrantModel, c.warrant)
        warrant.isin = "DE000TEST123"
        await session.commit()

    def handler(request):
        nonlocal calls
        calls += 1
        if calls == 2:
            return httpx.Response(404)
        observed = _OBSERVED_AT + timedelta(seconds=1) if calls == 4 else _OBSERVED_AT
        return httpx.Response(200, content=_payload(observed))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = StuttgartDelayedWarrantQuoteAdapter(
            database=c.database,
            settings=StuttgartDelayedSettings(
                enabled=True,
                source_mode=StuttgartDelayedSourceMode.DIRECT_URL,
                direct_url=_DIRECT_URL,
            ),
            client=client,
        )
        retained = RetainedWarrantQuoteProvider(
            c.database, adapter, MarketDataProvider.BOERSE_STUTTGART_DELAYED
        )
        first = await retained.get_warrant_listing_quote(c.request)
        assert first.data is not None and not first.data.retained
        failed = await retained.get_warrant_listing_quote(c.request)
        assert failed.data.retained
        assert failed.data.refresh_error == "STUTTGART_HTTP_404"
        assert failed.data.bid == first.data.bid
        assert failed.data.observed_at == first.data.observed_at == _OBSERVED_AT
        assert failed.retrieved_at == first.retrieved_at

        async with c.database.session_context() as session:
            stored = await session.scalar(select(WarrantQuoteObservationModel))
            assert stored.payload["data"]["refresh_error"] is None
            assert stored.payload["data"]["retained"] is False

        # A file-level 404 does not impose a provider-wide pause on the next download.
        repeated = await retained.get_warrant_listing_quote(c.request)
        assert calls == 3
        assert repeated.data.retained and repeated.data.refresh_error == "STUTTGART_HTTP_404"
        assert repeated.data.observed_at == first.data.observed_at
        assert repeated.retrieved_at == first.retrieved_at

        # A later original confirms a new observation, even if the price is unchanged.
        recovered = await retained.get_warrant_listing_quote(c.request)
        assert not recovered.data.retained and recovered.data.refresh_error is None
        assert recovered.data.observed_at == _OBSERVED_AT + timedelta(seconds=1)
        assert recovered.data.bid == first.data.bid
        assert calls == 4


@pytest.mark.asyncio
async def test_local_directory_remains_available_during_http_pause(tmp_path):
    local = tmp_path / "XSTU-pretrade-20261223T2100.json.gz"
    local.write_bytes(_payload())
    calls = 0

    def handler(request):
        nonlocal calls
        calls += 1
        return httpx.Response(403)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(
            client,
            source_mode=StuttgartDelayedSourceMode.LOCAL_DIRECTORY,
            local_directory=str(tmp_path),
        )
        with pytest.raises(MarketDataAuthorizationError):
            await adapter._load_url_payload(_DIRECT_URL)
        payload = await adapter._load_latest_payload()
        assert payload[0]["TransactionTime"] == _OBSERVED_AT.isoformat()
        assert calls == 1
