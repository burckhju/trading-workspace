"""One exact-route retry window and provider pacing across quote consumers."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from tests.unit.backend.features.market_data import test_retained_quotes as retained_tests

from app.core.config import Settings
from app.core.di import ApplicationContainer
from app.features.market_data.domain.enums import MarketDataProvider, QualityStatus
from app.features.market_data.persistence.quote_identity import read_quote_identity
from app.features.market_data.service.errors import (
    MarketDataInvalidResponseError,
    MarketDataUnavailableError,
)
from app.features.market_data.service.quote_flights import WarrantQuoteFlights
from app.features.market_data.service.retained_quotes import RetainedWarrantQuoteProvider

context = retained_tests.context
PROVIDER = MarketDataProvider.FRANKFURT_QUOTES
NOW = datetime(2026, 9, 11, 18, tzinfo=UTC)


class Clock:
    def __init__(self):
        self.seconds = 0.0

    def timer(self):
        return self.seconds

    def now(self):
        return NOW + timedelta(seconds=self.seconds)


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["http", "empty", "identity", "retained"])
async def test_failed_route_waits_across_provider_instances_and_purposes(context, failure):
    c, clock = context, Clock()
    flights = WarrantQuoteFlights(failure_retry_seconds=300, timer=clock.timer, clock=clock.now)
    if failure == "retained":
        await RetainedWarrantQuoteProvider(
            c.database, c.provider, PROVIDER
        ).get_warrant_listing_quote(c.request)
        c.provider.get_warrant_listing_quote.reset_mock()
    if failure in {"http", "retained"}:
        c.provider.get_warrant_listing_quote.side_effect = TimeoutError("private-response")
    elif failure == "empty":
        c.provider.get_warrant_listing_quote.return_value = replace(c.result, data=None)
    else:
        c.provider.get_warrant_listing_quote.return_value = replace(
            c.result, data=replace(c.result.data, currency="USD")
        )
    first = RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER, flights=flights)
    async with c.database.session_context() as session:
        identity = await read_quote_identity(session, c.request, PROVIDER)
    if failure in {"http", "identity"}:
        with pytest.raises(MarketDataInvalidResponseError):
            await first.get_warrant_listing_quote(c.request)
    else:
        rejected = await first.get_warrant_listing_quote(c.request)
        assert rejected.data is None or rejected.data.refresh_error
    c.provider.get_warrant_listing_quote.assert_awaited_once()
    assert flights.retry_at(c.request.workspace_id, PROVIDER, identity.key) == (
        NOW + timedelta(seconds=300)
    )

    # A second consumer owns a fresh wrapper and a stricter age/purpose request,
    # but shares the application's exact-route wait and never repeats transport.
    second = RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER, flights=flights)
    strict = replace(c.request, correlation_id=uuid4(), max_quote_age_seconds=30)
    clock.seconds = 299
    with pytest.raises(MarketDataUnavailableError, match=r"^WARRANT_QUOTE_RETRY_PENDING$") as error:
        await second.get_warrant_listing_quote(strict)
    assert error.value.retry_after == timedelta(seconds=1)
    assert error.value.provider is PROVIDER
    assert error.value.retryable
    c.provider.get_warrant_listing_quote.assert_awaited_once()
    saved = await second.read_saved(strict)
    assert (saved is not None) == (failure == "retained")
    c.provider.get_warrant_listing_quote.assert_awaited_once()

    clock.seconds = 300
    assert flights.retry_at(c.request.workspace_id, PROVIDER, identity.key) is None
    c.provider.get_warrant_listing_quote.side_effect = None
    c.provider.get_warrant_listing_quote.return_value = c.result
    success = await second.get_warrant_listing_quote(strict)
    assert success.data == c.result.data
    assert c.provider.get_warrant_listing_quote.await_count == 2
    assert flights.retry_at(c.request.workspace_id, PROVIDER, identity.key) is None
    await flights.close()


@pytest.mark.asyncio
async def test_provider_pacing_is_part_of_shared_work_and_success_has_no_added_ttl(context):
    c = context
    flights = WarrantQuoteFlights(failure_retry_seconds=300)
    entered, finish = asyncio.Event(), asyncio.Event()

    async def pace():
        entered.set()
        await finish.wait()

    pacing = AsyncMock(side_effect=pace)
    operation = AsyncMock(return_value=c.result)
    flights.set_pacing(PROVIDER, pacing)
    first = asyncio.create_task(
        flights.run(
            request=c.request,
            provider=PROVIDER,
            identity_key="confirmed-route",
            operation=operation,
        )
    )
    await entered.wait()
    other_request = replace(c.request, correlation_id=uuid4(), max_quote_age_seconds=30)
    second = asyncio.create_task(
        flights.run(
            request=other_request,
            provider=PROVIDER,
            identity_key="confirmed-route",
            operation=operation,
        )
    )
    async with asyncio.timeout(2):
        while flights.status()[0].participants != 2:
            await asyncio.sleep(0)
    operation.assert_not_awaited()
    pacing.assert_awaited_once()
    finish.set()
    first_result, second_result = await asyncio.gather(first, second)
    assert first_result.correlation_id == c.request.correlation_id
    assert second_result.correlation_id == other_request.correlation_id
    operation.assert_awaited_once()

    await flights.run(
        request=c.request, provider=PROVIDER, identity_key="confirmed-route", operation=operation
    )
    assert pacing.await_count == operation.await_count == 2
    assert flights.retry_at(c.request.workspace_id, PROVIDER, "confirmed-route") is None
    await flights.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid", ["quality", "missing_price"])
async def test_unusable_transport_results_create_retry_window(context, invalid):
    c, clock = context, Clock()
    flights = WarrantQuoteFlights(failure_retry_seconds=300, timer=clock.timer, clock=clock.now)
    result = (
        replace(c.result, quality_status=QualityStatus.SUSPICIOUS)
        if invalid == "quality"
        else replace(
            c.result,
            data=replace(c.result.data, reference_price=None, reference_price_type=None),
        )
    )
    operation = AsyncMock(return_value=result)
    await flights.run(
        request=c.request, provider=PROVIDER, identity_key="confirmed-route", operation=operation
    )
    with pytest.raises(MarketDataUnavailableError, match="WARRANT_QUOTE_RETRY_PENDING"):
        await flights.run(
            request=c.request,
            provider=PROVIDER,
            identity_key="confirmed-route",
            operation=operation,
        )
    operation.assert_awaited_once()
    await flights.close()


@pytest.mark.asyncio
async def test_provider_retry_after_is_respected_and_other_confirmed_routes_remain_available(
    context,
):
    c, clock = context, Clock()
    flights = WarrantQuoteFlights(failure_retry_seconds=300, timer=clock.timer, clock=clock.now)
    operation = AsyncMock(
        side_effect=MarketDataUnavailableError(
            "WARRANT_PROVIDER_BUSY", provider=PROVIDER, retry_after=timedelta(seconds=600)
        )
    )
    with pytest.raises(MarketDataUnavailableError, match="WARRANT_PROVIDER_BUSY"):
        await flights.run(
            request=c.request, provider=PROVIDER, identity_key="failed-route", operation=operation
        )
    assert flights.retry_at(c.request.workspace_id, PROVIDER, "failed-route") == (
        NOW + timedelta(seconds=600)
    )
    success = AsyncMock(return_value=c.result)
    await flights.run(
        request=c.request, provider=PROVIDER, identity_key="other-route", operation=success
    )
    success.assert_awaited_once()
    assert flights.retry_at(uuid4(), PROVIDER, "failed-route") is None
    assert (
        flights.retry_at(
            c.request.workspace_id, MarketDataProvider.BOERSE_STUTTGART_DELAYED, "failed-route"
        )
        is None
    )
    await flights.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("has_saved_quote", [False, True])
async def test_retained_boundary_preserves_longer_provider_retry_after(context, has_saved_quote):
    c, clock = context, Clock()
    if has_saved_quote:
        await RetainedWarrantQuoteProvider(
            c.database, c.provider, PROVIDER
        ).get_warrant_listing_quote(c.request)
        c.provider.get_warrant_listing_quote.reset_mock()
    flights = WarrantQuoteFlights(failure_retry_seconds=300, timer=clock.timer, clock=clock.now)
    c.provider.get_warrant_listing_quote.side_effect = MarketDataUnavailableError(
        "FRANKFURT_PROVIDER_BUSY", provider=PROVIDER, retry_after=timedelta(seconds=600)
    )
    reader = RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER, flights=flights)
    if has_saved_quote:
        result = await reader.get_warrant_listing_quote(c.request)
        assert result.data.retained and result.data.refresh_error == "FRANKFURT_PROVIDER_BUSY"
        assert result.retrieved_at == c.result.retrieved_at
        assert result.data.observed_at == c.result.data.observed_at
    else:
        with pytest.raises(MarketDataInvalidResponseError) as error:
            await reader.get_warrant_listing_quote(c.request)
        assert error.value.retry_after == timedelta(seconds=600)
    async with c.database.session_context() as session:
        identity = await read_quote_identity(session, c.request, PROVIDER)
    assert flights.retry_at(c.request.workspace_id, PROVIDER, identity.key) == (
        NOW + timedelta(seconds=600)
    )
    clock.seconds = 300
    another = RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER, flights=flights)
    with pytest.raises(MarketDataUnavailableError, match="WARRANT_QUOTE_RETRY_PENDING") as error:
        await another.get_warrant_listing_quote(c.request)
    assert error.value.retry_after == timedelta(seconds=300)
    c.provider.get_warrant_listing_quote.assert_awaited_once()
    clock.seconds = 600
    c.provider.get_warrant_listing_quote.side_effect = None
    assert (await another.get_warrant_listing_quote(c.request)).data == c.result.data
    assert c.provider.get_warrant_listing_quote.await_count == 2
    await flights.close()


@pytest.mark.asyncio
async def test_negative_retry_registry_is_bounded_and_passive_reads_do_not_extend_windows(context):
    c, clock = context, Clock()
    flights = WarrantQuoteFlights(
        max_cooldowns=2, failure_retry_seconds=300, timer=clock.timer, clock=clock.now
    )
    operation = AsyncMock(return_value=replace(c.result, data=None))
    for identity_key in ("oldest", "middle", "newest"):
        await flights.run(
            request=c.request, provider=PROVIDER, identity_key=identity_key, operation=operation
        )
    assert flights.retry_at(c.request.workspace_id, PROVIDER, "oldest") is None
    clock.seconds = 299
    for _ in range(3):
        assert flights.retry_at(c.request.workspace_id, PROVIDER, "middle") == (
            NOW + timedelta(seconds=300)
        )
    clock.seconds = 300
    assert flights.retry_at(c.request.workspace_id, PROVIDER, "middle") is None
    assert flights.retry_at(c.request.workspace_id, PROVIDER, "newest") is None
    assert operation.await_count == 3
    await flights.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("refresh_enabled", [False, True])
async def test_application_uses_existing_warrant_interval_even_without_scheduler(
    context, refresh_enabled
):
    c = context
    settings = Settings(
        _env_file=None,
        environment="test",
        market_data={"refresh": {"enabled": refresh_enabled, "warrants_interval_seconds": 120}},
    )
    container = ApplicationContainer.build(settings)
    operation = AsyncMock(side_effect=TimeoutError())
    before = datetime.now(UTC)
    with pytest.raises(TimeoutError):
        await container.quote_flights.run(
            request=c.request,
            provider=PROVIDER,
            identity_key="confirmed-route",
            operation=operation,
        )
    after = datetime.now(UTC)
    retry = container.quote_flights.retry_at(c.request.workspace_id, PROVIDER, "confirmed-route")
    assert before + timedelta(seconds=120) <= retry <= after + timedelta(seconds=120)
    await container.close()
