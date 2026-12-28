"""Read the time window of the bound FT-007 version without changing the trade."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.features.performance.domain.periods import day_interval
from app.features.trade_plan.domain.enums import TradePlanStatus
from app.features.trade_plan.domain.models import TradePlanVersion
from app.features.trade_plan.persistence.repositories import (
    SqlAlchemyTradePlanApprovalRepository,
    SqlAlchemyTradePlanEventRepository,
)
from app.features.trade_position.domain.enums import ExecutionSide
from app.features.trade_position.persistence.repositories import SqlAlchemyExecutionRecordRepository


async def plan_time_gap(
    session: AsyncSession, trade_id: UUID, version: TradePlanVersion
) -> str | None:
    """The first effective purchase must fit the approval interval, even if date-only."""
    records = await SqlAlchemyExecutionRecordRepository(session).list_effective_for_trade(trade_id)
    buys = [record for record in records if record.side is ExecutionSide.BUY]
    if not buys:
        return "PLAN_TIME_UNRESOLVED"
    first = min(buys, key=lambda record: record.executed_at)
    start = first.executed_at
    end: datetime | None = None
    if first.executed_on is not None and first.execution_timezone is not None:
        try:
            start, end = day_interval(
                first.executed_on, first.executed_on, first.execution_timezone
            )
        except ValueError:
            return "PLAN_TIME_UNRESOLVED"
    if version.created_at > start:
        return (
            "PLAN_RECORDED_AFTER_ENTRY"
            if end is None or version.created_at >= end
            else "PLAN_TIME_UNRESOLVED"
        )

    approval = await SqlAlchemyTradePlanApprovalRepository(session).get_for_version(version.id)
    if (
        approval is None
        or approval.trade_plan_id != version.trade_plan_id
        or approval.version != version.version
        or approval.trade_plan_version_id != version.id
        or not version.created_at <= approval.approved_at <= start
    ):
        return "PLAN_TIME_UNRESOLVED"
    if version.status is TradePlanStatus.APPROVED:
        return None
    if version.status is TradePlanStatus.SUPERSEDED:
        events = await SqlAlchemyTradePlanEventRepository(session).list_for_version(version.id)
        changes = [
            event.occurred_at
            for event in events
            if event.trade_plan_id == version.trade_plan_id
            and event.event_type == "TRADE_PLAN_SUPERSEDED"
        ]
        if len(changes) == 1 and (changes[0] >= end if end is not None else changes[0] > start):
            return None
    return "PLAN_TIME_UNRESOLVED"
