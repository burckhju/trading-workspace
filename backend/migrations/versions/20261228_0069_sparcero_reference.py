"""Persist independent post-trade valuation evidence and two daily poll slots."""

import sqlalchemy as sa
from alembic import op

revision = "20261228_0069"
down_revision = "20261228_0068"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sparcero_trade_observations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.Uuid(),
            sa.ForeignKey("workspaces.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "warrant_id",
            sa.Uuid(),
            sa.ForeignKey("warrants.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("isin", sa.String(12), nullable=False),
        sa.Column("venue_mic", sa.String(4), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("price_kind", sa.String(20), nullable=False),
        sa.Column("price", sa.Numeric(24, 10), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "workspace_id",
            "warrant_id",
            "isin",
            "venue_mic",
            "currency",
            "observed_at",
            "price_kind",
            name="uq_sparcero_trade_observation",
        ),
        sa.CheckConstraint("price > 0", name="sparcero_price_positive"),
        sa.CheckConstraint("observed_at <= retrieved_at", name="sparcero_time_order"),
        sa.CheckConstraint(
            "price_kind IN ('LAST_TRADE', 'PREVIOUS_CLOSE')", name="sparcero_price_kind"
        ),
    )
    op.create_index(
        "ix_sparcero_observation_warrant_time",
        "sparcero_trade_observations",
        ["workspace_id", "warrant_id", "observed_at"],
    )
    op.create_table(
        "sparcero_poll_slots",
        sa.Column("trading_date", sa.Date(), primary_key=True),
        sa.Column("slot", sa.Integer(), primary_key=True),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("instruments_requested", sa.Integer(), nullable=False),
        sa.Column("instruments_observed", sa.Integer(), nullable=False),
        sa.Column("recent_observed", sa.Integer(), nullable=False),
        sa.Column("historical_observed", sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    for table in ("sparcero_trade_observations", "sparcero_poll_slots"):
        if op.get_bind().execute(sa.text(f"SELECT 1 FROM {table} LIMIT 1")).first():
            raise RuntimeError("Cannot downgrade while recorded Sparcero evidence exists")
    op.drop_table("sparcero_poll_slots")
    op.drop_index("ix_sparcero_observation_warrant_time", table_name="sparcero_trade_observations")
    op.drop_table("sparcero_trade_observations")
