"""Synthetic original-document shapes; every HTTP transport is intercepted."""

from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest

import app.providers.product_review_documents as documents
from tests.unit.backend.providers.product_review_document_fixture import (
    synthetic_kid_pdf,
)

ISIN = "DE000TEST124"
UNDERLYING = "US00SYNTH011"
SECOND_UNDERLYING = "US00SYNTH029"
BNP_URL = f"https://kid.bnpparibas.com/{ISIN}_DE.pdf"
IDENTITY = f"Synthetisches Basisinformationsblatt Optionsschein {ISIN} Basiswert {UNDERLYING}"


def test_real_pdf_extraction_preserves_source_labels_and_does_not_claim_a_last_trading_day():
    original = synthetic_kid_pdf(
        f"{IDENTITY} Währung des Produkts: EUR Kursnotierung: Stücknotiz "
        "Bewertungstag Der Ausübungstag bzw. der 15.01.2027"
    )
    result = documents.extract_kid(original, isin=ISIN, source_url=BNP_URL)
    assert result.currency == "EUR"
    assert result.unit == "CURRENCY_PER_WARRANT"
    assert result.maturity_on == date(2027, 1, 15)
    assert result.last_trading_on is None


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    asynchronous = AsyncMock(side_effect=AssertionError("No external product document requests"))
    synchronous = Mock(side_effect=AssertionError("No external product document requests"))
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", asynchronous)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", synchronous)
    yield
    asynchronous.assert_not_awaited()
    synchronous.assert_not_called()


@pytest.mark.parametrize(
    ("issuer", "expected"),
    [
        ("BNP Paribas", BNP_URL),
        (
            "J.P. Morgan SE",
            f"https://www.jpmorgan-key-information-documents.com/priips/document/{ISIN}/de/pop",
        ),
        (
            "Société Générale",
            f"https://kid.sgmarkets.com/public/api/kid/isin/{ISIN}?lang=ger",
        ),
        (
            "SG Effekten",
            f"https://kid.sgmarkets.com/public/api/kid/isin/{ISIN}?lang=ger",
        ),
        (
            "UniCredit Bank",
            "https://www.onemarkets.de/content/onemarkets-relaunch/de.pdf"
            f"?document=KID_DE_{ISIN}.pdf",
        ),
        (
            "HVB",
            "https://www.onemarkets.de/content/onemarkets-relaunch/de.pdf"
            f"?document=KID_DE_{ISIN}.pdf",
        ),
        ("Synthetic unsupported issuer", None),
    ],
)
def test_pins_each_supported_issuer_to_its_document_route(issuer, expected):
    assert documents.kid_url(issuer, ISIN) == expected


@pytest.mark.parametrize("invalid", ["", ISIN.lower(), f" {ISIN}", "DE000TEST120", "../payload"])
def test_does_not_repair_noncanonical_or_unsafe_identifiers(invalid):
    assert documents.kid_url("BNP Paribas", invalid) is None


@pytest.mark.parametrize(
    ("issuer", "date_text"),
    [
        ("BNP Paribas", "Bewertungstag Der Ausübungstag bzw. der 15.01.2027"),
        ("UniCredit", "Finaler Bewertungstag 15.01.2027"),
        (
            "J.P. Morgan SE",
            "Ausübungszeitraum: 01. Januar 2026 bis 15. Januar 2027 Referenzpreis",
        ),
        (
            "Société Générale",
            "Ausübungsfrist: 01. Januar 2026 bis 15. Januar 2027 Basiswert",
        ),
    ],
)
def test_extracts_only_labelled_current_document_facts(issuer, date_text):
    url = documents.kid_url(issuer, ISIN)
    text = (
        f"{IDENTITY}\n Währung des Produkts: Euro (EUR)\n Kursnotierung: Stücknotiz\n"
        f"Referenzstelle: New York Stock Exchange\n {date_text}"
    )
    result = documents.extract_kid_text(text, isin=ISIN, source_url=url)
    assert result.isin == ISIN
    assert result.underlying_isin == UNDERLYING
    assert result.currency == "EUR"
    assert result.unit == "CURRENCY_PER_WARRANT"
    assert result.reference_venue_mic == "XNYS"
    assert result.maturity_on == date(2027, 1, 15)
    assert result.last_trading_on is None
    assert result.last_trading_venue_mic is None
    assert result.issues == ()


def test_investment_examples_ratio_and_unrelated_dates_are_not_price_scale_evidence():
    result = documents.extract_kid_text(
        f"{IDENTITY} Anlagebetrag 10.000 EUR. Bezugsverhältnis 0,1. "
        "Beispielpreis 0,55 EUR. Stand 18.11.2026. Rückzahlung 15.01.2027.",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert result.currency is None
    assert result.unit is None
    assert result.reference_venue_mic is None
    assert result.maturity_on is None


def test_unlabelled_comparison_isin_cannot_become_the_underlying_identity():
    result = documents.extract_kid_text(
        f"Basisinformationsblatt Optionsschein {ISIN}; "
        f"Vergleichsbeispiel eines anderen Wertpapiers: {UNDERLYING}",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert result.underlying_isin is None
    assert "PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS" in result.issues


@pytest.mark.parametrize("separator", ["                      ", "\n"], ids=["table", "plain"])
@pytest.mark.parametrize("hostname", ["www.example.invalid", "investor-relations.example.invalid"])
def test_bnp_pdf_reads_name_isin_and_website_only_in_the_underlying_row(separator, hostname):
    original = synthetic_kid_pdf(
        f"Basisinformationsblatt Optionsschein; ISIN: {ISIN}\n"
        f"Basiswert{separator}Synthetic Company Corp ({UNDERLYING}, {hostname})\n"
        f"Währung des Basiswerts USD\nVergleich {SECOND_UNDERLYING}"
    )
    result = documents.extract_kid(original, isin=ISIN, source_url=BNP_URL)
    assert result.underlying_isin == UNDERLYING
    assert "PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS" not in result.issues


@pytest.mark.parametrize(
    ("field", "issuer"),
    [
        ("Vergleichswert Synthetic Corp ({value}, www.example.invalid)", "BNP Paribas"),
        ("Basiswert\nVergleich: Synthetic Corp ({value}, www.example.invalid)", "BNP Paribas"),
        ("Basiswert Synthetic Corp ({value}, www.example.invalid)\nReferenzstelle", "BNP Paribas"),
        ("Basiswert Synthetic Corp (US00SYNTH012, www.example.invalid)", "BNP Paribas"),
        (f"Basiswert Synthetic Corp ({ISIN}, www.example.invalid)", "BNP Paribas"),
        ("Basiswert Synthetic Corp ({value}, www.example.invalid)", "Société Générale"),
    ],
)
def test_parenthetical_identifier_needs_the_exact_bnp_row_and_other_canonical_isin(field, issuer):
    result = documents.extract_kid_text(
        f"Basisinformationsblatt Optionsschein; ISIN: {ISIN}\n"
        + field.format(value=UNDERLYING)
        + "\nWährung des Basiswerts USD",
        isin=ISIN,
        source_url=documents.kid_url(issuer, ISIN),
    )
    assert result.underlying_isin is None
    assert "PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS" in result.issues


@pytest.mark.parametrize(
    "hostname",
    [
        "localhost",
        "192.0.2.1",
        ".example.invalid",
        "www..example.invalid",
        "example.invalid.",
        "-investors.example.invalid",
        "investors-.example.invalid",
        "investor_relations.example.invalid",
        f"{'x' * 64}.example.invalid",
        f"{('x' * 63 + '.') * 4}invalid",
        "https://example.invalid",
        "example.invalid:443",
        "example.invalid/path",
        "example.invalid?ref=id",
        "example.invalid#ref",
        "example.invalid@other.invalid",
        "issuer.invalid, other.invalid",
        f"issuer.invalid, {SECOND_UNDERLYING}",
    ],
)
def test_malformed_bnp_hostname_cannot_authorize_the_parenthetical_identifier(hostname):
    result = documents.extract_kid_text(
        f"Basisinformationsblatt Optionsschein; ISIN: {ISIN}\n"
        f"Basiswert Synthetic Company Corp ({UNDERLYING}, {hostname})\n"
        "Währung des Basiswerts USD",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert result.underlying_isin is None
    assert "PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS" in result.issues


@pytest.mark.parametrize("second_is_bnp_row", [False, True])
def test_bnp_parenthetical_row_never_overrides_another_underlying(second_is_bnp_row):
    other = (
        f"Basiswert Another Company ({SECOND_UNDERLYING}, investors.other.invalid)\n"
        "Währung des Basiswerts: USD"
        if second_is_bnp_row
        else f"Basiswert-ISIN: {SECOND_UNDERLYING}"
    )
    result = documents.extract_kid_text(
        f"Basisinformationsblatt Optionsschein; ISIN: {ISIN}\n"
        f"Basiswert Synthetic Company Corp ({UNDERLYING}, www.example.invalid)\n"
        f"Währung des Basiswerts: USD\n{other}",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert result.underlying_isin is None
    assert "PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS" in result.issues
    assert "PRODUCT_DOCUMENT_UNDERLYING_CONFLICT" in result.issues
    assert dict(result.field_conflicts)["underlying_isin"] == tuple(
        sorted((UNDERLYING, SECOND_UNDERLYING))
    )


@pytest.mark.parametrize("label", ["Produkt-ISIN", "ISIN des Produkts", "ISIN"])
def test_expected_isin_in_a_comparison_does_not_override_explicit_other_product_identity(label):
    with pytest.raises(ValueError, match="IDENTITY_UNVERIFIED"):
        documents.extract_kid_text(
            f"Basisinformationsblatt Optionsschein; {label}: {SECOND_UNDERLYING}; "
            f"Vergleichsbeispiel {ISIN}; Basiswert-ISIN: {UNDERLYING}",
            isin=ISIN,
            source_url=BNP_URL,
        )


@pytest.mark.parametrize(
    "underlying_label", ["Basiswert-ISIN", "Basiswert ISIN", "ISIN des Basiswerts"]
)
def test_explicit_product_and_underlying_identity_labels_stay_separate(underlying_label):
    result = documents.extract_kid_text(
        f"Basisinformationsblatt Optionsschein; ISIN: {ISIN}; " f"{underlying_label}: {UNDERLYING}",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert result.isin == ISIN
    assert result.underlying_isin == UNDERLYING


@pytest.mark.parametrize("label", ["Basiswert-ISIN:", "Basiswert ISIN:", "ISIN des Basiswerts:"])
def test_explicit_underlying_identity_ignores_an_unrelated_comparison_isin(label):
    result = documents.extract_kid_text(
        f"Basisinformationsblatt Optionsschein {ISIN}; {label} {UNDERLYING}; "
        f"Vergleichsbeispiel eines anderen Wertpapiers: {SECOND_UNDERLYING}",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert result.underlying_isin == UNDERLYING
    assert "PRODUCT_DOCUMENT_UNDERLYING_CONFLICT" not in result.issues


def test_ambiguous_fields_remain_unproven_instead_of_choosing_the_first_match():
    result = documents.extract_kid_text(
        f"{IDENTITY} Weiterer Basiswert {SECOND_UNDERLYING}. "
        "Währung des Produkts: EUR Festgelegte Währung: USD "
        "Referenzstelle: New York Stock Exchange Maßgebliche Börse: Deutsche Börse Xetra "
        "Bewertungstag Der Ausübungstag bzw. der 15.01.2027 "
        "Bewertungstag Der Ausübungstag bzw. der 16.01.2027",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert result.underlying_isin is None
    assert result.currency is None
    assert result.reference_venue_mic is None
    assert result.maturity_on is None
    assert set(result.issues) == {
        "PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS",
        "PRODUCT_DOCUMENT_UNDERLYING_CONFLICT",
        "PRODUCT_DOCUMENT_CURRENCY_CONFLICT",
        "PRODUCT_DOCUMENT_REFERENCE_VENUE_CONFLICT",
        "PRODUCT_DOCUMENT_PRODUCT_END_CONFLICT",
    }
    assert dict(result.field_conflicts)["product_currency"] == ("EUR", "USD")


@pytest.mark.parametrize(
    "text",
    [
        f"Optionsschein {ISIN} {UNDERLYING}",
        f"Basisinformationsblatt Aktienanleihe {ISIN} {UNDERLYING}",
        f"Basisinformationsblatt Optionsschein {SECOND_UNDERLYING}",
        f"Basisinformationsblatt Optionsschein {ISIN.lower()}",
    ],
)
def test_rejects_missing_document_type_or_exact_product_identity(text):
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"):
        documents.extract_kid_text(text, isin=ISIN, source_url=BNP_URL)


@pytest.mark.parametrize(
    "source",
    [
        "https://example.invalid/kid.pdf",
        "https://kid.bnpparibas.com.evil.invalid/kid.pdf",
    ],
)
def test_unsupported_or_lookalike_host_does_not_qualify_a_payload(source):
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_SOURCE_UNSUPPORTED"):
        documents.extract_kid_text(IDENTITY, isin=ISIN, source_url=source)


def test_invalid_numeric_date_and_missing_underlying_remain_unproven():
    result = documents.extract_kid_text(
        f"Basisinformationsblatt Optionsschein {ISIN} "
        "Bewertungstag Der Ausübungstag bzw. der 31.02.2027",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert result.maturity_on is None
    assert result.underlying_isin is None
    assert result.issues == ("PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS",)


@pytest.mark.asyncio
async def test_original_fetch_is_bounded_and_does_not_follow_redirects():
    seen = []

    def handle(request):
        seen.append(request)
        return httpx.Response(302, headers={"location": "https://example.invalid/login"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        with pytest.raises(httpx.HTTPStatusError):
            await documents.fetch_original(client, BNP_URL)
    assert len(seen) == 1
    assert str(seen[0].url) == BNP_URL


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "payload", "error"),
    [
        (200, b"<html>Consent/login gate</html>", "PRODUCT_DOCUMENT_NOT_PDF"),
        (200, b"", "PRODUCT_DOCUMENT_NOT_PDF"),
        (204, b"", "PRODUCT_DOCUMENT_HTTP_UNSUITABLE"),
        (200, b"%PDF-" + b"x" * documents.MAX_BYTES, "PRODUCT_DOCUMENT_TOO_LARGE"),
    ],
)
async def test_fetch_rejects_html_empty_non_document_and_oversized_payloads(status, payload, error):
    transport = httpx.MockTransport(lambda _request: httpx.Response(status, content=payload))
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(ValueError, match=error):
            await documents.fetch_original(client, BNP_URL)


@pytest.mark.asyncio
async def test_fetch_preserves_original_bytes_at_the_size_boundary():
    payload = b"%PDF-" + b"x" * (documents.MAX_BYTES - 5)
    transport = httpx.MockTransport(lambda _request: httpx.Response(200, content=payload))
    async with httpx.AsyncClient(transport=transport) as client:
        assert await documents.fetch_original(client, BNP_URL) == payload


@pytest.mark.parametrize("payload", [b"", b"html", b"%PDF-" + b"x" * documents.MAX_BYTES])
def test_pdf_parser_rejects_invalid_bytes_before_constructing_a_reader(monkeypatch, payload):
    factory = Mock(side_effect=AssertionError("Invalid data must not reach PDF parser"))
    monkeypatch.setattr(documents, "PdfReader", factory)
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_INVALID"):
        documents.extract_kid(payload, isin=ISIN, source_url=BNP_URL)
    factory.assert_not_called()


def test_pdf_parser_limits_pages_and_combines_only_extracted_page_text(monkeypatch):
    pages = [SimpleNamespace(extract_text=Mock(return_value=IDENTITY)) for _ in range(13)]
    monkeypatch.setattr(documents, "PdfReader", lambda _stream: SimpleNamespace(pages=pages))
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_PAGE_LIMIT"):
        documents.extract_kid(b"%PDF-SYNTHETIC", isin=ISIN, source_url=BNP_URL)
    for page in pages:
        page.extract_text.assert_not_called()
    pages[:] = [
        SimpleNamespace(extract_text=Mock(return_value=IDENTITY)),
        SimpleNamespace(extract_text=Mock(return_value="Kursnotierung: Stücknotiz")),
    ]
    result = documents.extract_kid(b"%PDF-SYNTHETIC", isin=ISIN, source_url=BNP_URL)
    assert result.unit == "CURRENCY_PER_WARRANT"
    assert result.currency is None


@pytest.mark.parametrize(
    ("issuer", "date_fields", "end_basis", "payment_basis", "qualifier"),
    [
        (
            "BNP Paribas",
            "Bewertungstag Der Ausübungstag bzw. der 16.05.2031 Fälligkeitstag 23.05.2031",
            "VALUATION_OR_EXERCISE_DAY",
            "MATURITY_PAYMENT_DAY",
            "DOCUMENTED_DATE",
        ),
        (
            "UniCredit",
            "Finaler Bewertungstag 16.05.2031 Finaler Zahltag (Fälligkeit) 23.05.2031",
            "FINAL_VALUATION_DAY",
            "FINAL_PAYMENT_DAY",
            "DOCUMENTED_DATE",
        ),
        (
            "J.P. Morgan SE",
            "Ausübungszeitraum vom 01. Januar 2030 bis zum 16. Mai 2031 Referenzpreis "
            "Rückzahlungstermin Der 5. Geschäftstag nach dem Bewertungstag, "
            "voraussichtich spätestens den 23.05.2031",
            "EXERCISE_PERIOD_END",
            "REDEMPTION_DAY",
            "EXPECTED_LATEST",
        ),
        (
            "Société Générale",
            "Ausübungsfrist: 01. Januar 2030 bis 16. Mai 2031 Basiswert "
            "Rückzahlungstermin: 23.05.2031",
            "EXERCISE_PERIOD_END",
            "REDEMPTION_DAY",
            "DOCUMENTED_DATE",
        ),
    ],
)
def test_original_end_and_payment_remain_distinct_facts(
    issuer, date_fields, end_basis, payment_basis, qualifier
):
    facts = documents.extract_kid_text(
        f"{IDENTITY} {date_fields}",
        isin=ISIN,
        source_url=documents.kid_url(issuer, ISIN),
    )
    assert facts.product_end_on == facts.maturity_on == date(2031, 5, 16)
    assert facts.product_end_basis == end_basis
    assert facts.payment_on == date(2031, 5, 23)
    assert facts.payment_basis == payment_basis
    assert facts.payment_qualifier == qualifier
    assert facts.current_terms_date_role is None  # Only the product owner compares stored terms.
    assert facts.last_trading_on is None


@pytest.mark.parametrize("wording", ["voraussichtlich", "voraussichtich"])
def test_expected_payment_qualifier_is_not_promoted_to_a_guaranteed_date(wording):
    facts = documents.extract_kid_text(
        f"{IDENTITY} Rückzahlungstermin Der 5. Geschäftstag nach dem Bewertungstag, "
        f"{wording} spätestens den 23.05.2031",
        isin=ISIN,
        source_url=documents.kid_url("J.P. Morgan", ISIN),
    )
    assert facts.payment_on == date(2031, 5, 23)
    assert facts.payment_qualifier == "EXPECTED_LATEST"
    assert facts.maturity_on is facts.product_end_on is None


@pytest.mark.parametrize(
    "payment_text",
    [
        "Rückzahlungstermin Der 5. Geschäftstag nach dem Bewertungstag",
        "Rückzahlungstermin Der 5. Geschäftstag nach dem Bewertungstag. Emissionstag 23.05.2031",
        "Rückzahlungstermin 23.05.2031 Rückzahlungstermin 24.05.2031",
    ],
)
def test_no_payment_date_from_arithmetic_neighbouring_fields_or_ambiguity(payment_text):
    facts = documents.extract_kid_text(
        f"{IDENTITY} {payment_text}",
        isin=ISIN,
        source_url=documents.kid_url("J.P. Morgan", ISIN),
    )
    assert facts.payment_on is facts.payment_basis is facts.payment_qualifier is None
    assert facts.maturity_on is None


def test_payment_before_the_product_end_remains_a_hard_document_contradiction():
    facts = documents.extract_kid_text(
        f"{IDENTITY} Finaler Bewertungstag 16.05.2031 Finaler Zahltag 15.05.2031",
        isin=ISIN,
        source_url=documents.kid_url("UniCredit", ISIN),
    )
    assert facts.product_end_on == facts.maturity_on == date(2031, 5, 16)
    assert facts.payment_on == date(2031, 5, 15)
    assert facts.issues == ("PRODUCT_DOCUMENT_PAYMENT_BEFORE_END",)


def test_explicit_master_fields_keep_all_currency_and_date_roles_separate():
    text = (
        f"{IDENTITY}; Produktname: Synthetischer Schein A; WKN: TEST12; "
        "Emittent: BNP Paribas; Name des Basiswerts: Synthetische Aktie; "
        "Optionsart: Put; Basispreis: 1.250,50 USD; Bezugsverhältnis: 0,01; "
        "Basiswertwährung: CHF; "
        "Währung des Produkts: EUR; Kursnotierung: Stücknotiz; "
        "Bewertungstag: 15.01.2027; Fälligkeitstag: 20.01.2027; "
        "Letzter Handelstag: 14.01.2027; Handelsplatz des letzten Handelstags: XSTU; "
        "Referenzstelle: New York Stock Exchange"
    )
    facts = documents.extract_kid(synthetic_kid_pdf(text), isin=ISIN, source_url=BNP_URL)
    assert facts.display_name == "Synthetischer Schein A"
    assert facts.wkn == "TEST12"
    assert facts.issuer_name == "BNP Paribas"
    assert facts.underlying_name == "Synthetische Aktie"
    assert facts.underlying_isin == UNDERLYING
    assert facts.option_direction == "PUT"
    assert facts.strike == Decimal("1250.50")
    assert facts.strike_currency_code == "USD"
    assert facts.underlying_currency == "CHF"
    assert facts.ratio == Decimal("0.01")
    assert facts.currency == "EUR"
    assert facts.product_end_on == date(2027, 1, 15)
    assert facts.payment_on == date(2027, 1, 20)
    assert facts.last_trading_on == date(2027, 1, 14)
    assert facts.last_trading_venue_mic == "XSTU"
    assert facts.reference_venue_mic == "XNYS"
    assert facts.issues == ()


def test_adjacent_labelled_fields_without_line_breaks_do_not_leak_into_names():
    facts = documents.extract_kid_text(
        f"{IDENTITY} Produktname: Synthetischer Call WKN: TEST12 "
        "Emittentin: BNP Paribas Optionsart: Call Basispreis: 100 CHF "
        "Bezugsverhältnis: 0.1 Währung des Produkts: EUR",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert facts.display_name == "Synthetischer Call"
    assert facts.issuer_name == "BNP Paribas"
    assert facts.wkn == "TEST12"
    assert facts.option_direction == "CALL"
    assert facts.strike == Decimal(100)
    assert facts.strike_currency_code == "CHF"
    assert facts.ratio == Decimal("0.1")


def test_unlabelled_name_and_direction_and_currency_are_never_inferred():
    facts = documents.extract_kid_text(
        f"{IDENTITY} Synthetischer Call Optionsschein. Anlagebetrag 10.000 EUR. "
        "Beispielpreis 1,25 USD. Basispreis: 100; Bezugsverhältnis: 0,1",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert facts.display_name is None
    assert facts.issuer_name is None
    assert facts.wkn is None
    assert facts.option_direction is None
    assert facts.strike == Decimal(100)
    assert facts.strike_currency_code is facts.currency is None
    assert facts.underlying_currency is None


def test_contradictory_master_fields_preserve_every_alternative_without_picking_one():
    facts = documents.extract_kid_text(
        f"{IDENTITY}; Produktname: Schein A; Produktname: Schein B; "
        "WKN: TEST12; WKN: TEST13; Optionsart: Call; Optionsart: Put; "
        "Basispreis: 100 USD; Basispreis: 101 EUR; Bezugsverhältnis: 0,1; "
        "Bezugsverhältnis: 0,01; Letzter Handelstag: 14.01.2027; "
        "Letzter Handelstag: 13.01.2027; Fälligkeitstag: 20.01.2027; "
        "Fälligkeitstag: 21.01.2027",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert facts.display_name is facts.wkn is facts.option_direction is None
    assert facts.strike is facts.strike_currency_code is facts.ratio is None
    assert facts.last_trading_on is facts.payment_on is None
    alternatives = dict(facts.field_conflicts)
    assert alternatives["display_name"] == ("Schein A", "Schein B")
    assert alternatives["option_direction"] == ("CALL", "PUT")
    assert alternatives["strike"] == ("100", "101")
    assert alternatives["strike_currency_code"] == ("EUR", "USD")
    assert alternatives["ratio"] == ("0.01", "0.1")
    assert alternatives["payment_on"] == ("20.01.2027", "21.01.2027")
    assert "PRODUCT_DOCUMENT_PAYMENT_CONFLICT" in facts.issues
    assert "PRODUCT_DOCUMENT_LAST_TRADING_DAY_CONFLICT" in facts.issues


@pytest.mark.parametrize("value", ["1.250", "-10", "NaN", "1:10"])
def test_ambiguous_or_unsupported_number_conventions_do_not_become_terms(value):
    facts = documents.extract_kid_text(
        f"{IDENTITY}; Basispreis: {value}; Bezugsverhältnis: {value}",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert facts.strike is facts.ratio is None
    assert "PRODUCT_DOCUMENT_STRIKE_UNPROVEN" in facts.issues
    assert "PRODUCT_DOCUMENT_RATIO_UNPROVEN" in facts.issues


def test_identical_repeated_values_do_not_create_a_conflict():
    facts = documents.extract_kid_text(
        f"{IDENTITY}; Basispreis: 100,00 USD; Basispreis: 100.00 USD; "
        "Optionsart: Call; Optionsart: CALL; Bezugsverhältnis: 0,1; Bezugsverhältnis: 0.1",
        isin=ISIN,
        source_url=BNP_URL,
    )
    assert facts.strike == Decimal("100")
    assert facts.ratio == Decimal("0.1")
    assert facts.option_direction == "CALL"
    assert facts.issues == ()


def test_official_host_for_another_isin_does_not_bind_the_document():
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH"):
        documents.extract_kid_text(
            IDENTITY, isin=ISIN, source_url=BNP_URL.replace(ISIN, SECOND_UNDERLYING)
        )


def test_labelled_other_product_isin_is_not_hidden_by_a_target_identifier_in_prose():
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"):
        documents.extract_kid_text(
            f"{IDENTITY}; Produkt-ISIN: {SECOND_UNDERLYING}; Produktname: Fremder Schein",
            isin=ISIN,
            source_url=BNP_URL,
        )


def _dz_text() -> str:
    return f"""Basisinformationsblatt
Produkt: Optionsschein: Basiswert SYNTHETIC AG
WKN / ISIN: TEST12 / {ISIN}
Hersteller / Emittent des Produkts: DZ BANK AG synthetic fixture
Laufzeit: Dieses Produkt hat eine feste Laufzeit und wird am 30.03.2027 (Rückzahlungstermin) fällig.
Voluntary exercise bis 10:00 Uhr (Ortszeit Frankfurt am Main).
Basiswert Aktie der SYNTHETIC AG (ISIN: {UNDERLYING}) Maßgebliche Börse Euronext Paris
Basiswertwährung US-Dollar (USD) Produktwährung Euro (EUR)
Ausübungsfrist Vom 28.09.2026 bis zum 19.03.2027
Bezugsverhältnis 0,10 Basispreis 320,00 USD
Optionsscheintyp Call (auf steigende Kurse setzend)
Rückzahlungstermin Der fünfte Bankarbeitstag nach dem Ausübungstag
"""


def test_dz_current_document_exact_route_and_separate_date_roles():
    url = documents.kid_url("DZ BANK AG", ISIN)
    assert url == f"https://www.dzbank-wertpapiere.de/product/detail/bib/isin/{ISIN}"
    assert documents.kid_url("DZ BANK AG", ISIN, speculative=True) is None
    facts = documents.extract_kid_text(_dz_text(), isin=ISIN, source_url=url)
    assert facts.underlying_isin == UNDERLYING
    assert facts.reference_venue_mic == "XPAR"
    assert facts.currency == "EUR"
    assert facts.underlying_currency == "USD"
    assert facts.strike == Decimal("320.00")
    assert facts.strike_currency_code == "USD"
    assert facts.ratio == Decimal("0.10")
    assert facts.wkn == "TEST12"
    assert facts.option_direction == "CALL"
    assert facts.product_end_on == date(2027, 3, 19)
    assert facts.product_end_basis == "EXERCISE_PERIOD_END"
    assert facts.payment_on == date(2027, 3, 30)
    assert facts.payment_basis == "REDEMPTION_DAY"
    assert facts.unit is None
    assert facts.last_trading_on is None
    assert facts.last_trading_venue_mic is None


@pytest.mark.parametrize(
    "bad_text",
    [
        lambda text: text.replace(f"TEST12 / {ISIN}", f"TEST12 / {UNDERLYING}")
        + f"\nExample only: {ISIN}",
        lambda text: text + f"\nWKN/ISIN: TEST13/{SECOND_UNDERLYING}",
        lambda text: text.replace("DZ BANK AG synthetic fixture", "Other issuer"),
    ],
)
def test_dz_requires_exact_product_identity_and_issuer(bad_text):
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"):
        documents.extract_kid_text(
            bad_text(_dz_text()),
            isin=ISIN,
            source_url=documents.kid_url("DZ BANK", ISIN),
        )


def test_dz_rejects_wrong_exact_route_and_does_not_promote_example_date():
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH"):
        documents.extract_kid_text(
            _dz_text(), isin=ISIN, source_url=documents.kid_url("DZ BANK", UNDERLYING)
        )
    text = _dz_text().replace(
        "Ausübungsfrist Vom 28.09.2026 bis zum 19.03.2027", "Example 19.03.2027"
    )
    result = documents.extract_kid_text(
        text, isin=ISIN, source_url=documents.kid_url("DZ BANK", ISIN)
    )
    assert result.product_end_on is None
    assert result.payment_on == date(2027, 3, 30)
    assert result.last_trading_on is None


def test_dz_underlying_conflict_does_not_guess_identity():
    text = (
        _dz_text() + f"\nBasiswert Aktie der OTHER AG (ISIN: {SECOND_UNDERLYING})"
        " Maßgebliche Börse Euronext Paris"
    )
    result = documents.extract_kid_text(
        text, isin=ISIN, source_url=documents.kid_url("DZ BANK", ISIN)
    )
    assert result.underlying_isin is None
    assert "PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS" in result.issues


def _jpm_nested_text() -> str:
    return f"""Basisinformationsblatt
Name des Produkts Call Optionsschein bezogen auf Stammaktien
Produktkennnummern ISIN: {ISIN} | WKN: TEST12
PRIIP-Hersteller J.P. Morgan SE
Ausübungszeitraum vom 26. August 2026 (einschließlich)
bis zum 19. März 2027 (einschließlich)
Referenzpreis Der Schlusspreis
Basiswert Stammaktien der SYNTHETIC AG
(ISIN: {UNDERLYING}; Bloomberg:
SYN Equity)
Referenzstelle New York Stock Exchange, Inc.
Rückzahlungstermin Der 5. Geschäftstag nach dem
Bewertungstag, voraussichtich spätestens den 30.03.2027
Währung des Produkts Euro (EUR)
Kursnotierung Stücknotiz
"""


def test_exact_current_jpm_route_and_nested_identity_without_relabelling_saved_source():
    legacy = documents.kid_url("J.P. Morgan SE", ISIN)
    current = documents.kid_fetch_url("J.P. Morgan SE", ISIN)
    assert (
        legacy
        == f"https://www.jpmorgan-key-information-documents.com/priips/document/{ISIN}/de/pop"
    )
    assert current == f"https://priips.jpmorgan.com/priips/document/{ISIN}/DE/pop"
    assert documents.kid_source_matches("J.P. Morgan SE", ISIN, legacy)
    assert documents.kid_source_matches("J.P. Morgan SE", ISIN, current)
    assert not documents.kid_source_matches("BNP Paribas", ISIN, current)
    assert not documents.kid_source_matches("J.P. Morgan SE", UNDERLYING, current)
    for url in (legacy, current):
        result = documents.extract_kid(
            synthetic_kid_pdf(_jpm_nested_text()), isin=ISIN, source_url=url
        )
        assert result.underlying_isin == UNDERLYING
        assert result.reference_venue_mic == "XNYS"
        assert result.currency == "EUR"
        assert result.unit == "CURRENCY_PER_WARRANT"
        assert result.product_end_on == date(2027, 3, 19)
        assert result.payment_on == date(2027, 3, 30)
        assert result.payment_qualifier == "EXPECTED_LATEST"
        assert result.last_trading_on is None


@pytest.mark.parametrize(
    "change",
    [
        lambda text: text.replace(
            f"Produktkennnummern ISIN: {ISIN}",
            f"Produktkennnummern ISIN: {SECOND_UNDERLYING}",
        )
        + f"\n{ISIN}",
        lambda text: text + f"\nProdukt-ISIN: {SECOND_UNDERLYING}",
        lambda text: text + f"\nUnrelated Example (ISIN: {SECOND_UNDERLYING}; Bloomberg: EXAMPLE)",
        lambda text: text.replace("Produktkennnummern ISIN:", "Unlabeled mention ISIN:"),
    ],
)
def test_new_jpm_nested_exception_is_not_generic_identity_bypass(change):
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"):
        documents.extract_kid_text(
            change(_jpm_nested_text()),
            isin=ISIN,
            source_url=documents.kid_fetch_url("J.P. Morgan SE", ISIN),
        )


def test_jpm_printed_nasdaq_global_market_is_not_nyse_or_generic_operating_mic():
    result = documents.extract_kid_text(
        _jpm_nested_text().replace(
            "New York Stock Exchange, Inc.",
            "NASDAQ/NMS (Global Market)\nZugrundeliegender Markt Aktien",
        ),
        isin=ISIN,
        source_url=documents.kid_fetch_url("J.P. Morgan SE", ISIN),
    )
    assert result.reference_venue_mic == "XNMS"
    assert result.last_trading_venue_mic is None


def _vontobel_text():
    return f"""Basisinformationsblatt
Produkt
Optionsschein auf SYNTHETIC AG
ISIN: {ISIN} / WKN: TEST12
Emittent: Vontobel Financial Products GmbH, synthetic fixture
Produkt
Währung des Pr odukts EUR
Bewertungstag 19. März 2027
Optionstyp Call
Rückzahlungstermin 5 Bankgeschäftstage nach dem Ausübungstag
oder Bewertungstag
Basiswert
SYNTHETIC AG
Typ Namenaktie
ISIN {UNDERLYING}
Währung USD
Referenzbörse XETRA
Referenzpreis Schlusskurs an der Referenzbörse
Bezugsverhältnis 0,1
Basispreis USD 66,00
"""


def test_vontobel_original_has_no_invented_payment_date_or_unit():
    url = documents.kid_fetch_url("Vontobel Financial Products GmbH", ISIN)
    assert url == f"https://derinet.vontobel.ch/api/kid?isin={ISIN}&language=de"
    assert documents.kid_url("Vontobel Financial Products GmbH", ISIN, speculative=True) is None
    facts = documents.extract_kid(synthetic_kid_pdf(_vontobel_text()), isin=ISIN, source_url=url)
    assert facts.underlying_isin == UNDERLYING
    assert facts.reference_venue_mic == "XETR"
    assert facts.currency == "EUR"
    assert facts.product_end_on == date(2027, 3, 19)
    assert facts.product_end_basis == "FINAL_VALUATION_DAY"
    assert facts.payment_on is None
    assert facts.unit is None
    assert facts.last_trading_on is None
    assert facts.strike == Decimal("66.00")
    assert facts.ratio == Decimal("0.1")
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"):
        documents.extract_kid_text(
            _vontobel_text().replace(f"ISIN: {ISIN}", f"ISIN: {SECOND_UNDERLYING}") + ISIN,
            isin=ISIN,
            source_url=url,
        )


def _ms_text():
    return f"""Basisinformationsblatt
Name des Produkts Call Optionsschein bezogen auf Stammaktien
Produktkennnummern ISIN: {ISIN} | WKN: TEST12
PRIIP-Hersteller Morgan Stanley & Co. International plc
Das Produkt hat eine feste Laufzeit und wird am 30.03.2027 fällig.
Ausübungszeitraum vom 18.11.2026 bis zum 18.03.2027 (einschließlich)
Basiswert Stammaktien der SYNTHETIC AG
(ISIN: {UNDERLYING}; Bloomberg: SYN Equity; RIC: SYN.DE)
Referenzstelle Xetra
Assetklasse Aktien Endgültiger Referenzpreis
Bewertungstag (1) 19.03.2027 (endgültiger Bewertungstag)
Währung des Produkts Euro (EUR)
Kursnotierung Stücknotiz
"""


def test_ms_final_valuation_not_voluntary_exercise_or_payment():
    url = documents.kid_fetch_url("Morgan Stanley & Co. International plc", ISIN)
    assert url == (
        "https://api.priiphub.com/hub/kid-portal/kid/identifier/"
        f"{ISIN}?documentType=pdf&jurisdiction=DE&language=DE"
    )
    assert documents.kid_url("Morgan Stanley", ISIN, speculative=True) is None
    facts = documents.extract_kid(synthetic_kid_pdf(_ms_text()), isin=ISIN, source_url=url)
    assert facts.underlying_isin == UNDERLYING
    assert facts.reference_venue_mic == "XETR"
    assert facts.product_end_on == date(2027, 3, 19)
    assert facts.product_end_basis == "FINAL_VALUATION_DAY"
    assert facts.payment_on == date(2027, 3, 30)
    assert facts.payment_basis == "MATURITY_PAYMENT_DAY"
    assert facts.unit == "CURRENCY_PER_WARRANT"
    assert facts.last_trading_on is None


def _ms_delivery(isin=ISIN):
    return (
        "https://com-priipcloud-hub-docs-ms-etp.s3.eu-central-1.amazonaws.com/"
        f"{isin}.pdf-11111111-2222-3333-4444-555555555555-12345.pdf?X-Amz-Signature=synthetic"
    )


@pytest.mark.asyncio
async def test_ms_one_pinned_redirect_only_and_exact_bytes():
    url = documents.kid_fetch_url("Morgan Stanley", ISIN)
    target = _ms_delivery()
    raw = synthetic_kid_pdf(_ms_text())
    requests = []

    def handle(request):
        requests.append(str(request.url))
        if str(request.url) == url:
            return httpx.Response(302, headers={"Location": target})
        assert str(request.url) == target
        return httpx.Response(200, content=raw)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        assert await documents.fetch_original(client, url) == raw
    assert requests == [url, target]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "target",
    [
        "https://example.test/other.pdf",
        _ms_delivery(SECOND_UNDERLYING),
        _ms_delivery().replace("https://", "http://"),
        _ms_delivery().replace("amazonaws.com/", "amazonaws.com:8443/"),
    ],
)
async def test_ms_unpinned_redirect_no_additional_request_or_signed_url_leak(target):
    url = documents.kid_fetch_url("Morgan Stanley", ISIN)
    requests = []

    def handle(request):
        requests.append(str(request.url))
        return httpx.Response(302, headers={"Location": target})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_HTTP_UNSUITABLE") as error:
            await documents.fetch_original(client, url)
    assert requests == [url]
    assert target not in str(error.value)


def test_vontobel_exact_nyse_reference_is_not_a_warrant_listing():
    facts = documents.extract_kid_text(
        _vontobel_text().replace("Referenzbörse XETRA", "Referenzbörse NYSE"),
        isin=ISIN,
        source_url=documents.kid_fetch_url("Vontobel Financial Products GmbH", ISIN),
    )
    assert facts.reference_venue_mic == "XNYS"
    assert facts.last_trading_venue_mic is None
