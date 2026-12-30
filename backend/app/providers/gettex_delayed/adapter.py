"""Fail-closed adapter for official gettex MUND/MUNC delayed pre-trade files."""

from __future__ import annotations

import asyncio
import hashlib
import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from tempfile import SpooledTemporaryFile
from time import monotonic
from typing import BinaryIO, cast
from uuid import UUID

import httpx
from sqlalchemy import select

from app.core.config.gettex import GettexDelayedSettings
from app.database import DatabaseManager
from app.features.market_data.domain.enums import (
    CacheStatus,
    MappingStatus,
    MarketDataCapability,
    MarketDataProvider,
    QualityStatus,
)
from app.features.market_data.domain.gettex_sessions import (
    GETTEX_FILE_SECONDS,
    gettex_closed_day_last_session_close,
    gettex_closing_file_end,
)
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.domain.source_file_evidence import SourceFileEvidence
from app.features.market_data.persistence.models import WarrantProviderMappingModel
from app.features.market_data.persistence.quote_identity import QuoteIdentity, read_quote_identity
from app.features.market_data.service.errors import (
    MarketDataAuthenticationError,
    MarketDataAuthorizationError,
    MarketDataError,
    MarketDataInvalidResponseError,
    MarketDataNotFoundError,
    MarketDataRateLimitError,
    MarketDataUnavailableError,
)
from app.features.market_data.service.types import MarketDataResult, WarrantQuoteRequest
from app.providers.gettex_delayed.parser import (
    GettexFileWindow,
    GettexPayloadError,
    GettexQuoteBatch,
    parse_file_window,
    scan_gzip_quote_batch,
)
from app.providers.shared.http_cooldown import MAX_RETRY_AFTER_SECONDS, retry_after_seconds


@dataclass(frozen=True, slots=True)
class _CacheEntry:
    file_name: str
    tracked_isins: frozenset[str]
    batch: GettexQuoteBatch
    retrieved_at: datetime
    window: GettexFileWindow
    sha256: str
    byte_count: int


@dataclass(frozen=True, slots=True)
class GettexRouteEvidence:
    """Identity observed in one venue's file and absent from the other in the same window."""

    isin: str
    mic: str
    currency: str
    file_name: str
    sha256: str
    other_file_name: str
    other_sha256: str
    row_time_utc: str

    def payload(self) -> dict[str, str]:
        return {"schema_version": "GETTEX_PRETRADE_ROUTE_V1", **asdict(self)}


class _GettexWait(MarketDataRateLimitError):
    cause_reason: str | None = None


class GettexDelayedWarrantQuoteAdapter:
    """Read delayed gettex quotes only for explicitly validated MUND/MUNC mappings."""

    def __init__(
        self,
        *,
        database: DatabaseManager,
        settings: GettexDelayedSettings,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._database = database
        self._settings = settings
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=settings.timeout_seconds,
            follow_redirects=False,
        )
        self._lock = asyncio.Lock()
        self._cache: dict[tuple[UUID, str], _CacheEntry] = {}
        self._missing_until: dict[tuple[str, str], float] = {}
        self._failed_until: dict[tuple[str, str], float] = {}
        self._rate_limited_until = 0.0
        self._pause_reason: str | None = None
        self._pending: dict[UUID, frozenset[str]] = {}

    def set_pending_targets(self, workspace_id: UUID, isins: frozenset[str]) -> None:
        """Include pending products when a mapped listing downloads the file first.

        This only changes the local filter for the shared full-file scan. The
        discovery service still requires both publications and rechecks the
        product and request identity under lock before creating a mapping.
        """
        targets = frozenset(isin for isin in isins if re.fullmatch(r"[A-Z0-9]{12}", isin))
        if targets and self._settings.enabled and self._settings.private_use_confirmed:
            self._pending[workspace_id] = targets
        else:
            self._pending.pop(workspace_id, None)

    def has_pending_hit(
        self, workspace_id: UUID, isin: str, *, checked_at: datetime, as_of: datetime
    ) -> bool:
        """Hint at a new candidate without I/O. Only discover_route can verify both MICs."""
        now = monotonic()
        if (
            not self._settings.enabled
            or not self._settings.private_use_confirmed
            or isin not in self._pending.get(workspace_id, frozenset())
            or now < self._rate_limited_until
            or checked_at.utcoffset() is None
            or as_of.utcoffset() is None
            or gettex_closing_file_end(as_of) is not None
        ):
            return False

        hit = False
        for mic in ("MUND", "MUNC"):
            # Only the current quarter can bring discovery forward. The normal
            # lookup still owns all fallback windows and historical quotations.
            name = self._candidate_file_names(as_of, mic)[0]
            key = (mic, name)
            if now < self._missing_until.get(key, 0) or now < self._failed_until.get(key, 0):
                return False
            entry = self._cache.get((workspace_id, mic))
            if entry is None or entry.file_name != name:
                continue
            batch = entry.batch
            if (
                entry.window.mic != mic
                or not checked_at < entry.window.ends_at <= entry.retrieved_at <= as_of
                or isin not in entry.tracked_isins
                or isin not in batch.matching_candidate_rows
                or not batch.publication_format_verified
                or isin in batch.unverified_identifiers
                or isin in batch.errors
            ):
                return False
            row = batch.quotes.get(isin)
            if row is None:
                continue
            if (
                hit
                or row.isin != isin
                or row.mic != mic
                or row.bid is None
                or row.ask is None
                or not 0 < row.bid <= row.ask
            ):
                return False
            hit = True
        return hit

    async def close(self) -> None:
        """Close the HTTP client owned by this adapter."""
        if self._owns_client:
            await self._client.aclose()

    async def get_warrant_listing_quote(
        self, request: WarrantQuoteRequest
    ) -> MarketDataResult[WarrantQuoteSnapshot | None]:
        identity = await self._resolve_identity(request)
        if (
            request.expected_currency is not None
            and request.expected_currency.upper() != identity.currency
        ):
            raise MarketDataInvalidResponseError(
                "GETTEX_DELAYED_EXPECTED_CURRENCY_MISMATCH",
                provider=MarketDataProvider.GETTEX_DELAYED,
                capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
            )
        cached, cache_hit = await self._quotes_for(
            request.workspace_id,
            identity.exchange,
            request.as_of,
        )
        batch = cached.batch
        row = batch.quotes.get(identity.isin)
        if error := batch.errors.get(identity.isin):
            row = batch.mapped_recoveries.get(identity.isin)
            if row is None:
                raise MarketDataInvalidResponseError(
                    error,
                    provider=MarketDataProvider.GETTEX_DELAYED,
                    capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                )
        quote = None
        if row is not None:
            if row.currency != identity.currency:
                raise MarketDataInvalidResponseError(
                    "GETTEX_DELAYED_CURRENCY_MISMATCH",
                    provider=MarketDataProvider.GETTEX_DELAYED,
                    capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                )
            maximum_age = request.max_quote_age_seconds
            if (
                gettex_closing_file_end(request.as_of) is not None
                and gettex_closed_day_last_session_close(request.as_of) is None
            ):
                # The parser requires a source time strictly before the file end.
                # After the next quarter even the latest such BID exceeds this
                # limit. A re-read (including a cache hit) is for valuation only.
                maximum_age = min(maximum_age, GETTEX_FILE_SECONDS)
            quote = WarrantQuoteSnapshot(
                warrant_listing_id=request.warrant_listing_id,
                bid=row.bid,
                ask=row.ask,
                currency=row.currency,
                provider_symbol=identity.isin,
                provider_exchange_code=identity.exchange,
                observed_at=row.observed_at,
                isin=identity.isin,
                wkn=identity.wkn,
                source_mode="OFFICIAL_DELAYED_PRETRADE",
                trading_status="UNKNOWN",
                assessed_at=datetime.now(UTC),
                feed_delay_seconds=self._settings.feed_delay_seconds,
                venue_mic=identity.mic,
                max_quote_age_seconds=maximum_age,
            )

        return MarketDataResult(
            data=quote,
            provider=MarketDataProvider.GETTEX_DELAYED,
            capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
            correlation_id=request.correlation_id,
            retrieved_at=cached.retrieved_at,
            cache_status=CacheStatus.HIT if cache_hit else CacheStatus.BYPASS,
            quality_status=QualityStatus.VALID,
            warnings=(
                "Official gettex delayed pre-trade data; not a real-time executable quote",
                f"mic={identity.exchange}",
                *(
                    ("Recovered from a newer valid two-sided mapped observation",)
                    if identity.isin in batch.mapped_recoveries
                    else ()
                ),
            ),
            retry_count=0,
            provider_call_cost=0,
            source_file_evidence=(
                SourceFileEvidence(
                    file_name=cached.file_name,
                    window_start=cached.window.starts_at,
                    window_end=cached.window.ends_at,
                    sha256=cached.sha256,
                    byte_count=cached.byte_count,
                    gzip_integrity_verified=True,
                    scan_completed_at=cached.retrieved_at,
                    requested_instrument_in_scan=True,
                    matching_candidate_rows=batch.matching_candidate_rows[identity.isin],
                    instrument_result="QUOTE_FOUND" if row is not None else "NO_MATCHING_CANDIDATE",
                )
                if identity.isin in batch.matching_candidate_rows
                else None
            ),
        )

    async def discover_route(
        self,
        workspace_id: UUID,
        isin: str,
        *,
        as_of: datetime,
        discovery_isins: frozenset[str],
    ) -> GettexRouteEvidence | str:
        """Use the normal bounded file scan without requiring a pre-existing mapping."""
        if not self._settings.enabled or not self._settings.private_use_confirmed:
            return "GETTEX_DISCOVERY_DISABLED"
        scope = discovery_isins | {isin}
        files = []
        for mic in ("MUND", "MUNC"):
            cached, _ = await self._quotes_for(workspace_id, mic, as_of, discovery_isins=scope)
            if isin not in cached.batch.matching_candidate_rows:
                return "GETTEX_DISCOVERY_INCOMPLETE_SCAN"
            if isin in cached.batch.unverified_identifiers:
                return "GETTEX_DISCOVERY_UNVERIFIED_ROW_FORMAT"
            if error := cached.batch.errors.get(isin):
                return error
            files.append(cached)
        if files[0].window.ends_at != files[1].window.ends_at:
            return "GETTEX_DISCOVERY_WINDOWS_DIFFER"
        if any(not entry.batch.publication_format_verified for entry in files):
            return "GETTEX_DISCOVERY_UNVERIFIED_PUBLICATION"
        matches = [entry for entry in files if isin in entry.batch.quotes]
        if len(matches) != 1:
            return "GETTEX_DISCOVERY_AMBIGUOUS_MIC" if matches else "GETTEX_DISCOVERY_NO_MATCH"
        hit = matches[0]
        other = files[1] if hit is files[0] else files[0]
        row = hit.batch.quotes[isin]
        if row.bid is None:
            return "GETTEX_DISCOVERY_MISSING_BID"
        if row.ask is None:
            return "GETTEX_DISCOVERY_MISSING_ASK"
        return GettexRouteEvidence(
            isin=row.isin,
            mic=hit.window.mic,
            currency=row.currency,
            file_name=hit.file_name,
            sha256=hit.sha256,
            other_file_name=other.file_name,
            other_sha256=other.sha256,
            row_time_utc=row.observed_at.isoformat(),
        )

    async def _resolve_identity(self, request: WarrantQuoteRequest) -> QuoteIdentity:
        async with self._database.session_context() as session:
            identity = await read_quote_identity(
                session,
                request,
                MarketDataProvider.GETTEX_DELAYED,
            )
        if identity is None or identity.exchange not in {"MUND", "MUNC"}:
            raise MarketDataNotFoundError(
                "GETTEX_DELAYED_ACTIVE_MAPPING_NOT_FOUND",
                provider=MarketDataProvider.GETTEX_DELAYED,
                capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
            )
        return identity

    async def _tracked_isins(self, workspace_id: UUID, mic: str) -> set[str]:
        async with self._database.session_context() as session:
            values = (
                await session.scalars(
                    select(WarrantProviderMappingModel.provider_symbol).where(
                        WarrantProviderMappingModel.workspace_id == workspace_id,
                        WarrantProviderMappingModel.provider == MarketDataProvider.GETTEX_DELAYED,
                        WarrantProviderMappingModel.provider_exchange_code == mic,
                        WarrantProviderMappingModel.status == MappingStatus.ACTIVE,
                        WarrantProviderMappingModel.validated_at.is_not(None),
                    )
                )
            ).all()
        return {value.upper() for value in values}

    async def _quotes_for(
        self,
        workspace_id: UUID,
        mic: str,
        as_of: datetime,
        *,
        discovery_isins: frozenset[str] = frozenset(),
    ) -> tuple[_CacheEntry, bool]:
        async with self._lock:
            tracked_isins = await self._tracked_isins(workspace_id, mic) | discovery_isins
            if not tracked_isins:
                raise MarketDataNotFoundError(
                    "GETTEX_DELAYED_NO_TRACKED_ISINS",
                    provider=MarketDataProvider.GETTEX_DELAYED,
                    capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                )

            cache_key = (workspace_id, mic)
            self._failed_until = {
                key: until for key, until in self._failed_until.items() if monotonic() < until
            }
            self._missing_until = {
                key: until for key, until in self._missing_until.items() if monotonic() < until
            }
            historical = gettex_closed_day_last_session_close(as_of) is not None
            for file_name in self._candidate_file_names(as_of, mic):
                cached = self._cache.get(cache_key)
                if (
                    cached is not None
                    and cached.file_name == file_name
                    and tracked_isins <= cached.tracked_isins
                ):
                    return cached, True

                missing_key = (mic, file_name)
                if monotonic() < self._missing_until.get(missing_key, 0):
                    continue
                if monotonic() < self._failed_until.get(missing_key, 0):
                    raise self._rate_limit_error(
                        max(self._failed_until[missing_key], self._rate_limited_until), local=True
                    )

                # Remember the complete scan scope, including absent/invalid rows.
                # Never let a mutable caller set make an unscanned product a cache hit.
                pending = self._pending.get(workspace_id, frozenset())
                scanned_isins = frozenset(tracked_isins) | pending
                try:
                    loaded = await self._download(file_name, set(scanned_isins))
                except MarketDataRateLimitError:
                    # HTTP 429 has a provider-wide deadline, including Retry-After.
                    raise
                except MarketDataError:
                    # One failed full-file scan must not be repeated for every listing.
                    # Keep the verified cache and never fall back after a failed response.
                    self._failed_until[missing_key] = (
                        monotonic() + self._settings.unavailable_retry_seconds
                    )
                    raise
                if loaded is None:
                    self._missing_until[missing_key] = monotonic() + max(
                        self._settings.unavailable_retry_seconds,
                        3600 if historical else 0,
                    )
                    continue
                self._cache[cache_key] = loaded
                return loaded, False

        # A missing publication window does not invalidate a verified product route.
        # Let the retention boundary disclose the last successful observation.
        raise MarketDataUnavailableError(
            (
                "GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE"
                if historical
                else "GETTEX_DELAYED_RECENT_FILE_NOT_AVAILABLE"
            ),
            provider=MarketDataProvider.GETTEX_DELAYED,
            capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
            retryable=True,
            retry_after=timedelta(hours=1) if historical else None,
        )

    def _candidate_file_names(self, as_of: datetime, mic: str) -> tuple[str, ...]:
        as_of = as_of.astimezone(UTC)
        quarter_minute = (as_of.minute // 15) * 15
        latest_end = gettex_closing_file_end(as_of) or as_of.replace(
            minute=quarter_minute,
            second=0,
            microsecond=0,
        )
        return tuple(
            f"pretrade.{(latest_end - timedelta(minutes=15 * offset)):%Y%m%d.%H.%M}."
            f"{mic.lower()}.csv.gz"
            for offset in range(self._settings.fallback_windows)
        )

    def _retry_after(self, value: str | None) -> timedelta:
        """Interpret HTTP delay at receipt time; invalid/expired values use the existing budget."""
        fallback = timedelta(seconds=self._settings.unavailable_retry_seconds)
        if value is None:
            return fallback
        value = value.strip()
        try:
            if value.isascii() and value.isdecimal():
                delay = timedelta(seconds=int(value))
            else:
                retry_at = parsedate_to_datetime(value)
                if retry_at.tzinfo is None or retry_at.utcoffset() is None:
                    return fallback
                delay = retry_at - datetime.now(UTC)
        except (ValueError, TypeError, OverflowError):
            return fallback
        upper = timedelta(seconds=MAX_RETRY_AFTER_SECONDS)
        return min(delay, upper) if delay > timedelta(0) else fallback

    def _rate_limit_error(self, until: float, *, local: bool = False) -> MarketDataRateLimitError:
        error = _GettexWait(
            "GETTEX_DELAYED_REQUEST_THROTTLED" if local else "GETTEX_DELAYED_RATE_LIMITED",
            provider=MarketDataProvider.GETTEX_DELAYED,
            capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
            retryable=True,
            retry_after=timedelta(seconds=max(0.0, until - monotonic())),
        )
        if local and self._rate_limited_until > monotonic():
            error.cause_reason = self._pause_reason
        return error

    def _pause(self, reason: str, delay: float) -> timedelta:
        deadline = monotonic() + delay
        if deadline >= self._rate_limited_until:
            self._rate_limited_until = deadline
            self._pause_reason = reason
        return timedelta(seconds=delay)

    async def _download(
        self,
        file_name: str,
        tracked_isins: set[str],
    ) -> _CacheEntry | None:
        # The retained-quote boundary may consume the typed exception. Enforce the
        # upstream pause here across all listings/MICs, without sleeping or retrying.
        if monotonic() < self._rate_limited_until:
            raise self._rate_limit_error(self._rate_limited_until, local=True)
        url = f"{self._settings.base_url.rstrip('/')}/{file_name}"
        try:
            async with self._client.stream(
                "GET",
                url,
                headers={"Accept": "application/gzip, application/octet-stream"},
            ) as response:
                if response.status_code == 404:
                    return None
                if response.status_code in {401, 403}:
                    reason = (
                        "GETTEX_DELAYED_AUTHENTICATION_REQUIRED"
                        if response.status_code == 401
                        else "GETTEX_DELAYED_ACCESS_FORBIDDEN"
                    )
                    error_type = (
                        MarketDataAuthenticationError
                        if response.status_code == 401
                        else MarketDataAuthorizationError
                    )
                    delay = retry_after_seconds(
                        response.headers.get("Retry-After"), now=datetime.now(UTC)
                    )
                    raise error_type(
                        reason,
                        provider=MarketDataProvider.GETTEX_DELAYED,
                        capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                        retry_after=self._pause(reason, delay),
                    )
                if response.status_code == 429:
                    retry_after = self._retry_after(response.headers.get("Retry-After"))
                    self._pause("GETTEX_DELAYED_RATE_LIMITED", retry_after.total_seconds())
                    raise self._rate_limit_error(self._rate_limited_until)
                if response.status_code >= 500:
                    delay = retry_after_seconds(
                        response.headers.get("Retry-After"), now=datetime.now(UTC), minimum=300
                    )
                    raise MarketDataUnavailableError(
                        "GETTEX_DELAYED_UPSTREAM_UNAVAILABLE",
                        provider=MarketDataProvider.GETTEX_DELAYED,
                        capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                        retryable=True,
                        retry_after=self._pause("GETTEX_DELAYED_UPSTREAM_UNAVAILABLE", delay),
                    )
                if response.status_code != 200:
                    raise MarketDataInvalidResponseError(
                        f"GETTEX_DELAYED_UNEXPECTED_HTTP_{response.status_code}",
                        provider=MarketDataProvider.GETTEX_DELAYED,
                        capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                    )
                if str(response.url) != url:
                    raise MarketDataInvalidResponseError(
                        "GETTEX_DELAYED_REDIRECT_REJECTED",
                        provider=MarketDataProvider.GETTEX_DELAYED,
                        capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                    )

                raw_length = response.headers.get("Content-Length")
                content_length = None
                if raw_length is not None:
                    try:
                        raw_length = raw_length.strip()
                        if not raw_length.isascii() or not raw_length.isdecimal():
                            raise ValueError("Content-Length must contain ASCII digits")
                        content_length = int(raw_length)
                    except ValueError as exc:
                        raise MarketDataInvalidResponseError(
                            "GETTEX_DELAYED_CONTENT_LENGTH_INVALID",
                            provider=MarketDataProvider.GETTEX_DELAYED,
                            capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                        ) from exc
                if (
                    content_length is not None
                    and content_length > self._settings.max_download_bytes
                ):
                    raise MarketDataInvalidResponseError(
                        "GETTEX_DELAYED_FILE_TOO_LARGE",
                        provider=MarketDataProvider.GETTEX_DELAYED,
                        capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                    )

                with SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b") as temporary:
                    total = 0
                    digest = hashlib.sha256()
                    scanned_isins = frozenset(tracked_isins)
                    async for chunk in response.aiter_bytes():
                        total += len(chunk)
                        if total > self._settings.max_download_bytes:
                            raise MarketDataInvalidResponseError(
                                "GETTEX_DELAYED_FILE_TOO_LARGE",
                                provider=MarketDataProvider.GETTEX_DELAYED,
                                capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                            )
                        temporary.write(chunk)
                        digest.update(chunk)
                    # Content-Length counts the HTTP representation, whereas
                    # aiter_bytes decodes any outer HTTP Content-Encoding.
                    if (
                        content_length is not None
                        and response.headers.get("Content-Encoding", "identity").lower().strip()
                        == "identity"
                        and total != content_length
                    ):
                        raise MarketDataInvalidResponseError(
                            "GETTEX_DELAYED_CONTENT_LENGTH_MISMATCH",
                            provider=MarketDataProvider.GETTEX_DELAYED,
                            capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                        )
                    temporary.seek(0)
                    try:
                        # GzipFile accepts an empty stream without a gzip member.
                        # An empty HTTP body must not become a verified empty batch.
                        if total == 0:
                            raise GettexPayloadError("GETTEX_GZIP_INVALID")
                        batch = await asyncio.to_thread(
                            scan_gzip_quote_batch,
                            cast(BinaryIO, temporary),
                            file_name=file_name,
                            tracked_isins=set(scanned_isins),
                        )
                    except GettexPayloadError as exc:
                        raise MarketDataInvalidResponseError(
                            str(exc),
                            provider=MarketDataProvider.GETTEX_DELAYED,
                            capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                        ) from exc
        except httpx.RequestError as exc:
            reason = (
                "GETTEX_DELAYED_TIMEOUT"
                if isinstance(exc, httpx.TimeoutException)
                else "GETTEX_DELAYED_NETWORK_ERROR"
            )
            raise MarketDataUnavailableError(
                reason,
                provider=MarketDataProvider.GETTEX_DELAYED,
                capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                retryable=True,
                retry_after=self._pause(reason, self._settings.unavailable_retry_seconds),
            ) from exc
        return _CacheEntry(
            file_name=file_name,
            tracked_isins=scanned_isins,
            batch=batch,
            retrieved_at=datetime.now(UTC),
            window=parse_file_window(file_name),
            sha256=digest.hexdigest(),
            byte_count=total,
        )
