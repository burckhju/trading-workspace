from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import Select, and_, func, literal, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import DatabaseManager
from app.features.alert.domain.models import AlertType
from app.features.alert.persistence.models import AlertModel
from app.features.notification.domain.models import (
    DeliveryAttempt,
    DeliveryPreparation,
    DeliveryResult,
    DeliveryStatus,
    Notification,
    NotificationChannel,
    NotificationStatus,
)
from app.features.notification.persistence.models import (
    NotificationDeliveryAttemptModel,
    NotificationModel,
)
from app.features.notification.service.durable_delivery import PendingNotificationCursor
from app.features.notification.service.hebeltrader_lifecycle import (
    LOSS_AND_REVIEW_ALERT_TYPES,
    POSITION_GUARDED_ALERT_TYPES,
    POSITION_REVIEW_ALERT_TYPES,
    POSITION_SUPPRESSION_CODES,
    PRICE_RULE_ALERT_TYPES,
    REVIEW_SUPPRESSION_CODES,
    suppress_position_notification,
)
from app.features.position_monitoring.domain.indicative_policy import (
    ReviewActivationScope,
    review_policy,
)
from app.features.position_monitoring.domain.product_deadline_review import (
    RULE_SCOPE as DEADLINE_SCOPE,
)
from app.features.position_monitoring.service.hebeltrader_b58_sources import B58SourceRegistry
from app.features.trade_position.domain.projector import PositionProjector
from app.features.trade_position.persistence.models import TradeModel
from app.features.trade_position.persistence.repositories import (
    SqlAlchemyExecutionRecordRepository,
    SqlAlchemyTradeRepository,
)


class SqlAlchemyDurableNotificationDeliveryStore:
    """Persist preparation and completion in separate database transactions."""

    def __init__(
        self,
        database: DatabaseManager,
        *,
        review_delivery_enabled: bool = True,
        deadline_delivery_enabled: bool = False,
        review_scope: ReviewActivationScope = "DISABLED",
        loss_sources: B58SourceRegistry | None = None,
    ) -> None:
        review_policy(review_scope)  # Unknown configuration must never authorize a send.
        self._database = database
        self._review_delivery_enabled = review_delivery_enabled
        self._deadline_delivery_enabled = deadline_delivery_enabled
        self._review_scope = review_scope
        self._loss_sources = loss_sources

    async def suppress_terminal_review_notifications(
        self, *, now: datetime, page_size: int = 100
    ) -> int:
        """Reconcile existing review outbox facts even while their scope is paused.

        This store must have delivery disabled: prepare reuses the trade lock
        and execution owner, suppresses only proven terminal states and leaves
        open notices pending without an attempt or provider call. Keyset pages
        advance past those paused notices instead of starving later closures.
        New rows after the fixed cutoff belong to a later runner cycle.
        """
        if self._review_delivery_enabled or now.utcoffset() is None or page_size < 1:
            raise ValueError("Review cleanup requires disabled delivery, an aware clock and pages")
        after: tuple[datetime, UUID] | None = None
        suppressed = 0
        while True:
            statement = (
                select(NotificationModel.id, NotificationModel.created_at)
                .join(AlertModel, AlertModel.id == NotificationModel.alert_id)
                .where(
                    NotificationModel.status == NotificationStatus.PENDING.value,
                    NotificationModel.created_at <= now,
                    AlertModel.alert_type.in_(POSITION_REVIEW_ALERT_TYPES),
                )
                .order_by(NotificationModel.created_at, NotificationModel.id)
                .limit(page_size)
            )
            if after is not None:
                statement = statement.where(
                    or_(
                        NotificationModel.created_at > after[0],
                        and_(
                            NotificationModel.created_at == after[0],
                            NotificationModel.id > after[1],
                        ),
                    )
                )
            async with self._database.session_context() as session:
                pending = (await session.execute(statement)).all()
            if not pending:
                return suppressed
            for item in pending:
                preparation = await self.prepare(
                    notification_id=item.id,
                    attempt_id=uuid4(),
                    now=now,
                    stale_before=now,
                    max_attempts=1,
                )
                if preparation.attempt is not None or preparation.terminal_result is None:
                    raise RuntimeError("Terminal review cleanup must never prepare a delivery")
                suppressed += int(
                    preparation.terminal_result.error_code in REVIEW_SUPPRESSION_CODES
                )
            after = (pending[-1].created_at, pending[-1].id)

    async def list_pending_notification_ids(self, *, limit: int) -> tuple[UUID, ...]:
        """Retain the existing bounded diagnostic/compatibility reader."""
        async with self._database.session_context() as session:
            rows = await session.execute(self._pending_statement().limit(limit))
            return tuple(row.id for row in rows)

    async def list_pending_notification_page(
        self,
        *,
        limit: int,
        created_before: datetime,
        after: PendingNotificationCursor | None = None,
    ) -> tuple[PendingNotificationCursor, ...]:
        """Read one immutable-clock keyset page with the same delivery scope gates."""
        if limit < 1 or created_before.utcoffset() is None:
            raise ValueError("pending page requires a positive limit and aware cutoff")
        statement = self._pending_statement().where(NotificationModel.created_at < created_before)
        if after is not None:
            if after[0].utcoffset() is None:
                raise ValueError("pending page requires an aware cursor")
            statement = statement.where(
                or_(
                    NotificationModel.created_at > after[0],
                    and_(
                        NotificationModel.created_at == after[0],
                        NotificationModel.id > after[1],
                    ),
                )
            )
        async with self._database.session_context() as session:
            rows = await session.execute(statement.limit(limit))
            return tuple(
                (
                    # Owner timestamps are UTC; SQLite verification drops tzinfo.
                    (
                        row.created_at.replace(tzinfo=UTC)
                        if row.created_at.utcoffset() is None
                        else row.created_at.astimezone(UTC)
                    ),
                    row.id,
                )
                for row in rows
            )

    def _pending_statement(self) -> Select[tuple[UUID, datetime]]:
        return (
            select(NotificationModel.id, NotificationModel.created_at)
            .join(AlertModel, AlertModel.id == NotificationModel.alert_id)
            .join(TradeModel, TradeModel.id == AlertModel.trade_id)
            .where(
                NotificationModel.status == NotificationStatus.PENDING.value,
                or_(
                    literal(self._review_delivery_enabled),
                    AlertModel.alert_type.not_in(POSITION_REVIEW_ALERT_TYPES),
                ),
                or_(
                    literal(self._deadline_delivery_enabled),
                    and_(
                        AlertModel.alert_type != AlertType.PRODUCT_DEADLINE_REVIEW.value,
                        or_(
                            AlertModel.price_context["scope"].as_string().is_(None),
                            AlertModel.price_context["scope"].as_string() != DEADLINE_SCOPE,
                        ),
                    ),
                ),
                or_(
                    # Position notices need a durable suppression reason when the
                    # alert was resolved/invalidated or its trade cancelled.
                    AlertModel.alert_type.in_(LOSS_AND_REVIEW_ALERT_TYPES),
                    and_(
                        AlertModel.status != "INVALIDATED",
                        TradeModel.cancelled_at.is_(None),
                    ),
                ),
            )
            .order_by(NotificationModel.created_at, NotificationModel.id)
        )

    async def prepare(
        self,
        *,
        notification_id: UUID,
        attempt_id: UUID,
        now: datetime,
        stale_before: datetime,
        max_attempts: int,
    ) -> DeliveryPreparation:
        async with self._database.session_context() as session:
            trade_id = await session.scalar(
                select(AlertModel.trade_id)
                .join(NotificationModel, NotificationModel.alert_id == AlertModel.id)
                .where(NotificationModel.id == notification_id)
            )
            trade_model = await session.scalar(
                select(TradeModel)
                .where(TradeModel.id == trade_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            model = await session.scalar(
                select(NotificationModel)
                .where(NotificationModel.id == notification_id)
                .with_for_update()
            )
            if model is None:
                raise LookupError("notification not found")
            notification = self._notification(model)
            alert_model = await session.scalar(
                select(AlertModel).where(AlertModel.id == model.alert_id).with_for_update()
            )
            alert_status = alert_model.status if alert_model is not None else None
            # Preserve the existing legacy invalidation and cancellation contracts.
            price_rule = (
                alert_model is not None
                and alert_model.alert_type in PRICE_RULE_ALERT_TYPES
                and alert_status != "INVALIDATED"
                and (trade_model is None or trade_model.cancelled_at is None)
            )
            if alert_model is not None and (
                alert_model.alert_type in LOSS_AND_REVIEW_ALERT_TYPES or price_rule
            ):
                terminal = await self._prepare_position_terminal(
                    session,
                    model=model,
                    alert=alert_model,
                    trade=trade_model,
                    attempt_id=attempt_id,
                    now=now,
                )
                if terminal is not None:
                    return terminal
                if alert_model.alert_type in POSITION_REVIEW_ALERT_TYPES and (
                    not self._review_delivery_enabled
                    or (self._is_deadline(alert_model) and not self._deadline_delivery_enabled)
                    or (not self._is_deadline(alert_model) and self._review_scope == "DISABLED")
                ):
                    return DeliveryPreparation(
                        notification=notification,
                        terminal_result=DeliveryResult(
                            status=DeliveryStatus.FAILED,
                            retryable=True,
                            error_code="REVIEW_DELIVERY_DISABLED",
                            error_message=(
                                "External review delivery is disabled; notice stays pending"
                            ),
                        ),
                    )
            if alert_status == "INVALIDATED":
                model.status = NotificationStatus.FAILED.value
                await session.commit()
                return DeliveryPreparation(
                    notification=self._notification(model),
                    terminal_result=DeliveryResult(
                        status=DeliveryStatus.FAILED,
                        retryable=False,
                        error_code="ALERT_INVALIDATED",
                        error_message="Rule price basis was unconfirmed; delivery suppressed",
                    ),
                )
            if trade_model is not None and trade_model.cancelled_at is not None:
                return DeliveryPreparation(
                    notification=notification,
                    terminal_result=DeliveryResult(
                        status=DeliveryStatus.FAILED,
                        retryable=False,
                        error_code="TRADE_CANCELLED",
                        error_message=(
                            "Trade was cancelled as an entry mistake; delivery " "suppressed"
                        ),
                    ),
                )
            if notification.status is NotificationStatus.DELIVERED:
                return DeliveryPreparation(
                    notification=notification,
                    terminal_result=DeliveryResult(
                        status=DeliveryStatus.DELIVERED,
                        retryable=False,
                    ),
                )

            await session.execute(
                update(NotificationDeliveryAttemptModel)
                .where(
                    NotificationDeliveryAttemptModel.notification_id == notification_id,
                    NotificationDeliveryAttemptModel.status == DeliveryStatus.IN_PROGRESS.value,
                    NotificationDeliveryAttemptModel.attempted_at <= stale_before,
                )
                .values(
                    status=DeliveryStatus.FAILED.value,
                    completed_at=now,
                    retryable=True,
                    error_code="PROCESS_INTERRUPTED",
                    error_message=(
                        "Previous delivery attempt did not complete before recovery timeout"
                    ),
                )
            )
            active_attempt = await session.scalar(
                select(NotificationDeliveryAttemptModel.id).where(
                    NotificationDeliveryAttemptModel.notification_id == notification_id,
                    NotificationDeliveryAttemptModel.status == DeliveryStatus.IN_PROGRESS.value,
                )
            )
            if active_attempt is not None:
                await session.commit()
                return DeliveryPreparation(
                    notification=notification,
                    terminal_result=DeliveryResult(
                        status=DeliveryStatus.FAILED,
                        retryable=True,
                        error_code="DELIVERY_ALREADY_IN_PROGRESS",
                        error_message="notification delivery is already in progress",
                    ),
                )

            current = await session.scalar(
                select(func.max(NotificationDeliveryAttemptModel.attempt_number)).where(
                    NotificationDeliveryAttemptModel.notification_id == notification_id
                )
            )
            attempt_number = int(current or 0) + 1
            if attempt_number > max_attempts:
                model.status = NotificationStatus.FAILED.value
                await session.commit()
                return DeliveryPreparation(
                    notification=self._notification(model),
                    terminal_result=DeliveryResult(
                        status=DeliveryStatus.FAILED,
                        retryable=False,
                        error_code="MAX_ATTEMPTS_EXCEEDED",
                        error_message="notification delivery attempt limit exceeded",
                    ),
                )

            attempt = DeliveryAttempt(
                id=attempt_id,
                notification_id=notification_id,
                attempt_number=attempt_number,
                status=DeliveryStatus.IN_PROGRESS,
                attempted_at=now,
                completed_at=None,
                retryable=True,
            )
            session.add(
                NotificationDeliveryAttemptModel(
                    id=attempt.id,
                    notification_id=attempt.notification_id,
                    attempt_number=attempt.attempt_number,
                    status=attempt.status.value,
                    attempted_at=attempt.attempted_at,
                    completed_at=None,
                    retryable=True,
                    provider_message_id=None,
                    error_code=None,
                    error_message=None,
                )
            )
            model.status = NotificationStatus.PENDING.value
            await session.commit()
            return DeliveryPreparation(notification=notification, attempt=attempt)

    async def _prepare_position_terminal(
        self,
        session: AsyncSession,
        *,
        model: NotificationModel,
        alert: AlertModel,
        trade: TradeModel | None,
        attempt_id: UUID,
        now: datetime,
    ) -> DeliveryPreparation | None:
        """Recheck position notices under the same trade lock used by execution writers.

        Position rows may lag effective execution corrections. Reuse the
        execution owner's projector, without a second quantity calculation.
        This is the existing pre-dispatch transaction boundary; an external
        request already in flight cannot be recalled by a later sale.
        """
        if model.status == NotificationStatus.DELIVERED.value:
            return DeliveryPreparation(
                notification=self._notification(model),
                terminal_result=DeliveryResult(status=DeliveryStatus.DELIVERED, retryable=False),
            )
        if model.status == NotificationStatus.FAILED.value:
            latest = await session.scalar(
                select(NotificationDeliveryAttemptModel)
                .where(NotificationDeliveryAttemptModel.notification_id == model.id)
                .order_by(NotificationDeliveryAttemptModel.attempt_number.desc())
                .limit(1)
            )
            return DeliveryPreparation(
                notification=self._notification(model),
                terminal_result=DeliveryResult(
                    status=DeliveryStatus.FAILED,
                    retryable=False,
                    error_code=(latest.error_code if latest is not None else "NOTIFICATION_FAILED"),
                    error_message=latest.error_message if latest is not None else None,
                ),
            )

        prefix = "REVIEW"
        if alert.alert_type == AlertType.HEBELTRADER_B04_LOSS.value:
            prefix = "B04"
        elif alert.alert_type in PRICE_RULE_ALERT_TYPES:
            prefix = "RULE"
        reason: str | None = None
        if alert.status != "OPEN":
            reason = f"{prefix}_ALERT_{alert.status}"
        elif trade is None:
            reason = f"{prefix}_TRADE_MISSING"
        elif trade.cancelled_at is not None:
            reason = f"{prefix}_TRADE_CANCELLED"
        else:
            effective = await SqlAlchemyExecutionRecordRepository(session).list_effective_for_trade(
                trade.id
            )
            # Invalid/missing owner facts raise and leave the item pending;
            # they cannot be converted into an invented full sale or a send.
            position = PositionProjector.project(
                id=alert.position_id,
                trade=SqlAlchemyTradeRepository.to_domain(trade),
                executions=effective,
            )
            if position.open_quantity <= 0:
                reason = f"{prefix}_POSITION_CLOSED"
        if (
            reason is None
            and trade is not None
            and alert.alert_type == AlertType.HEBELTRADER_B04_LOSS.value
        ):
            from app.features.position_monitoring.service.hebeltrader_loss_delivery import (
                loss_delivery_problem,
            )

            reason = await loss_delivery_problem(
                session,
                sources=self._loss_sources,
                workspace_id=trade.workspace_id,
                trade_id=trade.id,
                position_id=alert.position_id,
                alert_id=alert.id,
                price_context=alert.price_context,
                known_at=now,
            )
        elif (
            reason is None
            and trade is not None
            and self._is_deadline(alert)
            and self._review_delivery_enabled
            and self._deadline_delivery_enabled
        ):
            from app.features.position_monitoring.service.product_deadline_review_delivery import (
                deadline_review_delivery_problem,
            )

            if (alert.price_context or {}).get("scope") != DEADLINE_SCOPE:
                reason = "REVIEW_ALERT_INVALIDATED"
            else:
                reason = await deadline_review_delivery_problem(
                    session,
                    workspace_id=trade.workspace_id,
                    trade_id=trade.id,
                    position_id=alert.position_id,
                    price_context=alert.price_context,
                    known_at=now,
                )
        elif (
            reason is None
            and trade is not None
            and alert.alert_type in POSITION_REVIEW_ALERT_TYPES
            and not self._is_deadline(alert)
            and self._review_delivery_enabled
            and self._review_scope != "DISABLED"
        ):
            from app.features.position_monitoring.service.indicative_entry_delivery import (
                indicative_review_delivery_problem,
            )

            reason = await indicative_review_delivery_problem(
                session,
                workspace_id=trade.workspace_id,
                trade_id=trade.id,
                position_id=alert.position_id,
                alert_id=alert.id,
                alert_type=alert.alert_type,
                price_context=alert.price_context,
                scope=self._review_scope,
                known_at=now,
            )
        if reason in {
            "B04_DELIVERY_DISABLED",
            "B04_INPUTS_UNAVAILABLE",
            "REVIEW_DEADLINE_INPUTS_UNAVAILABLE",
            "REVIEW_INDICATIVE_INPUTS_UNAVAILABLE",
            "REVIEW_INDICATIVE_CONDITION_NOT_CURRENT",
        }:
            # Missing premises pause the same outbox item. No attempt or
            # terminal failure is invented; a restored event can still be sent.
            return DeliveryPreparation(
                notification=self._notification(model),
                terminal_result=DeliveryResult(
                    status=DeliveryStatus.FAILED,
                    retryable=True,
                    error_code=reason,
                    error_message="Current premises unavailable; notice stays pending",
                ),
            )
        if reason is None:
            return None

        result = await suppress_position_notification(
            session,
            notification=model,
            now=now,
            reason=reason,
            attempt_id=attempt_id,
        )
        await session.commit()
        return DeliveryPreparation(notification=self._notification(model), terminal_result=result)

    @staticmethod
    def _is_deadline(alert: AlertModel) -> bool:
        return (
            alert.alert_type == AlertType.PRODUCT_DEADLINE_REVIEW.value
            or (alert.price_context or {}).get("scope") == DEADLINE_SCOPE
        )

    async def complete(
        self,
        *,
        notification_id: UUID,
        attempt_id: UUID,
        result: DeliveryResult,
        completed_at: datetime,
        max_attempts: int,
    ) -> None:
        if result.status is DeliveryStatus.IN_PROGRESS:
            raise ValueError("delivery result cannot remain in progress")
        async with self._database.session_context() as session:
            attempt = await session.scalar(
                select(NotificationDeliveryAttemptModel)
                .where(NotificationDeliveryAttemptModel.id == attempt_id)
                .with_for_update()
            )
            notification = await session.scalar(
                select(NotificationModel)
                .where(NotificationModel.id == notification_id)
                .with_for_update()
            )
            if attempt is None or attempt.notification_id != notification_id:
                raise LookupError("delivery attempt not found")
            if notification is None:
                raise LookupError("notification not found")
            if attempt.status != DeliveryStatus.IN_PROGRESS.value:
                return

            suppressed_position = None
            if notification.status == NotificationStatus.FAILED.value:
                suppressed_position = await session.scalar(
                    select(NotificationDeliveryAttemptModel.id)
                    .join(
                        NotificationModel,
                        NotificationModel.id == NotificationDeliveryAttemptModel.notification_id,
                    )
                    .join(AlertModel, AlertModel.id == NotificationModel.alert_id)
                    .where(
                        NotificationDeliveryAttemptModel.notification_id == notification_id,
                        NotificationDeliveryAttemptModel.attempt_number > attempt.attempt_number,
                        NotificationDeliveryAttemptModel.error_code.in_(POSITION_SUPPRESSION_CODES),
                        NotificationDeliveryAttemptModel.retryable.is_(False),
                        AlertModel.alert_type.in_(POSITION_GUARDED_ALERT_TYPES),
                    )
                    .limit(1)
                )

            attempt.status = result.status.value
            attempt.completed_at = completed_at
            attempt.retryable = result.retryable
            attempt.provider_message_id = result.provider_message_id
            attempt.error_code = result.error_code
            attempt.error_message = result.error_message
            if result.status is DeliveryStatus.DELIVERED:
                notification.status = NotificationStatus.DELIVERED.value
            elif suppressed_position is not None:
                # Preserve a real earlier in-flight result without resurrecting
                # its outbox item after a later position suppression decision.
                notification.status = NotificationStatus.FAILED.value
            elif not result.retryable or attempt.attempt_number >= max_attempts:
                notification.status = NotificationStatus.FAILED.value
            else:
                notification.status = NotificationStatus.PENDING.value
            await session.commit()

    @staticmethod
    def _notification(model: NotificationModel) -> Notification:
        return Notification(
            id=model.id,
            alert_id=model.alert_id,
            channel=NotificationChannel(model.channel),
            destination_key=model.destination_key,
            body=model.body,
            created_at=model.created_at,
            status=NotificationStatus(model.status),
        )
