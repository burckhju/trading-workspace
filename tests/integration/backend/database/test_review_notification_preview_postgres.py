"""The activation inventory uses a real read-only PostgreSQL snapshot and no sends."""

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, Mock
from uuid import UUID, uuid4

import httpx
import pytest
from sqlalchemy import event
from tests.integration.backend.learning.test_journal_write_postgres import (
    journal_database as guarded_database,
)
from tests.integration.backend.test_realized_gross_report_postgres import _client, _state
from tests.integration.backend.test_trade_capture_safety import BASE, product, purchase
from tests.integration.backend.test_usd_chf_currency_references import _migrate

from app.core.config import Environment, Settings
from app.features.alert.domain.models import Alert, AlertSeverity, AlertStatus, AlertType
from app.features.alert.persistence.repositories import SqlAlchemyAlertRepository
from app.features.notification.persistence.models import NotificationModel
from app.features.position_monitoring.domain.product_deadline_review import RULE_SCOPE
from app.tools import monitoring_resume


@pytest.fixture
def preview_database() -> Iterator[str]:
    yield from guarded_database.__wrapped__()


@pytest.fixture(autouse=True)
def forbid_external_calls(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    asynchronous = AsyncMock(side_effect=AssertionError("External HTTP forbidden"))
    synchronous = Mock(side_effect=AssertionError("External HTTP forbidden"))
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", asynchronous)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", synchronous)
    yield
    asynchronous.assert_not_awaited()
    synchronous.assert_not_called()


@pytest.mark.parametrize("unexpected_pending_on", ("terminal", "default_alongside"))
def test_preview_preserves_database_and_separates_families_and_pending_terminal_alerts(
    preview_database: str, monkeypatch: pytest.MonkeyPatch, unexpected_pending_on: str
) -> None:
    _migrate(preview_database, "head")

    async def scenario() -> None:
        async with _client(preview_database) as (client, database):
            warrant = await product(client)
            bought = await client.post(BASE + "/purchases/external", json=purchase(warrant))
            assert bought.status_code == 201, bought.text
            trade = UUID(bought.json()["trade"]["id"])
            position = UUID(bought.json()["position"]["id"])
            now = datetime.now(UTC)
            alerts = tuple(
                Alert(
                    id=uuid4(),
                    position_id=position,
                    trade_id=trade,
                    alert_type=AlertType.POSITION_DATA_UNAVAILABLE,
                    severity=AlertSeverity.WARNING,
                    rule_key=f"synthetic-preview:{uuid4()}",
                    reason="Synthetic review data problem",
                    observed_value=None,
                    threshold_value=None,
                    market_data_observed_at=None,
                    detected_at=now - timedelta(days=2),
                    status=AlertStatus.OPEN if index < 2 else AlertStatus.RESOLVED,
                    resolved_at=None if index < 2 else now,
                    price_context={
                        "scope": RULE_SCOPE if index == 1 else "INDICATIVE_ENTRY_V2",
                        "rule_version": "synthetic-preview-v1",
                    },
                )
                for index in range(4)
            )
            async with database.session_context() as session:
                repository = SqlAlchemyAlertRepository(session)
                for item in alerts:
                    await repository.add(item)
                await session.flush()
                # The last resolved alert has no pending work and must be absent.
                for item in alerts[1:3]:
                    session.add(
                        NotificationModel(
                            id=uuid4(),
                            alert_id=item.id,
                            channel="TELEGRAM",
                            destination_key="telegram_default",
                            body="Synthetic stored notice; never send",
                            created_at=now - timedelta(days=1),
                            status="PENDING",
                        )
                    )
                await session.commit()
            before = await _state(database.engine)
            settings = Settings(
                _env_file=None, environment=Environment.TEST, database_url=preview_database
            )
            settings.position_monitoring.review_scope = "INDICATIVE_ENTRY_V2"
            monkeypatch.setattr(monitoring_resume, "get_settings", lambda: settings)
            statements: list[str] = []

            def record(_connection, _cursor, statement, _parameters, _context, _executemany):
                statements.append(statement)

            # Use the same guarded manager to observe the real SQL executed by the tool.
            monkeypatch.setattr(monitoring_resume, "DatabaseManager", lambda _: database)
            event.listen(database.engine.sync_engine, "before_cursor_execute", record)
            try:
                first = await monitoring_resume.review_preview()
                second = await monitoring_resume.review_preview()
            finally:
                event.remove(database.engine.sync_engine, "before_cursor_execute", record)
            assert first["fingerprint"] == second["fingerprint"]
            assert first["summary"]["open_episodes"] == 2
            assert first["summary"]["without_notification"] == 1
            assert first["summary"]["pending"] == 2
            assert first["summary"]["pending_terminal_alerts"] == 1
            assert first["families"]["ENTRY"]["open_episodes"] == 1
            assert first["families"]["DEADLINE"]["open_episodes"] == 1
            assert len(first["items"]) == 3
            assert first["read_only"] and not first["message_sent"]
            assert any("REPEATABLE READ READ ONLY" in query for query in statements)
            assert all(query.lstrip().startswith(("SELECT", "SET")) for query in statements)
            assert await _state(database.engine) == before

            # The dispatcher scans every pending destination. A terminal alert
            # with only unexpected pending work must not disappear from this read.
            target = alerts[3] if unexpected_pending_on == "terminal" else alerts[1]
            async with database.session_context() as session:
                session.add(
                    NotificationModel(
                        id=uuid4(),
                        alert_id=target.id,
                        channel="TELEGRAM",
                        destination_key="different-synthetic-destination",
                        body="Synthetic unexpected destination; never send",
                        created_at=now,
                        status="PENDING",
                    )
                )
                await session.commit()
            before_failure = await _state(database.engine)
            with pytest.raises(
                ValueError, match=r"^MONITORING_REVIEW_PREVIEW_UNEXPECTED_DESTINATION$"
            ):
                await monitoring_resume.review_preview()
            assert await _state(database.engine) == before_failure

    asyncio.run(scenario())
