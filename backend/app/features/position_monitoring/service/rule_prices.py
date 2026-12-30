"""Obtain a price for the user's confirmed rule identity, without cross-instrument fallback."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID, uuid4

from app.features.market_data.domain.enums import QualityStatus
from app.features.market_data.domain.gettex_sessions import gettex_last_session_bid
from app.features.market_data.service.contracts import LatestCompletedDailyPriceProvider
from app.features.market_data.service.types import LatestDailyPriceRequest
from app.features.position_monitoring.domain.models import (
    MonitoringRule,
    MonitoringRuleType,
    PriceObservation,
)
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductValuationStatus,
)
from app.features.position_monitoring.service.subjects import MonitoringSubject
from app.features.trade_position.domain.price_binding import PriceBasis, PriceBinding


class ProductValuationReader(Protocol):
    async def for_trade(self, trade_id: UUID) -> ProductPositionValuation | None: ...


@dataclass(frozen=True, slots=True)
class RulePriceResult:
    status: str
    reason: str
    observation: PriceObservation | None = None
    bid_valid_until: datetime | None = None


async def rule_price(
    *,
    subject: MonitoringSubject,
    rule: MonitoringRule,
    market_data: LatestCompletedDailyPriceProvider | None,
    products: ProductValuationReader | None,
    now: datetime,
    max_age_days: int,
    checked_at: Callable[[], datetime] | None = None,
) -> RulePriceResult:
    if rule.binding_issue is not None:
        return RulePriceResult("BLOCKED", rule.binding_issue)
    binding = rule.price_binding
    if binding is None:
        return RulePriceResult("BLOCKED", "RULE_PRICE_BASIS_UNCONFIRMED")
    expected = subject.warrant_id if binding.basis is PriceBasis.WARRANT else subject.underlying_id
    if expected is None or expected != binding.instrument_id:
        return RulePriceResult("BLOCKED", "RULE_INSTRUMENT_MISMATCH")
    if binding.basis is PriceBasis.WARRANT:
        if products is None:
            return RulePriceResult("MISSING", "WARRANT_QUOTE_PROVIDER_UNAVAILABLE")
        value = await products.for_trade(subject.trade_id)
        expected_pause = (
            value is not None
            and value.status is ProductValuationStatus.LAST_AVAILABLE
            and value.reason == "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE"
            and value.quote_acquisition_usable is False
            and value.quote_acquisition_reason == value.reason
            and value.source_selection_status == "SELECTED"
            and value.selected_source == "GETTEX_DELAYED"
            and value.quote_venue_mic in {"MUND", "MUNC"}
            and value.trading_status in {None, "UNKNOWN"}
        )
        if (
            value is None
            or (not value.monitoring_usable and not expected_pause)
            or value.reference_price is None
        ):
            return RulePriceResult("MISSING", value.reason if value else "NO_USABLE_WARRANT_QUOTE")
        if (
            value.trade_id != subject.trade_id
            or value.position_id != subject.position_id
            or value.isin != subject.warrant_isin
            or value.currency != binding.currency
            or value.quote_listing_id is None
            or not subject.warrant_isin
            or value.provider_identity != subject.warrant_isin
            or not value.selected_source
            or value.selected_source in {"SPARCERO", "EODHD"}
        ):
            return RulePriceResult("BLOCKED", "WARRANT_QUOTE_IDENTITY_OR_CURRENCY_MISMATCH")
        # A network fetch may finish after cycle start. Validate against the clock after it.
        assessment_at = checked_at() if checked_at else now
        observed_at = value.quote_original_bid_at or value.quote_observed_at
        # Valuation may show stale, retained or indicative values. None of those
        # can become a stop/target observation merely because it was fetched recently.
        if value.trading_status in {"SUSPENDED", "HALTED", "EXPIRED"}:
            return RulePriceResult("BLOCKED", f"WARRANT_TRADING_{value.trading_status}")
        if value.quote_retained or value.quote_refresh_error:
            return RulePriceResult("MISSING", "WARRANT_RULE_QUOTE_NOT_REFRESHED")
        if (
            value.reference_price_type != "BID"
            or value.bid is None
            or not value.bid.is_finite()
            or value.bid <= 0
            or value.bid != value.reference_price
        ):
            return RulePriceResult("MISSING", "WARRANT_RULE_BID_REQUIRED")
        if observed_at is None:
            return RulePriceResult("MISSING", "WARRANT_RULE_SOURCE_TIME_REQUIRED")
        retrieved_at = value.quote_retrieved_at
        if (
            observed_at.utcoffset() is None
            or observed_at > assessment_at
            or (
                retrieved_at is not None
                and (
                    retrieved_at.utcoffset() is None
                    or retrieved_at > assessment_at
                    or observed_at > retrieved_at
                )
            )
        ):
            return RulePriceResult("ERROR", "INVALID_QUOTE_TIMESTAMP")
        if value.max_quote_age_seconds is None or value.max_quote_age_seconds < 0:
            return RulePriceResult("BLOCKED", "WARRANT_RULE_AGE_LIMIT_REQUIRED")
        if expected_pause and gettex_last_session_bid(
            observed_at=observed_at,
            as_of=assessment_at,
            max_age_seconds=value.max_quote_age_seconds,
        ):
            # Expected pause, not a successful rule observation. All ordinary
            # identity, BID and original-clock requirements above still apply.
            return RulePriceResult("DEFERRED", value.reason)
        if (
            value.status in {ProductValuationStatus.STALE, ProductValuationStatus.LAST_AVAILABLE}
            or (assessment_at - observed_at).total_seconds() > value.max_quote_age_seconds
        ):
            return RulePriceResult("STALE", "WARRANT_QUOTE_STALE")
        if value.status is not ProductValuationStatus.AVAILABLE:
            return RulePriceResult("MISSING", "WARRANT_RULE_QUOTE_NOT_QUALIFIED")
        if value.trading_status == "CLOSED":
            return RulePriceResult("DEFERRED", "WARRANT_TRADING_CLOSED")
        if value.trading_status != "OPEN":
            return RulePriceResult("BLOCKED", "WARRANT_TRADING_STATUS_UNCONFIRMED")
        if value.analysis_warning or value.quote_acquisition_usable is False:
            return RulePriceResult("BLOCKED", "WARRANT_RULE_QUOTE_NOT_QUALIFIED")
        warning = value.analysis_warning
        context = {
            "price_type": value.reference_price_type,
            "provider": value.selected_source,
            "provider_identity": value.provider_identity,
            "isin": value.isin,
            "listing_id": str(value.quote_listing_id),
            "venue_mic": value.quote_venue_mic,
            "provider_exchange_code": value.provider_exchange_code,
            "source_mode": value.source_mode,
            "trading_status": value.trading_status,
            "delay_seconds": (
                str(value.quote_delay_seconds) if value.quote_delay_seconds is not None else None
            ),
            "observed_at": observed_at.isoformat(),
            "retrieved_at": (
                value.quote_retrieved_at.isoformat() if value.quote_retrieved_at else None
            ),
            "warning": warning,
            "refresh_error": value.quote_refresh_error,
            "execution_usable": "false",
            "quote_time_text": value.quote_time_text,
            "quote_time_basis": value.quote_time_basis,
            "evaluation_mode": "SOURCE_TIMESTAMP",
            "ordering_time_basis": "SOURCE_TIMESTAMP",
        }
        return RulePriceResult(
            "AVAILABLE",
            "WARRANT_BID_CHECKED",
            PriceObservation(
                value.reference_price,
                observed_at,
                binding,
                context,
                received_at=value.quote_retrieved_at,
            ),
            bid_valid_until=observed_at + timedelta(seconds=value.max_quote_age_seconds),
        )

    if subject.listing_id is None or subject.mapping_id is None:
        return RulePriceResult("BLOCKED", "NO_ACTIVE_UNDERLYING_MAPPING")
    if binding.currency != subject.listing_currency:
        return RulePriceResult("BLOCKED", "RULE_CURRENCY_MISMATCH")
    if market_data is None:
        return RulePriceResult("MISSING", "UNDERLYING_PROVIDER_UNAVAILABLE")
    result = await market_data.get_latest_completed_daily_price(
        LatestDailyPriceRequest(
            workspace_id=subject.workspace_id,
            listing_id=subject.listing_id,
            mapping_id=subject.mapping_id,
            correlation_id=uuid4(),
            as_of_date=now.date() - timedelta(days=1),
        )
    )
    price = result.data
    if price is None:
        return RulePriceResult("MISSING", "NO_COMPLETED_DAILY_PRICE")
    if price.listing_id != subject.listing_id or price.currency != binding.currency:
        return RulePriceResult("BLOCKED", "UNDERLYING_PRICE_IDENTITY_OR_CURRENCY_MISMATCH")
    if (
        result.quality_status is not QualityStatus.VALID
        or price.quality_status is not QualityStatus.VALID
    ):
        return RulePriceResult("ERROR", "INVALID_DAILY_PRICE_QUALITY")
    if price.trading_date >= now.date():
        return RulePriceResult("ERROR", "DAILY_SESSION_NOT_COMPLETED")
    if (now.date() - price.trading_date).days > max_age_days:
        return RulePriceResult("STALE", "COMPLETED_DAILY_PRICE_STALE")
    observed_at = price.source_updated_at or price.retrieved_at
    if observed_at > now or price.retrieved_at > now:
        return RulePriceResult("ERROR", "INVALID_QUOTE_TIMESTAMP")
    stop = rule.rule_type is MonitoringRuleType.STOP_REACHED
    return RulePriceResult(
        "AVAILABLE",
        "COMPLETED_UNDERLYING_DAILY_PRICE_CHECKED",
        PriceObservation(
            price.low if stop else price.high,
            observed_at,
            PriceBinding(PriceBasis.UNDERLYING, expected, price.currency),
            {
                "price_type": "DAILY_LOW" if stop else "DAILY_HIGH",
                "trading_date": price.trading_date.isoformat(),
                "provider": price.provider.value,
                "provider_identity": price.provider_symbol,
                "listing_id": str(price.listing_id),
                "observed_at": (
                    price.source_updated_at.isoformat() if price.source_updated_at else None
                ),
                "retrieved_at": price.retrieved_at.isoformat(),
                "source_mode": "COMPLETED_DAILY",
                "warning": "COMPLETED_SESSION_INDICATIVE_ONLY",
                "execution_usable": "false",
            },
        ),
    )


class CycleProductValuations:
    """Share one immutable valuation between this cycle's stop and target checks."""

    def __init__(self, source: ProductValuationReader) -> None:
        self._source = source
        self._values: dict[UUID, ProductPositionValuation | None] = {}

    async def for_trade(self, trade_id: UUID) -> ProductPositionValuation | None:
        if trade_id not in self._values:
            self._values[trade_id] = await self._source.for_trade(trade_id)
        return self._values[trade_id]

    def snapshot_for_trade(self, trade_id: UUID) -> ProductPositionValuation | None:
        """Read only an already observed value. Never call the underlying provider."""
        return self._values.get(trade_id)
