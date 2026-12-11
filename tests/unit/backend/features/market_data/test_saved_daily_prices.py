"""Passive EOD reads keep exact stored provenance, including API composition."""

import importlib
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, attributes

from app.core.config import Settings
from app.core.di import ApplicationContainer, get_container
from app.database.dependencies import get_database_session
from app.features.market.domain.enums import (
    DataOrigin,
    LifecycleStatus,
    UnderlyingType,
)
from app.features.market.domain.enums import QualityStatus as MarketQuality
from app.features.market.persistence.models import ListingModel, TradingVenueModel, UnderlyingModel
from app.features.market_data.domain.enums import (
    CacheStatus,
    MappingStatus,
    MarketDataProvider,
    PriceType,
    QualityStatus,
)
from app.features.market_data.persistence.models import (
    DailyPriceModel,
    ProviderInstrumentMappingModel,
)
from app.features.market_data.service.saved_daily_prices import SavedDailyPriceReader
from app.features.market_data.service.types import LatestDailyPriceRequest
from app.features.position_monitoring.service import health as health_module
from app.features.position_monitoring.service.subjects import (
    MonitoringSubject,
    MonitoringSubjectResolution,
)
from app.features.product_selection.persistence import models as selection_models  # noqa: F401
from app.features.trade_plan.persistence import models as plan_models  # noqa: F401
from app.features.trade_position.persistence.models import PositionModel, TradeModel


class SqlSession:
    def __init__(self, session):
        self._session = session

    @property
    def no_autoflush(self):
        return self._session.no_autoflush

    async def scalar(self, statement):
        return self._session.scalar(statement)

    async def execute(self, statement):
        return self._session.execute(statement)


class SqlDatabase:
    """Use production SQL; restore SQLite's lost UTC metadata only in this bridge."""

    def __init__(self, path):
        self.engine = create_engine(f"sqlite:///{path}")
        self.readers = 0
        self.statements = []
        event.listen(self.engine, "before_cursor_execute", self._check_read)

    def _check_read(self, connection, cursor, statement, parameters, context, executemany):
        if self.readers:
            assert statement.lstrip().upper().startswith("SELECT"), statement
            self.statements.append(statement)

    @staticmethod
    def _restore_utc(session, model):
        for field in model.__mapper__.columns:
            value = getattr(model, field.key)
            if isinstance(value, datetime) and value.utcoffset() is None:
                attributes.set_committed_value(model, field.key, value.replace(tzinfo=UTC))

    @asynccontextmanager
    async def session_context(self):
        with Session(self.engine, expire_on_commit=False) as session:
            event.listen(session, "loaded_as_persistent", self._restore_utc)
            self.readers += 1
            try:
                yield SqlSession(session)
                assert not session.dirty and not session.new and not session.deleted
            finally:
                self.readers -= 1


@pytest.fixture
def saved_context(tmp_path):
    database = SqlDatabase(tmp_path / "synthetic_saved_eod.db")
    for model in (
        TradingVenueModel,
        UnderlyingModel,
        ListingModel,
        ProviderInstrumentMappingModel,
        DailyPriceModel,
        TradeModel,
        PositionModel,
    ):
        model.__table__.create(database.engine)
    now = datetime.now(UTC)
    confirmed = now - timedelta(days=3)
    received = now - timedelta(hours=1)
    workspace, listing, mapping, price, underlying, venue, trade, position, warrant = (
        uuid4() for _ in range(9)
    )
    common = dict(created_at=confirmed, updated_at=confirmed, version=1)
    with Session(database.engine) as session:
        session.add_all(
            [
                TradingVenueModel(
                    id=venue,
                    mic="XETR",
                    name="Synthetic venue",
                    country_code="DE",
                    timezone="Europe/Berlin",
                    is_active=True,
                    reference_version="synthetic",
                    **common,
                ),
                UnderlyingModel(
                    id=underlying,
                    workspace_id=workspace,
                    type=UnderlyingType.STOCK,
                    name="Synthetic underlying",
                    lifecycle_status=LifecycleStatus.ACTIVE,
                    quality_status=MarketQuality.VERIFIED,
                    data_origin=DataOrigin.MANUAL,
                    **common,
                ),
                ListingModel(
                    id=listing,
                    workspace_id=workspace,
                    underlying_id=underlying,
                    trading_venue_id=venue,
                    ticker="SYN",
                    currency_code="EUR",
                    lifecycle_status=LifecycleStatus.ACTIVE,
                    is_primary=True,
                    data_origin=DataOrigin.MANUAL,
                    **common,
                ),
                ProviderInstrumentMappingModel(
                    id=mapping,
                    workspace_id=workspace,
                    listing_id=listing,
                    provider=MarketDataProvider.EODHD,
                    provider_symbol="SYN",
                    provider_exchange_code="XETRA",
                    status=MappingStatus.ACTIVE,
                    validated_at=confirmed,
                    **common,
                ),
                DailyPriceModel(
                    id=price,
                    workspace_id=workspace,
                    listing_id=listing,
                    trading_date=(now - timedelta(days=1)).date(),
                    open=Decimal("100"),
                    high=Decimal("102"),
                    low=Decimal("99"),
                    close=Decimal("101"),
                    adjusted_close=None,
                    volume=None,
                    currency="EUR",
                    provider=MarketDataProvider.EODHD,
                    provider_symbol="SYN",
                    retrieved_at=received,
                    source_updated_at=received - timedelta(minutes=5),
                    quality_status=QualityStatus.VALID,
                    warnings="saved source warning",
                    price_type=PriceType.EOD,
                    created_at=received,
                    updated_at=received,
                ),
                TradeModel(
                    id=trade,
                    workspace_id=workspace,
                    product_id=warrant,
                    origin="EXTERNAL",
                    created_at=confirmed,
                    created_by=uuid4(),
                ),
                PositionModel(
                    id=position,
                    trade_id=trade,
                    product_id=warrant,
                    open_quantity=10,
                    average_entry_price=Decimal("1"),
                    cost_basis=Decimal("10"),
                    realized_gross_pnl=Decimal("0"),
                    opened_at=confirmed,
                    last_execution_at=confirmed,
                ),
            ]
        )
        session.commit()
    yield SimpleNamespace(
        database=database,
        now=now,
        confirmed=confirmed,
        received=received,
        price_id=price,
        trade_id=trade,
        position_id=position,
        underlying_id=underlying,
        request=LatestDailyPriceRequest(workspace, listing, mapping, uuid4(), now.date()),
    )
    database.engine.dispose()


def change(context, model, key, **values):
    with Session(context.database.engine) as session:
        row = session.get(model, key)
        for field, value in values.items():
            setattr(row, field, value)
        session.commit()


@pytest.mark.asyncio
async def test_saved_hit_keeps_source_and_receipt_time_without_provider_or_write(saved_context):
    c = saved_context
    value = await SavedDailyPriceReader(
        c.database, now=lambda: c.now
    ).get_latest_completed_daily_price(c.request)
    assert value.data.close == Decimal("101")
    assert value.data.price_type is PriceType.EOD
    assert value.data.provider_symbol == "SYN"
    assert value.retrieved_at == value.data.retrieved_at == c.received
    assert value.data.source_updated_at == c.received - timedelta(minutes=5)
    assert value.correlation_id == c.request.correlation_id
    assert value.cache_status is CacheStatus.HIT
    assert value.provider_call_cost == value.retry_count == 0
    assert value.warnings == ("saved source warning",)
    assert len(c.database.statements) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("missing", ["empty", "older_bound", "wrong_workspace", "wrong_mapping"])
async def test_saved_miss_remains_missing_without_provider_work(saved_context, missing):
    c = saved_context
    request = c.request
    if missing == "empty":
        with Session(c.database.engine) as session:
            session.delete(session.get(DailyPriceModel, c.price_id))
            session.commit()
    elif missing == "older_bound":
        request = replace(request, as_of_date=(c.now - timedelta(days=2)).date())
    elif missing == "wrong_workspace":
        request = replace(request, workspace_id=uuid4())
    else:
        request = replace(request, mapping_id=uuid4())
    value = await SavedDailyPriceReader(
        c.database, now=lambda: c.now
    ).get_latest_completed_daily_price(request)
    assert value.data is None
    assert value.reason_code == "NO_SAVED_COMPLETED_DAILY_PRICE_FOR_MAPPING"
    assert value.cache_status is CacheStatus.MISS
    assert value.provider_call_cost == value.retry_count == 0
    assert len(c.database.statements) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "problem",
    [
        "disabled_mapping",
        "unvalidated_mapping",
        "mapping_new_exchange",
        "mapping_new_confirmation",
        "wrong_listing",
        "inactive_listing",
        "currency",
        "provider",
        "symbol",
        "additional_owner",
        "future_receipt",
        "source_after_receipt",
        "not_eod",
    ],
)
async def test_saved_price_cannot_cross_current_identity_or_time_boundary(saved_context, problem):
    c = saved_context
    if problem == "disabled_mapping":
        change(
            c, ProviderInstrumentMappingModel, c.request.mapping_id, status=MappingStatus.DISABLED
        )
    elif problem == "unvalidated_mapping":
        change(c, ProviderInstrumentMappingModel, c.request.mapping_id, validated_at=None)
    elif problem == "mapping_new_exchange":
        change(
            c,
            ProviderInstrumentMappingModel,
            c.request.mapping_id,
            provider_exchange_code="OTHER",
            updated_at=c.received + timedelta(seconds=1),
        )
    elif problem == "mapping_new_confirmation":
        change(
            c,
            ProviderInstrumentMappingModel,
            c.request.mapping_id,
            validated_at=c.received + timedelta(seconds=1),
        )
    elif problem == "wrong_listing":
        change(c, DailyPriceModel, c.price_id, listing_id=uuid4())
    elif problem == "inactive_listing":
        change(c, ListingModel, c.request.listing_id, lifecycle_status=LifecycleStatus.INACTIVE)
    elif problem == "not_eod":
        with c.database.engine.begin() as connection:
            connection.execute(text("UPDATE daily_prices SET price_type = 'INTRADAY'"))
    else:
        updates = {
            "currency": {"currency": "USD"},
            "provider": {"provider": MarketDataProvider.FRANKFURT_QUOTES},
            "symbol": {"provider_symbol": "OTHER"},
            "additional_owner": {"market_data_instrument_id": uuid4()},
            "future_receipt": {"retrieved_at": c.now + timedelta(seconds=1)},
            "source_after_receipt": {"source_updated_at": c.received + timedelta(seconds=1)},
        }
        change(c, DailyPriceModel, c.price_id, **updates[problem])
    value = await SavedDailyPriceReader(
        c.database, now=lambda: c.now
    ).get_latest_completed_daily_price(c.request)
    assert value.data is None
    assert value.provider_call_cost == 0


@pytest.mark.asyncio
async def test_saved_quality_is_disclosed_and_never_promoted_to_valid(saved_context):
    c = saved_context
    change(c, DailyPriceModel, c.price_id, quality_status=QualityStatus.SUSPICIOUS)
    value = await SavedDailyPriceReader(
        c.database, now=lambda: c.now
    ).get_latest_completed_daily_price(c.request)
    assert value.data is not None
    assert value.quality_status is value.data.quality_status is QualityStatus.SUSPICIOUS


@pytest.mark.asyncio
@pytest.mark.parametrize("surface", ["health", "positions"])
@pytest.mark.parametrize("has_saved", [True, False])
async def test_api_health_composition_never_calls_active_daily_provider(
    saved_context, monkeypatch, surface, has_saved
):
    operational = importlib.import_module("app.features.operational_workspace.api.router")
    monitoring = importlib.import_module("app.features.position_monitoring.api.router")
    c = saved_context
    if not has_saved:
        with Session(c.database.engine) as session:
            session.delete(session.get(DailyPriceModel, c.price_id))
            session.commit()
    subject = MonitoringSubject(
        c.request.workspace_id,
        c.position_id,
        c.trade_id,
        c.request.listing_id,
        c.request.mapping_id,
        "SYN.XETRA",
        (),
    )
    monkeypatch.setattr(
        health_module,
        "SqlAlchemyMonitoringSubjectReader",
        lambda session: SimpleNamespace(
            list_resolutions=AsyncMock(
                return_value=(MonitoringSubjectResolution(c.position_id, subject),)
            )
        ),
    )
    provider = AsyncMock(side_effect=AssertionError("A display GET must never call EODHD"))
    container = ApplicationContainer(
        settings=Settings(_env_file=None, environment="test"),
        database=c.database,
        eodhd=SimpleNamespace(adapter=SimpleNamespace(get_latest_completed_daily_price=provider)),
    )
    seen_health = []

    class Snapshot:
        def __init__(self, session, *, health_reader, valuation_reader):
            self._health = health_reader

        async def list_positions(self, *, workspace_id):
            seen_health.append(await self._health(c.trade_id))
            return ()

    monkeypatch.setattr(operational, "OperationalPositionSnapshotService", Snapshot)
    app = FastAPI()
    app.include_router(monitoring.router if surface == "health" else operational.router)
    app.dependency_overrides[get_container] = lambda: container

    async def session_dependency():
        async with c.database.session_context() as session:
            yield session

    app.dependency_overrides[get_database_session] = session_dependency
    url = (
        f"/api/v1/position-monitoring/trades/{c.trade_id}/health"
        if surface == "health"
        else "/api/v1/operational-workspace/positions"
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(url)
    assert response.status_code == 200
    status = response.json()["status"] if surface == "health" else seen_health[0].status
    assert status == ("OK" if has_saved else "MISSING")
    provider.assert_not_awaited()


@pytest.mark.asyncio
async def test_passive_reader_does_not_require_a_configured_provider(saved_context):
    from app.features.operational_workspace.api.router import _health_service

    c = saved_context
    container = ApplicationContainer(
        settings=Settings(_env_file=None, environment="test"), database=c.database
    )
    value = await _health_service(container)._market_data.get_latest_completed_daily_price(
        c.request
    )
    assert value.data is not None
    assert value.provider_call_cost == 0
