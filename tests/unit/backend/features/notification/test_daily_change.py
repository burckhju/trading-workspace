"""Synthetic original quote clocks; never compare entry, mixed routes or old retrievals."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from tests.unit.backend.features.notification.test_status_formatter import row

from app.features.market_data.domain.review_calendars import ReviewDay
from app.features.market_data.service.warrant_price_history import (
    HistoricalPricePoint,
    HistoricalPriceSeries,
    WarrantPriceHistory,
)
from app.features.notification.service.daily_change import (
    compare_daily_prices,
    gettex_windows,
    xstu_windows,
)
from app.features.notification.service.status_formatter import (
    format_status_preview,
    telegram_chunks,
)
from app.features.operational_workspace.api.dtos import OperationalPositionsResponse
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductValuationStatus,
)

NOW = datetime(2026, 12, 30, 21, 45, tzinfo=UTC)
TODAY = datetime(2026, 12, 30, 12, 55, tzinfo=UTC)
PRIOR = datetime(2026, 12, 29, 20, 55, tzinfo=UTC)
ISIN = "SYNTHETICISIN"
LISTING = uuid4()


def point(at, price, *, storage="SAMPLE", status="TWO_SIDED_WITHIN_AGE_LIMIT", basis=None):
    return HistoricalPricePoint(
        str(uuid4()),
        at,
        Decimal(price),
        at + timedelta(minutes=15),
        at + timedelta(minutes=15),
        status,
        storage,
        basis,
    )


def value(price="1.25"):
    return ProductPositionValuation(
        uuid4(),
        uuid4(),
        ProductValuationStatus.LAST_AVAILABLE,
        "SYNTHETIC",
        quote_listing_id=LISTING,
        currency="EUR",
        reference_price=Decimal(price),
        reference_price_type="BID",
        quote_observed_at=TODAY,
        quote_original_bid_at=TODAY,
        quote_retrieved_at=TODAY + timedelta(minutes=15),
        selected_source="GETTEX_DELAYED",
        isin=ISIN,
        provider_exchange_code="MUND",
        quote_venue_mic="MUND",
        source_mode="OFFICIAL_DELAYED",
        quote_retained=True,
    )


def series(price="1.25"):
    return HistoricalPriceSeries(
        "synthetic",
        "GETTEX_DELAYED",
        "identity-A",
        LISTING,
        ISIN,
        "EUR",
        "BID",
        "OFFICIAL_DELAYED",
        (point(PRIOR, "1.00"), point(TODAY, price)),
        provider_exchange_code="MUND",
        venue_mic="MUND",
    )


def history(*series):
    return WarrantPriceHistory(
        uuid4(), ISIN, NOW - timedelta(days=15), NOW, None, 2, 2, False, {}, series
    )


@pytest.mark.parametrize(
    "price,percent,delta",
    [("1.25", "25.00", "0.25"), ("0.80", "-20.00", "-0.20"), ("1.00", "0.00", "0.00")],
)
def test_exact_early_close_pairs_positive_negative_and_zero(price, percent, delta):
    windows = gettex_windows(NOW)
    assert windows is not None
    assert windows.current.end == datetime(2026, 12, 30, 13, tzinfo=UTC)
    assert windows.previous.end == datetime(2026, 12, 29, 21, tzinfo=UTC)
    v = value(price)
    result = compare_daily_prices(v, history(series(price)), windows, NOW)
    assert result is not None
    assert result.percent == Decimal(percent) and result.difference == Decimal(delta)
    assert result.previous_at == PRIOR and result.current_at == TODAY
    position = row(position_id=v.position_id, product_name="SYNTHETIC", product_wkn="SYN001")
    body = format_status_preview(
        OperationalPositionsResponse(generated_at=NOW, positions=[position]),
        {position.position_id: result},
    )
    assert "indikativ" in body and "kein persönlicher G/V" in body
    assert "EUR/Stk." in body and "MUND" in body
    assert "Tagesänderung nicht belegbar" not in body


@pytest.mark.parametrize(
    "changes",
    [
        {"currency": "USD"},
        {"provider": "SPARCERO"},
        {"warrant_listing_id": uuid4()},
        {"venue_mic": "MUNC"},
        {"price_kind": "LAST_TRADE"},
        {"source_mode": "OTHER"},
    ],
)
def test_never_mix_route_kind_currency_or_listing(changes):
    windows = gettex_windows(NOW)
    assert windows is not None
    assert (
        compare_daily_prices(value(), history(replace(series(), **changes)), windows, NOW) is None
    )


@pytest.mark.parametrize("prior_at", [PRIOR - timedelta(days=1), PRIOR - timedelta(hours=2), TODAY])
def test_no_stale_prior_day_or_wrong_close_window(prior_at):
    windows = gettex_windows(NOW)
    assert windows is not None
    incomplete = replace(series(), points=(point(prior_at, "1.00"), point(TODAY, "1.25")))
    assert compare_daily_prices(value(), history(incomplete), windows, NOW) is None


def test_retained_only_old_or_ambiguous_evidence_is_not_new_price():
    windows = gettex_windows(NOW)
    assert windows is not None
    retained = replace(
        series(), points=(point(PRIOR, "1.00"), point(TODAY, "1.25", storage="RETAINED"))
    )
    assert compare_daily_prices(value(), history(retained), windows, NOW) is None
    assert (
        compare_daily_prices(
            replace(value(), quote_original_bid_at=PRIOR), history(series()), windows, NOW
        )
        is None
    )
    assert (
        compare_daily_prices(
            value(), history(series(), replace(series(), identity_key="old mapping")), windows, NOW
        )
        is None
    )
    assert (
        compare_daily_prices(value(), replace(history(series()), truncated=True), windows, NOW)
        is None
    )


def test_xstu_trade_pair_needs_both_session_dates_and_same_kind_and_original_time():
    days = (ReviewDay(date(2026, 12, 29), "SESSION"), ReviewDay(date(2026, 12, 30), "SESSION"))
    wins = xstu_windows(NOW, days, kind="LAST_TRADE")
    assert wins is not None
    v = replace(
        value(),
        quote_listing_id=None,
        selected_source="SPARCERO",
        source_mode="POST_TRADE_REFERENCE_ONLY",
        provider_exchange_code="XSTU",
        quote_venue_mic="XSTU",
        reference_price_type="LAST_TRADE",
        quote_original_bid_at=None,
    )
    s = replace(
        series(),
        provider="SPARCERO",
        source_mode="POST_TRADE_REFERENCE_ONLY",
        warrant_listing_id=None,
        provider_exchange_code="XSTU",
        venue_mic="XSTU",
        price_kind="LAST_TRADE",
        points=(
            point(PRIOR, "1.00", status="REFERENCE_ONLY", basis="ORIGINAL_TRADE_TIME"),
            point(TODAY, "1.25", status="REFERENCE_ONLY", basis="ORIGINAL_TRADE_TIME"),
        ),
    )
    result = compare_daily_prices(v, history(s), wins, NOW)
    assert result is not None and result.label == "letzter gespeicherter Umsatz"
    assert (
        compare_daily_prices(v, history(replace(s, price_kind="PREVIOUS_CLOSE")), wins, NOW) is None
    )
    assert xstu_windows(NOW, days[1:], kind="LAST_TRADE") is None
    assert (
        xstu_windows(NOW, (ReviewDay(date(2026, 12, 29), "UNKNOWN"), days[1]), kind="LAST_TRADE")
        is None
    )


def test_chunking_has_utf16_boundaries_and_no_missing_position_rows():
    text = "\n".join(f"{i}. " + "🚀" * 45 + " Tagesänderung nicht belegbar" for i in range(120))
    parts = telegram_chunks(text)
    assert len(parts) > 1
    assert all(len(part.encode("utf-16-le")) // 2 <= 4096 for part in parts)
    rejoined = "\n".join(part.split("\n", 1)[1] for part in parts)
    assert rejoined == text
    assert telegram_chunks("one status") == ("one status",)
