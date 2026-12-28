"""Explicit reactions on disposable PostgreSQL. No provider, scheduler or real sends."""

import asyncio
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from tests.integration.backend.database.test_position_review_notification_postgres import (
    mocked_delivery,
    pending,
)
from tests.integration.backend.learning.test_journal_write_postgres import (
    journal_database as guarded_database,
)
from tests.integration.backend.test_realized_gross_report_postgres import _client
from tests.integration.backend.test_trade_capture_safety import BASE, product, purchase
from tests.integration.backend.test_usd_chf_currency_references import _migrate

from app.features.alert.domain.models import AlertType
from app.features.alert.persistence.models import AlertReactionModel
from app.features.notification.domain.models import DeliveryStatus
from app.features.notification.persistence.models import NotificationDeliveryAttemptModel
from app.features.trade_position.persistence.models import ExecutionRecordModel, PositionModel


@pytest.fixture
def reaction_database():
    yield from guarded_database.__wrapped__()


def test_explicit_actor_reactions_survive_upgrade_retry_delivery_and_closure(
    reaction_database, monkeypatch
):
    _migrate(reaction_database, "20261228_0069")

    async def seed():
        async with _client(reaction_database) as (client, database):
            warrant = await product(client)
            bought = await client.post(BASE + "/purchases/external", json=purchase(warrant))
            assert bought.status_code == 201, bought.text
            trade = UUID(bought.json()["trade"]["id"])
            position = UUID(bought.json()["position"]["id"])
            alert, notice = await pending(database, trade, position, AlertType.STOP_REACHED)
            path = f"/api/v1/alerts/trades/{trade}"
            historical = (await client.get(path)).json()[0]
            assert historical["id"] == str(alert.id)
            assert historical["reactions"] is None and not historical["can_react"]
            assert historical["notifications"][0]["id"] == str(notice.id)
            rejected = await client.post(f"{path}/{alert.id}/reactions", json={"kind": "SEEN"})
            assert rejected.status_code == 503
            assert rejected.json()["code"] == "ALERT_REACTIONS_UNAVAILABLE"
            return trade, position, alert.id, notice.id

    trade, position, alert, notice = asyncio.run(seed())
    _migrate(reaction_database, "head")
    path = f"/api/v1/alerts/trades/{trade}"
    endpoint = f"{path}/{alert}/reactions"
    other_actor = {"X-Actor-ID": str(uuid4())}

    async def exercise():
        async with _client(reaction_database) as (client, database):
            previous = (await client.get(path)).json()[0]
            assert previous["reactions"] == [] and previous["can_react"]
            assert previous["notifications"][0]["status"] == "PENDING"
            body = {"kind": "SEEN"}
            wrong = endpoint.replace(str(trade), str(uuid4()))
            assert (await client.post(wrong, json=body)).status_code == 404
            for invalid in ({"kind": "EXECUTED"}, {**body, "status": "RESOLVED"}):
                assert (await client.post(endpoint, json=invalid)).status_code == 422
            seen, retry = await asyncio.gather(
                client.post(endpoint, json=body), client.post(endpoint, json=body)
            )
            assert seen.status_code == retry.status_code == 200
            assert seen.json() == retry.json()
            declined = await client.post(endpoint, json={"kind": "DECLINED"})
            assert declined.status_code == 200
            current = (await client.get(path)).json()[0]
            assert current == {**previous, "reactions": [seen.json(), declined.json()]}
            assert (await client.get(path, headers=other_actor)).json()[0] == previous
            async with database.session_context() as session:
                assert len(tuple(await session.scalars(select(AlertReactionModel)))) == 2
                assert len(tuple(await session.scalars(select(ExecutionRecordModel)))) == 1
                assert (await session.get(PositionModel, position)).open_quantity == 10
                assert await session.scalar(select(NotificationDeliveryAttemptModel)) is None
                with pytest.raises(DBAPIError, match="append-only"):
                    await session.execute(text("DELETE FROM alert_reactions"))
                await session.rollback()

            # An explicit rejection has no transport meaning or effect on the next alert.
            _, adapter, delivery = mocked_delivery(database, monkeypatch)
            assert (await delivery.deliver(notice)).status is DeliveryStatus.DELIVERED
            adapter.deliver.assert_awaited_once()
            independent, _ = await pending(database, trade, position, AlertType.TARGET_REACHED)
            values = {row["id"]: row for row in (await client.get(path)).json()}
            assert values[str(independent.id)]["reactions"] == []
            assert values[str(alert)]["status"] == "OPEN"
            assert values[str(alert)]["notifications"][0]["status"] == "DELIVERED"

            response = await client.post(
                f"{BASE}/trades/{trade}/sales",
                json={
                    "quantity": 10,
                    "price_per_unit": "0.48",
                    "executed_on": "2026-08-18",
                    "execution_timezone": "Europe/Berlin",
                    "request_id": str(uuid4()),
                },
            )
            assert response.status_code == 201, response.text
            assert (await client.post(endpoint, json=body)).json() == seen.json()
            assert (await client.post(endpoint, json=body, headers=other_actor)).status_code == 409
            history = {row["id"]: row for row in (await client.get(path)).json()}
            assert not history[str(alert)]["can_react"]
            assert history[str(alert)]["reactions"] == current["reactions"]

    asyncio.run(exercise())
    with pytest.raises(
        AssertionError, match="Cannot downgrade while recorded alert reactions exist"
    ):
        _migrate(reaction_database, "20261228_0069", action="downgrade")
