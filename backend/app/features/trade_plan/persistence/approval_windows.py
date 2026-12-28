"""Read the exact immutable approval and one effective supersession, never latest."""

from sqlalchemy import and_, func, select
from sqlalchemy.sql.selectable import Subquery

from app.features.trade_plan.persistence.models import (
    TradePlanApprovalModel,
    TradePlanEventModel,
    TradePlanModel,
    TradePlanVersionModel,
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
