"""Store explicit Stop and target price bindings on exact plan versions."""

import sqlalchemy as sa
from alembic import op

revision = "20261220_0067"
down_revision = "20261213_0066"
branch_labels = None
depends_on = None

_BINDINGS = (
    ("trade_plan_versions", "stop_price_binding"),
    ("trade_plan_targets", "price_binding"),
)


def upgrade() -> None:
    for table, field in _BINDINGS:
        op.add_column(table, sa.Column(field, sa.JSON(none_as_null=True), nullable=True))


def downgrade() -> None:
    connection = op.get_bind()
    for table, field in _BINDINGS:
        if connection.execute(
            sa.text(f"SELECT 1 FROM {table} WHERE {field} IS NOT NULL LIMIT 1")
        ).first():
            raise RuntimeError("Cannot downgrade while recorded TradePlan price bindings exist")
    for table, field in reversed(_BINDINGS):
        op.drop_column(table, field)
