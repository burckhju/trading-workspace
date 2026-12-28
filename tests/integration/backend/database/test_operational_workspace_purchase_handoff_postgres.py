"""PostgreSQL regression for purchase handoff and alert relevance through real sales."""

from __future__ import annotations

import importlib
import os
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.features.alert.domain.models import AlertStatus
from app.features.alert.persistence.models import AlertModel
from app.features.alert.persistence.read_repository import SqlAlchemyAlertReadRepository
from app.features.market.domain.enums import UnderlyingType
from app.features.market_data.persistence.position_quote_source import (
    PositionQuoteSourceSelectionRepository,
)
from app.features.market_data.service.position_quote_source import PositionQuoteSourceSelector
from app.features.operational_workspace.service.position_snapshot import (
    OperationalPositionSnapshotService,
)
from app.features.operational_workspace.service.read_model import OperationalWorkspaceReadModel
from app.features.trade_plan.service.execution_overview import read_execution_overviews
from app.features.trade_position.persistence.unit_of_work import SqlAlchemyTradePositionUnitOfWork
from app.features.trade_position.service.application import TradePositionService
from app.features.trade_position.service.cancellation import TradeCancellationService
from app.features.trade_position.service.resolvers import SqlAlchemyWorkspaceSelectionResolver

# The API package exports an APIRouter under this name, not the module containing
# the workspace constant and query function exercised by this integration test.
overview_router = importlib.import_module("app.features.trade_plan.api.overview_router")


def _test_database_url() -> str:
    url = os.environ.get("TRADING_WORKSPACE_TEST_DATABASE_URL", "")
    if not url:
        pytest.skip("TRADING_WORKSPACE_TEST_DATABASE_URL is not configured")
    if url.split("?", 1)[0].rsplit("/", 1)[-1] != "trading_workspace_test":
        pytest.fail(
            "Operational Workspace handoff test may run only against trading_workspace_test"
        )
    return url


@pytest.mark.asyncio
async def test_purchase_consumes_current_selection_and_never_reopens_initial_buy(
    monkeypatch,
) -> None:
    engine = create_async_engine(_test_database_url())
    workspace_id = uuid4()
    underlying_id = uuid4()
    issuer_id = uuid4()
    warrant_id = uuid4()
    terms_id = uuid4()
    listing_id = uuid4()
    trade_plan_id = uuid4()
    trade_plan_version_id = uuid4()
    old_run_id = uuid4()
    current_run_id = uuid4()
    old_evaluation_id = uuid4()
    current_evaluation_id = uuid4()
    old_selection_id = uuid4()
    current_selection_id = uuid4()
    actor = uuid4()
    recording_started_at = datetime.now(UTC)
    # Executions and alerts are historical; recorded_at remains the real capture time.
    # An old, unreviewed breach must still be actionable while its position is open.
    now = recording_started_at - timedelta(days=31)

    async with engine.connect() as connection:
        outer_transaction = await connection.begin()
        try:
            venue_id = await connection.scalar(
                text("SELECT id FROM trading_venues ORDER BY id LIMIT 1")
            )
            currency_code = await connection.scalar(
                text("SELECT code FROM currencies ORDER BY code LIMIT 1")
            )
            assert venue_id is not None
            assert currency_code is not None

            await connection.execute(
                text("INSERT INTO workspaces (id, name, created_at) VALUES (:id, :name, :now)"),
                {"id": workspace_id, "name": "Workspace purchase handoff", "now": now},
            )
            await connection.execute(
                text(
                    "INSERT INTO underlyings "
                    "(id, workspace_id, type, name, isin, wkn, lifecycle_status, quality_status, "
                    "version, created_at, updated_at, data_origin) VALUES "
                    "(:id, :workspace_id, :underlying_type, :name, NULL, NULL, "
                    "'ACTIVE', 'VERIFIED', "
                    "1, :now, :now, 'MANUAL')"
                ),
                {
                    "id": underlying_id,
                    "workspace_id": workspace_id,
                    "underlying_type": UnderlyingType.STOCK.value,
                    "name": "Handoff Underlying",
                    "now": now,
                },
            )
            await connection.execute(
                text(
                    "INSERT INTO issuers "
                    "(id, legal_name, display_name, country_code, lei, is_active, version, "
                    "created_at, updated_at) VALUES "
                    "(:id, :legal_name, :display_name, 'DE', NULL, true, 1, :now, :now)"
                ),
                {
                    "id": issuer_id,
                    "legal_name": f"Handoff Issuer {issuer_id}",
                    "display_name": "Handoff Issuer",
                    "now": now,
                },
            )
            await connection.execute(
                text(
                    "INSERT INTO warrants "
                    "(id, workspace_id, issuer_id, underlying_id, product_family, display_name, "
                    "isin, wkn, lifecycle_status, version, created_at, updated_at) VALUES "
                    "(:id, :workspace_id, :issuer_id, :underlying_id, 'WARRANT', :display_name, "
                    "NULL, NULL, 'ACTIVE', 1, :now, :now)"
                ),
                {
                    "id": warrant_id,
                    "workspace_id": workspace_id,
                    "issuer_id": issuer_id,
                    "underlying_id": underlying_id,
                    "display_name": "Handoff Warrant",
                    "now": now,
                },
            )
            await connection.execute(
                text(
                    "INSERT INTO warrant_terms_versions "
                    "(id, warrant_id, version_no, effective_from, effective_to, option_direction, "
                    "strike, maturity_date, ratio, created_at) VALUES "
                    "(:id, :warrant_id, 1, :now, NULL, 'CALL', 100, :maturity_date, 0.1, :now)"
                ),
                {
                    "id": terms_id,
                    "warrant_id": warrant_id,
                    "maturity_date": date(now.year + 1, 12, 31),
                    "now": now,
                },
            )
            await connection.execute(
                text(
                    "INSERT INTO warrant_listings "
                    "(id, workspace_id, warrant_id, trading_venue_id, symbol, "
                    "quotation_currency_code, lifecycle_status, version, created_at, updated_at) "
                    "VALUES (:id, :workspace_id, :warrant_id, :venue_id, :symbol, "
                    ":currency_code, 'ACTIVE', 1, :now, :now)"
                ),
                {
                    "id": listing_id,
                    "workspace_id": workspace_id,
                    "warrant_id": warrant_id,
                    "venue_id": venue_id,
                    "symbol": f"HANDOFF-{str(warrant_id)[:8]}",
                    "currency_code": currency_code,
                    "now": now,
                },
            )
            await connection.execute(
                text(
                    "INSERT INTO trade_plans "
                    "(id, workspace_id, underlying_id, warrant_id, origin_type, candidate_id, "
                    "candidate_evaluation_id, created_at, created_by) VALUES "
                    "(:id, :workspace_id, :underlying_id, :warrant_id, 'MANUAL', "
                    "NULL, NULL, :now, 'test')"
                ),
                {
                    "id": trade_plan_id,
                    "warrant_id": warrant_id,
                    "workspace_id": workspace_id,
                    "underlying_id": underlying_id,
                    "now": now,
                },
            )
            await connection.execute(
                text(
                    "INSERT INTO trade_plan_versions "
                    "(id, trade_plan_id, version, direction, thesis, entry_type, "
                    "entry_currency, "
                    "entry_price, risk_thesis, status, created_at, created_by) VALUES "
                    "(:id, :trade_plan_id, 1, 'LONG', 'Handoff thesis', 'PRICE', :currency_code, "
                    "100, 'Handoff risk', 'APPROVED', :now, 'test')"
                ),
                {
                    "id": trade_plan_version_id,
                    "trade_plan_id": trade_plan_id,
                    "currency_code": currency_code,
                    "now": now,
                },
            )

            for run_id, evaluation_id, selection_id, offset in (
                (old_run_id, old_evaluation_id, old_selection_id, 10),
                (current_run_id, current_evaluation_id, current_selection_id, 2),
            ):
                selected_at = now - timedelta(minutes=offset)
                await connection.execute(
                    text(
                        "INSERT INTO product_selection_runs "
                        "(id, workspace_id, trade_plan_id, trade_plan_version_id, "
                        "trade_plan_version_status, underlying_id, evaluated_at, "
                        "universe_model_id, universe_model_version, eligibility_model_id, "
                        "eligibility_model_version, evaluation_model_id, evaluation_model_version, "
                        "created_at, created_by) "
                        "VALUES (:id, :workspace_id, :trade_plan_id, :trade_plan_version_id, "
                        "'APPROVED', :underlying_id, :evaluated_at, 'FT008', '1', 'FT008', '1', "
                        "'FT008', '1', :evaluated_at, :actor)"
                    ),
                    {
                        "id": run_id,
                        "workspace_id": workspace_id,
                        "trade_plan_id": trade_plan_id,
                        "trade_plan_version_id": trade_plan_version_id,
                        "underlying_id": underlying_id,
                        "evaluated_at": selected_at - timedelta(minutes=1),
                        "actor": actor,
                    },
                )
                await connection.execute(
                    text(
                        "INSERT INTO product_evaluations "
                        "(id, run_id, warrant_id, warrant_terms_version_id, warrant_listing_id, "
                        "evaluated_at, eligibility_model_id, eligibility_model_version, "
                        "evaluation_model_id, evaluation_model_version, eligibility_status) VALUES "
                        "(:id, :run_id, :warrant_id, :terms_id, :listing_id, :evaluated_at, "
                        "'FT008', '1', 'FT008', '1', 'ELIGIBLE')"
                    ),
                    {
                        "id": evaluation_id,
                        "run_id": run_id,
                        "warrant_id": warrant_id,
                        "terms_id": terms_id,
                        "listing_id": listing_id,
                        "evaluated_at": selected_at - timedelta(minutes=1),
                    },
                )
                await connection.execute(
                    text(
                        "INSERT INTO product_selections "
                        "(id, run_id, product_evaluation_id, selected_at, selected_by, rationale) "
                        "VALUES (:id, :run_id, :evaluation_id, :selected_at, :actor, :rationale)"
                    ),
                    {
                        "id": selection_id,
                        "run_id": run_id,
                        "evaluation_id": evaluation_id,
                        "selected_at": selected_at,
                        "actor": actor,
                        "rationale": f"Selection {offset}",
                    },
                )

            session_factory = async_sessionmaker(
                bind=connection,
                class_=AsyncSession,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )
            async with session_factory() as session:
                monkeypatch.setattr(overview_router, "WORKSPACE_ID", workspace_id)
                (overview,) = await overview_router.list_trade_plans(session=session)
                assert overview.underlying_name == "Handoff Underlying"
                assert overview.selected_product.run_id == current_run_id
                assert overview.selected_product.warrant_id == warrant_id
                assert overview.selected_product.display_name == "Handoff Warrant"
                assert overview.selected_product.run_id != old_run_id
                assert overview.execution.status == "NOT_STARTED"
                assert overview.execution.trades == ()
                workspace = OperationalWorkspaceReadModel(session)
                # Legacy evidence remains readable, even when it cannot authorize a new BUY.
                resolver = SqlAlchemyWorkspaceSelectionResolver(session)
                async with session.begin_nested() as legacy:
                    await session.execute(
                        text("UPDATE trade_plans SET warrant_id = NULL WHERE id = :id"),
                        {"id": trade_plan_id},
                    )
                    assert await workspace._initial_purchase_actions(workspace_id) == []
                    historical = await resolver.resolve(
                        workspace_id, current_selection_id, for_capture=False
                    )
                    assert historical is not None and historical.product_id == warrant_id
                    with pytest.raises(ValueError, match="Planschein"):
                        await resolver.resolve(workspace_id, current_selection_id)
                    await legacy.rollback()
                before = await workspace._initial_purchase_actions(workspace_id)
                assert [action.resource_id for action in before] == [current_selection_id]
                assert before[0].product_id == warrant_id
                (named_buy,) = await workspace._with_product_names(
                    before, workspace_id=workspace_id
                )
                assert named_buy.product_name == "Handoff Warrant"
                assert named_buy.product_isin is None and named_buy.product_wkn is None

                service = TradePositionService(
                    uow=SqlAlchemyTradePositionUnitOfWork(session),
                    workspace_selections=SqlAlchemyWorkspaceSelectionResolver(session),
                    quote_source_selector=PositionQuoteSourceSelector(
                        PositionQuoteSourceSelectionRepository(session),
                        (),
                    ),
                )
                trade, execution, position = await service.record_initial_purchase(
                    workspace_id=workspace_id,
                    product_selection_id=current_selection_id,
                    quantity=10,
                    price_per_unit=Decimal("2.40"),
                    executed_at=now,
                    actor=actor,
                )

                assert trade.product_selection_id == current_selection_id
                assert trade.product_evaluation_id == current_evaluation_id
                assert execution.trade_id == trade.id
                assert execution.executed_at == now
                assert recording_started_at <= execution.recorded_at <= datetime.now(UTC)
                assert position.trade_id == trade.id
                assert position.open_quantity == 10
                assert not position.is_closed
                (started,) = await overview_router.list_trade_plans(session=session)
                assert started.status.value == "APPROVED"
                assert started.execution.status == "OPEN"
                assert started.execution.current_version_status == "OPEN"
                (linked,) = started.execution.trades
                assert linked.trade_id == trade.id
                assert linked.product_id == warrant_id
                assert linked.product_name == "Handoff Warrant"
                assert linked.purchased_at == now
                assert linked.open_quantity == 10
                assert linked.plan_version == 1
                assert linked.opening_plan_timing == "APPROVAL_MISSING"
                assert linked.purchased_at != execution.recorded_at
                assert started.model_dump(mode="json")["execution"]["status"] == "OPEN"

                (snapshot,) = await OperationalPositionSnapshotService(
                    session,
                    health_reader=AsyncMock(return_value=None),
                    valuation_reader=AsyncMock(return_value=None),
                ).list_positions(workspace_id=workspace_id)
                assert snapshot.product_name == "Handoff Warrant"
                assert snapshot.underlying_name == "Handoff Underlying"
                assert snapshot.product_isin is None and snapshot.product_wkn is None

                after_buy = await workspace._initial_purchase_actions(workspace_id)
                assert after_buy == []
                # The same economic purchase through the direct plan path has no selection ID.
                # It must still consume the outstanding task for exactly this bound version.
                async with session.begin_nested() as direct:
                    await session.execute(
                        text(
                            "UPDATE trades SET origin='WORKSPACE_PLAN', "
                            "product_selection_id=NULL, product_evaluation_id=NULL WHERE id=:id"
                        ),
                        {"id": trade.id},
                    )
                    assert await workspace._initial_purchase_actions(workspace_id) == []
                    await session.execute(
                        text(
                            "UPDATE trades SET cancelled_at=:now, cancelled_by=:actor, "
                            "cancellation_reason='Synthetic duplicate' WHERE id=:id"
                        ),
                        {"id": trade.id, "actor": actor, "now": now},
                    )
                    assert await workspace._initial_purchase_actions(workspace_id) == before
                    await direct.rollback()
                open_actions = await workspace._open_position_actions(workspace_id)
                assert [action.resource_id for action in open_actions] == [trade.id]
                assert [action.action_type for action in open_actions] == [
                    "OPEN_POSITION_MANAGEMENT"
                ]

                def stop_alert(
                    trade_id: UUID,
                    position_id: UUID,
                    status: AlertStatus = AlertStatus.OPEN,
                ) -> AlertModel:
                    detected_at = now + timedelta(seconds=10)
                    return AlertModel(
                        id=uuid4(),
                        trade_id=trade_id,
                        position_id=position_id,
                        alert_type="STOP_REACHED",
                        severity="WARNING",
                        rule_key="CURRENT_STOP",
                        reason="observed_value=1.90 <= threshold=2.00",
                        observed_value=Decimal("1.90"),
                        threshold_value=Decimal("2.00"),
                        market_data_observed_at=detected_at,
                        detected_at=detected_at,
                        status=status.value,
                        resolved_at=(detected_at if status is AlertStatus.RESOLVED else None),
                        invalidated_at=(detected_at if status is AlertStatus.INVALIDATED else None),
                        invalidation_reason=(
                            "LEGACY_RULE_PRICE_BASIS_UNCONFIRMED"
                            if status is AlertStatus.INVALIDATED
                            else None
                        ),
                        price_context=(
                            None
                            if status is AlertStatus.INVALIDATED
                            else {
                                "basis": "WARRANT",
                                "instrument_id": str(warrant_id),
                                "currency": currency_code,
                                "price_type": "BID",
                            }
                        ),
                    )

                alerts = {
                    status: stop_alert(trade.id, position.id, status) for status in AlertStatus
                }
                session.add_all(alerts.values())
                await session.flush()
                alert_reader = SqlAlchemyAlertReadRepository(session)
                original_history = {
                    item.id: item for item in await alert_reader.list_for_trade(trade.id)
                }
                assert {item.status for item in original_history.values()} == set(AlertStatus)
                old_open_alert_id = alerts[AlertStatus.OPEN].id
                assert original_history[old_open_alert_id].detected_at < (
                    recording_started_at - timedelta(days=30)
                )
                assert [
                    action.resource_id for action in await workspace._alert_actions(workspace_id)
                ] == [old_open_alert_id]
                assert await workspace._alert_actions(uuid4()) == []

                # A partial sale keeps the purchase progress open.
                await service.record_sale(
                    workspace_id=workspace_id,
                    trade_id=trade.id,
                    quantity=4,
                    price_per_unit=Decimal("2.50"),
                    executed_at=now + timedelta(seconds=30),
                    actor=actor,
                )
                (partial,) = await overview_router.list_trade_plans(session=session)
                assert partial.execution.status == "OPEN"
                assert partial.execution.trades[0].open_quantity == 6
                assert [
                    action.resource_id for action in await workspace._alert_actions(workspace_id)
                ] == [old_open_alert_id]

                sale, closed = await service.record_sale(
                    workspace_id=workspace_id,
                    trade_id=trade.id,
                    quantity=6,
                    price_per_unit=Decimal("2.60"),
                    executed_at=now + timedelta(minutes=1),
                    actor=actor,
                )
                assert sale.executed_at == now + timedelta(minutes=1)
                assert recording_started_at <= sale.recorded_at <= datetime.now(UTC)
                assert closed.is_closed
                assert closed.open_quantity == 0
                (finished,) = await overview_router.list_trade_plans(session=session)
                assert finished.execution.status == "CLOSED"
                assert finished.execution.trades[0].closed_at == sale.executed_at

                after_close = await workspace._initial_purchase_actions(workspace_id)
                assert after_close == []
                assert await workspace._alert_actions(workspace_id) == []
                session.expire_all()
                assert {
                    item.id: item for item in await alert_reader.list_for_trade(trade.id)
                } == original_history
                # A new plan version must not inherit the previous version's selection.
                new_version_id = uuid4()
                await session.execute(
                    text(
                        "INSERT INTO trade_plan_versions "
                        "(id, trade_plan_id, version, direction, thesis, entry_type, "
                        "entry_currency, "
                        "entry_price, risk_thesis, status, created_at, created_by) VALUES "
                        "(:id, :plan, 2, 'LONG', 'New version', 'PRICE', :currency, "
                        "100, 'risk', 'APPROVED', :now, 'test')"
                    ),
                    {
                        "id": new_version_id,
                        "plan": trade_plan_id,
                        "currency": currency_code,
                        "now": now,
                    },
                )
                (new_overview,) = await overview_router.list_trade_plans(session=session)
                assert new_overview.latest_version_id == new_version_id
                assert new_overview.selected_product is None
                assert new_overview.execution.status == "CLOSED"
                assert new_overview.execution.current_version_status == "NOT_STARTED"
                assert (
                    new_overview.execution.trades[0].trade_plan_version_id == trade_plan_version_id
                )

                # Explicit older-version provenance is retained for a later purchase too.
                second, _, second_position = await service.record_initial_purchase(
                    workspace_id=workspace_id,
                    product_selection_id=old_selection_id,
                    quantity=3,
                    price_per_unit=Decimal("2.00"),
                    executed_at=now,
                    actor=actor,
                )
                # Another open position in the same product cannot revive the old breach.
                assert second.product_id == trade.product_id
                assert second_position.id != position.id
                assert await workspace._alert_actions(workspace_id) == []
                second_alert = stop_alert(second.id, second_position.id)
                second_alert_id = second_alert.id
                session.add(second_alert)
                await session.flush()
                assert [
                    action.resource_id for action in await workspace._alert_actions(workspace_id)
                ] == [second_alert_id]
                cancellation = TradeCancellationService(session)
                preview = await cancellation.preview(workspace_id, second.id)
                assert preview["can_cancel"]
                await cancellation.cancel(
                    workspace_id=workspace_id,
                    trade_id=second.id,
                    expected_product_id=warrant_id,
                    expected_state_token=preview["state_token"],
                    reason="Synthetic duplicate entry",
                    actor=actor,
                )
                (cancelled,) = await overview_router.list_trade_plans(session=session)
                assert cancelled.execution.status == "CLOSED"
                assert {t.status for t in cancelled.execution.trades} == {"CLOSED", "CANCELLED"}
                assert cancelled.execution.current_version_status == "NOT_STARTED"
                assert await workspace._alert_actions(workspace_id) == []
                session.expire_all()
                (cancelled_alert,) = await alert_reader.list_for_trade(second.id)
                assert cancelled_alert.id == second_alert_id
                assert cancelled_alert.status is AlertStatus.RESOLVED
                assert {
                    item.id: item for item in await alert_reader.list_for_trade(trade.id)
                } == original_history

                # The exact workspace boundary must not leak even when plan ids are supplied.
                isolated = await read_execution_overviews(
                    session,
                    workspace_id=uuid4(),
                    current_versions={trade_plan_id: new_version_id},
                )
                assert isolated[trade_plan_id].status == "NOT_STARTED"
                assert isolated[trade_plan_id].trades == ()
        finally:
            await outer_transaction.rollback()
    await engine.dispose()
