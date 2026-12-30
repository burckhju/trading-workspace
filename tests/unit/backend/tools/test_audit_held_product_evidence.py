"""Private product matrix, synthetic documents and current holdings only."""

from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from tests.unit.backend.providers.product_review_document_fixture import synthetic_kid_pdf

from app.features.product.domain.review_evidence import ProductDeadlineEvidence
from app.features.trade_position.service.open_position_reader import OpenPositionReference
from app.tools import audit_held_product_evidence as tool


@pytest.mark.parametrize(
    "reason,visible",
    [
        ("PRODUCT_EXIT_LISTING_MISSING", True),
        ("PRODUCT_CALENDAR_LISTING_MISSING_OR_AMBIGUOUS", True),
        ("PRODUCT_LAST_TRADING_DAY_CONFLICT", True),
        ("PRODUCT_REVIEW_BINDING_CHANGED", False),
        ("PRODUCT_DOCUMENT_CURRENT_TERMS_MISMATCH", False),
        ("PRODUCT_DOCUMENT_UNDERLYING_MISMATCH", False),
        ("PRODUCT_DOCUMENT_PAYMENT_BEFORE_END", False),
    ],
)
def test_current_product_binding_is_independent_of_listing_readiness(reason, visible):
    now = datetime.now(UTC)
    end, payment = date(2030, 3, 10), date(2030, 3, 14)
    evidence = ProductDeadlineEvidence(
        uuid4(),
        uuid4(),
        now,
        "UNSUITABLE",
        (reason,),
        uuid4(),
        now,
        "synthetic",
        product_end_on=end,
        payment_on=payment,
        payment_qualifier="EXPECTED_LATEST",
    )
    result = tool.product_dates(evidence)
    assert result["product_end_on"] == (end if visible else None)
    assert result["payment_on"] == (payment if visible else None)
    assert result["payment_qualifier"] == ("EXPECTED_LATEST" if visible else None)
    assert (reason in result["reasons"]) != visible


def test_excerpt_is_a_bounded_span_of_the_stored_text():
    text = "Beispiel " * 9 + "Basiswert-ISIN: US00SYNTH011"
    row = tool.passages(synthetic_kid_pdf(text))["spans"][0]
    assert row["page"] == 1
    assert row["text"] == text[row["offset"] :]
    assert tool.passages(b"not an original")["reason"] == "KID_TEXT_EXTRACTION_FAILED"


async def test_two_positions_on_same_instrument_share_one_product_read_per_snapshot(monkeypatch):
    session = SimpleNamespace(execute=AsyncMock(), rollback=AsyncMock())

    @asynccontextmanager
    async def session_context():
        yield session

    workspace, product = uuid4(), uuid4()
    subjects = (
        OpenPositionReference(workspace, uuid4(), uuid4(), product),
        OpenPositionReference(workspace, uuid4(), uuid4(), product),
        OpenPositionReference(uuid4(), uuid4(), uuid4(), uuid4()),
    )
    monkeypatch.setattr(tool.OpenPositionReader, "list_open", AsyncMock(return_value=subjects))
    product_read = AsyncMock(return_value={"isin": "synthetic"})
    monkeypatch.setattr(tool, "_product", product_read)
    report = await tool.audit(SimpleNamespace(session_context=session_context), workspace)
    assert report["open_positions"] == 2 and report["distinct_products"] == 1
    assert [row["position_id"] for row in report["positions"]] == [
        item.position_id for item in subjects[:2]
    ]
    product_read.assert_awaited_once()
    assert "REPEATABLE READ READ ONLY" in str(session.execute.await_args_list[0].args[0])
    session.rollback.assert_awaited_once()


async def test_calendar_keeps_each_venues_own_reference_and_exposes_range_gaps(monkeypatch):
    end = date(2027, 1, 18)
    earlier = date(2027, 1, 15)
    unknown = date(2027, 12, 24)
    calls = []

    async def calendar(session, *, relevant_on, venue_mic, **scope):
        calls.append((venue_mic, relevant_on))
        return SimpleNamespace(
            status="AVAILABLE",
            reasons=(),
            revision_id=uuid4(),
            coverage_start=date(2027, 1, 1),
            coverage_end=date(2027, 12, 31),
            days=[SimpleNamespace(session_date=unknown, status="UNKNOWN")],
        )

    expired = SimpleNamespace(
        status="AVAILABLE",
        reasons=(),
        revision_id=uuid4(),
        coverage_start=date(2026, 1, 1),
        coverage_end=date(2026, 12, 31),
    )
    monkeypatch.setattr(tool, "read_review_deadline_calendar", calendar)
    monkeypatch.setattr(tool.SessionEvidenceReader, "current", AsyncMock(return_value=expired))
    rows = [
        (SimpleNamespace(id=uuid4(), quotation_currency_code="EUR"), mic)
        for mic in ("XSTU", "XETR")
    ]
    session = SimpleNamespace(execute=AsyncMock(return_value=rows))
    results = await tool._listings(
        session, uuid4(), uuid4(), datetime.now(UTC), end, {"XSTU": earlier}
    )
    assert calls == [("XSTU", earlier), ("XETR", end)]
    assert results[0]["day_calendar"]["unknown_days"] == [unknown]
    assert results[0]["day_calendar"]["reference_in_range"] is True
    assert results[0]["session_calendar"]["reference_in_range"] is False
