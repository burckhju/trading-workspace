#!/usr/bin/env python3
"""Fetch daily US sector ETF net creations/redemptions from ETF Global / Intrinio."""

import argparse
import csv
import json
import os
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from http.client import HTTPSConnection
from itertools import pairwise
from pathlib import Path
from urllib.parse import urlencode

# Stable identifiers of the eleven Select Sector SPDRs in the workspace's US pilot.
SECTORS = dict(
    zip(
        ["10", "15", "20", "25", "30", "35", "40", "45", "50", "55", "60"],
        ["XLE", "XLB", "XLI", "XLY", "XLP", "XLV", "XLF", "XLK", "XLC", "XLU", "XLRE"],
        strict=True,
    )
)
FIELDS = (
    "sector",
    "etf",
    "date",
    "net_flow_usd",
    "prior_aum_usd",
    "known_at",
    "source",
    "file_date",
    "prior_aum_date",
    "prior_aum_file_date",
)


def fetch_etf(ticker, api_key, start, end):
    path = f"/etfg/etfs/{ticker}/fund_flows"
    params = {"start_date": start.isoformat(), "end_date": end.isoformat(), "page_size": 500}
    rows, seen = [], set()
    for _ in range(100):
        connection = HTTPSConnection("api-v2.intrinio.com", timeout=30)
        try:
            connection.request(
                "GET",
                f"{path}?{urlencode(params)}",
                headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
            )
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError(f"{ticker}: Intrinio HTTP {response.status}")
            content = response.read(4_000_001)
            if len(content) > 4_000_000:
                raise ValueError(f"{ticker}: Antwort zu groß.")
            page = json.loads(content, parse_float=Decimal)
        finally:
            connection.close()
        if page["etf"]["ticker"] != ticker or not isinstance(page["fund_flows"], list):
            raise ValueError(f"{ticker}: Unerwartete Fondskennung oder Antwortstruktur.")
        rows.extend(page["fund_flows"])
        token = page.get("next_page")
        if not token:
            return rows
        if token in seen:
            raise ValueError(f"{ticker}: Wiederholter Seitenschlüssel.")
        seen.add(token)
        params["next_page"] = token
    raise ValueError(f"{ticker}: Zu viele Ergebnisseiten.")


def flow_rows(code, ticker, rows, sessions, known_at):
    latest = {}
    for row in rows:
        effective = date.fromisoformat(row["as_of_date"])
        file_date = date.fromisoformat(row["date"])
        if file_date < effective or file_date > known_at.date():
            raise ValueError(f"{ticker}: Widersprüchliches Dateidatum {file_date}.")
        previous = latest.get(effective)
        if previous and previous[0] == file_date and row != previous[1]:
            raise ValueError(f"{ticker}: Mehrdeutige Revision am {file_date}.")
        if previous is None or file_date > previous[0]:
            latest[effective] = (file_date, row)
    for prior, current in pairwise(sessions):
        if current not in latest:
            continue
        file_date, row = latest[current]
        if row["fund_flow"] is None:
            continue
        prior_aum = None
        if prior in latest:
            prior_row = latest[prior][1]
            nav, shares = prior_row.get("nav"), prior_row.get("shares_outstanding")
            if nav is not None and shares is not None and nav > 0 and shares > 0:
                prior_aum = Decimal(str(nav)) * Decimal(str(shares))
        yield dict(
            sector=code,
            etf=ticker,
            date=current.isoformat(),
            net_flow_usd=row["fund_flow"],
            prior_aum_usd=prior_aum,
            file_date=file_date.isoformat(),
            prior_aum_date=prior.isoformat() if prior_aum is not None else None,
            prior_aum_file_date=latest[prior][0].isoformat() if prior_aum is not None else None,
            known_at=known_at.isoformat(),
            source=f"ETF Global via Intrinio / {ticker} / vendor file {file_date}",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "sessions", type=Path, help="CSV mit Handelstagen bis zum Bewertungsstichtag"
    )
    parser.add_argument("output", type=Path, help="Neue flows.csv")
    args = parser.parse_args()
    key = os.environ.get("INTRINIO_API_KEY")
    if not key:
        parser.error("INTRINIO_API_KEY für einen lizenzierten Zugang fehlt.")
    try:
        with args.sessions.open(encoding="utf-8-sig", newline="") as stream:
            sessions = [date.fromisoformat(row["date"]) for row in csv.DictReader(stream)]
        if len(sessions) < 21 or sessions != sorted(set(sessions)):
            raise ValueError("Mindestens 21 aufsteigende, eindeutige US-Handelstage erforderlich.")
        sessions = sessions[-21:]
        today = datetime.now(UTC).date()
        if sessions[-1] > today:
            raise ValueError("Der Bewertungsstichtag liegt in der Zukunft.")
        end = min(today, sessions[-1] + timedelta(days=14))
        raw = {ticker: fetch_etf(ticker, key, sessions[0], end) for ticker in SECTORS.values()}
        received_at = datetime.now(UTC)
        rows = [
            r
            for code, ticker in SECTORS.items()
            for r in flow_rows(code, ticker, raw[ticker], sessions, received_at)
        ]
        if not rows:
            raise ValueError("Keine Tagesflüsse im angeforderten Fenster erhalten.")
        with args.output.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        print(f"{len(rows)} Tageswerte; Kenntniszeitpunkt {received_at.isoformat()}")
    except (KeyError, OSError, ValueError, ArithmeticError, TypeError) as exc:
        parser.exit(1, f"Kein vollständiger Abruf: {exc}\n")


if __name__ == "__main__":
    main()
