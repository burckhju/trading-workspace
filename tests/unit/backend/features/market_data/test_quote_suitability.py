"""One stored observation has deliberately different purpose-specific verdicts."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from tests.unit.backend.features.position_monitoring.test_hebeltrader_original_bid import (
    NOW,
    saved_example,
)
from tests.unit.backend.features.position_monitoring.test_indicative_entry import (
    issuer_saved,
)
from tests.unit.backend.features.position_monitoring.test_indicative_entry_v2 import (
    delayed_saved,
)

from app.features.market_data.domain.enums import (
    CacheStatus,
    MarketDataCapability,
    MarketDataProvider,
    QualityStatus,
)
from app.features.market_data.domain.issuer_indications import ISSUER_INDICATIONS
from app.features.market_data.persistence.quote_identity import QuoteIdentity
from app.features.market_data.service.quote_suitability import (
    QuotePurpose,
    assess_display_quote,
    assess_indicative_rule_quote,
    assess_quote_suitability,
)
from app.features.market_data.service.types import MarketDataResult


def result_for(saved):
    return MarketDataResult(
        saved.quote,
        MarketDataProvider(saved.provider),
        MarketDataCapability.WARRANT_LISTING_QUOTE,
        uuid4(),
        saved.retrieved_at,
        CacheStatus.HIT,
        QualityStatus.VALID,
        (),
        0,
        0,
    )


def display(saved, **kwargs):
    identity = QuoteIdentity(
        saved.identity_key,
        saved.quote.provider_symbol,
        saved.quote.wkn,
        saved.route.currency,
        saved.quote.provider_exchange_code,
        saved.route.venue_mic,
        warrant_id=saved.route.warrant_id,
        warrant_listing_id=saved.route.warrant_listing_id,
    )
    return assess_display_quote(
        result_for(saved), identity=identity, provider=saved.provider, now=NOW, **kwargs
    )


def indicative_rule(saved, *, max_age_seconds=3600):
    identity = QuoteIdentity(
        saved.identity_key,
        saved.quote.provider_symbol,
        saved.quote.wkn,
        saved.route.currency,
        saved.quote.provider_exchange_code,
        saved.route.venue_mic,
        warrant_id=saved.route.warrant_id,
        warrant_listing_id=saved.route.warrant_listing_id,
    )
    return assess_indicative_rule_quote(
        result_for(saved),
        identity=identity,
        provider=saved.provider,
        now=NOW,
        max_age_seconds=max_age_seconds,
    )


@pytest.mark.parametrize("reference_type", ["LAST_TRADE", "PREVIOUS_CLOSE"])
def test_reference_is_valuation_only_and_not_a_qualified_bid(
    reference_type,
):
    saved = delayed_saved(age=60)
    saved = replace(
        saved,
        quote=replace(
            saved.quote,
            bid=None,
            ask=None,
            reference_price=Decimal("2.20"),
            reference_price_type=reference_type,
            original_evidence=None,
        ),
    )
    rule = indicative_rule(saved)
    assert not rule.eligible and rule.bid is None
    assert rule.reasons == ("WARRANT_RULE_BID_REQUIRED",)
    assert display(saved).reasons == ("WARRANT_BID_MISSING",)
    for purpose in (QuotePurpose.INDICATIVE_ENTRY_V2, QuotePurpose.ORIGINAL_BID):
        assert not assess_quote_suitability(saved, purpose=purpose, now=NOW).eligible


@pytest.mark.parametrize("provider", ["JPMORGAN", "MORGAN_STANLEY"])
@pytest.mark.parametrize("age", [120, 300, 301])
def test_indicative_rule_requires_source_clock_even_with_a_recent_receipt(provider, age):
    saved = issuer_saved(provider=provider, age=age)
    result = indicative_rule(saved)
    assert not result.eligible
    assert result.reasons == ("WARRANT_RULE_SOURCE_TIME_REQUIRED",)
    assert result.observed_at is None
    assert result.retrieved_at == saved.retrieved_at
    assert result.time_basis == "ORIGINAL_TIME_UNKNOWN"
    assert not display(saved).eligible


@pytest.mark.asyncio
async def test_acquisition_passes_over_a_stored_reference_for_a_recent_bid():
    from tests.unit.backend.features.market_data.test_targeted_quote_acquisition import Resolver

    from app.features.market_data.service.quote_acquisition import (
        QuoteAcquisitionRoute,
        TargetedQuoteAcquisition,
    )

    newer = delayed_saved(age=60)
    saved = replace(
        newer,
        quote=replace(
            newer.quote,
            bid=None,
            ask=None,
            reference_price=Decimal("2.20"),
            reference_price_type="LAST_TRADE",
            original_evidence=None,
        ),
    )
    stored = Resolver({saved.provider: result_for(saved)})
    active = Resolver({newer.provider: result_for(newer)})

    async def qualify(_route, result, _now):
        return indicative_rule(replace(saved, quote=result.data))

    result = await TargetedQuoteAcquisition(
        stored=stored, active=active, clock=lambda: NOW
    ).acquire(
        workspace_id=uuid4(),
        purpose=QuotePurpose.INDICATIVE_RULE.value,
        routes=(
            QuoteAcquisitionRoute(
                saved.provider,
                saved.route.warrant_listing_id,
                saved.route.currency,
                saved.identity_key,
            ),
        ),
        qualify=qualify,
    )
    assert result.status == "USABLE" and not result.from_store
    assert result.bid == newer.quote.bid and result.reference_price_type == "BID"
    assert len(active.calls) == 1


def test_retained_delayed_bid_inside_age_budget_is_valuation_only():
    saved = delayed_saved(age=1000)
    assert indicative_rule(saved).eligible
    quote = replace(saved.quote, retained=True, refresh_error="WARRANT_NO_QUOTE_RETURNED")
    verdict = indicative_rule(replace(saved, quote=quote))
    assert not verdict.eligible and verdict.reasons == ("WARRANT_QUOTE_REFRESH_FAILED",)
    assert verdict.bid == saved.quote.bid and verdict.observed_at == saved.quote.observed_at


@pytest.mark.parametrize("age", [1200, 1201])
def test_confirmed_delayed_bid_must_be_inside_rule_age_budget(age):
    saved = delayed_saved(age=age)
    result = indicative_rule(saved, max_age_seconds=1200)
    assert result.eligible is (age <= 1200)
    assert result.observed_at == saved.quote.observed_at


@pytest.mark.parametrize("age", [900, 1800, 1801, 3600, 3601])
def test_same_delayed_bid_has_distinct_display_review_and_original_eligibility(age):
    saved = delayed_saved(age=age)
    value = display(saved)
    assert value.eligible is (age <= 3600)
    v2 = assess_quote_suitability(saved, purpose=QuotePurpose.INDICATIVE_ENTRY_V2, now=NOW)
    assert v2.eligible is (age <= 1800)
    assert v2.observed_at == saved.quote.observed_at
    assert v2.time_basis == "SHARED_QUOTE_TIME"
    assert not assess_quote_suitability(
        saved, purpose=QuotePurpose.INDICATIVE_ENTRY_V1, now=NOW
    ).eligible
    strict = assess_quote_suitability(saved, purpose=QuotePurpose.ORIGINAL_BID, now=NOW)
    assert not strict.eligible
    assert strict.reasons == ("ORIGINAL_BID_SIDE_TIME_MISSING",)
    assert strict.observed_at is None


def test_original_bid_uses_separate_side_clock_instead_of_shared_ask_or_receipt():
    saved = saved_example(bid_age=timedelta(seconds=899))
    saved = replace(saved, quote=replace(saved.quote, observed_at=NOW - timedelta(hours=2)))
    assert not display(saved).eligible
    strict = assess_quote_suitability(saved, purpose=QuotePurpose.ORIGINAL_BID, now=NOW)
    assert strict.eligible
    assert strict.observed_at == saved.quote.original_evidence.bid.observed_at
    assert strict.time_basis == "ORIGINAL_BID_TIME"
    assert strict.retrieved_at == NOW


def test_provider_age_budget_is_not_extended_by_later_reception():
    saved = delayed_saved(age=601)
    saved = replace(saved, quote=replace(saved.quote, max_quote_age_seconds=600))
    assert display(saved).reasons == ("WARRANT_QUOTE_STALE",)
    assert display(saved, max_age_seconds=300).reasons == ("WARRANT_QUOTE_STALE",)


@pytest.mark.parametrize("provider", ["JPMORGAN", "MORGAN_STANLEY"])
def test_unknown_original_time_keeps_existing_confirmed_issuer_receipt_contract(
    provider,
):
    saved = issuer_saved(provider=provider, age=120)
    review = assess_quote_suitability(
        saved,
        purpose=QuotePurpose.INDICATIVE_ENTRY_V2,
        now=NOW,
        selection_policy=ISSUER_INDICATIONS[provider][2],
    )
    assert review.eligible
    assert review.observed_at is None
    assert review.retrieved_at == saved.retrieved_at
    assert review.time_basis == "ORIGINAL_TIME_UNKNOWN"
    assert not assess_quote_suitability(
        saved,
        purpose=QuotePurpose.INDICATIVE_ENTRY_V2,
        now=NOW,
        selection_policy="UNCONFIRMED",
    ).eligible
    assert not assess_quote_suitability(saved, purpose=QuotePurpose.ORIGINAL_BID, now=NOW).eligible


@pytest.mark.parametrize(
    "change",
    [
        {"provider_symbol": "DE000AA00010"},
        {"warrant_listing_id": uuid4()},
        {"currency": "USD"},
        {"venue_mic": "MUNC"},
        {"provider_exchange_code": "MUNC"},
    ],
)
def test_current_bid_cannot_replace_the_verified_identity(change):
    saved = delayed_saved(age=60)
    identity = QuoteIdentity(
        saved.identity_key,
        saved.quote.provider_symbol,
        saved.quote.wkn,
        saved.route.currency,
        saved.quote.provider_exchange_code,
        saved.route.venue_mic,
        warrant_listing_id=saved.route.warrant_listing_id,
    )
    result = result_for(replace(saved, quote=replace(saved.quote, **change)))
    value = assess_display_quote(result, identity=identity, provider=saved.provider, now=NOW)
    assert value.reasons == ("WARRANT_QUOTE_IDENTITY_MISMATCH",)


def test_reference_and_recent_receipt_do_not_qualify_a_display_bid():
    saved = delayed_saved(age=60)
    saved = replace(
        saved,
        quote=replace(
            saved.quote,
            bid=None,
            ask=None,
            reference_price=Decimal("1.23"),
            reference_price_type="LAST_TRADE",
        ),
    )
    assert display(saved).reasons == ("WARRANT_BID_MISSING",)
    original = saved_example(bid_age=timedelta(seconds=901))
    assert assess_quote_suitability(
        original, purpose=QuotePurpose.ORIGINAL_BID, now=NOW
    ).reasons == ("ORIGINAL_BID_TOO_OLD",)


@pytest.mark.parametrize("missing", ["route", "provenance", "identity_key"])
def test_strict_qualification_requires_real_bound_owner_evidence(missing):
    saved = replace(saved_example(), **{missing: None})
    assert assess_quote_suitability(saved, purpose=QuotePurpose.ORIGINAL_BID, now=NOW).reasons == (
        "SAVED_QUOTE_BINDING_OR_PROVENANCE_MISSING",
    )
