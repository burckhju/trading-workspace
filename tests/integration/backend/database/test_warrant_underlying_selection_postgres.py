"""Synthetic PostgreSQL proof of search, identity recovery and warrant ownership."""

import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from tests.integration.backend.database.test_market_data_instrument_workspace_postgres import (
    _test_database_url,
)

from app.features.market.api.dtos import underlying_summary_response
from app.features.market.api.errors import translate_market_error
from app.features.market.domain.enums import LifecycleStatus
from app.features.market.persistence.models import (
    AuditEventModel,
    IssuerModel,
    ListingModel,
    TradingVenueModel,
    UnderlyingModel,
    WorkspaceModel,
)
from app.features.market.persistence.repositories import SqlAlchemyUnderlyingRepository
from app.features.market.service.errors import DuplicateIsin
from app.features.market.service.service import UnderlyingService
from app.features.market.service.types import (
    Actor,
    CreateListing,
    CreateUnderlying,
    SearchUnderlyings,
)
from app.features.market.service.unit_of_work import SqlAlchemyMarketUnitOfWork
from app.features.product.domain.models import OptionDirection
from app.features.product.persistence.models import WarrantModel
from app.features.product.service.application import WarrantService
from app.features.product.service.errors import InactiveWarrantReference, WarrantServiceError

TARGET_ISIN = "ZZ0000000016"


def stock(workspace, name, *, isin=None, wkn=None, status=LifecycleStatus.ACTIVE):
    now = datetime.now(UTC)
    return UnderlyingModel(
        id=uuid4(),
        workspace_id=workspace,
        name=name,
        type="STOCK",
        isin=isin,
        wkn=wkn,
        lifecycle_status=status,
        quality_status="DRAFT",
        version=1,
        created_at=now,
        updated_at=now,
        data_origin="MANUAL",
    )


@pytest.mark.asyncio
async def test_search_beyond_first_page_reuses_original_without_listing_or_quote_source():
    engine = create_async_engine(_test_database_url())
    workspace, foreign_workspace, issuer_id = uuid4(), uuid4(), uuid4()
    target = stock(workspace, "Z Synthetic no-listing stock", isin=TARGET_ISIN, wkn="ZZ0001")
    blocked = stock(workspace, "B Synthetic blocked", status=LifecycleStatus.INACTIVE)
    twins = [stock(workspace, "M Synthetic equal name", wkn=f"ZZ000{x}") for x in (2, 3)]
    foreign = stock(foreign_workspace, target.name, isin=TARGET_ISIN, wkn="ZZ0001")
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:

                @asynccontextmanager
                async def session_context():
                    async with AsyncSession(
                        bind=connection,
                        expire_on_commit=False,
                        join_transaction_mode="create_savepoint",
                    ) as session:
                        yield session

                async with session_context() as session:
                    now = datetime.now(UTC)
                    session.add_all(
                        [
                            WorkspaceModel(
                                id=workspace, name="Synthetic selection", created_at=now
                            ),
                            WorkspaceModel(
                                id=foreign_workspace, name="Synthetic foreign", created_at=now
                            ),
                            IssuerModel(
                                id=issuer_id,
                                legal_name="Synthetic warrant issuer",
                                display_name="Synthetic warrant issuer",
                                is_active=True,
                                version=1,
                                created_at=now,
                                updated_at=now,
                            ),
                        ]
                    )
                    await session.flush()
                    session.add_all(
                        [stock(workspace, f"A Synthetic filler {i:03d}") for i in range(101)]
                        + [target, blocked, *twins, foreign]
                    )
                    await session.commit()
                    venue_id = await session.scalar(
                        select(TradingVenueModel.id).where(TradingVenueModel.mic == "XETR")
                    )
                    assert venue_id is not None

                async with session_context() as session:
                    service = UnderlyingService(SqlAlchemyMarketUnitOfWork(session))
                    first, total = await service.search(
                        SearchUnderlyings(
                            workspace, lifecycle_status=LifecycleStatus.ACTIVE, limit=100
                        )
                    )
                    assert total == 104
                    assert len(first) == 100
                    assert target.id not in {item.id for item in first}
                    second, total_again = await service.search(
                        SearchUnderlyings(
                            workspace,
                            lifecycle_status=LifecycleStatus.ACTIVE,
                            offset=100,
                            limit=100,
                        )
                    )
                    assert total_again == total
                    assert target.id in {item.id for item in second}
                    for query in (
                        target.name.lower(),
                        TARGET_ISIN.lower(),
                        "zz0001",
                        "ZZ 0000000016",
                        "ZZ-0000000016",
                        "zz 00 01",
                    ):
                        found, count = await service.search(
                            SearchUnderlyings(workspace, query=query)
                        )
                        assert count == 1
                        assert [item.id for item in found] == [target.id]
                        response = underlying_summary_response(found[0]).model_dump(mode="json")
                        assert response["primary_listing"] is None
                        assert response["reference_eligibility"]["eligible"] is True
                    equal_names, count = await service.search(
                        SearchUnderlyings(workspace, query="M Synthetic equal name")
                    )
                    assert count == 2
                    assert {item.id for item in equal_names} == {item.id for item in twins}
                    unavailable, count = await service.search(
                        SearchUnderlyings(workspace, query="B Synthetic blocked")
                    )
                    assert count == 1
                    assert not underlying_summary_response(unavailable[0]).model_dump()[
                        "reference_eligibility"
                    ]["eligible"]
                    filtered, count = await service.search(
                        SearchUnderlyings(workspace, query=TARGET_ISIN, trading_venue_id=venue_id)
                    )
                    assert not filtered and count == 0

                async with session_context() as session:
                    service = UnderlyingService(SqlAlchemyMarketUnitOfWork(session))
                    with pytest.raises(DuplicateIsin) as duplicate:
                        await service.create(
                            CreateUnderlying(
                                workspace_id=workspace,
                                actor=Actor(None, "Synthetic user"),
                                name="A new name does not override exact identity",
                                isin="ZZ 0000000016",
                                wkn="zz0001",
                                primary_listing=CreateListing(venue_id, "SYNTHETIC", "EUR"),
                            )
                        )
                    assert translate_market_error(duplicate.value).details[0].context == {
                        "existing_underlying_id": str(target.id)
                    }

                async with session_context() as session:
                    product = await WarrantService(session).create(
                        workspace,
                        issuer_id=issuer_id,
                        underlying_id=target.id,
                        display_name="Synthetic persisted warrant",
                        isin=None,
                        wkn="ZZ9001",
                        option_direction=OptionDirection.CALL,
                        strike=Decimal("100"),
                        maturity_date=date(2030, 1, 1),
                        ratio=Decimal("0.1"),
                    )
                    product_id = product.id

                # A separate session reloads persisted ownership, not a cached ORM object.
                async with session_context() as session:
                    reloaded = await WarrantService(session).get(workspace, product_id)
                    assert reloaded.underlying_id == target.id
                    assert (
                        await session.scalar(
                            select(func.count())
                            .select_from(UnderlyingModel)
                            .where(UnderlyingModel.workspace_id == workspace)
                        )
                        == 105
                    )
                    assert (
                        await session.scalar(
                            select(func.count())
                            .select_from(ListingModel)
                            .where(ListingModel.workspace_id == workspace)
                        )
                        == 0
                    )
                    assert (
                        await session.scalar(
                            select(UnderlyingModel.lifecycle_status).where(
                                UnderlyingModel.id == blocked.id
                            )
                        )
                        is LifecycleStatus.INACTIVE
                    )
                    with pytest.raises(InactiveWarrantReference, match="deaktiviert"):
                        await WarrantService(session)._require_references(
                            workspace, issuer_id, blocked.id
                        )
                    with pytest.raises(WarrantServiceError, match="workspace"):
                        await WarrantService(session)._require_references(
                            workspace, issuer_id, foreign.id
                        )
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_two_real_concurrent_creators_keep_one_identity_and_offer_exact_reuse(monkeypatch):
    engine = create_async_engine(_test_database_url())
    workspace = uuid4()
    barrier = asyncio.Barrier(2)
    waited = set()
    original_find = SqlAlchemyUnderlyingRepository.find_by_isin

    async def synchronized_find(repository, workspace_id, isin):
        result = await original_find(repository, workspace_id, isin)
        if workspace_id == workspace and repository not in waited:
            waited.add(repository)
            await barrier.wait()
        return result

    try:
        async with AsyncSession(engine) as session:
            session.add(
                WorkspaceModel(
                    id=workspace, name="Synthetic identity race", created_at=datetime.now(UTC)
                )
            )
            await session.commit()
            venue_id = await session.scalar(
                select(TradingVenueModel.id).where(TradingVenueModel.mic == "XETR")
            )
            assert venue_id is not None
        monkeypatch.setattr(SqlAlchemyUnderlyingRepository, "find_by_isin", synchronized_find)

        async def create(index):
            async with AsyncSession(engine, expire_on_commit=False) as session:
                service = UnderlyingService(SqlAlchemyMarketUnitOfWork(session))
                try:
                    return await service.create(
                        CreateUnderlying(
                            workspace_id=workspace,
                            actor=Actor(None, "Synthetic user"),
                            name="Synthetic racing stock",
                            isin=TARGET_ISIN,
                            primary_listing=CreateListing(venue_id, f"SYNTHETIC{index}", "EUR"),
                        )
                    )
                except DuplicateIsin as error:
                    return error

        results = await asyncio.gather(create(1), create(2))
        created = [item for item in results if isinstance(item, UnderlyingModel)]
        conflicts = [item for item in results if isinstance(item, DuplicateIsin)]
        assert len(created) == len(conflicts) == 1
        assert translate_market_error(conflicts[0]).details[0].context == {
            "existing_underlying_id": str(created[0].id)
        }
        async with AsyncSession(engine) as session:
            assert (
                await session.scalar(
                    select(func.count())
                    .select_from(UnderlyingModel)
                    .where(UnderlyingModel.workspace_id == workspace)
                )
                == 1
            )
            assert (
                await session.scalar(
                    select(func.count())
                    .select_from(ListingModel)
                    .where(ListingModel.workspace_id == workspace)
                )
                == 1
            )
    finally:
        async with AsyncSession(engine) as session:
            for model in (
                WarrantModel,
                AuditEventModel,
                ListingModel,
                UnderlyingModel,
                WorkspaceModel,
            ):
                scope = (
                    model.id == workspace
                    if model is WorkspaceModel
                    else model.workspace_id == workspace
                )
                await session.execute(delete(model).where(scope))
            await session.commit()
        await engine.dispose()
