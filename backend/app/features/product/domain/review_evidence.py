"""Current original-document facts for the explicitly indicative review scope.

These facts do not certify historical terms, unchanged units or B58 suitability.
The execution owner remains the only source of quantities and acquisition costs.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from app.features.product.domain.listing_unit_evidence import ListingUnitRead
from app.features.product.domain.onboarding import OnboardingFact
from app.features.product.domain.price_scale_evidence import ProductPriceScaleBinding

type ReviewEvidenceStatus = Literal["AVAILABLE", "MISSING", "UNSUITABLE"]
VERIFICATION = "ORIGINAL_DOCUMENT_EXTRACTION_NOT_HISTORICAL_VERIFICATION"
type ProductEndBasis = Literal[
    "VALUATION_OR_EXERCISE_DAY", "FINAL_VALUATION_DAY", "EXERCISE_PERIOD_END"
]
type ProductPaymentBasis = Literal["MATURITY_PAYMENT_DAY", "FINAL_PAYMENT_DAY", "REDEMPTION_DAY"]
type ProductPaymentQualifier = Literal["DOCUMENTED_DATE", "EXPECTED", "EXPECTED_LATEST"]
type CurrentTermsDateRole = Literal["PRODUCT_END", "PAYMENT", "PRODUCT_END_AND_PAYMENT"]


@dataclass(frozen=True, slots=True)
class ProductReviewAcquisitionState:
    outcome: str
    attempted_at: datetime
    next_attempt_at: datetime
    problems: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ProductReviewEvidence:
    workspace_id: UUID
    warrant_id: UUID
    known_at: datetime
    status: ReviewEvidenceStatus
    reasons: tuple[str, ...]
    revision_id: UUID | None
    recorded_at: datetime | None
    fingerprint: str
    binding: ProductPriceScaleBinding | None = None
    currency: str | None = None
    unit: str | None = None
    quality: str = "CURRENT_UNIT_HISTORY_ASSUMED"
    source_reference: str | None = None
    source_document_sha256: str | None = None
    reference_venue_mic: str | None = None
    maturity_on: date | None = None
    verification: str = VERIFICATION
    product_end_on: date | None = None
    product_end_basis: ProductEndBasis | None = None
    payment_on: date | None = None
    payment_basis: ProductPaymentBasis | None = None
    payment_qualifier: ProductPaymentQualifier | None = None
    current_terms_date_role: CurrentTermsDateRole | None = None
    unit_source_kind: Literal["KID_ORIGINAL", "LISTING_ORIGINAL"] | None = None
    listing_unit_evidence: ListingUnitRead | None = None


@dataclass(frozen=True, slots=True)
class VenueTradingDay:
    venue_mic: str
    last_trading_on: date
    source_reference: str
    revision_id: UUID
    verification: str


@dataclass(frozen=True, slots=True)
class ProductDeadlineEvidence:
    """The persisted exit_* keys now identify only the original's calendar scope.

    They are never a personal choice, price source or executed venue. Dates
    in trading_days remain available without a matching calendar listing.
    """

    workspace_id: UUID
    warrant_id: UUID
    known_at: datetime
    status: ReviewEvidenceStatus
    reasons: tuple[str, ...]
    revision_id: UUID | None
    recorded_at: datetime | None
    fingerprint: str
    terms_id: UUID | None = None
    maturity_on: date | None = None
    last_trading_on: date | None = None
    exit_listing_id: UUID | None = None
    exit_venue_mic: str | None = None
    source_reference: str | None = None
    verification: str = VERIFICATION
    product_document_revision_id: UUID | None = None
    listing_terms_revision_id: UUID | None = None
    exit_choice_revision_id: UUID | None = None
    trading_days: tuple[VenueTradingDay, ...] = ()
    product_document_source_reference: str | None = None
    product_end_on: date | None = None
    product_end_basis: ProductEndBasis | None = None
    payment_on: date | None = None
    payment_basis: ProductPaymentBasis | None = None
    payment_qualifier: ProductPaymentQualifier | None = None
    current_terms_date_role: CurrentTermsDateRole | None = None


@dataclass(frozen=True, slots=True)
class ExtractedProductFacts:
    """Extracted facts and an owner-generated terms comparison, never a trust flag.

    `maturity_on` remains the review's product-end compatibility field. Payment
    dates only explain the role of an existing terms date; they never fill an
    absent product end or become a deadline calculation input.
    """

    isin: str
    underlying_isin: str | None
    currency: str | None
    unit: str | None
    reference_venue_mic: str | None
    maturity_on: date | None
    last_trading_on: date | None = None
    last_trading_venue_mic: str | None = None
    issues: tuple[str, ...] = ()
    product_end_on: date | None = None
    product_end_basis: ProductEndBasis | None = None
    payment_on: date | None = None
    payment_basis: ProductPaymentBasis | None = None
    payment_qualifier: ProductPaymentQualifier | None = None
    current_terms_date_role: CurrentTermsDateRole | None = None
    display_name: str | None = None
    wkn: str | None = None
    issuer_name: str | None = None
    underlying_name: str | None = None
    underlying_currency: str | None = None
    option_direction: str | None = None
    strike: Decimal | None = None
    strike_currency_code: str | None = None
    ratio: Decimal | None = None
    field_conflicts: tuple[tuple[str, tuple[str, ...]], ...] = ()
    # The bytes remain the original. This owner-generated annotation retains
    # unresolved alternatives seen together in a confirmed product proposal.
    review_proposal_id: UUID | None = None
    review_proposal_fingerprint: str | None = None
    review_conflicts: tuple[OnboardingFact, ...] = ()
