"""Read-only operational workspace endpoints."""

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.di import ApplicationContainer, get_container
from app.database.dependencies import get_database_session
from app.features.market_data.service.saved_daily_prices import SavedDailyPriceReader
from app.features.operational_workspace.api.dtos import (
    OperationalActionResponse,
    OperationalPositionResponse,
    OperationalPositionsResponse,
    OperationalWorkspaceResponse,
)
from app.features.operational_workspace.api.product_dates import add_product_dates
from app.features.operational_workspace.service import OperationalWorkspaceReadModel
from app.features.operational_workspace.service.position_snapshot import (
    OperationalPositionSnapshotService,
)
from app.features.operational_workspace.service.prioritization import prioritize_position_monitoring
from app.features.operational_workspace.service.rule_summary import read_rule_summaries
from app.features.position_monitoring.service.health import PositionMonitoringHealthService
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuationService,
)
from app.features.position_monitoring.service.quote_runtime import build_warrant_quote_resolver
from app.features.position_monitoring.service.rule_prices import CycleProductValuations
from app.features.position_monitoring.service.sparcero_valuation import DisplayProductValuations

router = APIRouter(prefix="/api/v1/operational-workspace", tags=["operational-workspace"])

WORKSPACE_ID = UUID("00000000-0000-4000-8000-000000000001")


def _health_service(container: ApplicationContainer) -> PositionMonitoringHealthService:
    return PositionMonitoringHealthService(
        database=container.database,
        market_data=SavedDailyPriceReader(container.database),
        max_completed_price_age_days=(
            container.settings.position_monitoring.max_completed_price_age_days
        ),
    )


def _valuation_service(container: ApplicationContainer) -> DisplayProductValuations:
    return DisplayProductValuations(
        ProductPositionValuationService(
            database=container.database,
            quote_resolver=build_warrant_quote_resolver(container, stored_only=True),
        ),
        container.database,
        enabled=container.settings.market_data.sparcero.configured,
    )


@router.get("/actions", response_model=OperationalWorkspaceResponse)
async def list_operational_actions(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_database_session)],
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> OperationalWorkspaceResponse:
    actions = await OperationalWorkspaceReadModel(session).list_actions(workspace_id=WORKSPACE_ID)
    valuations = CycleProductValuations(_valuation_service(container))
    actions = await prioritize_position_monitoring(
        actions,
        health_reader=_health_service(container).for_trade,
        valuation_reader=valuations.for_trade,
    )
    checks = await read_rule_summaries(
        session,
        WORKSPACE_ID,
        container,
        getattr(request.app.state, "position_monitoring_runner", None),
        valuations,
    )
    return OperationalWorkspaceResponse(
        generated_at=datetime.now(UTC),
        actions=[
            OperationalActionResponse(
                **asdict(action),
                rule_checks=(
                    checks.get(action.resource_id, ())
                    if action.action_type in {"POSITION_DATA_HEALTH", "OPEN_POSITION_MANAGEMENT"}
                    else ()
                ),
            )
            for action in actions
        ],
    )


@router.get("/positions", response_model=OperationalPositionsResponse)
async def list_operational_positions(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_database_session)],
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> OperationalPositionsResponse:
    valuations = CycleProductValuations(_valuation_service(container))
    service = OperationalPositionSnapshotService(
        session,
        health_reader=_health_service(container).for_trade,
        valuation_reader=valuations.for_trade,
    )
    snapshots = await service.list_positions(workspace_id=WORKSPACE_ID)
    if not snapshots:
        return OperationalPositionsResponse(generated_at=datetime.now(UTC), positions=[])
    checks = await read_rule_summaries(
        session,
        WORKSPACE_ID,
        container,
        getattr(request.app.state, "position_monitoring_runner", None),
        valuations,
    )
    positions = [
        OperationalPositionResponse(**asdict(item), rule_checks=checks.get(item.trade_id, ()))
        for item in snapshots
    ]
    await add_product_dates(session, positions, workspace_id=WORKSPACE_ID)
    return OperationalPositionsResponse(
        generated_at=datetime.now(UTC),
        positions=positions,
    )
