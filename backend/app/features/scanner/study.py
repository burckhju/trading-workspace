"""Audit the point-in-time universe independently of later returns and personal choices."""

from typing import Any
from zoneinfo import ZoneInfo

from app.features.analysis.domain.breadth import ClosingBreadth, closing_breadth
from app.features.candidate.domain.enums import CandidateQualification
from app.features.market_data.domain.review_calendars import NYSE_CALENDAR
from app.features.scanner.domain import SectorResult, StockResult
from app.features.scanner.inputs import ScannerInput, published_sessions, roster_digest


def universe_gaps(data: ScannerInput) -> list[str]:
    gaps = []
    if data.universe_scope != "COMPLETE":
        gaps.append("PARTIAL_UNIVERSE")
    if not data.study:
        gaps.append("NO_ARCHIVED_ROSTER_OR_ADJUSTMENTS")
    if not data.study or data.study.history_rights != "PERMITTED":
        gaps.append("HISTORY_RIGHTS_UNCONFIRMED")
    if any(not m.isin or not m.mic for m in data.members):
        gaps.append("MISSING_LISTING_IDENTITY")
    if not all(day in published_sessions() for day in data.sessions):
        gaps.append("UNCOVERED_SESSIONS")
    return gaps


def study_record(
    data: ScannerInput, stocks: list[StockResult], sectors: list[SectorResult]
) -> dict[str, Any]:
    """Project the exact groups from the owner's evaluation. Never rerank for outcomes."""
    gaps = universe_gaps(data)
    if data.data_kind != "MARKET":
        gaps.append("SYNTHETIC")
    if any(s.rank is None for s in sectors):
        gaps.append("INCOMPLETE_FLOWS")
    flow_dates = set(data.sessions[-20:])
    for sector in data.sectors:
        window = [flow for flow in sector.flows if flow.date in flow_dates]
        if any(f.reported_at is None for f in window):
            gaps.append("MISSING_PUBLICATION_" + sector.etf)
        if len(data.sessions) >= 20 and any(
            f.date == data.sessions[-20] and not f.prior_aum_reported_at for f in window
        ):
            gaps.append("MISSING_PRIOR_AUM_" + sector.etf)

    baseline = sorted(
        s.symbol for s in stocks if s.technical_qualification is CandidateQualification.QUALIFIED
    )
    skipped = sorted(
        s.symbol
        for s in stocks
        if s.technical_qualification is CandidateQualification.NOT_EVALUABLE
    )
    if skipped:
        gaps.append("INCOMPLETE_TECHNICAL_COVERAGE")
    # The published FT-005 policy may accept LIMITED sources. Keep that result,
    # but never present it as a fully qualified study.
    price_series = {p.symbol: p for p in data.prices}
    symbols = {data.benchmark_symbol, *(m.symbol for m in data.members), *(s.etf for s in sectors)}
    dates = set(data.sessions[-200:])
    unsuitable = sorted(
        symbol
        for symbol in symbols
        if symbol not in price_series
        or len(dates) < 200
        or not dates.issubset(
            b.date
            for b in price_series[symbol].closes
            if b.quality_status == "VALID" and not b.warnings
        )
    )
    if unsuitable:
        gaps.append("INSUFFICIENT_PRICE_COVERAGE")
    selected = {s.sector for s in sectors if s.selected}
    decision_day = max(data.as_of, data.known_at.astimezone(ZoneInfo("America/New_York")).date())
    # Freeze the published schedule, never future market observations.
    horizon = [d.isoformat() for d in published_sessions() if d > decision_day][:21]
    if len(horizon) != 21:
        gaps.append("INCOMPLETE_OBSERVATION_CALENDAR")
    return {
        "schema": "US_SECTOR_STUDY/1",
        "source": data.source,
        "roster_sha256": roster_digest(data.members),
        "archive": data.study.model_dump(mode="json") if data.study else None,
        "calendar": NYSE_CALENDAR.source_version,
        "benchmark_role": "INDEX" if data.benchmark_symbol == "SPX" else "ETF_PROXY",
        "observation_sessions": horizon,
        "listing_keys": {
            member.symbol: f"{member.isin}@{member.mic}"
            for member in sorted(data.members, key=lambda member: member.symbol)
            if member.isin and member.mic
        },
        "denominator": data.expected_member_count,
        "undelivered_count": data.expected_member_count - len(stocks),
        "evaluated_count": len(stocks) - len(skipped),
        "not_evaluable": skipped,
        "excluded": sorted(s.symbol for s in stocks if s.status == "EXCLUDED"),
        "without_flow": baseline,
        "with_flow": (
            sorted(s.symbol for s in stocks if s.symbol in baseline and s.sector in selected)
            if all(s.rank is not None for s in sectors)
            else None
        ),
        "insufficient_prices": unsuitable,
        "gaps": sorted(gaps),
    }


def breadth_preview(data: ScannerInput) -> ClosingBreadth | None:
    """Offline only. No dependency on sector rankings, model activation or outcomes."""
    if len(data.sessions) < 2 or universe_gaps(data):
        return None
    members = {member.symbol for member in data.members}
    before, after = data.sessions[-2:]
    pairs = {}
    for series in data.prices:
        if series.symbol not in members:
            continue
        prices = {
            bar.date: bar.close
            for bar in series.closes
            if bar.quality_status == "VALID" and not bar.warnings
        }
        if before in prices and after in prices:
            pairs[series.symbol] = (prices[before], prices[after])
    return closing_breadth(members, pairs)
