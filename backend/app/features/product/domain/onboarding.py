"""Reviewable, exact-ISIN product proposals; execution facts have no place here."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

type FieldStatus = Literal["FOUND", "UNCHANGED", "CONFLICT", "MISSING", "DECIDED"]
type InputKind = Literal["text", "decimal", "date", "choice"]


@dataclass(frozen=True, slots=True)
class OnboardingSource:
    kind: str
    reference: str
    label: str
    observed_at: datetime
    sha256: str | None = None


@dataclass(frozen=True, slots=True)
class OnboardingFact:
    key: str
    value: str
    source: OnboardingSource


@dataclass(frozen=True, slots=True)
class OnboardingDocument:
    source: OnboardingSource
    content: bytes


@dataclass(frozen=True, slots=True)
class OnboardingListing:
    venue_mic: str
    quotation_currency: str
    source: OnboardingSource
    symbol: str | None = None


@dataclass(frozen=True, slots=True)
class OnboardingCheck:
    state: Literal["CONFIRMED", "OPEN", "BLOCKED"]
    message: str


@dataclass(frozen=True, slots=True)
class OnboardingReadiness:
    route: OnboardingCheck
    bid: OnboardingCheck
    cost_comparison: OnboardingCheck


@dataclass(frozen=True, slots=True)
class OnboardingEvidence:
    facts: tuple[OnboardingFact, ...] = ()
    documents: tuple[OnboardingDocument, ...] = ()
    listings: tuple[OnboardingListing, ...] = ()
    issues: tuple[str, ...] = ()
    readiness: OnboardingReadiness | None = None
    requested_wkn: str | None = None


@dataclass(frozen=True, slots=True)
class OnboardingOption:
    value: str
    label: str


@dataclass(frozen=True, slots=True)
class OnboardingField:
    key: str
    label: str
    current_value: str | None
    proposed_value: str | None
    status: FieldStatus
    required: bool
    input_kind: InputKind
    sources: tuple[OnboardingFact, ...]
    options: tuple[OnboardingOption, ...] = ()


@dataclass(frozen=True, slots=True)
class OnboardingPreview:
    proposal_id: UUID
    fingerprint: str
    isin: str
    existing_product_id: UUID | None
    import_row_id: UUID | None
    fields: tuple[OnboardingField, ...]
    missing_required: tuple[str, ...]
    conflicts: tuple[str, ...]
    open_evidence: tuple[str, ...]
    readiness: OnboardingReadiness
    can_confirm: bool
    listings: tuple[OnboardingListing, ...] = ()


@dataclass(frozen=True, slots=True)
class OnboardingResult:
    outcome: Literal["CONFIRMED", "REFRESHED"]
    product_id: UUID | None = None
    underlying_id: UUID | None = None
    proposal: OnboardingPreview | None = None
    replayed: bool = False
