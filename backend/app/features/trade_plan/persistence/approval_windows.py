"""Read the exact immutable approval and one effective supersession, never latest."""

from sqlalchemy import and_, func, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql.selectable import ScalarSelect, Subquery

from app.features.trade_plan.persistence.models import (
    TradePlanApprovalModel,
    TradePlanEventModel,
    TradePlanModel,
    TradePlanVersionModel,
)
from app.features.trade_position.persistence.models import ExecutionRecordModel, PositionModel


def opening_timezone() -> ScalarSelect[str | None]:
    """Unique timezone of the effective opening BUY, never inferred from the workspace."""
    buy = ExecutionRecordModel
    successor = aliased(ExecutionRecordModel)
    replaced = (
        select(successor.id)
        .where(successor.supersedes_execution_id == buy.id)
        .correlate(buy)
        .exists()
    )
    return (
        select(func.min(buy.execution_timezone))
        .where(
            buy.trade_id == PositionModel.trade_id,
            buy.product_id == PositionModel.product_id,
            buy.side == "BUY",
            buy.executed_on == PositionModel.opened_on,
            buy.executed_at == PositionModel.opened_at,
            ~replaced,
        )
        .having(func.count(buy.execution_timezone.distinct()) == 1)
        .correlate(PositionModel)
        .scalar_subquery()
    )


def approval_windows() -> Subquery:
    version = TradePlanVersionModel
    approval = TradePlanApprovalModel
    event = TradePlanEventModel
    # The approval command writes the SUPERSEDED event on the *old* version
    # atomically with the new approval. A later draft has no such effect.
    end = (
        select(func.min(event.occurred_at))
        .where(
            event.trade_plan_id == version.trade_plan_id,
            event.trade_plan_version_id == version.id,
            event.event_type == "TRADE_PLAN_SUPERSEDED",
            event.from_status == "APPROVED",
            event.to_status == "SUPERSEDED",
        )
        .having(func.count(event.id) == 1)
        .correlate(version)
        .scalar_subquery()
    )
    return (
        select(
            TradePlanModel.workspace_id,
            version.id,
            version.trade_plan_id,
            version.version,
            version.status,
            version.created_at,
            approval.approved_at,
            end.label("superseded_at"),
            version.entry_valid_until,
        )
        .select_from(version)
        .join(TradePlanModel, TradePlanModel.id == version.trade_plan_id)
        .outerjoin(
            approval,
            and_(
                approval.trade_plan_id == version.trade_plan_id,
                approval.trade_plan_version_id == version.id,
                approval.version == version.version,
            ),
        )
        .subquery()
    )
