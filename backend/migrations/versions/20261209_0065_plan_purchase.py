"""Permit exact bound-plan purchase provenance without inventing a selection.

Revision ID: 20261209_0065
Revises: 20261209_0064

Only the origin constraint changes. No plans, executions or existing trades are
updated. A downgrade refuses to discard the meaning of newly recorded origins.
"""

from alembic import op

revision = "20261209_0065"
down_revision = "20261209_0064"
branch_labels = None
depends_on = None

# Revision 0014 passed a prefixed name through the naming convention. Preserve
# the resulting persisted name on upgrade and downgrade, without renaming it.
_ORIGIN_CONSTRAINT = "ck_trades_ck_trades_origin_provenance"

_EXISTING_ORIGINS = """
    (origin = 'WORKSPACE_SELECTION'
     AND trade_plan_id IS NOT NULL AND trade_plan_version_id IS NOT NULL
     AND product_selection_id IS NOT NULL AND product_evaluation_id IS NOT NULL)
    OR
    (origin = 'EXTERNAL'
     AND trade_plan_id IS NULL AND trade_plan_version_id IS NULL
     AND product_selection_id IS NULL AND product_evaluation_id IS NULL)
"""
_PLAN_ORIGIN = """
    (origin = 'WORKSPACE_PLAN'
     AND trade_plan_id IS NOT NULL AND trade_plan_version_id IS NOT NULL
     AND product_selection_id IS NULL AND product_evaluation_id IS NULL)
"""


def upgrade() -> None:
    op.drop_constraint(op.f(_ORIGIN_CONSTRAINT), "trades", type_="check")
    op.create_check_constraint(
        op.f(_ORIGIN_CONSTRAINT), "trades", f"{_EXISTING_ORIGINS} OR {_PLAN_ORIGIN}"
    )


def downgrade() -> None:
    op.execute("""DO $$ BEGIN
        IF EXISTS (SELECT 1 FROM trades WHERE origin = 'WORKSPACE_PLAN') THEN
            RAISE EXCEPTION 'Refusing downgrade: bound-plan purchase provenance exists';
        END IF;
        END $$""")
    op.drop_constraint(op.f(_ORIGIN_CONSTRAINT), "trades", type_="check")
    op.create_check_constraint(op.f(_ORIGIN_CONSTRAINT), "trades", _EXISTING_ORIGINS)
