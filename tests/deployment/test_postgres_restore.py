"""Explicit Linux recovery drill. Only a fresh, private PostgreSQL 17 cluster is used."""

import asyncio
import hashlib
import json
import os
import secrets
import socket
import subprocess
import tarfile
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from pydantic import SecretStr
from tests.integration.backend.database import test_product_deadline_review_postgres as deadline
from tests.integration.backend.test_bound_plan_purchase_postgres import (
    PLANS,
    make_plan,
    plan_payload,
    post,
)
from tests.integration.backend.test_realized_gross_report_postgres import _client, _state
from tests.integration.backend.test_trade_capture_safety import BASE, WORKSPACE
from tests.integration.backend.test_trade_plan_warrant_binding import content
from tests.integration.backend.test_usd_chf_currency_references import _migrate, _product_payload
from tests.unit.backend import test_legacy_issuer_migration_script as migration

from app.core.config import Environment, Settings
from app.core.config.settings import TelegramSettings
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.service.retained_quotes import RetainedWarrantQuoteProvider
from app.features.market_data.service.sparcero_refresh import run_due_sparcero_refresh
from app.features.market_data.service.types import WarrantQuoteRequest
from app.features.notification.domain.models import DeliveryResult, DeliveryStatus
from app.features.notification.persistence.durable_delivery import (
    SqlAlchemyDurableNotificationDeliveryStore,
)
from app.features.notification.service.daily_status import run_due_daily_status
from app.features.notification.service.durable_delivery import DurableNotificationDeliveryService
from app.features.notification.service.status_formatter import TelegramStatusInput
from app.features.operational_workspace.api.dtos import OperationalPositionsResponse
from app.features.product.persistence.review_evidence import ProductReviewAcquisitionModel
from app.features.product.service.review_acquisition import ProductReviewReadiness
from app.main import create_application
from app.providers.sparcero.client import SparceroError

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "tw_currency_ref_test_restore_source"
TARGET = "tw_currency_ref_test_restore_target"
PROVIDER = MarketDataProvider.BOERSE_STUTTGART_DELAYED
POLL_TIME = datetime(2026, 12, 21, 12, tzinfo=UTC)
DAILY_DISPATCHES = (
    (datetime(2026, 12, 28, 21, 45, tzinfo=UTC), "ACCEPTED"),
    (datetime(2026, 12, 29, 21, 45, tzinfo=UTC), "UNCONFIRMED"),
    (datetime(2026, 12, 30, 21, 45, tzinfo=UTC), "CLAIMED"),
)
DAILY_STATUS_TABLE = "daily_telegram_status"
forbid_outbound_http = deadline.forbid_outbound_http
migration_checkout = migration.migration_checkout


def run(*command, cwd=None):
    return subprocess.check_output(command, cwd=cwd, timeout=90, text=True).strip()


@pytest.fixture
def cluster(tmp_path, monkeypatch):
    # No operator URL, service file, default socket or shared test database.
    for key in list(os.environ):
        if key.startswith(("PG", "TRADING_WORKSPACE_")):
            monkeypatch.delenv(key)
    for tool in ("initdb", "pg_ctl", "pg_dump", "pg_restore", "psql", "createdb"):
        assert "(PostgreSQL) 17." in run(tool, "--version"), "Use PostgreSQL 17 binaries"
    with socket.socket() as available:
        available.bind(("127.0.0.1", 0))
        port = str(available.getsockname()[1])
    password = secrets.token_hex(24)
    role = "tw_restore_test_" + uuid4().hex
    for key, value in {
        "PGHOST": "127.0.0.1",
        "PGPORT": port,
        "PGUSER": role,
        "PGPASSWORD": password,
        "PGDATABASE": SOURCE,
        "PGDATA": str(tmp_path / "test-cluster"),
    }.items():
        monkeypatch.setenv(key, value)
    secret = tmp_path / "init-password"
    secret.write_text(password + "\n")
    run(
        "initdb", "-U", role, "-A", "scram-sha-256", "--pwfile", secret, "--no-locale", "-E", "UTF8"
    )
    secret.unlink()
    run(
        "pg_ctl",
        "-l",
        tmp_path / "server.log",
        "-o",
        f"-p {port} -h 127.0.0.1 -c unix_socket_directories=''",
        "-w",
        "start",
    )
    try:
        for name in (SOURCE, TARGET):
            run("createdb", "--maintenance-db=postgres", name)
        url = f"postgresql+asyncpg://{role}:{password}@127.0.0.1:{port}/"
        yield url + SOURCE, url + TARGET
    finally:
        run("pg_ctl", "-w", "-m", "fast", "stop")


def sql(database, statement):
    return run("psql", "-XAt", "--set=ON_ERROR_STOP=1", "-d", database, "-c", statement)


@dataclass(frozen=True)
class Snapshot:
    revision: str
    version: str
    schema: str
    sha256: str
    consent_sha256: str
    inputs_sha256: str


def identify(path):
    head = ScriptDirectory.from_config(Config(str(ROOT / "backend/alembic.ini"))).get_current_head()
    return Snapshot(
        run("git", "-C", ROOT, "rev-parse", "HEAD"),
        (ROOT / "VERSION").read_text().strip(),
        head,
        hashlib.sha256(path.read_bytes()).hexdigest(),
        hashlib.sha256((path.parent / "consent-state.tar").read_bytes()).hexdigest(),
        hashlib.sha256((path.parent / "inputs.sha256").read_bytes()).hexdigest(),
    )


def restore(path, expected):
    # The reference belongs to this run and is retained independently of the archive.
    if not (path.parent / "backups-verified").is_file() or identify(path) != expected:
        raise ValueError("Unexpected release, schema or backup checksum")
    run("sha256sum", "--check", "--status", "inputs.sha256", cwd=path.parent)
    consent = path.parent / "restored-consent"
    consent.mkdir(mode=0o700)
    with tarfile.open(path.parent / "consent-state.tar") as archive:
        archive.extractall(consent, filter="data")
    assert (consent / "consent-test.json").read_bytes() == b"{}"
    run("pg_restore", "--single-transaction", "--exit-on-error", "-d", TARGET, path)
    assert sql(TARGET, "SELECT version_num FROM alembic_version") == expected.schema


def delivery(database, adapter):
    return DurableNotificationDeliveryService(
        store=SqlAlchemyDurableNotificationDeliveryStore(database, deadline_delivery_enabled=True),
        adapter=adapter,
        new_id=uuid4,
        now=lambda: datetime.now(UTC),
    )


async def prepare(url):
    async with _client(url) as (client, database):
        scope = await deadline.prepare(client, database)
        product = await post(client, "/api/v1/warrants", await _product_payload(client))
        plan = await make_plan(client, product)
        payload = plan_payload(plan, product) | {"executed_on": scope["today"].isoformat()}
        purchase = await post(client, BASE + "/purchases/from-plan", payload)
        version = plan["latest_version"]["id"]
        amendment = await post(
            client,
            f"{PLANS}/{plan['plan']['id']}/versions/{version}/amendments",
            content("Synthetic second version", 112, product["underlying_id"])
            | {"change_reason": "Isolated restore drill"},
        )
        assert amendment["previous_version_id"] == purchase["trade"]["trade_plan_version_id"]
        now = datetime.now(UTC)
        async with database.session_context() as session:
            session.add(
                ProductReviewAcquisitionModel(
                    workspace_id=UUID(WORKSPACE),
                    warrant_id=UUID(scope["product"]["id"]),
                    attempted_at=now,
                    next_attempt_at=now + timedelta(hours=1),
                    outcome="REVIEW_READINESS_PARTIAL",
                    problems=["XSTU:SYNTHETIC_TEMPORARY_ERROR"],
                )
            )
            await session.commit()

        listing = UUID(scope["listing"]["id"])
        for at in (now - timedelta(minutes=6), now):
            original = deadline.saved.quote_result(listing, at)
            quote = replace(
                original.data,
                provider_symbol=deadline.ISIN,
                isin=deadline.ISIN,
                provider_exchange_code="XSTU",
                venue_mic="XSTU",
                original_evidence=None,
                source_mode=None,
            )
            result = replace(original, provider=PROVIDER, data=quote)
            adapter = AsyncMock()
            adapter.get_warrant_listing_quote.return_value = result
            request = WarrantQuoteRequest(UUID(WORKSPACE), listing, uuid4(), at)
            owner = RetainedWarrantQuoteProvider(
                database, adapter, PROVIDER, capture_clock=lambda at=at: at
            )
            assert await owner.get_warrant_listing_quote(request) == result

        source = AsyncMock()
        source.latest.side_effect = SparceroError("HTTP_429")
        await run_due_sparcero_refresh(database, source, POLL_TIME)
        source.latest.assert_awaited_once()

        evaluated = await deadline.evaluate(database.engine, scope)
        assert evaluated.outcome == "WARNING_DUE" and evaluated.notifications_created == 1
        adapter = AsyncMock()
        adapter.deliver.return_value = DeliveryResult(
            DeliveryStatus.FAILED, True, error_code="TEST"
        )
        assert await delivery(database, adapter).deliver_pending() == (
            adapter.deliver.return_value,
        )
        before = await _state(database.engine)
        assert len(before["execution_records"]) == len(before["trade_plan_versions"]) == 2
        assert {p["cost_basis"] for p in before["positions"]} == {Decimal(200), Decimal("23.50")}
        assert len(before["warrant_quote_samples"]) == 2
        assert before[deadline.ASSESSMENTS][0]["result"]["calculation"]["exit_session_date"]
        assert before["notification_delivery_attempts"][0]["attempt_number"] == 1
        assert before["sparcero_poll_slots"][0]["status"] == "HTTP_429"
        assert {doc["kind"] for doc in before["product_review_documents"]} == {
            "KID",
            "LISTING_TERMS",
        }
        for doc in before["product_review_documents"]:
            assert hashlib.sha256(doc["document"]).hexdigest() == doc["document_sha256"]
        return scope, payload, request, result, before


async def run_daily_dispatch(database, now, adapter, reader):
    # Same application entry point and fake transport pattern as the dedicated
    # PostgreSQL daily-status test. The credentials are deliberately synthetic.
    await run_due_daily_status(
        database=database,
        workspace_id=UUID(WORKSPACE),
        settings=TelegramSettings(
            enabled=True,
            bot_token=SecretStr("synthetic"),
            chat_id="synthetic",
            daily_status_enabled=True,
        ),
        adapter=adapter,
        read_snapshot=reader,
        now=lambda: now,
    )


async def prepare_daily_dispatches(url, before):
    expected_bodies = {}
    async with _client(url) as (_, database):
        assert await _state(database.engine) == before
        for now, expected in DAILY_DISPATCHES:
            reader = AsyncMock(
                return_value=TelegramStatusInput(
                    OperationalPositionsResponse(generated_at=now, positions=[]), {}
                )
            )
            adapter = AsyncMock()
            if expected == "ACCEPTED":
                adapter.deliver.return_value = DeliveryResult(
                    DeliveryStatus.DELIVERED, False, provider_message_id="123"
                )
            elif expected == "UNCONFIRMED":
                adapter.deliver.return_value = DeliveryResult(
                    DeliveryStatus.FAILED, True, error_code="TELEGRAM_TRANSPORT_ERROR"
                )
            else:
                adapter.deliver.side_effect = asyncio.CancelledError()
            if expected == "CLAIMED":
                with pytest.raises(asyncio.CancelledError):
                    await run_daily_dispatch(database, now, adapter, reader)
            else:
                await run_daily_dispatch(database, now, adapter, reader)
            adapter.deliver.assert_awaited_once()
            reader.assert_awaited_once()
            expected_bodies[now.date()] = adapter.deliver.await_args.kwargs["body"]

        after = await _state(database.engine)
        assert {table for table in before if before[table] != after[table]} == {DAILY_STATUS_TABLE}
        dispatches = {row["local_date"]: row for row in after[DAILY_STATUS_TABLE]}
        assert len(dispatches) == len(after[DAILY_STATUS_TABLE]) == len(DAILY_DISPATCHES)
        for now, expected in DAILY_DISPATCHES:
            row = dispatches[now.date()]
            assert row["workspace_id"] == UUID(WORKSPACE)
            assert row["destination_key"] == "telegram_default"
            assert row["cutoff_at"] == row["snapshot_at"] == row["claimed_at"] == now
            assert row["status"] == expected
            assert row["body"] == expected_bodies[now.date()]
            provider_message_id = "123" if expected == "ACCEPTED" else None
            error_code = "TELEGRAM_TRANSPORT_ERROR" if expected == "UNCONFIRMED" else None
            completed_at = None if expected == "CLAIMED" else now
            assert row["provider_message_id"] == provider_message_id
            assert row["error_code"] == error_code
            assert row["completed_at"] == completed_at
            (chunk,) = row["chunks"]
            assert chunk["status"] == expected and chunk["body"] == row["body"]
            assert chunk["claimed_at"] == now.isoformat()
            assert chunk.get("provider_message_id") == provider_message_id
            assert chunk.get("error_code") == error_code
            assert chunk.get("completed_at") == (completed_at.isoformat() if completed_at else None)
        return after


async def assert_daily_dispatches_not_replayed(database):
    adapter = AsyncMock()
    adapter.deliver.side_effect = AssertionError("A restored day may not be sent again")
    reader = AsyncMock(side_effect=AssertionError("A restored day needs no new snapshot"))
    for now, _ in DAILY_DISPATCHES:
        await run_daily_dispatch(database, now, adapter, reader)
    adapter.deliver.assert_not_awaited()
    reader.assert_not_awaited()


def reaction_endpoint(before):
    (alert,) = before["alerts"]
    return f"/api/v1/alerts/trades/{alert['trade_id']}/{alert['id']}/reactions"


async def prepare_reactions(url, before):
    async with _client(url) as (client, database):
        assert await _state(database.engine) == before
        for kind in ("SEEN", "DECLINED"):
            response = await client.post(reaction_endpoint(before), json={"kind": kind})
            assert response.status_code == 200, response.text
        after = await _state(database.engine)
        assert {table for table in before if before[table] != after[table]} == {"alert_reactions"}
        assert {row["kind"] for row in after["alert_reactions"]} == {"SEEN", "DECLINED"}
        return after


async def resume(url, scope, payload, request, quote, before):
    async with _client(url) as (client, database):
        assert await _state(database.engine) == before
        await assert_daily_dispatches_not_replayed(database)
        for kind in ("SEEN", "DECLINED"):
            response = await client.post(reaction_endpoint(before), json={"kind": kind})
            assert response.status_code == 200, response.text
        assert await _state(database.engine) == before
        await post(client, BASE + "/purchases/from-plan", payload)
        await ProductReviewReadiness(database).prepare_for_review(
            workspace_id=UUID(WORKSPACE),
            trade_id=UUID(scope["capture"]["trade"]["id"]),
            position_id=UUID(scope["capture"]["position"]["id"]),
        )
        source = AsyncMock()
        await run_due_sparcero_refresh(database, source, POLL_TIME)
        saved = await RetainedWarrantQuoteProvider(database, source, PROVIDER).read_saved(request)
        assert saved.data.observed_at == quote.data.observed_at
        assert saved.retrieved_at == quote.retrieved_at and saved.data.bid == quote.data.bid
        assert not source.mock_calls
        evaluation = await deadline.evaluate(database.engine, scope)
        assert (
            evaluation.unchanged
            and not evaluation.alerts_created
            and not evaluation.notifications_created
        )
        assert await _state(database.engine) == before

        adapter = AsyncMock()
        adapter.deliver.return_value = DeliveryResult(DeliveryStatus.DELIVERED, False, "test-only")
        assert await delivery(database, adapter).deliver_pending() == (
            adapter.deliver.return_value,
        )
    async with _client(url) as (_, restarted):
        assert not await delivery(restarted, adapter).deliver_pending()
        adapter.deliver.assert_awaited_once()
        after = await _state(restarted.engine)
        assert [
            (a["attempt_number"], a["status"])
            for a in sorted(
                after["notification_delivery_attempts"], key=lambda a: a["attempt_number"]
            )
        ] == [(1, "FAILED"), (2, "DELIVERED")]
        changed = {table for table in before if before[table] != after[table]}
        assert changed == {"notifications", "notification_delivery_attempts"}


async def assert_source_unchanged(url, before):
    # A target restore and resumed work must not change the backup source.
    async with _client(url) as (_, database):
        assert await _state(database.engine) == before


def backup(checkout):
    # Exercise the production shell's actual backup ordering and redirections.
    # Its Docker fixture handles all container calls except these two PG tools.
    root, state, env = checkout
    docker = root.parent / "bin/docker"
    docker.rename(docker.with_name("simulated-docker"))
    for name in list(env):
        if name.startswith(("PG", "TRADING_WORKSPACE_")):
            del env[name]
    env.update({k: v for k, v in os.environ.items() if k.startswith("PG")})
    docker.write_text("""#!/bin/sh
set -eu
case "$*" in
    "exec trading-workspace-database-1 sh -c pg_dump "*)
        if [ "$TEST_FAIL" = interrupt-backup ]; then
            pg_dump --no-password --format=custom | head -c 1024
            exit 73
        fi
        exec pg_dump --no-password --format=custom ;;
    "exec -i trading-workspace-database-1 pg_restore --list") exec pg_restore --list ;;
esac
exec "$(dirname "$0")/simulated-docker" "$@"
""")
    docker.chmod(0o700)
    partial = root.parent / "interrupted"
    for folder, fault in ((partial, "interrupt-backup"), (state, "migration")):
        attempt = (root, folder, dict(env, TEST_FAIL=fault))
        result = migration.run(attempt, "prepare")
        assert result.returncode == 0, result.stderr
        assert migration.run(attempt, "apply").returncode != 0
        assert (folder / "apply-started").exists() and not (folder / "deployed").exists()
        for marker in ("backups-verified", "migration-started"):
            assert (folder / marker).exists() == (folder == state)
    assert (partial / "database.dump").stat().st_size == 1024
    return state / "database.dump", partial / "database.dump"


def startup(url, *, development=False):
    settings = Settings(
        _env_file=None,
        environment=Environment.DEVELOPMENT if development else Environment.PRODUCTION,
        database_url=url,
        log_level="CRITICAL",
        market_data={"sparcero": {"key_file": "/dev/null"}},
    )
    with TestClient(create_application(settings, verify_startup_schema=True)) as client:
        assert client.get("/health/ready").json() == {"status": "ready"}


def test_complete_restore_and_restart(cluster, migration_checkout, tmp_path):
    source, target = cluster
    startup(target, development=True)
    with pytest.raises(RuntimeError, match="Database schema mismatch"):
        startup(target)
    sql(TARGET, "CREATE TABLE partial_restore (marker integer)")
    with pytest.raises(RuntimeError, match="Database schema mismatch"):
        startup(target, development=True)
    sql(TARGET, "DROP TABLE partial_restore")
    # Fail in the second CREATE TABLE of 0069. The first must roll back with it.
    _migrate(source, "20261228_0068")
    with pytest.raises(RuntimeError, match="Database schema mismatch"):
        startup(source, development=True)
    sql(SOURCE, "CREATE TABLE sparcero_poll_slots (injected_failure integer)")
    with pytest.raises(AssertionError, match="already exists"):
        _migrate(source, "20261228_0069")
    assert sql(SOURCE, "SELECT version_num FROM alembic_version") == "20261228_0068"
    assert sql(SOURCE, "SELECT to_regclass('sparcero_trade_observations') IS NULL") == "t"
    sql(SOURCE, "DROP TABLE sparcero_poll_slots")
    _migrate(source, "head")
    facts = asyncio.run(prepare(source))
    # Prove the existing Sparcero downgrade guard independently, before the
    # new nonempty daily-status guard can intercept it. Transactional DDL
    # must restore the empty 0071/0072 tables and head when 0069 rejects the downgrade.
    with pytest.raises(
        AssertionError, match="Cannot downgrade while recorded Sparcero evidence exists"
    ):
        _migrate(source, "20261228_0068", action="downgrade")
    assert sql(SOURCE, "SELECT version_num FROM alembic_version") == "20261230_0072"
    facts = (*facts[:-1], asyncio.run(prepare_daily_dispatches(source, facts[-1])))
    with pytest.raises(
        AssertionError, match="Cannot downgrade while recorded Telegram status dispatches exist"
    ):
        _migrate(source, "20261228_0069", action="downgrade")
    assert sql(SOURCE, "SELECT version_num FROM alembic_version") == "20261230_0072"
    facts = (*facts[:-1], asyncio.run(prepare_reactions(source, facts[-1])))
    archive, partial = backup(migration_checkout)
    assert run("pg_restore", "--list", archive)
    snapshot = identify(archive)
    assert sql(SOURCE, "SELECT version_num FROM alembic_version") == snapshot.schema
    print(json.dumps(asdict(snapshot) | {"tables": len(facts[-1])}, sort_keys=True))

    wrong = archive.parent / "other.dump"
    run("pg_dump", "-Fc", "-d", TARGET, "-f", wrong)
    for candidate, expected in (
        (partial, snapshot),
        (wrong, snapshot),
        (archive, replace(snapshot, revision="0" * 40)),
        (archive, replace(snapshot, schema="20261228_0068")),
        (archive, replace(snapshot, version="0.0.0")),
        (archive, replace(snapshot, consent_sha256="0" * 64)),
        (archive, replace(snapshot, inputs_sha256="0" * 64)),
    ):
        with pytest.raises(ValueError, match="Unexpected release"):
            restore(candidate, expected)
    assert sql(TARGET, "SELECT to_regclass('alembic_version') IS NULL") == "t"
    restore(archive, snapshot)
    with pytest.raises(
        AssertionError, match="Cannot downgrade while recorded alert reactions exist"
    ):
        _migrate(target, "20261230_0071", action="downgrade")
    assert sql(TARGET, "SELECT version_num FROM alembic_version") == "20261230_0072"
    assert sql(TARGET, "SELECT count(*) FROM daily_telegram_status") == "3"
    assert sql(TARGET, "SELECT count(*) FROM alert_reactions") == "2"
    run("pg_ctl", "-w", "-m", "fast", "-l", tmp_path / "server.log", "restart")
    startup(target)
    asyncio.run(resume(target, *facts))
    asyncio.run(assert_source_unchanged(source, facts[-1]))
    sql(TARGET, "INSERT INTO alembic_version VALUES ('synthetic_mixed_revision')")
    with pytest.raises(RuntimeError, match="Database schema mismatch"):
        startup(target)
