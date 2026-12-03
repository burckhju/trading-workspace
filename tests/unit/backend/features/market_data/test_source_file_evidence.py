"""Bounded scan provenance stays separate from price qualification and legacy payloads."""

from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import TypeAdapter

from app.features.market_data.domain.enums import (
    CacheStatus,
    MarketDataCapability,
    MarketDataProvider,
    QualityStatus,
)
from app.features.market_data.domain.errors import InvalidMarketDataValue
from app.features.market_data.domain.source_file_evidence import SourceFileEvidence
from app.features.market_data.service.types import MarketDataResult

SCAN_AT = datetime(2026, 9, 16, 21, 6, tzinfo=UTC)


def evidence() -> SourceFileEvidence:
    return SourceFileEvidence(
        file_name="pretrade.20260916.21.00.mund.csv.gz",
        window_start=SCAN_AT.replace(hour=20, minute=45),
        window_end=SCAN_AT.replace(minute=0),
        sha256="a" * 64,
        byte_count=123,
        gzip_integrity_verified=True,
        scan_completed_at=SCAN_AT,
        requested_instrument_in_scan=True,
        matching_candidate_rows=0,
        instrument_result="NO_MATCHING_CANDIDATE",
    )


def test_source_file_evidence_is_immutable_and_does_not_assert_price_qualification() -> None:
    original = evidence()
    with pytest.raises(FrozenInstanceError):
        original.byte_count = 456  # type: ignore[misc]
    recognized = replace(original, matching_candidate_rows=2, instrument_result="QUOTE_FOUND")
    assert recognized.scan_completed_at == original.scan_completed_at
    # No wall-clock gate changes existing treatment of a future-named file.
    assert replace(original, scan_completed_at=SCAN_AT - timedelta(days=1))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("file_name", ""),
        ("file_name", "a" * 201),
        ("file_name", "folder/private.csv.gz"),
        ("file_name", "file\n.csv.gz"),
        ("window_start", SCAN_AT.replace(tzinfo=None)),
        ("window_end", SCAN_AT.astimezone(timezone(timedelta(hours=1)))),
        ("scan_completed_at", SCAN_AT.replace(tzinfo=None)),
        ("window_end", SCAN_AT.replace(hour=20, minute=45)),
        ("sha256", "A" * 64),
        ("sha256", "not-a-hash"),
        ("byte_count", 0),
        ("byte_count", True),
        ("gzip_integrity_verified", False),
        ("requested_instrument_in_scan", False),
        ("matching_candidate_rows", -1),
        ("matching_candidate_rows", True),
        ("instrument_result", "QUOTE_FOUND"),
        ("instrument_result", "UNKNOWN"),
    ],
)
def test_source_file_evidence_rejects_incomplete_or_contradictory_facts(field, value) -> None:
    with pytest.raises(InvalidMarketDataValue):
        replace(evidence(), **{field: value})


def test_market_data_result_roundtrip_preserves_file_evidence_and_reads_legacy_none() -> None:
    adapter = TypeAdapter(MarketDataResult[None])
    original = MarketDataResult(
        data=None,
        provider=MarketDataProvider.GETTEX_DELAYED,
        capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
        correlation_id=uuid4(),
        retrieved_at=SCAN_AT,
        cache_status=CacheStatus.HIT,
        quality_status=QualityStatus.VALID,
        warnings=(),
        retry_count=0,
        provider_call_cost=0,
        source_file_evidence=evidence(),
    )
    payload = adapter.dump_python(original, mode="json")
    restored = adapter.validate_python(payload)
    assert restored == original
    assert restored.source_file_evidence == evidence()
    legacy = {key: value for key, value in payload.items() if key != "source_file_evidence"}
    assert adapter.validate_python(legacy).source_file_evidence is None
    payload["source_file_evidence"] = None
    assert adapter.validate_python(payload).source_file_evidence is None
