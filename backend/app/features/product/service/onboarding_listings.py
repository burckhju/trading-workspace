"""Prepare additive exact listing changes without replacing a manual binding."""

from collections.abc import Mapping, Sequence

from app.features.market.service.product_references import ProductReferences
from app.features.product.domain.onboarding import OnboardingListing
from app.features.product.service.application import InitialWarrantListing


def listing_additions(
    candidates: tuple[OnboardingListing, ...],
    existing: Sequence[Mapping[str, object]],
    references: ProductReferences,
) -> tuple[tuple[InitialWarrantListing, ...], tuple[str, ...]]:
    from uuid import UUID

    additions: list[InitialWarrantListing] = []
    reasons: list[str] = []
    for mic in sorted({item.venue_mic for item in candidates}):
        rows = [item for item in candidates if item.venue_mic == mic]
        bindings = {(item.quotation_currency, item.symbol) for item in rows}
        if len(bindings) != 1:
            reasons.append(
                f"Notierung {mic}: widersprüchliche Belege; keine automatische Zuordnung."
            )
            continue
        currency, symbol = next(iter(bindings))
        venues = [item for item in references.venues if item.name == mic and item.active]
        if len(venues) != 1 or not any(
            item.id == currency and item.active for item in references.currencies
        ):
            reasons.append(
                f"Notierung {mic}: Handelsplatz oder Währung ist nicht als aktive Referenz"
                " vorhanden."
            )
            continue
        previous = [item for item in existing if item.get("venue") == venues[0].id]
        if previous:
            if any(item.get("currency") != currency for item in previous):
                reasons.append(
                    f"Notierung {mic}: Währungskonflikt; die vorhandene Zuordnung bleibt erhalten."
                )
            continue
        additions.append(InitialWarrantListing(UUID(venues[0].id), currency, symbol))
    return tuple(additions), tuple(reasons)
