"""Owner-joined snapshot and existing observation-window boundaries."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from tests.unit.backend.features.performance.fixtures import snapshot, trade_fact
from tests.unit.backend.features.performance.test_lifetime_trade_result import (
    year_boundary_facts,
)

from app.features.post_trade.application.ports import DailyObservation
from app.features.post_trade.application.review_context_reader import (
    SqlAlchemyPostTradeReviewContextReader,
    _underlying_history,
)

MODULE = "app.features.post_trade.application.review_context_reader"
NOW = datetime(2026, 2, 20, 12, tzinfo=UTC)


@pytest.mark.asyncio
async def test_context_reader_uses_one_read_only_repeatable_snapshot_without_owner_writes():
    session = MagicMock()
    session.__aenter__.return_value = session
    transaction = MagicMock()
    session.begin.return_value = transaction
    session.execute = AsyncMock()
    session.scalar = AsyncMock(side_effect=[None])
    session.commit = AsyncMock()
    session.flush = AsyncMock()
    basis = snapshot(year_boundary_facts())
    financial = MagicMock()
    financial.read_in_session = AsyncMock(return_value=basis)
    management = MagicMock()
    management.list_for_trade = AsyncMock(return_value=())
    with (
        patch(f"{MODULE}.AsyncSession", return_value=session),
        patch(f"{MODULE}.RealizedGrossSnapshotReader", return_value=financial) as factory,
        patch(f"{MODULE}.SqlAlchemyTradeManagementEventRepository", return_value=management),
        patch(
            f"{MODULE}._underlying_history",
            new=AsyncMock(return_value=(date(2026, 1, 7), None, ["OBSERVATION_NOT_STARTED"])),
        ),
        patch(f"{MODULE}._warrant_history", new=AsyncMock(return_value=None)),
    ):
        result = await SqlAlchemyPostTradeReviewContextReader(MagicMock()).read(
            basis.workspace_id, basis.trades[0].trade.id
        )
    assert result is not None
    assert result.result.realized_gross_pnl_display == "50.00"
    assert result.planning.status == "EXTERNAL"
    assert len(result.executions) == len(result.booking_days) == 5
    assert "WARRANT_HISTORY_MISSING" in result.gaps
    assert [str(call.args[0]) for call in session.execute.await_args_list] == [
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY",
        "SET LOCAL statement_timeout = '10000ms'",
    ]
    assert factory.call_args.kwargs["trade_id"] == basis.trades[0].trade.id
    assert financial.read_in_session.call_args.args[0] is session
    session.commit.assert_not_called()
    session.flush.assert_not_called()


@pytest.mark.asyncio
async def test_underlying_history_uses_exact_observation_listing_and_existing_first_twenty():
    trade = trade_fact().trade
    listing, underlying = uuid4(), uuid4()
    observation = SimpleNamespace(underlying_listing_id=listing, target_observation_count=20)
    observations = MagicMock()
    observations.get_for_trade = AsyncMock(return_value=observation)
    prices = MagicMock()
    prices.list_range = AsyncMock(
        return_value=tuple(
            DailyObservation(
                listing,
                date(2026, 1, 7) + timedelta(days=index),
                Decimal(100),
                Decimal(110),
                Decimal(90),
                Decimal(105),
                None,
                "VALID",
            )
            for index in range(25)
        )
    )
    context = MagicMock()
    context.resolve = AsyncMock(return_value=SimpleNamespace(underlying_id=underlying))
    history = SimpleNamespace(
        series=(SimpleNamespace(points=(SimpleNamespace(value=Decimal(105)),)),)
    )
    charts = MagicMock()
    charts.historical_listing = AsyncMock(return_value=history)
    with (
        patch(f"{MODULE}.SqlAlchemyPostTradeObservationRepository", return_value=observations),
        patch(f"{MODULE}.SqlAlchemyObservationMarketDataReader", return_value=prices),
        patch(f"{MODULE}.SqlAlchemyChartContextReader", return_value=context),
        patch(f"{MODULE}.ChartService", return_value=charts),
    ):
        end, result, gaps = await _underlying_history(
            MagicMock(), trade, underlying, date(2025, 12, 20), date(2026, 1, 7), NOW
        )
    assert end == date(2026, 1, 27)  # Exit day is excluded; exactly twenty later observed days.
    assert result is history and gaps == []
    context.resolve.assert_awaited_once_with(trade.workspace_id, f"listing:{listing}")
    charts.historical_listing.assert_awaited_once_with(
        trade.workspace_id, listing, date(2025, 12, 20), date(2026, 1, 27)
    )


@pytest.mark.asyncio
async def test_missing_observation_does_not_invent_primary_listing():
    observations = MagicMock()
    observations.get_for_trade = AsyncMock(return_value=None)
    with (
        patch(f"{MODULE}.SqlAlchemyPostTradeObservationRepository", return_value=observations),
        patch(f"{MODULE}.SqlAlchemyChartContextReader") as charts,
    ):
        end, history, gaps = await _underlying_history(
            MagicMock(),
            trade_fact().trade,
            uuid4(),
            date(2025, 12, 20),
            date(2026, 1, 7),
            NOW,
        )
    assert end == date(2026, 1, 7) and history is None
    assert gaps == ["OBSERVATION_NOT_STARTED"]
    charts.assert_not_called()
