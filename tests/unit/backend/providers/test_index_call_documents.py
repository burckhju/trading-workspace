"""Synthetic replicas of the two reviewed table shapes, no depot identifiers."""

from datetime import date
from decimal import Decimal

import pytest

from app.providers.product_review_documents import extract_kid, kid_fetch_url, kid_url
from tests.unit.backend.providers.index_call_fixture import HSBC, INDEX, JPM, PRODUCT
from tests.unit.backend.providers.product_review_document_fixture import (
    synthetic_kid_pdf,
)


def read(text, issuer):
    return extract_kid(
        synthetic_kid_pdf(text), isin=PRODUCT, source_url=kid_fetch_url(issuer, PRODUCT)
    )


def test_hsbc_table_preserves_points_and_unscoped_last_day():
    assert kid_url("HSBC", PRODUCT, speculative=True) is None
    assert kid_fetch_url("HSBC Something", PRODUCT) is None
    result = read(HSBC, "HSBC Trinkaus & Burkhardt GmbH")
    assert result.wkn == "TEST12" and result.underlying_isin == INDEX
    assert result.strike == Decimal("1234") and result.strike_currency_code is None
    assert result.currency == "EUR" and result.underlying_currency == "USD"
    assert result.product_end_on == date(2031, 5, 16)
    assert result.last_trading_on == date(2031, 5, 15)
    assert result.last_trading_venue_mic is result.payment_on is None
    assert result.reference_venue_mic is None
    assert result.unit == "CURRENCY_PER_WARRANT"
    assert read(HSBC.split("Kleinste")[0], "HSBC").unit is None


def test_jpm_index_table_is_not_a_stock_or_a_fixed_payment():
    result = read(JPM, "JPMorgan")
    assert result.isin == PRODUCT and result.underlying_isin == INDEX
    assert result.ratio == Decimal("0.1") and result.strike is None
    assert result.product_end_on == date(2031, 5, 16)
    assert result.product_end_basis == "FINAL_VALUATION_DAY"
    assert result.payment_on == date(2031, 5, 23)
    assert result.payment_qualifier == "EXPECTED"
    assert result.reference_venue_mic is result.last_trading_on is None
    assert read(JPM.replace("Stücknotiz", "Prozentnotiz"), "JPMorgan").unit is None


@pytest.mark.parametrize(("issuer", "text"), [("HSBC", HSBC), ("JPMorgan", JPM)])
@pytest.mark.parametrize(
    "change", ["swap", "wrong_source", "example", "issuer", "duplicate", "wkn"]
)
def test_confusable_rows_do_not_certify_an_identity(issuer, text, change):
    url = kid_fetch_url(issuer, PRODUCT)
    if change == "wkn":
        text = (
            text.replace("TEST12", "SYN004", 1)
            if issuer == "HSBC"
            else text.replace("WKN: TEST12", "WKN: SYN004")
        )
    if change == "swap":
        text = text.replace(PRODUCT, INDEX).replace(f"({INDEX})", f"({PRODUCT})")
    if change == "example":
        text = text.replace("Basiswert ", "Beispiel ")
    if change == "issuer":
        text = text.replace("HSBC Trinkaus", "Other").replace("J.P. Morgan", "Other")
    if change == "wrong_source":
        url += "?altered=1"
    if change == "duplicate":
        text += "\nProdukt-ISIN: US00SYNTH029"
    with pytest.raises(ValueError, match=r"IDENTITY_UNVERIFIED|SOURCE_BINDING_MISMATCH"):
        extract_kid(synthetic_kid_pdf(text), isin=PRODUCT, source_url=url)


@pytest.mark.parametrize(
    "conflict", ["Bewertungstag: 17.05.2031", "Rückzahlungstermin: 29.05.2031"]
)
def test_conflicting_index_date_cannot_be_chosen_by_first_match(conflict):
    with pytest.raises(ValueError, match="IDENTITY_UNVERIFIED"):
        read(JPM + "\n" + conflict, "JPMorgan")
