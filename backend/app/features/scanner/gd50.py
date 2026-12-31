"""Independent, observation-only momentum scanner; never invokes Candidate or order logic."""

from datetime import date
from decimal import Decimal
from typing import Any

from app.features.market.service.sector_proposals import SECTOR_PROPOSALS
from app.features.scanner.inputs import Bar, Member, ScannerInput, published_sessions

METHOD_VERSION = "gd50-1.0.0"
HUNDRED = Decimal(100)


def pct(a: Decimal, b: Decimal) -> Decimal:
    return (a / b - 1) * HUNDRED


def mean(values: list[Decimal]) -> Decimal:
    return sum(values, Decimal(0)) / len(values)


def value(number: Decimal | None) -> str | None:
    return str(number) if number is not None else None


def _window(
    bars: dict[date, Bar], sessions: list[date], count: int, *, adjusted: bool
) -> list[Decimal] | None:
    if len(sessions) < count:
        return None
    result: list[Decimal] = []
    for day in sessions[-count:]:
        bar = bars.get(day)
        if bar is None or bar.quality_status != "VALID" or bar.warnings:
            return None
        price = bar.adjusted_close if adjusted else bar.close
        if price is None:
            return None
        result.append(price)
    return result


def _sector(
    bars: dict[date, Bar], sessions: list[date], benchmark: Decimal | None
) -> dict[str, Any]:
    returns: dict[int, Decimal | None] = {}
    for period in (5, 20, 60):
        closes = _window(bars, sessions, period + 1, adjusted=True)
        returns[period] = pct(closes[-1], closes[0]) if closes else None
    closes50 = _window(bars, sessions, 50, adjusted=True)
    r20 = returns[20]
    return {
        "return_5": value(returns[5]),
        "return_20": value(r20),
        "return_60": value(returns[60]),
        "distance_gd50": value(pct(closes50[-1], mean(closes50)) if closes50 else None),
        "relative_20": value(
            r20 - benchmark if r20 is not None and benchmark is not None else None
        ),
        "selected": r20 is not None and r20 > 0,
        "evaluability": "VALID" if r20 is not None else "MISSING",
    }


def _stock(member: Member, bars: dict[date, Bar], sessions: list[date]) -> dict[str, Any]:
    row: dict[str, Any] = {
        "symbol": member.symbol,
        "name": member.name,
        "sector": member.sector,
        "status": "NOT_EVALUABLE",
        "reason": "85 aufeinanderfolgende gültige US-Schlusskurse erforderlich.",
        "close": None,
        "gd50": None,
        "distance": None,
        "signal_date": None,
        "signal_close": None,
        "signal_gd50": None,
        "low_date": None,
        "low": None,
        "recovery": None,
        "drawdown": None,
        "below_sessions": None,
        "gd50_change_5": None,
        "volume_ratio": None,
        "chart": [],
    }
    # Even if the visible chart has earlier gaps, do not produce a signal without
    # the complete comparison/low window. 85 consecutive dates match the pilot.
    if _window(bars, sessions, 85, adjusted=False) is None:
        return row
    averages: dict[int, Decimal] = {}
    for i in range(49, len(sessions)):
        window = _window(bars, sessions[: i + 1], 50, adjusted=False)
        if window is not None:
            averages[i] = mean(window)
    n = len(sessions)
    last = bars[sessions[-1]].close
    average = averages[n - 1]
    row.update(
        status="NO_SIGNAL",
        reason="Kein frischer Schlusskurs-Ausbruch mit Kurs weiterhin über dem GD50.",
        close=value(last),
        gd50=value(average),
        distance=value(pct(last, average)),
        gd50_change_5=value(pct(average, averages[n - 6])),
    )
    crosses = [
        i
        for i in range(n - 5, n)
        if bars[sessions[i - 1]].close <= averages[i - 1] and bars[sessions[i]].close > averages[i]
    ]
    if not crosses or last <= average:
        return row
    i = crosses[-1]
    j = min(range(i - 20, i), key=lambda k: bars[sessions[k]].close)
    k = max(range(j - 20, j), key=lambda k: bars[sessions[k]].close)
    low = bars[sessions[j]].close
    recovery = pct(last, low)
    drawdown = -pct(low, bars[sessions[k]].close)
    below = 0
    for u in range(i - 1, 48, -1):
        if u not in averages or bars[sessions[u]].close > averages[u]:
            break
        below += 1
    qualified = below >= 3 and recovery >= 3 and drawdown >= 5
    volume = bars[sessions[i]].volume
    preceding = [bars[sessions[u]].volume for u in range(i - 20, i)]
    volume_ratio = None
    if volume is not None and all(v is not None for v in preceding):
        average_volume = mean([Decimal(v) for v in preceding if v is not None])
        if average_volume > 0:
            volume_ratio = Decimal(volume) / average_volume

    chart = []
    for u in range(max(n - 80, 0), n):
        bar = bars.get(sessions[u])
        chart.append(
            {
                "date": sessions[u].isoformat(),
                "close": (
                    value(bar.close)
                    if bar is not None and bar.quality_status == "VALID" and not bar.warnings
                    else None
                ),
                "gd50": value(averages.get(u)),
            }
        )
    row.update(
        status="RECOVERY" if qualified else "CROSS_ONLY",
        reason=(
            "Frischer GD50-Ausbruch nach belegtem Schlusstief."
            if qualified
            else "Frischer GD50-Ausbruch; nicht alle Erholungskriterien erfüllt."
        ),
        signal_date=sessions[i].isoformat(),
        signal_close=value(bars[sessions[i]].close),
        signal_gd50=value(averages[i]),
        low_date=sessions[j].isoformat(),
        low=value(low),
        recovery=value(recovery),
        drawdown=value(drawdown),
        below_sessions=below,
        volume_ratio=value(volume_ratio),
        chart=chart,
    )
    return row


def screen_gd50(inputs: ScannerInput) -> dict[str, Any]:
    """Evaluate the exact frozen close/sector method, preserving all data gaps."""
    cal = published_sessions()
    sessions = inputs.sessions
    if any(day not in cal for day in sessions) or inputs.known_at < cal.get(
        inputs.as_of, inputs.known_at
    ):
        raise ValueError("Kein vollständig belegter US-Handelskalender bis zum Stichtag.")
    all_series = {series.symbol: series for series in inputs.prices}
    by_symbol = {
        symbol: {bar.date: bar for bar in series.closes} for symbol, series in all_series.items()
    }
    benchmark_closes = _window(
        by_symbol.get(inputs.benchmark_symbol, {}), sessions, 21, adjusted=True
    )
    benchmark = pct(benchmark_closes[-1], benchmark_closes[0]) if benchmark_closes else None
    meta = {sector.sector: sector for sector in inputs.sectors}
    sectors = []
    stocks = []
    for proposal in SECTOR_PROPOSALS:
        metric = _sector(by_symbol.get(proposal.ticker, {}), sessions, benchmark)
        members = [member for member in inputs.members if member.sector == proposal.code]
        data = meta.get(proposal.code)
        expected = data.expected_members if data is not None else None
        complete_membership = expected is not None and len(members) == expected
        rows = (
            [_stock(member, by_symbol.get(member.symbol, {}), sessions) for member in members]
            if metric["selected"]
            else []
        )
        for row in rows:
            series = all_series.get(row["symbol"])
            row["source"] = series.source if series else None
            if row["status"] == "NOT_EVALUABLE" and inputs.acquisition_gaps:
                row["reason"] = inputs.acquisition_gaps.get(row["symbol"], row["reason"])
        stocks.extend(rows)
        sector_series = all_series.get(proposal.ticker)
        sectors.append(
            {
                "sector": proposal.code,
                "etf": proposal.ticker,
                **metric,
                "source": sector_series.source if sector_series else None,
                "expected": expected,
                "members": len(members),
                "membership_complete": complete_membership,
                "membership_source": data.membership_source if data else None,
                "reason": (inputs.acquisition_gaps or {}).get(proposal.ticker),
                "checked": sum(row["status"] != "NOT_EVALUABLE" for row in rows),
                "signals": sum(row["status"] in {"RECOVERY", "CROSS_ONLY"} for row in rows),
            }
        )
    sectors.sort(
        key=lambda row: (
            row["return_20"] is None,
            -Decimal(row["return_20"] or "0"),
            row["etf"],
        )
    )
    stocks.sort(
        key=lambda row: (
            {"RECOVERY": 0, "CROSS_ONLY": 1, "NO_SIGNAL": 2, "NOT_EVALUABLE": 3}[row["status"]],
            not (0 < Decimal(row["distance"] or "999") <= 2),
            not (Decimal(row["gd50_change_5"] or "0") > 0),
            -int((row["signal_date"] or "0000-00-00").replace("-", "")),
            Decimal(row["distance"] or "999"),
            row["symbol"],
        )
    )
    return {
        # The existing archived-run envelope and flow model are left intact.
        # Keeping stocks empty here also prevents any legacy candidate handoff.
        "model_version": METHOD_VERSION,
        "as_of": inputs.as_of.isoformat(),
        "known_at": inputs.known_at.isoformat(),
        "benchmark_symbol": inputs.benchmark_symbol,
        "market_context": "NOT_EVALUABLE",
        "candidate_model_version": None,
        "sectors": [],
        "stocks": [],
        "reasons": [],
        "gd50": {
            "sectors": sectors,
            "stocks": stocks,
            "benchmark_return_20": value(benchmark),
            "complete": benchmark is not None
            and all(
                row["evaluability"] == "VALID"
                and (
                    not row["selected"]
                    or (row["membership_complete"] and row["checked"] == row["members"])
                )
                for row in sectors
            ),
        },
    }
