"""FT-007 public handoff for a purchase of the plan's explicitly bound warrant."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ApplicationError
from app.features.trade_plan.domain.enums import TradePlanStatus
from app.features.trade_plan.service.unit_of_work import (
    SqlAlchemyTradePlanUnitOfWork,
    TradePlanUnitOfWork,
)


@dataclass(frozen=True, slots=True)
class BoundPlanPurchaseContext:
    workspace_id: UUID
    trade_plan_id: UUID
    trade_plan_version_id: UUID
    product_id: UUID
    underlying_id: UUID


class TradePlanPurchaseContextService:
    """Resolve exact identity and approval, never a plan price or plan currency.

    The command shares its session/transaction with FT-009. The plan identity lock
    is the same one used by approval/amendment and is held until purchase commit.
    No evaluation, selection, approval or historical plan is created or changed.
    """

    def __init__(
        self, session: AsyncSession | None = None, *, uow: TradePlanUnitOfWork | None = None
    ) -> None:
        if uow is None:
            if session is None:
                raise ValueError("session or explicit uow is required")
            uow = SqlAlchemyTradePlanUnitOfWork(session)
        self._uow = uow

    async def resolve(
        self, workspace_id: UUID, trade_plan_id: UUID, trade_plan_version_id: UUID
    ) -> BoundPlanPurchaseContext:
        async with self._uow as uow:
            if not await uow.plans.lock(workspace_id, trade_plan_id):
                raise ValueError("trade plan not found")
            plan = await uow.plans.get(workspace_id, trade_plan_id)
            if plan is None:
                raise ValueError("trade plan not found")
            version = await uow.versions.get(trade_plan_id, trade_plan_version_id)
            if version is None:
                raise ValueError("trade plan version not found")
            if plan.warrant_id is None:
                raise ApplicationError(
                    code="TRADE_PLAN_WARRANT_UNRESOLVED",
                    message="Diesem Tradeplan ist kein Optionsschein eindeutig zugeordnet.",
                    status_code=409,
                )
            approval = await uow.approvals.get_for_version(version.id)
            if (
                version.status is not TradePlanStatus.APPROVED
                or approval is None
                or approval.trade_plan_version_id != version.id
                or approval.version != version.version
            ):
                raise ApplicationError(
                    code="TRADE_PLAN_PURCHASE_NOT_APPROVED",
                    message="Für diese Kauferfassung ist eine freigegebene Planversion nötig.",
                    status_code=409,
                )
            return BoundPlanPurchaseContext(
                workspace_id=plan.workspace_id,
                trade_plan_id=plan.id,
                trade_plan_version_id=version.id,
                product_id=plan.warrant_id,
                underlying_id=plan.underlying_id,
            )
