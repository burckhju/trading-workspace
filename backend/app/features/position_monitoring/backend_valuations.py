"""Use the running backend's shared acquisition and passive valuation ports."""

from dataclasses import replace
from uuid import UUID

import httpx
from pydantic import TypeAdapter

from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.service.quote_acquisition import QuoteAcquisitionResult
from app.features.market_data.service.quote_suitability import QuotePurpose
from app.features.position_monitoring.api.dtos import ProductPositionValuationResponse
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    matches_acquired_quote,
    matches_closed_gettex_pause,
)
from app.features.position_monitoring.service.quote_sources import QuoteSourceAttempt

ACQUISITION_STATUSES = frozenset(
    {
        "USABLE",
        "NO_CONFIRMED_ROUTE",
        "RUNNING",
        "UNSUITABLE",
        "PROVIDER_ERROR",
        "BLOCKED",
    }
)


def backend_origin(value: str) -> str:
    """Accept an explicit HTTP origin, without credentials or ambiguous URL parts."""
    try:
        url = httpx.URL(value)
    except httpx.InvalidURL:
        raise ValueError("Backend URL must be an HTTP(S) origin") from None
    if (
        url.scheme not in {"http", "https"}
        or not url.host
        or url.userinfo
        or url.query
        or url.fragment
        or url.path not in {"", "/"}
    ):
        raise ValueError("Backend URL must be an HTTP(S) origin without credentials or a path")
    return str(url).rstrip("/")


class BackendProductValuations:
    """Acquire for an explicit purpose, then consume its matching passive valuation."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        *,
        diagnostics: list[dict[str, object]] | None = None,
        purpose: QuotePurpose | None = None,
    ) -> None:
        self._client = client
        self._diagnostics = diagnostics
        self._purpose = purpose

    async def check_ready(self) -> None:
        try:
            response = await self._client.get("/health/ready")
            payload = response.json() if response.status_code == 200 else None
        except (httpx.HTTPError, ValueError):
            raise RuntimeError("BACKEND_NOT_READY") from None
        if not isinstance(payload, dict) or payload.get("status") != "ready":
            raise RuntimeError("BACKEND_NOT_READY")

    async def for_trade(self, trade_id: UUID) -> ProductPositionValuation | None:
        acquisition = None
        quote_params: dict[str, str] = {}
        try:
            if self._purpose is not None:
                acquired = await self._client.post(
                    f"/api/v1/position-monitoring/trades/{trade_id}/quote-acquisition",
                    params={"purpose": self._purpose.value},
                )
                if acquired.status_code == 404:
                    self._failure(trade_id, "BACKEND_OPEN_POSITION_NOT_FOUND")
                    return None
                if acquired.status_code != 200:
                    reason = f"BACKEND_QUOTE_ACQUISITION_HTTP_{acquired.status_code}"
                    self._failure(trade_id, reason)
                    raise RuntimeError(reason)
                try:
                    acquisition = TypeAdapter(QuoteAcquisitionResult).validate_json(
                        acquired.content
                    )
                except ValueError:
                    self._failure(trade_id, "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID")
                    raise RuntimeError("BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID") from None
                if acquisition.status not in ACQUISITION_STATUSES or acquisition.execution_usable:
                    self._failure(trade_id, "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID")
                    raise RuntimeError("BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID")
                if (
                    acquisition.trade_id != trade_id
                    or acquisition.purpose != self._purpose.value
                    or acquisition.position_id is None
                    or acquisition.position_id.int == 0
                    or acquisition.warrant_id is None
                    or acquisition.warrant_id.int == 0
                ):
                    self._failure(trade_id, "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH")
                    raise RuntimeError("BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH")
                if acquisition.status == "USABLE":
                    if (
                        acquisition.selected_source is None
                        or acquisition.selected_source
                        not in {item.value for item in MarketDataProvider}
                        or acquisition.listing_id is None
                        or acquisition.listing_id.int == 0
                    ):
                        self._failure(trade_id, "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID")
                        raise RuntimeError("BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID")
                    quote_params = {
                        "quote_source": acquisition.selected_source,
                        "quote_listing_id": str(acquisition.listing_id),
                    }
            response = await self._client.get(
                f"/api/v1/position-monitoring/trades/{trade_id}/product-valuation",
                params=quote_params,
            )
        except httpx.HTTPError:
            self._failure(trade_id, "BACKEND_TRANSPORT_ERROR")
            raise RuntimeError("BACKEND_TRANSPORT_ERROR") from None
        if response.status_code == 404:
            self._failure(trade_id, "BACKEND_OPEN_POSITION_NOT_FOUND")
            return None
        if response.status_code != 200:
            reason = f"BACKEND_HTTP_{response.status_code}"
            self._failure(trade_id, reason)
            raise RuntimeError(reason)
        try:
            value = ProductPositionValuationResponse.model_validate_json(response.content)
        except ValueError:
            self._failure(trade_id, "BACKEND_VALUATION_SCHEMA_INVALID")
            raise RuntimeError("BACKEND_VALUATION_SCHEMA_INVALID") from None
        if value.trade_id != trade_id:
            self._failure(trade_id, "BACKEND_TRADE_IDENTITY_MISMATCH")
            raise RuntimeError("BACKEND_TRADE_IDENTITY_MISMATCH")
        result = ProductPositionValuation(
            **value.model_dump(exclude={"source_attempts", "position_basis"}),
            position_basis=value.position_basis,
            source_attempts=tuple(
                QuoteSourceAttempt(**a.model_dump()) for a in value.source_attempts
            ),
        )
        if acquisition is not None:
            position = result.position_basis.position if result.position_basis else None
            if acquisition.position_id != result.position_id or (
                position is not None
                and (
                    position.id != result.position_id
                    or position.trade_id != trade_id
                    or position.product_id != acquisition.warrant_id
                )
            ):
                self._failure(trade_id, "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH")
                raise RuntimeError("BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH")
            usable = acquisition.status == "USABLE" and matches_acquired_quote(result, acquisition)
            acquisition_reason = (
                None
                if usable
                else (
                    "WARRANT_QUOTE_ACQUISITION_CHANGED"
                    if acquisition.status == "USABLE"
                    or (
                        acquisition.reason == "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE"
                        and not matches_closed_gettex_pause(result, acquisition)
                    )
                    else acquisition.reason
                )
            )
            result = replace(
                result,
                quote_acquisition_usable=usable,
                quote_acquisition_reason=acquisition_reason,
            )
            if acquisition_reason is not None:
                result = replace(result, monitoring_usable=False, reason=acquisition_reason)
        if self._diagnostics is not None:
            diagnostic = value.model_dump(
                mode="json",
                include={
                    "trade_id",
                    "status",
                    "reason",
                    "selected_source",
                    "source_attempts",
                },
            )
            diagnostic["reason"] = result.reason
            if acquisition is not None:
                diagnostic.update(
                    quote_acquisition_usable=result.quote_acquisition_usable,
                    quote_acquisition_reason=result.quote_acquisition_reason,
                )
            self._diagnostics.append(diagnostic)
        return result

    def _failure(self, trade_id: UUID, reason: str) -> None:
        if self._diagnostics is not None:
            self._diagnostics.append(
                {"trade_id": str(trade_id), "status": "ERROR", "reason": reason}
            )
