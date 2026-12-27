"""Synthetic acceptance of purpose-driven stored-first quote acquisition."""

import asyncio
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from app.features.market_data.domain.enums import (
    CacheStatus,
    MarketDataCapability,
    MarketDataProvider,
    QualityStatus,
)
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.service.quote_acquisition import (
    QuoteAcquisitionRoute,
    TargetedQuoteAcquisition,
)
from app.features.market_data.service.types import MarketDataResult
from app.features.position_monitoring.service.quote_sources import (
    MultiSourceWarrantQuoteResolution,
    QuoteSourceAttempt,
    QuoteSourceAttemptStatus,
)

NOW = datetime(2026, 12, 11, 12, tzinfo=UTC)
WORKSPACE = uuid4()
FIRST = QuoteAcquisitionRoute("GETTEX_DELAYED", uuid4(), "EUR", "identity-one")
SECOND = QuoteAcquisitionRoute("BOERSE_STUTTGART_DELAYED", uuid4(), "EUR", "identity-two")
THIRD = QuoteAcquisitionRoute("FRANKFURT_QUOTES", uuid4(), "EUR", "identity-three")


def quote(route=FIRST, *, age=10, bid=Decimal("1.20")):
    return MarketDataResult(
        data=WarrantQuoteSnapshot(
            warrant_listing_id=route.listing_id,
            bid=bid,
            ask=Decimal("1.22"),
            currency=route.currency,
            provider_symbol="DE000TEST001",
            provider_exchange_code="MUND",
            observed_at=NOW - timedelta(seconds=age),
        ),
        provider=MarketDataProvider(route.provider),
        capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
        correlation_id=uuid4(),
        retrieved_at=NOW,
        cache_status=CacheStatus.MISS,
        quality_status=QualityStatus.VALID,
        warnings=(),
        retry_count=0,
        provider_call_cost=0,
    )


class Resolver:
    def __init__(self, values=None):
        self.values = values or {}
        self.calls = []

    async def resolve_selected(self, provider, request):
        self.calls.append((provider, request))
        value = self.values.get(provider)
        if isinstance(value, asyncio.Event):
            await value.wait()
            value = None
        if isinstance(value, str):
            return MultiSourceWarrantQuoteResolution(
                None,
                None,
                (QuoteSourceAttempt(provider, QuoteSourceAttemptStatus.ERROR, value, True),),
            )
        return MultiSourceWarrantQuoteResolution(value, provider if value else None, ())


@dataclass(frozen=True)
class Assessment:
    eligible: bool
    reasons: tuple[str, ...]
    observed_at: datetime | None
    retrieved_at: datetime | None
    time_basis: str = "SHARED_QUOTE_TIME"
    bid: Decimal | None = None
    currency: str | None = None
    reference_price: Decimal | None = None
    reference_price_type: str | None = None


async def qualify(route, result, now):
    value = result.data
    eligible = (
        value is not None
        and value.bid is not None
        and value.warrant_listing_id == route.listing_id
        and value.currency == route.currency
        and value.observed_at is not None
        and 0 <= (now - value.observed_at).total_seconds() <= 1800
    )
    return Assessment(
        eligible,
        () if eligible else ("BID_UNSUITABLE_OR_TOO_OLD",),
        value.observed_at if value else None,
        result.retrieved_at,
        bid=value.bid if value else None,
        currency=value.currency if value else None,
    )


def command(stored, active, **kwargs):
    return TargetedQuoteAcquisition(stored=stored, active=active, clock=lambda: NOW, **kwargs)


def arguments(routes=(FIRST, SECOND)):
    return dict(
        workspace_id=WORKSPACE, purpose="INDICATIVE_ENTRY_V2", routes=routes, qualify=qualify
    )


@pytest.mark.asyncio
async def test_suitable_stored_quote_needs_no_provider_request():
    stored, active = Resolver({FIRST.provider: quote()}), Resolver()
    result = await command(stored, active).acquire(**arguments())
    assert result.status == "USABLE"
    assert result.from_store and result.stored_bid_suitable
    assert result.selected_source == FIRST.provider
    assert result.observed_at == NOW - timedelta(seconds=10)
    assert result.retrieved_at == NOW
    assert active.calls == []
    assert result.attempted_route_count == 0


@pytest.mark.asyncio
async def test_suitable_stored_alternative_prevents_any_network_request():
    stored = Resolver({FIRST.provider: quote(age=2000), SECOND.provider: quote(SECOND)})
    active = Resolver()
    result = await command(stored, active).acquire(**arguments())
    assert result.status == "USABLE" and result.selected_source == SECOND.provider
    assert active.calls == []


@pytest.mark.asyncio
@pytest.mark.parametrize("first", [quote(age=2000), "GETTEX_UNREACHABLE"])
async def test_stale_or_unreachable_first_route_tries_second_and_stops(first):
    stored = Resolver()
    active = Resolver(
        {FIRST.provider: first, SECOND.provider: quote(SECOND), THIRD.provider: quote(THIRD)}
    )
    result = await command(stored, active).acquire(**arguments((FIRST, SECOND, THIRD)))
    assert result.status == "USABLE" and result.selected_source == SECOND.provider
    assert not result.from_store
    assert [source for source, _ in active.calls] == [FIRST.provider, SECOND.provider]
    assert result.attempted_route_count == 2
    assert [attempt.phase for attempt in result.attempts] == ["STORED"] * 3 + ["FETCH"] * 2


@pytest.mark.asyncio
async def test_all_routes_unsuitable_returns_no_qualified_quote():
    active = Resolver({FIRST.provider: quote(age=2000), SECOND.provider: quote(SECOND, bid=None)})
    result = await command(Resolver(), active).acquire(**arguments())
    assert result.status == "UNSUITABLE"
    assert not result.stored_bid_suitable
    assert result.selected_source is None and result.bid is None
    assert len(active.calls) == 2
    assert not result.execution_usable


@pytest.mark.asyncio
async def test_no_route_and_missing_prerequisite_never_call_providers():
    stored, active = Resolver(), Resolver()
    service = command(stored, active)
    missing = await service.acquire(**arguments(()))
    blocked = await service.acquire(
        **arguments(), prerequisite_reasons=("RULE_PRICE_BASIS_UNCONFIRMED",)
    )
    assert missing.status == "NO_CONFIRMED_ROUTE"
    assert blocked.status == "BLOCKED" and blocked.reason == "RULE_PRICE_BASIS_UNCONFIRMED"
    assert stored.calls == active.calls == []


@pytest.mark.asyncio
async def test_pure_inspection_never_fetches_when_stored_quote_is_stale():
    stored, active = Resolver({FIRST.provider: quote(age=4000)}), Resolver()
    result = await command(stored, active).inspect(**arguments())
    assert result.status == "UNSUITABLE"
    assert active.calls == []


@pytest.mark.asyncio
async def test_fixed_source_plan_cannot_escape_to_other_available_provider():
    active = Resolver({FIRST.provider: "GETTEX_UNREACHABLE", SECOND.provider: quote(SECOND)})
    result = await command(Resolver(), active).acquire(**arguments((FIRST,)))
    assert result.status == "PROVIDER_ERROR"
    assert [source for source, _ in active.calls] == [FIRST.provider]
    assert not result.stored_bid_suitable


@pytest.mark.asyncio
async def test_route_budget_stops_even_when_untried_route_would_succeed():
    active = Resolver({THIRD.provider: quote(THIRD)})
    result = await command(Resolver(), active, max_routes=2).acquire(
        **arguments((FIRST, SECOND, THIRD))
    )
    assert result.budget_exhausted
    assert result.reason == "QUOTE_ACQUISITION_BUDGET_EXHAUSTED"
    assert [source for source, _ in active.calls] == [FIRST.provider, SECOND.provider]


@pytest.mark.asyncio
async def test_slow_first_route_leaves_time_for_another_allowed_route():
    active = Resolver({FIRST.provider: asyncio.Event(), SECOND.provider: quote(SECOND)})
    result = await command(Resolver(), active, route_seconds=0.01, total_seconds=0.2).acquire(
        **arguments()
    )
    assert result.status == "USABLE" and result.selected_source == SECOND.provider
    assert result.attempts[-2].status == "RUNNING"


@pytest.mark.asyncio
async def test_total_budget_and_current_request_identity_are_preserved():
    active = Resolver({FIRST.provider: asyncio.Event(), SECOND.provider: quote(SECOND)})
    result = await command(Resolver(), active, route_seconds=0.1, total_seconds=0.01).acquire(
        **arguments()
    )
    assert result.budget_exhausted and result.status == "RUNNING"
    assert len(active.calls) == 1
    _, request = active.calls[0]
    assert request.expected_identity_key == FIRST.identity_key
    assert request.expected_currency == FIRST.currency


@pytest.mark.asyncio
async def test_stored_read_is_bounded_by_the_same_deadline():
    stored, active = Resolver({FIRST.provider: asyncio.Event()}), Resolver()
    result = await command(stored, active, total_seconds=0.01).acquire(**arguments())
    assert result.budget_exhausted
    assert result.reason == "QUOTE_ACQUISITION_BUDGET_EXHAUSTED"
    assert result.status == "UNSUITABLE"
    assert active.calls == []


@pytest.mark.asyncio
async def test_same_stored_quote_can_pass_display_and_fail_stricter_purpose():
    stored, active = Resolver({FIRST.provider: quote(age=2000)}), Resolver()
    service = command(stored, active)

    async def display(route, result, now):
        assessed = await qualify(route, result, now)
        return replace(assessed, eligible=True, reasons=())

    display_args = {**arguments((FIRST,)), "purpose": "INDICATIVE_DISPLAY", "qualify": display}
    assert (await service.inspect(**display_args)).status == "USABLE"
    assert (await service.inspect(**arguments((FIRST,)))).status == "UNSUITABLE"
    assert active.calls == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reason,expected_fetch",
    [("WARRANT_QUOTE_STALE", False), ("PRODUCT_REVIEW_UNIT_UNPROVEN", True)],
)
async def test_closed_day_pause_requires_purpose_preflight_to_find_only_age_problem(
    reason, expected_fetch
):
    now = datetime(2026, 12, 27, 9, tzinfo=UTC)
    observed = datetime(2026, 12, 23, 20, 45, tzinfo=UTC)
    old = quote()
    old = replace(
        old,
        retrieved_at=observed + timedelta(minutes=15),
        data=replace(
            old.data,
            observed_at=observed,
            trading_status="UNKNOWN",
            venue_mic="MUND",
            max_quote_age_seconds=3600,
        ),
    )
    stored, active = Resolver({FIRST.provider: old}), Resolver()

    async def assess(route, result, at):
        return Assessment(
            False,
            (reason,),
            observed,
            result.retrieved_at,
            bid=old.data.bid,
            currency="EUR",
        )

    result = await TargetedQuoteAcquisition(
        stored=stored, active=active, clock=lambda: now
    ).acquire(
        workspace_id=WORKSPACE,
        purpose="INDICATIVE_RULE",
        routes=(FIRST,),
        qualify=assess,
    )
    assert bool(active.calls) is expected_fetch
    assert result.status != "USABLE" and not result.execution_usable
    assert not result.stored_bid_suitable
    if not expected_fetch:
        assert result.reason == "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE"
        assert result.attempts[0].observed_at == observed and result.from_store
