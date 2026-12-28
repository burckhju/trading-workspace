"""Synthetic listing attestations and real SQL, never provider downloads."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from tests.unit.backend.features.market_data import test_automatic_source_selection as fixtures

from app.features.market.persistence.models import CurrencyModel, TradingVenueModel, UnderlyingModel
from app.features.market_data.persistence.models import WarrantProviderMappingModel
from app.features.product.persistence.models import (
    WarrantListingModel,
    WarrantModel,
    WarrantTermsVersionModel,
)
from app.features.trade_plan.persistence import models as trade_plan_models  # noqa: F401
from app.tools.repair_warrant_listings import _issuer_matches, parse_evidence, repair, run

context = fixtures.context
selection_context = fixtures.selection_context
NOW = datetime(2025, 1, 1, tzinfo=UTC)
LEGACY_ROW = {
    "isin": "DE000AB12CD8",
    "underlying_isin": "DE0007164600",
    "issuer_name": "Test issuer",
    "mic": "XSTU",
    "trading_currency": "EUR",
    "source_url": (
        "https://www.boerse-stuttgart.de/en/products/leverage-products/warrants/stuttgart/ab12cd/"
    ),
    "last_trading_day": "2099-01-01",
}
ROW = {
    **LEGACY_ROW,
    "option_direction": "CALL",
    "strike": "1.00",
    "strike_currency_code": "USD",
    "ratio": "0.1",
}


def test_dz_bank_alias_requires_the_exact_legal_entity():
    full_name = "DZ BANK AG Deutsche Zentral-Genossenschaftsbank"
    assert _issuer_matches("DZ BANK AG", full_name)
    assert _issuer_matches(full_name, "DZ BANK AG")
    assert not _issuer_matches("DZ BANK", full_name)
    assert not _issuer_matches("DZ BANK AG London Branch", full_name)


@pytest.mark.parametrize("field", ["strike", "ratio"])
@pytest.mark.parametrize("value", [1, 0.1, None, "", "0", "-1", "1e2", "NaN", "Infinity", "0,1"])
def test_prices_and_ratios_require_positive_decimal_strings(field, value):
    with pytest.raises(ValueError):
        parse_evidence(json.dumps([{**ROW, field: value}]))


@pytest.mark.parametrize(
    "change",
    [
        {"mic": "XFRA"},
        {"trading_currency": "USD"},
        {"strike_currency_code": "usd"},
        {"option_direction": "LONG"},
        {"issuer_name": " "},
        {"isin": "DE000AB12CD9"},
        {"underlying_isin": "DE000AB12CD8"},
        {"source_url": ROW["source_url"].replace("ab12cd", "zzzzzz")},
        {"source_url": ROW["source_url"] + "?query"},
        {"unknown": "ignored"},
    ],
)
def test_invalid_batch_cannot_apply_partial_input(change):
    with pytest.raises(ValueError):
        parse_evidence(json.dumps([{**ROW, **change}]))
    with pytest.raises(ValueError):
        parse_evidence(json.dumps([ROW, {**ROW, **change}]))


@pytest.mark.asyncio
async def test_duplicates_and_unconfirmed_writes_fail_before_opening_database():
    with pytest.raises(ValueError):
        parse_evidence(json.dumps([ROW, ROW]))
    with pytest.raises(ValueError, match="CONFIRM_OFFICIAL"):
        await run(parse_evidence(json.dumps([ROW])), uuid4(), apply=True, confirmed=False)


class SessionAdapter(fixtures.SelectionSession):
    async def get(self, model, key, **kwargs):
        return self.session.get(model, key, **kwargs)


@pytest.mark.asyncio
async def test_add_only_missing_listing_for_matching_open_product(selection_context):
    c = selection_context
    engine = c.database.engine
    UnderlyingModel.__table__.create(engine)
    WarrantTermsVersionModel.__table__.create(engine)
    with Session(engine) as db:
        warrant = db.get(WarrantModel, c.warrant)
        warrant.isin = ROW["isin"]
        warrant.wkn = "AB12CD"
        db.get(TradingVenueModel, c.venue).mic = "XSTU"
        db.execute(delete(WarrantProviderMappingModel))
        db.execute(delete(WarrantListingModel))
        db.add(
            CurrencyModel(
                code="USD",
                name="US Dollar",
                minor_unit=2,
                is_active=True,
                reference_version="test",
                created_at=NOW,
                updated_at=NOW,
            )
        )
        db.add(
            UnderlyingModel(
                id=warrant.underlying_id,
                workspace_id=c.workspace,
                isin=ROW["underlying_isin"],
                name="Synthetic",
                type="STOCK",
                lifecycle_status="ACTIVE",
                quality_status="VERIFIED",
                data_origin="MANUAL",
                created_at=NOW,
                updated_at=NOW,
                version=1,
            )
        )
        db.add(
            WarrantTermsVersionModel(
                id=uuid4(),
                warrant_id=c.warrant,
                version_no=1,
                effective_from=NOW,
                option_direction="CALL",
                strike=1,
                strike_currency_code="USD",
                ratio=Decimal("0.1"),
                maturity_date=date(2099, 1, 15),
                created_at=NOW,
            )
        )
        db.commit()
        session = SessionAdapter(db)
        item = parse_evidence(json.dumps([ROW]))[0]
        legacy = parse_evidence(json.dumps([LEGACY_ROW]))[0]
        wrong = parse_evidence(json.dumps([dict(ROW, underlying_isin="DE000BASF111")]))[0]
        other = parse_evidence(json.dumps([dict(ROW, issuer_name="Other")]))[0]
        expired = parse_evidence(json.dumps([dict(ROW, last_trading_day="2000-01-01")]))[0]
        assert await repair(session, uuid4(), item, apply=True) == "ACTIVE_PRODUCT_NOT_FOUND"
        assert await repair(session, c.workspace, expired, apply=True) == "LAST_TRADING_DAY_REACHED"
        assert await repair(session, c.workspace, other, apply=True) == "ISSUER_CONFLICT"
        conflict = await repair(session, c.workspace, wrong, apply=True)
        assert conflict == "PRODUCT_OR_UNDERLYING_CONFLICT"
        for apply in (False, True):
            status = await repair(session, c.workspace, legacy, apply=apply)
            assert status == "TERMS_EVIDENCE_REQUIRED"
        for change, expected in [
            ({"last_trading_day": "2099-01-16"}, "CURRENT_TERMS_MISSING_OR_CONFLICTING"),
            ({"option_direction": "PUT"}, "OPTION_DIRECTION_CONFLICT"),
            ({"strike": "1.01"}, "STRIKE_CONFLICT"),
            ({"strike_currency_code": "EUR"}, "STRIKE_CURRENCY_CONFLICT"),
            ({"ratio": "10.0"}, "RATIO_RECIPROCAL_CONFLICT"),
            ({"ratio": "0.2"}, "RATIO_CONFLICT"),
        ]:
            candidate = parse_evidence(json.dumps([{**ROW, **change}]))[0]
            assert await repair(session, c.workspace, candidate, apply=True) == expected
        terms = db.scalars(select(WarrantTermsVersionModel)).one()
        assert terms.ratio == Decimal("0.1")
        terms.strike_currency_code = None
        db.commit()
        assert await repair(session, c.workspace, item, apply=True) == "STRIKE_CURRENCY_MISSING"
        terms.strike_currency_code = "USD"
        db.commit()
        assert await repair(session, c.workspace, item, apply=False) == "WOULD_ADD_LISTING"
        assert not db.new and db.scalar(select(WarrantListingModel)) is None
        assert await repair(session, c.workspace, item, apply=True) == "LISTING_ADDED"
        listing = db.scalars(select(WarrantListingModel)).one()
        assert listing.warrant_id == c.warrant and listing.symbol is None
        assert listing.quotation_currency_code == "EUR" and listing.trading_venue_id == c.venue
        listing.lifecycle_status = "INACTIVE"
        db.commit()
        preserved = await repair(session, c.workspace, legacy, apply=True)
        assert preserved == "EXISTING_LISTING_PRESERVED"
        assert db.scalars(select(WarrantListingModel)).one().lifecycle_status == "INACTIVE"
        assert db.scalar(select(WarrantProviderMappingModel)) is None
