"""Derive the dated 3 Dec 2026 S&P 500 snapshot from two pinned, local DataHub CSVs.

Python 3.11+. Run: python3 rebuild.py DIRECTORY_WITH_ORIGINALS OUTPUT_CSV
The two source filenames are their full commit hashes plus .csv.
"""
import argparse
import csv
from hashlib import sha256
from pathlib import Path

BEFORE = "05c998c3e714b8dc9b621239bbdef92bccefc376"
AFTER = "f2a06582a608b31609e01458fb1e229dcfb803f0"
HASHES = {
    BEFORE: "5307d7ebfe868913b59c53463993b4ce4544a9bd031cf9d4fe4f093d743c4995",
    AFTER: "dec7a7691f034865b70db563ef71850b546934c5ae9bf33055d20bf706b865f6",
}
# The published workspace mapping, v1.5.61, sector_proposals.py.
CODES = {
    "Energy": "10", "Materials": "15", "Industrials": "20",
    "Consumer Discretionary": "25", "Consumer Staples": "30", "Health Care": "35",
    "Financials": "40", "Information Technology": "45", "Communication Services": "50",
    "Utilities": "55", "Real Estate": "60",
}
WRITTEN_FIELDS = ["symbol", "name", "sector", "valid_from", "valid_to", "source", "known_at"]
SOURCE = ("Wikipedia contributors, List of S&P 500 companies; DataHub datasets/s-and-p-500-companies "
          "05c998c3→f2a06582; Stand 2026-12-03 nach S&P DJI 2026-11-23/2026-12-01; "
          "https://datahub.io/core/s-and-p-500-companies; Bearbeitung PB-012, CC BY-SA 4.0 "
          "https://creativecommons.org/licenses/by-sa/4.0/")


def load(folder, commit):
    path = folder / f"{commit}.csv"
    if sha256(path.read_bytes()).hexdigest() != HASHES[commit]:
        raise ValueError(f"Abweichende Quelldatei {commit}")
    with path.open(encoding="utf-8-sig", newline="") as f:
        original = list(csv.DictReader(f))
    index = {r["Symbol"]: r for r in original}
    if len(index) != len(original) or len(index) != 503:
        raise ValueError("503 eindeutige Listings erforderlich")
    if {r["GICS Sector"] for r in original} != set(CODES):
        raise ValueError("Sektorabdeckung weicht ab")
    return index


def snapshot(originals):
    before, after = load(originals, BEFORE), load(originals, AFTER)
    if before.keys() - after.keys() != {"AES", "TECH"} or after.keys() - before.keys() != {"SN", "RKT"}:
        raise ValueError("Geänderte Zusammensetzung weicht von den Indexmeldungen ab")
    if any(before[t] != after[t] for t in before.keys() & after.keys()):
        raise ValueError("Eine gemeinsame Listenposition hat geänderte Quelldaten")
    if ((before["AES"]["GICS Sector"], after["SN"]["GICS Sector"]) !=
        ("Utilities", "Consumer Discretionary") or after["SN"]["Date added"] != "2026-12-02"):
        raise ValueError("Wechsel vom 02.12. weicht ab")
    if ((before["TECH"]["GICS Sector"], after["RKT"]["GICS Sector"]) !=
        ("Health Care", "Financials") or after["RKT"]["Date added"] != "2026-12-04"):
        raise ValueError("Wechsel vom 04.12. weicht ab")
    at_date = before.copy()
    del at_date["AES"]
    at_date["SN"] = after["SN"]
    reverse = after.copy()
    del reverse["RKT"]
    reverse["TECH"] = before["TECH"]
    if at_date != reverse or len({r["CIK"] for r in at_date.values()}) != 500:
        raise ValueError("Vorwärts- und Rückwärtsrekonstruktion oder CIK-Anzahl weichen ab")
    if any(r["Date added"] > "2026-12-03" for r in at_date.values()):
        raise ValueError("Noch kein Beitritt zum Stichtag")
    return at_date


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("originals", type=Path)
    args.add_argument("output_csv", type=Path)
    parsed = args.parse_args()
    index = snapshot(parsed.originals)
    # Conservative timestamp at which the two file reads and both event checks were available.
    known_at = "2026-12-07T14:08:13+00:00"
    with parsed.output_csv.open("x", encoding="utf-8", newline="") as out:
        csv_out = csv.DictWriter(out, fieldnames=WRITTEN_FIELDS, lineterminator="\n")
        csv_out.writeheader()
        for ticker, member in sorted(index.items()):
            csv_out.writerow(dict(symbol=ticker, name=member["Security"], sector=CODES[member["GICS Sector"]],
                                  valid_from="2026-12-03", valid_to="2026-12-04",
                                  source=SOURCE, known_at=known_at))


if __name__ == "__main__":
    main()
