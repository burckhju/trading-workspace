"""FT-007 public handoff for a purchase of the plan's explicitly bound warrant."""

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ApplicationError
from app.features.trade_plan.domain.enums import TradePlanStatus
from app.features.trade_plan.domain.purchase_time import ApprovalWindow, PurchaseTiming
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
        self,
        workspace_id: UUID,
        trade_plan_id: UUID,
        trade_plan_version_id: UUID,
        *,
        executed_at: datetime | None = None,
        executed_on: date | None = None,
        execution_timezone: str | None = None,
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
                approval is None
                or approval.trade_plan_id != plan.id
                or approval.trade_plan_version_id != version.id
                or approval.version != version.version
            ):
                raise ApplicationError(
                    code="TRADE_PLAN_PURCHASE_NOT_APPROVED",
                    message="Für diese Kauferfassung ist eine freigegebene Planversion nötig.",
                    status_code=409,
                )
            if version.status is not TradePlanStatus.APPROVED:
                # A delayed receipt may name the exact version since replaced.
                # Never substitute the currently approved version.
                timing = PurchaseTiming.APPROVAL_MISSING
                if version.status is TradePlanStatus.SUPERSEDED and executed_at is not None:
                    ends = [
                        event.occurred_at
                        for event in await uow.events.list_for_version(version.id)
                        if event.trade_plan_id == plan.id
                        and event.trade_plan_version_id == version.id
                        and event.event_type == "TRADE_PLAN_SUPERSEDED"
                        and event.from_status == "APPROVED"
                        and event.to_status == "SUPERSEDED"
                    ]
                    timing = ApprovalWindow(
                        version.status,
                        version.created_at,
                        approval.approved_at,
                        ends[0] if len(ends) == 1 else None,
                        version.entry.valid_until,
                    ).assess(executed_at, executed_on, execution_timezone)
                if timing is not PurchaseTiming.VALID_AT_EXECUTION:
                    raise ApplicationError(
                        code="TRADE_PLAN_PURCHASE_NOT_APPROVED",
                        message=(
                            "Die Freigabe dieser Version ist für den Kauf nicht belegt. "
                            "Ein tatsächlicher Kauf kann ohne Planbezug erfasst werden."
                        ),
                        status_code=409,
                    )
            return BoundPlanPurchaseContext(
                workspace_id=plan.workspace_id,
                trade_plan_id=plan.id,
                trade_plan_version_id=version.id,
                product_id=plan.warrant_id,
                underlying_id=plan.underlying_id,
            )
