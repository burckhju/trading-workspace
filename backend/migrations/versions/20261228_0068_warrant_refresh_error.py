"""Remember failed refreshes independently of the unmodified last success."""

import sqlalchemy as sa
from alembic import op

revision = "20261228_0068"
down_revision = "20261220_0067"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "warrant_quote_observations",
        sa.Column("last_refresh_error", sa.String(140), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("warrant_quote_observations", "last_refresh_error")
