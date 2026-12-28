"""Real file boundaries for scanner preparation and forward-only outcome comparison."""

import json
import runpy
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from app.features.scanner.inputs import published_sessions

ROOT = Path(__file__).resolve().parents[4]


def helper(name, function):
    return runpy.run_path(str(ROOT / "scripts" / f"scanner-{name}.py"))[function]


def test_bulk_exports_preserve_sources_and_latest_knowledge(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps({"as_of": "2026-01-05"}))
    (tmp_path / "sessions.csv").write_text("date\n2026-01-02\n2026-01-05\n")
    (tmp_path / "members.csv").write_text("symbol,name\nDEM,Demo\n")
    (tmp_path / "prices.csv").write_text(
        "symbol,date,source,known_at,open,high,low,close\n"
        "DEM,2026-01-05,fixture,2026-01-05T22:00:00Z,2,3,1,2\n"
        "DEM,2026-01-02,fixture,2026-01-03T08:00:00+01:00,2,3,1,2\n"
    )
    (tmp_path / "flows.csv").write_text("sector,etf,date,net_flow_usd\n45,XLK,2026-01-05,-1\n")
    result = helper("data", "pack")(tmp_path)
    assert result["prices"][0]["known_at"] == "2026-01-05T22:00:00Z"
    assert [bar["date"] for bar in result["prices"][0]["closes"]] == result["sessions"]
    assert result["sectors"][0]["flows"][0]["net_flow_usd"] == "-1"


def test_net_flow_uses_effective_day_prior_assets_and_received_timestamp():
    flow_rows = helper("flows", "flow_rows")
    sessions = [date(2026, 1, d) for d in [2, 5, 6, 7]]
    received = datetime(2026, 1, 10, 12, tzinfo=UTC)
    rows = [
        dict(date="2026-01-05", as_of_date="2026-01-02", nav=30, shares_outstanding=5, fund_flow=1),
        dict(date="2026-01-06", as_of_date="2026-01-05", nav=50, shares_outstanding=3, fund_flow=0),
        dict(date="2026-01-08", as_of_date="2026-01-07", nav=50, shares_outstanding=4, fund_flow=7),
    ]
    output = list(flow_rows("10", "XLE", rows, sessions, received))
    assert [(r["date"], r["net_flow_usd"], r["prior_aum_usd"]) for r in output] == [
        ("2026-01-05", 0, 150),
        ("2026-01-07", 7, None),
    ]
    assert output[0]["known_at"] == received.isoformat()
    assert output[0]["file_date"] == "2026-01-06"
    assert output[0]["prior_aum_date"] == "2026-01-02"
    assert output[0]["prior_aum_file_date"] == "2026-01-05"
    assert "reported_at" not in output[0]
    with pytest.raises(ValueError, match="Mehrdeutige"):
        list(flow_rows("10", "XLE", [*rows, {**rows[1], "fund_flow": 4}], sessions, received))


def test_replay_uses_next_session_after_publication_and_counts_missing():
    api = runpy.run_path(str(ROOT / "scripts" / "scanner-compare.py"))
    start = date(2025, 12, 1)
    days = [d for d in published_sessions() if d >= start][:23]
    rows = [
        {
            "symbol": "RENAMED" if ticker == "A" and day > days[10] else ticker,
            "isin": "US0000000002" if ticker == "A" else "",
            "mic": "XNAS" if ticker == "A" else "",
            "date": str(day),
            "close": str(value),
            "history_rights": "PERMITTED",
            "price_basis": "SPLIT_ADJUSTED_USD_PRICE",
            "source": "synthetic-v1",
            "adjustments_reference": "synthetic-v1",
            "rights_reference": "synthetic-v1",
            "quality_status": "VALID",
        }
        for day in days
        for ticker, value in (
            ("SPX", 100),
            ("A", 80 if day == days[5] else (120 if day == days[-1] else 100)),
        )
    ]
    value = {
        "id": "example",
        "sha256": "a" * 64,
        "created_at": "2025-12-02T23:01:00Z",
        "governance": {
            "activated_at": "2025-12-02T14:00:00Z",
            "status": "EXECUTABLE",
            "model_version": 1,
        },
        "result": {
            "price_basis": "SPLIT_ADJUSTED_USD_PRICE",
            "study": {
                "schema": "US_SECTOR_STUDY/1",
                "archive": {"history_rights": "PERMITTED", "roster_sha256": "b" * 64},
                "roster_sha256": "b" * 64,
                "gaps": [],
                "denominator": 2,
                "observation_sessions": [str(d) for d in days[2:]],
                "without_flow": ["A", "B"],
                "with_flow": ["A"],
                "listing_keys": {"A": "US0000000002@XNAS", "B": "US0000000010@XNAS"},
            },
            "as_of": str(days[0]),
            "known_at": "2025-12-02T23:00:00Z",
            "benchmark_symbol": "SPX",
            "data_kind": "MARKET",
            "universe_scope": "COMPLETE",
            "candidate_model_version": "1",
            "sectors": [
                {"sector": "10", "selected": True, "rank": 1},
                {"sector": "15", "selected": False, "rank": 4},
            ],
            "stocks": [
                {"symbol": "A", "sector": "10", "technical_qualification": "QUALIFIED"},
                {"symbol": "B", "sector": "15", "technical_qualification": "QUALIFIED"},
            ],
        },
    }
    output = api["compare"]([value], days, api["prices_from"](rows))
    assert output["runs"][0]["first_session"] == str(days[2])
    assert output["without_flow"]["missing_outcomes"] == 1
    assert output["with_flow"] == dict(
        ideas=1,
        complete_outcomes=1,
        missing_outcomes=0,
        mean_excess_return_20d_pp=20,
        worst_individual_drawdown_pct=-20,
    )
    assert output["runs"][0]["study"] == "FROZEN_BEFORE_WINDOW"
    with pytest.raises(ValueError, match="Handelskalender"):
        api["compare"]([value], days[:5] + days[6:], {})
    with pytest.raises(ValueError, match="Nutzungsrechte"):
        api["prices_from"]([{**rows[1], "history_rights": "UNKNOWN"}])
    # Delisting, ticker reuse or a missing observation must not silently shorten the cohort.
    for replacement in [
        {**rows[-1], "isin": "US0000000028"},
        {**rows[-1], "quality_status": "UNKNOWN"},
    ]:
        incomplete = api["compare"]([value], days, api["prices_from"]([*rows[:-1], replacement]))
        assert incomplete["with_flow"]["missing_outcomes"] == 1
        assert incomplete["with_flow"]["mean_excess_return_20d_pp"] is None
    value["created_at"] = "2026-01-15T10:00:00Z"
    assert api["compare"]([value], days, {})["runs"][0]["study"] == "HISTORICAL_REPLAY"
    value["result"]["study"]["with_flow"] = []
    with pytest.raises(ValueError, match="Vergleichsgruppe"):
        api["compare"]([value], days, {})
    value["result"]["study"]["with_flow"] = ["A"]
    value["result"]["study"]["gaps"] = ["HISTORY_RIGHTS_UNCONFIRMED"]
    with pytest.raises(ValueError, match="Studienbelege"):
        api["compare"]([value], days, {})
    del value["result"]["study"]
    with pytest.raises(ValueError, match="ohne eingefrorenen"):
        api["compare"]([value], days, {})
    value["result"]["data_kind"] = "SYNTHETIC"
    with pytest.raises(ValueError, match="reale"):
        api["compare"]([value], days, {})
