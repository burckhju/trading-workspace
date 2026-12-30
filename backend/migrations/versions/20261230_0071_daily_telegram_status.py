"""Independent daily status dispatch fact; no synthetic alert linkage."""

import sqlalchemy as sa
from alembic import op

revision = "20261230_0071"
down_revision = "20261228_0069"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "daily_telegram_status",
        sa.Column("workspace_id", sa.Uuid(), primary_key=True),
        sa.Column("local_date", sa.Date(), primary_key=True),
        sa.Column("destination_key", sa.String(100), primary_key=True),
        sa.Column("cutoff_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("snapshot_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("chunks", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("provider_message_id", sa.String(200), nullable=True),
        sa.Column("error_code", sa.String(100), nullable=True),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="RESTRICT",
            name="fk_daily_telegram_status_workspace",
        ),
        sa.CheckConstraint(
            "status IN ('CLAIMED', 'ACCEPTED', 'REJECTED', 'UNCONFIRMED', 'CANCELLED', 'PARTIAL')",
            name="daily_telegram_status_valid",
        ),
    )


def downgrade() -> None:
    if op.get_bind().execute(sa.text("SELECT 1 FROM daily_telegram_status LIMIT 1")).first():
        raise RuntimeError("Cannot downgrade while recorded Telegram status dispatches exist")
    op.drop_table("daily_telegram_status")
