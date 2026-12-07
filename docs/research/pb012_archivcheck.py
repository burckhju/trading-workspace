#!/usr/bin/env python3
"""PB-012: Lokale Scanner-Archivübersichten zum Prüfstand 07.12.2026 lesen.

Ausgabe: Anzahl vollständiger Marktdatenstände und Läufe mit Kenntnistag
spätestens 04.11.2026 (New York). Der letzte abgeschlossene US-Schluss
bei Festlegung dieser Grenze war der 04.12.2026. Die Übersicht prüft
Kandidaten für den Rücktest. Herkunftsbelege, Modell und Folgekurse müssen
anschließend für einen konkreten Kandidaten geprüft werden.
"""

import json
import sys
from datetime import date, datetime
from http.client import HTTPConnection, HTTPException
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

CUTOFF = date(2026, 11, 4)
PAGE_SIZE = 200


def read_summaries(collection):
    offset = 0
    seen = set()
    while True:
        connection = HTTPConnection("127.0.0.1", 8000, timeout=10)
        try:
            path = f"/api/v1/scanner/{collection}?limit={PAGE_SIZE}&offset={offset}"
            connection.request("GET", path, headers={"Accept": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError(f"Lokale Scanner-API meldet HTTP {response.status}.")
            rows = json.load(response)
        finally:
            connection.close()
        if not isinstance(rows, list) or len(rows) > PAGE_SIZE:
            raise ValueError("Unerwartete Seitenstruktur.")
        for row in rows:
            row_id = row["id"]
            if row_id in seen:
                raise ValueError("Archivliste hat sich beim Lesen verändert. Erneut prüfen.")
            seen.add(row_id)
            yield row
        if len(rows) < PAGE_SIZE:
            return
        offset += PAGE_SIZE


def candidate_dates(rows, zone):
    dates = []
    for row in rows:
        if (row["data_kind"], row["universe_scope"]) != ("MARKET", "COMPLETE"):
            continue
        if row["member_count"] != row["expected_member_count"] or row["member_count"] < 500:
            continue
        known = datetime.fromisoformat(row["known_at"].replace("Z", "+00:00"))
        if known.utcoffset() is None:
            raise ValueError("Zeitstempel ohne Zeitzone.")
        known_day = known.astimezone(zone).date()
        if max(known_day, date.fromisoformat(row["as_of"])) <= CUTOFF:
            dates.append(known_day)
    return dates


def main():
    try:
        zone = ZoneInfo("America/New_York")
        imports = candidate_dates(read_summaries("imports"), zone)
        runs = candidate_dates(read_summaries("runs"), zone)
    except (OSError, HTTPException, ValueError, KeyError, TypeError, ZoneInfoNotFoundError):
        print("UNGEPRÜFT | Lokale Scanner-Übersichten konnten nicht vollständig gelesen werden.",
              file=sys.stderr)
        return 1
    latest = max(imports + runs).isoformat() if imports or runs else "–"
    print(f"Importe={len(imports)} | Läufe={len(runs)} | jüngster Kenntnistag={latest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
