from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.alert.persistence.repositories import SqlAlchemyAlertRepository
from app.features.notification.persistence.repositories import SqlAlchemyNotificationRepository
from app.features.notification.service.creation import AlertNotificationService
from app.features.position_monitoring.domain.models import MonitoringRule, PriceObservation
from app.features.position_monitoring.persistence.repositories import (
    SqlAlchemyMonitoringRuleStateRepository,
)
from app.features.position_monitoring.service.application import (
    MonitoringEvaluationResult,
    PositionMonitoringService,
)
from app.features.position_monitoring.service.cycle import CreatedPositionAlert
from app.features.position_monitoring.service.subjects import MonitoringSubject
from app.features.trade_position.persistence.models import PositionModel, TradeModel


class SqlAlchemyMonitoringRuleProcessor:
    """Persist each rule transition atomically so one bad position cannot poison the cycle."""

    def __init__(
        self, session: AsyncSession, *, notification_subject: MonitoringSubject | None = None
    ) -> None:
        self._notification_subject = notification_subject
        self._session = session
        self._service = PositionMonitoringService(
            states=SqlAlchemyMonitoringRuleStateRepository(session),
            alerts=SqlAlchemyAlertRepository(session),
            new_id=uuid4,
            now=lambda: datetime.now(UTC),
        )

    async def process(
        self,
        *,
        position_id: UUID,
        trade_id: UUID,
        rule: MonitoringRule,
        observation: PriceObservation,
    ) -> MonitoringEvaluationResult:
        try:
            # Serialize even the first transition, before a rule-state row exists.
            # Execution writers and delivery preparation take this same trade lock.
            trade = await self._session.scalar(
                select(TradeModel.id)
                .join(PositionModel, PositionModel.trade_id == TradeModel.id)
                .where(
                    TradeModel.id == trade_id,
                    TradeModel.cancelled_at.is_(None),
                    PositionModel.id == position_id,
                    PositionModel.open_quantity > 0,
                    PositionModel.closed_at.is_(None),
                )
                .with_for_update(of=TradeModel)
            )
            if trade is None:
                raise ValueError("MONITORING_POSITION_NO_LONGER_OPEN")
            result = await self._service.evaluate(
                position_id=position_id,
                trade_id=trade_id,
                rule=rule,
                observation=observation,
            )
            subject = self._notification_subject
            if result.alert is not None and subject is not None:
                if subject.position_id != position_id or subject.trade_id != trade_id:
                    raise ValueError("NOTIFICATION_SUBJECT_MISMATCH")
                # A crash after a separately committed alert would leave no
                # outbox entry on STAYED_TRIGGERED. Never call a provider here.
                await self._session.flush()
                created = CreatedPositionAlert.from_subject(result.alert, subject, rule)
                await AlertNotificationService(
                    notifications=SqlAlchemyNotificationRepository(self._session),
                    new_id=uuid4,
                    now=lambda: datetime.now(UTC),
                ).create_telegram(
                    alert=created.alert,
                    symbol=created.symbol,
                    warrant_name=created.warrant_name,
                    warrant_isin=created.warrant_isin,
                    warrant_wkn=created.warrant_wkn,
                )
            await self._session.commit()
            return result
        except Exception:
            await self._session.rollback()
            raise
