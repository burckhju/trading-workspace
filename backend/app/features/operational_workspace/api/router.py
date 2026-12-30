"""Read-only operational workspace endpoints."""

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.di import ApplicationContainer, get_container
from app.database.dependencies import get_database_session
from app.features.market_data.service.saved_daily_prices import SavedDailyPriceReader
from app.features.notification.service.daily_change import DailyPriceChange, read_daily_changes
from app.features.notification.service.daily_status import DailyStatusDelivery, latest_daily_status
from app.features.notification.service.status_formatter import (
    TelegramStatusInput,
    format_status_preview,
)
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
from app.features.position_monitoring.service.runner import PositionMonitoringRunner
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
    return await read_operational_positions(
        session, container, getattr(request.app.state, "position_monitoring_runner", None)
    )


async def read_operational_positions(
    session: AsyncSession,
    container: ApplicationContainer,
    runner: PositionMonitoringRunner | None,
    *,
    daily_changes: dict[UUID, DailyPriceChange] | None = None,
) -> OperationalPositionsResponse:
    """The same passive workspace view consumed by HTTP and the optional status worker."""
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
        runner,
        valuations,
    )
    positions = [
        OperationalPositionResponse(**asdict(item), rule_checks=checks.get(item.trade_id, ()))
        for item in snapshots
    ]
    await add_product_dates(session, positions, workspace_id=WORKSPACE_ID)
    snapshot = OperationalPositionsResponse(generated_at=datetime.now(UTC), positions=positions)
    if daily_changes is not None:
        daily_changes.update(await read_daily_changes(session, WORKSPACE_ID, snapshot, valuations))
    return snapshot


async def read_telegram_status_input(
    session: AsyncSession,
    container: ApplicationContainer,
    runner: PositionMonitoringRunner | None,
) -> TelegramStatusInput:
    changes: dict[UUID, DailyPriceChange] = {}
    snapshot = await read_operational_positions(session, container, runner, daily_changes=changes)
    return TelegramStatusInput(snapshot, changes)


@router.get("/telegram-status-preview", response_class=PlainTextResponse)
async def get_telegram_status_preview(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_database_session)],
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> PlainTextResponse:
    """Preview the private aggregate status over the passive depot read; never send."""
    data = await read_telegram_status_input(
        session, container, getattr(request.app.state, "position_monitoring_runner", None)
    )
    return PlainTextResponse(format_status_preview(data.snapshot, data.changes))


@router.get("/telegram-status-delivery")
async def get_telegram_status_delivery(
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> dict[str, bool | DailyStatusDelivery | None]:
    """Read the opted-in daily lane separately from business alerts; no external send."""
    return {
        "enabled": container.settings.notification.telegram.daily_status_opted_in,
        "last": await latest_daily_status(container.database, WORKSPACE_ID),
    }
