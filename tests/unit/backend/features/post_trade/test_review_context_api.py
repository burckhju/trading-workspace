"""The additive passive read serializes sources without touching the review owner."""

from datetime import date
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import DBAPIError
from tests.unit.backend.features.performance.fixtures import snapshot
from tests.unit.backend.features.performance.test_lifetime_trade_result import (
    year_boundary_facts,
)

from app.core.exceptions import register_exception_handlers
from app.features.performance.domain.report import ReportLimitExceeded
from app.features.performance.service.trade_result import (
    lifetime_report,
    lifetime_result,
)
from app.features.post_trade.api.dependencies import (
    get_post_trade_review_context_service,
)
from app.features.post_trade.api.router import router
from app.features.post_trade.application.review_context_models import (
    PostTradeReviewContext,
    ReviewPlanContext,
    ReviewRange,
)
from app.features.post_trade.application.review_context_projection import booking_days
from app.features.post_trade.application.review_context_service import (
    PostTradeReviewContextService,
)


def context():
    basis = snapshot(year_boundary_facts())
    report = lifetime_report(basis)
    trade = basis.trades[0].trade
    return PostTradeReviewContext(
        trade.id,
        trade.product_id,
        "Synthetischer Schein",
        None,
        None,
        "EXTERNAL",
        basis.read_completed_at,
        "Europe/Berlin",
        ReviewRange(date(2025, 12, 20), date(2026, 1, 7), date(2026, 1, 7)),
        report.sources,
        lifetime_result(basis, report),
        ReviewPlanContext("EXTERNAL", None, None, None, (), None),
        (),
        (),
        booking_days(report.sources),
        None,
        None,
        ("OBSERVATION_NOT_STARTED", "WARRANT_HISTORY_MISSING"),
    )


def client(reader):
    application = FastAPI()
    register_exception_handlers(application)
    application.include_router(router)
    application.dependency_overrides[get_post_trade_review_context_service] = (
        lambda: PostTradeReviewContextService(reader)
    )
    return TestClient(application)


def test_context_works_without_observation_or_plan_and_serializes_actual_time_precision():
    value = context()
    reader = AsyncMock()
    reader.read.return_value = value
    response = client(reader).get(f"/api/v1/post-trade/trades/{value.trade_id}/review-context")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["planning"]["status"] == "EXTERNAL"
    assert body["result"]["realized_gross_pnl_display"] == "50.00"
    assert body["result"]["net_pnl"] is None
    assert body["range"]["start_date"] == "2025-12-20"
    assert body["executions"][0]["executed_at"] is None
    assert body["executions"][0]["executed_on"] == "2025-12-20"
    assert body["executions"][1]["executed_at"] is not None
    assert len(body["booking_days"]) == 5
    assert body["warrant_history"] is None
    assert len(reader.method_calls) == 1


@pytest.mark.parametrize(
    "error,status,code",
    [
        (None, 404, "POST_TRADE_CONTEXT_NOT_FOUND"),
        (ReportLimitExceeded("private detail"), 413, "POST_TRADE_CONTEXT_LIMIT"),
        (ValueError("private detail"), 422, "POST_TRADE_CONTEXT_INVALID"),
        (
            DBAPIError("private statement", {}, Exception("private detail")),
            503,
            "POST_TRADE_CONTEXT_UNAVAILABLE",
        ),
    ],
)
def test_incomplete_read_fails_explicitly_without_exposing_sources(error, status, code):
    reader = AsyncMock()
    reader.read.return_value = None
    reader.read.side_effect = error
    response = client(reader).get(f"/api/v1/post-trade/trades/{uuid4()}/review-context")
    assert response.status_code == status
    assert response.json()["code"] == code
    assert "private" not in response.text
