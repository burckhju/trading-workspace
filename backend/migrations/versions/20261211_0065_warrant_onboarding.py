"""Persist reviewable exact-ISIN onboarding proposals and confirmation receipts."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261211_0065"
down_revision: str | None = "20261209_0064"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "warrant_onboarding_proposals",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.Uuid(),
            sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("isin", sa.String(12), nullable=False),
        sa.Column("import_row_id", sa.Uuid(), nullable=True),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("decisions", sa.JSON(), nullable=False),
        sa.Column("basis", sa.JSON(), nullable=False),
        sa.Column("preview", sa.JSON(), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "product_id",
            sa.Uuid(),
            sa.ForeignKey("warrants.id", ondelete="RESTRICT"),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_warrant_onboarding_workspace_isin",
        "warrant_onboarding_proposals",
        ["workspace_id", "isin"],
    )


def downgrade() -> None:
    op.drop_index("ix_warrant_onboarding_workspace_isin", table_name="warrant_onboarding_proposals")
    op.drop_table("warrant_onboarding_proposals")
