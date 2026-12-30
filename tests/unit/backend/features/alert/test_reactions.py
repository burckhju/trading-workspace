"""Reactions never substitute for system state or execution evidence."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.core.exceptions import ApplicationError
from app.features.alert.domain.models import ReactionKind
from app.features.alert.service.reactions import AlertReactionService


@pytest.mark.parametrize(
    "status,cancelled",
    [("INVALIDATED", False), ("RESOLVED", False), ("OPEN", True)],
)
async def test_terminal_episode_rejects_new_reactions_and_preserves_receipts(status, cancelled):
    trade_id, alert_id = uuid4(), uuid4()
    now = datetime.now(UTC)
    trade = SimpleNamespace(id=trade_id, cancelled_at=now if cancelled else None)
    alert = SimpleNamespace(id=alert_id, status=status, position_id=uuid4())
    session = SimpleNamespace(
        scalar=AsyncMock(side_effect=[trade, alert, True, trade, alert, True]),
        get=AsyncMock(side_effect=[None, SimpleNamespace(recorded_at=now)]),
        add=Mock(),
        commit=AsyncMock(),
    )
    service = AlertReactionService(session, workspace_id=uuid4(), actor_id="synthetic")
    with pytest.raises(ApplicationError) as error:
        await service.record(trade_id, alert_id, ReactionKind.DECLINED)
    assert error.value.code == "ALERT_NO_LONGER_ACTIVE"
    stored = await service.record(trade_id, alert_id, ReactionKind.SEEN)
    assert stored.kind is ReactionKind.SEEN and stored.recorded_at == now
    session.add.assert_not_called()
    session.commit.assert_not_awaited()


async def test_trade_outside_workspace_does_not_expose_hint_or_reaction():
    session = SimpleNamespace(scalar=AsyncMock(return_value=None), add=Mock())
    service = AlertReactionService(session, workspace_id=uuid4(), actor_id="synthetic")
    trade_id = uuid4()
    assert await service.list_for_trade(trade_id) == ()
    with pytest.raises(ApplicationError) as error:
        await service.record(trade_id, uuid4(), ReactionKind.SEEN)
    assert error.value.code == "ALERT_NOT_FOUND"
    assert all("trades.workspace_id" in str(call.args[0]) for call in session.scalar.call_args_list)
    session.add.assert_not_called()
