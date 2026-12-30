import asyncio
import gzip
import hashlib
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest

from app.core.config.gettex import GettexDelayedSettings
from app.features.market_data.domain.enums import (
    CacheStatus,
    MarketDataCapability,
    MarketDataProvider,
)
from app.features.market_data.domain.gettex_sessions import gettex_closing_file_end
from app.features.market_data.persistence.quote_identity import QuoteIdentity
from app.features.market_data.service.errors import (
    MarketDataAuthenticationError,
    MarketDataAuthorizationError,
    MarketDataInvalidResponseError,
    MarketDataRateLimitError,
    MarketDataUnavailableError,
)
from app.features.market_data.service.quote_suitability import assess_indicative_rule_quote
from app.features.market_data.service.types import WarrantQuoteRequest
from app.features.position_monitoring.service.quote_freshness import (
    QuoteFreshness,
    TradingSessionFreshnessPolicy,
)
from app.providers.gettex_delayed import adapter as gettex_module
from app.providers.gettex_delayed.adapter import GettexDelayedWarrantQuoteAdapter


class _Database:
    pass


def _settings(**overrides) -> GettexDelayedSettings:
    values = {
        "enabled": True,
        "private_use_confirmed": True,
        "fallback_windows": 3,
    }
    values.update(overrides)
    return GettexDelayedSettings(**values)


def _adapter(
    *, client: httpx.AsyncClient | None = None, **overrides
) -> GettexDelayedWarrantQuoteAdapter:
    return GettexDelayedWarrantQuoteAdapter(
        database=_Database(),  # type: ignore[arg-type]
        settings=_settings(**overrides),
        client=client,
    )


def test_gettex_is_disabled_by_default() -> None:
    settings = GettexDelayedSettings()

    assert settings.enabled is False
    assert settings.private_use_confirmed is False
    assert settings.base_url == (
        "https://erdk.bayerische-boerse.de:8000/delayed-data/MUNC-MUND/pretrade"
    )


def test_enabling_requires_explicit_private_use_confirmation() -> None:
    with pytest.raises(ValueError, match="eligible private use"):
        GettexDelayedSettings(enabled=True)


def test_base_url_is_restricted_to_verified_official_endpoint() -> None:
    with pytest.raises(ValueError, match="verified official HTTPS endpoint"):
        GettexDelayedSettings(base_url="https://example.com/pretrade")


def test_candidate_files_use_current_and_previous_quarter_hours() -> None:
    adapter = _adapter()

    names = adapter._candidate_file_names(
        datetime(2026, 9, 17, 10, 28, 32, tzinfo=UTC),
        "MUND",
    )

    assert names == (
        "pretrade.20260917.10.15.mund.csv.gz",
        "pretrade.20260917.10.00.mund.csv.gz",
        "pretrade.20260917.09.45.mund.csv.gz",
    )


@pytest.mark.asyncio
async def test_download_streams_and_filters_verified_gzip_rows() -> None:
    content = "\n".join(
        [
            "DE000UN37224,20:45:00.000001,EUR,1.20,100,1.21,100",
            "DE000UN37224,20:59:00.000001,EUR,1.23,120,1.24,110",
            "IE000HFBJ0U0,20:59:00.000001,EUR,19.128,600,19.682,600",
        ]
    ).encode()
    payload = gzip.compress(content)

    async def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).endswith("/pretrade.20260916.21.00.mund.csv.gz")
        return httpx.Response(200, content=payload, request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        loaded = await adapter._download(
            "pretrade.20260916.21.00.mund.csv.gz",
            {"DE000UN37224"},
        )

    assert loaded is not None
    batch, retrieved_at = loaded.batch, loaded.retrieved_at
    quotes = batch.quotes
    assert not batch.errors
    assert retrieved_at.tzinfo is UTC
    assert set(quotes) == {"DE000UN37224"}
    assert quotes["DE000UN37224"].bid == Decimal("1.23")
    assert quotes["DE000UN37224"].ask == Decimal("1.24")


@pytest.mark.asyncio
async def test_download_returns_none_for_missing_window() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        loaded = await adapter._download(
            "pretrade.20260916.21.00.mund.csv.gz",
            {"DE000UN37224"},
        )

    assert loaded is None


@pytest.mark.asyncio
async def test_download_rejects_forbidden_access() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        with pytest.raises(MarketDataAuthorizationError):
            await adapter._download(
                "pretrade.20260916.21.00.mund.csv.gz",
                {"DE000UN37224"},
            )


@pytest.mark.asyncio
async def test_download_rejects_oversized_payload_before_streaming() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"Content-Length": "1000"},
            content=b"x",
            request=request,
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client, max_download_bytes=100)
        with pytest.raises(MarketDataInvalidResponseError, match="FILE_TOO_LARGE"):
            await adapter._download(
                "pretrade.20260916.21.00.mund.csv.gz",
                {"DE000UN37224"},
            )


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_first", [False, True])
async def test_invalid_other_product_does_not_poison_shared_file_cache(
    monkeypatch: pytest.MonkeyPatch, bad_first: bool
) -> None:
    content = (
        b"DE000UN37224,18:55:00.000001,EUR,1.23,100,1.24,100\n"
        b"IE000HFBJ0U0,18:56:00.000001,EUR,19.128,600,0,600\n"
    )
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        payload = (
            b"IE000HFBJ0U0,19:05:00.000001,EUR,19.128,600,19.682,600\n"
            if str(request.url).endswith("pretrade.20260916.19.15.mund.csv.gz")
            else content
        )
        return httpx.Response(200, content=gzip.compress(payload))

    good = WarrantQuoteRequest(uuid4(), uuid4(), uuid4(), datetime(2026, 9, 16, 19, tzinfo=UTC))
    bad = replace(good, warrant_listing_id=uuid4())
    identities = {
        good.warrant_listing_id: QuoteIdentity("good", "DE000UN37224", None, "EUR", "MUND", "MUND"),
        bad.warrant_listing_id: QuoteIdentity("bad", "IE000HFBJ0U0", None, "EUR", "MUND", "MUND"),
    }

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        monkeypatch.setattr(
            adapter,
            "_resolve_identity",
            AsyncMock(side_effect=lambda req: identities[req.warrant_listing_id]),
        )
        monkeypatch.setattr(
            adapter, "_tracked_isins", AsyncMock(return_value={"DE000UN37224", "IE000HFBJ0U0"})
        )
        for request in ([bad, good, bad] if bad_first else [good, bad, good]):
            if request is bad:
                with pytest.raises(
                    MarketDataInvalidResponseError, match="GETTEX_ROW_ASK_NOT_POSITIVE"
                ):
                    await adapter.get_warrant_listing_quote(request)
            else:
                quote = await adapter.get_warrant_listing_quote(request)
                assert quote.data is not None
                assert quote.data.bid == Decimal("1.23")
                assert quote.data.ask == Decimal("1.24")
                assert quote.data.observed_at == datetime(2026, 9, 16, 18, 55, 0, 1, tzinfo=UTC)
        cached = await adapter.get_warrant_listing_quote(good)
        assert cached.cache_status is CacheStatus.HIT
        assert cached.retrieved_at == quote.retrieved_at
        assert len(calls) == 1
        recovered = await adapter.get_warrant_listing_quote(
            replace(bad, as_of=datetime(2026, 9, 16, 19, 15, tzinfo=UTC))
        )
        assert recovered.data is not None
        assert recovered.data.bid == Decimal("19.128")
        assert recovered.data.ask == Decimal("19.682")
        assert recovered.data.observed_at == datetime(2026, 9, 16, 19, 5, 0, 1, tzinfo=UTC)
        assert recovered.data.refresh_error is None
        assert recovered.data.retained is False
    assert len(calls) == 2


_ISIN = "DE000UN37224"
_ADDED_ISIN = "DE000AB00001"
_FILE = "pretrade.20260916.19.00.mund.csv.gz"
_AS_OF = datetime(2026, 9, 16, 19, tzinfo=UTC)
# These synthetic transport fixtures span two quarters inside certificate hours.
_PAYLOAD = gzip.compress(
    b"DE000UN37224,18:55:00.000001,EUR,1.23,100,1.24,100\n"
    b"DE000AB00001,18:56:00.000001,EUR,2.34,100,2.35,100\n"
)


def _requests_and_identities(monkeypatch, adapter):
    first = WarrantQuoteRequest(uuid4(), uuid4(), uuid4(), _AS_OF)
    added = replace(first, warrant_listing_id=uuid4())
    identities = {
        first.warrant_listing_id: QuoteIdentity("first", _ISIN, None, "EUR", "MUND", "MUND"),
        added.warrant_listing_id: QuoteIdentity("added", _ADDED_ISIN, None, "EUR", "MUND", "MUND"),
    }
    monkeypatch.setattr(
        adapter,
        "_resolve_identity",
        AsyncMock(side_effect=lambda request: identities[request.warrant_listing_id]),
    )
    return first, added


@pytest.mark.asyncio
async def test_source_file_evidence_is_target_only_and_survives_cache_hits(monkeypatch):
    clock = [datetime(2026, 9, 16, 19, 6, tzinfo=UTC)]

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock[0]

    monkeypatch.setattr(gettex_module, "datetime", Clock)
    payload = gzip.compress(
        b"DE000UN37224,18:50:00.000001,EUR,1.20,100,1.21,100\n"
        b"DE000UN37224,18:55:00.000001,EUR,1.23,100,1.24,100\n"
        b"IE000HFBJ0U0,18:55:00.000001,EUR,3.34,100,3.35,100\n"
    )
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, content=payload)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        found, absent = _requests_and_identities(monkeypatch, adapter)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN, _ADDED_ISIN}))
        original, missing = await asyncio.gather(
            adapter.get_warrant_listing_quote(found), adapter.get_warrant_listing_quote(absent)
        )
        clock[0] += timedelta(minutes=5)
        cached = await adapter.get_warrant_listing_quote(found)

    assert len(calls) == 1
    assert original.cache_status is CacheStatus.BYPASS
    assert missing.cache_status is cached.cache_status is CacheStatus.HIT
    assert missing.data is None
    evidence = original.source_file_evidence
    assert evidence is not None
    assert evidence.file_name == _FILE
    assert evidence.window_start == datetime(2026, 9, 16, 18, 45, tzinfo=UTC)
    assert evidence.window_end == datetime(2026, 9, 16, 19, tzinfo=UTC)
    assert evidence.sha256 == hashlib.sha256(payload).hexdigest()
    assert evidence.byte_count == len(payload)
    assert evidence.scan_completed_at == datetime(2026, 9, 16, 19, 6, tzinfo=UTC)
    assert evidence.gzip_integrity_verified is evidence.requested_instrument_in_scan is True
    assert evidence.matching_candidate_rows == 2
    assert evidence.instrument_result == "QUOTE_FOUND"
    assert cached.source_file_evidence == evidence
    assert missing.source_file_evidence == replace(
        evidence, matching_candidate_rows=0, instrument_result="NO_MATCHING_CANDIDATE"
    )
    assert not any(isin in str(asdict(evidence)) for isin in (_ISIN, _ADDED_ISIN, "IE000HFBJ0U0"))


@pytest.mark.asyncio
async def test_unscanned_requested_instrument_has_no_invented_file_evidence(monkeypatch):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, content=_PAYLOAD))
    ) as client:
        adapter = _adapter(client=client)
        _, outside_scope = _requests_and_identities(monkeypatch, adapter)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        result = await adapter.get_warrant_listing_quote(outside_scope)
    assert result.data is None
    assert result.source_file_evidence is None


@pytest.mark.asyncio
async def test_file_quote_found_does_not_promote_ask_only_to_a_bid(monkeypatch):
    payload = gzip.compress(b"DE000UN37224,18:55:00.000001,EUR,,100,1.24,100\n")
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, content=payload))
    ) as client:
        adapter = _adapter(client=client)
        request, _ = _requests_and_identities(monkeypatch, adapter)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        result = await adapter.get_warrant_listing_quote(request)
    assert result.data is not None and result.data.bid is None
    assert result.data.trading_status == "UNKNOWN"
    assert result.data.original_evidence is None
    assert result.source_file_evidence is not None
    assert result.source_file_evidence.instrument_result == "QUOTE_FOUND"


@pytest.mark.asyncio
async def test_expanded_tracked_isins_rescan_once_then_reuse_for_unchanged_or_reduced_set(
    monkeypatch,
) -> None:
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, content=_PAYLOAD)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        first, added = _requests_and_identities(monkeypatch, adapter)
        tracked = {_ISIN}
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value=tracked))
        original = await adapter.get_warrant_listing_quote(first)
        assert original.data is not None and original.data.bid == Decimal("1.23")

        # Mutating the caller's set must not mutate the cached scan evidence.
        tracked.add(_ADDED_ISIN)
        expanded = await adapter.get_warrant_listing_quote(added)
        assert expanded.data is not None
        assert expanded.data.bid == Decimal("2.34")
        assert expanded.data.ask == Decimal("2.35")
        assert expanded.data.isin == _ADDED_ISIN
        assert expanded.cache_status is CacheStatus.BYPASS
        assert len(calls) == 2

        unchanged = await adapter.get_warrant_listing_quote(first)
        tracked.remove(_ISIN)
        reduced = await adapter.get_warrant_listing_quote(added)
        assert unchanged.cache_status is reduced.cache_status is CacheStatus.HIT
        assert unchanged.retrieved_at == reduced.retrieved_at == expanded.retrieved_at
        assert len(calls) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("extra_row", [b"", b"DE000AB00001,18:56:00.000001,EUR,0,100,2.35,100\n"])
async def test_scanned_missing_or_invalid_isin_does_not_trigger_repeat_downloads(
    monkeypatch, extra_row
) -> None:
    calls = []

    def handler(request):
        calls.append(request)
        content = b"DE000UN37224,18:55:00.000001,EUR,1.23,100,1.24,100\n" + extra_row
        return httpx.Response(200, content=gzip.compress(content))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        first, added = _requests_and_identities(monkeypatch, adapter)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN, _ADDED_ISIN}))
        original = await adapter.get_warrant_listing_quote(first)
        for _ in range(2):
            if extra_row:
                with pytest.raises(
                    MarketDataInvalidResponseError, match="GETTEX_ROW_BID_NOT_POSITIVE"
                ):
                    await adapter.get_warrant_listing_quote(added)
            else:
                missing = await adapter.get_warrant_listing_quote(added)
                assert missing.data is None and missing.cache_status is CacheStatus.HIT
                assert missing.retrieved_at == original.retrieved_at
        assert len(calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "failure_payload",
    [_PAYLOAD[:-8], _PAYLOAD[:10] + b"\x07" + _PAYLOAD[11:], b""],
    ids=["truncated_gzip", "invalid_deflate", "empty_body"],
)
async def test_failed_expanded_scan_is_throttled_preserves_cache_and_recovers_at_deadline(
    monkeypatch,
    failure_payload,
) -> None:
    clock = [1000.0]
    monkeypatch.setattr(gettex_module, "monotonic", lambda: clock[0])
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, content=failure_payload if len(calls) == 2 else _PAYLOAD)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        first, added = _requests_and_identities(monkeypatch, adapter)
        tracked = {_ISIN}
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value=tracked))
        original = await adapter.get_warrant_listing_quote(first)
        tracked.add(_ADDED_ISIN)
        with pytest.raises(MarketDataInvalidResponseError, match="GETTEX_GZIP_INVALID"):
            await adapter.get_warrant_listing_quote(added)

        # The enlarged set remains active. Another listing and another workspace
        # must not download the same damaged file again or extend its deadline.
        for elapsed, request in (
            (20, added),
            (20, first),
            (19, replace(added, workspace_id=uuid4())),
        ):
            clock[0] += elapsed
            with pytest.raises(
                MarketDataRateLimitError, match="GETTEX_DELAYED_REQUEST_THROTTLED"
            ) as caught:
                await adapter.get_warrant_listing_quote(request)
            assert caught.value.retry_after == timedelta(seconds=1060 - clock[0])
            assert caught.value.retryable is True
        assert len(calls) == 2

        tracked.remove(_ADDED_ISIN)
        retained_cache = await adapter.get_warrant_listing_quote(first)
        assert retained_cache.cache_status is CacheStatus.HIT
        assert retained_cache.retrieved_at == original.retrieved_at
        assert retained_cache.data.observed_at == original.data.observed_at
        assert len(calls) == 2

        tracked.add(_ADDED_ISIN)
        clock[0] += 1
        recovered = await adapter.get_warrant_listing_quote(added)
        assert recovered.cache_status is CacheStatus.BYPASS
        assert recovered.data.isin == _ADDED_ISIN
        assert recovered.data.bid == Decimal("2.34")
        assert recovered.data.ask == Decimal("2.35")
        assert recovered.data.observed_at == datetime(2026, 9, 16, 18, 56, 0, 1, tzinfo=UTC)
        assert recovered.data.currency == "EUR"
        assert recovered.data.refresh_error is None and recovered.data.retained is False
        cached = await adapter.get_warrant_listing_quote(added)
        assert cached.cache_status is CacheStatus.HIT
        assert cached.retrieved_at == recovered.retrieved_at
        assert len(calls) == 3


@pytest.mark.asyncio
async def test_failed_file_backoff_does_not_block_another_mic_or_new_publication(
    monkeypatch,
):
    monkeypatch.setattr(gettex_module, "monotonic", lambda: 1000.0)
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(200, content=_PAYLOAD[:-8])
        if str(request.url).endswith("pretrade.20260916.19.15.mund.csv.gz"):
            return httpx.Response(
                200,
                content=gzip.compress(b"DE000UN37224,19:05:00.000001,EUR,1.25,100,1.26,100\n"),
            )
        return httpx.Response(200, content=_PAYLOAD)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        workspace = uuid4()
        with pytest.raises(MarketDataInvalidResponseError, match="GETTEX_GZIP_INVALID"):
            await adapter._quotes_for(workspace, "MUND", _AS_OF)

        other_mic, hit = await adapter._quotes_for(workspace, "MUNC", _AS_OF)
        assert hit is False
        assert other_mic.batch.quotes[_ISIN].mic == "MUNC"
        assert other_mic.batch.quotes[_ISIN].bid == Decimal("1.23")

        new_file, hit = await adapter._quotes_for(workspace, "MUND", _AS_OF + timedelta(minutes=15))
        assert hit is False
        assert new_file.batch.quotes[_ISIN].observed_at == datetime(
            2026, 9, 16, 19, 5, 0, 1, tzinfo=UTC
        )
        assert new_file.batch.quotes[_ISIN].bid == Decimal("1.25")
        assert len(calls) == 3


@pytest.mark.asyncio
async def test_cache_is_isolated_by_workspace_and_mic(monkeypatch) -> None:
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, content=_PAYLOAD)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        first_workspace, second_workspace = uuid4(), uuid4()
        for workspace, mic in (
            (first_workspace, "MUND"),
            (second_workspace, "MUND"),
            (first_workspace, "MUNC"),
        ):
            _, hit = await adapter._quotes_for(workspace, mic, _AS_OF)
            assert hit is False
            _, hit = await adapter._quotes_for(workspace, mic, _AS_OF)
            assert hit is True
    assert len(calls) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("retry_after", "expected_seconds"),
    [
        ("120", 120),
        (None, 60),
        ("invalid", 60),
        ("-1", 60),
        ("0", 60),
        ("9" * 100, 60),
        ("300000000000", 99_999_999_999),
    ],
)
async def test_rate_limit_preserves_existing_error_contract_and_retry_after(
    monkeypatch, retry_after, expected_seconds
) -> None:
    calls = []
    monkeypatch.setattr(gettex_module, "monotonic", lambda: 1000.0)

    def handler(request):
        calls.append(request)
        headers = {} if retry_after is None else {"Retry-After": retry_after}
        return httpx.Response(429, headers=headers)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        for code in ("GETTEX_DELAYED_RATE_LIMITED", "GETTEX_DELAYED_REQUEST_THROTTLED"):
            with pytest.raises(MarketDataRateLimitError, match=code) as caught:
                await adapter._download(_FILE, {_ISIN})
            error = caught.value
            assert error.provider is MarketDataProvider.GETTEX_DELAYED
            assert error.capability is MarketDataCapability.WARRANT_LISTING_QUOTE
            assert error.retryable is True
            assert error.retry_after == timedelta(seconds=expected_seconds)
    assert len(calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("retry_after", "expected_seconds"),
    [
        ("Fri, 30 Oct 2026 12:02:00 GMT", 120),
        ("Fri, 30 Oct 2026 11:59:00 GMT", 60),
        ("Fri, 30 Oct 2026 12:02:00", 60),
    ],
)
async def test_rate_limit_http_date_uses_receipt_time(monkeypatch, retry_after, expected_seconds):
    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 10, 30, 12, tzinfo=UTC)

    monkeypatch.setattr(gettex_module, "datetime", FrozenDatetime)
    monkeypatch.setattr(gettex_module, "monotonic", lambda: 1000.0)
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(429, headers={"Retry-After": retry_after})
        )
    ) as client:
        adapter = _adapter(client=client)
        with pytest.raises(MarketDataRateLimitError) as caught:
            await adapter._download(_FILE, {_ISIN})
        assert caught.value.retry_after == timedelta(seconds=expected_seconds)


@pytest.mark.asyncio
async def test_rate_limit_blocks_new_scans_across_workspace_mic_and_recovers_at_deadline(
    monkeypatch,
) -> None:
    clock = [1000.0]
    monkeypatch.setattr(gettex_module, "monotonic", lambda: clock[0])
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 2:
            return httpx.Response(429, headers={"Retry-After": "120"})
        return httpx.Response(200, content=_PAYLOAD)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        tracked = {_ISIN}
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value=tracked))
        workspace = uuid4()
        original, _ = await adapter._quotes_for(workspace, "MUND", _AS_OF)
        tracked.add(_ADDED_ISIN)
        with pytest.raises(MarketDataRateLimitError, match="GETTEX_DELAYED_RATE_LIMITED"):
            await adapter._quotes_for(workspace, "MUND", _AS_OF)
        clock[0] += 30
        for different_workspace, mic in ((uuid4(), "MUND"), (workspace, "MUNC")):
            with pytest.raises(
                MarketDataRateLimitError, match="GETTEX_DELAYED_REQUEST_THROTTLED"
            ) as caught:
                await adapter._quotes_for(different_workspace, mic, _AS_OF)
            assert caught.value.retry_after == timedelta(seconds=90)
        assert len(calls) == 2
        assert not adapter._missing_until

        tracked.remove(_ADDED_ISIN)
        cached, hit = await adapter._quotes_for(workspace, "MUND", _AS_OF)
        assert hit is True and cached == original
        tracked.add(_ADDED_ISIN)
        clock[0] += 90
        recovered, hit = await adapter._quotes_for(workspace, "MUND", _AS_OF)
        assert hit is False and set(recovered.batch.quotes) == {_ISIN, _ADDED_ISIN}
        assert len(calls) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "content_length",
    ["", "broken", "-1", "+10", "1.5", "10, 10", "9" * 5000],
    ids=["empty", "text", "negative", "signed", "decimal", "duplicate", "overflow"],
)
async def test_invalid_content_length_is_typed_and_non_retryable(content_length) -> None:
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200, headers={"Content-Length": content_length}, content=_PAYLOAD
            )
        )
    ) as client:
        adapter = _adapter(client=client)
        with pytest.raises(
            MarketDataInvalidResponseError, match="GETTEX_DELAYED_CONTENT_LENGTH_INVALID"
        ) as caught:
            await adapter._download(_FILE, {_ISIN})
        assert caught.value.retryable is False


@pytest.mark.asyncio
@pytest.mark.parametrize("difference", [-1, 1])
async def test_content_length_mismatch_never_accepts_a_partial_or_changed_file(difference):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                headers={"Content-Length": str(len(_PAYLOAD) + difference)},
                content=_PAYLOAD,
            )
        )
    ) as client:
        with pytest.raises(
            MarketDataInvalidResponseError, match="GETTEX_DELAYED_CONTENT_LENGTH_MISMATCH"
        ):
            await _adapter(client=client)._download(_FILE, {_ISIN})


@pytest.mark.asyncio
@pytest.mark.parametrize("with_content_length", [False, True])
@pytest.mark.parametrize("valid_empty_gzip", [False, True])
async def test_empty_http_body_is_distinct_from_a_valid_empty_gzip(
    with_content_length, valid_empty_gzip
):
    payload = gzip.compress(b"") if valid_empty_gzip else b""

    class PayloadStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield payload

    headers = {"Content-Length": str(len(payload))} if with_content_length else {}
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, headers=headers, stream=PayloadStream())
        )
    ) as client:
        adapter = _adapter(client=client)
        if valid_empty_gzip:
            loaded = await adapter._download(_FILE, {_ISIN})
            assert loaded is not None
            assert loaded.batch.quotes == {} and loaded.batch.errors == {}
        else:
            with pytest.raises(MarketDataInvalidResponseError, match="GETTEX_GZIP_INVALID"):
                await adapter._download(_FILE, {_ISIN})


@pytest.mark.asyncio
async def test_outer_http_gzip_length_is_not_compared_with_decoded_file_length():
    encoded_payload = gzip.compress(_PAYLOAD)
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                headers={"Content-Length": str(len(encoded_payload)), "Content-Encoding": "gzip"},
                content=encoded_payload,
            )
        )
    ) as client:
        loaded = await _adapter(client=client)._download(_FILE, {_ISIN})
        assert loaded is not None
        assert loaded.batch.quotes[_ISIN].bid == Decimal("1.23")
        assert loaded.sha256 == hashlib.sha256(_PAYLOAD).hexdigest()
        assert loaded.byte_count == len(_PAYLOAD)
        assert loaded.sha256 != hashlib.sha256(encoded_payload).hexdigest()


@pytest.mark.asyncio
@pytest.mark.parametrize("too_large", [False, True])
async def test_stream_without_content_length_still_requires_complete_bounded_gzip(too_large):
    class PayloadStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield _PAYLOAD[:10]
            yield _PAYLOAD[10:]

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, stream=PayloadStream()))
    ) as client:
        adapter = _adapter(
            client=client, max_download_bytes=len(_PAYLOAD) - 1 if too_large else len(_PAYLOAD)
        )
        if too_large:
            with pytest.raises(
                MarketDataInvalidResponseError, match="GETTEX_DELAYED_FILE_TOO_LARGE"
            ):
                await adapter._download(_FILE, {_ISIN})
        else:
            loaded = await adapter._download(_FILE, {_ISIN})
            assert loaded is not None and loaded.batch.quotes[_ISIN].ask == Decimal("1.24")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "error_type", "code", "retryable"),
    [
        (401, MarketDataAuthenticationError, "GETTEX_DELAYED_AUTHENTICATION_REQUIRED", False),
        (403, MarketDataAuthorizationError, "GETTEX_DELAYED_ACCESS_FORBIDDEN", False),
        (500, MarketDataUnavailableError, "GETTEX_DELAYED_UPSTREAM_UNAVAILABLE", True),
        (503, MarketDataUnavailableError, "GETTEX_DELAYED_UPSTREAM_UNAVAILABLE", True),
        (206, MarketDataInvalidResponseError, "GETTEX_DELAYED_UNEXPECTED_HTTP_206", False),
        (302, MarketDataInvalidResponseError, "GETTEX_DELAYED_UNEXPECTED_HTTP_302", False),
    ],
)
async def test_http_failures_preserve_provider_contract_and_never_try_an_older_window(
    monkeypatch, status, error_type, code, retryable
):
    monkeypatch.setattr(gettex_module, "monotonic", lambda: 1000.0)
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(status)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        with pytest.raises(error_type, match=code) as caught:
            await adapter._quotes_for(uuid4(), "MUND", _AS_OF)
        assert caught.value.retryable is retryable
        assert caught.value.provider is MarketDataProvider.GETTEX_DELAYED
        assert caught.value.capability is MarketDataCapability.WARRANT_LISTING_QUOTE
        with pytest.raises(
            MarketDataRateLimitError, match="GETTEX_DELAYED_REQUEST_THROTTLED"
        ) as deferred:
            await adapter._quotes_for(uuid4(), "MUND", _AS_OF)
        wait = 3600 if status in {401, 403} else 300 if status >= 500 else 60
        assert deferred.value.retry_after == timedelta(seconds=wait)
        assert len(calls) == 1
        assert not adapter._missing_until


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, MarketDataAuthenticationError),
        (403, MarketDataAuthorizationError),
        (503, MarketDataUnavailableError),
    ],
)
async def test_gettex_access_pause_spans_mics_and_resumes_once(monkeypatch, status, error):
    clock = 1000.0
    monkeypatch.setattr(gettex_module, "monotonic", lambda: clock)
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(status, headers={"Retry-After": "7200"})
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        with pytest.raises(error) as failure:
            await adapter._download(_FILE, {_ISIN})
        clock += 7199
        other = _FILE.replace(".mund.", ".munc.")
        with pytest.raises(MarketDataRateLimitError) as waiting:
            await adapter._download(other, {_ADDED_ISIN})
        assert waiting.value.retry_after == timedelta(seconds=1)
        assert waiting.value.cause_reason == str(failure.value)
        assert len(calls) == 1
        clock += 1
        assert await adapter._download(other, {_ADDED_ISIN}) is None
        assert len(calls) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("transport_error", "code"),
    [
        (httpx.ReadTimeout, "GETTEX_DELAYED_TIMEOUT"),
        (httpx.ConnectError, "GETTEX_DELAYED_NETWORK_ERROR"),
    ],
)
async def test_transport_errors_are_retryable_and_do_not_fall_back(
    monkeypatch, transport_error, code
):
    monkeypatch.setattr(gettex_module, "monotonic", lambda: 1000.0)
    calls = []

    def handler(request):
        calls.append(request)
        raise transport_error("synthetic failure", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        with pytest.raises(MarketDataUnavailableError, match=code) as caught:
            await adapter._quotes_for(uuid4(), "MUND", _AS_OF)
        assert caught.value.retryable is True
        with pytest.raises(
            MarketDataRateLimitError, match="GETTEX_DELAYED_REQUEST_THROTTLED"
        ) as deferred:
            await adapter._quotes_for(uuid4(), "MUNC", _AS_OF)
        assert deferred.value.retry_after == timedelta(seconds=60)
        assert len(calls) == 1


@pytest.mark.asyncio
async def test_only_missing_file_allows_previous_window_with_original_quote_time(monkeypatch):
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(404)
        return httpx.Response(
            200, content=gzip.compress(b"DE000UN37224,18:40:00.000001,EUR,1.23,100,1.24,100\n")
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        first, _ = _requests_and_identities(monkeypatch, adapter)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        result = await adapter.get_warrant_listing_quote(first)
        cached = await adapter.get_warrant_listing_quote(first)
        assert result.data.observed_at == datetime(2026, 9, 16, 18, 40, 0, 1, tzinfo=UTC)
        assert result.data.source_mode == "OFFICIAL_DELAYED_PRETRADE"
        assert result.data.feed_delay_seconds == 900 and result.data.trading_status == "UNKNOWN"
        assert cached.retrieved_at == result.retrieved_at and cached.cache_status is CacheStatus.HIT
        evidence = result.source_file_evidence
        assert evidence is not None
        assert evidence.file_name == "pretrade.20260916.18.45.mund.csv.gz"
        assert evidence.window_end == datetime(2026, 9, 16, 18, 45, tzinfo=UTC)
        assert evidence.scan_completed_at == result.retrieved_at
        assert cached.source_file_evidence == evidence
        assert len(calls) == 2
        assert str(calls[1].url).endswith("pretrade.20260916.18.45.mund.csv.gz")


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [b"<html>changed provider response</html>", _PAYLOAD[:-8]])
async def test_changed_or_truncated_payload_never_becomes_a_success(payload):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, content=payload))
    ) as client:
        with pytest.raises(MarketDataInvalidResponseError, match="GETTEX_GZIP_INVALID"):
            await _adapter(client=client)._download(_FILE, {_ISIN})


@pytest.mark.asyncio
@pytest.mark.parametrize("currency", ["", "USD"])
async def test_missing_or_conflicting_feed_currency_is_not_replaced(monkeypatch, currency):
    payload = gzip.compress(f"{_ISIN},18:55:00.000001,{currency},1.23,100,1.24,100\n".encode())
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, content=payload))
    ) as client:
        adapter = _adapter(client=client)
        first, _ = _requests_and_identities(monkeypatch, adapter)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        code = "GETTEX_ROW_CURRENCY_INVALID" if not currency else "GETTEX_DELAYED_CURRENCY_MISMATCH"
        with pytest.raises(MarketDataInvalidResponseError, match=code):
            await adapter.get_warrant_listing_quote(first)


@pytest.mark.asyncio
async def test_expected_currency_mismatch_rejects_before_downloading(monkeypatch):
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: pytest.fail("unexpected HTTP"))
    )
    async with client:
        adapter = _adapter(client=client)
        first, _ = _requests_and_identities(monkeypatch, adapter)
        with pytest.raises(
            MarketDataInvalidResponseError, match="GETTEX_DELAYED_EXPECTED_CURRENCY_MISMATCH"
        ):
            await adapter.get_warrant_listing_quote(replace(first, expected_currency="USD"))


@pytest.mark.asyncio
async def test_quote_first_includes_pending_isins_without_another_download(monkeypatch):
    workspace, other = uuid4(), uuid4()
    calls = []

    def handler(request):
        calls.append(request.url.path)
        row = ",18:55:00.000001,EUR,1.20,10,1.22,10"
        data = _ISIN + row + "\n" + _ADDED_ISIN + row
        if ".munc." in request.url.path:
            data = "DE000BASF111" + row
        return httpx.Response(200, content=gzip.compress(data.encode()))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        pending = frozenset({_ADDED_ISIN})
        adapter.set_pending_targets(workspace, pending | {"INVALID"})
        first, _ = await adapter._quotes_for(workspace, "MUND", _AS_OF)
        assert "INVALID" not in first.tracked_isins
        evidence = await adapter.discover_route(
            workspace, _ADDED_ISIN, as_of=_AS_OF, discovery_isins=pending
        )
        assert evidence.isin == _ADDED_ISIN and evidence.sha256 == first.sha256
        assert len(calls) == 2
        isolated, _ = await adapter._quotes_for(other, "MUND", _AS_OF)
        assert _ADDED_ISIN not in isolated.tracked_isins
        adapter.set_pending_targets(workspace, frozenset())
        adapter._cache.clear()
        reduced, _ = await adapter._quotes_for(workspace, "MUND", _AS_OF)
        assert _ADDED_ISIN not in reduced.tracked_isins


@pytest.mark.asyncio
async def test_discovery_shares_both_venue_scans_with_next_candidate_and_mapped_quotes(monkeypatch):
    workspace = uuid4()
    scope = frozenset({_ISIN, _ADDED_ISIN})
    calls = []

    def handler(request):
        calls.append(request.url.path)
        rows = (
            _ISIN + ",18:55:00.000001,EUR,1.20,10,1.22,10"
            if ".mund." in request.url.path
            else _ADDED_ISIN + ",18:56:00.000001,USD,2.30,10,2.35,10"
        )
        return httpx.Response(200, content=gzip.compress(rows.encode()))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value=set()))
        first = await adapter.discover_route(workspace, _ISIN, as_of=_AS_OF, discovery_isins=scope)
        second = await adapter.discover_route(
            workspace, _ADDED_ISIN, as_of=_AS_OF, discovery_isins=scope
        )
        assert first.mic == "MUND" and first.currency == "EUR" and first.isin == _ISIN
        assert second.mic == "MUNC" and second.currency == "USD" and second.isin == _ADDED_ISIN
        assert first.sha256 == second.other_sha256
        assert first.file_name == second.other_file_name
        assert second.sha256 == first.other_sha256
        assert second.file_name == first.other_file_name

        # A normal quote still requires a listing/verified mapping, then uses this scan.
        identity = QuoteIdentity("mapped", _ISIN, None, "EUR", "MUND", "MUND")
        monkeypatch.setattr(adapter, "_resolve_identity", AsyncMock(return_value=identity))
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        quote = await adapter.get_warrant_listing_quote(
            WarrantQuoteRequest(workspace, uuid4(), uuid4(), _AS_OF)
        )
        assert quote.cache_status == CacheStatus.HIT
        assert quote.data.bid == Decimal("1.20")
        assert quote.source_file_evidence.sha256 == first.sha256
        assert len(calls) == 2


@pytest.mark.parametrize(
    ("mund", "munc", "reason"),
    [
        ("", "", "GETTEX_DISCOVERY_NO_MATCH"),
        ("EUR,1,1,2,1", "EUR,1,1,2,1", "GETTEX_DISCOVERY_AMBIGUOUS_MIC"),
        ("EUR,1,1,2,1", "EUR,1,1,0,1", "GETTEX_ROW_ASK_NOT_POSITIVE"),
        ("EUR,,0,2,1", "", "GETTEX_DISCOVERY_MISSING_BID"),
        ("EUR,1,1,,0", "", "GETTEX_DISCOVERY_MISSING_ASK"),
        (
            "EUR,1,1,2,1\n" + _ISIN + ",18:56:00.000001,USD,1,1,2,1",
            "",
            "GETTEX_ROW_CURRENCY_CONFLICT",
        ),
    ],
)
@pytest.mark.asyncio
async def test_discovery_rejects_missing_ambiguous_and_invalid_evidence(
    monkeypatch, mund, munc, reason
):
    def handler(request):
        suffix = mund if ".mund." in request.url.path else munc
        # A different ISIN in a fully scanned file never establishes a target route.
        row = (
            _ISIN + ",18:55:00.000001," + suffix
            if suffix
            else _ADDED_ISIN + ",18:55:00.000001,EUR,1,1,2,1"
        )
        return httpx.Response(200, content=gzip.compress(row.encode()))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value=set()))
        assert (
            await adapter.discover_route(uuid4(), _ISIN, as_of=_AS_OF, discovery_isins=frozenset())
            == reason
        )


@pytest.mark.asyncio
async def test_discovery_recovers_when_second_mic_finishes_publishing(monkeypatch):
    workspace = uuid4()
    clock = 1000
    published = False
    calls = []
    monkeypatch.setattr(gettex_module, "monotonic", lambda: clock)

    def handler(request):
        name = request.url.path.split("/")[-1]
        calls.append(name)
        if ".mund." in name:
            return httpx.Response(200, content=_PAYLOAD)
        if ".19.00." in name and not published:
            return httpx.Response(404)
        clock_field = "18:55:00.000001" if ".19.00." in name else "18:40:00.000001"
        row = f"{_ADDED_ISIN},{clock_field},EUR,1,1,2,1".encode()
        return httpx.Response(200, content=gzip.compress(row))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client, unavailable_retry_seconds=60)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value=set()))

        async def discover():
            return await adapter.discover_route(
                workspace,
                _ISIN,
                as_of=_AS_OF + timedelta(seconds=clock - 1000),
                discovery_isins=frozenset(),
            )

        assert await discover() == "GETTEX_DISCOVERY_WINDOWS_DIFFER"
        assert len(calls) == 3
        published = True
        clock += 59
        assert await discover() == "GETTEX_DISCOVERY_WINDOWS_DIFFER"
        assert len(calls) == 3
        clock += 1
        evidence = await discover()
        assert evidence.mic == "MUND" and evidence.file_name == _FILE
        assert evidence.other_file_name == calls[-1] == "pretrade.20260916.19.00.munc.csv.gz"
        assert len(calls) == 4


@pytest.mark.asyncio
@pytest.mark.parametrize("field", [f'"{_ISIN}"', f"\ufeff{_ISIN}"])
async def test_unqualified_identity_on_other_venue_prevents_discovery(monkeypatch, field):
    def handler(request):
        prefix = _ISIN if ".mund." in request.url.path else field
        row = f"{prefix},18:55:00.000001,EUR,1,1,2,1"
        return httpx.Response(200, content=gzip.compress(row.encode()))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value=set()))
        result = await adapter.discover_route(
            uuid4(), _ISIN, as_of=_AS_OF, discovery_isins=frozenset()
        )
        assert result == "GETTEX_DISCOVERY_UNVERIFIED_ROW_FORMAT"


@pytest.mark.parametrize(
    "other_data",
    [
        b"",
        b"<html>File unavailable</html>",
        b"SERVICE ERROR,TRY LATER",
        b"DE000AB00001,wrong schema",
        b"<Error/>\nDE000AB00001,18:55:00.000001,EUR,1,1,2,1",
    ],
)
@pytest.mark.asyncio
async def test_discovery_rejects_gzip_without_verified_countervenue_publication(
    monkeypatch, other_data
):
    def handler(request):
        content = _PAYLOAD if ".mund." in request.url.path else gzip.compress(other_data)
        return httpx.Response(200, content=content)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        workspace = uuid4()
        result = await adapter.discover_route(
            workspace, _ISIN, as_of=_AS_OF, discovery_isins=frozenset()
        )
        assert result == "GETTEX_DISCOVERY_UNVERIFIED_PUBLICATION"
        # Existing mapped routes keep the quote owner's original no-match semantics.
        identity = QuoteIdentity("mapped", _ISIN, None, "EUR", "MUNC", "MUNC")
        monkeypatch.setattr(adapter, "_resolve_identity", AsyncMock(return_value=identity))
        quote = await adapter.get_warrant_listing_quote(
            WarrantQuoteRequest(workspace, uuid4(), uuid4(), _AS_OF)
        )
        assert quote.data is None and quote.cache_status == CacheStatus.HIT


@pytest.mark.asyncio
@pytest.mark.parametrize("discover_first", [False, True])
async def test_mapped_recovery_does_not_expand_discovery_on_shared_file_cache(
    monkeypatch, discover_first
):
    calls = []

    def handler(request):
        calls.append(request.url.path)
        rows = (
            f"{_ADDED_ISIN},18:49:00.000001,EUR,1.20,100,0,0\n"
            f"{_ADDED_ISIN},18:51:00.000001,EUR,1.21,100,1.23,100\n"
            if ".mund." in request.url.path
            else f"{_ISIN},18:55:00.000001,EUR,1.20,10,1.22,10\n"
        )
        return httpx.Response(200, content=gzip.compress(rows.encode()))

    workspace = uuid4()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        identity = QuoteIdentity("mapped", _ADDED_ISIN, None, "EUR", "MUND", "MUND")
        monkeypatch.setattr(adapter, "_resolve_identity", AsyncMock(return_value=identity))
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ADDED_ISIN}))

        async def quote():
            observed = await adapter.get_warrant_listing_quote(
                WarrantQuoteRequest(workspace, uuid4(), uuid4(), _AS_OF)
            )
            assert observed.data is not None
            assert observed.data.bid == Decimal("1.21")
            assert observed.data.ask == Decimal("1.23")
            assert observed.data.observed_at == datetime(2026, 9, 16, 18, 51, 0, 1, tzinfo=UTC)
            assert observed.source_file_evidence.gzip_integrity_verified
            assert observed.source_file_evidence.matching_candidate_rows == 2

        async def discover():
            assert (
                await adapter.discover_route(
                    workspace, _ADDED_ISIN, as_of=_AS_OF, discovery_isins=frozenset({_ADDED_ISIN})
                )
                == "GETTEX_ROW_ASK_NOT_POSITIVE"
            )

        if discover_first:
            await discover()
            await quote()
        else:
            await quote()
            await discover()
        assert len(calls) == 1


@pytest.mark.parametrize(
    ("as_of", "first_file"),
    [
        (datetime(2026, 9, 27, 12, tzinfo=UTC), "pretrade.20260925.20.00.mund.csv.gz"),
        (datetime(2026, 12, 27, 9, tzinfo=UTC), "pretrade.20261223.21.00.mund.csv.gz"),
        (datetime(2027, 1, 2, 9, tzinfo=UTC), "pretrade.20261230.13.00.mund.csv.gz"),
        (datetime(2027, 3, 29, 9, tzinfo=UTC), "pretrade.20270325.21.00.mund.csv.gz"),
        (
            datetime(2026, 12, 28, 8, 25, tzinfo=UTC),
            "pretrade.20261228.08.15.mund.csv.gz",
        ),
        (datetime(2028, 1, 2, 12, tzinfo=UTC), "pretrade.20280102.12.00.mund.csv.gz"),
    ],
)
def test_closed_day_candidate_windows_are_anchored_to_reviewed_last_session(as_of, first_file):
    adapter = _adapter()
    names = adapter._candidate_file_names(as_of, "MUND")
    assert len(names) == 3
    assert names[0] == first_file


@pytest.mark.asyncio
async def test_historical_file_recovery_preserves_original_price_clock_and_status(
    monkeypatch,
):
    as_of = datetime(2026, 9, 27, 12, tzinfo=UTC)
    observed = datetime(2026, 9, 25, 19, 59, 0, 1, tzinfo=UTC)
    requests = []
    payload = gzip.compress(b"DE000UN37224,19:59:00.000001,EUR,1.20,100,1.21,100\n")

    def reply(request):
        requests.append(str(request.url))
        return httpx.Response(200, content=payload)

    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = _adapter(client=client)
        workspace, listing = uuid4(), uuid4()
        identity = QuoteIdentity(
            key="synthetic",
            warrant_id=uuid4(),
            warrant_listing_id=listing,
            isin="DE000UN37224",
            wkn=None,
            currency="EUR",
            mic="MUND",
            exchange="MUND",
        )
        monkeypatch.setattr(adapter, "_resolve_identity", AsyncMock(return_value=identity))
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={identity.isin}))
        request = WarrantQuoteRequest(workspace, listing, uuid4(), as_of)
        result = await adapter.get_warrant_listing_quote(request)
        cached = await adapter.get_warrant_listing_quote(request)
    assert len(requests) == 1 and requests[0].endswith("pretrade.20260925.20.00.mund.csv.gz")
    assert result.data is not None and cached.data is not None
    assert result.data.observed_at == cached.data.observed_at == observed
    assert result.retrieved_at == cached.retrieved_at
    assert result.data.trading_status == "UNKNOWN"
    assert result.data.bid == Decimal("1.20")


@pytest.mark.parametrize(
    ("at", "end"),
    [
        ("2026-12-29T21:14:59.999999Z", None),
        ("2026-12-29T21:15:00Z", "2026-12-29T21:00:00Z"),
        ("2026-12-29T21:25:19Z", "2026-12-29T21:00:00Z"),
        ("2026-12-30T06:59:59Z", "2026-12-29T21:00:00Z"),
        ("2026-12-30T07:00:00Z", None),
        ("2026-12-30T13:14:59Z", None),
        ("2026-12-30T13:15:00Z", "2026-12-30T13:00:00Z"),
        ("2026-12-30T21:25:19Z", "2026-12-30T13:00:00Z"),
        ("2027-01-04T06:59:59Z", "2026-12-30T13:00:00Z"),
        ("2027-01-04T07:00:00Z", None),
        ("2027-06-10T20:25:19Z", "2027-06-10T20:00:00Z"),
        ("2028-01-03T21:25:19Z", None),
    ],
)
def test_certificate_closing_file_follows_reviewed_local_hours(at, end):
    as_of = datetime.fromisoformat(at)
    assert gettex_closing_file_end(as_of) == (datetime.fromisoformat(end) if end else None)
    assert gettex_closing_file_end(as_of.replace(tzinfo=None)) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("hour", [13, 21])
@pytest.mark.parametrize("mic", ["MUND", "MUNC"])
async def test_closing_file_keeps_original_clock_for_valuation_only(monkeypatch, hour, mic):
    close = datetime(2026, 12, 30 if hour == 13 else 29, hour, tzinfo=UTC)
    observed = close - timedelta(microseconds=1)
    clock = [close + timedelta(minutes=15)]
    calls = []

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock[0]

    def reply(request):
        calls.append(request.url.path)
        row = f"{_ISIN},{observed:%H:%M:%S.%f},EUR,1.20,100,1.21,100\n"
        return httpx.Response(200, content=gzip.compress(row.encode()))

    monkeypatch.setattr(gettex_module, "datetime", Clock)
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = _adapter(client=client)
        request = WarrantQuoteRequest(uuid4(), uuid4(), uuid4(), clock[0])
        identity = QuoteIdentity(
            "closing", _ISIN, None, "EUR", mic, mic, warrant_listing_id=request.warrant_listing_id
        )
        monkeypatch.setattr(adapter, "_resolve_identity", AsyncMock(return_value=identity))
        monkeypatch.setattr(adapter, "_tracked_isins", AsyncMock(return_value={_ISIN}))
        for minutes in (15, 25, 45):
            clock[0] = close + timedelta(minutes=minutes)
            result = await adapter.get_warrant_listing_quote(replace(request, as_of=clock[0]))
            assert result.retrieved_at == request.as_of
            assert result.cache_status == (CacheStatus.BYPASS if minutes == 15 else CacheStatus.HIT)
            quote = result.data
            assert quote.observed_at == observed and quote.trading_status == "UNKNOWN"
            assert quote.max_quote_age_seconds == 900
            assert result.source_file_evidence.window_end == close
            assert (
                TradingSessionFreshnessPolicy().classify(
                    observed_at=observed,
                    retrieved_at=clock[0],
                    max_age_seconds=quote.max_quote_age_seconds,
                    trading_status=quote.trading_status,
                    gettex_delayed=True,
                )
                is QuoteFreshness.LAST_AVAILABLE
            )
            rule = assess_indicative_rule_quote(
                result,
                identity=identity,
                provider=MarketDataProvider.GETTEX_DELAYED.value,
                now=clock[0],
                max_age_seconds=3600,
            )
            assert not rule.eligible and rule.reason == "WARRANT_QUOTE_STALE"
        assert len(calls) == 1
        assert calls[0].endswith(f"pretrade.{close:%Y%m%d.%H.%M}.{mic.lower()}.csv.gz")
