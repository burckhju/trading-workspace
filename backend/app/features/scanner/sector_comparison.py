"""Read-only, versioned sector chart projection from a frozen scanner dataset."""

from decimal import Decimal
from typing import Any

from app.features.market.service.sector_proposals import SECTOR_PROPOSALS
from app.features.scanner.gd50 import pct, value
from app.features.scanner.inputs import ScannerInput, published_sessions

PERIODS = (5, 20, 60, 120)
PROJECTION_VERSION = "sector-comparison-1.0.0"


def sector_comparison(inputs: ScannerInput) -> dict[str, Any]:
    """Never acquire, mutate or splice source history; keep gaps explicit."""
    calendar = published_sessions()
    if any(day not in calendar for day in inputs.sessions):
        return {"version": PROJECTION_VERSION, "periods": []}
    by_symbol = {series.symbol: series for series in inputs.prices}
    symbols = [(p.code, p.ticker) for p in SECTOR_PROPOSALS] + [(None, inputs.benchmark_symbol)]
    periods = []
    for period in PERIODS:
        sessions = inputs.sessions[-(period + 1) :]
        if len(sessions) != period + 1:
            continue
        rows: list[dict[str, Any]] = []
        for sector, symbol in symbols:
            series = by_symbol.get(symbol)
            bars = {bar.date: bar for bar in series.closes} if series else {}
            prices = [
                (
                    bar.adjusted_close
                    if (bar := bars.get(day)) is not None
                    and bar.quality_status == "VALID"
                    and not bar.warnings
                    else None
                )
                for day in sessions
            ]
            start = prices[0]
            complete = start is not None and all(price is not None for price in prices)
            returns = [
                value(pct(price, start)) if start is not None and price is not None else None
                for price in prices
            ]
            endpoint = prices[-1]
            change = pct(endpoint, start) if complete and start and endpoint else None
            rows.append(
                {
                    "sector": sector,
                    "symbol": symbol,
                    "source": series.source if series else None,
                    "valid_sessions": sum(price is not None for price in prices),
                    "return_pct": value(change),
                    "points": returns,
                    "relative_pp": None,
                }
            )
        benchmark = rows[-1]["return_pct"]
        for row in rows[:-1]:
            if row["return_pct"] is not None and benchmark is not None:
                row["relative_pp"] = value(Decimal(row["return_pct"]) - Decimal(benchmark))
        periods.append(
            {
                "sessions": period,
                "dates": [day.isoformat() for day in sessions],
                "series": rows,
            }
        )
    return {"version": PROJECTION_VERSION, "periods": periods}
