"""Field-scoped review annotations over intact issuer originals.

A repeated acquisition cannot erase a documented disagreement. A changed
original releases only fields whose new value agrees with the other retained
sources; an explicitly reviewed proposal can replace the annotation as a whole.
"""

from collections import defaultdict
from contextlib import suppress
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.features.product.domain.onboarding import OnboardingFact, OnboardingSource
from app.features.product.domain.review_evidence import ExtractedProductFacts

# None removes a disputed fact only from its consumer's effective snapshot.
# The stored extraction, sources and original bytes are left intact.
_SCOPES: dict[str, tuple[str, tuple[str, ...]]] = {
    "product_currency": ("CURRENCY", ("currency",)),
    "price_unit": ("UNIT", ("unit",)),
    "reference_venue_mic": ("REFERENCE_VENUE", ("reference_venue_mic",)),
    "payment_on": ("PAYMENT", ("payment_on", "payment_basis", "payment_qualifier")),
    "payment_qualifier": ("PAYMENT", ("payment_on", "payment_basis", "payment_qualifier")),
    "product_end_basis": ("PRODUCT_END", ("maturity_on", "product_end_on", "product_end_basis")),
    "underlying_isin": ("UNDERLYING", ("underlying_isin",)),
    "underlying_currency": ("UNDERLYING_CURRENCY", ("underlying_currency",)),
    "last_trading_on": ("LAST_TRADING_DAY", ("last_trading_on", "last_trading_venue_mic")),
    "issuer_name": ("ISSUER_NAME", ("issuer_name",)),
    "underlying_name": ("UNDERLYING_NAME", ("underlying_name",)),
    "wkn": ("WKN", ("wkn",)),
    "strike_currency_code": ("STRIKE_CURRENCY", ("strike_currency_code",)),
}


def effective_document_facts(facts: ExtractedProductFacts) -> ExtractedProductFacts:
    """Expose independent facts while withholding each still-disputed field."""
    changed: dict[str, Any] = {}
    issues = list(facts.issues)
    for key in {fact.key for fact in facts.review_conflicts}:
        scope = _SCOPES.get(key)
        if scope is not None:
            issue, fields = scope
            changed.update({field: None for field in fields})
            issues.append(f"PRODUCT_DOCUMENT_{issue}_CONFLICT")
    role = facts.current_terms_date_role
    if "product_end_on" in changed:
        role = (
            "PAYMENT"
            if role == "PRODUCT_END_AND_PAYMENT"
            else None if role == "PRODUCT_END" else role
        )
    if "payment_on" in changed:
        role = (
            "PRODUCT_END"
            if role == "PRODUCT_END_AND_PAYMENT"
            else None if role == "PAYMENT" else role
        )
    changed["current_terms_date_role"] = role
    return replace(facts, **changed, issues=tuple(dict.fromkeys(issues)))


def _value(value: object) -> str:
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    return str(value)


def advance_review_conflicts(
    previous: tuple[OnboardingFact, ...],
    facts: ExtractedProductFacts,
    source: OnboardingSource,
) -> tuple[OnboardingFact, ...]:
    """Reconcile a changed source per field, never by unrelated document churn."""
    grouped: dict[str, list[OnboardingFact]] = defaultdict(list)
    for item in previous:
        grouped[item.key].append(item)
    result: list[OnboardingFact] = []
    for key, alternatives in grouped.items():
        same_source = [item for item in alternatives if item.source.reference == source.reference]
        if not same_source or all(item.source.sha256 == source.sha256 for item in same_source):
            result.extend(alternatives)
            continue
        field_name = {"product_currency": "currency", "price_unit": "unit"}.get(key, key)
        value = getattr(facts, field_name, None)
        replacements = list(dict(facts.field_conflicts).get(key, ()))
        if value is not None:
            replacements.append(_value(value))
        if not replacements:
            # A field disappearing is not a documented resolution.
            result.extend(alternatives)
            continue
        normalized: set[str] = set()
        for replacement in replacements:
            if key.endswith("_on"):
                with suppress(ValueError):
                    replacement = datetime.strptime(replacement, "%d.%m.%Y").date().isoformat()
            normalized.add(replacement)
        updated = [item for item in alternatives if item.source.reference != source.reference]
        updated.extend(OnboardingFact(key, value, source) for value in sorted(normalized))
        if len({item.value for item in updated}) > 1:
            result.extend(updated)
    return tuple(result)
