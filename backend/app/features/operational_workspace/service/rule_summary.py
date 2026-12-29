"""Match a completed monitoring cycle to today's rules without evaluating or fetching."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.di import ApplicationContainer
from app.features.position_monitoring.domain.models import MonitoringRule, MonitoringRuleType
from app.features.position_monitoring.domain.transitions import TriggerTransition
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductValuationStatus,
)
from app.features.position_monitoring.service.rule_prices import CycleProductValuations
from app.features.position_monitoring.service.runner import PositionMonitoringRunner
from app.features.position_monitoring.service.subjects import (
    MonitoringSubject,
    SqlAlchemyMonitoringSubjectReader,
)
from app.features.trade_position.domain.price_binding import PriceBasis


@dataclass(frozen=True, slots=True)
class RuleSummary:
    kind: Literal["STOP", "TARGET"]
    threshold: Decimal
    basis: str | None
    currency: str | None
    status: Literal["CHECKED", "TRIGGERED", "UNCONFIRMED", "UNCHECKED"]
    reason: str
    checked_at: datetime | None
    observed_at: str | None = None
    source: str | None = None
    valid_until: datetime | None = None


def summarize_rule(
    subject: MonitoringSubject,
    rule: MonitoringRule,
    check: dict[str, str | None] | None,
    *,
    now: datetime,
    completed: datetime | None,
    max_age_days: int,
    valuation: ProductPositionValuation | None,
) -> RuleSummary:
    stop = rule.rule_type is MonitoringRuleType.STOP_REACHED
    binding = rule.price_binding

    def summary(
        status: Literal["CHECKED", "TRIGGERED", "UNCONFIRMED", "UNCHECKED"],
        reason: str,
        evidence: dict[str, str | None] | None = None,
        valid_until: datetime | None = None,
    ) -> RuleSummary:
        return RuleSummary(
            "STOP" if stop else "TARGET",
            rule.threshold,
            binding.basis.value if binding else None,
            binding.currency if binding else None,
            status,
            reason,
            completed if evidence else None,
            evidence.get("observed_at") if evidence else None,
            evidence.get("provider") if evidence else None,
            valid_until,
        )

    if binding is None:
        return summary("UNCONFIRMED", "RULE_PRICE_BASIS_UNCONFIRMED")
    if rule.binding_issue:
        return summary("UNCHECKED", rule.binding_issue)
    warrant = binding.basis is PriceBasis.WARRANT
    if binding.instrument_id != (subject.warrant_id if warrant else subject.underlying_id):
        return summary("UNCONFIRMED", "RULE_INSTRUMENT_MISMATCH")
    if not check or completed is None or completed > now:
        return summary("UNCHECKED", "NO_MATCHING_CHECK")
    expected = {
        "trade_id": str(subject.trade_id),
        "position_id": str(subject.position_id),
        "rule_key": rule.rule_key,
        "isin": subject.warrant_isin,
        "threshold": str(rule.threshold),
        **binding.as_dict(),
    }
    if any(check.get(k) != v for k, v in expected.items()):
        return summary("UNCHECKED", "NO_MATCHING_CHECK")
    reason = check.get("reason") or "NO_MATCHING_CHECK"
    if check.get("status") != "AVAILABLE":
        return summary("UNCHECKED", reason, check)
    # A successful price lookup alone does not establish a successful evaluation.
    transition = check.get("transition")
    if transition not in tuple(TriggerTransition):
        return summary("UNCHECKED", "NO_MATCHING_CHECK")
    if warrant:
        if (
            reason != "WARRANT_BID_CHECKED"
            or check.get("price_type") != "BID"
            or not check.get("provider")
            or check.get("provider") in {"SPARCERO", "EODHD"}
            or check.get("warning")
            or not check.get("observed_at")
            or not check.get("bid_valid_until")
        ):
            return summary("UNCHECKED", "WARRANT_RULE_BID_REQUIRED", check)
        try:
            price = Decimal(check.get("observed_value") or "")
            observed = datetime.fromisoformat(check["observed_at"] or "")
            expires = datetime.fromisoformat(check["bid_valid_until"] or "")
        except InvalidOperation:
            return summary("UNCHECKED", "NO_MATCHING_CHECK", check)
        except ValueError:
            return summary("UNCHECKED", "INVALID_QUOTE_TIMESTAMP", check)
        if observed.tzinfo is None or expires.tzinfo is None or observed > completed:
            return summary("UNCHECKED", "INVALID_QUOTE_TIMESTAMP", check)
        if expires < now:
            return summary("UNCHECKED", "WARRANT_QUOTE_STALE", check)
        # A newer quote can arrive between two cycles. A previous result must never
        # qualify a different displayed bid, even within the same freshness window.
        if (
            valuation is None
            or valuation.status is not ProductValuationStatus.AVAILABLE
            or not valuation.monitoring_usable
            or valuation.analysis_warning
            or valuation.quote_retained
            or valuation.quote_refresh_error
            or valuation.quote_age_limit_exceeded
            or valuation.trade_id != subject.trade_id
            or valuation.position_id != subject.position_id
            or valuation.isin != subject.warrant_isin
            or valuation.currency != binding.currency
            or valuation.reference_price_type != "BID"
            or not price.is_finite()
            or price != valuation.reference_price
            or price != valuation.bid
            or observed != (valuation.quote_original_bid_at or valuation.quote_observed_at)
            or valuation.selected_source != check.get("provider")
            or valuation.provider_identity != check.get("provider_identity")
            or valuation.quote_listing_id is None
            or str(valuation.quote_listing_id) != check.get("listing_id")
            or valuation.quote_venue_mic != check.get("venue_mic")
        ):
            return summary("UNCHECKED", "NO_MATCHING_CHECK", check)
    else:
        if (
            reason != "COMPLETED_UNDERLYING_DAILY_PRICE_CHECKED"
            or check.get("price_type") != ("DAILY_LOW" if stop else "DAILY_HIGH")
            or not subject.listing_id
            or not subject.mapping_id
            or not subject.mapping_symbol
            or subject.mapping_symbol != check.get("provider_identity")
            or subject.mapping_valid_from is None
            or check.get("listing_id") != str(subject.listing_id)
            or check.get("mapping_id") != str(subject.mapping_id)
            or subject.listing_currency != binding.currency
            or not check.get("trading_date")
        ):
            return summary("UNCHECKED", "NO_MATCHING_CHECK")
        try:
            retrieved = datetime.fromisoformat(check.get("retrieved_at") or "")
            trading_date = date.fromisoformat(check["trading_date"] or "")
            age = (now.date() - trading_date).days
        except ValueError:
            return summary("UNCHECKED", "INVALID_QUOTE_TIMESTAMP", check)
        if retrieved.tzinfo is None or not subject.mapping_valid_from <= retrieved <= completed:
            return summary("UNCHECKED", "NO_MATCHING_CHECK")
        if not 0 < age <= max_age_days:
            return summary("UNCHECKED", "COMPLETED_DAILY_PRICE_STALE", check)
        expires = datetime.combine(trading_date + timedelta(days=max_age_days), time.max, UTC)
    triggered = transition in (TriggerTransition.ENTERED, TriggerTransition.STAYED_TRIGGERED)
    return summary("TRIGGERED" if triggered else "CHECKED", reason, check, expires)


async def read_rule_summaries(
    session: AsyncSession,
    workspace_id: UUID,
    container: ApplicationContainer,
    runner: PositionMonitoringRunner | None,
    valuations: CycleProductValuations,
) -> dict[UUID, tuple[RuleSummary, ...]]:
    reader = SqlAlchemyMonitoringSubjectReader(
        session, workspace_id=workspace_id, for_rule_evaluation=True
    )
    resolutions = await reader.list_resolutions()
    now = datetime.now(UTC)
    completed = None
    checks = {}
    if runner and runner.running and not runner.last_error:
        completed = runner.last_cycle_completed_at
        checks = {(c.get("position_id"), c.get("rule_key")): c for c in runner.last_rule_checks}
    return {
        subject.trade_id: tuple(
            summarize_rule(
                subject,
                rule,
                checks.get((str(subject.position_id), rule.rule_key)),
                valuation=valuations.snapshot_for_trade(subject.trade_id),
                now=now,
                completed=completed,
                max_age_days=container.settings.position_monitoring.max_completed_price_age_days,
            )
            for rule in subject.rules
        )
        for resolution in resolutions
        if (subject := resolution.subject) is not None
    }
