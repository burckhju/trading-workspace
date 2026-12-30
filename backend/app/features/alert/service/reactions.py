"""Explicit, actor-scoped responses to alerts. Never change any monitoring state."""

from collections import defaultdict
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ApplicationError
from app.features.alert.domain.models import AlertReaction, AlertStatus, ReactionKind
from app.features.alert.persistence.models import AlertModel, AlertReactionModel
from app.features.alert.persistence.read_repository import SqlAlchemyAlertReadRepository
from app.features.alert.service.read_models import AlertView
from app.features.trade_position.persistence.models import PositionModel, TradeModel


class AlertReactionService:
    def __init__(self, session: AsyncSession, *, workspace_id: UUID, actor_id: str) -> None:
        self._session = session
        self._workspace = workspace_id
        self._actor = actor_id

    async def _has_storage(self) -> bool:
        # Historical databases can still serve alert and transport history.
        # Null reactions means unavailable, while [] means no recorded reaction.
        return (
            await self._session.scalar(text("SELECT to_regclass('alert_reactions') IS NOT NULL"))
            is True
        )

    async def _trade(self, trade_id: UUID, *, lock: bool) -> TradeModel | None:
        query = select(TradeModel).where(
            TradeModel.id == trade_id, TradeModel.workspace_id == self._workspace
        )
        trade: TradeModel | None = await self._session.scalar(
            query.with_for_update() if lock else query
        )
        return trade

    async def _open_position(self, trade: TradeModel) -> UUID | None:
        if trade.cancelled_at is not None:
            return None
        position_id: UUID | None = await self._session.scalar(
            select(PositionModel.id).where(
                PositionModel.trade_id == trade.id,
                PositionModel.open_quantity > 0,
                PositionModel.closed_at.is_(None),
            )
        )
        return position_id

    async def list_for_trade(self, trade_id: UUID) -> tuple[AlertView, ...]:
        trade = await self._trade(trade_id, lock=False)
        if trade is None:
            return ()
        alerts = await SqlAlchemyAlertReadRepository(self._session).list_for_trade(trade_id)
        if not alerts or not await self._has_storage():
            return alerts
        position_id = await self._open_position(trade)
        history: dict[UUID, list[AlertReaction]] = defaultdict(list)
        for row in await self._session.scalars(
            select(AlertReactionModel)
            .where(
                AlertReactionModel.alert_id.in_(item.id for item in alerts),
                AlertReactionModel.actor_id == self._actor,
            )
            .order_by(AlertReactionModel.recorded_at, AlertReactionModel.kind)
        ):
            history[row.alert_id].append(AlertReaction(ReactionKind(row.kind), row.recorded_at))
        return tuple(
            replace(
                item,
                reactions=tuple(history[item.id]),
                can_react=item.status is AlertStatus.OPEN and item.position_id == position_id,
            )
            for item in alerts
        )

    async def record(self, trade_id: UUID, alert_id: UUID, kind: ReactionKind) -> AlertReaction:
        if not self._actor.strip() or len(self._actor) > 200:
            raise ApplicationError(
                code="INVALID_ACTOR", message="Nutzerkennung ungültig.", status_code=422
            )
        # Match the execution owner's lock order. A replay after closure returns
        # the original receipt, but cannot create a new event for the old episode.
        trade = await self._trade(trade_id, lock=True)
        alert = None
        if trade is not None:
            alert = await self._session.scalar(
                select(AlertModel)
                .where(AlertModel.id == alert_id, AlertModel.trade_id == trade_id)
                .with_for_update()
            )
        if trade is None or alert is None:
            raise ApplicationError(
                code="ALERT_NOT_FOUND", message="Hinweis nicht gefunden.", status_code=404
            )
        if not await self._has_storage():
            raise ApplicationError(
                code="ALERT_REACTIONS_UNAVAILABLE",
                message="Rückmeldungen benötigen die aktuelle Datenbankversion.",
                status_code=503,
            )
        existing = await self._session.get(AlertReactionModel, (alert_id, self._actor, kind.value))
        if existing is not None:
            return AlertReaction(kind, existing.recorded_at)
        if alert.status != AlertStatus.OPEN or alert.position_id != await self._open_position(
            trade
        ):
            raise ApplicationError(
                code="ALERT_NO_LONGER_ACTIVE",
                message="Hinweis oder Position ist inzwischen geschlossen. Bitte neu laden.",
                status_code=409,
            )
        receipt = AlertReaction(kind, datetime.now(UTC))
        self._session.add(
            AlertReactionModel(
                alert_id=alert_id,
                actor_id=self._actor,
                kind=kind.value,
                recorded_at=receipt.recorded_at,
            )
        )
        await self._session.commit()
        return receipt
