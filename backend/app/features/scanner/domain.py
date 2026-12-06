"""Point-in-time price observations and the published scanner result contract."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, localcontext
from typing import Literal

from pydantic import BaseModel, Field

from app.features.analysis.domain.enums import (
    AnalysisQualityStatus,
    CriterionClassification,
    PriceField,
)
from app.features.analysis.domain.model_versions import calculate_for_version
from app.features.analysis.domain.models import AnalysisComputation, AnalysisParameters, SnapshotRow
from app.features.analysis.domain.top_down import (
    RelativeStrengthResult,
    calculate_relative_strength,
)
from app.features.candidate.domain.enums import CandidateQualification
from app.features.scanner.inputs import Bar, PriceSeries

# Bind both the numerical semantics and source-quality policy for reproducible runs.
TREND_MODEL = "EOD_TREND_MOMENTUM"
TREND_VERSION = "1.0.1"
PARAMETERS = AnalysisParameters(price_field=PriceField.CLOSE)
HUNDRED = Decimal(100)


def _source_precision[T](calculate: Callable[[], T]) -> T:
    # Try the released arithmetic first. A valid 32-digit source ratio may exceed
    # the default Decimal context when the same owner quantizes it to six places.
    try:
        return calculate()
    except InvalidOperation:
        with localcontext(prec=52):
            return calculate()


class SectorResult(BaseModel):
    sector: str
    etf: str
    rank: int | None = None
    selected: bool = False
    flow_20d_usd: Decimal | None = None
    flow_5d_usd: Decimal | None = None
    flow_20d_pct_aum: Decimal | None = None
    prior_aum_usd: Decimal | None = None
    observed_flow_days_20d: int = 0
    missing_flow_dates: list[date] = Field(default_factory=list)
    flow_sources: list[str] = Field(default_factory=list)
    relative_strength_pct_points: Decimal | None = None
    long_trend: CriterionClassification
    price_source: str | None = None
    reasons: list[str] = Field(default_factory=list)


class PeerResult(BaseModel):
    symbol: str
    forward_pe: Decimal


class StockResult(BaseModel):
    symbol: str
    name: str
    sector: str
    status: Literal["WATCH", "PLANNING_SCENARIO", "EXCLUDED", "NOT_EVALUABLE"]
    technical_qualification: CandidateQualification
    relative_strength_pct_points: Decimal | None
    medium_trend: CriterionClassification
    long_trend: CriterionClassification
    close: Decimal | None
    currency: Literal["USD"] = "USD"
    sma_50: Decimal | None
    sma_200: Decimal | None
    high_52w: Decimal | None
    distance_high_52w_pct: Decimal | None
    quality: AnalysisQualityStatus
    price_source: str | None
    fundamentals_source: str | None = None
    fundamentals_period_end: date | None = None
    fundamentals_known_at: datetime | None = None
    revenue_growth_pct: Decimal | None = None
    eps_growth_pct: Decimal | None = None
    outlook: str | None = None
    forward_pe: Decimal | None = None
    peers: list[PeerResult] = Field(default_factory=list)
    setup_source: str | None = None
    setup_known_at: datetime | None = None
    setup_as_of: date | None = None
    entry: Decimal | None = None
    stop: Decimal | None = None
    target1: Decimal | None = None
    target2: Decimal | None = None
    crv: Decimal | None = None
    reasons: list[str] = Field(default_factory=list)


@dataclass(frozen=True)
class PriceEvidence:
    bars: dict[date, Bar]
    source: str | None
    analysis: AnalysisComputation | None

    @property
    def quality(self) -> AnalysisQualityStatus:
        if self.analysis is None:
            return AnalysisQualityStatus.INSUFFICIENT
        return self.analysis.quality_status

    def criterion(self, key: str) -> CriterionClassification:
        if self.analysis:
            for item in self.analysis.criteria:
                if item.code == key:
                    return item.classification
        return CriterionClassification.NOT_EVALUABLE

    def metric(self, key: str) -> Decimal | None:
        value = self.analysis.metrics.get(key) if self.analysis else None
        return Decimal(value) if value is not None else None


def price_evidence(series: PriceSeries | None, sessions: list[date]) -> PriceEvidence:
    if series is None:
        return PriceEvidence({}, None, None)
    bars = {bar.date: bar for bar in series.closes}
    window = sessions[-PARAMETERS.long_window :]
    if len(window) < PARAMETERS.long_window or any(day not in bars for day in window):
        return PriceEvidence(bars, series.source, None)

    ordered_bars = (bars[day] for day in window)
    rows = tuple(
        SnapshotRow(
            trading_date=bar.date,
            open=bar.open,
            high=bar.high,
            low=bar.low,
            close=bar.close,
            adjusted_close=None,
            volume=None if bar.volume is None else Decimal(bar.volume),
            currency="USD",
            provider=series.source,
            provider_symbol=series.symbol,
            quality_status=bar.quality_status,
            warnings=tuple(bar.warnings),
        )
        for bar in ordered_bars
    )
    analysis = _source_precision(
        lambda: calculate_for_version(
            PARAMETERS, rows, model_id=TREND_MODEL, model_version=TREND_VERSION
        )
    )
    return PriceEvidence(bars, series.source, analysis)


def relative_strength(
    subject: PriceEvidence, reference: PriceEvidence, sessions: list[date]
) -> RelativeStrengthResult:
    # Missing common sessions must not silently lengthen the 60-session horizon.
    window = sessions[-61:]
    if len(window) != 61 or any(
        day not in subject.bars or day not in reference.bars for day in window
    ):
        return calculate_relative_strength((), ())
    subject_prices = tuple(subject.bars[day].close for day in window)
    reference_prices = tuple(reference.bars[day].close for day in window)
    return _source_precision(lambda: calculate_relative_strength(subject_prices, reference_prices))


def high_52w(evidence: PriceEvidence, sessions: list[date]) -> Decimal | None:
    # 252 sessions, independently of FT-006's descriptive 52-observation range.
    window = sessions[-252:]
    if len(window) < 252 or any(day not in evidence.bars for day in window):
        return None
    return max(evidence.bars[day].high for day in window)
