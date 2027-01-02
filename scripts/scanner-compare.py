#!/usr/bin/env python3
"""Compare frozen scanner runs with and without the sector-flow filter."""

import argparse
import csv
import hashlib
import json
import sys
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.features.market_data.domain.review_calendars import NYSE_CALENDAR
from app.features.scanner.inputs import StudyEvidence, published_sessions


def instant(value):
    timestamp = datetime.fromisoformat(value)
    if timestamp.tzinfo is None:
        raise ValueError("Zeitangaben benötigen eine Zeitzone.")
    return timestamp


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        headers = [field.strip() for field in reader.fieldnames or []]
        if not headers or not all(headers) or len(headers) != len(set(headers)):
            raise ValueError(f"{path.name}: Spalten fehlen oder sind mehrdeutig.")
        reader.fieldnames = headers
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path.name}: Falsche Spaltenzahl in Zeile {reader.line_num}.")
            rows.append({key: value.strip() for key, value in row.items()})
        return rows


def prices_from(rows, observed_at):
    result, seen = {}, set()
    for row in rows:
        if row.get("history_rights") != "PERMITTED" or not row.get("rights_reference", "").strip():
            raise ValueError("Keine belegten Nutzungsrechte für die Nachbeobachtung.")
        if row.get("price_basis") != "SPLIT_ADJUSTED_USD_PRICE":
            raise ValueError("Die Preisachse der Nachbeobachtung ist nicht vergleichbar.")
        if not row.get("source", "").strip() or not row.get("adjustments_reference", "").strip():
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
        close_at = published_sessions().get(key[1])
        known = instant(row["known_at"])
        if close_at is None or known < close_at or known > observed_at:
            raise ValueError(f"Kursbeleg außerhalb von Handelsschluss und Beobachtungszeit: {key}")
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


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def model_signature(run):
    result = run["result"]
    governance = run["governance"]
    definition = governance["definition"]
    if (
        run["method_version"] != result["model_version"]
        or definition["schema"] != result["candidate_model_schema"]
        or not result["trend_model"]
        or not result["trend_model_version"]
    ):
        raise ValueError("Widersprüchliche Modellangaben.")
    return {
        "scanner": run["method_version"],
        "trend": result["trend_model"],
        "trend_version": result["trend_model_version"],
        "candidate": governance["model_key"],
        "candidate_version": result["candidate_model_version"],
        "candidate_schema": result["candidate_model_schema"],
        "definition_sha256": digest(definition),
    }


def check_roster(run, study, known):
    result = run["result"]
    archive = StudyEvidence.model_validate(study["archive"])
    keys = study["listing_keys"]
    roster = []
    for stock in result["stocks"]:
        symbol = stock["symbol"]
        isin, mic = keys[symbol].split("@")
        roster.append([symbol, isin, mic, stock["sector"]])
    if (
        archive.as_of.isoformat() != result["as_of"]
        or archive.known_at > known
        or run["as_of"] != result["as_of"]
        or instant(run["known_at"]) != known
        or digest(sorted(roster)) != archive.roster_sha256
        or any(
            item[field] != study["denominator"]
            for item in (run, result)
            for field in ("member_count", "expected_member_count")
        )
    ):
        raise ValueError("Historische Mitglieder, Sektoren oder Stichtag weichen vom Archiv ab.")


def compare(runs, calendar, prices, observed_at):
    if observed_at.tzinfo is None or observed_at > datetime.now(UTC):
        raise ValueError("Beobachtungszeit mit Zeitzone darf nicht in der Zukunft liegen.")
    sessions = published_sessions()
    if calendar != sorted(set(calendar)) or not calendar or any(d.weekday() >= 5 for d in calendar):
        raise ValueError("Handelskalender muss eindeutige, aufsteigende US-Handelstage enthalten.")
    all_base, all_filtered, details, seen = [], [], [], set()
    if len({r["result"]["benchmark_symbol"] for r in runs}) > 1:
        raise ValueError("SPX und SPY müssen getrennt ausgewertet werden.")
    models = None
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
        known = instant(result["known_at"])
        if as_of not in sessions or known < sessions[as_of]:
            raise ValueError("Kein belegter US-Schluss am Signalstichtag.")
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
        check_roster(run, study, known)
        signature = model_signature(run)
        if models is not None and models != signature:
            raise ValueError("Verschiedene Modellstände oder Definitionen getrennt auswerten.")
        models = signature
        frozen = [date.fromisoformat(d) for d in study["observation_sessions"]]
        if (
            study["calendar"] != NYSE_CALENDAR.source_version
            or len(frozen) != 21
            or frozen != [d for d in sessions if d > decision_date][:21]
            or window != frozen[: len(window)]
        ):
            raise ValueError("Beobachtungstage weichen vom eingefrorenen Handelskalender ab.")
        window = [day for day in window if sessions[day] <= observed_at]
        created = datetime.fromisoformat(run["created_at"])
        activated = datetime.fromisoformat(run["governance"]["activated_at"])
        if (
            created.tzinfo is None
            or activated.tzinfo is None
            or activated > known
            or created < known
            or created > observed_at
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
        "purpose": "STUDY_ONLY",
        "observed_at": observed_at.isoformat(),
        "models": models,
        "without_flow": summarize(all_base),
        "with_flow": summarize(all_filtered),
        "runs": details,
        "basis": "USD_PRICE_RETURN_BEFORE_COSTS",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observed-at", required=True, help="Beobachtungszeit mit UTC-Offset")
    parser.add_argument("--sessions", required=True, type=Path)
    parser.add_argument("--prices", required=True, type=Path)
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        observed_at = instant(args.observed_at)
        runs = [json.loads(path.read_text()) for path in args.runs]
        calendar = [date.fromisoformat(row["date"]) for row in read_csv(args.sessions)]
        # Check the decision evidence before reading outcomes.
        compare(runs, calendar, {}, observed_at)
        rows = read_csv(args.prices)
        result = compare(runs, calendar, prices_from(rows, observed_at), observed_at)
        result["observation_sha256"] = digest(rows)
    except (csv.Error, KeyError, OSError, ValueError, ArithmeticError, TypeError) as exc:
        parser.exit(1, f"Vergleich fehlgeschlagen: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
