"""Missing feed windows must retain verified history and disclose failed refreshes."""

import gzip
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.unit.backend.features.market_data import (
    test_retained_quotes as retained_fixtures,
)
from tests.unit.backend.features.position_monitoring import (
    test_product_valuation as pv_test,
)

from app.core.config.gettex import GettexDelayedSettings
from app.features.market.persistence.models import TradingVenueModel
from app.features.market_data.domain.enums import MappingStatus, MarketDataProvider
from app.features.market_data.persistence.models import (
    WarrantProviderMappingModel,
    WarrantQuoteObservationModel,
)
from app.features.market_data.service.errors import (
    MarketDataAuthorizationError,
    MarketDataNotFoundError,
    MarketDataUnavailableError,
)
from app.features.market_data.service.retained_quotes import RetainedWarrantQuoteProvider
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuationService,
    ProductValuationStatus,
)
from app.features.position_monitoring.service.quote_sources import (
    MultiSourceWarrantQuoteResolver,
    NamedWarrantQuoteSource,
    QuoteSourceAttemptStatus,
)
from app.providers.gettex_delayed import adapter as gettex_module
from app.providers.gettex_delayed.adapter import GettexDelayedWarrantQuoteAdapter

context = retained_fixtures.context

PROVIDER = MarketDataProvider.GETTEX_DELAYED
ERROR = "GETTEX_DELAYED_RECENT_FILE_NOT_AVAILABLE"
FRIDAY = datetime(2026, 9, 25, 19, 14, tzinfo=UTC)
MONDAY = datetime(2026, 9, 28, 19, 15, tzinfo=UTC)
SUNDAY = datetime(2026, 9, 27, 19, 15, tzinfo=UTC)


@pytest.fixture
def gettex_context(context):
    c = context
    with Session(c.database.engine) as session:
        mapping = session.get(WarrantProviderMappingModel, c.mapping)
        mapping.provider = PROVIDER
        mapping.provider_exchange_code = "MUND"
        session.get(TradingVenueModel, c.venue).mic = "MUND"
        session.commit()
    c.result = replace(
        c.result,
        provider=PROVIDER,
        retrieved_at=FRIDAY + timedelta(minutes=4),
        data=replace(
            c.result.data,
            bid=Decimal("0.030"),
            ask=Decimal("0.140"),
            reference_price=None,
            reference_price_type=None,
            observed_at=FRIDAY,
            assessed_at=FRIDAY + timedelta(minutes=4),
            provider_exchange_code="MUND",
            venue_mic="MUND",
            source_mode="OFFICIAL_DELAYED_PRETRADE",
            trading_status="UNKNOWN",
            max_quote_age_seconds=3600,
            feed_delay_seconds=900,
        ),
    )
    c.provider.get_warrant_listing_quote.return_value = c.result
    c.request = replace(c.request, as_of=MONDAY)
    return c


def missing_files_adapter(c, client, monkeypatch):
    adapter = GettexDelayedWarrantQuoteAdapter(
        database=c.database,
        settings=GettexDelayedSettings(
            enabled=True, private_use_confirmed=True, fallback_windows=3
        ),
        client=client,
    )
    monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={c.result.data.isin}))
    return adapter


@pytest.mark.asyncio
async def test_missing_files_are_unavailable_not_a_missing_mapping(gettex_context, monkeypatch):
    c = gettex_context
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = missing_files_adapter(c, client, monkeypatch)
        for _ in range(2):
            with pytest.raises(MarketDataUnavailableError, match=ERROR) as caught:
                await adapter.get_warrant_listing_quote(c.request)
            assert caught.value.retryable is True
            assert caught.value.provider is PROVIDER
    assert len(requests) == 3  # Failed windows keep their existing retry budget.


@pytest.mark.asyncio
async def test_selected_gettex_retains_history_across_restart_and_reports_error(
    gettex_context, monkeypatch
):
    c = gettex_context
    await RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER).get_warrant_listing_quote(
        c.request
    )
    c.database.engine.dispose()
    fallback = AsyncMock()
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(404))
    ) as client:
        adapter = missing_files_adapter(c, client, monkeypatch)
        retained = RetainedWarrantQuoteProvider(c.database, adapter, PROVIDER)
        resolver = MultiSourceWarrantQuoteResolver(
            (
                NamedWarrantQuoteSource(PROVIDER.value, retained, delayed=True),
                NamedWarrantQuoteSource("FRANKFURT_QUOTES", fallback),
            )
        )
        resolved = await resolver.resolve_selected(PROVIDER.value, c.request)
        trade, position, _, listing = pv_test._context(external=True)
        trade.workspace_id = c.request.workspace_id
        listing.id = c.request.warrant_listing_id
        selection = SimpleNamespace(
            selection_status="SELECTED",
            selection_reason="UNIQUE_VERIFIED_ROUTE",
            policy_version="POSITION_QUOTE_SOURCE_POLICY_V1",
            warrant_listing_id=listing.id,
            warrant_provider_mapping_id=c.mapping,
            provider=PROVIDER.value,
            identity_key="verified-gettex",
            mapping_version=1,
        )
        monkeypatch.setattr(
            pv_test.valuation_module,
            "read_quote_identity",
            AsyncMock(return_value=SimpleNamespace(key="verified-gettex")),
        )

        class MondayClock(datetime):
            @classmethod
            def now(cls, tz=None):
                return MONDAY.astimezone(tz) if tz else MONDAY.replace(tzinfo=None)

        monkeypatch.setattr(pv_test.valuation_module, "datetime", MondayClock)
        value = await ProductPositionValuationService(
            database=pv_test._Database(
                pv_test._Session(
                    trade=trade,
                    position=position,
                    scalars=[selection, listing, SimpleNamespace(id=c.mapping)],
                )
            ),
            quote_resolver=resolver,
        ).for_trade(trade.id)
        assert value.source_selection_status == "SELECTED"
        assert value.selected_source == PROVIDER.value
        assert value.status is ProductValuationStatus.INDICATIVE
        assert value.reason == "LAST_SUCCESSFUL_QUOTE_REFRESH_FAILED"
        assert value.bid == Decimal("0.030")
        assert value.quote_retained is True and value.quote_refresh_error == ERROR
        assert value.quote_observed_at == FRIDAY
        assert value.quote_retrieved_at == c.result.retrieved_at
        assert value.quote_age_limit_exceeded is True
        assert value.market_value is None and value.valuation_usable is False
        assert value.execution_usable is False
        assert value.analysis_market_value == Decimal("0.030") * position.open_quantity
    assert resolved.result is not None
    assert resolved.selected_source == PROVIDER.value
    quote = resolved.result.data
    assert quote.bid == Decimal("0.030") and quote.ask == Decimal("0.140")
    assert quote.observed_at == FRIDAY
    assert resolved.result.retrieved_at == c.result.retrieved_at
    assert quote.retained is True and quote.refresh_error == ERROR
    assert (quote.assessed_at - quote.observed_at).total_seconds() > 3600
    assert quote.trading_status == "UNKNOWN"
    assert len(resolved.attempts) == 1
    assert resolved.attempts[0].reason == "LAST_SUCCESSFUL_QUOTE_REFRESH_FAILED"
    assert resolved.attempts[0].refresh_error == ERROR
    fallback.get_warrant_listing_quote.assert_not_awaited()
    with Session(c.database.engine) as session:
        payload = session.scalar(select(WarrantQuoteObservationModel)).payload
        assert payload["data"]["refresh_error"] is None
        assert payload["data"]["retained"] is False
    # A changed number and a Monday receipt cannot prove a new Friday BID.
    recovered = RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER)
    same_time = replace(
        c.result,
        retrieved_at=MONDAY,
        data=replace(c.result.data, bid=Decimal("0.040"), assessed_at=MONDAY),
    )
    c.provider.get_warrant_listing_quote.return_value = same_time
    still_old = await recovered.get_warrant_listing_quote(c.request)
    assert still_old.data.bid == Decimal("0.030")
    assert still_old.data.observed_at == FRIDAY and still_old.data.retained
    assert still_old.data.refresh_error == ERROR

    # A distinct original in the delayed feed replaces the retained valuation.
    # This alone does not establish an OPEN trading status.
    observed = MONDAY - timedelta(seconds=same_time.data.feed_delay_seconds)
    c.provider.get_warrant_listing_quote.return_value = replace(
        same_time, data=replace(same_time.data, observed_at=observed)
    )
    latest = await recovered.get_warrant_listing_quote(c.request)
    assert latest.data.observed_at == observed and latest.data.trading_status == "UNKNOWN"
    assert latest.data.bid == Decimal("0.040")
    assert latest.data.refresh_error is None and latest.data.retained is False


@pytest.mark.asyncio
async def test_missing_files_without_history_remain_visible(gettex_context, monkeypatch):
    c = gettex_context
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(404))
    ) as client:
        adapter = missing_files_adapter(c, client, monkeypatch)
        resolver = MultiSourceWarrantQuoteResolver(
            (
                NamedWarrantQuoteSource(
                    PROVIDER.value, RetainedWarrantQuoteProvider(c.database, adapter, PROVIDER)
                ),
            )
        )
        result = await resolver.resolve_selected(PROVIDER.value, c.request)
    assert result.result is None
    assert len(result.attempts) == 1
    assert result.attempts[0].reason == ERROR
    with Session(c.database.engine) as session:
        assert session.scalar(select(WarrantQuoteObservationModel)) is None


@pytest.mark.asyncio
async def test_disabled_mapping_never_reuses_gettex_history(gettex_context):
    c = gettex_context
    retained = RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER)
    await retained.get_warrant_listing_quote(c.request)
    c.provider.get_warrant_listing_quote.reset_mock()
    with Session(c.database.engine) as session:
        session.get(WarrantProviderMappingModel, c.mapping).status = MappingStatus.DISABLED
        session.commit()
    resolved = await MultiSourceWarrantQuoteResolver(
        (NamedWarrantQuoteSource(PROVIDER.value, retained),)
    ).resolve_selected(PROVIDER.value, c.request)
    assert resolved.result is None
    assert resolved.attempts[0].reason == "WARRANT_ACTIVE_QUOTE_IDENTITY_NOT_FOUND"
    c.provider.get_warrant_listing_quote.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("selected", [False, True])
async def test_not_found_is_disclosed_for_selected_route_only(gettex_context, selected):
    c = gettex_context
    c.provider.get_warrant_listing_quote.side_effect = MarketDataNotFoundError(
        "https://example.invalid/?token=SECRET"
    )
    resolver = MultiSourceWarrantQuoteResolver(
        (NamedWarrantQuoteSource(PROVIDER.value, c.provider),)
    )
    resolved = (
        await resolver.resolve_selected(PROVIDER.value, c.request)
        if selected
        else await resolver.resolve(c.request)
    )
    assert resolved.result is None
    if selected:
        assert resolved.attempts[0].reason == "MarketDataNotFoundError"
        assert resolved.attempts[0].status is QuoteSourceAttemptStatus.MISSING
    else:
        assert resolved.attempts == ()


@pytest.mark.asyncio
async def test_invalid_product_keeps_original_history_and_explicit_row_error(
    gettex_context: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    c = gettex_context
    await RetainedWarrantQuoteProvider(c.database, c.provider, PROVIDER).get_warrant_listing_quote(
        c.request
    )
    content = (
        f"{c.result.data.isin},19:10:00.000001,EUR,0.04,100,0,100\n"
        "DE000UN37224,19:10:01.000001,EUR,1.23,100,1.24,100\n"
    ).encode()
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, content=gzip.compress(content))
        )
    ) as client:
        adapter = missing_files_adapter(c, client, monkeypatch)
        monkeypatch.setattr(
            adapter, "_tracked_isins", AsyncMock(return_value={c.result.data.isin, "DE000UN37224"})
        )
        result = await RetainedWarrantQuoteProvider(
            c.database, adapter, PROVIDER
        ).get_warrant_listing_quote(c.request)
    assert result.data is not None
    assert result.data.retained is True
    assert result.data.refresh_error == "GETTEX_ROW_ASK_NOT_POSITIVE"
    assert result.data.bid == Decimal("0.030")
    assert result.data.observed_at == FRIDAY
    assert result.retrieved_at == c.result.retrieved_at
    with Session(c.database.engine) as session:
        payload = session.scalar(select(WarrantQuoteObservationModel)).payload
        assert payload["data"]["refresh_error"] is None
        assert payload["data"]["retained"] is False
        assert payload["retrieved_at"] == c.result.retrieved_at.isoformat().replace("+00:00", "Z")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        ("rate_limit", "GETTEX_DELAYED_RATE_LIMITED"),
        ("invalid_length", "GETTEX_DELAYED_CONTENT_LENGTH_INVALID"),
        ("unavailable", "GETTEX_DELAYED_UPSTREAM_UNAVAILABLE"),
        ("timeout", "GETTEX_DELAYED_TIMEOUT"),
        ("invalid_gzip", "GETTEX_GZIP_INVALID"),
        ("forbidden", "GETTEX_DELAYED_ACCESS_FORBIDDEN"),
    ],
)
@pytest.mark.parametrize("has_history", [False, True])
async def test_selected_gettex_transport_failure_preserves_evidence_without_fallback(
    gettex_context: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
    reason: str,
    has_history: bool,
) -> None:
    c = gettex_context
    if has_history:
        await RetainedWarrantQuoteProvider(
            c.database, c.provider, PROVIDER
        ).get_warrant_listing_quote(c.request)
    with Session(c.database.engine) as session:
        before = session.scalar(select(WarrantQuoteObservationModel))
        original_payload = before.payload if before is not None else None

    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if failure == "rate_limit":
            return httpx.Response(429, headers={"Retry-After": "120"})
        if failure == "invalid_length":
            return httpx.Response(200, headers={"Content-Length": "invalid"}, content=b"x")
        if failure == "unavailable":
            return httpx.Response(503)
        if failure == "timeout":
            raise httpx.ReadTimeout("private upstream transport detail", request=request)
        if failure == "forbidden":
            return httpx.Response(403)
        return httpx.Response(200, content=gzip.compress(b"synthetic data\n")[:-4])

    fallback = AsyncMock()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = missing_files_adapter(c, client, monkeypatch)
        resolver = MultiSourceWarrantQuoteResolver(
            (
                NamedWarrantQuoteSource(
                    PROVIDER.value,
                    RetainedWarrantQuoteProvider(c.database, adapter, PROVIDER),
                    delayed=True,
                ),
                NamedWarrantQuoteSource("FRANKFURT_QUOTES", fallback),
            )
        )
        resolved = await resolver.resolve_selected(PROVIDER.value, c.request)

    assert len(calls) == 1  # Failure is not permission to try an older feed window.
    assert len(resolved.attempts) == 1
    attempt = resolved.attempts[0]
    if has_history:
        assert resolved.result is not None and resolved.result.data is not None
        quote = resolved.result.data
        assert resolved.selected_source == PROVIDER.value
        assert quote.bid == Decimal("0.030") and quote.ask == Decimal("0.140")
        assert quote.observed_at == FRIDAY
        assert resolved.result.retrieved_at == c.result.retrieved_at
        assert quote.retained is True and quote.refresh_error == reason
        assert quote.venue_mic == "MUND" and quote.currency == "EUR"
        assert attempt.reason == "LAST_SUCCESSFUL_QUOTE_REFRESH_FAILED"
        assert attempt.refresh_error == reason
    else:
        assert resolved.result is None and resolved.selected_source is None
        assert attempt.status is QuoteSourceAttemptStatus.ERROR
        assert attempt.reason == reason
    fallback.get_warrant_listing_quote.assert_not_awaited()
    with Session(c.database.engine) as session:
        after = session.scalar(select(WarrantQuoteObservationModel))
        assert (after.payload if after is not None else None) == original_payload


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["rate_limit", "invalid_gzip", "invalid_deflate", "empty_body"])
@pytest.mark.parametrize("has_history", [False, True])
async def test_selected_gettex_deferred_refresh_preserves_history_then_recovers(
    gettex_context, monkeypatch, failure, has_history
):
    c = gettex_context
    if has_history:
        await RetainedWarrantQuoteProvider(
            c.database, c.provider, PROVIDER
        ).get_warrant_listing_quote(c.request)
    with Session(c.database.engine) as session:
        before = session.scalar(select(WarrantQuoteObservationModel))
        original_payload = before.payload if before is not None else None

    clock = [1000.0]
    monkeypatch.setattr(gettex_module, "monotonic", lambda: clock[0])
    calls = []
    payload = gzip.compress(
        f"{c.result.data.isin},19:10:00.000001,EUR,0.04,100,0.15,100\n".encode()
    )

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            if failure == "rate_limit":
                return httpx.Response(429, headers={"Retry-After": "120"})
            if failure == "invalid_deflate":
                return httpx.Response(200, content=payload[:10] + b"\x07" + payload[11:])
            if failure == "empty_body":
                return httpx.Response(200, content=b"")
            return httpx.Response(200, content=payload[:-8])
        return httpx.Response(200, content=payload)

    fallback = AsyncMock()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = missing_files_adapter(c, client, monkeypatch)
        resolver = MultiSourceWarrantQuoteResolver(
            (
                NamedWarrantQuoteSource(
                    PROVIDER.value,
                    RetainedWarrantQuoteProvider(c.database, adapter, PROVIDER),
                    delayed=True,
                ),
                NamedWarrantQuoteSource("FRANKFURT_QUOTES", fallback),
            )
        )
        failed = await resolver.resolve_selected(PROVIDER.value, c.request)
        first_attempt = failed.attempts[0]
        assert (first_attempt.refresh_error or first_attempt.reason) == (
            "GETTEX_DELAYED_RATE_LIMITED" if failure == "rate_limit" else "GETTEX_GZIP_INVALID"
        )
        clock[0] += 30
        deferred = await resolver.resolve_selected(PROVIDER.value, c.request)
        assert len(calls) == 1
        for resolution in (failed, deferred):
            if has_history:
                assert resolution.result.data.retained is True
                assert resolution.result.data.bid == c.result.data.bid
                assert resolution.result.data.ask == c.result.data.ask
                assert resolution.result.data.observed_at == c.result.data.observed_at
                assert resolution.result.retrieved_at == c.result.retrieved_at
            else:
                assert resolution.result is None
        attempt = deferred.attempts[0]
        assert (attempt.refresh_error or attempt.reason) == "GETTEX_DELAYED_REQUEST_THROTTLED"
        with Session(c.database.engine) as session:
            after = session.scalar(select(WarrantQuoteObservationModel))
            assert (after.payload if after is not None else None) == original_payload

        clock[0] = 1120.0 if failure == "rate_limit" else 1060.0
        recovered = await resolver.resolve_selected(PROVIDER.value, c.request)
        assert len(calls) == 2
        assert recovered.selected_source == PROVIDER.value
        assert recovered.result.data.bid == Decimal("0.04")
        assert recovered.result.data.ask == Decimal("0.15")
        assert recovered.result.data.observed_at == MONDAY - timedelta(minutes=5) + timedelta(
            microseconds=1
        )
        assert recovered.result.data.isin == c.result.data.isin
        assert recovered.result.data.currency == "EUR"
        assert recovered.result.data.venue_mic == "MUND"
        assert recovered.result.data.retained is False
        assert recovered.result.data.refresh_error is None
        with Session(c.database.engine) as session:
            saved = session.scalar(select(WarrantQuoteObservationModel)).payload
            assert saved["data"]["bid"] == "0.04"
            assert saved["data"]["refresh_error"] is None
    fallback.get_warrant_listing_quote.assert_not_awaited()


@pytest.mark.asyncio
async def test_weekend_missing_closing_files_are_bounded_and_distinct(gettex_context, monkeypatch):
    c = gettex_context
    requests = []
    clock = [1000.0]
    monkeypatch.setattr(gettex_module, "monotonic", lambda: clock[0])

    def reply(request):
        requests.append(str(request.url))
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = missing_files_adapter(c, client, monkeypatch)
        for elapsed in (0, 300, 1800):
            clock[0] = 1000 + elapsed
            with pytest.raises(
                MarketDataUnavailableError,
                match="GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE",
            ):
                await adapter.get_warrant_listing_quote(replace(c.request, as_of=SUNDAY))
        assert len(requests) == 3
        assert requests[0].endswith("pretrade.20260925.20.00.mund.csv.gz")
        # The next trading day is not blocked by historical file misses.
        with pytest.raises(MarketDataUnavailableError, match=ERROR):
            await adapter.get_warrant_listing_quote(c.request)
        assert len(requests) == 6


@pytest.mark.asyncio
async def test_weekend_forbidden_is_not_an_expected_closure(gettex_context, monkeypatch):
    c = gettex_context
    requests = []

    def reply(request):
        requests.append(request)
        return httpx.Response(403)

    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = missing_files_adapter(c, client, monkeypatch)
        with pytest.raises(MarketDataAuthorizationError, match="GETTEX_DELAYED_ACCESS_FORBIDDEN"):
            await adapter.get_warrant_listing_quote(replace(c.request, as_of=SUNDAY))
    assert len(requests) == 1
