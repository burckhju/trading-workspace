"""Durable claim and outcome using an isolated migrated PostgreSQL database."""

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from pydantic import SecretStr
from sqlalchemy import select
from tests.integration.backend.learning.test_journal_write_postgres import (
    journal_database as guarded_database,
)
from tests.integration.backend.test_realized_gross_report_postgres import _client
from tests.integration.backend.test_usd_chf_currency_references import _migrate

from app.core.config.settings import TelegramSettings
from app.features.notification.domain.models import DeliveryResult, DeliveryStatus
from app.features.notification.persistence.models import DailyTelegramStatusModel
from app.features.notification.service.daily_status import run_due_daily_status
from app.features.notification.service.status_formatter import TelegramStatusInput
from app.features.operational_workspace.api.dtos import OperationalPositionsResponse

NOW = datetime(2026, 12, 30, 21, 45, tzinfo=UTC)
WORKSPACE = UUID("00000000-0000-4000-8000-000000000001")


@pytest.fixture
def status_database() -> Iterator[str]:
    yield from guarded_database.__wrapped__()


@pytest.mark.parametrize(
    "transport,expected",
    [
        (DeliveryResult(DeliveryStatus.DELIVERED, False, provider_message_id="1"), "ACCEPTED"),
        (
            DeliveryResult(DeliveryStatus.FAILED, True, error_code="TELEGRAM_TRANSPORT_ERROR"),
            "UNCONFIRMED",
        ),
        (asyncio.CancelledError(), "CLAIMED"),
    ],
)
def test_day_claim_is_durable_across_reentry_cancel_and_competing_worker(
    status_database, transport, expected
):
    _migrate(status_database, "head")
    telegram = TelegramSettings(
        enabled=True,
        bot_token=SecretStr("synthetic"),
        chat_id="synthetic",
        daily_status_enabled=True,
    )

    async def exercise():
        async with _client(status_database) as (client, database):
            reader = AsyncMock(
                return_value=TelegramStatusInput(
                    OperationalPositionsResponse(generated_at=NOW, positions=[]), {}
                )
            )
            adapter = AsyncMock()
            if isinstance(transport, BaseException):
                adapter.deliver.side_effect = transport
            else:
                adapter.deliver.return_value = transport

            async def run():
                await run_due_daily_status(
                    database=database,
                    workspace_id=WORKSPACE,
                    settings=telegram,
                    adapter=adapter,
                    read_snapshot=reader,
                    now=lambda: NOW,
                )

            if isinstance(transport, asyncio.CancelledError):
                with pytest.raises(asyncio.CancelledError):
                    await run()
            else:
                await asyncio.gather(run(), run())
            await run()
            adapter.deliver.assert_awaited_once()
            async with database.session_context() as session:
                (status,) = (await session.scalars(select(DailyTelegramStatusModel))).all()
                assert status.local_date == NOW.date() and status.status == expected
                assert status.body == adapter.deliver.await_args.kwargs["body"]
                assert status.provider_message_id == ("1" if expected == "ACCEPTED" else None)
                assert (status.completed_at is None) == (expected == "CLAIMED")
            response = await client.get("/api/v1/operational-workspace/telegram-status-delivery")
            assert response.status_code == 200
            body = response.json()
            assert body["last"]["status"] == expected
            assert "body" not in body["last"] and "provider_message_id" not in body["last"]

    asyncio.run(exercise())


def test_large_portfolio_chunks_preserve_every_position_and_partial_transport(status_database):
    from tests.unit.backend.features.notification.test_status_formatter import row

    _migrate(status_database, "head")
    telegram = TelegramSettings(
        enabled=True,
        bot_token=SecretStr("synthetic"),
        chat_id="synthetic",
        daily_status_enabled=True,
    )

    async def exercise():
        async with _client(status_database) as (client, database):
            snapshot = OperationalPositionsResponse(
                generated_at=NOW,
                positions=[row(product_name="SYNTHETIC " + "🚀" * 25) for _ in range(150)],
            )
            reader = AsyncMock(return_value=TelegramStatusInput(snapshot, {}))
            adapter = AsyncMock()
            adapter.deliver.side_effect = [
                DeliveryResult(DeliveryStatus.DELIVERED, False, provider_message_id="12"),
                DeliveryResult(DeliveryStatus.FAILED, True, error_code="TELEGRAM_TRANSPORT_ERROR"),
            ]

            async def run():
                await run_due_daily_status(
                    database=database,
                    workspace_id=WORKSPACE,
                    settings=telegram,
                    adapter=adapter,
                    read_snapshot=reader,
                    now=lambda: NOW,
                )

            await run()
            await run()
            assert adapter.deliver.await_count == 2
            async with database.session_context() as session:
                (status,) = (await session.scalars(select(DailyTelegramStatusModel))).all()
                assert status.status == "PARTIAL"
                assert len(status.chunks) > 2
                assert [chunk["status"] for chunk in status.chunks[:2]] == [
                    "ACCEPTED",
                    "UNCONFIRMED",
                ]
                assert all(chunk["status"] == "CANCELLED" for chunk in status.chunks[2:])
                assert status.chunks[0]["provider_message_id"] == "12"
                reconstructed = "\n".join(
                    chunk["body"].split("\n", 1)[1] for chunk in status.chunks
                )
                assert (
                    reconstructed == status.body
                    and status.body.count("Tagesänderung nicht belegbar") == 150
                )
                assert all(
                    len(chunk["body"].encode("utf-16-le")) // 2 <= 4096 for chunk in status.chunks
                )
            response = await client.get("/api/v1/operational-workspace/telegram-status-delivery")
            assert response.status_code == 200 and response.json()["last"]["chunks_accepted"] == 1

    asyncio.run(exercise())
