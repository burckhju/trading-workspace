"""Synthetic original quote clocks; never compare entry, mixed routes or old retrievals."""

import gzip
from collections import Counter
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import httpx
import pytest
from tests.unit.backend.features.notification.test_status_formatter import row

from app.core.config.gettex import GettexDelayedSettings
from app.features.market_data.domain.review_calendars import ReviewDay
from app.features.market_data.domain.source_file_evidence import SourceFileEvidence
from app.features.market_data.persistence.quote_identity import QuoteIdentity
from app.features.market_data.service.quote_history import capture_quote_sample
from app.features.market_data.service.quote_suitability import (
    assess_indicative_rule_quote,
)
from app.features.market_data.service.types import WarrantQuoteRequest
from app.features.market_data.service.warrant_price_history import (
    HistoricalPricePoint,
    HistoricalPriceSeries,
    WarrantPriceHistory,
    _sample,
    _series,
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
from app.providers.gettex_delayed import adapter as gettex_module
from app.providers.gettex_delayed.adapter import GettexDelayedWarrantQuoteAdapter

NOW = datetime(2026, 12, 30, 21, 45, tzinfo=UTC)
TODAY = datetime(2026, 12, 30, 12, 55, tzinfo=UTC)
PRIOR = datetime(2026, 12, 29, 20, 55, tzinfo=UTC)
ISIN = "XX0000000001"
LISTING = uuid4()


def point(
    at, price, *, storage="SAMPLE", status="TWO_SIDED_WITHIN_AGE_LIMIT", basis=None
):
    close = (
        TODAY.replace(minute=0) + timedelta(hours=1)
        if at == TODAY
        else (PRIOR.replace(minute=0) + timedelta(hours=1) if at == PRIOR else None)
    )
    receipt = close + timedelta(minutes=15) if close else at + timedelta(minutes=15)
    evidence = (
        SourceFileEvidence(
            f"pretrade.{close:%Y%m%d.%H.%M}.mund.csv.gz",
            close - timedelta(minutes=15),
            close,
            "1" * 64,
            42,
            True,
            receipt,
            True,
            1,
            "QUOTE_FOUND",
        )
        if close and basis is None
        else None
    )
    return HistoricalPricePoint(
        str(uuid4()),
        at,
        Decimal(price),
        receipt,
        receipt,
        status,
        storage,
        basis,
        evidence,
        None,
        True,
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
        quote_retrieved_at=TODAY.replace(minute=0) + timedelta(hours=1, minutes=15),
        selected_source="GETTEX_DELAYED",
        isin=ISIN,
        provider_exchange_code="MUND",
        quote_venue_mic="MUND",
        source_mode="OFFICIAL_DELAYED_PRETRADE",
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
        "OFFICIAL_DELAYED_PRETRADE",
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
    position = row(
        position_id=v.position_id, product_name="SYNTHETIC", product_wkn="SYN001"
    )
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
        compare_daily_prices(
            value(), history(replace(series(), **changes)), windows, NOW
        )
        is None
    )


@pytest.mark.parametrize(
    "prior_at", [PRIOR - timedelta(days=1), PRIOR - timedelta(hours=2), TODAY]
)
def test_no_stale_prior_day_or_wrong_close_window(prior_at):
    windows = gettex_windows(NOW)
    assert windows is not None
    incomplete = replace(
        series(), points=(point(prior_at, "1.00"), point(TODAY, "1.25"))
    )
    assert compare_daily_prices(value(), history(incomplete), windows, NOW) is None


def test_retained_only_old_or_ambiguous_evidence_is_not_new_price():
    windows = gettex_windows(NOW)
    assert windows is not None
    retained = replace(
        series(),
        points=(point(PRIOR, "1.00"), point(TODAY, "1.25", storage="RETAINED")),
    )
    assert compare_daily_prices(value(), history(retained), windows, NOW) is None
    assert (
        compare_daily_prices(
            replace(value(), quote_original_bid_at=PRIOR),
            history(series()),
            windows,
            NOW,
        )
        is None
    )
    assert (
        compare_daily_prices(
            value(),
            history(series(), replace(series(), identity_key="old mapping")),
            windows,
            NOW,
        )
        is None
    )
    assert (
        compare_daily_prices(
            value(), replace(history(series()), truncated=True), windows, NOW
        )
        is None
    )


def test_xstu_trade_pair_needs_both_session_dates_and_same_kind_and_original_time():
    days = (
        ReviewDay(date(2026, 12, 29), "SESSION"),
        ReviewDay(date(2026, 12, 30), "SESSION"),
    )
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
        compare_daily_prices(
            v, history(replace(s, price_kind="PREVIOUS_CLOSE")), wins, NOW
        )
        is None
    )
    assert xstu_windows(NOW, days[1:], kind="LAST_TRADE") is None
    assert (
        xstu_windows(
            NOW, (ReviewDay(date(2026, 12, 29), "UNKNOWN"), days[1]), kind="LAST_TRADE"
        )
        is None
    )


def test_chunking_has_utf16_boundaries_and_no_missing_position_rows():
    text = "\n".join(
        f"{i}. " + "🚀" * 45 + " Tagesänderung nicht belegbar" for i in range(120)
    )
    parts = telegram_chunks(text)
    assert len(parts) > 1
    assert all(len(part.encode("utf-16-le")) // 2 <= 4096 for part in parts)
    rejoined = "\n".join(part.split("\n", 1)[1] for part in parts)
    assert rejoined == text
    assert telegram_chunks("one status") == ("one status",)


@pytest.mark.asyncio
async def test_real_native_final_file_to_sample_and_end_of_day_digest(monkeypatch):
    # The reviewed early close on 30 December is 13:00 UTC; previous day 21:00.
    # A row just one second before close is correctly STALE at close+900s.
    closes = [
        PRIOR.replace(minute=0) + timedelta(hours=1),
        TODAY.replace(minute=0) + timedelta(hours=1),
    ]
    clock = [closes[0] + timedelta(minutes=15)]
    calls = []
    workspace, warrant = uuid4(), uuid4()
    identity = QuoteIdentity(
        "final-file-test",
        ISIN,
        "SYN001",
        "EUR",
        "MUND",
        "MUND",
        warrant_listing_id=LISTING,
    )

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock[0]

    def reply(request):
        close = clock[0] - timedelta(minutes=15)
        assert request.url.path.endswith(f"pretrade.{close:%Y%m%d.%H.%M}.mund.csv.gz")
        calls.append(request.url.path)
        observed = close - timedelta(seconds=1)
        bid = "1.00" if close == closes[0] else "1.25"
        raw = f"{ISIN},{observed:%H:%M:%S.%f},EUR,{bid},100,1.30,100\n"
        return httpx.Response(200, content=gzip.compress(raw.encode()))

    # Only network and dependency identity/storage plumbing are substituted.
    # Adapter, gzip parser, screenshot-independent capture, model payload,
    # history projection, comparison, and digest formatter are real.
    monkeypatch.setattr(gettex_module, "datetime", Clock)
    sink = Mock(scalar=AsyncMock(return_value=None))
    rows = []
    sink.add.side_effect = rows.append
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = GettexDelayedWarrantQuoteAdapter(
            database=Mock(),
            settings=GettexDelayedSettings(enabled=True, private_use_confirmed=True),
            client=client,
        )
        monkeypatch.setattr(
            adapter, "_resolve_identity", AsyncMock(return_value=identity)
        )
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={ISIN}))
        for close in closes:
            clock[0] = close + timedelta(minutes=15)
            request = WarrantQuoteRequest(workspace, LISTING, uuid4(), clock[0])
            result = await adapter.get_warrant_listing_quote(request)
            quote = result.data
            assert quote is not None
            assert quote.observed_at == close - timedelta(seconds=1)
            assert result.retrieved_at == clock[0]
            assert quote.max_quote_age_seconds == 900
            assert (clock[0] - quote.observed_at).total_seconds() == 901
            rule = assess_indicative_rule_quote(
                result,
                identity=identity,
                provider="GETTEX_DELAYED",
                now=clock[0],
                max_age_seconds=3600,
            )
            assert not rule.eligible and rule.reason == "WARRANT_QUOTE_STALE"
            await capture_quote_sample(
                sink,
                request=request,
                warrant_id=warrant,
                provider="GETTEX_DELAYED",
                identity=identity,
                result=result,
                reason=None,
                captured_at=clock[0],
            )
            assert rows[-1].status == "STALE"
            assert rows[-1].payload["source_file_evidence"]["file_name"] == (
                f"pretrade.{close:%Y%m%d.%H.%M}.mund.csv.gz"
            )
    assert len(calls) == 2  # one per normal synthetic closing attempt, none by digest

    def projected():
        return history(
            *_series(
                [_sample(r) for r in rows],
                isin=ISIN,
                start=None,
                now=NOW,
                excluded=Counter(),
            )
        )

    v = replace(
        value(),
        wkn="SYN001",
        quote_original_bid_at=quote.observed_at,
        quote_observed_at=quote.observed_at,
        quote_retrieved_at=result.retrieved_at,
    )
    windows = gettex_windows(NOW)
    assert windows is not None
    change = compare_daily_prices(v, projected(), windows, NOW)
    assert change is not None and change.percent == Decimal("25.00")
    assert change.current_at == closes[1] - timedelta(seconds=1)
    assert change.previous_at == closes[0] - timedelta(seconds=1)
    position = row(
        position_id=v.position_id, product_name="SYNTHETIC", product_wkn="SYN001"
    )
    status = OperationalPositionsResponse(generated_at=NOW, positions=[position])
    assert "25,00" in format_status_preview(status, {position.position_id: change})
    # Losing genuine persisted proof must fail closed even when quote, original
    # time, and STALE status are otherwise identical.
    rows[-1].payload["source_file_evidence"] = None
    assert compare_daily_prices(v, projected(), windows, NOW) is None
    assert "Tagesänderung nicht belegbar" in format_status_preview(status, {})
    assert len(calls) == 2


@pytest.mark.parametrize(
    "defect", ["wrong_file", "missing_ask", "unknown_wkn", "no_file", "wrong_receipt"]
)
def test_stale_final_sample_requires_exact_positive_two_sided_file_proof(defect):
    original = series()
    previous, current = original.points
    current = replace(current, status="STALE")
    if defect == "wrong_file":
        current = replace(
            current,
            source_file_evidence=replace(
                current.source_file_evidence,
                file_name="pretrade.20261230.12.45.mund.csv.gz",
            ),
        )
    elif defect == "missing_ask":
        current = replace(current, verified_two_sided=False)
    elif defect == "unknown_wkn":
        current = replace(current, quote_wkn="OTHER1")
    elif defect == "no_file":
        current = replace(current, source_file_evidence=None)
    else:
        current = replace(
            current, retrieved_at=current.retrieved_at + timedelta(seconds=1)
        )
    windows = gettex_windows(NOW)
    assert windows is not None
    assert (
        compare_daily_prices(
            value(),
            history(replace(original, points=(previous, current))),
            windows,
            NOW,
        )
        is None
    )
