"""Current product dates for the read-only positions response."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ApplicationError
from app.features.operational_workspace.api.dtos import OperationalPositionResponse, ProductDates
from app.features.product.persistence.review_evidence import ProductReviewDocumentModel
from app.features.product.service.review_evidence import ProductReviewEvidenceReader


async def add_product_dates(
    session: AsyncSession, positions: list[OperationalPositionResponse], *, workspace_id: UUID
) -> None:
    """No provider calls, calendar generation or per-row browser requests.

    Read only products with originals, once for all occurrences of each product.
    The same owner validates bindings, conflicts and withdrawals as in monitoring.
    """
    ids = {row.product_id for row in positions if row.product_id}
    if not ids:
        return
    now = datetime.now(UTC)
    reader = ProductReviewEvidenceReader(session)
    document_ids = await session.scalars(
        select(ProductReviewDocumentModel.warrant_id)
        .where(
            ProductReviewDocumentModel.workspace_id == workspace_id,
            ProductReviewDocumentModel.warrant_id.in_(ids),
            ProductReviewDocumentModel.recorded_at <= now,
            ProductReviewDocumentModel.kind.in_(("KID", "LISTING_TERMS")),
        )
        .distinct()
    )
    dates: dict[UUID, ProductDates] = {}
    for warrant_id in document_ids:
        try:
            evidence = await reader.deadline_for_review(
                workspace_id=workspace_id, warrant_id=warrant_id, known_at=now
            )
            dates[warrant_id] = ProductDates.model_validate(evidence, from_attributes=True)
        except (ApplicationError, ValueError):
            # A corrupt original or concurrent owner change cannot disable the depot.
            dates[warrant_id] = ProductDates(
                warrant_id=warrant_id,
                product_end_on=None,
                payment_on=None,
                payment_qualifier=None,
                product_document_source_reference=None,
                product_document_revision_id=None,
                trading_days=(),
                reasons=("PRODUCT_DATE_READ_FAILED",),
            )
    for row in positions:
        if row.product_id:
            row.product_dates = dates.get(row.product_id)
