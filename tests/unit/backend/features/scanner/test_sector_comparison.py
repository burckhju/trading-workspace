from decimal import Decimal

from tests.unit.backend.features.scanner.test_gd50 import snapshot

from app.features.scanner.gd50 import screen_gd50
from app.features.scanner.inputs import ScannerInput
from app.features.scanner.sector_comparison import sector_comparison


def test_periods_normalized_and_20_day_ranks_match_archived_method():
    inputs = ScannerInput.model_validate(snapshot())
    result = sector_comparison(inputs)
    assert [row["sessions"] for row in result["periods"]] == [5, 20, 60, 120]
    archived = screen_gd50(inputs)["gd50"]
    for period in result["periods"]:
        assert len(period["dates"]) == period["sessions"] + 1
        assert period["dates"][-1] == inputs.as_of.isoformat()
        assert len(period["series"]) == 12
        for row in period["series"]:
            if row["return_pct"] is not None:
                assert Decimal(row["points"][0]) == 0
                assert row["points"][-1] == row["return_pct"]
            if period["sessions"] == 20 and row["sector"] is not None:
                old = next(s for s in archived["sectors"] if s["etf"] == row["symbol"])
                assert old["return_20"] == row["return_pct"]
                assert old["relative_20"] == row["relative_pp"]


def test_missing_middle_price_breaks_line_and_excludes_rank_without_raw_fallback():
    raw = snapshot()
    series = next(s for s in raw["prices"] if s["symbol"] == "XLE")
    del series["closes"][-8]["adjusted_close"]
    projection = sector_comparison(ScannerInput.model_validate(raw))
    five, twenty, *_ = projection["periods"]
    row5 = next(s for s in five["series"] if s["symbol"] == "XLE")
    row20 = next(s for s in twenty["series"] if s["symbol"] == "XLE")
    assert row5["return_pct"] is not None
    assert row20["return_pct"] is None and row20["relative_pp"] is None
    assert row20["points"][-8] is None
    assert row20["points"][-1] is not None and row20["valid_sessions"] == 20


def test_missing_baseline_and_benchmark_never_rebase_or_infer_relative_strength():
    raw = snapshot()
    for symbol in ("XLE", raw["benchmark_symbol"]):
        series = next(s for s in raw["prices"] if s["symbol"] == symbol)
        series["closes"][-21]["warnings"] = ["Testlücke"]
    twenty = sector_comparison(ScannerInput.model_validate(raw))["periods"][1]
    row = next(s for s in twenty["series"] if s["symbol"] == "XLE")
    assert row["return_pct"] is None and all(p is None for p in row["points"])
    assert all(r["relative_pp"] is None for r in twenty["series"])
