"""Public, pure identity and reference contracts for market-data consumers."""

import re
from dataclasses import dataclass

from app.features.market.domain.enums import LifecycleStatus
from app.features.market.domain.errors import InvalidIsin
from app.features.market.domain.normalization import normalize_isin


@dataclass(frozen=True, slots=True)
class UnderlyingReferenceEligibility:
    eligible: bool
    code: str | None = None
    reason: str | None = None
    next_step: str | None = None


def underlying_reference_eligibility(lifecycle_status: str) -> UnderlyingReferenceEligibility:
    """Reference identity does not require a listing, quote source or price.

    The calling owner must first resolve the exact ID inside its workspace. This
    contract describes reference eligibility, not market-data or trading readiness.
    """
    if lifecycle_status == LifecycleStatus.ACTIVE:
        return UnderlyingReferenceEligibility(eligible=True)
    return UnderlyingReferenceEligibility(
        eligible=False,
        code="UNDERLYING_INACTIVE",
        reason="Der Basiswert ist deaktiviert.",
        next_step="In den Stammdaten prüfen und bei Bedarf ausdrücklich reaktivieren.",
    )


def is_canonical_isin(value: str | None) -> bool:
    """Require ISO shape and the existing authoritative checksum, without repairing data."""
    if value is None or re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", value) is None:
        return False
    try:
        return normalize_isin(value) == value
    except InvalidIsin:
        return False
