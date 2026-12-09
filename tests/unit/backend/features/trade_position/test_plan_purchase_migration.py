"""Compile the actual migration under the application's naming convention."""

import importlib.util
from io import StringIO
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.database.base import Base

PATH = Path(__file__).parents[5] / "backend/migrations/versions/20261209_0065_plan_purchase.py"


def migration_sql(action):
    specification = importlib.util.spec_from_file_location("plan_purchase_migration", PATH)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    output = StringIO()
    context = MigrationContext.configure(
        dialect_name="postgresql",
        opts={
            "as_sql": True,
            "output_buffer": output,
            "target_metadata": Base.metadata,
        },
    )
    with Operations.context(context):
        getattr(module, action)()
    return output.getvalue()


def test_upgrade_only_replaces_the_exact_existing_origin_constraint():
    sql = migration_sql("upgrade")
    assert "DROP CONSTRAINT ck_trades_origin_provenance;" in sql
    assert "ADD CONSTRAINT ck_trades_origin_provenance CHECK" in sql
    assert "ck_trades_ck_trades" not in sql
    for origin in ("WORKSPACE_SELECTION", "EXTERNAL", "WORKSPACE_PLAN"):
        assert f"origin = '{origin}'" in sql
    for mutation in ("INSERT INTO", "UPDATE ", "DELETE FROM", "DROP TABLE", "DROP COLUMN"):
        assert mutation not in sql


def test_downgrade_refuses_to_erase_bound_plan_purchase_provenance():
    sql = migration_sql("downgrade")
    assert "IF EXISTS (SELECT 1 FROM trades WHERE origin = 'WORKSPACE_PLAN')" in sql
    assert sql.index("RAISE EXCEPTION") < sql.index("DROP CONSTRAINT")
    assert "DROP CONSTRAINT ck_trades_origin_provenance;" in sql
    assert "ck_trades_ck_trades" not in sql
    for mutation in ("INSERT INTO", "UPDATE ", "DELETE FROM", "DROP TABLE", "DROP COLUMN"):
        assert mutation not in sql
