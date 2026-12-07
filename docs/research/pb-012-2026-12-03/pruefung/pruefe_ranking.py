"""Rechnet den veröffentlichten PB-012-Test ohne Providerzugriff nach (Python 3.11+)."""

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AS_OF = "2026-12-03"
EXPECTED_ETFS = set("XLB XLC XLE XLF XLI XLK XLP XLRE XLU XLV XLY".split())


def require(condition, description):
    if not condition:
        raise ValueError(description)


def csv_rows(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def data_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_dataset():
    packed = data_json(ROOT / "scanner-import.json")
    require((packed["data_kind"], packed["universe_scope"], packed["as_of"]) ==
            ("MARKET", "PARTIAL", AS_OF), "Stichtag und Status")
    require(packed["members"] == packed["prices"] == [], "Aktien oder Kurse im Teilexport")
    require(packed["expected_member_count"] == 503 and packed["benchmark_symbol"] == "SPX",
            "Indexumfang oder Benchmark")
    calendar = csv_rows(ROOT / "pruefung/nyse-sessions.csv")
    days = [row["date"] for row in calendar if "2026-11-05" <= row["date"] <= AS_OF]
    require(days == packed["sessions"] and len(days) == len(set(days)) == 20, "Handelstage")
    return packed, days


def reconcile(packed, days):
    primary = csv_rows(ROOT / "quellen/fund-daily.csv")
    source_rows = {(row["etf"], row["date"]): int(row["net_flow_usd"]) for row in primary}
    required = {(ticker, day) for ticker in EXPECTED_ETFS for day in days}
    require(set(source_rows) == required and len(primary) == 220, "220 verschiedene Belege")
    fund_files = {r["symbol"]: r for r in data_json(ROOT / "quellen/fund-sources.json")}
    actual = {}
    for sector in packed["sectors"]:
        for row in sector["flows"]:
            key = sector["etf"], row["date"]
            require(key not in actual and row.get("prior_aum_usd") is None, f"Importzeile {key}")
            meta = fund_files[key[0]]
            require(meta["sha256"] in row["source"] and meta["url"] in row["source"]
                    and meta["retrieved_at"] == row["known_at"], f"Quelldaten {key}")
            require(datetime.fromisoformat(row["known_at"]) <= datetime.fromisoformat(packed["known_at"]),
                    f"Kenntnisstand {key}")
            actual[key] = int(row["net_flow_usd"])
    require(actual == source_rows, "Abweichung Quelle/Import")
    second = csv_rows(ROOT / "quellen/daily-report-check.csv")
    secondary_keys = set()
    for s in second:
        key = s["etf"], s["date"]
        require(key not in secondary_keys and int(s["report_flow_usd"]) == source_rows[key]
                and s["matches"] == "True", f"Tagesdatei {key}")
        secondary_keys.add(key)
    require(len(secondary_keys) == 198, "Gegenprüfung in Tagesdateien")
    return source_rows


def verify_result(source_rows, days, packed):
    ranked = []
    for ticker in sorted(EXPECTED_ETFS):
        amounts = [source_rows[ticker, day] for day in days]
        ranked.append((ticker, sum(amounts), sum(amounts[-5:]), amounts.count(0)))
    ranked.sort(key=lambda x: (-x[1], x[0]))
    run = data_json(ROOT / "scanner-lauf.json")
    result = run["result"]
    require(result["stocks"] == [] and result["candidate_model_version"] is None, "Aktien/Modell")
    require(result["known_at"] == datetime.fromisoformat(packed["known_at"]).isoformat(),
            "Kenntniszeit von Import und Lauf")
    actual_order = [row["etf"] for row in result["sectors"]]
    require(actual_order == [r[0] for r in ranked], "Sortierung des API-Ergebnisses")
    for pos, (row, (ticker, total, recent, _)) in enumerate(zip(result["sectors"], ranked, strict=True), 1):
        require((row["rank"], row["selected"], int(row["flow_20d_usd"]), int(row["flow_5d_usd"]))
                == (pos, pos <= 3 and total > 0, total, recent), f"Rang, Auswahl oder Summe {ticker}")
        require(row["observed_flow_days_20d"] == 20 and row["missing_flow_dates"] == []
                and row["flow_20d_pct_aum"] is None and row["prior_aum_usd"] is None,
                f"Abdeckung {ticker}")
    require(sum(r[3] for r in ranked) == 7, "Nullwerte")
    for pos, (ticker, total, recent, zero_count) in enumerate(ranked, 1):
        print(f"{pos:2d}  {ticker:4}  {total:>13,d}  {recent:>12,d}  {zero_count:2d}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, help="Checkout von v1.5.61 für bytegenauen Neuaufbau")
    args = parser.parse_args()
    packed, days = read_dataset()
    source_rows = reconcile(packed, days)
    verify_result(source_rows, days, packed)
    if args.repo:
        script = args.repo / "scripts/scanner-data.py"
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "scanner-import.json"
            subprocess.run([sys.executable, script, ROOT / "eingabe", output], check=True)
            require(output.read_bytes() == (ROOT / "scanner-import.json").read_bytes(),
                    "Neuaufbau weicht von der Importdatei ab")
    digest = hashlib.sha256((ROOT / "scanner-import.json").read_bytes()).hexdigest()
    print(f"OK: 11 ETFs, 220 Tageswerte, 7 Nullen, API-Rang und Auswahl bestätigt. Import SHA-256 {digest}")


if __name__ == "__main__":
    main()
