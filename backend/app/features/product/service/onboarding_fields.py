"""Deterministic field comparison for the one product proposal."""

from collections.abc import Mapping
from datetime import date
from decimal import Decimal, InvalidOperation

from app.features.market.service.product_references import ProductReferences
from app.features.product.domain.onboarding import (
    FieldStatus,
    InputKind,
    OnboardingFact,
    OnboardingField,
    OnboardingOption,
)

# Optional facts never become new required user inputs for unrelated checks.
FIELD_SPECS: tuple[tuple[str, str, bool, InputKind], ...] = (
    ("display_name", "Produktname", True, "text"),
    ("wkn", "WKN", False, "text"),
    ("issuer_id", "Emittent", True, "choice"),
    ("issuer_name", "Emittentenname im Originalbeleg", False, "text"),
    ("underlying_id", "Basiswert", True, "choice"),
    ("underlying_name", "Basiswertname im Originalbeleg", False, "text"),
    ("underlying_isin", "ISIN des Basiswerts", False, "text"),
    ("option_direction", "Call / Put", True, "choice"),
    ("strike", "Basispreis", True, "decimal"),
    ("strike_currency_code", "Währung des Basispreises", False, "choice"),
    ("ratio", "Bezugsverhältnis", True, "decimal"),
    ("maturity_date", "Ausübungs- bzw. Bewertungstag (Produktende)", True, "date"),
    ("product_currency", "Produktwährung", False, "text"),
    ("underlying_currency", "Vertragliche Basiswertwährung", False, "text"),
    ("last_trading_on", "Letzter Handelstag (handelsplatzbezogen)", False, "date"),
    ("product_end_basis", "Bedeutung des Produktendes", False, "text"),
    ("payment_on", "Zahlungstag", False, "date"),
    ("payment_qualifier", "Verbindlichkeit des Zahlungstermins", False, "text"),
    ("price_unit", "Preiseinheit", False, "text"),
    ("reference_venue_mic", "Vertraglicher Referenzmarkt", False, "text"),
    ("calendar", "Belegter Kalender und Abdeckungszeitraum", False, "text"),
)
EDITABLE_KEYS = frozenset(key for key, _, required, _ in FIELD_SPECS if required) | {
    "wkn",
    "strike_currency_code",
}
IDENTITY_KEYS = frozenset({"issuer_id", "underlying_id", "wkn"})


def canonical_value(key: str, value: str) -> str:
    cleaned = value.strip()
    if not cleaned or len(cleaned) > 200:
        raise ValueError(f"Ungültige Angabe für {key}.")
    if key in {"strike", "ratio"}:
        try:
            number = Decimal(cleaned.replace(",", "."))
        except InvalidOperation as error:
            raise ValueError(f"Ungültige Zahl für {key}.") from error
        if not number.is_finite() or number < 0 or (key == "ratio" and number == 0):
            raise ValueError(f"Ungültige Zahl für {key}.")
        number = number.normalize()
        exponent = number.as_tuple().exponent
        if (
            number.adjusted() > (9 if key == "ratio" else 11)
            or not isinstance(exponent, int)
            or exponent < (-10 if key == "ratio" else -8)
        ):
            raise ValueError(f"Die Genauigkeit für {key} überschreitet das Datenformat.")
        return format(number, "f")
    if key.endswith("_on") or key == "maturity_date":
        return date.fromisoformat(cleaned).isoformat()
    if key in {"option_direction", "wkn", "strike_currency_code"}:
        cleaned = cleaned.upper()
    if key == "option_direction" and cleaned not in {"CALL", "PUT"}:
        raise ValueError("Bitte Call oder Put auswählen.")
    if key == "wkn" and (len(cleaned) != 6 or not cleaned.isascii() or not cleaned.isalnum()):
        raise ValueError("Die WKN muss aus sechs Buchstaben oder Ziffern bestehen.")
    return cleaned


def _options(key: str, references: ProductReferences) -> tuple[OnboardingOption, ...]:
    if key == "option_direction":
        return (OnboardingOption("CALL", "Call"), OnboardingOption("PUT", "Put"))
    labels = {
        "product_end_basis": {
            "VALUATION_OR_EXERCISE_DAY": "Bewertungs- bzw. Ausübungstag",
            "FINAL_VALUATION_DAY": "Finaler Bewertungstag",
            "EXERCISE_PERIOD_END": "Ende der Ausübungsfrist",
        },
        "payment_qualifier": {
            "DOCUMENTED_DATE": "Im Dokument fest genannter Termin",
            "EXPECTED": "Voraussichtlicher Termin",
            "EXPECTED_LATEST": "Voraussichtlich spätestens an diesem Termin",
        },
        "price_unit": {"CURRENCY_PER_WARRANT": "Währungseinheiten je Optionsschein"},
    }.get(key)
    if labels is not None:
        return tuple(OnboardingOption(value, label) for value, label in labels.items())
    rows = {
        "issuer_id": references.issuers,
        "underlying_id": references.underlyings,
        "strike_currency_code": references.currencies,
    }.get(key, ())
    return tuple(
        OnboardingOption(row.id, f"{row.name} · {row.isin}" if row.isin else row.name)
        for row in rows
        if row.active
    )


def build_fields(
    *,
    facts: tuple[OnboardingFact, ...],
    current: Mapping[str, str | None],
    decisions: Mapping[str, str],
    references: ProductReferences,
    comparison_only_current: frozenset[str] = frozenset(),
) -> tuple[OnboardingField, ...]:
    unknown = set(decisions) - EDITABLE_KEYS
    if unknown:
        raise ValueError("Diese Belegfelder können nicht als Nutzereingabe bestätigt werden.")
    fields: list[OnboardingField] = []
    for key, label, required, input_kind in FIELD_SPECS:
        sources = tuple(fact for fact in facts if fact.key == key)
        found: set[str] = set()
        invalid_source = False
        for fact in sources:
            try:
                found.add(canonical_value(key, fact.value))
            except ValueError:
                # The printed alternative remains visible in sources. It never
                # becomes a guessed value or prevents review of other fields.
                invalid_source = True
        old = current.get(key)
        if old is not None:
            old = canonical_value(key, old)
        options = _options(key, references)
        if key == "underlying_id" and old is None:
            underlying_isins = {fact.value for fact in facts if fact.key == "underlying_isin"}
            if underlying_isins:
                allowed_ids = {
                    reference.id
                    for reference in references.underlyings
                    if reference.isin in underlying_isins
                }
                options = tuple(option for option in options if option.value in allowed_ids)
        if key in {"issuer_id", "underlying_id", "strike_currency_code"}:
            allowed = {option.value for option in options}
            found = {value for value in found if value in allowed or value == old}
        values = (
            found
            if key in comparison_only_current and found
            else found | ({old} if old is not None else set())
        )
        complementary = key == "calendar" and len(values) > 1 and not invalid_source
        proposed = next(iter(values)) if len(values) == 1 else None
        if complementary:
            proposed = f"{len(values)} belegte Markt- und Zeitraumabdeckungen (siehe Quellen)"
        status: FieldStatus = (
            "CONFLICT"
            if (len(values) > 1 and not complementary) or invalid_source
            else (
                "UNCHANGED"
                if old is not None and proposed == old
                else "FOUND" if values else "MISSING"
            )
        )
        if status == "CONFLICT" and key in EDITABLE_KEYS and values:
            labels = {option.value: option.label for option in options}
            options = tuple(
                OnboardingOption(
                    value,
                    ("Beibehalten: " if value == old else "Belegt: ") + labels.get(value, value),
                )
                for value in sorted(values)
                if key not in IDENTITY_KEYS or old is None or value == old
            )
            input_kind = "choice"
        if key in decisions:
            decision = canonical_value(key, decisions[key])
            if old is not None and key in IDENTITY_KEYS and decision != old:
                raise ValueError(
                    "Bestehende Identitätszuordnungen bleiben erhalten; eine Korrektur benötigt "
                    "den vorhandenen Korrekturablauf."
                )
            if (
                (options or key in {"issuer_id", "underlying_id", "strike_currency_code"})
                and decision not in {option.value for option in options}
                and decision != old
            ):
                raise ValueError(f"Die Entscheidung für {label} gehört nicht zum Vorschlag.")
            if status not in {"MISSING", "CONFLICT"} and decision != proposed:
                raise ValueError(f"Der belegte Wert für {label} darf nicht still ersetzt werden.")
            proposed = decision
            status = "DECIDED"
        elif status == "CONFLICT" and not required:
            # Retain existing optional values; unresolved new evidence stays open.
            proposed = old
        if old is not None and key == "maturity_date":
            label = "Gespeichertes Laufzeitdatum / belegtes Produktende"
        fields.append(
            OnboardingField(
                key, label, old, proposed, status, required, input_kind, sources, options
            )
        )
    return tuple(fields)
