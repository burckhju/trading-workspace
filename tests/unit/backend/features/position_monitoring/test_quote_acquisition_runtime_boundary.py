"""Actual runners/services persist a rejected acquisition beside an otherwise good BID.

Owner-read boundaries supply synthetic qualified inputs. Assessments and episodes
use disposable SQLite, while no provider or notification transport is present.
PostgreSQL locking semantics remain covered by the existing integration suites.
"""

from contextlib import asynccontextmanager
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import UUID

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.orm import Session
from tests.unit.backend.features.position_monitoring.test_hebeltrader_loss import (
    SqlSession,
    status_case,
)
from tests.unit.backend.features.position_monitoring.test_hebeltrader_original_bid import NOW

from app.features.alert.persistence.models import AlertModel
from app.features.notification.persistence.models import (
    NotificationDeliveryAttemptModel,
    NotificationModel,
)
from app.features.position_monitoring.domain.hebeltrader_sessions import CompletedSessionCount
from app.features.position_monitoring.domain.indicative_entry import qualify_review_quote
from app.features.position_monitoring.persistence.hebeltrader_loss import (
    HebeltraderLossAssessmentModel,
    HebeltraderLossEpisodeModel,
)
from app.features.position_monitoring.persistence.indicative_entry import (
    IndicativeEntryAssessmentModel,
    IndicativeEntryEpisodeModel,
)
from app.features.position_monitoring.service import (
    hebeltrader_loss,
    hebeltrader_loss_runtime,
    indicative_entry,
    indicative_entry_runtime,
)
from app.features.position_monitoring.service.hebeltrader_b58_sources import B58SourceRegistry
from app.features.position_monitoring.service.hebeltrader_loss_inputs import LossInputs
from app.features.position_monitoring.service.indicative_entry_inputs import IndicativeInputs
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductValuationStatus,
)
from app.features.trade_position.persistence.repositories import SqlAlchemyTradeRepository

BLOCKER = "NO_CONFIRMED_ROUTE_ON_FIXED_VENUE"
TRADE = UUID(int=20)


class BoundarySession(SqlSession):
    """Use real SQLite for service writes; intercept only PostgreSQL SET commands."""

    def __init__(self, session):
        super().__init__(session)
        self.bind = Mock(spec=AsyncEngine)

    async def execute(self, statement):
        if str(statement).startswith("SET "):
            return None
        return await super().execute(statement)

    async def rollback(self):
        self.session.rollback()


@pytest.fixture
def boundary(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path}/synthetic_acquisition_boundary.db")
    for model in (
        AlertModel,
        HebeltraderLossAssessmentModel,
        HebeltraderLossEpisodeModel,
        IndicativeEntryAssessmentModel,
        IndicativeEntryEpisodeModel,
        NotificationModel,
        NotificationDeliveryAttemptModel,
    ):
        model.__table__.create(engine)

    @asynccontextmanager
    async def session_context(*_args):
        with Session(engine, expire_on_commit=False) as raw:
            yield BoundarySession(raw)

    saved, _point, status, path = status_case()
    route = saved.route
    assert route is not None and saved.quote is not None
    quote = qualify_review_quote(saved, now=NOW, selection_policy=None)
    assert quote.usable
    completed = CompletedSessionCount(
        "AVAILABLE", NOW.date(), NOW, 20, (), NOW.date(), NOW, True, ()
    )
    material = {
        "economic_basis": {
            "cost_basis_currency": "EUR",
            "position": {"average_entry_price": "2", "open_quantity": 80},
        },
        "warrant_name": "Synthetic acquisition-boundary warrant",
        "warrant_isin": saved.quote.isin,
        "warrant_wkn": "TEST01",
        "saved_quote": {
            "route": {"identity_key": route.identity_key},
            "provenance": {"raw_payload_fingerprint": "2" * 64},
        },
        "bid": {"price": "1.00", "original_bid_at": quote.original_bid_at.isoformat()},
        "product_scale": {"status": "DOCUMENTED"},
        "product_sessions": {"calendar": None},
        "underlying_sessions": {
            "calendar": None,
            "period": {"fingerprint": "3" * 64},
            "count": {"completed_sessions": 20},
        },
    }
    inputs = {
        "entry": IndicativeInputs(
            route.workspace_id,
            TRADE,
            route.position_id,
            "1" * 64,
            False,
            saved,
            quote,
            completed,
            completed,
            deepcopy(material),
            (),
        ),
        "loss": LossInputs(
            route.workspace_id,
            TRADE,
            route.position_id,
            route.warrant_id,
            "1" * 64,
            False,
            saved,
            deepcopy(material),
            (),
        ),
    }
    assert indicative_entry.IndicativeEntryService._decision(inputs["entry"], None).outcome == (
        "BELOW_ENTRY"
    )
    assert hebeltrader_loss.HebeltraderLossService._decision(inputs["loss"], (), None).outcome == (
        "LOSS"
    )
    subject = SimpleNamespace(
        workspace_id=route.workspace_id, trade_id=TRADE, position_id=route.position_id
    )
    for module in (indicative_entry_runtime, hebeltrader_loss_runtime):
        monkeypatch.setattr(
            module,
            "OpenPositionReader",
            Mock(return_value=SimpleNamespace(list_open=AsyncMock(return_value=[subject]))),
        )
    monkeypatch.setattr(SqlAlchemyTradeRepository, "get", AsyncMock(return_value=object()))
    monkeypatch.setattr(indicative_entry, "_owner_snapshot", session_context)
    monkeypatch.setattr(hebeltrader_loss, "_owner_snapshot", session_context)
    monkeypatch.setattr(
        indicative_entry,
        "read_indicative_inputs",
        AsyncMock(side_effect=lambda *_args, **_kwargs: deepcopy(inputs["entry"])),
    )
    monkeypatch.setattr(
        hebeltrader_loss,
        "read_loss_inputs",
        AsyncMock(side_effect=lambda *_args, **_kwargs: deepcopy(inputs["loss"])),
    )
    monkeypatch.setattr(
        hebeltrader_loss,
        "MarketStatusReader",
        Mock(return_value=SimpleNamespace(read=AsyncMock(return_value=status))),
    )
    products = SimpleNamespace(
        for_trade=AsyncMock(
            return_value=ProductPositionValuation(
                TRADE,
                route.position_id,
                ProductValuationStatus.AVAILABLE,
                "SYNTHETIC_QUALIFIED_STORED_BID",
                bid=saved.quote.bid,
                monitoring_usable=True,
                quote_observed_at=saved.quote.observed_at,
            )
        )
    )
    database = SimpleNamespace(session_context=session_context)
    runtimes = {
        "entry": indicative_entry_runtime.IndicativeEntryRuntime(
            database, scope="INDICATIVE_ENTRY_V1", products=products, notifications_enabled=False
        ),
        "loss": hebeltrader_loss_runtime.HebeltraderLossRuntime(
            database,
            scope="B04_B57_V1",
            products=products,
            notifications_enabled=False,
            sources=B58SourceRegistry((path,)),
        ),
    }
    yield SimpleNamespace(
        engine=engine,
        inputs=inputs,
        products=products,
        runtimes=runtimes,
        models={"entry": IndicativeEntryAssessmentModel, "loss": HebeltraderLossAssessmentModel},
    )
    engine.dispose()


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["entry", "loss"])
@pytest.mark.parametrize("qualified", [False, True, None])
async def test_real_runner_service_and_storage_obey_acquisition_result(boundary, kind, qualified):
    boundary.products.for_trade.return_value = replace(
        boundary.products.for_trade.return_value,
        quote_acquisition_usable=qualified,
        quote_acquisition_reason=BLOCKER if qualified is False else None,
    )
    first = await boundary.runtimes[kind].run()
    assert first.positions_evaluated == 1 and first.position_errors == 0
    assert first.data_problems == int(qualified is False)
    repeated = await boundary.runtimes[kind].run()
    assert repeated.positions_evaluated == 1 and repeated.position_errors == 0
    assert repeated.notifications_created == first.notifications_created == 0
    with Session(boundary.engine) as session:
        rows = list(session.scalars(select(boundary.models[kind])))
        assert len(rows) == 1
        row = rows[0]
        if qualified is False:
            assert row.outcome == ("UNAVAILABLE" if kind == "entry" else "NOT_ASSESSABLE")
            assert row.result["reasons"] == [BLOCKER]
            assert row.inputs["quote_acquisition"] == {"usable": False, "reason": BLOCKER}
            # The stored quote itself was not invalidated or replaced.
            assert row.inputs["bid"]["price"] == "1.00"
        else:
            assert row.outcome == ("BELOW_ENTRY" if kind == "entry" else "LOSS")
            assert "quote_acquisition" not in row.inputs
        assert session.scalar(select(func.count()).select_from(NotificationModel)) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["entry", "loss"])
async def test_later_qualified_command_leaves_persisted_blocker_history_intact(boundary, kind):
    value = boundary.products.for_trade.return_value
    boundary.products.for_trade.return_value = replace(
        value, quote_acquisition_usable=False, quote_acquisition_reason=BLOCKER
    )
    blocked = await boundary.runtimes[kind].run()
    assert blocked.data_problems == 1 and blocked.position_errors == 0
    boundary.products.for_trade.return_value = replace(value, quote_acquisition_usable=True)
    qualified = await boundary.runtimes[kind].run()
    assert qualified.data_problems == 0 and qualified.position_errors == 0
    with Session(boundary.engine) as session:
        rows = list(session.scalars(select(boundary.models[kind])))
        assert len(rows) == 2
        assert any(row.result["reasons"] == [BLOCKER] for row in rows)
        assert any(row.outcome in {"BELOW_ENTRY", "LOSS"} for row in rows)
        assert session.scalar(select(func.count()).select_from(NotificationModel)) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["entry", "loss"])
async def test_position_closed_during_acquisition_can_still_close_episode(boundary, kind):
    boundary.inputs[kind] = replace(boundary.inputs[kind], closed=True)
    boundary.products.for_trade.return_value = replace(
        boundary.products.for_trade.return_value,
        quote_acquisition_usable=False,
        quote_acquisition_reason=BLOCKER,
    )
    result = await boundary.runtimes[kind].run()
    assert result.positions_evaluated == 1 and result.position_errors == 0
    with Session(boundary.engine) as session:
        row = session.scalar(select(boundary.models[kind]))
        assert row.outcome == "CLOSED"
        assert "quote_acquisition" not in row.inputs


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["entry", "loss"])
async def test_explicit_rejection_without_reason_remains_not_assessable(boundary, kind):
    boundary.products.for_trade.return_value = replace(
        boundary.products.for_trade.return_value, quote_acquisition_usable=False
    )
    result = await boundary.runtimes[kind].run()
    assert result.data_problems == 1 and result.position_errors == 0
    with Session(boundary.engine) as session:
        row = session.scalar(select(boundary.models[kind]))
        assert row.result["reasons"] == ["QUOTE_ACQUISITION_NOT_USABLE"]
