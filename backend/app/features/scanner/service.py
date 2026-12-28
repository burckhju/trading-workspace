"""Reproducible S&P 500 flow screening with explicitly resolved Candidate rules."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, localcontext
from typing import Any

from app.features.analysis.domain.enums import AnalysisQualityStatus
from app.features.analysis.domain.top_down import (
    ContextClassification,
    MarketContextResult,
    RelativeStrengthResult,
    TradingDirection,
    calculate_market_context,
)
from app.features.candidate.domain.enums import (
    CandidateCriterionEvaluation,
    CandidateQualification,
    CandidateRuleSeverity,
)
from app.features.candidate.domain.models import CandidateEvaluationInput
from app.features.candidate.domain.runtime_definition import (
    CandidateRuntimeRules,
    evaluate_candidate_with_runtime_rules,
)
from app.features.market.service.sector_proposals import SECTOR_PROPOSALS
from app.features.scanner.domain import (
    HUNDRED,
    TREND_MODEL,
    TREND_VERSION,
    PeerResult,
    PriceEvidence,
    SectorResult,
    StockResult,
    high_52w,
    price_evidence,
    relative_strength,
)
from app.features.scanner.inputs import Fundamental, Member, ScannerInput, SectorInput, Setup
from app.features.scanner.study import study_record

METHOD_VERSION = "1.0.0"

_REQUIRED_CRITERIA = {
    "TD-MARKET-001": "Gesamtmarktlage laut aktivem Modell",
    "TD-SECTOR-001": "Langfristiger Sektortrend",
    "TD-SECTOR-002": "Relative Stärke des Sektors gegenüber dem Markt",
    "TD-UNDERLYING-001": "Langfristiger Aktientrend",
    "TD-UNDERLYING-002": "Mittelfristiger Aktientrend",
    "TD-UNDERLYING-003": "Relative Stärke der Aktie gegenüber dem Sektor",
}


def _pct_points(result: RelativeStrengthResult) -> Decimal | None:
    delta = result.relative_performance
    return None if delta is None else delta * HUNDRED


def _add_flows(result: SectorResult, data: SectorInput | None, sessions: list[date]) -> None:
    by_day = {flow.date: flow for flow in data.flows} if data else {}
    last_20 = sessions[-20:]
    result.missing_flow_dates = [day for day in last_20 if day not in by_day]
    result.observed_flow_days_20d = len(last_20) - len(result.missing_flow_dates)
    for count in (5, 20):
        window = sessions[-count:]
        if len(window) < count or any(day not in by_day for day in window):
            result.reasons.append(f"ETF-Nettoflüsse für {count} Handelstage unvollständig.")
            continue
        # Source amounts may have 32 significant digits, plus two for a 20-day sum.
        with localcontext(prec=36):
            total = sum((by_day[day].net_flow_usd for day in window), Decimal(0))
        if count == 5:
            result.flow_5d_usd = total
            continue
        result.flow_20d_usd = total
        aum = by_day[window[0]].prior_aum_usd
        result.prior_aum_usd = aum
        if aum is not None and aum > 0:
            result.flow_20d_pct_aum = total * HUNDRED / aum
        else:
            result.reasons.append("Fondsvermögen vor dem ersten Handelstag fehlt.")
    result.flow_sources = sorted({by_day[day].source for day in sessions[-20:] if day in by_day})


def _rank_sectors(sectors: list[SectorResult]) -> bool:
    if any(sector.flow_20d_usd is None for sector in sectors):
        return False
    sectors.sort(key=lambda sector: ((sector.flow_20d_usd or Decimal(0)).copy_negate(), sector.etf))
    for rank, sector in enumerate(sectors, start=1):
        sector.rank = rank
        sector.selected = rank <= 3 and sector.flow_20d_usd is not None and sector.flow_20d_usd > 0
    return True


def _fundamental_context(stock: StockResult, evidence: Fundamental | None) -> bool:
    if evidence is None:
        stock.reasons.append("Fundamentaldaten und Branchenvergleich fehlen.")
        return False
    stock.fundamentals_source = evidence.source
    stock.fundamentals_period_end = evidence.period_end
    stock.fundamentals_known_at = evidence.known_at
    stock.revenue_growth_pct = evidence.revenue_growth_pct
    stock.eps_growth_pct = evidence.eps_growth_pct
    stock.forward_pe = evidence.forward_pe
    stock.outlook = evidence.outlook
    stock.peers = [
        PeerResult(symbol=peer.symbol, forward_pe=peer.forward_pe) for peer in evidence.peers
    ]
    gaps: list[str] = []
    if stock.revenue_growth_pct is None:
        gaps.append("Umsatzentwicklung fehlt.")
    if stock.eps_growth_pct is None:
        gaps.append("Entwicklung des Gewinns je Aktie fehlt.")
    if not stock.outlook:
        gaps.append("Belegter Unternehmensausblick fehlt.")
    if stock.forward_pe is None or stock.forward_pe <= 0:
        gaps.append("Ein vergleichbares positives erwartetes KGV der Aktie fehlt.")
    if sum(peer.forward_pe > 0 for peer in stock.peers) < 2:
        gaps.append("Weniger als zwei Vergleichsunternehmen mit positivem erwartetem KGV.")
    stock.reasons.extend(gaps)
    return not gaps


def _setup_context(stock: StockResult, evidence: Setup | None) -> bool:
    if evidence:
        stock.setup_source = evidence.source
        stock.setup_known_at = evidence.known_at
        stock.setup_as_of = evidence.as_of
        stock.entry = evidence.entry
        stock.stop = evidence.stop
        stock.target1 = evidence.target1
        stock.target2 = evidence.target2
    entry, stop, target1, target2 = stock.entry, stock.stop, stock.target1, stock.target2
    if entry is None or stop is None or target1 is None or target2 is None:
        stock.reasons.append("Für das Planungsszenario fehlen belegte Kursmarken.")
        return False
    if not 0 < stop < entry < target1 < target2:
        stock.reasons.append("Die Kursmarken bilden kein konsistentes Long-Szenario.")
        return False
    with localcontext(prec=36):
        reward, risk = target1 - entry, entry - stop
        stock.crv = reward / risk
        exceeds_minimum = reward > 2 * risk
    if not exceeds_minimum:
        stock.reasons.append("Das Chance-Risiko-Verhältnis bis Ziel 1 liegt bei höchstens 2.")
        return False
    return True


def _technical_review(
    prices: PriceEvidence,
    sector_prices: PriceEvidence,
    market: MarketContextResult,
    sector_rs: RelativeStrengthResult,
    stock_rs: RelativeStrengthResult,
    rules: CandidateRuntimeRules | None,
) -> tuple[CandidateQualification, list[str]]:
    if rules is None:
        return CandidateQualification.NOT_EVALUABLE, ["Aktives Kandidatenmodell fehlt."]
    evaluation = evaluate_candidate_with_runtime_rules(
        CandidateEvaluationInput(
            direction=TradingDirection.LONG,
            market_context=market.classification,
            market_quality=market.quality_status,
            sector_trend=sector_prices.criterion("LONG_TREND"),
            sector_relative_strength=sector_rs.classification,
            sector_quality=(
                AnalysisQualityStatus.INSUFFICIENT
                if sector_rs.quality_status is AnalysisQualityStatus.INSUFFICIENT
                else sector_prices.quality
            ),
            underlying_long_trend=prices.criterion("LONG_TREND"),
            underlying_medium_trend=prices.criterion("MEDIUM_TREND"),
            underlying_short_trend=prices.criterion("SHORT_TREND"),
            underlying_relative_strength=stock_rs.classification,
            underlying_quality=(
                AnalysisQualityStatus.INSUFFICIENT
                if stock_rs.quality_status is AnalysisQualityStatus.INSUFFICIENT
                else prices.quality
            ),
            momentum=prices.criterion("MOMENTUM_120"),
            volatility=prices.metric("annualized_volatility"),
            range_position=prices.metric("range_position"),
        ),
        rules,
    )
    reasons = []
    for item in evaluation.criteria:
        if item.severity is CandidateRuleSeverity.REQUIRED:
            name = _REQUIRED_CRITERIA[item.criterion_id]
            if item.evaluation is CandidateCriterionEvaluation.NOT_FULFILLED:
                reasons.append(f"Kriterium verfehlt ({name}).")
            elif item.evaluation is CandidateCriterionEvaluation.NOT_EVALUABLE:
                reasons.append(f"Datengrundlage reicht nicht aus ({name}).")
        elif item.severity is CandidateRuleSeverity.WARNING and (
            item.evaluation is not CandidateCriterionEvaluation.FULFILLED
        ):
            warning = (
                "Kurzfristiger Aktientrend" if item.criterion_id.endswith("W01") else "Momentum"
            )
            reasons.append(f"Das Kandidatenmodell meldet einen Warnhinweis ({warning}).")
    if evaluation.quality_status is AnalysisQualityStatus.LIMITED:
        reasons.append("Mindestens eine Kursreihe hat eingeschränkte Quellenqualität.")
    if market.classification is ContextClassification.CAUTIOUS:
        reasons.append("Der Gesamtmarkt mahnt zur Vorsicht.")
    return evaluation.qualification, reasons


def _stock_result(
    member: Member,
    prices: PriceEvidence,
    sector: SectorResult,
    sector_prices: PriceEvidence,
    market: MarketContextResult,
    sector_rs: RelativeStrengthResult,
    rules: CandidateRuntimeRules | None,
    sessions: list[date],
    fundamental: Fundamental | None,
    setup: Setup | None,
) -> StockResult:
    stock_rs = relative_strength(prices, sector_prices, sessions)
    qualification, reasons = _technical_review(
        prices, sector_prices, market, sector_rs, stock_rs, rules
    )
    bar = prices.bars.get(sessions[-1])
    close = None if bar is None else bar.close
    high = high_52w(prices, sessions)
    distance = (close / high - 1) * HUNDRED if close is not None and high else None
    stock = StockResult(
        symbol=member.symbol,
        name=member.name,
        sector=member.sector,
        status="NOT_EVALUABLE",
        technical_qualification=qualification,
        relative_strength_pct_points=_pct_points(stock_rs),
        medium_trend=prices.criterion("MEDIUM_TREND"),
        long_trend=prices.criterion("LONG_TREND"),
        close=close,
        sma_50=prices.metric("sma_50"),
        sma_200=prices.metric("sma_200"),
        high_52w=high,
        distance_high_52w_pct=distance,
        quality=prices.quality,
        price_source=prices.source,
        reasons=reasons,
    )
    if prices.analysis is None:
        stock.reasons.append("200 vollständige Handelstage für die Trendprüfung fehlen.")
    if high is None:
        stock.reasons.append("Für das 52-Wochen-Hoch fehlen 252 vollständige Handelstage.")
    fundamentals_complete = _fundamental_context(stock, fundamental)
    planning = _setup_context(stock, setup)
    if sector.rank is None:
        stock.reasons.append("Sektorauswahl wegen unvollständiger Zuflussdaten offen.")
    elif not sector.selected:
        stock.status = "EXCLUDED"
        stock.reasons.append(
            "Sektor gehört nicht zu den bis zu drei größten positiven Nettozuflüssen."
        )
    elif qualification is CandidateQualification.QUALIFIED:
        stock.status = "PLANNING_SCENARIO" if planning and fundamentals_complete else "WATCH"
    elif qualification is CandidateQualification.NOT_QUALIFIED:
        stock.status = "EXCLUDED"
    return stock


def screen(snapshot: ScannerInput, rules: CandidateRuntimeRules | None = None) -> dict[str, Any]:
    """Evaluate every dated member once, retaining the baseline independent of sector flows."""
    sessions = snapshot.sessions
    evidence = {series.symbol: price_evidence(series, sessions) for series in snapshot.prices}
    missing = PriceEvidence({}, None, None)
    benchmark = evidence.get(snapshot.benchmark_symbol, missing)
    market = calculate_market_context(
        direction=TradingDirection.LONG,
        long_trend=benchmark.criterion("LONG_TREND"),
        medium_trend=benchmark.criterion("MEDIUM_TREND"),
        short_trend=benchmark.criterion("SHORT_TREND"),
        quality_status=benchmark.quality,
    )
    flow_data = {sector.sector: sector for sector in snapshot.sectors}
    sectors: list[SectorResult] = []
    strengths: dict[str, RelativeStrengthResult] = {}
    for proposal in SECTOR_PROPOSALS:
        sector_prices = evidence.get(proposal.ticker, missing)
        rs = relative_strength(sector_prices, benchmark, sessions)
        strengths[proposal.code] = rs
        sector = SectorResult(
            sector=proposal.code,
            etf=proposal.ticker,
            long_trend=sector_prices.criterion("LONG_TREND"),
            relative_strength_pct_points=_pct_points(rs),
            price_source=sector_prices.source,
        )
        if sector_prices.analysis is None:
            sector.reasons.append("Für den Sektortrend fehlen 200 vollständige Handelstage.")
        if rs.relative_performance is None:
            sector.reasons.append("Für den Marktvergleich fehlen 61 gemeinsame Kurse.")
        _add_flows(sector, flow_data.get(proposal.code), sessions)
        sectors.append(sector)

    reasons = []
    if not _rank_sectors(sectors):
        reasons.append("Die 20-Tage-Zuflüsse liegen nicht für alle elf Sektoren vor.")
    if snapshot.universe_scope == "PARTIAL":
        reasons.append("Die Aktienauswahl umfasst nur das ausgewiesene Teiluniversum.")
    if rules is None:
        reasons.append("Zum Stichtag ist kein ausführbares Kandidatenmodell belegt.")
    by_sector = {sector.sector: sector for sector in sectors}
    fundamentals = {item.symbol: item for item in snapshot.fundamentals}
    setups = {item.symbol: item for item in snapshot.setups}
    stocks = []
    for member in snapshot.members:
        sector = by_sector[member.sector]
        stocks.append(
            _stock_result(
                member,
                evidence.get(member.symbol, missing),
                sector,
                evidence.get(sector.etf, missing),
                market,
                strengths[member.sector],
                rules,
                sessions,
                fundamentals.get(member.symbol),
                setups.get(member.symbol),
            )
        )
    stocks.sort(
        key=lambda stock: (
            by_sector[stock.sector].rank or 12,
            stock.relative_strength_pct_points is None,
            -(stock.relative_strength_pct_points or 0),
            stock.symbol,
        )
    )
    return {
        "study": study_record(snapshot, stocks, sectors),
        "model_version": METHOD_VERSION,
        "trend_model": TREND_MODEL,
        "trend_model_version": TREND_VERSION,
        "as_of": snapshot.as_of.isoformat(),
        "known_at": snapshot.known_at.isoformat(),
        "benchmark_symbol": snapshot.benchmark_symbol,
        "benchmark_price_source": benchmark.source,
        "market_context": market.classification.value,
        "data_kind": snapshot.data_kind,
        "universe_scope": snapshot.universe_scope,
        "price_basis": snapshot.price_basis,
        "expected_member_count": snapshot.expected_member_count,
        "member_count": len(stocks),
        "candidate_model_version": rules.model_version if rules else None,
        "candidate_model_schema": rules.schema if rules else None,
        "sectors": [sector.model_dump(mode="json") for sector in sectors],
        "stocks": [stock.model_dump(mode="json") for stock in stocks],
        "reasons": reasons,
    }
