"""Bind a plan only when all explicit product evidence agrees across its history.

Revision ID: 20261209_0064
Revises: 20261207_0063
"""

import sqlalchemy as sa
from alembic import op

revision = "20261209_0064"
down_revision = "20261207_0063"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "trade_plans",
        sa.Column("warrant_id", sa.Uuid(), sa.ForeignKey("warrants.id", ondelete="RESTRICT")),
    )
    # An evaluation alone, even the only evaluation of a run, is not a choice.
    # Every workspace-origin trade has an explicit selection by the FT-009 constraint.
    # Include every referenced plan so a cross-linked version/trade disqualifies both.
    op.execute("""
        WITH evidence AS (
            SELECT p.id AS plan_id, e.warrant_id,
                   (r.trade_plan_id = p.id AND v.trade_plan_id = p.id
                    AND r.workspace_id = p.workspace_id AND r.underlying_id = p.underlying_id
                    AND w.workspace_id = p.workspace_id AND w.underlying_id = p.underlying_id
                    AND listing.workspace_id = p.workspace_id AND listing.warrant_id = w.id
                    AND terms.warrant_id = w.id
                    AND (t.id IS NULL OR (
                        t.trade_plan_id = p.id AND t.trade_plan_version_id = v.id
                        AND t.workspace_id = p.workspace_id AND t.product_evaluation_id = e.id
                        AND t.product_id = w.id
                        AND NOT EXISTS (SELECT 1 FROM execution_records x
                                        WHERE x.trade_id = t.id AND x.product_id <> w.id)
                        AND NOT EXISTS (SELECT 1 FROM positions pos
                                        WHERE pos.trade_id = t.id AND pos.product_id <> w.id)
                    ))) AS consistent
            FROM product_selections s
            JOIN product_selection_runs r ON r.id = s.run_id
            JOIN trade_plan_versions v ON v.id = r.trade_plan_version_id
            JOIN product_evaluations e ON e.id = s.product_evaluation_id AND e.run_id = r.id
            JOIN warrants w ON w.id = e.warrant_id
            JOIN warrant_listings listing ON listing.id = e.warrant_listing_id
            JOIN warrant_terms_versions terms ON terms.id = e.warrant_terms_version_id
            LEFT JOIN trades t ON t.product_selection_id = s.id
            LEFT JOIN trade_plan_versions tv ON tv.id = t.trade_plan_version_id
            JOIN trade_plans p ON p.id IN (r.trade_plan_id, v.trade_plan_id,
                                          t.trade_plan_id, tv.trade_plan_id)
        ), unambiguous AS (
            SELECT plan_id, (array_agg(DISTINCT warrant_id))[1] AS warrant_id
            FROM evidence
            GROUP BY plan_id
            HAVING count(DISTINCT warrant_id) = 1 AND bool_and(consistent)
        )
        UPDATE trade_plans p SET warrant_id = u.warrant_id
        FROM unambiguous u WHERE p.id = u.plan_id
    """)


def downgrade() -> None:
    if op.get_bind().scalar(
        sa.text("SELECT EXISTS (SELECT 1 FROM trade_plans " "WHERE warrant_id IS NOT NULL)")
    ):
        raise RuntimeError("Stored TradePlan warrant bindings exist; destructive downgrade refused")
    op.drop_column("trade_plans", "warrant_id")
