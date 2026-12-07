"""Synthetic demonstration of the released comparison's skipped NYSE session."""
import csv
import runpy
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

script = Path(sys.argv[1])
root = Path(__file__).resolve().parent
with (root / "nyse-sessions.csv").open() as f:
    days = [date.fromisoformat(row["date"]) for row in csv.DictReader(f)]
run = {
    "id": "calendar-fixture",
    "result": {
        "as_of": "2026-11-04", "known_at": "2026-11-04T21:30:00Z",
        "candidate_model_version": "fixture", "benchmark_symbol": "SPX",
        "data_kind": "MARKET", "universe_scope": "COMPLETE",
        "sectors": [{"rank": 1, "sector": "10", "selected": True}],
        "stocks": [{"sector": "10", "symbol": "DEMO", "technical_qualification": "QUALIFIED"}],
    },
}
prices = { (symbol, day): Decimal(100) for symbol in ("DEMO","SPX") for day in days }
prices[("DEMO", date(2026,11,27))] = Decimal(80)
prices[("DEMO", date(2026,12,4))] = Decimal(105)
prices[("DEMO", date(2026,12,7))] = Decimal(115)
compare = runpy.run_path(str(script))["compare"]
for name, calendar in (("calendar",days),("short-session-missing",[d for d in days if d != date(2026,11,27)])):
    try:
        result=compare([run], calendar, prices)
    except ValueError as error:
        print(name, type(error).__name__, str(error))
        continue
    outcome=result["runs"][0]; metrics=outcome["with_flow"]
    print(name, outcome["first_session"],outcome["last_session"],
          metrics["complete_outcomes"],metrics["mean_excess_return_20d_pp"],
          metrics["worst_individual_drawdown_pct"])
