"""HTTP boundary: exact proposal identity, explicit decisions and no execution facts."""

from dataclasses import replace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from tests.unit.backend.features.product.test_warrant_rest_api import settings

from app.core.exceptions import ApplicationError
from app.features.product.api.onboarding import WORKSPACE_ID, get_onboarding_service
from app.features.product.domain.onboarding import (
    OnboardingCheck,
    OnboardingPreview,
    OnboardingReadiness,
    OnboardingResult,
)
from app.main import create_application


@pytest.fixture
def context():
    service = AsyncMock()
    preview = OnboardingPreview(
        proposal_id=uuid4(),
        fingerprint="a" * 64,
        isin="DE000TST0010",
        existing_product_id=None,
        import_row_id=None,
        fields=(),
        missing_required=(),
        conflicts=(),
        open_evidence=("Kein aktueller Geldkurs belegt.",),
        readiness=OnboardingReadiness(
            OnboardingCheck("OPEN", "Kein Kursweg belegt."),
            OnboardingCheck("OPEN", "Kein Geldkurs belegt."),
            OnboardingCheck("OPEN", "Keine Kaufbuchung vorhanden."),
        ),
        can_confirm=True,
    )
    service.prepare.return_value = preview
    service.get.return_value = preview
    service.review.return_value = preview
    app = create_application(settings())
    app.dependency_overrides[get_onboarding_service] = lambda: service
    with TestClient(app) as client:
        yield client, service, preview


@pytest.mark.parametrize("use_import", [False, True])
def test_input_and_import_share_one_proposal_endpoint(context, use_import):
    client, service, preview = context
    import_row_id = uuid4() if use_import else None
    request = {"import_row_id": str(import_row_id)} if use_import else {"isin": preview.isin}
    response = client.post("/api/v1/warrants/proposals", json=request)
    assert response.status_code == 200
    assert response.json()["proposal_id"] == str(preview.proposal_id)
    assert response.json()["can_confirm"] is True
    service.prepare.assert_awaited_once_with(
        WORKSPACE_ID,
        isin=None if use_import else preview.isin,
        wkn=None,
        import_row_id=import_row_id,
    )
    service.confirm.assert_not_awaited()


def test_read_is_passive_and_review_is_bound_to_expected_preview(context):
    client, service, preview = context
    path = f"/api/v1/warrants/proposals/{preview.proposal_id}"
    response = client.get(path)
    assert response.status_code == 200
    service.get.assert_awaited_once_with(WORKSPACE_ID, preview.proposal_id)
    service.prepare.assert_not_awaited()
    service.confirm.assert_not_awaited()
    response = client.post(
        path + "/review",
        json={"expected_fingerprint": preview.fingerprint, "decisions": {"strike": "125"}},
    )
    assert response.status_code == 200
    service.review.assert_awaited_once_with(
        WORKSPACE_ID,
        preview.proposal_id,
        expected_fingerprint=preview.fingerprint,
        decisions={"strike": "125"},
    )
    service.confirm.assert_not_awaited()


def test_confirm_exposes_product_id_or_refreshed_preview_not_execution_values(context):
    client, service, preview = context
    product_id, underlying_id = uuid4(), uuid4()
    service.confirm.return_value = OnboardingResult(
        "CONFIRMED", product_id, underlying_id, replayed=True
    )
    path = f"/api/v1/warrants/proposals/{preview.proposal_id}/confirm"
    response = client.post(path, json={"expected_fingerprint": preview.fingerprint})
    assert response.status_code == 200
    assert response.json() == {
        "outcome": "CONFIRMED",
        "product_id": str(product_id),
        "underlying_id": str(underlying_id),
        "proposal": None,
        "replayed": True,
    }
    service.confirm.assert_awaited_once_with(
        WORKSPACE_ID, preview.proposal_id, expected_fingerprint=preview.fingerprint
    )
    service.confirm.return_value = OnboardingResult(
        "REFRESHED", proposal=replace(preview, fingerprint="b" * 64)
    )
    response = client.post(path, json={"expected_fingerprint": preview.fingerprint})
    assert response.json()["outcome"] == "REFRESHED"
    assert response.json()["product_id"] is None
    assert response.json()["proposal"]["fingerprint"] == "b" * 64


@pytest.mark.parametrize(
    "extra",
    [{"execution_price": "2.35"}, {"provider_enabled": True}, {"facts": [{"strike": "1"}]}],
)
def test_preparation_rejects_unreviewed_execution_or_provider_overrides(context, extra):
    client, service, preview = context
    response = client.post("/api/v1/warrants/proposals", json={"isin": preview.isin, **extra})
    assert response.status_code == 422
    service.prepare.assert_not_awaited()


def test_confirmation_requires_fingerprint_and_forbids_inline_replacements(context):
    client, service, preview = context
    path = f"/api/v1/warrants/proposals/{preview.proposal_id}/confirm"
    for payload in (
        {},
        {"expected_fingerprint": "x"},
        {"expected_fingerprint": preview.fingerprint, "strike": "150"},
    ):
        assert client.post(path, json=payload).status_code == 422
    service.confirm.assert_not_awaited()


def test_unavailable_import_retains_stable_error_code(context):
    client, service, _ = context
    service.prepare.side_effect = ApplicationError(
        code="IMPORT_ISIN_REQUIRED",
        message="Bitte die genaue ISIN einmal ergänzen.",
        status_code=422,
    )
    response = client.post("/api/v1/warrants/proposals", json={"import_row_id": str(uuid4())})
    assert response.status_code == 422
    assert "IMPORT_ISIN_REQUIRED" in response.text


def test_prepare_can_use_wkn_without_inventing_an_isin_on_the_client(context):
    client, service, _ = context
    response = client.post("/api/v1/warrants/proposals", json={"wkn": "SYN001"})
    assert response.status_code == 200
    service.prepare.assert_awaited_once_with(
        WORKSPACE_ID, isin=None, wkn="SYN001", import_row_id=None
    )
    service.confirm.assert_not_awaited()
