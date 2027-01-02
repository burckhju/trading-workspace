"""Sector flow, all-member baseline and read-only FT-005/FT-006 integration."""

from datetime import UTC, date, datetime, time
from decimal import Decimal

import pytest

from app.features.candidate.domain.runtime_definition import adapt_candidate_runtime_definition
from app.features.market.service.sector_proposals import SECTOR_PROPOSALS
from app.features.market_data.domain.review_calendars import NYSE_CALENDAR, calendar_days
from app.features.scanner.inputs import ScannerInput
from app.features.scanner.service import screen


def _rules(*allowed):
    return adapt_candidate_runtime_definition(
        model_key="TOP_DOWN_CANDIDATE",
        version=7,
        definition={
            "schema": "TOP_DOWN_CANDIDATE/2.0",
            "direction": "LONG",
            "market_context_allowed": list(allowed),
        },
    )


def _dated_price(symbol, rate, sessions, source):
    closes = []
    for i, day in enumerate(sessions):
        close = Decimal(str(round(100 * (1 + rate) ** i, 5)))
        closes.append(
            {
                "date": day,
                "open": close,
                "high": close + 1,
                "low": close - 1,
                "close": close,
                "quality_status": "VALID",
            }
        )
    return {"symbol": symbol, "closes": closes, **source}


@pytest.fixture
def dataset():
    sessions = [
        d.session_date
        for d in calendar_days(NYSE_CALENDAR)
        if d.status == "SESSION" and d.session_date <= date(2026, 11, 30)
    ][-252:]
    start = sessions[0]
    cutoff = datetime.combine(sessions[-1], time(22), UTC)
    source = {"source": "synthetische Prüfquelle", "known_at": cutoff}
    weights = {"45": 40, "20": 30, "35": 20, "50": 20, "30": 0}
    sectors = [
        {
            "sector": proposal.code,
            "etf": proposal.ticker,
            "flows": [
                {
                    "date": d,
                    "net_flow_usd": weights.get(proposal.code, -40),
                    "prior_aum_usd": 1000 if d == sessions[-20] else 5000,
                    **source,
                }
                for d in sessions[-20:]
            ],
        }
        for proposal in SECTOR_PROPOSALS
    ]
    members = [
        {"symbol": symbol, "name": symbol, "sector": sector, "valid_from": start, **source}
        for symbol, sector in (("FIRST", "45"), ("SECOND", "45"), ("WEAK", "45"), ("ENERGY", "10"))
    ]
    prices = [_dated_price("SPX", 0.001, sessions, source)]
    for symbol in ("XLK", "XLE"):
        prices.append(_dated_price(symbol, 0.003, sessions, source))
    for symbol, rate in (("FIRST", 0.007), ("SECOND", 0.005), ("WEAK", 0.001), ("ENERGY", 0.006)):
        prices.append(_dated_price(symbol, rate, sessions, source))
    return {
        "schema_version": "1",
        "data_kind": "SYNTHETIC",
        "universe_scope": "COMPLETE",
        "expected_member_count": len(members),
        "sessions": sessions,
        "as_of": sessions[-1],
        **source,
        "members": members,
        "sectors": sectors,
        "prices": prices,
        "fundamentals": [
            {
                "symbol": "FIRST",
                "period_end": sessions[-30],
                "eps_growth_pct": 5,
                "revenue_growth_pct": 4,
                "outlook": "Bestätigt",
                "forward_pe": 14.5,
                "peers": [
                    {"symbol": "SECOND", "forward_pe": 18},
                    {"symbol": "WEAK", "forward_pe": 10},
                ],
                **source,
            }
        ],
        "setups": [
            {
                "symbol": "FIRST",
                "as_of": sessions[-2],
                "entry": 100,
                "stop": 90,
                "target1": 121,
                "target2": 133,
                **source,
            }
        ],
    }


def _run(data, rules=None):
    return screen(ScannerInput.model_validate(data), rules)


def test_flows_and_technical_baseline_are_separate_and_reproducible(dataset):
    data = _run(dataset, _rules("FAVORABLE"))
    assert data["market_context"] == "FAVORABLE"
    assert data["study"]["evaluated_count"] == 4
    assert data["study"]["without_flow"] == ["ENERGY", "FIRST", "SECOND"]
    assert data["study"]["with_flow"] == ["FIRST", "SECOND"]
    assert data["study"]["excluded"] == ["ENERGY", "WEAK"]
    assert data["candidate_model_version"] == "7"
    assert [s["etf"] for s in data["sectors"] if s["selected"]] == ["XLK", "XLI", "XLC"]
    # XLC and XLV tie; the documented ETF-symbol tie break supplies the third seat.
    first_sector = data["sectors"][0]
    assert Decimal(first_sector["flow_20d_usd"]) == 800
    assert Decimal(first_sector["flow_5d_usd"]) == 200
    assert Decimal(first_sector["flow_20d_pct_aum"]) == 80
    assert first_sector["long_trend"] == "POSITIVE"
    assert Decimal(first_sector["relative_strength_pct_points"]) > 2
    stocks = data["stocks"]
    assert [s["symbol"] for s in stocks] == ["FIRST", "SECOND", "WEAK", "ENERGY"]
    assert [s["status"] for s in stocks] == ["PLANNING_SCENARIO", "WATCH", "EXCLUDED", "EXCLUDED"]
    assert stocks[3]["technical_qualification"] == "QUALIFIED"
    assert stocks[2]["technical_qualification"] == "NOT_QUALIFIED"
    assert any("Kriterium verfehlt" in text for text in stocks[2]["reasons"])
    first = stocks[0]
    assert (
        Decimal(first["relative_strength_pct_points"])
        > Decimal(stocks[1]["relative_strength_pct_points"])
        > 2
    )
    assert Decimal(first["crv"]) == Decimal("2.1")
    assert first["quality"] == "GOOD"
    assert Decimal(first["sma_50"]) > Decimal(first["sma_200"])
    assert first["fundamentals_source"] == dataset["source"]
    assert first["fundamentals_period_end"] == dataset["fundamentals"][0]["period_end"].isoformat()
    assert first["outlook"] == "Bestätigt" and len(first["peers"]) == 2
    assert Decimal(first["eps_growth_pct"]) == 5 and Decimal(first["forward_pe"]) == Decimal("14.5")
    assert data["member_count"] == data["expected_member_count"] == 4
    # Same snapshot with a different physical enumeration must project the same sorted model output.
    dataset["prices"].reverse()
    dataset["members"].reverse()
    dataset["sectors"].reverse()
    assert _run(dataset, _rules("FAVORABLE")) == data


def test_no_fabricated_flow_ranking_with_missing_member_and_no_zero_imputation(dataset):
    row = dataset["sectors"][0]
    row["flows"].pop(0)
    dataset["universe_scope"] = "PARTIAL"
    dataset["expected_member_count"] = 503
    result = _run(dataset, _rules("FAVORABLE"))
    incomplete = next(s for s in result["sectors"] if s["sector"] == row["sector"])
    assert incomplete["flow_20d_usd"] is None
    assert Decimal(incomplete["flow_5d_usd"]) == -200
    assert all(s["rank"] is None and not s["selected"] for s in result["sectors"])
    assert all(s["status"] == "NOT_EVALUABLE" for s in result["stocks"])
    assert any(s["technical_qualification"] == "QUALIFIED" for s in result["stocks"])
    assert result["universe_scope"] == "PARTIAL" and result["member_count"] == 4


def test_only_strict_positive_flows_select_and_aum_is_optional(dataset):
    for row in dataset["sectors"]:
        for flow in row["flows"]:
            flow["net_flow_usd"] = 1 if row["etf"] == "XLK" else 0
            flow["prior_aum_usd"] = None
    result = _run(dataset, _rules("FAVORABLE"))
    assert [s["etf"] for s in result["sectors"] if s["selected"]] == ["XLK"]
    leader = result["sectors"][0]
    assert leader["flow_20d_pct_aum"] is None and leader["flow_20d_usd"] is not None
    assert any("Fondsvermögen" in reason for reason in leader["reasons"])


@pytest.mark.parametrize(
    ("target1", "target2", "expected_crv"),
    [(120, 150, Decimal(2)), (121, None, None), (89, 100, None)],
)
def test_setup_is_optional_context_and_risk_reward_boundary_is_strict(
    dataset, target1, target2, expected_crv
):
    dataset["setups"][0].update(target1=target1, target2=target2)
    stock = _run(dataset, _rules("FAVORABLE"))["stocks"][0]
    assert stock["status"] == "WATCH" and stock["technical_qualification"] == "QUALIFIED"
    assert (Decimal(stock["crv"]) if stock["crv"] is not None else None) == expected_crv


@pytest.mark.parametrize(
    ("field", "incomplete", "reason"),
    [
        ("revenue_growth_pct", None, "Umsatzentwicklung"),
        ("eps_growth_pct", None, "Gewinns je Aktie"),
        ("outlook", "", "Unternehmensausblick"),
        ("forward_pe", -4, "erwartetes KGV der Aktie"),
        (
            "peers",
            [{"symbol": "SECOND", "forward_pe": 18}, {"symbol": "WEAK", "forward_pe": -3}],
            "Vergleichsunternehmen",
        ),
    ],
)
def test_risk_reward_does_not_promote_an_undocumented_fundamental_case(
    dataset, field, incomplete, reason
):
    dataset["fundamentals"][0][field] = incomplete
    stock = _run(dataset, _rules("FAVORABLE"))["stocks"][0]
    assert stock["status"] == "WATCH"
    assert stock["technical_qualification"] == "QUALIFIED"
    assert Decimal(stock["crv"]) == Decimal("2.1")
    assert any(reason in message for message in stock["reasons"])


def test_two_percentage_points_is_neutral_for_each_relative_strength_comparison(dataset):
    for symbol, final in (("SPX", 110), ("XLK", 112), ("FIRST", 114)):
        series = next(price for price in dataset["prices"] if price["symbol"] == symbol)
        for day, price in ((-61, 100), (-1, final)):
            series["closes"][day].update(open=price, low=price, high=price, close=price)
    result = _run(dataset, _rules("FAVORABLE"))
    assert Decimal(result["sectors"][0]["relative_strength_pct_points"]) == 2
    stock = next(row for row in result["stocks"] if row["symbol"] == "FIRST")
    assert Decimal(stock["relative_strength_pct_points"]) == 2
    assert stock["technical_qualification"] == "NOT_QUALIFIED"
    assert (
        sum("Relative Stärke" in message and "verfehlt" in message for message in stock["reasons"])
        == 2
    )


def test_full_fundamentals_and_source_precision_limits(dataset):
    dataset["fundamentals"].clear()
    first = _run(dataset, _rules("FAVORABLE"))["stocks"][0]
    assert first["status"] == "WATCH" and Decimal(first["crv"]) == Decimal("2.1")
    assert any("Fundamentaldaten" in reason for reason in first["reasons"])
    benchmark = next(p for p in dataset["prices"] if p["symbol"] == "SPX")
    for idx, price in ((-61, "0.000000000001"), (-1, "99999999999999999999")):
        benchmark["closes"][idx].update(open=price, high=price, low=price, close=price)
    extreme = _run(dataset, _rules("FAVORABLE"))
    assert Decimal(extreme["sectors"][0]["relative_strength_pct_points"]) < Decimal("-1e30")


def test_missing_prices_governance_and_source_quality_remain_visible(dataset):
    first = next(p for p in dataset["prices"] if p["symbol"] == "FIRST")
    first["closes"].pop(-20)
    second = next(p for p in dataset["prices"] if p["symbol"] == "SECOND")
    del second["closes"][-1]["quality_status"]
    result = _run(dataset, _rules("FAVORABLE"))
    stocks = {s["symbol"]: s for s in result["stocks"]}
    assert stocks["FIRST"]["technical_qualification"] == "NOT_EVALUABLE"
    assert stocks["FIRST"]["relative_strength_pct_points"] is None
    assert stocks["FIRST"]["high_52w"] is None
    assert stocks["SECOND"]["quality"] == "LIMITED"
    assert any("Quellenqualität" in reason for reason in stocks["SECOND"]["reasons"])
    ungoverned = _run(dataset)
    assert ungoverned["candidate_model_version"] is None
    assert all(s["technical_qualification"] == "NOT_EVALUABLE" for s in ungoverned["stocks"])
    assert ungoverned["sectors"][0]["selected"]


def test_52_week_high_uses_full_252_daily_highs(dataset):
    first = next(p for p in dataset["prices"] if p["symbol"] == "FIRST")
    first["closes"][5]["high"] = 800
    stock = _run(dataset, _rules("FAVORABLE"))["stocks"][0]
    assert Decimal(stock["high_52w"]) == 800
    assert Decimal(stock["distance_high_52w_pct"]) == (Decimal(stock["close"]) / 800 - 1) * 100


def test_governed_market_context_changes_the_actual_scan(dataset):
    # A short pullback, with the existing 50/200 long structure still intact.
    benchmark = next(p for p in dataset["prices"] if p["symbol"] == "SPX")
    benchmark["closes"] = _dated_price("SPX", 0.002, dataset["sessions"], {})["closes"]
    last = benchmark["closes"][-1]
    value = last["close"] * Decimal("0.967")
    last.update(close=value, low=value - 1)
    for allowed, status in [
        (("FAVORABLE",), "NOT_QUALIFIED"),
        (("FAVORABLE", "CAUTIOUS"), "QUALIFIED"),
    ]:
        result = _run(dataset, _rules(*allowed))
        assert result["market_context"] == "CAUTIOUS"
        assert result["stocks"][0]["technical_qualification"] == status
