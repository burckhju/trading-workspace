"""Manual API, automatic callers and catalog jobs share real retained quote I/O."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.unit.backend.features.market_data import test_retained_quotes as retained

from app.core.config import Settings
from app.core.di import ApplicationContainer
from app.core.exceptions import register_exception_handlers
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.persistence.models import WarrantQuoteObservationModel
from app.features.market_data.persistence.quote_identity import read_quote_identity
from app.features.market_data.service.quote_acquisition import (
    QuoteAcquisitionResult,
    QuoteAcquisitionRoute,
)
from app.features.market_data.service.quote_suitability import QuotePurpose, assess_display_quote
from app.features.market_data.service.refresh import MarketDataRefreshRuntime
from app.features.market_data.service.refresh_catalog import RefreshInstrument
from app.features.position_monitoring.api.quote_acquisition import router
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductValuationStatus,
)
from app.features.position_monitoring.service.quote_acquisition import (
    PositionQuoteAcquisitionService,
)
from app.features.position_monitoring.service.quote_preflight import PositionQuotePreflight

context = retained.context
PROVIDER = MarketDataProvider.FRANKFURT_QUOTES


async def setup_service(c):
    now = datetime.now(UTC)
    c.result = replace(
        c.result,
        retrieved_at=now,
        data=replace(
            c.result.data,
            bid=Decimal("1.20"),
            ask=Decimal("1.22"),
            reference_price=None,
            reference_price_type=None,
            observed_at=now - timedelta(seconds=5),
            assessed_at=now,
        ),
    )
    c.provider.get_warrant_listing_quote.return_value = c.result
    container = ApplicationContainer(
        settings=Settings(
            _env_file=None,
            environment="test",
            market_data={
                "refresh": {"workspace_id": c.request.workspace_id, "auto_configure": False}
            },
        ),
        database=c.database,
        frankfurt=c.provider,
    )
    refresh = MarketDataRefreshRuntime(container)
    service = PositionQuoteAcquisitionService(container, scheduler=refresh.status)
    async with c.database.session_context() as session:
        identity = await read_quote_identity(session, c.request, PROVIDER)
    assert identity is not None
    trade, position = uuid4(), uuid4()
    route = QuoteAcquisitionRoute(PROVIDER.value, c.request.warrant_listing_id, "EUR", identity.key)
    plan = PositionQuotePreflight(
        c.request.workspace_id,
        trade,
        position,
        c.warrant,
        QuotePurpose.INDICATIVE_DISPLAY,
        (route,),
        (),
        selection_status="SELECTED",
        selection_reason="UNIQUE_VERIFIED_ROUTE",
    )

    async def qualify(_preflight, _route, result, at):
        return assess_display_quote(result, identity=identity, provider=PROVIDER.value, now=at)

    service._preflight = SimpleNamespace(read=AsyncMock(return_value=plan), qualify=qualify)
    service._products = SimpleNamespace(
        for_trade=AsyncMock(
            return_value=ProductPositionValuation(
                trade_id=trade,
                position_id=position,
                status=ProductValuationStatus.AVAILABLE,
                reason="VALID_BID_AVAILABLE",
                monitoring_usable=True,
            )
        )
    )
    app = FastAPI()
    app.include_router(router, prefix="/api/v1/position-monitoring")
    app.state.position_quote_acquisition = service
    register_exception_handlers(app)
    return SimpleNamespace(
        container=container,
        refresh=refresh,
        service=service,
        app=app,
        plan=plan,
        url=f"/api/v1/position-monitoring/trades/{trade}/quote-acquisition",
    )


@pytest.mark.asyncio
async def test_manual_automatic_and_existing_catalog_job_share_one_provider_request(context):
    c = context
    fixture = await setup_service(c)
    started, finish = asyncio.Event(), asyncio.Event()

    async def download(_request):
        started.set()
        await finish.wait()
        return c.result

    c.provider.get_warrant_listing_quote.side_effect = download
    background = asyncio.create_task(
        fixture.refresh._warrant(RefreshInstrument(c.warrant, "Synthetic warrant", retained.ISIN))
    )
    await started.wait()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=fixture.app), base_url="http://test"
    ) as client:
        manual = asyncio.create_task(client.post(fixture.url))
        automatic = asyncio.create_task(fixture.service.acquire(fixture.plan.trade_id))
        async with asyncio.timeout(2):
            while fixture.container.quote_flights.status()[0].participants != 3:
                await asyncio.sleep(0)
        running = await client.get(fixture.url)
        assert running.status_code == 200 and running.json()["status"] == "RUNNING"
        c.provider.get_warrant_listing_quote.assert_awaited_once()
        finish.set()
        manual_result, automatic_result, job = await asyncio.gather(manual, automatic, background)
        assert manual_result.status_code == 200
        assert manual_result.json()["status"] == automatic_result.status == "USABLE"
        assert manual_result.json()["stored_bid_suitable"] is True
        assert manual_result.json()["trade_id"] == str(fixture.plan.trade_id)
        assert job["attempted_route_count"] == 1
        saved = await client.get(fixture.url)
        assert saved.json()["status"] == "USABLE"
        assert saved.json()["from_store"] is True
        assert saved.json()["bid"] == "1.20"
        c.provider.get_warrant_listing_quote.assert_awaited_once()
    with Session(c.database.engine) as session:
        assert len(list(session.scalars(select(WarrantQuoteObservationModel)))) == 1
    await fixture.container.quote_flights.close()


@pytest.mark.asyncio
async def test_passive_get_on_missing_quote_never_fetches(context):
    c = context
    fixture = await setup_service(c)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=fixture.app), base_url="http://test"
    ) as client:
        for _ in range(2):
            response = await client.get(fixture.url)
            assert response.status_code == 200
            assert response.json()["status"] == "UNSUITABLE"
            assert response.json()["stored_bid_suitable"] is False
    c.provider.get_warrant_listing_quote.assert_not_awaited()
    with Session(c.database.engine) as session:
        assert list(session.scalars(select(WarrantQuoteObservationModel))) == []


@pytest.mark.asyncio
async def test_missing_position_is_404_and_unknown_purpose_422(context):
    c = context
    fixture = await setup_service(c)
    fixture.service._preflight.read.return_value = None
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=fixture.app), base_url="http://test"
    ) as client:
        for method in (client.get, client.post):
            assert (await method(fixture.url)).status_code == 404
            assert (
                await method(fixture.url, params={"purpose": "UNQUALIFIED_PRICE"})
            ).status_code == 422
    c.provider.get_warrant_listing_quote.assert_not_awaited()


@pytest.mark.asyncio
async def test_factual_blocker_stops_manual_and_automatic_acquisition(context):
    c = context
    fixture = await setup_service(c)
    fixture.service._preflight.read.return_value = replace(
        fixture.plan, prerequisite_reasons=("RULE_PRICE_BASIS_UNCONFIRMED",)
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=fixture.app), base_url="http://test"
    ) as client:
        response = await client.post(fixture.url)
        assert response.json()["status"] == "BLOCKED"
        assert response.json()["reason"] == "RULE_PRICE_BASIS_UNCONFIRMED"
    value = await fixture.service.products(QuotePurpose.INDICATIVE_DISPLAY).for_trade(
        fixture.plan.trade_id
    )
    assert value.monitoring_usable is False
    assert value.quote_acquisition_usable is False
    assert value.quote_acquisition_reason == "RULE_PRICE_BASIS_UNCONFIRMED"
    assert value.quote_refresh_error is None
    c.provider.get_warrant_listing_quote.assert_not_awaited()


@pytest.mark.asyncio
async def test_exact_failed_scheduled_route_keeps_existing_next_run_time(context):
    c = context
    fixture = await setup_service(c)
    route = fixture.plan.routes[0]
    later = datetime.now(UTC) + timedelta(minutes=4)
    fixture.refresh.jobs["WARRANT_QUOTES:synthetic"] = {
        "job": "WARRANT_QUOTES:synthetic",
        "status": "AVAILABLE",
        "next_run_at": later,
        "source_attempts": [
            {
                "source": route.provider,
                "warrant_listing_id": route.listing_id,
                "identity_key": route.identity_key,
                "identity_verified": True,
                "status": "ERROR",
                "reason": "FRANKFURT_TRANSPORT_TIMEOUT",
            }
        ],
    }
    result = await fixture.service.acquire(fixture.plan.trade_id)
    assert result.status == "PROVIDER_ERROR"
    assert result.reason == "WARRANT_QUOTE_RETRY_PENDING" and result.next_retry_at == later
    assert result.attempted_route_count == 0
    c.provider.get_warrant_listing_quote.assert_not_awaited()
    fixture.refresh.jobs["WARRANT_QUOTES:synthetic"]["source_attempts"][0][
        "identity_key"
    ] = "obsolete"
    result = await fixture.service.acquire(fixture.plan.trade_id)
    assert result.status == "USABLE"
    c.provider.get_warrant_listing_quote.assert_awaited_once()


@pytest.mark.asyncio
async def test_passive_scheduled_closure_takes_precedence_over_runtime_backoff(context):
    fixture = await setup_service(context)
    reason = "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE"
    result = QuoteAcquisitionResult(
        "INDICATIVE_RULE", "UNSUITABLE", reason, datetime.now(UTC), 1, from_store=True
    )
    service = fixture.service
    service._acquisition.inspect = AsyncMock(return_value=result)
    service._retry_at = lambda *_: datetime.now(UTC) + timedelta(hours=1)
    inspected = await service.inspect(fixture.plan.trade_id, purpose=QuotePurpose.INDICATIVE_RULE)
    assert inspected.status == "UNSUITABLE" and inspected.reason == reason
    assert inspected.from_store and not inspected.stored_bid_suitable
    assert inspected.next_retry_at is None
    context.provider.get_warrant_listing_quote.assert_not_awaited()


@pytest.mark.asyncio
async def test_passive_scheduled_backoff_expires_without_a_new_fetch(context):
    c = context
    fixture = await setup_service(c)
    route = fixture.plan.routes[0]
    fixture.refresh.jobs["WARRANT_QUOTES:synthetic"] = {
        "job": "WARRANT_QUOTES:synthetic",
        "status": "ERROR",
        "next_run_at": datetime.now(UTC) + timedelta(minutes=4),
        "source_attempts": [
            {
                "source": route.provider,
                "warrant_listing_id": route.listing_id,
                "identity_key": route.identity_key,
                "identity_verified": True,
                "status": "ERROR",
                "reason": "FRANKFURT_TRANSPORT_TIMEOUT",
            }
        ],
    }
    first = await fixture.service.inspect(fixture.plan.trade_id)
    assert first.reason == "WARRANT_QUOTE_RETRY_PENDING" and first.next_retry_at is not None
    # A previous command's pending status must not outlive the actual deadline.
    pending = await fixture.service.acquire(fixture.plan.trade_id)
    assert pending.reason == "WARRANT_QUOTE_RETRY_PENDING"
    fixture.refresh.jobs["WARRANT_QUOTES:synthetic"]["next_run_at"] = datetime.now(UTC) - timedelta(
        seconds=1
    )
    current = await fixture.service.inspect(fixture.plan.trade_id)
    assert current.status == "UNSUITABLE"
    assert current.reason != "WARRANT_QUOTE_RETRY_PENDING" and current.next_retry_at is None
    c.provider.get_warrant_listing_quote.assert_not_awaited()
