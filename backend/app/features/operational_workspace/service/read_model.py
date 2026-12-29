"""Server-side operational action projection over existing owner features."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import ClassVar
from uuid import UUID

from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.sql.selectable import Exists

from app.features.alert.domain.models import AlertStatus, AlertType
from app.features.alert.persistence.models import AlertModel
from app.features.candidate.domain.enums import CandidateStatus
from app.features.candidate.persistence.models import CandidateModel
from app.features.candidate.service.runtime_readiness import (
    RuntimeAwareCandidateLiveWorkflowService,
)
from app.features.notification.domain.models import NotificationStatus
from app.features.notification.persistence.models import (
    NotificationDeliveryAttemptModel,
    NotificationModel,
)
from app.features.notification.service.hebeltrader_lifecycle import (
    POSITION_GUARDED_ALERT_TYPES,
    POSITION_SUPPRESSION_CODES,
    PRICE_RULE_ALERT_TYPES,
)
from app.features.post_trade.persistence.models import (
    ExitReviewModel,
    ExitReviewVersionModel,
    PostTradeObservationModel,
)
from app.features.product.persistence.models import WarrantModel
from app.features.product.service.application import WarrantService
from app.features.product_selection.domain.enums import EligibilityStatus
from app.features.product_selection.persistence.models import (
    ProductEvaluationModel,
    ProductSelectionModel,
    ProductSelectionRunModel,
)
from app.features.product_selection.persistence.repositories import bound_run_warrants
from app.features.trade_plan.domain.enums import TradePlanStatus
from app.features.trade_plan.persistence.models import TradePlanModel, TradePlanVersionModel
from app.features.trade_plan.service.execution_overview import has_current_buy
from app.features.trade_position.persistence.models import PositionModel, TradeModel


def _bought_from_plan(
    workspace_id: UUID,
    plan: InstrumentedAttribute[UUID],
    version: InstrumentedAttribute[UUID],
    product: InstrumentedAttribute[UUID],
) -> Exists:
    """Direct plan purchases have no selection ID. Require the exact plan and a real BUY."""
    return (
        select(TradeModel.id)
        .join(PositionModel, PositionModel.trade_id == TradeModel.id)
        .where(
            TradeModel.workspace_id == workspace_id,
            TradeModel.origin == "WORKSPACE_PLAN",
            TradeModel.trade_plan_id == plan,
            TradeModel.trade_plan_version_id == version,
            TradeModel.product_id == product,
            PositionModel.product_id == TradeModel.product_id,
            TradeModel.cancelled_at.is_(None),
            has_current_buy(),
        )
        .exists()
    )


@dataclass(frozen=True, slots=True)
class ActionIssue:
    """Separate the affected check from its technical evidence."""

    kind: str
    reason: str | None


def _review_issues(alert: AlertModel) -> tuple[ActionIssue, ...]:
    if alert.alert_type != AlertType.POSITION_DATA_UNAVAILABLE.value:
        return ()
    context = alert.price_context or {}
    kind = {
        "DOCUMENTED_PRODUCT_DEADLINE_REVIEW_V1": "DEADLINE_DATA",
        "INDICATIVE_ENTRY_V1": "ENTRY_DATA",
        "INDICATIVE_ENTRY_V2": "ENTRY_DATA",
    }.get(context.get("scope") or "", "POSITION_DATA")
    return (ActionIssue(kind, context.get("data_problem_reasons")),)


@dataclass(frozen=True, slots=True)
class OperationalAction:
    id: str
    source_feature: str
    action_type: str
    priority: str
    state: str
    title: str
    detail: str
    resource_type: str
    resource_id: UUID
    next_action: str
    target: str
    occurred_at: datetime | None
    product_id: UUID | None = None
    product_name: str | None = None
    product_isin: str | None = None
    product_wkn: str | None = None
    trade_id: UUID | None = None
    alert_type: str | None = None
    issues: tuple[ActionIssue, ...] = ()


class OperationalWorkspaceReadModel:
    """Project current feature state into deterministic, ephemeral user actions."""

    _PRIORITY_ORDER: ClassVar[dict[str, int]] = {"ACTION": 0, "REVIEW": 1, "BLOCKED": 2}
    _ACTIVE_CANDIDATE_STATUSES = (
        CandidateStatus.IDENTIFIED.value,
        CandidateStatus.UNDER_REVIEW.value,
        CandidateStatus.WATCHING.value,
    )

    def __init__(
        self,
        session: AsyncSession,
        candidate_workflow: RuntimeAwareCandidateLiveWorkflowService | None = None,
    ) -> None:
        self._session = session
        self._candidate_workflow = candidate_workflow or RuntimeAwareCandidateLiveWorkflowService(
            session
        )

    async def list_actions(self, *, workspace_id: UUID) -> tuple[OperationalAction, ...]:
        actions = [
            *(await self._candidate_actions(workspace_id)),
            *(await self._alert_actions(workspace_id)),
            *(await self._notification_failure_actions(workspace_id)),
            *(await self._trade_plan_review_actions(workspace_id)),
            *(await self._product_selection_start_actions(workspace_id)),
            *(await self._product_selection_choice_actions(workspace_id)),
            *(await self._initial_purchase_actions(workspace_id)),
            *(await self._open_position_actions(workspace_id)),
            *(await self._post_trade_actions(workspace_id)),
        ]
        actions = await self._with_product_names(actions, workspace_id=workspace_id)
        return tuple(sorted(actions, key=self._sort_key))

    async def _with_product_names(
        self, actions: list[OperationalAction], *, workspace_id: UUID
    ) -> list[OperationalAction]:
        product_ids = {action.product_id for action in actions if action.product_id is not None}
        if not product_ids:
            return actions
        identities = await WarrantService(self._session).read_identities(
            workspace_id=workspace_id, warrant_ids=product_ids
        )
        return [
            (
                replace(
                    action,
                    product_name=identity.display_name,
                    product_isin=identity.isin,
                    product_wkn=identity.wkn,
                )
                if action.product_id is not None
                and (identity := identities.get(action.product_id)) is not None
                else action
            )
            for action in actions
        ]

    async def _candidate_actions(self, workspace_id: UUID) -> list[OperationalAction]:
        candidates = (
            await self._session.scalars(
                select(CandidateModel)
                .where(
                    CandidateModel.workspace_id == workspace_id,
                    CandidateModel.status.in_(self._ACTIVE_CANDIDATE_STATUSES),
                )
                .order_by(CandidateModel.created_at, CandidateModel.id)
            )
        ).all()

        actions: list[OperationalAction] = []
        for candidate in candidates:
            workflow = await self._candidate_workflow.inspect(
                workspace_id=workspace_id,
                candidate_id=candidate.id,
            )
            if workflow.can_evaluate:
                actions.append(
                    OperationalAction(
                        id=f"candidate:{candidate.id}:evaluation-ready",
                        source_feature="FT-005/FT-020 Candidate",
                        action_type="CANDIDATE_EVALUATION",
                        priority="ACTION",
                        state="ACTIONABLE",
                        title="Kandidat bewerten",
                        detail=(
                            "Alle Voraussetzungen sind erfüllt; die nächste "
                            "Candidate-Evaluation kann gestartet werden."
                        ),
                        resource_type="candidate",
                        resource_id=candidate.id,
                        next_action="Candidate-Evaluation starten",
                        target="/candidates",
                        occurred_at=candidate.created_at,
                    )
                )
                continue

            blocked = next((step for step in workflow.steps if step.status == "BLOCKED"), None)
            if blocked is None:
                continue
            actions.append(
                OperationalAction(
                    id=f"candidate:{candidate.id}:evaluation-blocked:{blocked.code}",
                    source_feature="FT-005/FT-020 Candidate",
                    action_type="CANDIDATE_READINESS",
                    priority="BLOCKED",
                    state="BLOCKED",
                    title="Kandidat vorbereiten",
                    detail=blocked.detail,
                    resource_type="candidate",
                    resource_id=candidate.id,
                    next_action=workflow.next_action or blocked.action or "Voraussetzungen prüfen",
                    target="/candidates",
                    occurred_at=candidate.created_at,
                )
            )
        return actions

    async def _alert_actions(self, workspace_id: UUID) -> list[OperationalAction]:
        alerts = (
            await self._session.execute(
                select(AlertModel, TradeModel.product_id)
                .join(TradeModel, TradeModel.id == AlertModel.trade_id)
                .join(
                    PositionModel,
                    (PositionModel.id == AlertModel.position_id)
                    & (PositionModel.trade_id == TradeModel.id),
                )
                .where(
                    TradeModel.workspace_id == workspace_id,
                    TradeModel.cancelled_at.is_(None),
                    PositionModel.open_quantity > 0,
                    PositionModel.closed_at.is_(None),
                    AlertModel.status == AlertStatus.OPEN.value,
                )
                .order_by(AlertModel.detected_at, AlertModel.id)
            )
        ).all()

        return [
            OperationalAction(
                id=f"alert:{alert.id}:open",
                source_feature="Position Monitoring / Alerting",
                action_type="POSITION_ALERT",
                priority="ACTION",
                state="ACTIONABLE",
                title={
                    AlertType.STOP_REACHED.value: "Stop erreicht",
                    AlertType.TARGET_REACHED.value: "Target erreicht",
                    AlertType.INDICATIVE_ENTRY_LOSS.value: "Preisindikation unter Einstand",
                    AlertType.POSITION_REVIEW_DUE.value: (
                        "Positionsprüfung nach 20 Sitzungen fällig"
                    ),
                    AlertType.POSITION_DATA_UNAVAILABLE.value: "Daten für Positionsprüfung fehlen",
                    AlertType.PRODUCT_DEADLINE_REVIEW.value: "Dokumentierte Produktfrist prüfen",
                    AlertType.RISK_TREND_CHANGED.value: "Trendverschlechterung",
                    AlertType.RISK_VOLATILITY_HIGH.value: "Erhöhte realisierte Volatilität",
                    AlertType.HEBELTRADER_B04_LOSS.value: (
                        "Hebeltrader · Verlust nach 20 Basiswertsitzungen"
                    ),
                }.get(alert.alert_type, "Positionshinweis prüfen"),
                detail=alert.reason,
                resource_type="alert",
                resource_id=alert.id,
                next_action="Trade-Management prüfen",
                target=f"/trade-management?trade_id={alert.trade_id}",
                occurred_at=alert.detected_at,
                product_id=product_id,
                trade_id=alert.trade_id,
                alert_type=alert.alert_type,
                issues=_review_issues(alert),
            )
            for alert, product_id in alerts
        ]

    async def _notification_failure_actions(self, workspace_id: UUID) -> list[OperationalAction]:
        # A failed delivery stays in history, even when its alert or position is closed.
        current = and_(
            AlertModel.status == AlertStatus.OPEN.value,
            exists().where(
                PositionModel.id == AlertModel.position_id,
                PositionModel.trade_id == TradeModel.id,
                PositionModel.open_quantity > 0,
                PositionModel.closed_at.is_(None),
            ),
        )
        rows = (
            await self._session.execute(
                select(
                    NotificationModel.id,
                    NotificationModel.channel,
                    NotificationModel.created_at,
                    AlertModel.trade_id,
                    TradeModel.product_id,
                    current.label("current_alert"),
                )
                .join(AlertModel, AlertModel.id == NotificationModel.alert_id)
                .join(TradeModel, TradeModel.id == AlertModel.trade_id)
                .where(
                    TradeModel.workspace_id == workspace_id,
                    TradeModel.cancelled_at.is_(None),
                    NotificationModel.status == NotificationStatus.FAILED.value,
                    or_(
                        AlertModel.alert_type.not_in(POSITION_GUARDED_ALERT_TYPES),
                        # Genuine price delivery failures remain in history after closure.
                        and_(
                            AlertModel.alert_type.in_(PRICE_RULE_ALERT_TYPES),
                            ~exists().where(
                                NotificationDeliveryAttemptModel.notification_id
                                == NotificationModel.id,
                                NotificationDeliveryAttemptModel.error_code.in_(
                                    POSITION_SUPPRESSION_CODES
                                ),
                                NotificationDeliveryAttemptModel.retryable.is_(False),
                            ),
                        ),
                        and_(
                            current,
                            ~exists().where(
                                NotificationDeliveryAttemptModel.notification_id
                                == NotificationModel.id,
                                NotificationDeliveryAttemptModel.error_code.in_(
                                    POSITION_SUPPRESSION_CODES
                                ),
                                NotificationDeliveryAttemptModel.retryable.is_(False),
                            ),
                        ),
                    ),
                )
                .order_by(NotificationModel.created_at, NotificationModel.id)
            )
        ).all()

        return [
            OperationalAction(
                id=f"notification:{notification_id}:failed",
                source_feature="Notification Delivery",
                action_type="NOTIFICATION_DELIVERY_FAILURE",
                priority="ACTION",
                state="ACTIONABLE",
                title="Benachrichtigung fehlgeschlagen",
                detail=(
                    f"Die {channel}-Benachrichtigung zu einem Positions-Alert ist terminal "
                    "fehlgeschlagen."
                ),
                resource_type="notification",
                resource_id=notification_id,
                next_action="Trade-Management prüfen",
                target=f"/trade-management?trade_id={trade_id}",
                occurred_at=created_at,
                product_id=product_id,
                trade_id=trade_id,
                issues=(
                    () if is_current else (ActionIssue("DELIVERY_HISTORY", "ALERT_NOT_CURRENT"),)
                ),
            )
            for notification_id, channel, created_at, trade_id, product_id, is_current in rows
        ]

    async def _trade_plan_review_actions(self, workspace_id: UUID) -> list[OperationalAction]:
        latest_versions = (
            select(
                TradePlanVersionModel.trade_plan_id.label("trade_plan_id"),
                func.max(TradePlanVersionModel.version).label("version"),
            )
            .group_by(TradePlanVersionModel.trade_plan_id)
            .subquery()
        )
        rows = (
            await self._session.execute(
                select(
                    TradePlanModel.id,
                    TradePlanVersionModel.id,
                    TradePlanVersionModel.version,
                    TradePlanVersionModel.created_at,
                )
                .join(latest_versions, latest_versions.c.trade_plan_id == TradePlanModel.id)
                .join(
                    TradePlanVersionModel,
                    (TradePlanVersionModel.trade_plan_id == TradePlanModel.id)
                    & (TradePlanVersionModel.version == latest_versions.c.version),
                )
                .where(
                    TradePlanModel.workspace_id == workspace_id,
                    TradePlanVersionModel.status == TradePlanStatus.READY_FOR_REVIEW.value,
                )
                .order_by(TradePlanVersionModel.created_at, TradePlanModel.id)
            )
        ).all()

        return [
            OperationalAction(
                id=f"trade-plan:{trade_plan_id}:version:{version}:review",
                source_feature="FT-007 TradePlan",
                action_type="TRADE_PLAN_REVIEW",
                priority="REVIEW",
                state="ACTIONABLE",
                title="TradePlan freigeben",
                detail=(
                    f"TradePlan-Version {version} ist zur expliziten Prüfung und Freigabe bereit."
                ),
                resource_type="trade_plan",
                resource_id=trade_plan_id,
                next_action="TradePlan prüfen und explizit freigeben",
                target=f"/trade-plans?trade_plan_id={trade_plan_id}",
                occurred_at=created_at,
            )
            for trade_plan_id, _version_id, version, created_at in rows
        ]

    async def _product_selection_start_actions(self, workspace_id: UUID) -> list[OperationalAction]:
        latest_versions = (
            select(
                TradePlanVersionModel.trade_plan_id.label("trade_plan_id"),
                func.max(TradePlanVersionModel.version).label("version"),
            )
            .group_by(TradePlanVersionModel.trade_plan_id)
            .subquery()
        )
        rows = (
            await self._session.execute(
                select(
                    TradePlanModel.id,
                    TradePlanVersionModel.id,
                    TradePlanVersionModel.version,
                    TradePlanVersionModel.created_at,
                    WarrantModel.id,
                )
                .join(latest_versions, latest_versions.c.trade_plan_id == TradePlanModel.id)
                .join(
                    TradePlanVersionModel,
                    (TradePlanVersionModel.trade_plan_id == TradePlanModel.id)
                    & (TradePlanVersionModel.version == latest_versions.c.version),
                )
                .join(
                    WarrantModel,
                    (WarrantModel.id == TradePlanModel.warrant_id)
                    & (WarrantModel.workspace_id == TradePlanModel.workspace_id)
                    & (WarrantModel.underlying_id == TradePlanModel.underlying_id),
                )
                .outerjoin(
                    ProductSelectionRunModel,
                    ProductSelectionRunModel.trade_plan_version_id == TradePlanVersionModel.id,
                )
                .where(
                    TradePlanModel.workspace_id == workspace_id,
                    TradePlanVersionModel.status == TradePlanStatus.APPROVED.value,
                    ProductSelectionRunModel.id.is_(None),
                    ~_bought_from_plan(
                        workspace_id, TradePlanModel.id, TradePlanVersionModel.id, WarrantModel.id
                    ),
                )
                .order_by(TradePlanVersionModel.created_at, TradePlanModel.id)
            )
        ).all()

        return [
            OperationalAction(
                id=f"trade-plan:{trade_plan_id}:version:{version}:product-selection-start",
                source_feature="FT-007/FT-008 TradePlan → Product Selection",
                action_type="PRODUCT_SELECTION_START",
                priority="ACTION",
                state="ACTIONABLE",
                title="Kauf aus Tradeplan erfassen",
                detail=(
                    f"Planversion {version} ist freigegeben. Wenn du bereits gekauft hast, "
                    "erfasse die tatsächliche Ausführung für den hinterlegten Optionsschein."
                ),
                resource_type="trade_plan",
                resource_id=trade_plan_id,
                product_id=product_id,
                next_action="Kauferfassung öffnen",
                target=(
                    f"/product-selection?trade_plan_id={trade_plan_id}"
                    f"&trade_plan_version_id={version_id}#purchase"
                ),
                occurred_at=created_at,
            )
            for trade_plan_id, version_id, version, created_at, product_id in rows
        ]

    async def _product_selection_choice_actions(
        self, workspace_id: UUID
    ) -> list[OperationalAction]:
        bindings = bound_run_warrants(workspace_id)
        rows = (
            await self._session.execute(
                select(ProductSelectionRunModel.id, ProductSelectionRunModel.evaluated_at)
                .join(
                    ProductEvaluationModel,
                    ProductEvaluationModel.run_id == ProductSelectionRunModel.id,
                )
                .join(
                    bindings,
                    (bindings.c.run_id == ProductSelectionRunModel.id)
                    & (bindings.c.warrant_id == ProductEvaluationModel.warrant_id),
                )
                .outerjoin(
                    ProductSelectionModel,
                    ProductSelectionModel.run_id == ProductSelectionRunModel.id,
                )
                .where(
                    ProductSelectionRunModel.workspace_id == workspace_id,
                    # FT-008 already permits NOT_EVALUABLE with explicit rationale.
                    # Navigation must expose that path, not grant eligibility itself.
                    ProductEvaluationModel.eligibility_status.in_(
                        (EligibilityStatus.ELIGIBLE.value, EligibilityStatus.NOT_EVALUABLE.value)
                    ),
                    ProductSelectionModel.id.is_(None),
                    ~_bought_from_plan(
                        workspace_id,
                        ProductSelectionRunModel.trade_plan_id,
                        ProductSelectionRunModel.trade_plan_version_id,
                        ProductEvaluationModel.warrant_id,
                    ),
                )
                .distinct()
                .order_by(ProductSelectionRunModel.evaluated_at, ProductSelectionRunModel.id)
            )
        ).all()

        return [
            OperationalAction(
                id=f"product-selection-run:{run_id}:choose-product",
                source_feature="FT-008 Product Selection",
                action_type="PRODUCT_SELECTION_CHOICE",
                priority="ACTION",
                state="ACTIONABLE",
                title="Produkt auswählen",
                detail=(
                    "Die Produktauswahl steht noch aus. Unvollständig bewertete Produkte "
                    "erfordern eine ausdrückliche Begründung und Bestätigung. "
                    "Damit wird noch kein Kauf erfasst."
                ),
                resource_type="product_selection_run",
                resource_id=run_id,
                next_action="Produkt explizit auswählen",
                target=f"/product-selection?run_id={run_id}",
                occurred_at=evaluated_at,
            )
            for run_id, evaluated_at in rows
        ]

    async def _initial_purchase_actions(self, workspace_id: UUID) -> list[OperationalAction]:
        bindings = bound_run_warrants(workspace_id)
        ranked_selections = (
            select(
                ProductSelectionModel.id.label("selection_id"),
                ProductSelectionModel.run_id.label("run_id"),
                ProductSelectionModel.selected_at.label("selected_at"),
                ProductEvaluationModel.warrant_id.label("product_id"),
                func.row_number()
                .over(
                    partition_by=ProductSelectionRunModel.trade_plan_version_id,
                    order_by=(
                        ProductSelectionModel.selected_at.desc(),
                        ProductSelectionModel.id.desc(),
                    ),
                )
                .label("selection_rank"),
            )
            .join(
                ProductSelectionRunModel,
                ProductSelectionRunModel.id == ProductSelectionModel.run_id,
            )
            .outerjoin(
                ProductEvaluationModel,
                (ProductEvaluationModel.id == ProductSelectionModel.product_evaluation_id)
                & (ProductEvaluationModel.run_id == ProductSelectionModel.run_id),
            )
            .where(
                ProductSelectionRunModel.workspace_id == workspace_id,
                ~_bought_from_plan(
                    workspace_id,
                    ProductSelectionRunModel.trade_plan_id,
                    ProductSelectionRunModel.trade_plan_version_id,
                    ProductEvaluationModel.warrant_id,
                ),
            )
            .subquery()
        )
        rows = (
            await self._session.execute(
                select(
                    ranked_selections.c.selection_id,
                    ranked_selections.c.run_id,
                    ranked_selections.c.selected_at,
                    ranked_selections.c.product_id,
                )
                .join(
                    bindings,
                    (bindings.c.run_id == ranked_selections.c.run_id)
                    & (bindings.c.warrant_id == ranked_selections.c.product_id),
                )
                .outerjoin(
                    TradeModel,
                    (TradeModel.product_selection_id == ranked_selections.c.selection_id)
                    & TradeModel.cancelled_at.is_(None),
                )
                .where(
                    ranked_selections.c.selection_rank == 1,
                    TradeModel.id.is_(None),
                )
                .order_by(ranked_selections.c.selected_at, ranked_selections.c.selection_id)
            )
        ).all()

        return [
            OperationalAction(
                id=f"product-selection:{selection_id}:initial-buy",
                source_feature="FT-008/FT-009 Product Selection → Trade",
                action_type="INITIAL_PURCHASE",
                priority="ACTION",
                state="ACTIONABLE",
                title="Kauf erfassen",
                detail=(
                    "Die Produktauswahl ist dokumentiert; der tatsächliche BUY und damit "
                    "Trade/Position fehlen noch."
                ),
                resource_type="product_selection",
                resource_id=selection_id,
                next_action="BUY erfassen",
                target=f"/product-selection?run_id={run_id}",
                occurred_at=selected_at,
                product_id=product_id,
            )
            for selection_id, run_id, selected_at, product_id in rows
        ]

    async def _open_position_actions(self, workspace_id: UUID) -> list[OperationalAction]:
        rows = (
            await self._session.execute(
                select(TradeModel.id, PositionModel.opened_at, TradeModel.product_id)
                .join(PositionModel, PositionModel.trade_id == TradeModel.id)
                .where(
                    TradeModel.workspace_id == workspace_id,
                    TradeModel.cancelled_at.is_(None),
                    PositionModel.open_quantity > 0,
                    PositionModel.closed_at.is_(None),
                )
                .order_by(PositionModel.opened_at, TradeModel.id)
            )
        ).all()
        return [
            OperationalAction(
                id=f"trade:{trade_id}:open-position",
                source_feature="FT-009/FT-010 Trade Management",
                action_type="OPEN_POSITION_MANAGEMENT",
                priority="ACTION",
                state="ACTIONABLE",
                title="Offene Position verwalten",
                detail=(
                    "Die Position ist offen. Management, Stop, Targets und bestehende Alerts "
                    "im Trade-Management prüfen."
                ),
                resource_type="trade",
                resource_id=trade_id,
                next_action="Trade-Management öffnen",
                target=f"/trade-management?trade_id={trade_id}",
                occurred_at=opened_at,
                product_id=product_id,
                trade_id=trade_id,
            )
            for trade_id, opened_at, product_id in rows
        ]

    async def _post_trade_actions(self, workspace_id: UUID) -> list[OperationalAction]:
        closed = (
            await self._session.execute(
                select(TradeModel.id, PositionModel.closed_at, TradeModel.product_id)
                .join(PositionModel, PositionModel.trade_id == TradeModel.id)
                .where(
                    TradeModel.workspace_id == workspace_id,
                    TradeModel.cancelled_at.is_(None),
                    PositionModel.open_quantity == 0,
                    PositionModel.closed_at.is_not(None),
                )
                .order_by(PositionModel.closed_at, TradeModel.id)
            )
        ).all()

        actions: list[OperationalAction] = []
        for trade_id, closed_at, product_id in closed:
            observation = await self._session.scalar(
                select(PostTradeObservationModel).where(
                    PostTradeObservationModel.workspace_id == workspace_id,
                    PostTradeObservationModel.trade_id == trade_id,
                )
            )
            if observation is None:
                actions.append(
                    self._review_action(
                        trade_id=trade_id,
                        product_id=product_id,
                        suffix="observation",
                        action_type="POST_TRADE_OBSERVATION",
                        title="Nachbeobachtung starten",
                        detail=(
                            "Der Trade ist geschlossen und hat noch keine "
                            "FT-011-Nachbeobachtung."
                        ),
                        next_action="Nachbeobachtung öffnen",
                        occurred_at=closed_at,
                    )
                )
                continue
            if observation.status == "ACTIVE":
                continue

            review = await self._session.scalar(
                select(ExitReviewModel).where(
                    ExitReviewModel.workspace_id == workspace_id,
                    ExitReviewModel.post_trade_observation_id == observation.id,
                )
            )
            if review is None:
                actions.append(
                    self._review_action(
                        trade_id=trade_id,
                        product_id=product_id,
                        suffix="exit-review-create",
                        action_type="EXIT_REVIEW",
                        title="Exit Review erstellen",
                        detail=(
                            "Die Nachbeobachtung ist abgeschlossen; ein Exit Review ist noch "
                            "nicht angelegt."
                        ),
                        next_action="Exit Review öffnen",
                        occurred_at=observation.completed_at or closed_at,
                    )
                )
                continue

            current = await self._session.scalar(
                select(ExitReviewVersionModel)
                .where(
                    ExitReviewVersionModel.exit_review_id == review.id,
                    ExitReviewVersionModel.currentness == "CURRENT",
                )
                .order_by(ExitReviewVersionModel.version.desc())
                .limit(1)
            )
            if current is not None and current.status == "FINALIZED":
                continue

            if current is not None and current.status == "DRAFT":
                title = "Exit Review abschließen"
                detail = (
                    "Für den abgeschlossenen Trade ist ein aktueller Exit-Review-Entwurf offen."
                )
                suffix = "exit-review-draft"
            else:
                title = "Exit Review aktualisieren"
                detail = (
                    "Die Nachbeobachtung ist abgeschlossen, aber es gibt kein aktuelles "
                    "finalisiertes Exit Review."
                )
                suffix = "exit-review-refresh"
            actions.append(
                self._review_action(
                    trade_id=trade_id,
                    product_id=product_id,
                    suffix=suffix,
                    action_type="EXIT_REVIEW",
                    title=title,
                    detail=detail,
                    next_action="Exit Review öffnen",
                    occurred_at=observation.completed_at or closed_at,
                )
            )
        return actions

    @staticmethod
    def _review_action(
        *,
        trade_id: UUID,
        suffix: str,
        action_type: str,
        title: str,
        detail: str,
        next_action: str,
        occurred_at: datetime | None,
        product_id: UUID | None = None,
    ) -> OperationalAction:
        return OperationalAction(
            id=f"trade:{trade_id}:{suffix}",
            source_feature="FT-011 Post Trade",
            action_type=action_type,
            priority="REVIEW",
            state="ACTIONABLE",
            title=title,
            detail=detail,
            resource_type="trade",
            resource_id=trade_id,
            next_action=next_action,
            target=f"/post-trade?trade_id={trade_id}",
            occurred_at=occurred_at,
            product_id=product_id,
        )

    def _sort_key(self, action: OperationalAction) -> tuple[int, datetime, str]:
        occurred_at = action.occurred_at
        if occurred_at is None:
            occurred_at = datetime.max.replace(tzinfo=UTC)
        elif occurred_at.tzinfo is None:
            occurred_at = occurred_at.replace(tzinfo=UTC)
        return (self._PRIORITY_ORDER[action.priority], occurred_at, action.id)
