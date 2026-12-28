"""Use the regular refresh job, retained store and scheduler with a controlled timer."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest
from tests.unit.backend.features.market_data import test_retained_quotes as retained
from tests.unit.backend.features.position_monitoring.test_hebeltrader_original_bid import (
    saved_example,
)
from tests.unit.backend.features.position_monitoring.test_quote_acquisition_api import setup_service

from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.service.errors import MarketDataInvalidResponseError
from app.features.market_data.service.refresh_catalog import RefreshInstrument
from app.features.market_data.service.retained_quotes import RetainedWarrantQuoteProvider

context = retained.context


@pytest.mark.asyncio
async def test_catalog_job_preserves_last_success_and_requires_new_original(context):
    c = context
    fixture = await setup_service(c)
    runtime = fixture.refresh
    tick = 0
    runtime.timer = lambda: tick
    instrument = RefreshInstrument(c.warrant, "Synthetic", retained.ISIN, held=True)
    key = f"WARRANT_QUOTES:{instrument.id}"

    async def run():
        return await runtime._job(key, instrument, 300, lambda: runtime._warrant(instrument))

    now = datetime.now(UTC)
    first = replace(
        c.result,
        retrieved_at=now - timedelta(minutes=40),
        data=replace(
            c.result.data,
            observed_at=now - timedelta(minutes=41),
            assessed_at=now - timedelta(minutes=40),
            trading_status="OPEN",
        ),
    )
    provider = c.provider.get_warrant_listing_quote
    provider.return_value = first
    completed = await run()
    assert completed is not None
    completed = runtime.jobs[key]["last_success_at"]
    tick = 300
    provider.side_effect = MarketDataInvalidResponseError("FRANKFURT_BID_INVALID")
    assert await run() is None
    job = runtime.jobs[key]
    assert job["status"] == "MISSING" and job["last_success_at"] == completed
    attempt = job["source_attempts"][0]
    assert attempt["retained"] and attempt["refresh_error"] == "FRANKFURT_BID_INVALID"
    assert attempt["observed_at"] == first.data.observed_at
    for _ in range(2):
        inspected = await fixture.service.inspect(fixture.plan.trade_id)
        assert inspected.reason == "WARRANT_QUOTE_RETRY_PENDING"
        assert inspected.next_retry_at == job["next_run_at"]
        assert not inspected.stored_bid_suitable
    tick = 599
    assert await run() is None and provider.await_count == 2
    tick = 600
    provider.side_effect = None
    provider.return_value = replace(
        first, retrieved_at=now, data=replace(first.data, assessed_at=now)
    )
    assert await run() is None and provider.await_count == 3
    assert runtime.jobs[key]["last_success_at"] == completed
    assert runtime.jobs[key]["source_attempts"][0]["retained"]
    tick = 900
    fresh = replace(c.result, data=replace(c.result.data, trading_status="OPEN"))
    provider.return_value = fresh
    assert await run() is not None and provider.await_count == 4
    observed = await fixture.service.inspect(fixture.plan.trade_id)
    assert observed.stored_bid_suitable and observed.observed_at == fresh.data.observed_at
    assert observed.retrieved_at == fresh.retrieved_at and observed.next_retry_at is None
    await fixture.container.quote_flights.close()


@pytest.mark.asyncio
async def test_skipped_attempt_does_not_replace_failure_in_diagnostics(context):
    fixture = await setup_service(context)
    provider = context.provider.get_warrant_listing_quote
    provider.side_effect = MarketDataInvalidResponseError("FRANKFURT_BID_INVALID")
    command = fixture.service
    result = await command.acquire(fixture.plan.trade_id)
    assert result.reason == "FRANKFURT_BID_INVALID"
    until = datetime.now(UTC) + timedelta(minutes=5)
    command._retry_at = lambda *_: until
    command._acquisition._retry_at = command._retry_at
    for _ in range(2):
        pending = await command.acquire(fixture.plan.trade_id)
        assert pending.attempted_route_count == 0
        inspected = await command.inspect(fixture.plan.trade_id)
        assert inspected.reason == "WARRANT_QUOTE_RETRY_PENDING"
        assert inspected.next_retry_at == until
        assert [a.reasons for a in inspected.attempts if a.phase == "FETCH"] == [
            ("FRANKFURT_BID_INVALID",)
        ]
    route = fixture.plan.routes[0]
    command._preflight.read.return_value = replace(
        fixture.plan, routes=(replace(route, identity_key="different"),)
    )
    changed = await command.inspect(fixture.plan.trade_id)
    assert not any(a.phase == "FETCH" for a in changed.attempts)
    provider.assert_awaited_once()
    await fixture.container.quote_flights.close()


@pytest.mark.asyncio
async def test_newer_shared_snapshot_does_not_replace_newer_bid_side(context):
    c = context
    now = datetime.now(UTC)

    def evidence(age, stamp):
        saved = saved_example(now=now, bid_age=timedelta(seconds=age))
        proof = replace(saved.quote.original_evidence, isin=retained.ISIN)
        return replace(
            c.result,
            retrieved_at=now,
            data=replace(
                saved.quote,
                warrant_listing_id=c.request.warrant_listing_id,
                provider_symbol=retained.ISIN,
                isin=retained.ISIN,
                provider_exchange_code="XSC",
                original_evidence=proof,
                observed_at=stamp,
            ),
        )

    original = evidence(15, now - timedelta(seconds=45))
    older = evidence(16, now - timedelta(seconds=5))
    c.provider.get_warrant_listing_quote = AsyncMock(side_effect=[original, older])
    reader = RetainedWarrantQuoteProvider(
        c.database, c.provider, MarketDataProvider.FRANKFURT_QUOTES
    )
    await reader.get_warrant_listing_quote(c.request)
    retained_result = await reader.get_warrant_listing_quote(c.request)
    assert retained_result.data.refresh_error == "WARRANT_QUOTE_OLDER_THAN_LAST_SUCCESS"
    assert retained_result.data.bid == Decimal("1")
    assert retained_result.data.original_evidence.bid == original.data.original_evidence.bid
