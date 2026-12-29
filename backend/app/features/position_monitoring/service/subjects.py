from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market.persistence.enums import LifecycleStatus
from app.features.market.persistence.models import ListingModel
from app.features.market_data.domain.enums import MappingStatus
from app.features.market_data.persistence.models import ProviderInstrumentMappingModel
from app.features.position_monitoring.domain.models import MonitoringRule, MonitoringRuleType
from app.features.product.domain.models import OptionDirection
from app.features.product.persistence.models import WarrantModel, WarrantTermsVersionModel
from app.features.trade_plan.domain.purchase_time import ApprovalWindow, PurchaseTiming
from app.features.trade_plan.persistence.approval_windows import approval_windows, opening_timezone
from app.features.trade_plan.persistence.models import (
    TradePlanModel,
    TradePlanTargetModel,
    TradePlanVersionModel,
)
from app.features.trade_position.domain.management import TradeManagementStateProjector
from app.features.trade_position.domain.price_binding import PriceBasis, PriceBinding
from app.features.trade_position.persistence.models import PositionModel, TradeModel
from app.features.trade_position.persistence.repositories import (
    SqlAlchemyTradeManagementEventRepository,
)


class SubjectResolutionIssue(StrEnum):
    NO_RULES = "NO_RULES"
    NO_PRIMARY_LISTING = "NO_PRIMARY_LISTING"
    NO_ACTIVE_MAPPING = "NO_ACTIVE_MAPPING"
    PLAN_UNDERLYING_MISMATCH = "PLAN_UNDERLYING_MISMATCH"
    PLAN_WARRANT_MISMATCH = "PLAN_WARRANT_MISMATCH"
    PLAN_VERSION_MISSING = "PLAN_VERSION_MISSING"


@dataclass(frozen=True, slots=True)
class MonitoringSubject:
    workspace_id: UUID
    position_id: UUID
    trade_id: UUID
    listing_id: UUID | None
    mapping_id: UUID | None
    symbol: str
    rules: tuple[MonitoringRule, ...]
    warrant_id: UUID | None = None
    underlying_id: UUID | None = None
    warrant_isin: str | None = None
    listing_currency: str | None = None
    warrant_name: str | None = None
    warrant_wkn: str | None = None
    mapping_symbol: str | None = None
    mapping_valid_from: datetime | None = None


@dataclass(frozen=True, slots=True)
class UnmappedPrimaryListing:
    """Local identity for diagnostics only. It cannot authorize a price request."""

    workspace_id: UUID
    underlying_id: UUID
    listing_id: UUID
    warrant_isin: str | None


@dataclass(frozen=True, slots=True)
class MonitoringSubjectResolution:
    position_id: UUID
    subject: MonitoringSubject | None
    issue: SubjectResolutionIssue | None = None
    unmapped_listing: UnmappedPrimaryListing | None = None


class SqlAlchemyMonitoringSubjectReader:
    """Resolve open positions to current management rules and market-data addresses."""

    def __init__(
        self,
        session: AsyncSession,
        *,
        for_rule_evaluation: bool = False,
        workspace_id: UUID | None = None,
    ) -> None:
        self._session = session
        self._for_rule_evaluation = for_rule_evaluation
        self._workspace_id = workspace_id
        self._management_events = SqlAlchemyTradeManagementEventRepository(session)

    async def list_resolutions(
        self, *, data_health_trade_id: UUID | None = None
    ) -> tuple[MonitoringSubjectResolution, ...]:
        rows = (
            await self._session.execute(
                select(PositionModel, TradeModel, WarrantModel)
                .join(TradeModel, TradeModel.id == PositionModel.trade_id)
                .join(WarrantModel, WarrantModel.id == TradeModel.product_id)
                .where(
                    PositionModel.open_quantity > 0,
                    PositionModel.closed_at.is_(None),
                    TradeModel.cancelled_at.is_(None),
                    *(
                        [
                            TradeModel.id == data_health_trade_id,
                            PositionModel.product_id == TradeModel.product_id,
                            WarrantModel.workspace_id == TradeModel.workspace_id,
                        ]
                        if data_health_trade_id is not None
                        else []
                    ),
                    *(
                        [TradeModel.workspace_id == self._workspace_id]
                        if self._workspace_id is not None
                        else []
                    ),
                )
                .order_by(PositionModel.id)
            )
        ).all()
        resolutions: list[MonitoringSubjectResolution] = []
        for position, trade, warrant in rows:
            if data_health_trade_id is not None:
                resolutions.append(await self._resolve_market_address(position, trade, warrant, ()))
            else:
                resolutions.append(await self._resolve(position, trade, warrant))
        return tuple(resolutions)

    async def _resolve(
        self,
        position: PositionModel,
        trade: TradeModel,
        warrant: WarrantModel,
    ) -> MonitoringSubjectResolution:
        now = datetime.now(UTC)
        events = await self._management_events.list_effective_for_trade(trade.id)
        management = TradeManagementStateProjector.project(
            trade_id=trade.id,
            events=[event for event in events if event.effective_at <= now],
        )
        planned_stop = None
        planned_target = None
        planned_stop_binding = None
        planned_target_binding = None
        plan_timing = None

        if trade.trade_plan_version_id is not None:
            windows = approval_windows()
            plan_row = (
                await self._session.execute(
                    select(
                        TradePlanVersionModel,
                        TradePlanModel,
                        windows.c.approved_at,
                        windows.c.superseded_at,
                        opening_timezone(),
                    )
                    .select_from(TradePlanVersionModel)
                    .join(
                        TradePlanModel,
                        TradePlanModel.id == TradePlanVersionModel.trade_plan_id,
                    )
                    .join(windows, windows.c.id == TradePlanVersionModel.id)
                    .join(PositionModel, PositionModel.id == position.id)
                    .where(
                        PositionModel.trade_id == trade.id,
                        PositionModel.product_id == trade.product_id,
                        TradePlanVersionModel.id == trade.trade_plan_version_id,
                        TradePlanModel.id == trade.trade_plan_id,
                        TradePlanModel.workspace_id == trade.workspace_id,
                    )
                )
            ).first()
            if plan_row is None:
                return MonitoringSubjectResolution(
                    position_id=position.id,
                    subject=None,
                    issue=SubjectResolutionIssue.PLAN_VERSION_MISSING,
                )
            plan_version, plan, approved_at, superseded_at, zone = plan_row
            if plan.underlying_id != warrant.underlying_id:
                return MonitoringSubjectResolution(
                    position_id=position.id,
                    subject=None,
                    issue=SubjectResolutionIssue.PLAN_UNDERLYING_MISMATCH,
                )
            if plan.warrant_id is not None and plan.warrant_id != trade.product_id:
                return MonitoringSubjectResolution(
                    position_id=position.id,
                    subject=None,
                    issue=SubjectResolutionIssue.PLAN_WARRANT_MISMATCH,
                )
            # FT-010 reprojects the opening from effective BUYs after every
            # correction. The recorded trade origin survives a timing conflict.
            plan_timing = ApprovalWindow(
                plan_version.status,
                plan_version.created_at,
                approved_at,
                superseded_at,
                plan_version.entry_valid_until,
            ).assess(position.opened_at, position.opened_on, zone)
            planned_stop = plan_version.stop_price
            planned_stop_binding = PriceBinding.from_dict(plan_version.stop_price_binding)
            target_row = await self._session.scalar(
                select(TradePlanTargetModel).where(
                    TradePlanTargetModel.trade_plan_version_id == plan_version.id,
                    TradePlanTargetModel.sequence == 1,
                )
            )

            if target_row is not None:
                planned_target = target_row.price
                planned_target_binding = PriceBinding.from_dict(target_row.price_binding)

        rules: list[MonitoringRule] = []
        stop = management.stop_price if management.stop_price is not None else planned_stop
        target = management.target_price if management.target_price is not None else planned_target
        # An override owns both the number and its binding, even if the
        # latter is absent. Never borrow the binding of an earlier plan.
        stop_binding = (
            management.stop_price_binding
            if management.stop_price is not None
            else planned_stop_binding
        )
        target_binding = (
            management.target_price_binding
            if management.target_price is not None
            else planned_target_binding
        )
        directions: set[OptionDirection] = set()
        if any(b and b.basis is PriceBasis.UNDERLYING for b in (stop_binding, target_binding)):
            directions = set(
                await self._session.scalars(
                    select(WarrantTermsVersionModel.option_direction).where(
                        WarrantTermsVersionModel.warrant_id == trade.product_id,
                        WarrantTermsVersionModel.effective_from <= now,
                    )
                )
            )
        # The existing daily low/high contract supports rising underlyings
        # only. Neither historical conflicts nor a PUT authorize this comparison.
        for key, kind, value, binding, original, event_id in (
            (
                "CURRENT_STOP",
                MonitoringRuleType.STOP_REACHED,
                stop,
                stop_binding,
                planned_stop_binding,
                management.stop_event_id,
            ),
            (
                "CURRENT_TARGET",
                MonitoringRuleType.TARGET_REACHED,
                target,
                target_binding,
                planned_target_binding,
                management.target_event_id,
            ),
        ):
            if value is None:
                continue
            issue = direction = None
            if binding is not None and binding.basis is PriceBasis.UNDERLYING:
                direction = (
                    next(iter(directions)).value
                    if len(directions) == 1
                    else "CONFLICT" if directions else "UNKNOWN"
                )
                if directions != {OptionDirection.CALL}:
                    issue = (
                        "MANAGEMENT_UNDERLYING_RULE_DIRECTION_UNSUPPORTED"
                        if event_id is not None
                        else "PLAN_UNDERLYING_RULE_DIRECTION_UNSUPPORTED"
                    )
            if (
                event_id is None
                and plan_timing is not None
                and plan_timing is not PurchaseTiming.VALID_AT_EXECUTION
            ):
                issue = f"PLAN_PURCHASE_{plan_timing.value}"
            rules.append(
                MonitoringRule(
                    key,
                    kind,
                    value,
                    binding,
                    issue,
                    plan_version_id=trade.trade_plan_version_id,
                    management_event_id=event_id,
                    plan_binding=original,
                    plan_purchase_timing=plan_timing,
                    underlying_direction=direction,
                )
            )
        if not rules:
            return MonitoringSubjectResolution(
                position_id=position.id,
                subject=None,
                issue=SubjectResolutionIssue.NO_RULES,
            )

        return await self._resolve_market_address(position, trade, warrant, tuple(rules))

    async def _resolve_market_address(
        self,
        position: PositionModel,
        trade: TradeModel,
        warrant: WarrantModel,
        rules: tuple[MonitoringRule, ...],
    ) -> MonitoringSubjectResolution:
        """Resolve held instrument data without treating rules or plan lineage as market data."""
        listing = await self._session.scalar(
            select(ListingModel).where(
                ListingModel.workspace_id == trade.workspace_id,
                ListingModel.underlying_id == warrant.underlying_id,
                ListingModel.is_primary.is_(True),
                ListingModel.lifecycle_status == LifecycleStatus.ACTIVE,
            )
        )
        if listing is None and not self._for_rule_evaluation:
            return MonitoringSubjectResolution(
                position_id=position.id,
                subject=None,
                issue=SubjectResolutionIssue.NO_PRIMARY_LISTING,
            )
        mapping = await self._session.scalar(
            select(ProviderInstrumentMappingModel).where(
                ProviderInstrumentMappingModel.workspace_id == trade.workspace_id,
                ProviderInstrumentMappingModel.listing_id == (listing.id if listing else None),
                ProviderInstrumentMappingModel.status == MappingStatus.ACTIVE,
            )
        )
        if mapping is None and not self._for_rule_evaluation:
            assert listing is not None
            return MonitoringSubjectResolution(
                position_id=position.id,
                subject=None,
                issue=SubjectResolutionIssue.NO_ACTIVE_MAPPING,
                unmapped_listing=UnmappedPrimaryListing(
                    trade.workspace_id, warrant.underlying_id, listing.id, warrant.isin
                ),
            )
        return MonitoringSubjectResolution(
            position_id=position.id,
            subject=MonitoringSubject(
                workspace_id=trade.workspace_id,
                position_id=position.id,
                trade_id=trade.id,
                listing_id=listing.id if listing else None,
                mapping_id=mapping.id if mapping else None,
                mapping_symbol=mapping.provider_symbol if mapping and rules else None,
                mapping_valid_from=(
                    max(mapping.updated_at, mapping.validated_at)
                    if mapping and rules and mapping.validated_at and mapping.updated_at
                    else None
                ),
                symbol=listing.ticker if listing else (warrant.isin or str(warrant.id)),
                warrant_id=warrant.id,
                underlying_id=warrant.underlying_id,
                warrant_isin=warrant.isin,
                warrant_name=warrant.display_name,
                warrant_wkn=warrant.wkn,
                listing_currency=listing.currency_code if listing else None,
                rules=rules,
            ),
        )
