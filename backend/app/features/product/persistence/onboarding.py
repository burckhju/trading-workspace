"""Durable proposal and confirmation receipt, isolated from confirmed product data."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class WarrantOnboardingProposalModel(Base):
    __tablename__ = "warrant_onboarding_proposals"
    __table_args__ = (Index("ix_warrant_onboarding_workspace_isin", "workspace_id", "isin"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="RESTRICT"))
    isin: Mapped[str] = mapped_column(String(12))
    import_row_id: Mapped[UUID | None] = mapped_column(nullable=True)
    # JSON is validated through typed domain adapters at the service boundary.
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON)
    decisions: Mapped[dict[str, str]] = mapped_column(JSON)
    basis: Mapped[dict[str, Any]] = mapped_column(JSON)
    preview: Mapped[dict[str, Any]] = mapped_column(JSON)
    fingerprint: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    product_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("warrants.id", ondelete="RESTRICT"), nullable=True
    )
