"""Real file boundaries for scanner preparation and forward-only outcome comparison."""

import csv
import json
import runpy
import sys
from copy import deepcopy
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from app.features.market_data.domain.review_calendars import NYSE_CALENDAR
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


OBSERVED = datetime(2026, 1, 16, tzinfo=UTC)


@pytest.fixture
def study_files():
    api = runpy.run_path(str(ROOT / "scripts" / "scanner-compare.py"))
    start = date(2025, 12, 1)
    days = [d for d in published_sessions() if d >= start][:23]
    rows = [
        {
            "symbol": "RENAMED" if ticker == "A" and day > days[10] else ticker,
            "isin": "US0000000002" if ticker == "A" else "",
            "mic": "XNAS" if ticker == "A" else "",
            "date": str(day),
            "known_at": published_sessions()[day].isoformat(),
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
    roster_hash = "c1735e2c8ee3c01411fb5d4dbab2f18d39ffc450c49c3ec9f75da1187a5b70c3"
    value = {
        "id": "example",
        "expected_member_count": 2,
        "member_count": 2,
        "as_of": str(days[0]),
        "known_at": "2025-12-02T23:00:00Z",
        "method_version": "1.0.0",
        "sha256": "a" * 64,
        "created_at": "2025-12-02T23:01:00Z",
        "governance": {
            "activated_at": "2025-12-02T14:00:00Z",
            "status": "EXECUTABLE",
            "model_version": 1,
            "model_key": "TOP_DOWN_CANDIDATE",
            "definition": {
                "schema": "TOP_DOWN_CANDIDATE/2.0",
                "direction": "LONG",
                "market_context_allowed": ["FAVORABLE"],
            },
        },
        "result": {
            "expected_member_count": 2,
            "member_count": 2,
            "model_version": "1.0.0",
            "trend_model": "EOD_TREND_MOMENTUM",
            "trend_model_version": "1.0.1",
            "candidate_model_schema": "TOP_DOWN_CANDIDATE/2.0",
            "price_basis": "SPLIT_ADJUSTED_USD_PRICE",
            "study": {
                "schema": "US_SECTOR_STUDY/1",
                "archive": {
                    "source": "fixture",
                    "known_at": "2025-12-02T22:00:00Z",
                    "as_of": str(days[0]),
                    "history_rights": "PERMITTED",
                    "rights_reference": "fixture",
                    "adjustments_reference": "fixture",
                    "roster_sha256": roster_hash,
                },
                "calendar": NYSE_CALENDAR.source_version,
                "roster_sha256": roster_hash,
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
    return api, value, days, rows


def test_replay_uses_next_session_after_publication_and_counts_missing(study_files):
    api, value, days, rows = study_files
    output = api["compare"]([value], days, api["prices_from"](rows, OBSERVED), OBSERVED)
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
        api["compare"]([value], days[:5] + days[6:], {}, OBSERVED)
    with pytest.raises(ValueError, match="Nutzungsrechte"):
        api["prices_from"]([{**rows[1], "history_rights": "UNKNOWN"}], OBSERVED)
    # Delisting, ticker reuse or a missing observation must not silently shorten the cohort.
    for replacement in [
        {**rows[-1], "isin": "US0000000028"},
        {**rows[-1], "quality_status": "UNKNOWN"},
    ]:
        incomplete = api["compare"](
            [value], days, api["prices_from"]([*rows[:-1], replacement], OBSERVED), OBSERVED
        )
        assert incomplete["with_flow"]["missing_outcomes"] == 1
        assert incomplete["with_flow"]["mean_excess_return_20d_pp"] is None
    value["created_at"] = "2026-01-15T10:00:00Z"
    assert api["compare"]([value], days, {}, OBSERVED)["runs"][0]["study"] == "HISTORICAL_REPLAY"
    value["result"]["study"]["with_flow"] = []
    with pytest.raises(ValueError, match="Vergleichsgruppe"):
        api["compare"]([value], days, {}, OBSERVED)
    value["result"]["study"]["with_flow"] = ["A"]
    value["result"]["study"]["gaps"] = ["HISTORY_RIGHTS_UNCONFIRMED"]
    with pytest.raises(ValueError, match="Studienbelege"):
        api["compare"]([value], days, {}, OBSERVED)
    del value["result"]["study"]
    with pytest.raises(ValueError, match="ohne eingefrorenen"):
        api["compare"]([value], days, {}, OBSERVED)
    value["result"]["data_kind"] = "SYNTHETIC"
    with pytest.raises(ValueError, match="reale"):
        api["compare"]([value], days, {}, OBSERVED)


@pytest.mark.parametrize("change", ["keys", "sector", "archive_date", "run_size", "result_size"])
def test_verify_roster_against_actual_listings(study_files, change):
    api, value, days, _ = study_files
    result = value["result"]
    study = result["study"]
    if change == "keys":
        keys = study["listing_keys"]
        keys["A"], keys["B"] = keys["B"], keys["A"]
    elif change == "sector":
        result["stocks"][1]["sector"] = "20"
    elif change == "archive_date":
        study["archive"]["as_of"] = str(days[1])
    else:
        (value if change == "run_size" else result)["expected_member_count"] = 3
    with pytest.raises(ValueError, match="Archiv"):
        api["compare"]([value], days, {}, OBSERVED)


@pytest.mark.parametrize("change", ["definition", "scanner", "trend", "candidate"])
def test_same_model_required_for_pooled_study(study_files, change):
    api, value, days, _ = study_files
    second = deepcopy(value)
    result = second["result"]
    second["as_of"] = result["as_of"] = result["study"]["archive"]["as_of"] = str(days[1])
    if change == "definition":
        second["governance"]["definition"]["market_context_allowed"].append("CAUTIOUS")
    elif change == "scanner":
        second["method_version"] = result["model_version"] = "2.0.0"
    elif change == "trend":
        result["trend_model_version"] = "2.0.0"
    else:
        second["governance"]["model_version"] = 2
        result["candidate_model_version"] = "2"
    with pytest.raises(ValueError, match="Modellstände"):
        api["compare"]([value, second], days, {}, OBSERVED)


def test_close_and_knowledge_cutoff_including_short_session(study_files):
    api, value, days, rows = study_files
    last_close = published_sessions()[days[-1]]
    before = last_close - timedelta(seconds=1)
    prices = api["prices_from"](rows, last_close)
    assert api["compare"]([value], days, prices, before)["with_flow"]["missing_outcomes"] == 1
    with pytest.raises(ValueError, match="Beobachtungszeit"):
        api["prices_from"](rows, before)
    short = next(row for row in rows if row["date"] == "2025-12-24")
    with pytest.raises(ValueError, match="Handelsschluss"):
        api["prices_from"]([{**short, "known_at": "2025-12-24T17:59:59Z"}], OBSERVED)
    with pytest.raises(ValueError, match="Zeitzone"):
        api["prices_from"]([{**short, "known_at": "2025-12-24T18:00:00"}], OBSERVED)
    with pytest.raises(ValueError, match="Zukunft"):
        api["compare"]([value], days, {}, datetime.now(UTC) + timedelta(days=1))


@pytest.mark.parametrize("field", ["source", "rights_reference", "adjustments_reference"])
def test_blank_evidence_rejected(study_files, field):
    api, _, _, rows = study_files
    with pytest.raises(ValueError, match=r"Nutzungsrechte|Quellenrevision"):
        api["prices_from"]([{**rows[1], field: "   "}], OBSERVED)


@pytest.mark.parametrize(
    "content",
    [
        "history_rights, history_rights\nDENIED,PERMITTED",
        "source, ,known_at\nA,B,C",
        "source,known_at\nA",
        "source,known_at\nA,B,C",
    ],
)
def test_ambiguous_csv_rejected(tmp_path, content):
    path = tmp_path / "followup.csv"
    path.write_text(content)
    with pytest.raises(ValueError, match="Spalten"):
        helper("compare", "read_csv")(path)


def test_cli_records_cutoff_and_model_evidence(study_files, tmp_path, monkeypatch, capsys):
    api, value, days, rows = study_files
    sessions, prices, run = [tmp_path / name for name in ("sessions.csv", "prices.csv", "run.json")]
    sessions.write_text("date\n" + "\n".join(map(str, days)))
    run.write_text(json.dumps(value))
    with prices.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "scanner-compare.py",
            "--sessions",
            str(sessions),
            "--prices",
            str(prices),
            "--observed-at",
            OBSERVED.isoformat(),
            str(run),
        ],
    )
    api["main"]()
    output = json.loads(capsys.readouterr().out)
    assert output["purpose"] == "STUDY_ONLY"
    assert output["observed_at"] == OBSERVED.isoformat()
    assert output["models"]["definition_sha256"] == api["digest"](value["governance"]["definition"])
    assert output["with_flow"]["complete_outcomes"] == 1
