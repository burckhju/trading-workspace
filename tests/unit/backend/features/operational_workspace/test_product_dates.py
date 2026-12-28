"""One passive date lookup per distinct product with a retained original."""

from datetime import UTC, date, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.features.operational_workspace.api.dtos import OperationalPositionResponse
from app.features.operational_workspace.api.product_dates import add_product_dates
from app.features.product.domain.review_evidence import ProductDeadlineEvidence
from app.features.product.service.review_evidence import ProductReviewEvidenceReader


@pytest.mark.asyncio
async def test_dates_are_shared_by_product_without_refresh_or_cross_position_contamination(
    monkeypatch,
):
    workspace, product, corrupt, missing = (uuid4() for _ in range(4))
    positions = [
        OperationalPositionResponse.model_construct(product_id=key)
        for key in (product, corrupt, product, missing, None)
    ]
    session = AsyncMock()
    session.scalars.return_value = [product, corrupt]
    now = datetime.now(UTC)
    original = ProductDeadlineEvidence(
        workspace_id=workspace,
        warrant_id=product,
        known_at=now,
        status="MISSING",
        reasons=("PRODUCT_LAST_TRADING_DAY_EVIDENCE_MISSING",),
        revision_id=uuid4(),
        recorded_at=now,
        fingerprint="synthetic",
        product_end_on=date(2027, 1, 15),
    )
    reader = AsyncMock(side_effect=[original, ValueError("unreadable original")])
    monkeypatch.setattr(ProductReviewEvidenceReader, "deadline_for_review", reader)
    await add_product_dates(session, positions, workspace_id=workspace)
    assert reader.await_count == 2
    assert positions[0].product_dates is positions[2].product_dates
    assert positions[0].product_dates.product_end_on == date(2027, 1, 15)
    assert positions[1].product_dates.reasons == ("PRODUCT_DATE_READ_FAILED",)
    assert positions[1].product_dates.product_end_on is None
    assert positions[3].product_dates is positions[4].product_dates is None
    session.flush.assert_not_awaited()
    session.commit.assert_not_awaited()
