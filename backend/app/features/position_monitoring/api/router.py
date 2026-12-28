from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.core.di import ApplicationContainer, get_container
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.service.saved_daily_prices import SavedDailyPriceReader
from app.features.position_monitoring.api.dtos import (
    DynamicStopResponse,
    MonitoringRuntimeStatusResponse,
    PositionAlertProjectionResponse,
    PositionAnalyticsResponse,
    PositionMonitoringHealthResponse,
    PositionPhaseResponse,
    PositionScoreResponse,
    ProductPositionValuationResponse,
    QuoteSourceAttemptResponse,
    StuttgartDelayedSourceHealthResponse,
    VontobelMarketsSourceHealthResponse,
)
from app.features.position_monitoring.api.iv import router as iv_router
from app.features.position_monitoring.api.quote_acquisition import (
    router as quote_acquisition_router,
)
from app.features.position_monitoring.api.risk import router as risk_router
from app.features.position_monitoring.service.alert_projection import (
    PositionAlertProjectionService,
)
from app.features.position_monitoring.service.dynamic_stop import DynamicStopService
from app.features.position_monitoring.service.health import (
    PositionMonitoringHealthService,
)
from app.features.position_monitoring.service.phase_engine import PositionPhaseService
from app.features.position_monitoring.service.position_analytics import (
    PositionAwareAnalyticsService,
)
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuationService,
)
from app.features.position_monitoring.service.quote_runtime import (
    build_warrant_quote_resolver,
)
from app.features.position_monitoring.service.runner import PositionMonitoringRunner
from app.features.position_monitoring.service.score_engine import PositionScoreService
from app.features.position_monitoring.service.source_diagnostics import (
    get_stuttgart_delayed_source_health,
    get_vontobel_markets_source_health,
)

router = APIRouter(prefix="/api/v1/position-monitoring", tags=["position-monitoring"])
router.include_router(iv_router)
router.include_router(quote_acquisition_router)


@router.get("/runtime/status", response_model=MonitoringRuntimeStatusResponse)
async def get_monitoring_runtime_status(
    request: Request,
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> MonitoringRuntimeStatusResponse:
    """Read this process's scheduler evidence; never run monitoring or delivery."""
    runner = getattr(request.app.state, "position_monitoring_runner", None)
    values = runner.status() if isinstance(runner, PositionMonitoringRunner) else {}
    return MonitoringRuntimeStatusResponse(
        enabled=container.settings.position_monitoring.enabled,
        review_scope=container.settings.position_monitoring.review_scope,
        review_rule_version=(
            "indicative-entry-review-v2"
            if container.settings.position_monitoring.review_scope == "INDICATIVE_ENTRY_V2"
            else "indicative-entry-review-v1"
        ),
        review_notifications_enabled=(
            container.settings.position_monitoring.review_notifications_enabled
        ),
        hebeltrader_scope=container.settings.position_monitoring.hebeltrader_scope,
        interval_seconds=container.settings.position_monitoring.interval_seconds,
        parallel_positions=container.settings.position_monitoring.parallel_positions,
        telegram_enabled=container.settings.notification.telegram.enabled,
        telegram_configured=bool(
            container.settings.notification.telegram.bot_token
            and container.settings.notification.telegram.chat_id
        ),
        **values,
    )


def _health_service(container: ApplicationContainer) -> PositionMonitoringHealthService:
    return PositionMonitoringHealthService(
        database=container.database,
        market_data=SavedDailyPriceReader(container.database),
        max_completed_price_age_days=(
            container.settings.position_monitoring.max_completed_price_age_days
        ),
    )


def _analytics_service(
    container: ApplicationContainer,
) -> PositionAwareAnalyticsService:
    return PositionAwareAnalyticsService(
        database=container.database,
        monitoring_health=_health_service(container),
    )


def _dynamic_stop_service(container: ApplicationContainer) -> DynamicStopService:
    analytics = _analytics_service(container)
    return DynamicStopService(
        database=container.database,
        position_analytics=analytics,
        phase_service=PositionPhaseService(
            database=container.database,
            position_analytics=analytics,
        ),
        score_service=PositionScoreService(
            database=container.database,
            position_analytics=analytics,
        ),
    )


@router.get(
    "/quote-sources/stuttgart-delayed/health",
    response_model=StuttgartDelayedSourceHealthResponse,
)
async def get_stuttgart_delayed_health(
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> StuttgartDelayedSourceHealthResponse:
    value = get_stuttgart_delayed_source_health(container.settings.market_data.stuttgart_delayed)
    return StuttgartDelayedSourceHealthResponse(
        status=value.status,
        reason=value.reason,
        enabled=value.enabled,
        source_mode=value.source_mode,
        schema_version=value.schema_version,
        local_directory=value.local_directory,
        latest_file=value.latest_file,
        latest_file_timestamp=value.latest_file_timestamp,
        file_count=value.file_count,
    )


@router.get(
    "/quote-sources/vontobel-markets/health",
    response_model=VontobelMarketsSourceHealthResponse,
)
async def get_vontobel_markets_health(
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> VontobelMarketsSourceHealthResponse:
    value = get_vontobel_markets_source_health(container.settings.market_data.vontobel_markets)
    return VontobelMarketsSourceHealthResponse.model_validate(value, from_attributes=True)


@router.get(
    "/trades/{trade_id}/health",
    response_model=PositionMonitoringHealthResponse,
)
async def get_trade_monitoring_health(
    trade_id: UUID,
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> PositionMonitoringHealthResponse:
    """Return provider-neutral monitoring data health without mutating alert state."""

    value = await _health_service(container).for_trade(trade_id)
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No open position is available for monitoring",
        )
    return PositionMonitoringHealthResponse.model_validate(value, from_attributes=True)


@router.get(
    "/trades/{trade_id}/analytics",
    response_model=PositionAnalyticsResponse,
)
async def get_trade_position_analytics(
    trade_id: UUID,
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> PositionAnalyticsResponse:
    """Return deterministic analysis-backed analytics projected into position context."""

    value = await _analytics_service(container).for_trade(trade_id)
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No open position is available for position analytics",
        )
    return PositionAnalyticsResponse(
        trade_id=value.trade_id,
        position_id=value.position_id,
        entry_executed_at=value.entry_executed_at,
        highest_high_since_entry=value.highest_high_since_entry,
        analysis_run_id=value.analysis_run_id,
        market_data_observed_at=value.market_data_observed_at,
        quality_status=value.quality_status,
        reason=value.reason,
        sessions_since_entry=value.sessions_since_entry,
    )


@router.get(
    "/trades/{trade_id}/phase",
    response_model=PositionPhaseResponse,
)
async def get_trade_position_phase(
    trade_id: UUID,
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> PositionPhaseResponse:
    """Return the deterministic read-only position phase projection."""

    service = PositionPhaseService(
        database=container.database,
        position_analytics=_analytics_service(container),
    )
    value = await service.for_trade(trade_id)
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No open position is available for phase classification",
        )
    return PositionPhaseResponse(
        trade_id=value.trade_id,
        position_id=value.position_id,
        phase=value.phase,
        quality_status=value.quality_status,
        reason=value.reason,
        policy_version=value.policy_version,
        analysis_run_id=value.analysis_run_id,
        sessions_since_entry=value.sessions_since_entry,
    )


@router.get(
    "/trades/{trade_id}/scores",
    response_model=PositionScoreResponse,
)
async def get_trade_position_scores(
    trade_id: UUID,
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> PositionScoreResponse:
    """Return deterministic explainable TrendScore and PeakScore projections."""

    service = PositionScoreService(
        database=container.database,
        position_analytics=_analytics_service(container),
    )
    value = await service.for_trade(trade_id)
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No open position is available for score projection",
        )
    return PositionScoreResponse(
        trade_id=value.trade_id,
        position_id=value.position_id,
        trend_score=value.trend_score,
        peak_score=value.peak_score,
        trend_components=value.trend_components,
        peak_components=value.peak_components,
        quality_status=value.quality_status,
        reason=value.reason,
        policy_version=value.policy_version,
        analysis_run_id=value.analysis_run_id,
        sessions_since_entry=value.sessions_since_entry,
    )


@router.get(
    "/trades/{trade_id}/dynamic-stop",
    response_model=DynamicStopResponse,
)
async def get_trade_dynamic_stop(
    trade_id: UUID,
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> DynamicStopResponse:
    """Return an indicative read-only dynamic stop projection."""

    value = await _dynamic_stop_service(container).for_trade(trade_id)
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No open position is available for dynamic stop projection",
        )
    return DynamicStopResponse(
        trade_id=value.trade_id,
        position_id=value.position_id,
        candidate_stop=value.candidate_stop,
        atr_multiple=value.atr_multiple,
        latest_price=value.latest_price,
        atr_14=value.atr_14,
        highest_high_since_entry=value.highest_high_since_entry,
        breached=value.breached,
        distance_to_stop=value.distance_to_stop,
        phase=value.phase,
        trend_score=value.trend_score,
        peak_score=value.peak_score,
        quality_status=value.quality_status,
        reason=value.reason,
        policy_version=value.policy_version,
        phase_policy_version=value.phase_policy_version,
        score_policy_version=value.score_policy_version,
        analysis_run_id=value.analysis_run_id,
    )


@router.get(
    "/trades/{trade_id}/alert-projection",
    response_model=PositionAlertProjectionResponse,
)
async def get_trade_alert_projection(
    trade_id: UUID,
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> PositionAlertProjectionResponse:
    """Return read-only operational attention without creating persisted alerts."""

    value = await PositionAlertProjectionService(
        dynamic_stop=_dynamic_stop_service(container)
    ).for_trade(trade_id)
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No open position is available for alert projection",
        )
    return PositionAlertProjectionResponse(
        trade_id=value.trade_id,
        position_id=value.position_id,
        alert_level=value.alert_level,
        attention_required=value.attention_required,
        quality_status=value.quality_status,
        reason=value.reason,
        candidate_stop=value.candidate_stop,
        latest_price=value.latest_price,
        phase=value.phase,
        policy_version=value.policy_version,
        dynamic_stop_policy_version=value.dynamic_stop_policy_version,
        analysis_run_id=value.analysis_run_id,
    )


@router.get(
    "/trades/{trade_id}/product-valuation",
    response_model=ProductPositionValuationResponse,
)
async def get_trade_product_valuation(
    trade_id: UUID,
    container: Annotated[ApplicationContainer, Depends(get_container)],
    quote_source: MarketDataProvider | None = None,
    quote_listing_id: UUID | None = None,
    display_reference: Annotated[bool, Header(alias="X-Display-Reference")] = False,
) -> ProductPositionValuationResponse:
    """Return typed, transparent held-product valuation and analysis reference data."""

    service = ProductPositionValuationService(
        database=container.database,
        quote_resolver=build_warrant_quote_resolver(container, stored_only=True),
    )
    if (quote_source is None) != (quote_listing_id is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Quote source and listing must be specified together",
        )
    value = await service.for_trade(
        trade_id,
        quote_source=quote_source.value if quote_source is not None else None,
        quote_listing_id=quote_listing_id,
    )
    if (
        display_reference
        and quote_source is None
        and container.settings.market_data.sparcero.configured
    ):
        from app.features.position_monitoring.service.sparcero_valuation import (
            with_sparcero_reference,
        )

        value = await with_sparcero_reference(container.database, value)
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No open position is available for product valuation",
        )
    return ProductPositionValuationResponse(
        trade_id=value.trade_id,
        position_id=value.position_id,
        status=value.status,
        reason=value.reason,
        warrant_listing_id=value.warrant_listing_id,
        provenance_listing_id=value.provenance_listing_id,
        quote_listing_id=value.quote_listing_id,
        symbol=value.symbol,
        bid=value.bid,
        ask=value.ask,
        currency=value.currency,
        quote_observed_at=value.quote_observed_at,
        quote_original_bid_at=value.quote_original_bid_at,
        quote_age_seconds=value.quote_age_seconds,
        max_quote_age_seconds=value.max_quote_age_seconds,
        market_value=value.market_value,
        unrealized_gross_pnl=value.unrealized_gross_pnl,
        unrealized_pnl_usable=value.unrealized_pnl_usable,
        unrealized_pnl_reason=value.unrealized_pnl_reason,
        analysis_unrealized_pnl_usable=value.analysis_unrealized_pnl_usable,
        analysis_unrealized_pnl_reason=value.analysis_unrealized_pnl_reason,
        position_basis=value.position_basis,
        selected_source=value.selected_source,
        quote_provider=value.quote_provider,
        provider_identity=value.provider_identity,
        provider_exchange_code=value.provider_exchange_code,
        isin=value.isin,
        wkn=value.wkn,
        source_mode=value.source_mode,
        trading_status=value.trading_status,
        valuation_usable=value.valuation_usable,
        execution_usable=value.execution_usable,
        analysis_usable=value.analysis_usable,
        analysis_warning=value.analysis_warning,
        analysis_market_value=value.analysis_market_value,
        analysis_unrealized_gross_pnl=value.analysis_unrealized_gross_pnl,
        monitoring_usable=value.monitoring_usable,
        reference_price=value.reference_price,
        reference_price_type=value.reference_price_type,
        quote_retrieved_at=value.quote_retrieved_at,
        quote_time_text=value.quote_time_text,
        quote_time_basis=value.quote_time_basis,
        bid_volume=value.bid_volume,
        ask_volume=value.ask_volume,
        quote_refresh_error=value.quote_refresh_error,
        quote_retained=value.quote_retained,
        quote_assessed_at=value.quote_assessed_at,
        quote_delay_seconds=value.quote_delay_seconds,
        quote_venue_mic=value.quote_venue_mic,
        quote_age_limit_exceeded=value.quote_age_limit_exceeded,
        spread_absolute=value.spread_absolute,
        spread_percent=value.spread_percent,
        freshness_policy=value.freshness_policy,
        source_selection_status=value.source_selection_status,
        source_selection_reason=value.source_selection_reason,
        source_selection_policy_version=value.source_selection_policy_version,
        source_attempts=tuple(
            QuoteSourceAttemptResponse(
                source=attempt.source,
                status=attempt.status,
                reason=attempt.reason,
                delayed=attempt.delayed,
                observed_at=attempt.observed_at,
                bid_available=attempt.bid_available,
                ask_available=attempt.ask_available,
                warrant_listing_id=attempt.warrant_listing_id,
                reference_price=attempt.reference_price,
                reference_price_type=attempt.reference_price_type,
                currency=attempt.currency,
                refresh_error=attempt.refresh_error,
                retained=attempt.retained,
                provider_reason=attempt.provider_reason,
                quote_time_basis=attempt.quote_time_basis,
            )
            for attempt in value.source_attempts
        ),
    )


router.include_router(risk_router)
