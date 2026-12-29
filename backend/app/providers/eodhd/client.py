"""Asynchronous HTTP transport for EODHD without domain mapping."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from email.utils import parsedate_to_datetime
from time import monotonic
from typing import Any

import httpx
from pydantic import SecretStr

from app.core.config.settings import EodhdSettings
from app.features.market_data.domain.enums import (
    MarketDataCapability,
    MarketDataProvider,
)
from app.features.market_data.service.errors import (
    MarketDataAuthenticationError,
    MarketDataAuthorizationError,
    MarketDataBudgetExhaustedError,
    MarketDataConfigurationError,
    MarketDataInvalidResponseError,
    MarketDataNotFoundError,
    MarketDataRateLimitError,
    MarketDataTimeoutError,
    MarketDataUnavailableError,
)

type QueryValue = str | int | float | bool | None | Sequence[str | int | float | bool | None]


class EodhdClient:
    """Execute authenticated EODHD GET requests and translate transport failures."""

    def __init__(self, *, settings: EodhdSettings, client: httpx.AsyncClient) -> None:
        self._settings = settings
        self._client = client
        self._blocked_until = 0.0
        self._daily_until = 0.0

    async def get_json(
        self,
        path: str,
        *,
        capability: MarketDataCapability,
        params: Mapping[str, QueryValue] | None = None,
    ) -> Any:
        """Return decoded JSON or raise a provider-independent market-data error."""
        api_key = self._required_api_key()
        daily_wait = self._daily_until - monotonic()
        if daily_wait > 0:
            raise MarketDataBudgetExhaustedError(
                "EODHD_DAILY_LIMIT_REACHED",
                provider=MarketDataProvider.EODHD,
                capability=capability,
                retryable=False,
                retry_after=timedelta(seconds=daily_wait),
            )
        remaining = self._blocked_until - monotonic()
        if remaining > 0:
            raise MarketDataRateLimitError(
                "EODHD_REQUEST_THROTTLED",
                provider=MarketDataProvider.EODHD,
                capability=capability,
                retry_after=timedelta(seconds=remaining),
            )
        query: dict[str, QueryValue] = dict(params or {})
        query["api_token"] = api_key.get_secret_value()
        query.setdefault("fmt", "json")
        try:
            response = await self._client.get(path, params=query)
        except httpx.TimeoutException as exc:
            raise MarketDataTimeoutError(
                "EODHD request timed out",
                provider=MarketDataProvider.EODHD,
                capability=capability,
                retryable=True,
            ) from exc
        except httpx.NetworkError as exc:
            raise MarketDataUnavailableError(
                "EODHD network request failed",
                provider=MarketDataProvider.EODHD,
                capability=capability,
                retryable=True,
            ) from exc
        try:
            self._raise_for_status(response, capability=capability)
        except MarketDataBudgetExhaustedError as exc:
            if exc.retry_after is not None:
                deadline = monotonic() + exc.retry_after.total_seconds()
                self._daily_until = max(self._daily_until, deadline)
            raise
        except (MarketDataRateLimitError, MarketDataUnavailableError) as exc:
            # One deadline across catalog, search, account and EOD reads. Never
            # let the retry policy truncate a provider-mandated waiting period.
            if isinstance(exc, MarketDataRateLimitError) and exc.retry_after is None:
                exc.retry_after = timedelta(minutes=1)
            if exc.retry_after is not None:
                delay = exc.retry_after.total_seconds()
                self._blocked_until = max(self._blocked_until, monotonic() + delay)
                if delay > self._settings.retry_max_retry_after_seconds:
                    exc.retryable = False
            raise
        try:
            return response.json(parse_float=Decimal)
        except ValueError as exc:
            raise MarketDataInvalidResponseError(
                "EODHD returned invalid JSON",
                provider=MarketDataProvider.EODHD,
                capability=capability,
                retryable=False,
            ) from exc

    def _required_api_key(self) -> SecretStr:
        if not self._settings.enabled:
            raise MarketDataConfigurationError(
                "EODHD provider is disabled", provider=MarketDataProvider.EODHD
            )
        if self._settings.api_key is None:
            raise MarketDataConfigurationError(
                "EODHD API key is not configured", provider=MarketDataProvider.EODHD
            )
        return self._settings.api_key

    @staticmethod
    def _retry_after(response: httpx.Response) -> timedelta | None:
        raw = response.headers.get("Retry-After")
        if raw is None:
            return None
        try:
            if raw.strip().isdigit():
                delay = timedelta(seconds=int(raw))
            else:
                deadline = parsedate_to_datetime(raw)
                if deadline.tzinfo is None:
                    return None
                delay = deadline - datetime.now(UTC)
            # Ignore implausible header values outside the scheduler's range.
            return delay if timedelta(0) < delay <= timedelta(days=365) else None
        except (TypeError, ValueError, OverflowError):
            return None

    @classmethod
    def _raise_for_status(
        cls, response: httpx.Response, *, capability: MarketDataCapability
    ) -> None:
        status = response.status_code
        if 200 <= status < 300:
            return
        if status == 401:
            raise MarketDataAuthenticationError(
                "EODHD rejected credentials",
                provider=MarketDataProvider.EODHD,
                capability=capability,
            )
        if status == 402:
            now = datetime.now(UTC)
            tomorrow = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
            raise MarketDataBudgetExhaustedError(
                "EODHD_DAILY_LIMIT_REACHED",
                provider=MarketDataProvider.EODHD,
                capability=capability,
                retryable=False,
                retry_after=max(tomorrow - now, cls._retry_after(response) or timedelta()),
            )
        if status == 403:
            raise MarketDataAuthorizationError(
                "EODHD access is not permitted",
                provider=MarketDataProvider.EODHD,
                capability=capability,
            )
        if status == 404:
            raise MarketDataNotFoundError(
                "EODHD resource was not found",
                provider=MarketDataProvider.EODHD,
                capability=capability,
            )
        if status == 429:
            raise MarketDataRateLimitError(
                "EODHD rate limit exceeded",
                provider=MarketDataProvider.EODHD,
                capability=capability,
                retryable=True,
                retry_after=cls._retry_after(response),
            )
        if status in {408, 425, 500, 502, 503, 504}:
            raise MarketDataUnavailableError(
                "EODHD is temporarily unavailable",
                provider=MarketDataProvider.EODHD,
                capability=capability,
                retryable=True,
                retry_after=cls._retry_after(response),
            )
        raise MarketDataInvalidResponseError(
            f"EODHD returned unexpected HTTP status {status}",
            provider=MarketDataProvider.EODHD,
            capability=capability,
            retryable=False,
        )


def create_http_client(settings: EodhdSettings) -> httpx.AsyncClient:
    """Create a bounded HTTPX client for the EODHD transport boundary."""
    timeout = httpx.Timeout(
        connect=settings.connect_timeout_seconds,
        read=settings.read_timeout_seconds,
        write=settings.write_timeout_seconds,
        pool=settings.pool_timeout_seconds,
    )
    return httpx.AsyncClient(base_url=settings.base_url, timeout=timeout)
