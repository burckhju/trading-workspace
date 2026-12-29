from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.features.market_data.domain.enums import (
    CacheStatus,
    MarketDataCapability,
    MarketDataProvider,
    QualityStatus,
)
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.service.types import MarketDataResult
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuationService,
    ProductValuationStatus,
)
from app.features.position_monitoring.service.quote_sources import (
    MultiSourceWarrantQuoteResolver,
    NamedWarrantQuoteSource,
)
from app.features.trade_position.persistence.currency_evidence import CurrencyEvidenceModel
from app.features.trade_position.persistence.currency_models import (
    ExecutionCurrencyConfirmationModel,
)
from app.features.trade_position.persistence.models import ExecutionRecordModel

NOW = datetime(2026, 9, 6, 12, 0, tzinfo=UTC)
monitoring_api = import_module("app.features.position_monitoring.api.router")
valuation_module = import_module("app.features.position_monitoring.service.product_valuation")


class _ExecuteResult:
    def __init__(self, value):
        self._value = value

    def one_or_none(self):
        return self._value


class _Rows(list):
    def all(self):
        return self


class _Session:
    def __init__(
        self,
        *,
        trade,
        position,
        evaluation=None,
        listing=None,
        source_selection=None,
        scalars=None,
        execution_quantity=10,
        execution_price="2.00",
    ):
        self._trade = trade
        self._position = position
        self._scalars = (
            list(scalars) if scalars is not None else [source_selection, evaluation, listing]
        )
        execution_id = uuid4()
        self._executions = _Rows(
            [
                SimpleNamespace(
                    id=execution_id,
                    trade_id=trade.id,
                    product_id=trade.product_id,
                    side="BUY",
                    quantity=execution_quantity,
                    price_per_unit=Decimal(execution_price),
                    executed_at=NOW - timedelta(days=1),
                    recorded_at=NOW,
                    recorded_by=trade.created_by,
                    supersedes_execution_id=None,
                    request_key=None,
                    request_fingerprint=None,
                    executed_on=None,
                    execution_timezone=None,
                )
            ]
        )
        # Existing positive quote tests now carry explicit synthetic BUY proof.
        # Unknown/mixed/corrected histories are separate currency regressions.
        self._confirmations = _Rows(
            [
                SimpleNamespace(
                    id=uuid4(),
                    workspace_id=trade.workspace_id,
                    trade_id=trade.id,
                    execution_id=execution_id,
                    currency_code="EUR",
                    source="USER_CONFIRMED",
                    note=None,
                    confirmed_at=NOW,
                    confirmed_by=trade.created_by,
                    supersedes_confirmation_id=None,
                    request_id=uuid4(),
                    request_fingerprint="synthetic",
                )
            ]
        )

    async def execute(self, _statement):
        return _ExecuteResult((self._trade, self._position))

    async def scalar(self, _statement):
        return self._scalars.pop(0)

    async def scalars(self, statement):
        entity = statement.column_descriptions[0]["entity"]
        if entity is ExecutionRecordModel:
            return self._executions
        if entity is CurrencyEvidenceModel:
            return _Rows([])
        assert entity is ExecutionCurrencyConfirmationModel
        return self._confirmations


class _Database:
    def __init__(self, session):
        self._session = session

    @asynccontextmanager
    async def session_context(self):
        yield self._session


class _Provider:
    def __init__(self, result):
        self._result = result
        self.calls = 0

    async def get_warrant_listing_quote(self, _request):
        self.calls += 1
        return self._result


def _context(*, external: bool = False):
    trade_id = uuid4()
    position_id = uuid4()
    evaluation_id = None if external else uuid4()
    listing_id = uuid4()
    product_id = uuid4()
    trade = SimpleNamespace(
        id=trade_id,
        workspace_id=uuid4(),
        product_id=product_id,
        product_evaluation_id=evaluation_id,
        origin="EXTERNAL" if external else "WORKSPACE_SELECTION",
        created_at=NOW - timedelta(days=1),
        created_by=uuid4(),
        trade_plan_id=None if external else uuid4(),
        trade_plan_version_id=None if external else uuid4(),
        product_selection_id=None if external else uuid4(),
        cancelled_at=None,
        cancelled_by=None,
        cancellation_reason=None,
        duplicate_of_trade_id=None,
    )
    position = SimpleNamespace(
        id=position_id,
        open_quantity=10,
        cost_basis=Decimal("20.00"),
    )
    evaluation = (
        None if external else SimpleNamespace(id=evaluation_id, warrant_listing_id=listing_id)
    )
    listing = SimpleNamespace(
        id=listing_id,
        symbol="TEST12.STU",
        quotation_currency_code="EUR",
    )
    return trade, position, evaluation, listing


def _quote_result(
    *,
    listing_id,
    bid=Decimal("2.50"),
    ask=Decimal("2.55"),
    currency="EUR",
    observed_at=NOW,
    retrieved_at=NOW,
    trading_status=None,
    source_mode=None,
):
    quote = WarrantQuoteSnapshot(
        warrant_listing_id=listing_id,
        bid=bid,
        ask=ask,
        currency=currency,
        provider_symbol="TEST12",
        provider_exchange_code="STU",
        observed_at=observed_at,
        trading_status=trading_status,
        source_mode=source_mode,
    )
    return MarketDataResult(
        data=quote,
        provider=MarketDataProvider.EODHD,
        capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
        correlation_id=uuid4(),
        retrieved_at=retrieved_at,
        cache_status=CacheStatus.MISS,
        quality_status=QualityStatus.VALID,
        warnings=(),
        retry_count=0,
        provider_call_cost=1,
    )


@pytest.mark.asyncio
async def test_values_open_long_position_at_exact_listing_bid() -> None:
    trade, position, evaluation, listing = _context()
    provider = _Provider(_quote_result(listing_id=listing.id))
    service = ProductPositionValuationService(
        database=_Database(
            _Session(
                trade=trade,
                position=position,
                evaluation=evaluation,
                listing=listing,
            )
        ),
        quote_provider=provider,
    )

    result = await service.for_trade(trade.id)

    assert result is not None
    assert result.status is ProductValuationStatus.AVAILABLE
    assert result.warrant_listing_id == listing.id
    assert result.bid == Decimal("2.50")
    assert result.quote_age_seconds == 0
    assert result.max_quote_age_seconds == 3600
    assert result.market_value == Decimal("25.00")
    assert result.unrealized_gross_pnl == Decimal("5.00")
    assert result.analysis_usable is True
    assert result.analysis_warning is None
    assert result.analysis_market_value == Decimal("25.00")
    assert result.analysis_unrealized_gross_pnl == Decimal("5.00")


@pytest.mark.asyncio
async def test_stale_quote_does_not_create_current_market_value_or_unrealized_pnl() -> None:
    trade, position, evaluation, listing = _context()
    provider = _Provider(
        _quote_result(
            listing_id=listing.id,
            observed_at=NOW - timedelta(hours=2),
            retrieved_at=NOW,
        )
    )
    service = ProductPositionValuationService(
        database=_Database(
            _Session(
                trade=trade,
                position=position,
                evaluation=evaluation,
                listing=listing,
            )
        ),
        quote_provider=provider,
        max_quote_age_seconds=3600,
    )

    result = await service.for_trade(trade.id)

    assert result is not None
    assert result.status is ProductValuationStatus.STALE
    assert result.reason == "WARRANT_QUOTE_STALE"
    assert result.bid == Decimal("2.50")
    assert result.quote_age_seconds == 7200
    assert result.max_quote_age_seconds == 3600
    assert result.market_value is None
    assert result.unrealized_gross_pnl is None
    assert result.valuation_usable is False
    assert result.execution_usable is False
    assert result.analysis_usable is True
    assert result.analysis_warning == "OUTDATED_QUOTE_INDICATIVE_ANALYSIS_ONLY"
    assert result.analysis_market_value == Decimal("25.00")
    assert result.analysis_unrealized_gross_pnl == Decimal("5.00")
    assert result.quote_observed_at == NOW - timedelta(hours=2)
    assert result.provider_identity == "TEST12"


@pytest.mark.asyncio
async def test_previous_close_is_usable_for_indicative_weekend_valuation_only() -> None:
    trade, position, evaluation, listing = _context()
    friday_close = datetime(2026, 9, 11, 19, 59, 13, tzinfo=UTC)
    saturday = datetime(2026, 9, 12, 6, 51, 13, tzinfo=UTC)
    provider = _Provider(
        _quote_result(
            listing_id=listing.id,
            observed_at=friday_close,
            retrieved_at=saturday,
            trading_status="CLOSED",
            source_mode="OFFICIAL_ISSUER_INDICATION",
        )
    )
    service = ProductPositionValuationService(
        database=_Database(
            _Session(
                trade=trade,
                position=position,
                evaluation=evaluation,
                listing=listing,
            )
        ),
        quote_provider=provider,
        max_quote_age_seconds=3600,
    )

    result = await service.for_trade(trade.id)

    assert result is not None
    assert result.status is ProductValuationStatus.LAST_AVAILABLE
    assert result.reason == "MARKET_CLOSED_LAST_AVAILABLE_QUOTE"
    assert result.provenance_listing_id == listing.id
    assert result.quote_listing_id == listing.id
    assert result.market_value == Decimal("25.00")
    assert result.unrealized_gross_pnl == Decimal("5.00")
    assert result.valuation_usable is True
    assert result.execution_usable is False
    assert result.freshness_policy == "DE_WARRANT_SESSION_FRESHNESS_V1"
    assert result.analysis_usable is True
    assert result.analysis_warning == "OUTDATED_QUOTE_INDICATIVE_ANALYSIS_ONLY"
    assert result.analysis_market_value == result.market_value
    assert result.analysis_unrealized_gross_pnl == result.unrealized_gross_pnl


@pytest.mark.asyncio
async def test_external_trade_without_listing_provenance_is_not_guessed() -> None:
    trade, position, _evaluation, _listing = _context(external=True)
    service = ProductPositionValuationService(
        database=_Database(_Session(trade=trade, position=position)),
        quote_provider=None,
    )

    result = await service.for_trade(trade.id)

    assert result is not None
    assert result.status is ProductValuationStatus.UNAVAILABLE
    assert result.reason == "WARRANT_LISTING_PROVENANCE_UNAVAILABLE"
    assert result.market_value is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("quality", "provider_reason", "expected_status", "expected_reason"),
    [
        (QualityStatus.VALID, None, ProductValuationStatus.MISSING, "WARRANT_BID_MISSING"),
        (
            QualityStatus.VALID,
            "QUOTE_TIMESTAMP_UNKNOWN_INDICATIVE_ANALYSIS_ONLY",
            ProductValuationStatus.MISSING,
            "WARRANT_BID_MISSING",
        ),
        (
            QualityStatus.INCOMPLETE,
            None,
            ProductValuationStatus.ERROR,
            "WARRANT_QUOTE_QUALITY_INCOMPLETE",
        ),
        (
            QualityStatus.INCOMPLETE,
            "SOURCE_DATA_INCOMPLETE",
            ProductValuationStatus.ERROR,
            "WARRANT_QUOTE_SOURCE_DATA_INCOMPLETE",
        ),
    ],
)
async def test_missing_bid_does_not_create_indicative_value(
    quality, provider_reason, expected_status, expected_reason
) -> None:
    trade, position, evaluation, listing = _context()
    provider = _Provider(
        replace(
            _quote_result(listing_id=listing.id, bid=None),
            quality_status=quality,
            reason_code=provider_reason,
        )
    )
    service = ProductPositionValuationService(
        database=_Database(
            _Session(
                trade=trade,
                position=position,
                evaluation=evaluation,
                listing=listing,
            )
        ),
        quote_provider=provider,
    )

    result = await service.for_trade(trade.id)

    assert result is not None
    assert result.status is expected_status
    assert result.reason == expected_reason
    assert result.market_value is None
    assert result.unrealized_gross_pnl is None
    assert result.monitoring_usable is False
    assert result.execution_usable is False
    assert result.source_attempts[0].provider_reason == provider_reason


@pytest.mark.asyncio
async def test_wrong_quote_listing_is_rejected() -> None:
    trade, position, evaluation, listing = _context()
    provider = _Provider(_quote_result(listing_id=uuid4()))
    service = ProductPositionValuationService(
        database=_Database(
            _Session(
                trade=trade,
                position=position,
                evaluation=evaluation,
                listing=listing,
            )
        ),
        quote_provider=provider,
    )

    result = await service.for_trade(trade.id)

    assert result is not None
    assert result.status is ProductValuationStatus.ERROR
    assert result.reason == "WARRANT_QUOTE_LISTING_MISMATCH"
    assert result.market_value is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "quote_changes",
    [
        {"bid": None},
        {"currency": "USD"},
        {"listing_id": uuid4()},
        {"observed_at": NOW + timedelta(minutes=1)},
    ],
)
async def test_analysis_does_not_relax_identity_price_currency_or_time_gates(quote_changes):
    trade, position, evaluation, listing = _context()
    fields = {"listing_id": listing.id, **quote_changes}
    service = ProductPositionValuationService(
        database=_Database(
            _Session(trade=trade, position=position, evaluation=evaluation, listing=listing)
        ),
        quote_provider=_Provider(_quote_result(**fields)),
    )

    result = await service.for_trade(trade.id)

    assert result is not None
    assert result.analysis_usable is False
    assert result.analysis_warning is None
    assert result.analysis_market_value is None
    assert result.analysis_unrealized_gross_pnl is None
    assert result.execution_usable is False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("age", "trading_status", "expected_status", "analysis_usable", "warning"),
    [
        (0, "OPEN", "AVAILABLE", True, None),
        (7200, "OPEN", "STALE", True, "OUTDATED_QUOTE_INDICATIVE_ANALYSIS_ONLY"),
        (7200, "CLOSED", "LAST_AVAILABLE", True, "OUTDATED_QUOTE_INDICATIVE_ANALYSIS_ONLY"),
        (-60, "OPEN", "ERROR", False, None),
    ],
)
async def test_api_retains_analysis_permission_warning_and_quote_provenance(
    monkeypatch, age, trading_status, expected_status, analysis_usable, warning
):
    trade, position, evaluation, listing = _context()
    observed_at = datetime(2026, 9, 11, 19, 59, 13, tzinfo=UTC)
    service = ProductPositionValuationService(
        database=_Database(
            _Session(trade=trade, position=position, evaluation=evaluation, listing=listing)
        ),
        quote_provider=_Provider(
            _quote_result(
                listing_id=listing.id,
                observed_at=observed_at,
                retrieved_at=observed_at + timedelta(seconds=age),
                trading_status=trading_status,
                source_mode="OFFICIAL_ISSUER_INDICATION",
            )
        ),
    )
    monkeypatch.setattr(monitoring_api, "ProductPositionValuationService", lambda **_: service)
    monkeypatch.setattr(
        monitoring_api, "build_warrant_quote_resolver", lambda _, *, stored_only: None
    )

    response = await monitoring_api.get_trade_product_valuation(
        trade.id, SimpleNamespace(database=None)
    )
    payload = response.model_dump(mode="json")

    assert payload["status"] == expected_status
    assert payload["analysis_usable"] is analysis_usable
    assert payload["analysis_warning"] == warning
    assert payload["analysis_market_value"] == ("25.00" if analysis_usable else None)
    assert payload["analysis_unrealized_gross_pnl"] == ("5.00" if analysis_usable else None)
    assert payload["execution_usable"] is False
    assert payload["quote_observed_at"] == "2026-09-11T19:59:13Z"
    assert payload["provider_identity"] == "TEST12"
    assert payload["quote_listing_id"] == str(listing.id)
    assert payload["provenance_listing_id"] == str(listing.id)


@pytest.mark.asyncio
async def test_persisted_selection_drives_external_trade_without_fallback(monkeypatch) -> None:
    trade, position, _evaluation, listing = _context(external=True)
    mapping_id = uuid4()
    selection = SimpleNamespace(
        selection_status="SELECTED",
        selection_reason="UNIQUE_VERIFIED_ROUTE",
        policy_version="POSITION_QUOTE_SOURCE_POLICY_V1",
        warrant_listing_id=listing.id,
        warrant_provider_mapping_id=mapping_id,
        provider="EODHD",
        identity_key="bound-identity",
        mapping_version=1,
    )
    mapping = SimpleNamespace(id=mapping_id)
    monkeypatch.setattr(
        valuation_module,
        "read_quote_identity",
        AsyncMock(return_value=SimpleNamespace(key="bound-identity")),
    )
    selected = _Provider(_quote_result(listing_id=listing.id))
    fallback = _Provider(_quote_result(listing_id=listing.id, bid=Decimal("2.49")))
    resolver = MultiSourceWarrantQuoteResolver(
        (
            NamedWarrantQuoteSource("EODHD", selected),
            NamedWarrantQuoteSource("FALLBACK", fallback),
        )
    )
    service = ProductPositionValuationService(
        database=_Database(
            _Session(
                trade=trade,
                position=position,
                scalars=[selection, listing, mapping],
            )
        ),
        quote_resolver=resolver,
    )

    result = await service.for_trade(trade.id)

    assert result is not None
    assert result.status is ProductValuationStatus.AVAILABLE
    assert result.quote_listing_id == listing.id
    assert result.provenance_listing_id is None
    assert result.selected_source == "EODHD"
    assert result.source_selection_status == "SELECTED"
    assert result.source_selection_reason == "UNIQUE_VERIFIED_ROUTE"
    assert result.source_selection_policy_version == "POSITION_QUOTE_SOURCE_POLICY_V1"
    assert result.bid == Decimal("2.50")
    assert selected.calls == 1
    assert fallback.calls == 0


@pytest.mark.asyncio
async def test_fail_closed_selection_does_not_call_any_quote_provider() -> None:
    trade, position, _evaluation, _listing = _context(external=True)
    selection = SimpleNamespace(
        selection_status="NO_VERIFIED_QUOTE_SOURCE",
        selection_reason="NO_ALLOWED_VERIFIED_QUOTE_SOURCE",
        policy_version="POSITION_QUOTE_SOURCE_POLICY_V1",
    )
    provider = _Provider(_quote_result(listing_id=uuid4()))
    resolver = MultiSourceWarrantQuoteResolver((NamedWarrantQuoteSource("EODHD", provider),))
    service = ProductPositionValuationService(
        database=_Database(_Session(trade=trade, position=position, scalars=[selection])),
        quote_resolver=resolver,
    )

    result = await service.for_trade(trade.id)

    assert result is not None
    assert result.status is ProductValuationStatus.UNAVAILABLE
    assert result.reason == "NO_ALLOWED_VERIFIED_QUOTE_SOURCE"
    assert result.source_selection_status == "NO_VERIFIED_QUOTE_SOURCE"
    assert provider.calls == 0


@pytest.mark.asyncio
async def test_changed_bound_mapping_fails_closed_before_quote_read() -> None:
    trade, position, _evaluation, listing = _context(external=True)
    selection = SimpleNamespace(
        selection_status="SELECTED",
        selection_reason="UNIQUE_VERIFIED_ROUTE",
        policy_version="POSITION_QUOTE_SOURCE_POLICY_V1",
        warrant_listing_id=listing.id,
        warrant_provider_mapping_id=uuid4(),
        provider="EODHD",
        identity_key="bound-identity",
        mapping_version=1,
    )
    provider = _Provider(_quote_result(listing_id=listing.id))
    resolver = MultiSourceWarrantQuoteResolver((NamedWarrantQuoteSource("EODHD", provider),))
    service = ProductPositionValuationService(
        database=_Database(
            _Session(
                trade=trade,
                position=position,
                scalars=[selection, listing, None],
            )
        ),
        quote_resolver=resolver,
    )

    result = await service.for_trade(trade.id)

    assert result is not None
    assert result.status is ProductValuationStatus.UNAVAILABLE
    assert result.reason == "POSITION_QUOTE_SOURCE_MAPPING_CHANGED"
    assert result.selected_source == "EODHD"
    assert provider.calls == 0


@pytest.mark.asyncio
async def test_gettex_last_session_value_over_christmas_does_not_invent_closed_status():
    trade, position, evaluation, listing = _context()
    observed = datetime(2026, 12, 23, 20, 45, tzinfo=UTC)
    assessed = datetime(2026, 12, 27, 9, tzinfo=UTC)
    raw = _quote_result(
        listing_id=listing.id,
        observed_at=observed,
        retrieved_at=assessed,
        trading_status="UNKNOWN",
    )
    raw = replace(
        raw,
        provider=MarketDataProvider.GETTEX_DELAYED,
        data=replace(raw.data, venue_mic="MUND"),
    )
    service = ProductPositionValuationService(
        database=_Database(
            _Session(trade=trade, position=position, evaluation=evaluation, listing=listing)
        ),
        quote_provider=_Provider(raw),
    )
    value = await service.for_trade(trade.id)
    assert value.status is ProductValuationStatus.LAST_AVAILABLE
    assert value.reason == "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE"
    assert value.quote_observed_at == observed and value.trading_status == "UNKNOWN"
    assert value.analysis_market_value == Decimal(
        "25.00"
    ) and value.analysis_unrealized_gross_pnl == Decimal("5.00")
    assert value.execution_usable is False


@pytest.mark.asyncio
async def test_average_cost_keeps_projector_precision_and_qualified_pnl_in_json(monkeypatch):
    trade, position, evaluation, listing = _context()
    position.open_quantity = 3
    position.cost_basis = Decimal("4.00")
    session = _Session(
        trade=trade,
        position=position,
        evaluation=evaluation,
        listing=listing,
        execution_quantity=2,
        execution_price="1.00",
    )
    additional = _Session(
        trade=trade, position=position, execution_quantity=1, execution_price="2.00"
    )
    additional._executions[0].executed_at += timedelta(minutes=1)
    session._executions.extend(additional._executions)
    session._confirmations.extend(additional._confirmations)
    service = ProductPositionValuationService(
        database=_Database(session),
        quote_provider=_Provider(_quote_result(listing_id=listing.id, bid=Decimal("2.00"))),
    )
    monkeypatch.setattr(monitoring_api, "ProductPositionValuationService", lambda **_: service)
    monkeypatch.setattr(
        monitoring_api, "build_warrant_quote_resolver", lambda _, *, stored_only: None
    )
    response = await monitoring_api.get_trade_product_valuation(
        trade.id, SimpleNamespace(database=None)
    )
    payload = response.model_dump(mode="json")
    basis = payload["position_basis"]
    assert basis["position"]["average_entry_price"] == "1.333333333333333333333333333"
    assert basis["position"]["cost_basis"] == "4.00"
    assert basis["cost_basis_currency"] == "EUR"
    assert payload["market_value"] == "6.00"
    assert payload["unrealized_pnl_usable"] is True
    assert payload["unrealized_gross_pnl"] == "2.00"
    assert payload["analysis_unrealized_gross_pnl"] == "2.00"
