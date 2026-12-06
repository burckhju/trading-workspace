"""Append-only sector scanner inputs and derived read results.

Revision ID: 20261206_0062
Revises: 20261124_0061
"""

import sqlalchemy as sa
from alembic import op

revision = "20261206_0062"
down_revision = "20261124_0061"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scanner_datasets",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.Uuid(),
            sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("source", sa.String(400), nullable=False),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("known_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_kind", sa.String(12), nullable=False),
        sa.Column("universe_scope", sa.String(12), nullable=False),
        sa.Column("expected_member_count", sa.Integer(), nullable=False),
        sa.Column("member_count", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.UniqueConstraint("workspace_id", "sha256", name="uq_scanner_dataset_digest"),
    )
    op.create_table(
        "scanner_runs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "dataset_id",
            sa.Uuid(),
            sa.ForeignKey("scanner_datasets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("method_version", sa.String(80), nullable=False),
        sa.Column("runtime_key", sa.String(80), nullable=False),
        sa.Column("governance", sa.JSON(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.UniqueConstraint(
            "dataset_id", "method_version", "runtime_key", name="uq_scanner_run_replay"
        ),
    )

    op.create_table(
        "scanner_handoffs",
        sa.Column(
            "run_id",
            sa.Uuid(),
            sa.ForeignKey("scanner_runs.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("symbol", sa.String(20), primary_key=True),
        sa.Column(
            "underlying_id",
            sa.Uuid(),
            sa.ForeignKey("underlyings.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "listing_id",
            sa.Uuid(),
            sa.ForeignKey("listings.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "candidate_id",
            sa.Uuid(),
            sa.ForeignKey("candidates.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(200), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("scanner_handoffs")
    op.drop_table("scanner_runs")
    op.drop_table("scanner_datasets")
