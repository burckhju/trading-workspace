"""FastAPI application bootstrap and ASGI entry point."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from typing import Annotated, TypedDict

from fastapi import Depends, FastAPI, HTTPException, status

from app.core.config import Environment, Settings, get_settings
from app.core.di import ApplicationContainer, get_database_manager
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.database import DatabaseManager
from app.features.alert.api import router as alert_router
from app.features.analysis.api import router as analysis_router
from app.features.analysis.api.charts import router as charts_router
from app.features.candidate.api import router as candidate_router
from app.features.learning.api import router as learning_router
from app.features.market.api import reference_data_router, underlying_router
from app.features.market.api.chart_watchlist import router as chart_watchlist_router
from app.features.market.api.reference_market_data_router import (
    router as reference_market_data_router,
)
from app.features.market.api.top_down_router import router as top_down_reference_router
from app.features.market_data.api import router as market_data_router
from app.features.market_data.service.quote_suitability import QuotePurpose
from app.features.market_data.service.refresh import MarketDataRefreshRuntime
from app.features.market_data.service.refresh_runner import run_refresh_forever
from app.features.market_data.service.sparcero_refresh import run_sparcero_forever
from app.features.model.api import router as model_governance_router
from app.features.notification.providers.telegram import (
    TelegramDeliveryAdapter,
    TelegramDeliveryConfig,
)
from app.features.notification.service.daily_status import run_daily_status_forever
from app.features.notification.service.scanner_status import run_scanner_status_forever
from app.features.notification.service.status_formatter import TelegramStatusInput
from app.features.operational_workspace.api import (
    router as operational_workspace_router,
)
from app.features.operational_workspace.api.router import (
    WORKSPACE_ID,
    read_telegram_status_input,
)
from app.features.performance.api.router import router as performance_router
from app.features.position_monitoring.api import router as position_monitoring_router
from app.features.position_monitoring.bootstrap import build_position_monitoring_runtime
from app.features.position_monitoring.service.quote_acquisition import (
    PositionQuoteAcquisitionService,
)
from app.features.position_monitoring.service.runner import PositionMonitoringRunner
from app.features.post_trade.api import router as post_trade_router
from app.features.product.api import router as product_router
from app.features.product_selection.api import router as product_selection_router
from app.features.scanner.api import router as scanner_router
from app.features.trade_plan.api import router as trade_plan_router
from app.features.trade_position.api import router as trade_position_router
from app.features.user_preferences.api.router import router as user_preferences_router

logger = logging.getLogger(__name__)


class HealthResponse(TypedDict):
    """Contract of the technical liveness endpoint."""

    status: str


def create_application(
    settings: Settings | None = None, *, verify_startup_schema: bool = False
) -> FastAPI:
    """Create and configure the FastAPI application."""

    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)
    container = ApplicationContainer.build(resolved_settings)
    refresh_runtime = MarketDataRefreshRuntime(container)
    quote_acquisition = PositionQuoteAcquisitionService(
        container, scheduler=refresh_runtime.status
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        runner: PositionMonitoringRunner | None = None
        monitoring_task: asyncio.Task[None] | None = None
        refresh_task: asyncio.Task[None] | None = None
        sparcero_task: asyncio.Task[None] | None = None
        daily_status_task: asyncio.Task[None] | None = None
        scanner_status_task: asyncio.Task[None] | None = None
        try:
            if verify_startup_schema:
                # The Compose smoke test starts a completely empty development
                # database before its first migration. Never run workers there.
                ready = await container.database.verify_startup_schema(
                    allow_empty=(
                        resolved_settings.environment == Environment.DEVELOPMENT
                        and not resolved_settings.market_data.refresh.enabled
                        and not resolved_settings.position_monitoring.enabled
                        and not resolved_settings.market_data.sparcero.configured
                    )
                )
                if not ready:
                    logger.warning(
                        "empty_development_database_awaiting_first_migration"
                    )
                    yield
                    return
            # The runner reads the explicitly opted-in local file once per minute.
            # With no key, it performs no database or provider work.
            sparcero_task = asyncio.create_task(
                run_sparcero_forever(
                    container.database, resolved_settings.market_data.sparcero
                ),
                name="sparcero-reference-refresh",
            )
            if resolved_settings.market_data.refresh.enabled:
                refresh_task = asyncio.create_task(
                    run_refresh_forever(refresh_runtime), name="market-data-refresh"
                )
            if resolved_settings.position_monitoring.enabled:
                runtime = build_position_monitoring_runtime(
                    settings=resolved_settings,
                    database=container.database,
                    market_data=container.eodhd.adapter if container.eodhd else None,
                    products=quote_acquisition.products(QuotePurpose.INDICATIVE_RULE),
                    review_products=quote_acquisition.products(
                        quote_acquisition.default_purpose
                    ),
                    original_bid_products=quote_acquisition.products(
                        QuotePurpose.ORIGINAL_BID
                    ),
                )
                runner = PositionMonitoringRunner(
                    runtime=runtime,
                    interval_seconds=resolved_settings.position_monitoring.interval_seconds,
                )
                application.state.position_monitoring_runner = runner
                monitoring_task = asyncio.create_task(
                    runner.run_forever(),
                    name="position-monitoring",
                )
                logger.info("position_monitoring_started")
            telegram = resolved_settings.notification.telegram
            if (
                telegram.enabled
                and telegram.bot_token is not None
                and telegram.chat_id is not None
            ):
                status_adapter = TelegramDeliveryAdapter(
                    config=TelegramDeliveryConfig(
                        telegram.bot_token,
                        telegram.chat_id,
                        telegram.base_url,
                        telegram.timeout_seconds,
                    ),
                )

                async def read_status_snapshot() -> TelegramStatusInput:
                    async with container.database.session_context() as session:
                        return await read_telegram_status_input(
                            session, container, runner
                        )

                daily_status_task = asyncio.create_task(
                    run_daily_status_forever(
                        database=container.database,
                        workspace_id=WORKSPACE_ID,
                        settings=telegram,
                        adapter=status_adapter,
                        read_snapshot=read_status_snapshot,
                    ),
                    name="daily-telegram-status",
                )
                scanner_status_task = asyncio.create_task(
                    run_scanner_status_forever(
                        database=container.database,
                        workspace_id=WORKSPACE_ID,
                        settings=telegram,
                        adapter=status_adapter,
                    ),
                    name="daily-scanner-telegram-status",
                )
            logger.info(
                "application_started",
                extra={"environment": resolved_settings.environment.value},
            )
            yield
        finally:
            if scanner_status_task is not None:
                scanner_status_task.cancel()
                with suppress(asyncio.CancelledError):
                    await scanner_status_task
            if daily_status_task is not None:
                daily_status_task.cancel()
                with suppress(asyncio.CancelledError):
                    await daily_status_task
            if sparcero_task is not None:
                sparcero_task.cancel()
                with suppress(asyncio.CancelledError):
                    await sparcero_task
            if refresh_task is not None:
                refresh_task.cancel()
                with suppress(asyncio.CancelledError):
                    await refresh_task
            if runner is not None and monitoring_task is not None:
                runner.stop()
                await monitoring_task
                logger.info("position_monitoring_stopped")
            await container.close()
            logger.info("application_stopped")

    documentation_url = "/docs" if resolved_settings.documentation_enabled else None
    openapi_url = "/openapi.json" if resolved_settings.documentation_enabled else None

    application = FastAPI(
        title=resolved_settings.application_name,
        debug=resolved_settings.debug,
        docs_url=documentation_url,
        redoc_url=None,
        openapi_url=openapi_url,
        lifespan=lifespan,
    )
    application.state.container = container
    application.state.market_data_refresh = refresh_runtime
    application.state.position_quote_acquisition = quote_acquisition
    application.state.position_monitoring_runner = None
    application.add_middleware(RequestContextMiddleware)
    register_exception_handlers(application)
    application.include_router(underlying_router)
    application.include_router(reference_data_router)
    application.include_router(top_down_reference_router)
    application.include_router(reference_market_data_router)
    application.include_router(market_data_router)
    application.include_router(product_router)
    application.include_router(product_selection_router)
    application.include_router(analysis_router)
    application.include_router(charts_router)
    application.include_router(chart_watchlist_router)
    application.include_router(candidate_router)
    application.include_router(scanner_router)
    application.include_router(trade_plan_router)
    application.include_router(trade_position_router)
    application.include_router(position_monitoring_router)
    application.include_router(alert_router)
    application.include_router(post_trade_router)
    application.include_router(operational_workspace_router)
    application.include_router(performance_router)
    application.include_router(learning_router)
    application.include_router(model_governance_router)
    application.include_router(user_preferences_router)

    @application.get(
        "/health",
        response_model=None,
        include_in_schema=False,
        tags=["technical"],
    )
    async def health() -> HealthResponse:
        return {"status": "ok"}

    @application.get(
        "/health/ready",
        response_model=None,
        include_in_schema=False,
        tags=["technical"],
    )
    async def readiness(
        database: Annotated[
            DatabaseManager,
            Depends(get_database_manager),
        ],
    ) -> HealthResponse:
        try:
            await database.ping()
        except Exception as error:
            logger.warning("database_readiness_failed", exc_info=error)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database is unavailable",
            ) from error
        return {"status": "ready"}

    return application


app = create_application(verify_startup_schema=True)
