"""Compile historical and new DDL under the application's naming convention."""

import importlib.util
import re
from io import StringIO
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory

from app.database.base import Base

PATH = Path(__file__).parents[5] / "backend/migrations/versions/20261213_0066_plan_purchase.py"
LEGACY_PATH = PATH.with_name("20260817_0014_ft009_trade_position_persistence.py")


def migration_sql(action, path=PATH):
    specification = importlib.util.spec_from_file_location("plan_purchase_migration", path)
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


def historical_origin_constraint_name():
    sql = migration_sql("upgrade", LEGACY_PATH)
    match = re.search(r"CONSTRAINT (\w+) CHECK \(\s*\(\s*origin = 'WORKSPACE_SELECTION'", sql)
    assert match is not None
    return match.group(1)


def test_origin_constraint_name_matches_the_entire_migration_history():
    scripts = ScriptDirectory(str(PATH.parent.parent))
    history = list(scripts.walk_revisions(base="base", head="20261211_0065"))
    changes = [
        revision.revision
        for revision in history
        if "trades_origin_provenance" in Path(revision.path).read_text()
    ]
    assert changes == ["20260817_0014"]
    assert historical_origin_constraint_name() == "ck_trades_ck_trades_origin_provenance"


def test_plan_purchase_follows_published_onboarding_without_a_parallel_head():
    scripts = ScriptDirectory(str(PATH.parent.parent))
    assert scripts.get_heads() == ["20261230_0072"]
    assert scripts.get_revision("20261228_0068").down_revision == "20261220_0067"
    assert scripts.get_revision("20261230_0072").down_revision == "20261230_0071"
    assert scripts.get_revision("20261230_0071").down_revision == "20261228_0069"
    assert scripts.get_revision("20261228_0069").down_revision == "20261228_0068"
    assert scripts.get_revision("20261220_0067").down_revision == "20261213_0066"
    assert scripts.get_revision("20261213_0066").down_revision == "20261211_0065"
    assert scripts.get_revision("20261211_0065").down_revision == "20261209_0064"


def test_upgrade_only_replaces_the_exact_existing_origin_constraint():
    sql = migration_sql("upgrade")
    name = historical_origin_constraint_name()
    assert f"DROP CONSTRAINT {name};" in sql
    assert f"ADD CONSTRAINT {name} CHECK" in sql
    for origin in ("WORKSPACE_SELECTION", "EXTERNAL", "WORKSPACE_PLAN"):
        assert f"origin = '{origin}'" in sql
    for mutation in ("INSERT INTO", "UPDATE ", "DELETE FROM", "DROP TABLE", "DROP COLUMN"):
        assert mutation not in sql


def test_downgrade_refuses_to_erase_bound_plan_purchase_provenance():
    sql = migration_sql("downgrade")
    name = historical_origin_constraint_name()
    assert "IF EXISTS (SELECT 1 FROM trades WHERE origin = 'WORKSPACE_PLAN')" in sql
    assert sql.index("RAISE EXCEPTION") < sql.index("DROP CONSTRAINT")
    assert f"DROP CONSTRAINT {name};" in sql
    assert f"ADD CONSTRAINT {name} CHECK" in sql
    for mutation in ("INSERT INTO", "UPDATE ", "DELETE FROM", "DROP TABLE", "DROP COLUMN"):
        assert mutation not in sql
