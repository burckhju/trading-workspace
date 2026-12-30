"""Preserve explicit responses independently of alert, transport and execution state."""

import sqlalchemy as sa
from alembic import op

revision = "20261230_0072"
down_revision = "20261230_0071"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "alert_reactions",
        sa.Column(
            "alert_id", sa.Uuid(), sa.ForeignKey("alerts.id", ondelete="RESTRICT"), primary_key=True
        ),
        sa.Column("actor_id", sa.String(200), primary_key=True),
        sa.Column("kind", sa.String(12), primary_key=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("kind IN ('SEEN', 'DECLINED')", name="reaction_kind"),
        sa.CheckConstraint("length(trim(actor_id)) > 0", name="reaction_actor"),
    )
    op.execute("""
        CREATE FUNCTION protect_alert_reactions() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Alert reactions are append-only';
        END;
        $$
        """)
    op.execute("""
        CREATE TRIGGER protect_alert_reactions
        BEFORE UPDATE OR DELETE ON alert_reactions
        FOR EACH ROW EXECUTE FUNCTION protect_alert_reactions()
        """)


def downgrade() -> None:
    if op.get_bind().execute(sa.text("SELECT 1 FROM alert_reactions LIMIT 1")).first():
        raise RuntimeError("Cannot downgrade while recorded alert reactions exist")
    op.drop_table("alert_reactions")
    op.execute("DROP FUNCTION protect_alert_reactions()")
