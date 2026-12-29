"""Tests for the EODHD HTTP transport boundary."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from email.utils import format_datetime
from unittest.mock import Mock

import httpx
import pytest
from pydantic import SecretStr

from app.core.config.settings import EodhdSettings
from app.features.market_data.domain.enums import MarketDataCapability
from app.features.market_data.service.errors import (
    MarketDataAuthenticationError,
    MarketDataBudgetExhaustedError,
    MarketDataConfigurationError,
    MarketDataInvalidResponseError,
    MarketDataRateLimitError,
    MarketDataTimeoutError,
    MarketDataUnavailableError,
)
from app.providers.eodhd.client import EodhdClient

CAPABILITY = MarketDataCapability.HISTORICAL_DAILY_PRICES


def settings(**overrides: object) -> EodhdSettings:
    values: dict[str, object] = {"enabled": True, "api_key": SecretStr("top-secret")}
    values.update(overrides)
    return EodhdSettings(**values)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_client_adds_credentials_without_exposing_them_in_result() -> None:
    seen_url = ""

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal seen_url
        seen_url = str(request.url)
        return httpx.Response(200, json=[{"date": "2026-08-04"}])

    async with httpx.AsyncClient(
        base_url="https://eodhd.test/api", transport=httpx.MockTransport(handler)
    ) as http:
        result = await EodhdClient(settings=settings(), client=http).get_json(
            "/eod/SAP.XETRA", capability=CAPABILITY, params={"from": "2026-08-01"}
        )
    assert result == [{"date": "2026-08-04"}]
    assert "api_token=top-secret" in seen_url
    assert "fmt=json" in seen_url


@pytest.mark.asyncio
async def test_client_decodes_json_floats_as_decimal() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=b'[{"close": 123.45}]',
            headers={"content-type": "application/json"},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        result = await EodhdClient(settings=settings(), client=http).get_json(
            "https://eodhd.test/api/eod/SAP", capability=CAPABILITY
        )

    assert result == [{"close": Decimal("123.45")}]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "error_type", "retryable"),
    [
        (401, MarketDataAuthenticationError, False),
        (429, MarketDataRateLimitError, True),
        (503, MarketDataUnavailableError, True),
        (418, MarketDataInvalidResponseError, False),
    ],
)
async def test_client_translates_statuses(
    status: int, error_type: type[Exception], retryable: bool
) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status, headers={"Retry-After": "7"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(error_type) as exc_info:
            await EodhdClient(settings=settings(), client=http).get_json(
                "https://eodhd.test/api/eod/SAP", capability=CAPABILITY
            )
    assert exc_info.value.retryable is retryable
    if status in {429, 503}:
        assert exc_info.value.retry_after == timedelta(seconds=7)


@pytest.mark.asyncio
@pytest.mark.parametrize("retry_after", [None, "120"])
async def test_daily_limit_pauses_all_routes_until_utc_reset_or_longer(monkeypatch, retry_after):
    class BeforeMidnight(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 31, 23, 59, tzinfo=UTC)

    timer = Mock(return_value=100.0)
    monkeypatch.setattr("app.providers.eodhd.client.monotonic", timer)
    monkeypatch.setattr("app.providers.eodhd.client.datetime", BeforeMidnight)
    expected = 120 if retry_after else 60
    paths = []

    def handler(request):
        paths.append(request.url.path)
        if len(paths) == 1:
            headers = {"Retry-After": retry_after} if retry_after else {}
            return httpx.Response(402, headers=headers)
        return httpx.Response(200, json=[])

    async with httpx.AsyncClient(
        base_url="https://eodhd.test/api", transport=httpx.MockTransport(handler)
    ) as http:
        client = EodhdClient(settings=settings(), client=http)
        for elapsed in (0, expected - 1):
            timer.return_value = 100.0 + elapsed
            with pytest.raises(MarketDataBudgetExhaustedError) as error:
                await client.get_json("/eod/SYN.F" if elapsed else "/user/", capability=CAPABILITY)
            assert str(error.value) == "EODHD_DAILY_LIMIT_REACHED"
            assert not error.value.retryable
            assert error.value.retry_after == timedelta(seconds=expected - elapsed)
        timer.return_value = 100.0 + expected
        assert await client.get_json("/eod/SYN.F", capability=CAPABILITY) == []
        assert paths == ["/api/user/", "/api/eod/SYN.F"]


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [429, 503])
async def test_long_provider_pause_across_catalog_and_daily_prices(monkeypatch, status):
    clock = Mock(return_value=100.0)
    monkeypatch.setattr("app.providers.eodhd.client.monotonic", clock)
    paths = []

    def handler(request):
        paths.append(request.url.path)
        if len(paths) == 1:
            return httpx.Response(status, headers={"Retry-After": "900"})
        return httpx.Response(200, json=[])

    async with httpx.AsyncClient(
        base_url="https://eodhd.test/api", transport=httpx.MockTransport(handler)
    ) as http:
        client = EodhdClient(settings=settings(), client=http)
        with pytest.raises((MarketDataRateLimitError, MarketDataUnavailableError)) as failed:
            await client.get_json(
                "/exchange-symbol-list/F", capability=MarketDataCapability.INSTRUMENT_SEARCH
            )
        assert not failed.value.retryable
        assert failed.value.retry_after == timedelta(seconds=900)
        for elapsed in (30, 899):
            clock.return_value = 100.0 + elapsed
            with pytest.raises(MarketDataRateLimitError, match="EODHD_REQUEST_THROTTLED") as wait:
                await client.get_json("/eod/SAP.F", capability=CAPABILITY)
            assert wait.value.retry_after == timedelta(seconds=900 - elapsed)
        clock.return_value = 1000.0
        assert await client.get_json("/eod/SAP.F", capability=CAPABILITY) == []
        assert paths == ["/api/exchange-symbol-list/F", "/api/eod/SAP.F"]


def test_retry_after_supports_http_date_and_ignores_invalid_headers():
    deadline = datetime.now(UTC) + timedelta(minutes=15)
    response = httpx.Response(429, headers={"Retry-After": format_datetime(deadline, usegmt=True)})
    assert timedelta(seconds=895) < EodhdClient._retry_after(response) <= timedelta(minutes=15)
    for value in ("not-a-date", "-1", "9" * 100):
        assert EodhdClient._retry_after(httpx.Response(429, headers={"Retry-After": value})) is None


@pytest.mark.asyncio
async def test_client_translates_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(MarketDataTimeoutError) as exc_info:
            await EodhdClient(settings=settings(), client=http).get_json(
                "https://eodhd.test/api/eod/SAP", capability=CAPABILITY
            )
    assert exc_info.value.retryable is True


@pytest.mark.asyncio
async def test_client_rejects_disabled_or_missing_credentials_before_request() -> None:
    calls = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        for config in (settings(enabled=False), settings(api_key=None)):
            with pytest.raises(MarketDataConfigurationError):
                await EodhdClient(settings=config, client=http).get_json(
                    "https://eodhd.test/api/eod/SAP", capability=CAPABILITY
                )
    assert calls == 0


@pytest.mark.asyncio
async def test_client_rejects_invalid_json() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not-json")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(MarketDataInvalidResponseError):
            await EodhdClient(settings=settings(), client=http).get_json(
                "https://eodhd.test/api/eod/SAP", capability=CAPABILITY
            )
