#!/usr/bin/env python3
"""Prepare a point-in-time US sector scanner snapshot from bulk CSV exports."""

import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path


def csv_rows(folder, name):
    with (folder / name).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError(f"{name}: Spaltennamen fehlen oder sind mehrdeutig.")
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"{name}:{line}: Falsche Anzahl Spalten.")
            yield {key: value for key, value in row.items() if value.strip()}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def instant(value):
    ts = datetime.fromisoformat(value)
    if ts.tzinfo is None:
        raise ValueError("known_at benötigt eine Zeitzone.")
    return ts


def pack(folder):
    header = load_json(folder / "manifest.json")
    reserved = {"members", "prices", "sectors", "fundamentals", "setups", "sessions"}
    if reserved.intersection(header):
        raise ValueError("Das Manifest darf keine separaten Datenreihen überschreiben.")
    prices = {}
    for row in csv_rows(folder, "prices.csv"):
        symbol = row.pop("symbol")
        known = row.pop("known_at")
        source = row.pop("source")
        series = prices.setdefault(
            symbol, dict(symbol=symbol, known_at=known, source=source, closes=[])
        )
        if series["source"] != source:
            raise ValueError(f"{symbol}: Verschiedene Quellen innerhalb einer Kursreihe.")
        if instant(known) > instant(series["known_at"]):
            series["known_at"] = known
        if "warnings" in row:
            row["warnings"] = json.loads(row["warnings"])
        series["closes"].append(row)
    for series in prices.values():
        series["closes"].sort(key=lambda bar: bar["date"])
    grouped_flows = defaultdict(list)
    for row in csv_rows(folder, "flows.csv"):
        grouped_flows[row.pop("sector"), row.pop("etf")].append(row)
    return {
        **header,
        "sessions": [row["date"] for row in csv_rows(folder, "sessions.csv")],
        "members": list(csv_rows(folder, "members.csv")),
        "prices": list(prices.values()),
        "sectors": [
            {"sector": sector, "etf": etf, "flows": sorted(flows, key=lambda f: f["date"])}
            for (sector, etf), flows in sorted(grouped_flows.items())
        ],
        **{
            name: load_json(folder / f"{name}.json")
            for name in ("fundamentals", "setups")
            if (folder / f"{name}.json").exists()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Verzeichnis mit Manifest und CSV-Exporten")
    parser.add_argument("output", type=Path, help="Neue Importdatei")
    args = parser.parse_args()
    try:
        content = json.dumps(
            pack(args.folder), ensure_ascii=False, separators=(",", ":"), allow_nan=False
        )
        with args.output.open("x", encoding="utf-8") as target:
            target.write(content)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Importvorbereitung fehlgeschlagen: {exc}\n")


if __name__ == "__main__":
    main()
