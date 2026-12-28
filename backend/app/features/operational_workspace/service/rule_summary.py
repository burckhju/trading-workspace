"""Match a completed monitoring cycle to today's rules without evaluating or fetching."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.di import ApplicationContainer
from app.features.position_monitoring.domain.models import MonitoringRule, MonitoringRuleType
from app.features.position_monitoring.domain.transitions import TriggerTransition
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


def summarize_rule(
    subject: MonitoringSubject,
    rule: MonitoringRule,
    check: dict[str, str | None] | None,
    *,
    now: datetime,
    completed: datetime | None,
    max_age_days: int,
) -> RuleSummary:
    stop = rule.rule_type is MonitoringRuleType.STOP_REACHED
    binding = rule.price_binding

    def summary(
        status: Literal["CHECKED", "TRIGGERED", "UNCONFIRMED", "UNCHECKED"],
        reason: str,
        evidence: dict[str, str | None] | None = None,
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
            or check.get("provider") == "SPARCERO"
            or check.get("warning")
            or not check.get("observed_at")
            or not check.get("bid_valid_until")
        ):
            return summary("UNCHECKED", "WARRANT_RULE_BID_REQUIRED", check)
        expires = datetime.fromisoformat(check["bid_valid_until"] or "")
        if expires < now:
            return summary("UNCHECKED", "WARRANT_QUOTE_STALE", check)
    else:
        if (
            reason != "COMPLETED_UNDERLYING_DAILY_PRICE_CHECKED"
            or check.get("price_type") != ("DAILY_LOW" if stop else "DAILY_HIGH")
            or not subject.listing_id
            or not subject.mapping_id
            or check.get("listing_id") != str(subject.listing_id)
            or check.get("mapping_id") != str(subject.mapping_id)
            or subject.listing_currency != binding.currency
            or not check.get("trading_date")
        ):
            return summary("UNCHECKED", "NO_MATCHING_CHECK")
        age = (now.date() - date.fromisoformat(check["trading_date"] or "")).days
        if not 0 < age <= max_age_days:
            return summary("UNCHECKED", "COMPLETED_DAILY_PRICE_STALE", check)
    triggered = transition in (TriggerTransition.ENTERED, TriggerTransition.STAYED_TRIGGERED)
    return summary("TRIGGERED" if triggered else "CHECKED", reason, check)


async def read_rule_summaries(
    session: AsyncSession,
    workspace_id: UUID,
    container: ApplicationContainer,
    runner: PositionMonitoringRunner | None,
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
                now=now,
                completed=completed,
                max_age_days=container.settings.position_monitoring.max_completed_price_age_days,
            )
            for rule in subject.rules
        )
        for resolution in resolutions
        if (subject := resolution.subject) is not None
    }
