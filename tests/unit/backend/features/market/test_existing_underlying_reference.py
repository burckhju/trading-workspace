"""Exact identity recovery does not create, reactivate or guess an underlying."""

from dataclasses import replace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from tests.unit.backend.features.market.test_rest_api import settings
from tests.unit.backend.features.market.test_service_layer import (
    AUDIT_1,
    AUDIT_2,
    LISTING_ID,
    NOW,
    UNDERLYING_ID,
    VENUE_ID,
    WORKSPACE_ID,
    FakeUow,
    create_command,
    service,
)

from app.features.market.api.dependencies import get_underlying_service
from app.features.market.api.dtos import underlying_summary_response
from app.features.market.api.errors import translate_market_error
from app.features.market.domain.enums import LifecycleStatus, UnderlyingType
from app.features.market.persistence.models import ListingModel, UnderlyingModel
from app.features.market.service.errors import DuplicateIsin, DuplicateMarketTicker, DuplicateWkn
from app.features.market.service.types import SearchUnderlyings
from app.main import create_application


def existing(
    *,
    underlying_id: UUID = UNDERLYING_ID,
    workspace_id: UUID = WORKSPACE_ID,
    isin: str | None = "DE0007236101",
    wkn: str | None = "723610",
    status: LifecycleStatus = LifecycleStatus.ACTIVE,
) -> UnderlyingModel:
    return UnderlyingModel(
        id=underlying_id,
        workspace_id=workspace_id,
        type="STOCK",
        name="Synthetic shared name",
        isin=isin,
        wkn=wkn,
        lifecycle_status=status,
        quality_status="DRAFT",
        version=1,
        created_at=NOW,
        updated_at=NOW,
        data_origin="MANUAL",
        listings=[],
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("status", list(LifecycleStatus))
@pytest.mark.parametrize("identifier", ["isin", "wkn"])
async def test_exact_duplicate_returns_original_id_without_mutation(identifier, status) -> None:
    uow = FakeUow()
    original = existing(status=status)
    uow.underlyings.items[original.id] = original
    command = replace(create_command(), name="Different supplied name")
    if identifier == "wkn":
        command = replace(command, isin=None)
    error_type = DuplicateIsin if identifier == "isin" else DuplicateWkn

    with pytest.raises(error_type) as caught:
        await service(uow, uuid4(), uuid4()).create(command)

    error = translate_market_error(caught.value)
    assert error.status_code == 409
    assert error.details[0].context == {"existing_underlying_id": str(original.id)}
    assert original.lifecycle_status == status
    assert list(uow.underlyings.items) == [original.id]
    assert uow.commits == 0
    assert not uow.audit_events.events


@pytest.mark.asyncio
@pytest.mark.parametrize("second_exists", [False, True])
async def test_conflicting_identifiers_never_offer_an_existing_id(second_exists: bool) -> None:
    uow = FakeUow()
    original = existing()
    uow.underlyings.items[original.id] = original
    if second_exists:
        other = existing(underlying_id=uuid4(), isin="US0378331005", wkn="865985")
        uow.underlyings.items[other.id] = other
    with pytest.raises(DuplicateIsin) as caught:
        await service(uow, uuid4(), uuid4()).create(replace(create_command(), wkn="865985"))
    error = translate_market_error(caught.value)
    assert error.details[0].context == {"identity_conflict": True}
    assert "Kennungen" in error.message
    assert "Stammdaten" in error.message
    assert uow.commits == 0


@pytest.mark.asyncio
async def test_same_name_and_foreign_workspace_do_not_supply_a_reuse_identity() -> None:
    uow = FakeUow()
    foreign = existing(workspace_id=uuid4())
    same_name = existing(underlying_id=uuid4(), isin=None, wkn=None)
    uow.underlyings.items = {foreign.id: foreign, same_name.id: same_name}
    result = await service(uow, uuid4(), LISTING_ID, AUDIT_1, AUDIT_2).create(
        replace(create_command(), name=same_name.name)
    )
    assert result.id not in {foreign.id, same_name.id}
    assert uow.commits == 1


@pytest.mark.asyncio
async def test_exact_venue_ticker_conflict_resolves_its_existing_owner() -> None:
    uow = FakeUow()
    original = existing(isin=None, wkn=None)
    uow.underlyings.items[original.id] = original
    listing = ListingModel(
        id=LISTING_ID,
        workspace_id=WORKSPACE_ID,
        underlying_id=original.id,
        trading_venue_id=VENUE_ID,
        ticker="SIE",
        currency_code="EUR",
        lifecycle_status=LifecycleStatus.INACTIVE,
        is_primary=False,
        version=1,
        created_at=NOW,
        updated_at=NOW,
    )
    uow.listings.items[listing.id] = listing
    with pytest.raises(DuplicateMarketTicker) as caught:
        await service(uow, uuid4(), uuid4()).create(replace(create_command(None), wkn=None))
    error = translate_market_error(caught.value)
    assert error.details[0].context == {"existing_underlying_id": str(original.id)}
    assert uow.commits == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("conflict", ["listing_owner", "type"])
async def test_conflicting_listing_owner_or_type_does_not_offer_reuse(conflict: str) -> None:
    uow = FakeUow()
    original = existing()
    uow.underlyings.items[original.id] = original
    command = create_command()
    if conflict == "type":
        command = replace(command, type=UnderlyingType.ETF)
    else:
        uow.listings.items[LISTING_ID] = ListingModel(
            id=LISTING_ID,
            workspace_id=WORKSPACE_ID,
            underlying_id=uuid4(),
            trading_venue_id=VENUE_ID,
            ticker="SIE",
        )
    with pytest.raises(DuplicateIsin) as caught:
        await service(uow, uuid4(), uuid4()).create(command)
    assert translate_market_error(caught.value).details[0].context == {"identity_conflict": True}


@pytest.mark.asyncio
@pytest.mark.parametrize("known_constraint", [False, True])
async def test_constraint_race_rereads_only_known_workspace_identity_conflicts(
    monkeypatch, known_constraint: bool
) -> None:
    uow = FakeUow()
    original = existing()
    uow.underlyings.items[original.id] = original
    constraint = "uq_underlyings_workspace_isin" if known_constraint else "unexpected_constraint"
    failure = IntegrityError("synthetic insert", {}, RuntimeError(constraint))
    application = service(uow)
    monkeypatch.setattr(application, "_create", AsyncMock(side_effect=failure))
    if known_constraint:
        with pytest.raises(DuplicateIsin) as caught:
            await application.create(create_command())
        assert translate_market_error(caught.value).details[0].context == {
            "existing_underlying_id": str(original.id)
        }
    else:
        with pytest.raises(IntegrityError) as caught:
            await application.create(create_command())
        assert caught.value is failure


@pytest.mark.asyncio
async def test_missing_race_owner_keeps_the_original_constraint_failure(monkeypatch) -> None:
    failure = IntegrityError("synthetic insert", {}, RuntimeError("uq_underlyings_workspace_isin"))
    application = service(FakeUow())
    monkeypatch.setattr(application, "_create", AsyncMock(side_effect=failure))
    with pytest.raises(IntegrityError) as caught:
        await application.create(create_command())
    assert caught.value is failure


@pytest.mark.parametrize("status", list(LifecycleStatus))
def test_reference_eligibility_does_not_depend_on_quotes_listings_or_quality(status) -> None:
    result = underlying_summary_response(existing(status=status)).model_dump(mode="json")
    assert result["primary_listing"] is None
    eligibility = result["reference_eligibility"]
    assert eligibility["eligible"] is (status is LifecycleStatus.ACTIVE)
    if status is LifecycleStatus.INACTIVE:
        assert eligibility["code"] == "UNDERLYING_INACTIVE"
        assert "deaktiviert" in eligibility["reason"]
        assert "Stammdaten" in eligibility["next_step"]
    else:
        assert eligibility == {"eligible": True, "code": None, "reason": None, "next_step": None}


@pytest.mark.parametrize("conflicting", [False, True])
def test_http_duplicate_contract_carries_only_safe_existing_identity(conflicting: bool) -> None:
    application = create_application(settings())
    stub = AsyncMock()
    stub.create.side_effect = DuplicateIsin(
        "Synthetic conflict",
        field="isin",
        existing_underlying_id=UNDERLYING_ID,
        identity_conflict=conflicting,
    )
    application.dependency_overrides[get_underlying_service] = lambda: stub
    with TestClient(application) as client:
        response = client.post(
            "/api/v1/underlyings",
            json={
                "name": "Synthetic stock",
                "isin": "DE0007236101",
                "primary_listing": {
                    "trading_venue_id": str(VENUE_ID),
                    "ticker": "SYNTHETIC",
                    "currency_code": "EUR",
                },
            },
        )
    assert response.status_code == 409
    assert response.json()["code"] == "UNDERLYING_DUPLICATE_ISIN"
    assert response.json()["details"][0]["context"] == (
        {"identity_conflict": True}
        if conflicting
        else {"existing_underlying_id": str(UNDERLYING_ID)}
    )


def test_http_search_and_detail_describe_inactive_reference_without_hiding_it() -> None:
    application = create_application(settings())
    stub = AsyncMock()
    original = existing(status=LifecycleStatus.INACTIVE)
    stub.search.return_value = ([original], 1)
    stub.get.return_value = original
    application.dependency_overrides[get_underlying_service] = lambda: stub
    with TestClient(application) as client:
        search = client.get("/api/v1/underlyings?q=Synthetic&offset=0&limit=25")
        detail = client.get(f"/api/v1/underlyings/{original.id}")
    assert search.status_code == detail.status_code == 200
    item = search.json()["items"][0]
    assert item["id"] == str(original.id)
    assert item["reference_eligibility"] == detail.json()["reference_eligibility"]
    assert item["reference_eligibility"]["eligible"] is False
    assert "Stammdaten" in item["reference_eligibility"]["next_step"]
    assert stub.search.await_args.args[0].workspace_id == WORKSPACE_ID
    assert stub.search.await_args.args[0].lifecycle_status is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("query", "expected_isin", "expected_wkn"),
    [
        (" zz-0000000016 ", "ZZ0000000016", None),
        ("ZZ 0000000016", "ZZ0000000016", None),
        ("zz 00 01", None, "ZZ0001"),
        ("Synthetic shared name", None, None),
        ("ZZ0000000017", None, None),
    ],
)
async def test_identifier_search_uses_create_normalization_and_preserves_name_search(
    monkeypatch, query, expected_isin, expected_wkn
) -> None:
    uow = FakeUow()
    search = AsyncMock(return_value=[])
    count = AsyncMock(return_value=0)
    monkeypatch.setattr(uow.underlyings, "search", search)
    monkeypatch.setattr(uow.underlyings, "count_search", count)
    await service(uow).search(SearchUnderlyings(WORKSPACE_ID, query=query))
    for call in (search.await_args, count.await_args):
        assert call.args[0:2] == (WORKSPACE_ID, query)
        assert call.kwargs["exact_isin"] == expected_isin
        assert call.kwargs["exact_wkn"] == expected_wkn
