"""Independent free-only Leeway close-window references and durable claims."""

import sqlalchemy as sa
from alembic import op

revision = "20261230_0070"
down_revision = "20261228_0069"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "leeway_close_polls",
        sa.Column("trading_date", sa.Date(), primary_key=True),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("session_close", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("requested", sa.Integer(), nullable=False),
        sa.Column("attempted", sa.Integer(), nullable=False),
        sa.Column("observed", sa.Integer(), nullable=False),
    )
    op.create_table(
        "leeway_close_references",
        sa.Column(
            "workspace_id",
            sa.Uuid(),
            sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column(
            "warrant_id",
            sa.Uuid(),
            sa.ForeignKey("warrants.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("isin", sa.String(12), primary_key=True),
        sa.Column(
            "trading_date",
            sa.Date(),
            sa.ForeignKey("leeway_close_polls.trading_date", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("mic", sa.String(4), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("price", sa.Numeric(24, 10), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delayed", sa.Boolean(), nullable=False),
        sa.Column("stale", sa.Boolean()),
        sa.CheckConstraint("price > 0", name="leeway_close_price_positive"),
        sa.CheckConstraint("observed_at <= retrieved_at", name="leeway_close_time_order"),
        sa.CheckConstraint("delayed", name="leeway_close_delayed"),
    )
    op.create_index(
        "ix_leeway_close_warrant_day",
        "leeway_close_references",
        ["workspace_id", "warrant_id", "trading_date"],
    )


def downgrade() -> None:
    for table in ("leeway_close_references", "leeway_close_polls"):
        if op.get_bind().execute(sa.text(f"SELECT 1 FROM {table} LIMIT 1")).first():
            raise RuntimeError("Cannot downgrade while recorded Leeway evidence exists")
    op.drop_index("ix_leeway_close_warrant_day", table_name="leeway_close_references")
    op.drop_table("leeway_close_references")
    op.drop_table("leeway_close_polls")
