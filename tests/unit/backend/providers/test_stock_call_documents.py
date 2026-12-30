"""Narrow stock KID acceptance and genuine negative original-shaped controls."""

from datetime import date
from decimal import Decimal

import pytest

from app.features.market.contracts import is_canonical_isin
from app.providers.product_review_documents import extract_kid, kid_url
from tests.unit.backend.providers.index_call_fixture import INDEX, PRODUCT
from tests.unit.backend.providers.product_review_document_fixture import (
    synthetic_kid_pdf,
)
from tests.unit.backend.providers.stock_call_fixture import (
    HSBC_STOCK,
    SWISS,
    UNICREDIT_STOCK,
)


def read(text, issuer, *, source=None, isin=PRODUCT):
    return extract_kid(
        synthetic_kid_pdf(text), isin=isin, source_url=source or kid_url(issuer, isin)
    )


def test_hsbc_stock_call_original_shape_expiry_not_payment_or_venue():
    facts = read(HSBC_STOCK, "HSBC")
    assert facts.underlying_isin == INDEX and facts.underlying_currency == "USD"
    assert facts.strike == Decimal("123.45") and facts.strike_currency_code == "USD"
    assert facts.ratio == Decimal("0.10") and facts.option_direction == "CALL"
    assert facts.currency == "EUR" and facts.unit == "CURRENCY_PER_WARRANT"
    assert facts.product_end_on == date(2031, 5, 16)
    assert facts.product_end_basis == "EXERCISE_PERIOD_END"
    assert facts.last_trading_on == date(2031, 5, 15)
    assert facts.reference_venue_mic is facts.last_trading_venue_mic is facts.payment_on is None
    assert not facts.issues
    assert read(HSBC_STOCK.split("Kleinste")[0], "HSBC").unit is None
    assert read(HSBC_STOCK.replace("Stücknotiz", "Prozentnotiz"), "HSBC").unit is None


@pytest.mark.parametrize(
    "text",
    [
        HSBC_STOCK.replace("TEST12", "OTHER1", 1),
        HSBC_STOCK.replace(PRODUCT, INDEX),
        HSBC_STOCK.replace("HSBC Trinkaus", "Other"),
        HSBC_STOCK.replace("Call Optionsschein", "Call Open End-Turbo-Optionsschein"),
        HSBC_STOCK.replace("Basiswert (ISIN)", "Beispiel (ISIN)"),
        HSBC_STOCK.replace("bis\n16.05.2031", "bis\n17.05.2031"),
        HSBC_STOCK.replace("Basispreis 123,45 USD", "Basispreis 123,45 CHF"),
        HSBC_STOCK + "\nBasispreis 234,56 USD",
        HSBC_STOCK + "\nLetzter Börsenhandelstag 14.05.2031",
        HSBC_STOCK.replace("15.05.2031", "17.05.2031"),
        HSBC_STOCK + "\nProdukt-ISIN: US00SYNTH029",
        HSBC_STOCK.replace("Optionsscheintyp Call", "Optionsscheintyp Put"),
    ],
)
def test_hsbc_stock_call_does_not_select_conflicting_or_other_product(text):
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"):
        read(text, "HSBC")


def test_hsbc_stock_call_source_binding_does_not_accept_other_isin_or_uri():
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH"):
        read(HSBC_STOCK, "HSBC", source=kid_url("HSBC", INDEX))
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"):
        read(HSBC_STOCK, "HSBC", isin=INDEX)


def test_unicredit_nested_swiss_reference_is_not_exit_or_purchase_currency():
    assert is_canonical_isin(SWISS)
    facts = read(UNICREDIT_STOCK, "UniCredit")
    assert facts.underlying_isin == SWISS and facts.underlying_currency == "CHF"
    assert facts.currency == "EUR" and facts.reference_venue_mic == "XSWX"
    assert facts.product_end_on == date(2031, 5, 16)
    assert facts.product_end_basis == "FINAL_VALUATION_DAY"
    assert facts.payment_on == date(2031, 5, 23)
    assert facts.payment_basis == "FINAL_PAYMENT_DAY"
    assert facts.unit is facts.last_trading_on is facts.last_trading_venue_mic is None
    # A current legal-name variant is not a historical rebind instruction.
    replacement = read(
        UNICREDIT_STOCK.replace("UniCredit Bank GmbH", "UniCredit S.p.A."), "UniCredit"
    )
    assert replacement.underlying_isin == SWISS and replacement.issuer_name is None


def test_unicredit_missing_nested_row_keeps_dates_and_blocks_underlying():
    text = UNICREDIT_STOCK.replace("Emissionstag", "Beispieltag")
    facts = read(text, "UniCredit")
    assert facts.underlying_isin is facts.reference_venue_mic is None
    assert facts.product_end_on == date(2031, 5, 16)
    assert "PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS" in facts.issues
    assert "PRODUCT_DOCUMENT_UNDERLYING_CONFLICT" not in facts.issues


def test_unicredit_genuine_conflict_preserves_independent_product_date():
    facts = read(UNICREDIT_STOCK + f"\nBasiswert-ISIN: {INDEX}", "UniCredit")
    assert facts.underlying_isin is facts.reference_venue_mic is None
    assert "PRODUCT_DOCUMENT_UNDERLYING_CONFLICT" in facts.issues
    assert set(dict(facts.field_conflicts)["underlying_isin"]) == {INDEX, SWISS}
    assert facts.product_end_on == date(2031, 5, 16)
    duplicate = read(
        UNICREDIT_STOCK + f"\nBasiswert (ISIN) Second ({INDEX}) Emissionstag 01.01.2030",
        "UniCredit",
    )
    assert duplicate.underlying_isin is None
    assert "PRODUCT_DOCUMENT_UNDERLYING_CONFLICT" in duplicate.issues
    assert duplicate.product_end_on == date(2031, 5, 16)


def test_unicredit_other_example_isin_does_not_become_a_third_underlying():
    facts = read(UNICREDIT_STOCK + f"\nUnrelated example {INDEX}", "UniCredit")
    assert facts.underlying_isin == SWISS
    facts = read(
        UNICREDIT_STOCK.replace(
            "Maßgebliche Börse SIX Swiss Exchange", "Beispielbörse SIX Swiss Exchange"
        ),
        "UniCredit",
    )
    assert facts.underlying_isin == SWISS and facts.reference_venue_mic is None


@pytest.mark.parametrize(
    "text",
    [
        UNICREDIT_STOCK.replace(PRODUCT, INDEX),
        UNICREDIT_STOCK.replace("TEST12", "OTHER1"),
        UNICREDIT_STOCK.replace("Call Optionsschein", "Call Open End-Turbo-Optionsschein"),
        UNICREDIT_STOCK.replace("UniCredit Bank GmbH", "Other Bank GmbH"),
        UNICREDIT_STOCK + "\nProdukt-ISIN: US00SYNTH029",
    ],
)
def test_unicredit_identity_or_issuer_mismatch_not_accepted(text):
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"):
        read(text, "UniCredit")


def test_unicredit_exact_source_binding():
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH"):
        read(UNICREDIT_STOCK, "UniCredit", source=kid_url("UniCredit", INDEX))


def test_unicredit_currency_and_market_conflicts_leave_dates_independent():
    for conflict in (
        "Währung des Basiswerts: USD",
        "Maßgebliche Börse Deutsche Börse Xetra",
        "Maßgebliche Börse An unknown market",
    ):
        facts = read(UNICREDIT_STOCK + "\n" + conflict, "UniCredit")
        assert facts.reference_venue_mic is None
        assert "PRODUCT_DOCUMENT_REFERENCE_VENUE_CONFLICT" in facts.issues
        assert facts.product_end_on == date(2031, 5, 16)


@pytest.mark.parametrize(
    ("text", "wrong_issuer"),
    [(HSBC_STOCK, "UniCredit"), (UNICREDIT_STOCK, "BNP Paribas")],
)
def test_recognized_stock_layout_cannot_be_relabelled_as_another_issuer_source(text, wrong_issuer):
    with pytest.raises(ValueError, match="PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH"):
        read(text, wrong_issuer)
