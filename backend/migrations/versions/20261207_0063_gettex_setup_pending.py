"""Persist new warrants' gettex discovery request with their identity.

Revision ID: 20261207_0063
Revises: 20261206_0062
"""

import sqlalchemy as sa
from alembic import op

revision = "20261207_0063"
down_revision = "20261206_0062"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "gettex_setup_requests",
        sa.Column(
            "warrant_id",
            sa.Uuid(),
            sa.ForeignKey("warrants.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("isin", sa.String(12), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("gettex_setup_requests")
