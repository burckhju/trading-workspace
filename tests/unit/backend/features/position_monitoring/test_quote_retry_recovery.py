"""Use the regular refresh job, retained store and scheduler with a controlled timer."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from tests.unit.backend.features.market_data import test_retained_quotes as retained
from tests.unit.backend.features.position_monitoring.test_hebeltrader_original_bid import (
    saved_example,
)
from tests.unit.backend.features.position_monitoring.test_quote_acquisition_api import setup_service

from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.persistence.quote_identity import read_quote_identity
from app.features.market_data.service.errors import MarketDataInvalidResponseError
from app.features.market_data.service.quote_suitability import (
    QuotePurpose,
    assess_indicative_rule_quote,
)
from app.features.market_data.service.refresh_catalog import RefreshInstrument
from app.features.market_data.service.retained_quotes import RetainedWarrantQuoteProvider
from app.features.position_monitoring.domain.models import MonitoringRule, MonitoringRuleType
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductValuationStatus,
)
from app.features.position_monitoring.service.rule_prices import rule_price
from app.features.position_monitoring.service.subjects import MonitoringSubject
from app.features.trade_position.domain.price_binding import PriceBasis, PriceBinding

context = retained.context


@pytest.mark.asyncio
async def test_catalog_job_preserves_last_success_and_requires_new_original(context):
    c = context
    fixture = await setup_service(c)
    runtime = fixture.refresh
    # The catalog refresh and the downstream consumer must agree on the
    # actual stored original. Display eligibility alone cannot prove this.
    purpose = QuotePurpose.INDICATIVE_RULE
    fixture.plan = replace(fixture.plan, purpose=purpose)
    fixture.service._preflight.read.return_value = fixture.plan
    provider_id = MarketDataProvider.FRANKFURT_QUOTES
    async with c.database.session_context() as session:
        identity = await read_quote_identity(session, c.request, provider_id)
    assert identity is not None

    async def qualify(_preflight, _route, result, at):
        return assess_indicative_rule_quote(
            result, identity=identity, provider=provider_id.value, now=at, max_age_seconds=1200
        )

    fixture.service._preflight.qualify = qualify
    rule = MonitoringRule(
        "CURRENT_TARGET",
        MonitoringRuleType.TARGET_REACHED,
        Decimal("1.20"),
        PriceBinding(PriceBasis.WARRANT, c.warrant, "EUR"),
    )
    subject = MonitoringSubject(
        c.request.workspace_id,
        fixture.plan.position_id,
        fixture.plan.trade_id,
        None,
        None,
        "Synthetic",
        (rule,),
        warrant_id=c.warrant,
        warrant_isin=retained.ISIN,
    )

    async def consume(snapshot):
        # The valuation is a fixture. The command still re-reads the live
        # retained store and matches position, listing, currency, BID and clocks.
        fixture.service._products.for_trade.return_value = ProductPositionValuation(
            trade_id=subject.trade_id,
            position_id=subject.position_id,
            status=ProductValuationStatus.AVAILABLE,
            reason="WARRANT_BID_AVAILABLE",
            selected_source=provider_id.value,
            quote_provider=provider_id,
            provider_identity=retained.ISIN,
            isin=retained.ISIN,
            currency="EUR",
            quote_listing_id=c.request.warrant_listing_id,
            monitoring_usable=True,
            trading_status=snapshot.data.trading_status,
            bid=snapshot.data.bid,
            reference_price=snapshot.data.bid,
            reference_price_type="BID",
            quote_observed_at=snapshot.data.observed_at,
            quote_retrieved_at=snapshot.retrieved_at,
            max_quote_age_seconds=1200,
            position_basis=SimpleNamespace(
                position=SimpleNamespace(
                    id=subject.position_id, trade_id=subject.trade_id, product_id=c.warrant
                )
            ),
        )
        return await rule_price(
            subject=subject,
            rule=rule,
            market_data=None,
            products=fixture.service.products(purpose),
            now=datetime.now(UTC),
            max_age_days=4,
        )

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
        inspected = await fixture.service.inspect(fixture.plan.trade_id, purpose=purpose)
        assert inspected.reason == "WARRANT_QUOTE_RETRY_PENDING"
        assert inspected.next_retry_at == job["next_run_at"]
        assert not inspected.stored_bid_suitable
    # Even a valuation still showing the original BID must not be used while
    # the scheduler has a pending retry. No consumer may force a request.
    gap = await consume(first)
    assert gap.observation is None and gap.status == "MISSING"
    assert provider.await_count == 2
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
    assert (await consume(first)).observation is None
    assert provider.await_count == 3
    tick = 900
    fresh = replace(c.result, data=replace(c.result.data, trading_status="OPEN"))
    provider.return_value = fresh
    assert await run() is not None and provider.await_count == 4
    observed = await fixture.service.inspect(fixture.plan.trade_id, purpose=purpose)
    assert observed.stored_bid_suitable and observed.observed_at == fresh.data.observed_at
    assert observed.retrieved_at == fresh.retrieved_at and observed.next_retry_at is None
    assert (await consume(first)).observation is None
    restored = await consume(fresh)
    assert restored.status == "AVAILABLE" and restored.reason == "WARRANT_BID_CHECKED"
    assert restored.observation is not None and restored.observation.value == rule.threshold
    assert restored.observation.observed_at == fresh.data.observed_at
    assert provider.await_count == 4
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
