#!/usr/bin/env python3
"""Prepare prices.csv from Alpaca SIP daily bars and an explicitly sourced SPX series."""

import argparse
import csv
import json
import os
import sys
from collections import Counter
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

# Run directly from a checkout with its existing backend Python environment.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.features.market.service.sector_proposals import SECTOR_PROPOSALS
from app.features.scanner.inputs import Bar, Member, published_sessions

NY = ZoneInfo("America/New_York")
FIELDS = [
    "symbol",
    "date",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "quality_status",
    "warnings",
    "source",
    "known_at",
]


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError(f"Spalten fehlen oder wiederholen sich in {path.name}.")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Falsche Spaltenzahl in {path.name}, Zeile {reader.line_num}.")
            yield {key: value.strip() for key, value in row.items() if value.strip()}


def universe(folder, now):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    if manifest["data_kind"] != "MARKET":
        raise ValueError("Der Kursabruf benötigt einen als MARKET gekennzeichneten Tagesexport.")
    benchmark = manifest.get("benchmark_symbol", "SPX")
    if benchmark not in {"SPX", "SPY"}:
        raise ValueError("Als Benchmark sind SPX und SPY zulässig.")
    sessions = [date.fromisoformat(row["date"]) for row in csv_rows(folder / "sessions.csv")]
    if not 1 <= len(sessions) <= 260 or sessions != sorted(set(sessions)):
        raise ValueError("1 bis 260 eindeutige, aufsteigende US-Handelstage angeben.")
    as_of = date.fromisoformat(manifest["as_of"])
    if sessions[-1] != as_of or as_of > now.astimezone(NY).date():
        raise ValueError(
            "Letzte Sitzung und Bewertungsstichtag müssen übereinstimmen und vorliegen."
        )
    calendar = published_sessions()
    if any(d.weekday() >= 5 for d in sessions):
        raise ValueError("Der US-Kalender enthält ein Wochenende.")
    first, last = min(calendar), max(calendar)
    covered = [day for day in sessions if first <= day <= last]
    if covered != [day for day in calendar if sessions[0] <= day <= as_of]:
        raise ValueError("Die Sitzungen weichen vom veröffentlichten US-Kalender ab.")
    if as_of == now.astimezone(NY).date() and (
        as_of not in calendar or now - timedelta(minutes=15) < calendar[as_of]
    ):
        raise ValueError("Die aktuelle US-Sitzung ist für den EOD-Abruf noch nicht abgeschlossen.")
    sectors = {sector.code: sector.ticker for sector in SECTOR_PROPOSALS}
    symbols = set(sectors.values())
    for row in csv_rows(folder / "members.csv"):
        member = Member.model_validate(row)
        if member.valid_from > as_of or (member.valid_to and as_of >= member.valid_to):
            raise ValueError(f"Mitgliedschaft von {member.symbol} außerhalb des Stichtags.")
        if member.sector not in sectors or member.known_at > now:
            raise ValueError(
                f"Fehlende stichtagsgültige Sektor- oder Quellenangabe für {member.symbol}."
            )
        if member.symbol in symbols or member.symbol in {"SPX", "SPY"}:
            raise ValueError(f"Doppelte oder unzulässige Aktienkennung {member.symbol}.")
        symbols.add(member.symbol)
    if benchmark == "SPY":
        symbols.add("SPY")
    return sessions, sorted(symbols), benchmark


def fetch_page(params, credentials):
    connection = HTTPSConnection("data.alpaca.markets", timeout=45)
    try:
        key, secret = credentials
        if any(
            not value.isascii() or not value.isprintable() or not value.strip()
            for value in credentials
        ):
            raise ValueError("Ungültiges Format der Alpaca-Zugangsdaten.")
        connection.request(
            "GET",
            "/v2/stocks/bars?" + urlencode(params),
            headers={
                "APCA-API-KEY-ID": key,
                "APCA-API-SECRET-KEY": secret,
                "Accept": "application/json",
            },
        )
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"Alpaca HTTP {response.status}.")
        body = response.read(8_000_001)
        if len(body) > 8_000_000:
            raise ValueError("Alpaca-Antwort überschreitet das Seitenlimit.")
        return json.loads(body, parse_float=Decimal)
    finally:
        connection.close()


def formatted(symbol, bar, source, known_at):
    row = bar.model_dump(mode="json", exclude_none=True)
    row["warnings"] = json.dumps(row["warnings"], ensure_ascii=False) if row["warnings"] else ""
    return {**row, "symbol": symbol, "source": source, "known_at": known_at.isoformat()}


def alpaca_rows(symbols, sessions, credentials, fetch, clock):
    as_of = sessions[-1]
    accepted = set(sessions)
    source = f"Alpaca Market Data v2 / SIP / USD / 1Day split / Symbolstand {as_of}"
    start = datetime.combine(sessions[0], time.min, NY)
    end = min(datetime.combine(as_of, time.max, NY), clock() - timedelta(minutes=15))
    for offset in range(0, len(symbols), 100):
        batch = symbols[offset : offset + 100]
        params = dict(
            symbols=",".join(batch),
            timeframe="1Day",
            adjustment="split",
            feed="sip",
            currency="USD",
            asof=as_of.isoformat(),
            limit=10000,
            sort="asc",
            start=start.isoformat(),
            end=end.isoformat(),
        )
        tokens, seen = set(), set()
        while True:
            page = fetch(params, credentials)
            received = clock()
            if not isinstance(page, dict) or not isinstance(page.get("bars"), dict):
                raise ValueError("Alpaca lieferte kein zuordenbares Kursobjekt.")
            for symbol, bars in page["bars"].items():
                if symbol not in batch or not isinstance(bars, list):
                    raise ValueError("Unerwartete Wertpapierkennung oder Kursreihe von Alpaca.")
                for item in bars:
                    stamp = datetime.fromisoformat(item["t"])
                    if stamp.tzinfo is None:
                        raise ValueError("Zeitzone des Alpaca-Tageskurses fehlt.")
                    local = stamp.astimezone(NY)
                    day = local.date()
                    if local.time() != time.min or day not in accepted or (symbol, day) in seen:
                        raise ValueError(f"{symbol}: Doppelter oder unerwarteter Tageskurs {day}.")
                    seen.add((symbol, day))
                    bar = Bar(
                        date=day,
                        open=item["o"],
                        high=item["h"],
                        low=item["l"],
                        close=item["c"],
                        volume=item.get("v"),
                        quality_status="UNKNOWN",
                    )
                    yield formatted(symbol, bar, source, received)
            token = page.get("next_page_token")
            if token is None:
                break
            if not isinstance(token, str) or not token or token in tokens or len(tokens) >= 1000:
                raise ValueError("Ungültige oder wiederholte Alpaca-Folgeseite.")
            tokens.add(token)
            params["page_token"] = token


def index_rows(path, sessions, now):
    accepted, seen = set(sessions), set()
    source_name = None
    calendar = published_sessions()
    for row in csv_rows(path):
        if row.pop("symbol") != "SPX":
            raise ValueError("Die separate Indexdatei muss ausschließlich SPX enthalten.")
        day = date.fromisoformat(row["date"])
        if day not in accepted:
            continue
        source = row.pop("source")
        known = datetime.fromisoformat(row.pop("known_at"))
        if (
            known.tzinfo is None
            or known > now
            or known.date() < day
            or (day in calendar and known < calendar[day])
        ):
            raise ValueError(f"Ungültiger Kenntniszeitpunkt des Indexkurses {day}.")
        if day in seen or (source_name is not None and source_name != source):
            raise ValueError("Doppelte Indexbeobachtung oder wechselnde Indexquelle.")
        if "warnings" in row:
            row["warnings"] = json.loads(row["warnings"])
        seen.add(day)
        source_name = source
        yield formatted("SPX", Bar.model_validate(row), source, known)
    if not seen:
        raise ValueError("Keine belegten SPX-Kurse für die gewählten Sitzungen.")


def export(folder, output, spx_csv, credentials, fetch=fetch_page, clock=lambda: datetime.now(UTC)):
    sessions, symbols, benchmark = universe(folder, clock())
    if (benchmark == "SPX") != (spx_csv is not None):
        raise ValueError("Eine separate Indexdatei ist genau für die Benchmark SPX erforderlich.")
    if output.exists():
        raise ValueError("Ausgabedatei existiert bereits.")
    counts = Counter()
    expected = sorted({*symbols, benchmark})
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=output.parent) as tmp:
        writer = csv.DictWriter(tmp, fieldnames=FIELDS)
        writer.writeheader()
        if spx_csv is not None:
            for row in index_rows(spx_csv, sessions, clock()):
                writer.writerow(row)
                counts["SPX"] += 1
        for row in alpaca_rows(symbols, sessions, credentials, fetch, clock):
            writer.writerow(row)
            counts[row["symbol"]] += 1
        if not any(counts[symbol] for symbol in symbols):
            raise ValueError("Alpaca lieferte im angeforderten Zeitraum keine Kurse.")
        tmp.flush()
        # Publish only after the final page; do not replace a concurrent user's export.
        os.link(tmp.name, output)
    return {s: counts[s] for s in expected}, len(sessions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "folder", type=Path, help="Tagesexport mit Manifest, Sitzungen und Mitgliedern"
    )
    parser.add_argument("output", type=Path, help="Neue prices.csv")
    parser.add_argument("--spx-csv", type=Path, help="Belegte Originalreihe des S&P-500-Kursindex")
    args = parser.parse_args()
    key = os.environ.get("APCA_API_KEY_ID")
    secret = os.environ.get("APCA_API_SECRET_KEY")
    if not key or not secret:
        parser.error("APCA_API_KEY_ID und APCA_API_SECRET_KEY im eigenen SIP-Zugang setzen.")
    try:
        counts, sessions = export(args.folder, args.output, args.spx_csv, (key, secret))
    except (ArithmeticError, HTTPException, KeyError, OSError, TypeError, ValueError) as exc:
        parser.exit(1, f"Kursabruf fehlgeschlagen: {exc}\n")
    print(
        f"{sum(counts.values())} Tageskurse für {len(counts)} angeforderte Symbole; "
        f"Abruf beendet {datetime.now(UTC).isoformat()}."
    )
    for symbol, count in counts.items():
        if count < sessions:
            print(f"{symbol}: {count}/{sessions} Tageskurse.")


if __name__ == "__main__":
    main()
