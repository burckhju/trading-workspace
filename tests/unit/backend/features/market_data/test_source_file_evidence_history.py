"""Preserve attempt-file facts through SQL without relabelling a retained price."""

from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.unit.backend.features.market_data import test_gettex_retention_regression as fixtures
from tests.unit.backend.features.market_data.test_retained_quotes import SqlDatabase

from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.domain.source_file_evidence import SourceFileEvidence
from app.features.market_data.persistence.models import (
    WarrantQuoteObservationModel,
    WarrantQuoteSampleModel,
)
from app.features.market_data.service.quote_history import QuoteHistoryReader, QuoteHistoryReport
from app.features.market_data.service.retained_quotes import RetainedWarrantQuoteProvider
from app.features.market_data.service.types import MarketDataResult

context = fixtures.context
gettex_context = fixtures.gettex_context


def evidence(at, *, absent=False, digest="a"):
    end = at.replace(minute=at.minute // 15 * 15, second=0, microsecond=0)
    return SourceFileEvidence(
        file_name=f"pretrade.{end:%Y%m%d.%H.%M}.mund.csv.gz",
        window_start=end - timedelta(minutes=15),
        window_end=end,
        sha256=digest * 64,
        byte_count=120,
        gzip_integrity_verified=True,
        scan_completed_at=at,
        requested_instrument_in_scan=True,
        matching_candidate_rows=0 if absent else 2,
        instrument_result="NO_MATCHING_CANDIDATE" if absent else "QUOTE_FOUND",
    )


async def capture(c, at):
    return await RetainedWarrantQuoteProvider(
        c.database, c.provider, fixtures.PROVIDER, capture_clock=lambda: at
    ).get_warrant_listing_quote(c.request)


async def report(c, at):
    async with c.database.session_context() as session:
        return await QuoteHistoryReader(session).report(
            c.request.workspace_id, c.warrant, now=at, days=1
        )


@pytest.mark.asyncio
async def test_empty_scan_is_persisted_separately_from_retained_quote_and_survives_restart(
    gettex_context,
):
    c = gettex_context
    first_at = c.result.retrieved_at
    first_file = evidence(first_at)
    c.provider.get_warrant_listing_quote.return_value = replace(
        c.result, source_file_evidence=first_file
    )
    await capture(c, first_at)
    missing_at = first_at + timedelta(minutes=15)
    missing_file = evidence(missing_at, absent=True, digest="b")
    c.provider.get_warrant_listing_quote.return_value = replace(
        c.result, data=None, retrieved_at=missing_at, source_file_evidence=missing_file
    )
    held = await capture(c, missing_at)
    assert held.source_file_evidence == first_file
    assert held.data.retained and held.data.refresh_error == "WARRANT_NO_QUOTE_RETURNED"
    assert held.data.bid == c.result.data.bid
    assert held.data.observed_at == c.result.data.observed_at
    assert held.retrieved_at == first_at

    # A later failure in the same slot cannot replace the first captured file facts.
    c.provider.get_warrant_listing_quote.side_effect = TimeoutError("private transport detail")
    await capture(c, missing_at + timedelta(seconds=1))
    c.database.engine.dispose()
    c.database = SqlDatabase(c.url)
    view = await report(c, missing_at + timedelta(minutes=1))
    assert len(view.items) == 2
    missing, successful = view.items
    assert missing.quote is None and missing.status == "NO_QUOTE"
    assert missing.reason == "WARRANT_NO_QUOTE_RETURNED"
    assert missing.retrieved_at == missing_at
    assert missing.source_file_evidence == missing_file
    assert successful.source_file_evidence == first_file
    with Session(c.database.engine) as session:
        stored = session.scalar(select(WarrantQuoteObservationModel)).payload
        assert stored["source_file_evidence"]["sha256"] == first_file.sha256
        assert stored["data"]["refresh_error"] is None
    wire = TypeAdapter(QuoteHistoryReport).dump_python(view, mode="json")
    assert wire["items"][0]["source_file_evidence"]["sha256"] == missing_file.sha256
    assert wire["items"][0]["source_file_evidence"]["matching_candidate_rows"] == 0
    assert wire["items"][0]["quote"] is None


@pytest.mark.asyncio
async def test_different_file_diagnostics_do_not_create_different_price_evidence(gettex_context):
    c = gettex_context
    at = c.result.retrieved_at
    for minute, digest in ((0, "a"), (5, "b")):
        c.provider.get_warrant_listing_quote.return_value = replace(
            c.result, source_file_evidence=evidence(at, digest=digest)
        )
        await capture(c, at + timedelta(minutes=minute))
    view = await report(c, at + timedelta(minutes=6))
    assert len(view.items) == 2
    assert view.items[0].source_file_evidence.sha256 != view.items[1].source_file_evidence.sha256
    assert view.items[0].quote_fingerprint == view.items[1].quote_fingerprint
    assert view.segments[0].distinct_quote_evidence == 1
    assert view.items[0].quote.observed_at == view.items[1].quote.observed_at


@pytest.mark.asyncio
async def test_legacy_sample_and_result_without_file_evidence_stay_readable(gettex_context):
    c = gettex_context
    at = c.result.retrieved_at
    await capture(c, at)
    with Session(c.database.engine) as session:
        row = session.scalar(select(WarrantQuoteSampleModel))
        values = {column.name: getattr(row, column.name) for column in row.__table__.columns}
        values.update(
            id=uuid4(),
            captured_at=row.captured_at + timedelta(minutes=5),
            slot_at=row.slot_at + timedelta(minutes=5),
            payload={
                key: value for key, value in row.payload.items() if key != "source_file_evidence"
            },
        )
        # Insert a synthetic historical-format row; never update an immutable sample.
        session.add(WarrantQuoteSampleModel(**values))
        session.commit()
        retained_payload = dict(session.scalar(select(WarrantQuoteObservationModel)).payload)
    retained_payload.pop("source_file_evidence")
    restored = TypeAdapter(MarketDataResult[WarrantQuoteSnapshot | None]).validate_python(
        retained_payload
    )
    assert restored.source_file_evidence is None and restored.data.bid == c.result.data.bid
    c.provider.get_warrant_listing_quote.reset_mock()
    view = await report(c, at + timedelta(minutes=6))
    assert len(view.items) == 2
    assert all(item.source_file_evidence is None for item in view.items)
    assert all(item.quote.observed_at == c.result.data.observed_at for item in view.items)
    c.provider.get_warrant_listing_quote.assert_not_awaited()
