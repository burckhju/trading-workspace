"""Shared acquisition and passive reads with real saved-route SQL/JSON evidence."""

import asyncio
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.unit.backend.features.market_data import (
    test_retained_quotes as retained_tests,
)

from app.core.config import Settings
from app.core.di import ApplicationContainer
from app.features.market_data.domain.enums import CacheStatus, MarketDataProvider
from app.features.market_data.persistence.models import (
    WarrantProviderMappingModel,
    WarrantQuoteObservationModel,
    WarrantQuoteSampleModel,
)
from app.features.market_data.persistence.quote_identity import read_quote_identity
from app.features.market_data.service.errors import (
    MarketDataCurrencyConflictError,
    MarketDataMappingError,
    MarketDataUnavailableError,
)
from app.features.market_data.service.quote_flights import WarrantQuoteFlights
from app.features.market_data.service.refresh import MarketDataRefreshRuntime
from app.features.market_data.service.retained_quotes import (
    RetainedWarrantQuoteProvider,
)
from app.features.position_monitoring.service.quote_runtime import (
    build_warrant_quote_resolver,
)

context = retained_tests.context
PROVIDER = MarketDataProvider.FRANKFURT_QUOTES


def container_for(c):
    return ApplicationContainer(
        settings=Settings(_env_file=None, environment="test"),
        database=c.database,
        frankfurt=c.provider,
    )


async def wait_for_participants(flights, count):
    async with asyncio.timeout(2):
        while not flights.status() or flights.status()[0].participants != count:
            await asyncio.sleep(0)


@pytest.mark.asyncio
async def test_last_caller_timeout_while_pacing_never_starts_late_provider_io(context):
    flights = WarrantQuoteFlights()
    entered, finish = asyncio.Event(), asyncio.Event()
    operation = AsyncMock(return_value=context.result)

    async def pace():
        entered.set()
        await finish.wait()

    flights.set_pacing(PROVIDER, pace)
    waiter = asyncio.create_task(
        asyncio.wait_for(
            flights.run(
                request=context.request,
                provider=PROVIDER,
                identity_key="synthetic",
                operation=operation,
            ),
            timeout=0.1,
        )
    )
    await entered.wait()
    with pytest.raises(TimeoutError):
        await waiter
    async with asyncio.timeout(2):
        while flights.status():
            await asyncio.sleep(0)
    finish.set()
    operation.assert_not_awaited()
    assert flights.retry_at(context.request.workspace_id, PROVIDER, "synthetic") is None
    await flights.close()


@pytest.mark.asyncio
async def test_another_live_participant_keeps_paced_work_after_one_caller_cancels(context):
    flights = WarrantQuoteFlights()
    entered, finish = asyncio.Event(), asyncio.Event()
    operation = AsyncMock(return_value=context.result)

    async def pace():
        entered.set()
        await finish.wait()

    flights.set_pacing(PROVIDER, pace)

    async def join():
        return await flights.run(
            request=context.request,
            provider=PROVIDER,
            identity_key="synthetic",
            operation=operation,
        )

    first = asyncio.create_task(join())
    await entered.wait()
    second = asyncio.create_task(join())
    await wait_for_participants(flights, 2)
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    assert flights.status()[0].participants == 1
    finish.set()
    assert (await second).data == context.result.data
    operation.assert_awaited_once()
    await flights.close()


@pytest.mark.asyncio
async def test_manual_and_background_resolvers_share_one_refresh(context):
    c = context
    container = container_for(c)
    manual = build_warrant_quote_resolver(container)
    background = MarketDataRefreshRuntime(container)._resolver
    entered, finish = asyncio.Event(), asyncio.Event()

    async def download(request):
        assert request.max_quote_age_seconds == 3600
        entered.set()
        await finish.wait()
        return c.result

    c.provider.get_warrant_listing_quote.side_effect = download
    first = asyncio.create_task(manual.resolve_selected(PROVIDER.value, c.request))
    await entered.wait()
    second_request = replace(c.request, correlation_id=uuid4(), max_quote_age_seconds=30)
    second = asyncio.create_task(background.resolve_selected(PROVIDER.value, second_request))
    await wait_for_participants(container.quote_flights, 2)
    status = container.quote_flights.status()
    assert len(status) == 1 and status[0].provider is PROVIDER
    assert status[0].warrant_listing_id == c.request.warrant_listing_id
    assert container.quote_flights.is_running(c.request.workspace_id, c.request.warrant_listing_id)
    finish.set()
    first_result, second_result = await asyncio.gather(first, second)
    c.provider.get_warrant_listing_quote.assert_awaited_once()
    assert first_result.result.correlation_id == c.request.correlation_id
    assert second_result.result.correlation_id == second_request.correlation_id
    assert (
        first_result.result.retrieved_at
        == second_result.result.retrieved_at
        == c.result.retrieved_at
    )
    assert first_result.result.data.observed_at == second_result.result.data.observed_at
    assert container.quote_flights.status() == ()
    with Session(c.database.engine) as session:
        assert len(list(session.scalars(select(WarrantQuoteObservationModel)))) == 1
        assert len(list(session.scalars(select(WarrantQuoteSampleModel)))) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("cancel_first", [False, True])
async def test_cancelling_one_participant_keeps_shared_acquisition(context, cancel_first):
    c = context
    container = container_for(c)
    entered, finish = asyncio.Event(), asyncio.Event()

    async def download(_request):
        entered.set()
        await finish.wait()
        return c.result

    c.provider.get_warrant_listing_quote.side_effect = download
    tasks = [
        asyncio.create_task(
            build_warrant_quote_resolver(container).resolve_selected(PROVIDER.value, c.request)
        )
        for _ in range(2)
    ]
    await entered.wait()
    await wait_for_participants(container.quote_flights, 2)
    cancelled, survivor = tasks if cancel_first else tasks[::-1]
    cancelled.cancel()
    with pytest.raises(asyncio.CancelledError):
        await cancelled
    assert container.quote_flights.status()[0].participants == 1
    finish.set()
    assert (await survivor).result is not None
    c.provider.get_warrant_listing_quote.assert_awaited_once()
    assert container.quote_flights.status() == ()


@pytest.mark.asyncio
async def test_timeout_does_not_cancel_provider_and_shutdown_joins_it(context):
    c = context
    container = container_for(c)
    entered, cancelled = asyncio.Event(), asyncio.Event()

    async def download(_request):
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()

    c.provider.get_warrant_listing_quote.side_effect = download
    task = asyncio.create_task(
        build_warrant_quote_resolver(container).resolve_selected(PROVIDER.value, c.request)
    )
    await entered.wait()
    with pytest.raises(TimeoutError):
        await asyncio.wait_for(task, timeout=0.01)
    assert not cancelled.is_set()
    assert container.quote_flights.status()[0].participants == 0
    await container.quote_flights.close()
    assert cancelled.is_set()
    assert container.quote_flights.status() == ()


@pytest.mark.asyncio
async def test_saved_read_and_stored_resolver_never_call_or_write(context):
    c = context
    original = RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER)
    await original.get_warrant_listing_quote(c.request)
    c.provider.get_warrant_listing_quote.reset_mock()
    checked_at = datetime.now(UTC)
    reader = RetainedWarrantQuoteProvider(
        c.database, c.provider, PROVIDER, capture_clock=lambda: checked_at
    )
    with Session(c.database.engine) as session:
        saved = deepcopy(session.scalar(select(WarrantQuoteObservationModel)).payload)
        samples = len(list(session.scalars(select(WarrantQuoteSampleModel))))
    result = await reader.read_saved(c.request)
    assert result is not None
    assert result.cache_status is CacheStatus.HIT
    assert result.correlation_id == c.request.correlation_id
    assert result.retrieved_at == c.result.retrieved_at
    assert result.data.observed_at == c.result.data.observed_at
    assert result.data.assessed_at == checked_at
    assert result.data.retained is False and result.data.refresh_error is None
    resolved = await build_warrant_quote_resolver(
        container_for(c), stored_only=True
    ).resolve_selected(PROVIDER.value, c.request)
    assert resolved.result.data.reference_price == c.result.data.reference_price
    c.provider.get_warrant_listing_quote.assert_not_awaited()
    with Session(c.database.engine) as session:
        assert session.scalar(select(WarrantQuoteObservationModel)).payload == saved
        assert len(list(session.scalars(select(WarrantQuoteSampleModel)))) == samples


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["missing", "identity", "currency", "future", "invalid_payload"])
async def test_saved_read_fails_closed_for_missing_or_invalid_evidence(context, change):
    c = context
    reader = RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER)
    if change != "missing":
        await reader.get_warrant_listing_quote(c.request)
        with Session(c.database.engine) as session:
            row = session.scalar(select(WarrantQuoteObservationModel))
            payload = deepcopy(row.payload)
            if change == "identity":
                session.get(WarrantProviderMappingModel, c.mapping).version += 1
            elif change == "currency":
                payload["data"]["currency"] = "USD"
            elif change == "future":
                payload["retrieved_at"] = (datetime.now(UTC) + timedelta(days=1)).isoformat()
                payload["data"]["assessed_at"] = payload["retrieved_at"]
            else:
                payload["data"]["observed_at"] = "unverified"
            row.payload = payload
            session.commit()
    c.provider.get_warrant_listing_quote.reset_mock()
    assert await reader.read_saved(c.request) is None
    c.provider.get_warrant_listing_quote.assert_not_awaited()


@pytest.mark.asyncio
async def test_stale_plan_is_rejected_before_provider_acquisition(context):
    c = context
    async with c.database.session_context() as session:
        identity = await read_quote_identity(session, c.request, PROVIDER)
    request = replace(c.request, expected_identity_key=identity.key)
    with Session(c.database.engine) as session:
        session.get(WarrantProviderMappingModel, c.mapping).version += 1
        session.commit()
    reader = RetainedWarrantQuoteProvider(
        c.database, c.provider, PROVIDER, flights=WarrantQuoteFlights()
    )
    assert await reader.read_saved(request) is None
    with pytest.raises(MarketDataMappingError, match="CHANGED_BEFORE_REFRESH"):
        await reader.get_warrant_listing_quote(request)
    c.provider.get_warrant_listing_quote.assert_not_awaited()


@pytest.mark.asyncio
async def test_identity_change_during_shared_refresh_cannot_persist_result(context):
    c = context
    container = container_for(c)
    entered, finish = asyncio.Event(), asyncio.Event()

    async def download(_request):
        entered.set()
        await finish.wait()
        return c.result

    c.provider.get_warrant_listing_quote.side_effect = download
    tasks = [
        asyncio.create_task(
            build_warrant_quote_resolver(container).resolve_selected(PROVIDER.value, c.request)
        )
        for _ in range(2)
    ]
    await entered.wait()
    await wait_for_participants(container.quote_flights, 2)
    with Session(c.database.engine) as session:
        session.get(WarrantProviderMappingModel, c.mapping).version += 1
        session.commit()
    finish.set()
    results = await asyncio.gather(*tasks)
    assert all(result.result is None for result in results)
    assert all(
        result.attempts[0].reason == "WARRANT_QUOTE_IDENTITY_CHANGED_DURING_REFRESH"
        for result in results
    )
    c.provider.get_warrant_listing_quote.assert_awaited_once()
    assert container.quote_flights.status() == ()
    with Session(c.database.engine) as session:
        assert session.scalar(select(WarrantQuoteObservationModel)) is None


@pytest.mark.asyncio
async def test_flight_capacity_is_bounded_and_completed_result_is_not_a_cache(context):
    c = context
    flights = WarrantQuoteFlights(max_active=1)
    entered, finish = asyncio.Event(), asyncio.Event()

    async def operation():
        entered.set()
        await finish.wait()
        return c.result

    active = asyncio.create_task(
        flights.run(
            request=c.request,
            provider=PROVIDER,
            identity_key="first",
            operation=operation,
        )
    )
    await entered.wait()
    unused = AsyncMock(return_value=c.result)
    with pytest.raises(MarketDataUnavailableError, match="REQUEST_CAPACITY_REACHED"):
        await flights.run(
            request=c.request, provider=PROVIDER, identity_key="other", operation=unused
        )
    unused.assert_not_awaited()
    finish.set()
    await active
    await flights.run(request=c.request, provider=PROVIDER, identity_key="first", operation=unused)
    unused.assert_awaited_once()
    assert flights.status() == ()


@pytest.mark.asyncio
async def test_failed_shared_task_is_removed_and_can_retry(context):
    c = context
    flights = WarrantQuoteFlights()
    failure = AsyncMock(side_effect=MarketDataUnavailableError("WARRANT_SYNTHETIC_FAILURE"))
    with pytest.raises(MarketDataUnavailableError, match="WARRANT_SYNTHETIC_FAILURE"):
        await flights.run(
            request=c.request,
            provider=PROVIDER,
            identity_key="route",
            operation=failure,
        )
    assert flights.status() == ()
    success = AsyncMock(return_value=c.result)
    await flights.run(request=c.request, provider=PROVIDER, identity_key="route", operation=success)
    success.assert_awaited_once()


@pytest.mark.asyncio
async def test_owner_stop_joins_work_left_by_a_timed_out_scheduler_request(context):
    c = context
    flights = WarrantQuoteFlights(failure_retry_seconds=300)
    owner = object()
    entered, cancelled = asyncio.Event(), asyncio.Event()

    async def operation():
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()

    async def scheduled_request():
        with flights.owner(owner):
            return await flights.run(
                request=c.request, provider=PROVIDER, identity_key="route", operation=operation
            )

    request = asyncio.create_task(scheduled_request())
    await entered.wait()
    with pytest.raises(TimeoutError):
        await asyncio.wait_for(request, timeout=0.01)
    assert flights.status()[0].participants == 0 and not cancelled.is_set()
    await flights.cancel_owner(owner)
    assert cancelled.is_set() and flights.status() == ()
    assert flights.retry_at(c.request.workspace_id, PROVIDER, "route") is None
    # An explicit subsequent run remains possible with this same owner.
    success = AsyncMock(return_value=c.result)
    with flights.owner(owner):
        await flights.run(
            request=c.request, provider=PROVIDER, identity_key="route", operation=success
        )
    success.assert_awaited_once()
    await flights.close()


@pytest.mark.asyncio
async def test_new_request_waits_for_stopping_owner_transport_cleanup_before_restart(context):
    c = context
    flights = WarrantQuoteFlights()
    owner = object()
    entered, cleaning, cleaned = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def operation():
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cleaning.set()
            await cleaned.wait()
            raise

    async def scheduled_request():
        with flights.owner(owner):
            await flights.run(
                request=c.request, provider=PROVIDER, identity_key="route", operation=operation
            )

    scheduled = asyncio.create_task(scheduled_request())
    await entered.wait()
    stopping = asyncio.create_task(flights.cancel_owner(owner))
    await cleaning.wait()
    success = AsyncMock(return_value=c.result)
    manual = asyncio.create_task(
        flights.run(request=c.request, provider=PROVIDER, identity_key="route", operation=success)
    )
    await asyncio.sleep(0)
    success.assert_not_awaited()
    cleaned.set()
    await stopping
    with pytest.raises(asyncio.CancelledError):
        await scheduled
    assert (await manual).data == c.result.data
    success.assert_awaited_once()
    await flights.close()


@pytest.mark.asyncio
async def test_incompatible_currency_neither_starts_nor_joins_a_confirmed_route(context):
    c = context
    flights = WarrantQuoteFlights(failure_retry_seconds=300)
    pacing = AsyncMock()
    flights.set_pacing(PROVIDER, pacing)
    first = RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER, flights=flights)
    other = RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER, flights=flights)
    incompatible = replace(c.request, expected_currency="USD", correlation_id=uuid4())
    with pytest.raises(MarketDataCurrencyConflictError, match="WARRANT_QUOTE_CURRENCY_MISMATCH"):
        await first.get_warrant_listing_quote(incompatible)
    pacing.assert_not_awaited()
    c.provider.get_warrant_listing_quote.assert_not_awaited()
    assert flights.status() == ()

    entered, finish = asyncio.Event(), asyncio.Event()

    async def operation(_request):
        entered.set()
        await finish.wait()
        return c.result

    c.provider.get_warrant_listing_quote.side_effect = operation
    valid = asyncio.create_task(first.get_warrant_listing_quote(c.request))
    await entered.wait()
    with pytest.raises(MarketDataCurrencyConflictError, match="WARRANT_QUOTE_CURRENCY_MISMATCH"):
        await other.get_warrant_listing_quote(incompatible)
    assert flights.status()[0].participants == 1
    pacing.assert_awaited_once()
    finish.set()
    assert (await valid).data.currency == "EUR"
    assert await other.read_saved(incompatible) is None
    c.provider.get_warrant_listing_quote.assert_awaited_once()
    async with c.database.session_context() as session:
        identity = await read_quote_identity(session, c.request, PROVIDER)
    assert flights.retry_at(c.request.workspace_id, PROVIDER, identity.key) is None
    await flights.close()
