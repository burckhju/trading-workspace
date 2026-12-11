"""Purpose-specific quote eligibility, without fetching or granting execution rights.

Current display bids and the existing review/original-BID contracts have different
requirements. The strict contracts consume actual owner-read saved evidence; this
module never manufactures a confirmed source selection or stored provenance.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from app.features.market_data.domain.enums import MarketDataCapability, QualityStatus
from app.features.market_data.domain.issuer_indications import issuer_indication_error
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.domain.risk_evidence import SavedQuoteEvidence
from app.features.market_data.persistence.quote_identity import QuoteIdentity
from app.features.market_data.service.types import MarketDataResult
from app.features.position_monitoring.domain.hebeltrader_original_bid import (
    assess_original_bid,
)
from app.features.position_monitoring.domain.indicative_entry import (
    qualify_review_quote,
)
from app.features.position_monitoring.domain.indicative_policy import (
    V1_POLICY,
    V2_POLICY,
)


class QuotePurpose(StrEnum):
    INDICATIVE_DISPLAY = "INDICATIVE_DISPLAY"
    INDICATIVE_RULE = "INDICATIVE_RULE"
    INDICATIVE_ENTRY_V1 = "INDICATIVE_ENTRY_V1"
    INDICATIVE_ENTRY_V2 = "INDICATIVE_ENTRY_V2"
    ORIGINAL_BID = "ORIGINAL_BID"


@dataclass(frozen=True, slots=True)
class QuoteSuitability:
    eligible: bool
    reasons: tuple[str, ...]
    observed_at: datetime | None = None
    retrieved_at: datetime | None = None
    time_basis: str | None = None
    bid: Decimal | None = None
    currency: str | None = None
    reference_price: Decimal | None = None
    reference_price_type: str | None = None

    @property
    def reason(self) -> str:
        return self.reasons[0] if self.reasons else "QUOTE_SUITABLE_FOR_PURPOSE"


def _transport_problem(
    result: MarketDataResult[WarrantQuoteSnapshot | None],
    *,
    identity: QuoteIdentity,
    provider: str,
    now: datetime,
) -> str | None:
    if now.utcoffset() is None:
        raise ValueError("QUOTE_SUITABILITY_CLOCK_OR_AGE_INVALID")
    quote = result.data
    if quote is None:
        return result.reason_code or "WARRANT_BID_MISSING"
    if result.quality_status is not QualityStatus.VALID:
        return "WARRANT_QUOTE_QUALITY_INVALID"
    if (
        result.capability is not MarketDataCapability.WARRANT_LISTING_QUOTE
        or result.provider.value != provider
        or quote.warrant_listing_id != identity.warrant_listing_id
        or quote.provider_symbol != identity.isin
        or quote.provider_exchange_code != identity.exchange
        or quote.currency != identity.currency
        or (quote.isin is not None and quote.isin != identity.isin)
        or (quote.wkn is not None and identity.wkn is not None and quote.wkn != identity.wkn)
        or (quote.venue_mic is not None and quote.venue_mic != identity.mic)
    ):
        return "WARRANT_QUOTE_IDENTITY_MISMATCH"
    if (
        result.retrieved_at.utcoffset() is None
        or result.retrieved_at > now
        or (
            quote.observed_at is not None
            and (quote.observed_at.utcoffset() is None or quote.observed_at > result.retrieved_at)
        )
        or (
            quote.assessed_at is not None
            and (
                quote.assessed_at.utcoffset() is None
                or not result.retrieved_at <= quote.assessed_at <= now
            )
        )
    ):
        return "WARRANT_QUOTE_TIME_INCONSISTENT"
    if quote.refresh_error or quote.retained:
        return "WARRANT_QUOTE_REFRESH_FAILED"
    return None


def assess_display_quote(
    result: MarketDataResult[WarrantQuoteSnapshot | None],
    *,
    identity: QuoteIdentity,
    provider: str,
    now: datetime,
    max_age_seconds: int = 3600,
) -> QuoteSuitability:
    """Qualify a current display BID; old/reference values remain displayable."""
    if max_age_seconds < 0:
        raise ValueError("QUOTE_SUITABILITY_CLOCK_OR_AGE_INVALID")
    problem = _transport_problem(result, identity=identity, provider=provider, now=now)
    quote = result.data
    reasons: tuple[str, ...]
    if problem:
        reasons = (problem,)
    elif quote is None or quote.bid is None:
        reasons = ("WARRANT_BID_MISSING",)
    elif not quote.bid.is_finite() or quote.bid < 0:
        reasons = ("WARRANT_BID_INVALID",)
    elif quote.observed_at is None:
        reasons = ("QUOTE_TIMESTAMP_UNKNOWN",)
    else:
        maximum_age = min(
            max_age_seconds,
            (
                quote.max_quote_age_seconds
                if quote.max_quote_age_seconds is not None
                else max_age_seconds
            ),
        )
        reasons = (
            ("WARRANT_QUOTE_STALE",)
            if (now - quote.observed_at).total_seconds() > maximum_age
            else ()
        )
    return QuoteSuitability(
        not reasons,
        reasons,
        quote.observed_at if quote else None,
        result.retrieved_at,
        (
            quote.quote_time_basis or ("SOURCE_QUOTE_TIME" if quote.observed_at else None)
            if quote
            else None
        ),
        quote.bid if quote else None,
        quote.currency if quote else None,
    )


def assess_indicative_rule_quote(
    result: MarketDataResult[WarrantQuoteSnapshot | None],
    *,
    identity: QuoteIdentity,
    provider: str,
    now: datetime,
    selection_status: str | None,
    selection_policy: str | None,
) -> QuoteSuitability:
    """Preserve the existing indicative rule input contract.

    The rule owner checks its confirmed instrument/currency before acquisition.
    Its reference-price and age semantics remain unchanged; the stricter display
    BID/review/original-BID purposes do not inherit this permission. An issuer
    indication without original UTC time still needs the exact confirmed contract
    and its existing 300-second receipt limit.
    """
    problem = _transport_problem(result, identity=identity, provider=provider, now=now)
    quote = result.data
    reference = (quote.bid if quote.bid is not None else quote.reference_price) if quote else None
    price_type = ("BID" if quote.bid is not None else quote.reference_price_type) if quote else None
    if not problem and (reference is None or not reference.is_finite() or reference <= 0):
        problem = "WARRANT_REFERENCE_PRICE_MISSING_OR_INVALID"
    if not problem and quote is not None and quote.observed_at is None:
        problem = issuer_indication_error(
            provider=provider,
            quote_provider=result.provider.value,
            source_mode=quote.source_mode,
            time_basis=quote.quote_time_basis,
            selection_status=selection_status,
            selection_policy=selection_policy,
            exchange=quote.provider_exchange_code,
            provider_identity=quote.provider_symbol,
            isin=quote.isin,
            time_text=quote.quote_time_text,
            bid=quote.bid,
            reference_price=reference,
            reference_price_type=price_type,
            retained=quote.retained,
            refresh_error=quote.refresh_error,
            received_at=result.retrieved_at,
            now=now,
        )
    return QuoteSuitability(
        not problem,
        (problem,) if problem else (),
        quote.observed_at if quote else None,
        result.retrieved_at,
        "SOURCE_QUOTE_TIME" if quote and quote.observed_at else "ORIGINAL_TIME_UNKNOWN",
        quote.bid if quote else None,
        quote.currency if quote else None,
        reference,
        price_type,
    )


def assess_quote_suitability(
    saved: SavedQuoteEvidence,
    *,
    purpose: QuotePurpose,
    now: datetime,
    selection_policy: str | None = None,
) -> QuoteSuitability:
    """Reuse the original consumer's eligibility with genuine persisted evidence."""
    if now.utcoffset() is None:
        raise ValueError("QUOTE_SUITABILITY_CLOCK_INVALID")
    if purpose in {QuotePurpose.INDICATIVE_DISPLAY, QuotePurpose.INDICATIVE_RULE}:
        raise ValueError("DISPLAY_REQUIRES_VERIFIED_ROUTE_AND_RESULT")
    route, quote = saved.route, saved.quote
    if quote is not None and (
        route is None
        or saved.provenance is None
        or saved.identity_key != route.identity_key
        or quote.warrant_listing_id != route.warrant_listing_id
        or quote.currency != route.currency
        or (quote.venue_mic is not None and quote.venue_mic != route.venue_mic)
    ):
        return QuoteSuitability(False, ("SAVED_QUOTE_BINDING_OR_PROVENANCE_MISSING",))
    if purpose is QuotePurpose.ORIGINAL_BID:
        assessment = assess_original_bid(saved, evaluated_at=now, applicable=True)
        return QuoteSuitability(
            assessment.status == "AVAILABLE",
            assessment.reasons,
            assessment.original_bid_at,
            saved.retrieved_at,
            "ORIGINAL_BID_TIME" if assessment.original_bid_at is not None else None,
            assessment.price,
            assessment.currency,
        )
    policy = V2_POLICY if purpose is QuotePurpose.INDICATIVE_ENTRY_V2 else V1_POLICY
    reviewed = qualify_review_quote(
        saved, now=now, selection_policy=selection_policy, policy=policy
    )
    return QuoteSuitability(
        reviewed.usable,
        reviewed.reasons,
        reviewed.original_bid_at or reviewed.source_quote_at,
        saved.retrieved_at,
        reviewed.source_time_basis,
        reviewed.bid,
        reviewed.currency,
    )
