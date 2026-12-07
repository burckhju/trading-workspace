"""Prüft die elf archivierten ETFIQ-Fondsdateien und exportiert nur berechnete Flüsse.

Aufruf: python extract_fund_evidence.py PFAD_ZU_DEN_ORIGINAL_JSONS AUSGABEVERZEICHNIS
Die SHA-256-Prüfung identifiziert exakt den am 07.12.2026 gelesenen Stand.
"""

import argparse
import csv
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path


def write_csv(path, records):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def check(ok, context):
    if not ok:
        raise ValueError(context)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    sources = json.loads((here / "fund-sources.json").read_text(encoding="utf-8"))
    first, last = date(2026, 11, 5), date(2026, 12, 3)
    # NYSE 2026: Thanksgiving 26.11. ist geschlossen, 27.11. ein Handelstag.
    sessions = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    days = [d.isoformat() for d in sessions if d.weekday() < 5 and d != date(2026, 11, 26)]
    check(len(days) == 20, "Kalender")
    previous = dict(zip(days, ["2026-11-04", *days[:-1]], strict=True))
    tickers = set("XLB XLC XLE XLF XLI XLK XLP XLRE XLU XLV XLY".split())
    check({r["symbol"] for r in sources} == tickers and len(sources) == 11, "ETF-Universum")
    extracted, summary = [], []
    for record in sources:
        ticker = record["symbol"]
        raw = (args.originals / f"{ticker}.json").read_bytes()
        check(hashlib.sha256(raw).hexdigest() == record["sha256"], f"{ticker}: Dateihash")
        fund = json.loads(raw)
        credit = fund["cite"]
        check(fund["ticker"] == ticker and fund["coverage"] == "daily", ticker)
        check(fund["asOf"] == credit["as_of"] == last.isoformat(), ticker)
        check(credit["class"] == "ETFIQ-computed" and credit["publisher"] == "ETFIQ", ticker)
        entries = [row for row in fund["daily"] if days[0] <= row["d"] <= days[-1]]
        check([row["d"] for row in entries] == days, f"{ticker}: Handelstage oder Duplikat")
        amounts = []
        for row in entries:
            check(set(row) == {"house", "d", "flow", "navDate", "src"}, f"{ticker}: Zusatzmerkmal")
            check(row["navDate"] == previous[row["d"]], f"{ticker} {row['d']}: Mehrtagessprung")
            check(row["house"] == "State Street" and row["src"] == "history", ticker)
            check(type(row["flow"]) is int, f"{ticker} {row['d']}: fehlender/ungültiger Wert")
            amounts.append(row["flow"])
            extracted.append(dict(etf=ticker, date=row["d"], net_flow_usd=row["flow"],
                                  nav_date=row["navDate"], house=row["house"], src=row["src"],
                                  publisher=credit["publisher"], page=credit["page"]))
        window = fund["windows"]["1M"]
        check(window["from"] == days[0] and window["to"] == days[-1], ticker)
        check(window["days"] == window["of"] == len(days), ticker)
        check(window["flow"] == sum(amounts) and window["heartbeat"] == 0, ticker)
        check(window["startAsOf"] == previous[days[0]] and window["startBasis"] == "aum.json", ticker)
        summary.append(dict(etf=ticker, sessions=len(days), zeros=amounts.count(0),
                            net_5d_usd=sum(amounts[-5:]), net_20d_usd=sum(amounts),
                            etfiq_20d_pct_start_assets=window["flowPct"],
                            start_as_of=window["startAsOf"], start_basis=window["startBasis"],
                            retrieved_at=record["retrieved_at"]))
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "fund-daily.csv", extracted)
    write_csv(args.output / "fund-check.csv", sorted(summary, key=lambda row: (-row["net_20d_usd"], row["etf"])))
    print(f"{len(summary)} ETFs, {len(extracted)} Tageswerte, {sum(x['zeros'] for x in summary)} explizite Nullen.")


if __name__ == "__main__":
    main()
