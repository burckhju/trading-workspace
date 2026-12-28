#!/usr/bin/env python3
"""Compare frozen scanner runs with and without the sector-flow filter."""

import argparse
import csv
import hashlib
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def prices_from(rows):
    result, seen = {}, set()
    for row in rows:
        if row.get("history_rights") != "PERMITTED" or not row.get("rights_reference"):
            raise ValueError("Keine belegten Nutzungsrechte für die Nachbeobachtung.")
        if row.get("price_basis") != "SPLIT_ADJUSTED_USD_PRICE":
            raise ValueError("Die Preisachse der Nachbeobachtung ist nicht vergleichbar.")
        if not row.get("source") or not row.get("adjustments_reference"):
            raise ValueError("Quellenrevision oder Kapitalmaßnahmenbeleg fehlt.")
        # An acquired/delisted name must stay missing, even if its old ticker is reused.
        identity = row["symbol"]
        if row.get("isin") and row.get("mic"):
            identity = f"{row['isin']}@{row['mic']}"
        elif identity not in {"SPX", "SPY"}:
            raise ValueError("Ein Ticker allein belegt kein historisches Listing.")
        key = (identity, date.fromisoformat(row["date"]))
        if key in seen:
            raise ValueError(f"Doppelter Kursbeleg: {key}")
        seen.add(key)
        if row.get("quality_status") != "VALID":
            continue
        value = Decimal(row["close"])
        if not value.is_finite() or value <= 0:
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


def compare(runs, calendar, prices):
    if calendar != sorted(set(calendar)) or not calendar or any(d.weekday() >= 5 for d in calendar):
        raise ValueError("Handelskalender muss eindeutige, aufsteigende US-Handelstage enthalten.")
    all_base, all_filtered, details, seen = [], [], [], set()
    if len({r["result"]["benchmark_symbol"] for r in runs}) > 1:
        raise ValueError("SPX und SPY müssen getrennt ausgewertet werden.")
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
        study = result.get("study")
        if not isinstance(study, dict) or study.get("schema") != "US_SECTOR_STUDY/1":
            raise ValueError("Lauf ohne eingefrorenen Studienbeleg. Nur im Pilot anzeigen.")
        if (
            study.get("gaps") != []
            or not study.get("archive")
            or study["archive"].get("history_rights") != "PERMITTED"
            or study["archive"]["roster_sha256"] != study["roster_sha256"]
            or result["price_basis"] != "SPLIT_ADJUSTED_USD_PRICE"
            or result["benchmark_symbol"] not in {"SPX", "SPY"}
        ):
            raise ValueError(f"Studienbelege unvollständig am {as_of}: {study.get('gaps')}")
        frozen = [date.fromisoformat(d) for d in study["observation_sessions"]]
        if len(frozen) != 21 or frozen != sorted(set(frozen)) or window != frozen[: len(window)]:
            raise ValueError("Beobachtungstage weichen vom eingefrorenen Handelskalender ab.")
        created = datetime.fromisoformat(run["created_at"])
        activated = datetime.fromisoformat(run["governance"]["activated_at"])
        if (
            created.tzinfo is None
            or activated.tzinfo is None
            or activated > known
            or created < known
            or run["governance"]["status"] != "EXECUTABLE"
            or str(run["governance"]["model_version"]) != result["candidate_model_version"]
        ):
            raise ValueError("Modellaktivierung oder Laufzeit widerspricht dem Kenntnisstand.")
        selected = {row["sector"] for row in result["sectors"] if row["selected"]}
        qualified = [s for s in result["stocks"] if s["technical_qualification"] == "QUALIFIED"]
        keys = study["listing_keys"]
        if (
            len(result["stocks"]) != study["denominator"]
            or len(set(keys.values())) != study["denominator"]
            or set(keys) != {s["symbol"] for s in result["stocks"]}
            or sorted(s["symbol"] for s in qualified) != study["without_flow"]
            or sorted(s["symbol"] for s in qualified if s["sector"] in selected)
            != study["with_flow"]
        ):
            raise ValueError("Die Vergleichsgruppe weicht vom gespeicherten Lauf ab.")
        base, filtered = [], []
        for stock in result["stocks"]:
            if stock["technical_qualification"] == "QUALIFIED":
                outcome = forward_result(
                    prices, keys[stock["symbol"]], result["benchmark_symbol"], window
                )
                base.append(outcome)
                if stock["sector"] in selected:
                    filtered.append(outcome)
        all_base.extend(base)
        all_filtered.extend(filtered)
        details.append(
            {
                "run_id": run["id"],
                "created_at": created.isoformat(),
                "study": (
                    "HISTORICAL_REPLAY"
                    if created.astimezone(ZoneInfo("America/New_York")).date() >= frozen[0]
                    else "FROZEN_BEFORE_WINDOW"
                ),
                "dataset_sha256": run["sha256"],
                "roster_sha256": study["roster_sha256"],
                "denominator": study["denominator"],
                "benchmark": result["benchmark_symbol"],
                "price_basis": result["price_basis"],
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
    if len({detail["study"] for detail in details}) > 1:
        raise ValueError("Rekonstruktionen und zeitnah gespeicherte Läufe getrennt auswerten.")
    return {
        "without_flow": summarize(all_base),
        "with_flow": summarize(all_filtered),
        "runs": details,
        "basis": "USD_PRICE_RETURN_BEFORE_COSTS",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", required=True, type=Path)
    parser.add_argument("--prices", required=True, type=Path)
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        runs = [json.loads(path.read_text()) for path in args.runs]
        calendar = [date.fromisoformat(row["date"]) for row in read_csv(args.sessions)]
        compare(runs, calendar, {})  # Check the decision evidence before reading outcomes.
        rows = read_csv(args.prices)
        result = compare(runs, calendar, prices_from(rows))
        result["observation_sha256"] = hashlib.sha256(
            json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    except (KeyError, OSError, ValueError, ArithmeticError, TypeError) as exc:
        parser.exit(1, f"Vergleich fehlgeschlagen: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
