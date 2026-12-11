"""Synthetic import identities; recommendation prices never become execution facts."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

from app.features.learning.application.product_onboarding import (
    ProductImportIdentityError,
    ProductOnboardingImportReader,
    ProductOnboardingImportService,
)
from app.features.learning.persistence.bulk_import_models import (
    ExternalObservationImportFileModel,
)
from app.features.learning.persistence.models import ExternalObservationImportRowModel
from app.features.product.service.errors import WarrantNotFound

NOW = datetime(2026, 12, 1, 10, tzinfo=UTC)
ISIN = "DE000TEST124"
OTHER_ISIN = "DE000TEST132"


def context() -> tuple[
    Mock,
    Mock,
    ExternalObservationImportRowModel,
    ExternalObservationImportFileModel,
]:
    workspace_id, batch_id = uuid4(), uuid4()
    row = ExternalObservationImportRowModel(
        id=uuid4(),
        workspace_id=workspace_id,
        batch_id=batch_id,
        source_row_number=1,
        raw_payload={"derivative_isin": ISIN, "derivative_wkn": "TEST12"},
        validation_status="UNRESOLVED",
        disposition="PENDING",
        resolved_underlying_id=None,
        resolved_product_id=None,
        accepted_external_observation_version_id=None,
        created_at=NOW,
        updated_at=NOW,
    )
    file = ExternalObservationImportFileModel(
        id=uuid4(),
        job_id=uuid4(),
        workspace_id=workspace_id,
        import_batch_id=batch_id,
        original_filename="synthetic.pdf",
        content_hash="a" * 64,
        status="REVIEW_REQUIRED",
        created_at=NOW,
        updated_at=NOW,
    )
    session = Mock()
    session.scalar = AsyncMock(return_value=row)
    session.scalars = AsyncMock(return_value=[file])
    products = Mock()
    products.list = AsyncMock(return_value=[])
    products.get = AsyncMock()
    return session, products, row, file


async def test_exact_import_identity_is_read_only_scoped_and_has_stable_file_provenance() -> None:
    session, products, row, file = context()
    reader = ProductOnboardingImportReader(session, products)
    first = await reader.read(row.workspace_id, row.id)
    second = await reader.read(row.workspace_id, row.id, ISIN.lower())
    assert first == second
    assert first.isin == ISIN
    assert first.product_id is None
    assert str(row.id) in first.source_reference
    assert str(file.id) in first.source_reference
    assert file.content_hash in first.source_reference
    assert first.source_sha256 == file.content_hash
    assert first.job_id == file.job_id
    assert first.wkn == "TEST12"
    assert first.row_fingerprint is not None and len(first.row_fingerprint) == 64
    assert len(first.source_fingerprint) == 64
    assert first.observed_at == NOW
    assert "price" not in first.__dataclass_fields__
    assert all(call[0] in {"scalar", "scalars"} for call in session.mock_calls)
    row_query = session.scalar.call_args.args[0].compile().params
    file_query = session.scalars.call_args.args[0].compile().params
    assert row.workspace_id in row_query.values() and row.id in row_query.values()
    assert row.workspace_id in file_query.values() and row.batch_id in file_query.values()


@pytest.mark.parametrize("resolved", [False, True])
async def test_existing_product_supplies_isin_by_exact_identity_including_inactive(
    resolved: bool,
) -> None:
    session, products, row, _ = context()
    row.raw_payload = {
        "derivative_wkn": "TEST12",
        "underlying_name": "Same display name",
    }
    product = SimpleNamespace(
        id=uuid4(),
        isin=ISIN,
        wkn="TEST12",
        underlying_id=uuid4(),
        lifecycle_status="INACTIVE",
    )
    if resolved:
        row.resolved_product_id = product.id
        products.get.return_value = product
    else:
        products.list.return_value = [
            SimpleNamespace(id=uuid4(), wkn="TEST13", isin=OTHER_ISIN),
            product,
        ]
    result = await ProductOnboardingImportReader(session, products).read(row.workspace_id, row.id)
    assert result.isin == ISIN
    assert result.product_id == product.id
    assert result.underlying_id == product.underlying_id


async def test_source_without_isin_is_not_resolved_by_name_or_wkn_construction() -> None:
    session, products, row, _ = context()
    row.raw_payload = {
        "derivative_wkn": "TEST12",
        "underlying_name": "Same display name",
    }
    reader = ProductOnboardingImportReader(session, products)
    with pytest.raises(ProductImportIdentityError) as caught:
        await reader.read(row.workspace_id, row.id)
    assert caught.value.code == "IMPORT_ISIN_REQUIRED"
    result = await reader.read(row.workspace_id, row.id, ISIN)
    assert result.isin == ISIN


@pytest.mark.parametrize("kind", ["explicit", "product", "wkn", "underlying", "ambiguous"])
async def test_identity_conflicts_remain_visible(kind: str) -> None:
    session, products, row, _ = context()
    product = SimpleNamespace(id=uuid4(), isin=ISIN, wkn="TEST12", underlying_id=uuid4())
    supplied = None
    if kind == "explicit":
        supplied = OTHER_ISIN
    elif kind == "ambiguous":
        products.list.return_value = [product, product]
    else:
        row.resolved_product_id = product.id
        products.get.return_value = product
        if kind == "product":
            product.isin = OTHER_ISIN
        elif kind == "wkn":
            product.wkn = "TEST13"
        else:
            row.resolved_underlying_id = uuid4()
    with pytest.raises(ProductImportIdentityError) as caught:
        await ProductOnboardingImportReader(session, products).read(
            row.workspace_id, row.id, supplied
        )
    assert caught.value.code == "IMPORT_IDENTITY_CONFLICT"


@pytest.mark.parametrize(
    ("kind", "code"),
    [
        ("missing", "IMPORT_ROW_NOT_FOUND"),
        ("discarded", "IMPORT_ROW_DISCARDED"),
        ("no_file", "IMPORT_SOURCE_UNAVAILABLE"),
        ("failed_file", "IMPORT_SOURCE_UNAVAILABLE"),
        ("invalid_isin", "IMPORT_ISIN_INVALID"),
        ("parse_conflict", "IMPORT_IDENTITY_CONFLICT"),
        ("removed_product", "IMPORT_IDENTITY_CONFLICT"),
    ],
)
async def test_blocked_imports_have_stable_error_codes(kind: str, code: str) -> None:
    session, products, row, file = context()
    if kind == "missing":
        session.scalar.return_value = None
    elif kind == "discarded":
        row.disposition = "DISCARDED"
    elif kind == "no_file":
        session.scalars.return_value = []
    elif kind == "failed_file":
        file.status = "FAILED"
    elif kind == "invalid_isin":
        row.raw_payload = {"derivative_isin": "DE000TEST120"}
    elif kind == "parse_conflict":
        row.raw_payload = {"validation_issues": [{"code": "DERIVATIVE_ISIN_CONFLICT"}]}
    else:
        row.resolved_product_id = uuid4()
        products.get.side_effect = WarrantNotFound("gone")
    with pytest.raises(ProductImportIdentityError) as caught:
        await ProductOnboardingImportReader(session, products).read(row.workspace_id, row.id)
    assert caught.value.code == code


@pytest.mark.parametrize("change", ["payload", "version", "file", "resolution", "disposition"])
async def test_relevant_import_changes_invalidate_the_source_fingerprint(
    change: str,
) -> None:
    session, products, row, file = context()
    reader = ProductOnboardingImportReader(session, products)
    first = await reader.read(row.workspace_id, row.id)
    if change == "payload":
        row.raw_payload = {**row.raw_payload, "strike": "101"}
    elif change == "version":
        row.updated_at += timedelta(seconds=1)
    elif change == "file":
        file.content_hash = "b" * 64
    elif change == "resolution":
        row.resolved_underlying_id = uuid4()
    else:
        row.disposition = "ACCEPTED"
    second = await reader.read(row.workspace_id, row.id)
    assert first.source_fingerprint != second.source_fingerprint
    assert first.isin == second.isin


async def test_confirmation_read_locks_and_refreshes_both_row_and_original_file() -> None:
    session, products, row, _ = context()
    await ProductOnboardingImportReader(session, products).read(row.workspace_id, row.id, lock=True)
    for query in (session.scalar.call_args.args[0], session.scalars.call_args.args[0]):
        assert "FOR UPDATE" in str(query.compile(dialect=postgresql.dialect()))
        assert query.get_execution_options()["populate_existing"] is True


async def test_attach_new_confirmed_product_uses_owner_without_committing_or_accepting() -> None:
    session, products, row, file = context()
    identity = await ProductOnboardingImportReader(session, products).read(row.workspace_id, row.id)
    product = SimpleNamespace(id=uuid4(), isin=ISIN, wkn="TEST12", underlying_id=uuid4())
    products.get.return_value = product
    imports = Mock()
    imports.resolve_review_row = AsyncMock()
    actor_id = uuid4()
    await ProductOnboardingImportService(session, products, imports).attach_confirmed(
        row.workspace_id, identity, product.id, product.underlying_id, actor_id=actor_id
    )
    imports.resolve_review_row.assert_awaited_once_with(
        workspace_id=row.workspace_id,
        job_id=file.job_id,
        row_id=row.id,
        product_id=product.id,
        underlying_id=product.underlying_id,
        actor_id=actor_id,
        commit=False,
    )
    assert row.disposition == "PENDING"
    session.commit.assert_not_called()
    products.list.assert_awaited_once()  # No WKN lookup after product creation.


@pytest.mark.parametrize("disposition", ["PENDING", "ACCEPTED"])
async def test_attach_exact_existing_association_is_idempotent(disposition: str) -> None:
    session, products, row, _ = context()
    identity = await ProductOnboardingImportReader(session, products).read(row.workspace_id, row.id)
    product = SimpleNamespace(id=uuid4(), isin=ISIN, wkn="TEST12", underlying_id=uuid4())
    products.get.return_value = product
    row.resolved_product_id = product.id
    row.resolved_underlying_id = product.underlying_id
    row.validation_status = "VALID"
    row.disposition = disposition
    imports = Mock()
    imports.resolve_review_row = AsyncMock()
    await ProductOnboardingImportService(session, products, imports).attach_confirmed(
        row.workspace_id, identity, product.id, product.underlying_id
    )
    imports.resolve_review_row.assert_not_awaited()
    session.commit.assert_not_called()


@pytest.mark.parametrize(
    "change",
    [
        "isin",
        "wkn",
        "product_underlying",
        "manual_product",
        "manual_underlying",
        "payload",
        "file",
        "job",
        "discarded",
        "accepted",
    ],
)
async def test_attach_rejects_conflicts_and_keeps_import_unmodified(change: str) -> None:
    session, products, row, file = context()
    identity = await ProductOnboardingImportReader(session, products).read(row.workspace_id, row.id)
    underlying_id = uuid4()
    product = SimpleNamespace(id=uuid4(), isin=ISIN, wkn="TEST12", underlying_id=underlying_id)
    products.get.return_value = product
    if change == "isin":
        product.isin = OTHER_ISIN
    elif change == "wkn":
        product.wkn = "TEST13"
    elif change == "product_underlying":
        product.underlying_id = uuid4()
    elif change == "manual_product":
        row.resolved_product_id = uuid4()
    elif change == "manual_underlying":
        row.resolved_underlying_id = uuid4()
    elif change == "payload":
        row.raw_payload = {**row.raw_payload, "note": "changed source"}
    elif change == "file":
        file.content_hash = "b" * 64
    elif change == "job":
        file.job_id = uuid4()
    elif change == "discarded":
        row.disposition = "DISCARDED"
    else:
        row.disposition = "ACCEPTED"
    original_assignments = (row.resolved_product_id, row.resolved_underlying_id, row.disposition)
    imports = Mock()
    imports.resolve_review_row = AsyncMock()
    with pytest.raises(ProductImportIdentityError):
        await ProductOnboardingImportService(session, products, imports).attach_confirmed(
            row.workspace_id, identity, product.id, underlying_id
        )
    assert original_assignments == (
        row.resolved_product_id,
        row.resolved_underlying_id,
        row.disposition,
    )
    imports.resolve_review_row.assert_not_awaited()
    session.commit.assert_not_called()
