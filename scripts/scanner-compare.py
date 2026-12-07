#!/usr/bin/env python3
"""Compare frozen scanner runs with and without the sector-flow filter."""

import argparse
import csv
import json
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

# The published date table is shared with the backend and needs only the standard library.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.features.market_data.nyse_trading_days import (
    NYSE_CLOSED_DATES,
    NYSE_VALID_FROM,
    NYSE_VALID_THROUGH,
)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def prices_from(rows):
    result = {}
    for row in rows:
        key = (row["symbol"], date.fromisoformat(row["date"]))
        value = Decimal(row["close"])
        if key in result or not value.is_finite() or value <= 0:
            raise ValueError(f"Ungültiger oder doppelter Schlusskurs: {key}")
        result[key] = value
    return result


def forward_result(prices, symbol, benchmark, sessions):
    if len(sessions) != 21:
        return None
    closes = [prices.get((symbol, day)) for day in sessions]
    reference = [prices.get((benchmark, day)) for day in sessions]
    if None in closes or None in reference:
        return None
    excess = (closes[-1] / closes[0] - reference[-1] / reference[0]) * 100
    peak = closes[0]
    drawdown = Decimal(0)
    for close in closes:
        peak = max(peak, close)
        drawdown = min(drawdown, (close / peak - 1) * 100)
    return excess, drawdown


def summarize(outcomes):
    valid = [row for row in outcomes if row is not None]
    return {
        "ideas": len(outcomes),
        "complete_outcomes": len(valid),
        "missing_outcomes": len(outcomes) - len(valid),
        "mean_excess_return_20d_pp": (
            round(float(sum(r[0] for r in valid) / len(valid)), 4) if valid else None
        ),
        "worst_individual_drawdown_pct": (
            round(float(min(r[1] for r in valid)), 4) if valid else None
        ),
    }


def check_session_window(decision_date, window):
    if not window:
        return
    first = max(NYSE_VALID_FROM, decision_date + timedelta(days=1))
    last = min(NYSE_VALID_THROUGH, window[-1])
    for offset in range((last - first).days + 1):
        day = first + timedelta(days=offset)
        if day.weekday() < 5 and day not in NYSE_CLOSED_DATES and day not in window:
            raise ValueError(f"Im Handelskalender fehlt die NYSE-Sitzung {day}.")


def compare(runs, calendar, prices):
    if calendar != sorted(set(calendar)) or not calendar or any(d.weekday() >= 5 for d in calendar):
        raise ValueError("Handelskalender muss eindeutige, aufsteigende US-Handelstage enthalten.")
    for day in calendar:
        if day in NYSE_CLOSED_DATES:
            raise ValueError(f"Der Handelskalender enthält den NYSE-Schließtag {day}.")
    all_base, all_filtered, details, seen = [], [], [], set()
    for run in runs:
        result = run["result"]
        as_of = date.fromisoformat(result["as_of"])
        if as_of in seen:
            raise ValueError(
                f"Mehr als ein Lauf für {as_of}. Einen Modellstand pro Stichtag wählen."
            )
        seen.add(as_of)
        if result["data_kind"] != "MARKET" or result["universe_scope"] != "COMPLETE":
            raise ValueError(
                "Vergleich benötigt reale Läufe mit vollständigem Mitgliederuniversum."
            )
        if not result["candidate_model_version"] or any(
            s["rank"] is None for s in result["sectors"]
        ):
            raise ValueError(f"Unvollständiges Modell oder Zuflussranking am {as_of}.")
        if as_of not in calendar:
            raise ValueError(f"Der Handelskalender enthält den Signalstichtag {as_of} nicht.")
        known = datetime.fromisoformat(result["known_at"])
        if known.tzinfo is None:
            raise ValueError("Kenntniszeitpunkt muss eine Zeitzone enthalten.")
        decision_date = max(as_of, known.astimezone(ZoneInfo("America/New_York")).date())
        window = [d for d in calendar if d > decision_date][:21]
        check_session_window(decision_date, window)
        selected = {row["sector"] for row in result["sectors"] if row["selected"]}
        base, filtered = [], []
        for stock in result["stocks"]:
            if stock["technical_qualification"] == "QUALIFIED":
                outcome = forward_result(
                    prices, stock["symbol"], result["benchmark_symbol"], window
                )
                base.append(outcome)
                if stock["sector"] in selected:
                    filtered.append(outcome)
        all_base.extend(base)
        all_filtered.extend(filtered)
        details.append(
            {
                "run_id": run["id"],
                "as_of": str(as_of),
                "known_at": known.isoformat(),
                "first_session": str(window[0]) if window else None,
                "last_session": str(window[-1]) if len(window) == 21 else None,
                "candidate_model_version": result["candidate_model_version"],
                "not_evaluable": sum(
                    r["technical_qualification"] == "NOT_EVALUABLE" for r in result["stocks"]
                ),
                "without_flow": summarize(base),
                "with_flow": summarize(filtered),
            }
        )
    return {
        "without_flow": summarize(all_base),
        "with_flow": summarize(all_filtered),
        "runs": details,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", required=True, type=Path)
    parser.add_argument("--prices", required=True, type=Path)
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        result = compare(
            [json.loads(path.read_text()) for path in args.runs],
            [date.fromisoformat(row["date"]) for row in read_csv(args.sessions)],
            prices_from(read_csv(args.prices)),
        )
    except (KeyError, OSError, ValueError, ArithmeticError, TypeError) as exc:
        parser.exit(1, f"Vergleich fehlgeschlagen: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
