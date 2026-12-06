"""Immutable scanner imports and replayable, versioned results."""

from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ScannerDataset(Base):
    __tablename__ = "scanner_datasets"
    __table_args__ = (UniqueConstraint("workspace_id", "sha256", name="uq_scanner_dataset_digest"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="RESTRICT"))
    sha256: Mapped[str] = mapped_column(String(64))
    source: Mapped[str] = mapped_column(String(400))
    as_of: Mapped[date] = mapped_column(Date)
    known_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    data_kind: Mapped[str] = mapped_column(String(12))
    universe_scope: Mapped[str] = mapped_column(String(12))
    expected_member_count: Mapped[int] = mapped_column(Integer)
    member_count: Mapped[int] = mapped_column(Integer)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)


class ScannerRun(Base):
    __tablename__ = "scanner_runs"
    __table_args__ = (
        UniqueConstraint(
            "dataset_id", "method_version", "runtime_key", name="uq_scanner_run_replay"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    dataset_id: Mapped[UUID] = mapped_column(ForeignKey("scanner_datasets.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    method_version: Mapped[str] = mapped_column(String(80))
    runtime_key: Mapped[str] = mapped_column(String(80))
    governance: Mapped[dict[str, Any]] = mapped_column(JSON)
    result: Mapped[dict[str, Any]] = mapped_column(JSON)


class ScannerHandoff(Base):
    __tablename__ = "scanner_handoffs"

    run_id: Mapped[UUID] = mapped_column(
        ForeignKey("scanner_runs.id", ondelete="RESTRICT"), primary_key=True
    )
    symbol: Mapped[str] = mapped_column(String(20), primary_key=True)
    underlying_id: Mapped[UUID] = mapped_column(ForeignKey("underlyings.id", ondelete="RESTRICT"))
    listing_id: Mapped[UUID] = mapped_column(ForeignKey("listings.id", ondelete="RESTRICT"))
    candidate_id: Mapped[UUID] = mapped_column(ForeignKey("candidates.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[str] = mapped_column(String(200))
