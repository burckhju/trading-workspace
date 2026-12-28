from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

import app.features.position_monitoring.service.health as health_module
from app.features.market.domain.enums import LifecycleStatus, UnderlyingType
from app.features.market_data.domain.enums import (
    CacheStatus,
    MarketDataCapability,
    MarketDataProvider,
    QualityStatus,
)
from app.features.market_data.domain.models import DailyPrice
from app.features.market_data.service.types import MarketDataResult
from app.features.position_monitoring.service.eod_sessions import covers_last_stock_session
from app.features.position_monitoring.service.health import (
    MonitoringHealthStatus,
    PositionMonitoringHealthService,
)
from app.features.position_monitoring.service.subjects import (
    MonitoringSubject,
    MonitoringSubjectResolution,
    SqlAlchemyMonitoringSubjectReader,
)

NOW = datetime(2026, 9, 6, 12, 0, tzinfo=UTC)
LISTING_ID = uuid4()
UNDERLYING_ID = uuid4()


class _Session:
    mic = "XFRA"
    underlying_type = UnderlyingType.STOCK

    def __init__(self, position_id):
        self._position_id = position_id

    async def scalar(self, _statement):
        return SimpleNamespace(id=self._position_id)

    async def execute(self, _statement):
        return SimpleNamespace(
            first=lambda: (
                SimpleNamespace(id=LISTING_ID, currency_code="EUR"),
                SimpleNamespace(
                    id=UNDERLYING_ID,
                    name="Example basis",
                    isin="US0378331005",
                    type=self.underlying_type,
                    lifecycle_status=LifecycleStatus.ACTIVE,
                ),
                SimpleNamespace(mic=self.mic, is_active=True),
            )
        )


class _Database:
    def __init__(self, position_id):
        self._position_id = position_id

    @asynccontextmanager
    async def session_context(self):
        yield _Session(self._position_id)


class _Reader:
    def __init__(self, resolution):
        self._resolution = resolution

    async def list_resolutions(self, *, data_health_trade_id):
        assert self._resolution.subject is not None
        assert data_health_trade_id == self._resolution.subject.trade_id
        return (self._resolution,)


class _Provider:
    def __init__(self, result=None, error: Exception | None = None):
        self._result = result
        self._error = error

    async def get_latest_completed_daily_price(self, _request):
        if self._error is not None:
            raise self._error
        return self._result


def _subject(position_id, trade_id):
    return MonitoringSubject(
        workspace_id=uuid4(),
        position_id=position_id,
        trade_id=trade_id,
        listing_id=LISTING_ID,
        mapping_id=uuid4(),
        symbol="DAX.INDX",
        rules=(),
    )


def _daily_result(*, trading_date: date, quality: QualityStatus = QualityStatus.VALID):
    price = DailyPrice(
        listing_id=LISTING_ID,
        trading_date=trading_date,
        open=Decimal("24000"),
        high=Decimal("24200"),
        low=Decimal("23900"),
        close=Decimal("24100"),
        adjusted_close=None,
        volume=None,
        currency="EUR",
        provider=MarketDataProvider.EODHD,
        provider_symbol="DAX.INDX",
        retrieved_at=NOW,
        source_updated_at=NOW,
        quality_status=quality,
    )
    return MarketDataResult(
        data=price,
        provider=MarketDataProvider.EODHD,
        capability=MarketDataCapability.LATEST_COMPLETED_DAILY_PRICE,
        correlation_id=uuid4(),
        retrieved_at=NOW,
        cache_status=CacheStatus.HIT,
        quality_status=quality,
        warnings=(),
        retry_count=0,
        provider_call_cost=0,
    )


def _missing_result():
    return MarketDataResult(
        data=None,
        provider=MarketDataProvider.EODHD,
        capability=MarketDataCapability.LATEST_COMPLETED_DAILY_PRICE,
        correlation_id=uuid4(),
        retrieved_at=NOW,
        cache_status=CacheStatus.HIT,
        quality_status=QualityStatus.VALID,
        warnings=(),
        retry_count=0,
        provider_call_cost=0,
    )


async def _health(monkeypatch, provider, *, now=NOW):
    trade_id = uuid4()
    position_id = uuid4()
    resolution = MonitoringSubjectResolution(
        position_id=position_id,
        subject=_subject(position_id, trade_id),
    )
    monkeypatch.setattr(
        health_module,
        "SqlAlchemyMonitoringSubjectReader",
        lambda _session: _Reader(resolution),
    )
    service = PositionMonitoringHealthService(
        database=_Database(position_id),
        market_data=provider,
        max_completed_price_age_days=4,
        now=lambda: now,
    )
    return await service.for_trade(trade_id)


@pytest.mark.asyncio
async def test_health_reports_current_completed_daily_data(monkeypatch) -> None:
    result = await _health(
        monkeypatch,
        _Provider(_daily_result(trading_date=date(2026, 9, 5))),
    )

    assert result is not None
    assert result.status is MonitoringHealthStatus.OK
    assert result.age_days == 1
    assert result.symbol == "DAX.INDX"
    assert result.basis.listing_id == LISTING_ID
    assert result.basis.venue_mic == "XFRA"
    assert result.basis.underlying_id == UNDERLYING_ID
    assert result.daily_price.close == Decimal("24100")
    assert result.daily_price.low == Decimal("23900")
    assert result.daily_price.high == Decimal("24200")
    assert result.daily_price.retrieved_at == NOW


@pytest.mark.asyncio
async def test_health_reports_stale_without_turning_it_into_trading_alert(
    monkeypatch,
) -> None:
    result = await _health(
        monkeypatch,
        _Provider(_daily_result(trading_date=date(2026, 9, 1))),
    )

    assert result is not None
    assert result.status is MonitoringHealthStatus.STALE
    assert result.reason == "COMPLETED_DAILY_PRICE_STALE"
    assert result.age_days == 5
    assert result.daily_price.close == Decimal("24100")


@pytest.mark.asyncio
@pytest.mark.parametrize("mic", ["XETR", "XFRA"])
async def test_last_session_eod_survives_christmas_without_resetting_age(monkeypatch, mic):
    monkeypatch.setattr(_Session, "mic", mic)
    now = datetime(2026, 12, 28, 11, 43, tzinfo=UTC)
    received = datetime(2026, 12, 24, 1, tzinfo=UTC)
    daily = _daily_result(trading_date=date(2026, 12, 23))
    price = replace(
        daily.data, provider_symbol="SYN", retrieved_at=received, source_updated_at=None
    )
    provider = _Provider(replace(daily, data=price, retrieved_at=received))
    result = await _health(monkeypatch, provider, now=now)
    assert result.status is MonitoringHealthStatus.OK
    assert result.reason == "COMPLETED_DAILY_PRICE_LAST_SESSION"
    assert result.trading_date == date(2026, 12, 23)
    assert result.age_days == 5 and result.daily_price == price
    assert result.market_data_observed_at == received
    assert result.daily_price.source_updated_at is None
    monkeypatch.setattr(_Session, "underlying_type", UnderlyingType.ETF)
    assert (await _health(monkeypatch, provider, now=now)).status is MonitoringHealthStatus.STALE


@pytest.mark.parametrize(
    "mic,day,at,expected",
    [
        ("XETR", "2026-12-22", "2026-12-28T11:43Z", False),
        ("XFRA", "2026-12-24", "2026-12-28T11:43Z", False),
        ("XSTU", "2026-12-23", "2026-12-28T11:43Z", False),
        ("XETR", "2026-12-23", "2026-12-28T16:29Z", True),
        ("XETR", "2026-12-23", "2026-12-28T16:30Z", False),
        ("XFRA", "2026-12-23", "2026-12-28T20:59Z", True),
        ("XFRA", "2026-12-23", "2026-12-28T21:00Z", False),
        ("XETR", "2026-12-29", "2026-12-30T13:00Z", False),
        ("XFRA", "2026-12-30", "2027-01-04T11:43Z", True),
        ("XETR", "2026-04-02", "2026-04-07T15:30Z", False),
        ("XFRA", "2027-03-25", "2027-03-30T10:00Z", True),
        ("XFRA", "2027-05-14", "2027-05-17T18:00Z", False),
        ("XETR", "2027-12-29", "2027-12-30T11:00Z", False),
        ("XFRA", "2025-12-30", "2026-01-02T10:00Z", False),
    ],
)
def test_last_stock_session_respects_venue_calendar_and_local_time(mic, day, at, expected):
    daily = _daily_result(trading_date=date.fromisoformat(day))
    received = datetime.fromisoformat(f"{day}T22:30Z")
    price = replace(daily.data, retrieved_at=received, source_updated_at=None)
    assert covers_last_stock_session(price, mic=mic, now=datetime.fromisoformat(at)) is expected


def test_last_stock_session_rejects_unqualified_provider_or_clocks():
    now = datetime(2026, 12, 28, 11, 43, tzinfo=UTC)
    daily = _daily_result(trading_date=date(2026, 12, 23))
    received = datetime(2026, 12, 24, 1, tzinfo=UTC)
    price = replace(daily.data, retrieved_at=received, source_updated_at=None)
    for changed in (
        replace(price, provider=MarketDataProvider.FRANKFURT_QUOTES),
        replace(price, retrieved_at=datetime(2026, 12, 23, 11, tzinfo=UTC)),
        replace(price, retrieved_at=now.replace(hour=12)),
        replace(price, source_updated_at=now),
    ):
        assert not covers_last_stock_session(changed, mic="XFRA", now=now)


@pytest.mark.asyncio
async def test_health_reports_missing_market_data(monkeypatch) -> None:
    result = await _health(monkeypatch, _Provider(_missing_result()))

    assert result is not None
    assert result.status is MonitoringHealthStatus.MISSING
    assert result.reason == "NO_COMPLETED_DAILY_PRICE"


@pytest.mark.asyncio
async def test_health_reports_provider_failure_as_data_error(monkeypatch) -> None:
    result = await _health(monkeypatch, _Provider(error=RuntimeError("provider down")))

    assert result is not None
    assert result.status is MonitoringHealthStatus.ERROR
    assert result.reason == "MARKET_DATA_REQUEST_FAILED"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "problem,reason",
    [
        ("listing", "MARKET_DATA_IDENTITY_MISMATCH"),
        ("currency", "MARKET_DATA_IDENTITY_MISMATCH"),
        ("future", "DAILY_PRICE_IN_FUTURE"),
        ("quality", "MARKET_DATA_QUALITY_SUSPICIOUS"),
    ],
)
async def test_does_not_attach_an_invalid_price_to_the_selected_basis(monkeypatch, problem, reason):
    daily = _daily_result(trading_date=date(2026, 9, 5))
    changes = {
        "listing": {"listing_id": uuid4()},
        "currency": {"currency": "USD"},
        "future": {"trading_date": date(2026, 9, 7)},
        "quality": {"quality_status": QualityStatus.SUSPICIOUS},
    }
    result = await _health(
        monkeypatch,
        _Provider(replace(daily, data=replace(daily.data, **changes[problem]))),
    )
    assert result.status is MonitoringHealthStatus.ERROR
    assert result.reason == reason
    assert result.daily_price is None
    assert result.basis.venue_mic == "XFRA"


@pytest.mark.asyncio
async def test_provider_disabled_preserves_selected_basis(monkeypatch):
    result = await _health(monkeypatch, None)
    assert result.reason == "MARKET_DATA_PROVIDER_UNAVAILABLE"
    assert result.basis.listing_id == LISTING_ID
    assert result.daily_price is None


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["unmapped", "no_primary", "changed", "self_reference"])
async def test_health_keeps_only_the_exact_unmapped_primary_listing_without_a_price(case):
    workspace = uuid4()
    position = SimpleNamespace(id=uuid4())
    trade = SimpleNamespace(id=uuid4(), workspace_id=workspace)
    warrant = SimpleNamespace(underlying_id=UNDERLYING_ID, isin="DE000AB12CD8")
    listing = SimpleNamespace(id=LISTING_ID, currency_code="USD", ticker="TEST")
    stock = SimpleNamespace(
        id=UNDERLYING_ID,
        name="Synthetic",
        isin=warrant.isin if case == "self_reference" else "US0378331005",
    )
    row = None if case == "changed" else (listing, stock, SimpleNamespace(mic="XNAS"))
    session = SimpleNamespace(
        scalar=AsyncMock(side_effect=[position, None if case == "no_primary" else listing, None]),
        execute=AsyncMock(
            side_effect=[
                SimpleNamespace(all=lambda: [(position, trade, warrant)]),
                SimpleNamespace(first=lambda: row),
            ]
        ),
    )

    @asynccontextmanager
    async def session_context():
        yield session

    reader = AsyncMock()
    service = PositionMonitoringHealthService(
        database=SimpleNamespace(session_context=session_context),
        market_data=reader,
        max_completed_price_age_days=4,
        now=lambda: NOW,
    )
    result = await service.for_trade(trade.id)
    assert result.status is MonitoringHealthStatus.ERROR
    assert result.daily_price is None and result.trading_date is None
    reader.get_latest_completed_daily_price.assert_not_awaited()
    if case == "no_primary":
        assert result.reason == "NO_PRIMARY_LISTING"
        assert result.basis is None and session.execute.await_count == 1
        return
    query = session.execute.await_args.args[0]
    assert {workspace, LISTING_ID, UNDERLYING_ID} <= set(query.compile().params.values())
    if case == "unmapped":
        assert result.reason == "NO_ACTIVE_MAPPING" and result.symbol is None
        assert result.basis.underlying_id == UNDERLYING_ID
        assert result.basis.listing_id == LISTING_ID and result.basis.isin == stock.isin
        assert result.basis.venue_mic == "XNAS" and result.basis.currency == "USD"
    else:
        assert result.reason == "MARKET_DATA_IDENTITY_MISMATCH"
        assert result.basis is None and result.symbol is None


@pytest.mark.asyncio
async def test_address_resolves_exact_open_trade_without_reading_plan_or_management() -> None:
    position_id, trade_id, workspace_id, mapping_id = [uuid4() for _ in range(4)]
    position = SimpleNamespace(id=position_id)
    trade = SimpleNamespace(id=trade_id, workspace_id=workspace_id, trade_plan_version_id=uuid4())
    warrant = SimpleNamespace(
        id=uuid4(),
        underlying_id=UNDERLYING_ID,
        isin="DE000TEST1234",
        wkn="TEST12",
        display_name="Test-Optionsschein",
    )

    class Session:
        async def execute(self, statement):
            assert trade_id in statement.compile().params.values()
            return SimpleNamespace(all=lambda: [(position, trade, warrant)])

        async def scalar(self, statement):
            assert workspace_id in statement.compile().params.values()
            if UNDERLYING_ID in statement.compile().params.values():
                return SimpleNamespace(id=LISTING_ID, currency_code="EUR", ticker="APC")
            assert LISTING_ID in statement.compile().params.values()
            return SimpleNamespace(id=mapping_id)

    class RejectRuleReads:
        async def list_effective_for_trade(self, _trade_id):
            raise AssertionError("price health must not use a Stop or Ziel rule")

    reader = SqlAlchemyMonitoringSubjectReader(Session())
    reader._management_events = RejectRuleReads()
    (resolution,) = await reader.list_resolutions(data_health_trade_id=trade_id)
    assert resolution.issue is None
    assert resolution.subject.listing_id == LISTING_ID
    assert resolution.subject.mapping_id == mapping_id
    assert resolution.subject.rules == ()
