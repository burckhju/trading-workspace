from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.database import DatabaseManager
from app.features.market_data.service.contracts import LatestCompletedDailyPriceProvider
from app.features.notification.domain.models import DeliveryStatus, NotificationChannel
from app.features.notification.persistence.durable_delivery import (
    SqlAlchemyDurableNotificationDeliveryStore,
)
from app.features.notification.persistence.repositories import SqlAlchemyNotificationRepository
from app.features.notification.service.creation import AlertNotificationService
from app.features.notification.service.delivery import NotificationDeliveryAdapter
from app.features.notification.service.durable_delivery import DurableNotificationDeliveryService
from app.features.notification.service.hebeltrader_lifecycle import POSITION_SUPPRESSION_CODES
from app.features.position_monitoring.domain.indicative_policy import ReviewActivationScope
from app.features.position_monitoring.service.cycle import (
    CreatedPositionAlert,
    MonitoringCycleResult,
    PositionMonitoringCycleService,
    SubjectProcessorFactory,
)
from app.features.position_monitoring.service.hebeltrader_loss_runtime import (
    HebeltraderLossRuntime,
    LossRunResult,
)
from app.features.position_monitoring.service.indicative_entry_runtime import (
    IndicativeEntryRuntime,
    IndicativeRunResult,
)
from app.features.position_monitoring.service.legacy_alerts import invalidate_unbound_alerts
from app.features.position_monitoring.service.processor import SqlAlchemyMonitoringRuleProcessor
from app.features.position_monitoring.service.product_deadline_review_runtime import (
    ProductDeadlineReviewRuntime,
    ProductDeadlineRunResult,
)
from app.features.position_monitoring.service.risk_runtime import RiskRuntimeService
from app.features.position_monitoring.service.rule_prices import ProductValuationReader
from app.features.position_monitoring.service.subjects import SqlAlchemyMonitoringSubjectReader

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PositionMonitoringRuntimeResult:
    cycle: MonitoringCycleResult
    notifications_created: int
    notifications_delivered: int
    notification_failures: int
    alerts_invalidated: int = 0
    hebeltrader_loss: LossRunResult = field(default_factory=LossRunResult)
    indicative_entry: IndicativeRunResult = field(default_factory=IndicativeRunResult)
    product_deadline: ProductDeadlineRunResult = field(default_factory=ProductDeadlineRunResult)


class PositionMonitoringRuntimeService:
    """Compose monitoring and optional notification delivery across durable boundaries."""

    def __init__(
        self,
        *,
        database: DatabaseManager,
        market_data: LatestCompletedDailyPriceProvider | None,
        products: ProductValuationReader | None = None,
        parallel_positions: int = 4,
        delivery_adapter: NotificationDeliveryAdapter | None,
        max_completed_price_age_days: int = 4,
        risk: RiskRuntimeService | None = None,
        hebeltrader_loss: HebeltraderLossRuntime | None = None,
        indicative_entry: IndicativeEntryRuntime | None = None,
        product_deadline: ProductDeadlineReviewRuntime | None = None,
        review_notifications_enabled: bool = False,
        deadline_notifications_enabled: bool = False,
        review_scope: ReviewActivationScope = "DISABLED",
        delivery_max_attempts: int = 3,
        delivery_recovery_timeout: timedelta = timedelta(minutes=5),
    ) -> None:
        self._risk = risk
        self._hebeltrader_loss = hebeltrader_loss
        self._indicative_entry = indicative_entry
        self._product_deadline = product_deadline
        self._review_notifications_enabled = review_notifications_enabled
        self._deadline_notifications_enabled = deadline_notifications_enabled
        self._review_scope = review_scope
        self._database = database
        self._market_data = market_data
        self._products = products
        self._parallel_positions = parallel_positions
        self._delivery_adapter = delivery_adapter
        self._max_completed_price_age_days = max_completed_price_age_days
        self._delivery_max_attempts = delivery_max_attempts
        self._delivery_recovery_timeout = delivery_recovery_timeout

    async def run(self) -> PositionMonitoringRuntimeResult:
        async with self._database.session_context() as session:
            invalidated = await invalidate_unbound_alerts(session, now=datetime.now(UTC))
        await SqlAlchemyDurableNotificationDeliveryStore(
            self._database, review_delivery_enabled=False
        ).suppress_terminal_review_notifications(now=datetime.now(UTC))
        cycle_result = await self._run_monitoring_cycle()
        risk_alerts = await self._risk.run() if self._risk else ()
        loss_result = (
            await self._hebeltrader_loss.run() if self._hebeltrader_loss else LossRunResult()
        )
        review_result = (
            await self._indicative_entry.run() if self._indicative_entry else IndicativeRunResult()
        )
        deadline_result = (
            await self._product_deadline.run()
            if self._product_deadline
            else ProductDeadlineRunResult()
        )
        if self._delivery_adapter is None:
            return PositionMonitoringRuntimeResult(
                cycle_result, 0, 0, 0, invalidated, loss_result, review_result, deadline_result
            )

        created = (
            len(cycle_result.created_alerts)
            + loss_result.notifications_created
            + review_result.notifications_created
            + deadline_result.notifications_created
        )
        for created_alert in risk_alerts:
            try:
                if await self._create_notification(created_alert):
                    created += 1
            except Exception:
                logger.exception(
                    "position_alert_notification_creation_failed",
                    extra={"alert_id": str(created_alert.alert.id)},
                )

        delivery = DurableNotificationDeliveryService(
            store=SqlAlchemyDurableNotificationDeliveryStore(
                self._database,
                review_delivery_enabled=self._review_notifications_enabled,
                deadline_delivery_enabled=self._deadline_notifications_enabled,
                review_scope=self._review_scope,
                loss_sources=(
                    self._hebeltrader_loss.delivery_sources if self._hebeltrader_loss else None
                ),
            ),
            adapter=self._delivery_adapter,
            new_id=uuid4,
            now=lambda: datetime.now(UTC),
            max_attempts=self._delivery_max_attempts,
            in_progress_timeout=self._delivery_recovery_timeout,
        )
        delivered = failures = 0
        try:
            results = await delivery.deliver_pending()
        except Exception:
            logger.exception("pending_notification_delivery_failed")
            failures += 1
        else:
            for result in results:
                if result.status is DeliveryStatus.DELIVERED:
                    delivered += 1
                elif result.error_code not in {
                    "B04_DELIVERY_DISABLED",
                    "B04_INPUTS_UNAVAILABLE",
                    "REVIEW_DELIVERY_DISABLED",
                    "REVIEW_DEADLINE_INPUTS_UNAVAILABLE",
                    "REVIEW_INDICATIVE_INPUTS_UNAVAILABLE",
                    "REVIEW_INDICATIVE_CONDITION_NOT_CURRENT",
                    *POSITION_SUPPRESSION_CODES,
                }:
                    # Pauses and terminal suppressions never call the transport.
                    failures += 1

        return PositionMonitoringRuntimeResult(
            cycle=cycle_result,
            notifications_created=created,
            notifications_delivered=delivered,
            notification_failures=failures,
            alerts_invalidated=invalidated,
            hebeltrader_loss=loss_result,
            indicative_entry=review_result,
            product_deadline=deadline_result,
        )

    async def _run_monitoring_cycle(self) -> MonitoringCycleResult:
        async with self._database.session_context() as session:
            service = PositionMonitoringCycleService(
                subjects=SqlAlchemyMonitoringSubjectReader(session, for_rule_evaluation=True),
                products=self._products,
                parallel_positions=self._parallel_positions,
                market_data=self._market_data,
                processor=SubjectProcessorFactory(
                    lambda subject: SqlAlchemyMonitoringRuleProcessor(
                        session,
                        notification_subject=(
                            subject if self._delivery_adapter is not None else None
                        ),
                    )
                ),
                new_id=uuid4,
                max_completed_price_age_days=self._max_completed_price_age_days,
            )
            return await service.run()

    async def _create_notification(self, created_alert: CreatedPositionAlert) -> bool:
        async with self._database.session_context() as session:
            repository = SqlAlchemyNotificationRepository(session)
            existing = await repository.get_for_alert(
                alert_id=created_alert.alert.id,
                channel=NotificationChannel.TELEGRAM,
                destination_key="telegram_default",
            )
            if existing is not None:
                return False
            service = AlertNotificationService(
                notifications=repository,
                new_id=uuid4,
                now=lambda: datetime.now(UTC),
            )
            await service.create_telegram(
                alert=created_alert.alert,
                symbol=created_alert.symbol,
                warrant_name=created_alert.warrant_name,
                warrant_isin=created_alert.warrant_isin,
                warrant_wkn=created_alert.warrant_wkn,
            )
            await session.commit()
            return True
