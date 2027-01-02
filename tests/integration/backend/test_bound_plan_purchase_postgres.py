"""Synthetic owner API qualification; no provider, broker or production database."""

import asyncio
from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, Mock
from uuid import UUID, uuid4

import httpx
import pytest
from pydantic import TypeAdapter
from tests.integration.backend.learning.test_journal_write_postgres import (
    journal_database as guarded_database,
)
from tests.integration.backend.learning.test_journal_write_postgres import (
    remove_synthetic_plan_price_bindings,
)
from tests.integration.backend.test_realized_gross_report_postgres import (
    _client,
    _state,
)
from tests.integration.backend.test_trade_capture_safety import (
    BASE,
    WORKSPACE,
    purchase,
    sql,
)
from tests.integration.backend.test_trade_plan_warrant_binding import content
from tests.integration.backend.test_usd_chf_currency_references import (
    _migrate,
    _product_payload,
)
from tests.integration.backend.test_warrant_onboarding_workflow import (
    ISIN as ONBOARDING_ISIN,
)
from tests.integration.backend.test_warrant_onboarding_workflow import (
    SyntheticCollector,
)
from tests.integration.backend.test_warrant_onboarding_workflow import (
    evidence as onboarding_evidence,
)
from tests.integration.backend.test_warrant_onboarding_workflow import (
    references as onboarding_references,
)

from app.features.market_data.domain.enums import (
    CacheStatus,
    MarketDataCapability,
    MarketDataProvider,
    QualityStatus,
)
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.persistence.models import WarrantQuoteObservationModel
from app.features.market_data.service.types import MarketDataResult
from app.features.position_monitoring.service.subjects import SqlAlchemyMonitoringSubjectReader
from app.features.product.service.onboarding import WarrantOnboardingService

PLANS = "/api/v1/trade-plans"
PUBLISHED_REVISION = "20261211_0065"
QUOTE_RESULT = TypeAdapter(MarketDataResult[WarrantQuoteSnapshot | None])


@pytest.fixture
def database():
    yield from guarded_database.__wrapped__()


@pytest.fixture(autouse=True)
def forbid_external_calls(monkeypatch):
    async_transport = AsyncMock(side_effect=AssertionError("External HTTP forbidden"))
    sync_transport = Mock(side_effect=AssertionError("External HTTP forbidden"))
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", async_transport)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", sync_transport)
    yield
    async_transport.assert_not_awaited()
    sync_transport.assert_not_called()


async def post(client, path, body=None):
    response = await client.post(path, json=body)
    assert response.status_code in (200, 201), response.text
    return response.json()


async def make_plan(client, product, *, approved=True):
    plan = await post(
        client,
        PLANS,
        {
            "origin_type": "MANUAL",
            "underlying_id": product["underlying_id"],
            "warrant_id": product["id"],
            **content("Synthetic bound purchase", Decimal("100.11"), product["underlying_id"]),
        },
    )
    if approved:
        path = f"{PLANS}/{plan['plan']['id']}/versions/{plan['latest_version']['id']}"
        for action in ("submit-review", "approve"):
            await post(client, f"{path}/{action}")
    return plan


def plan_payload(plan, product, *, currency="EUR", price="2.35"):
    body = purchase(product["id"]) | {
        "trade_plan_id": plan["plan"]["id"],
        "trade_plan_version_id": plan["latest_version"]["id"],
        "price_per_unit": price,
    }
    if currency:
        body["currency_confirmation"] = {
            "currency_code": currency,
            "source": "USER_CONFIRMED",
            "note": "Synthetic receipt",
        }
    return body


def test_product_change_facts_keep_their_own_plan_cost_and_observation(database):
    """PB-017 example using only existing commands, no implicit switch or order."""
    _migrate(database, "head")

    async def exercise():
        async with _client(database) as (client, manager):
            template = await _product_payload(client)
            old, new = [
                await post(
                    client, "/api/v1/warrants", template | {"isin": isin, "display_name": isin}
                )
                for isin in ("DE000SYN0013", "DE000SYN0021")
            ]
            a, b = await make_plan(client, old), await make_plan(client, new)
            buy = BASE + "/purchases/from-plan"
            initial = await post(client, buy, plan_payload(a, old, price="2.00"))
            source = initial["trade"]["id"]
            # The historical review reads only this trade's approved version.
            review = await client.get(
                f"/api/v1/position-monitoring/trades/{source}/hebeltrader-targets/qualification-preview",
                params={"position_id": initial["position"]["id"]},
            )
            assert review.status_code == 200, review.text
            assert review.json()["report"]["latest_assessment"] is None
            original = f"{BASE}/trades/{source}"
            observation = f"/api/v1/post-trade/trades/{source}/observation"
            facts = {
                "quantity": 4,
                "price_per_unit": "2.50",
                "executed_on": "2026-08-18",
                "execution_timezone": "Europe/Berlin",
            }
            sale = await post(client, original + "/sales", facts | {"request_id": str(uuid4())})
            assert sale["position"]["open_quantity"] == 6
            assert Decimal(sale["position"]["cost_basis"]) == 12
            assert len((await _state(manager.engine))["trades"]) == 1
            acquired = await post(
                client,
                buy,
                plan_payload(b, new, price="3.00", currency="USD")
                | {"quantity": 7, "executed_on": "2026-08-19"},
            )
            target = acquired["trade"]["id"]
            assert target != source
            assert acquired["execution"]["currency_resolution"]["currency_code"] == "USD"
            assert (await client.post(observation)).status_code == 422
            assert (await client.get(original + "/position")).json()["open_quantity"] == 6

            # The replacement closes A on the actual sale day, independent of B.
            corrected = await post(
                client,
                original + f"/executions/{sale['execution']['id']}/corrections",
                facts | {"side": "SELL", "quantity": 10},
            )
            assert corrected["position"]["closed_on"] == facts["executed_on"]
            assert Decimal(corrected["position"]["realized_gross_pnl"]) == 5
            assert (await client.get(observation)).status_code == 404
            assert (await post(client, observation))["trade_id"] == source
            assert (await client.post(observation)).status_code == 409
            assert (
                await client.post(f"/api/v1/post-trade/trades/{target}/observation")
            ).status_code == 422
            for trade_id, plan in ((source, a), (target, b)):
                trade = (await client.get(f"{BASE}/trades/{trade_id}")).json()
                assert trade["trade_plan_version_id"] == plan["latest_version"]["id"]
                assert trade["product_id"] == plan["plan"]["warrant_id"]
            position = (await client.get(f"{BASE}/trades/{target}/position")).json()
            assert position["open_quantity"] == 7
            assert Decimal(position["cost_basis"]) == 21
            rows = (await _state(manager.engine))["execution_records"]
            assert len(rows) == 4  # opening BUY, original SELL, separate BUY, replacement SELL

    asyncio.run(exercise())


def test_two_bound_warrants_capture_actual_price_currency_provenance_and_replay(database):
    _migrate(database, "head")

    async def exercise():
        async with _client(database) as (client, manager):
            product_template = await _product_payload(client)
            venues = (await client.get("/api/v1/market-reference-data/trading-venues")).json()
            venue_id = next(item["id"] for item in venues["items"] if item["mic"] == "XETR")
            products, plans, payloads, captures = [], [], [], []
            for name, isin, currency, price in (
                ("A", "DE000SYN0013", "EUR", "2.35"),
                ("B", "DE000SYN0021", "CHF", "3.45"),
            ):
                product = await post(
                    client,
                    "/api/v1/warrants",
                    product_template
                    | {
                        "display_name": f"Synthetic {name}",
                        "isin": isin,
                        "initial_listing": {
                            "trading_venue_id": venue_id,
                            "quotation_currency_code": "EUR",
                        },
                    },
                )
                plan = await make_plan(client, product)
                products.append(product)
                plans.append(plan)
                payloads.append(plan_payload(plan, product, currency=currency, price=price))

                # Persist the real quote result format, with a deliberately different
                # market price (7.77), plan (100.11) and execution (2.35 / 3.45).
                listing = (await client.get(f"/api/v1/warrants/{product['id']}/listings")).json()[0]
                at = datetime.now(UTC)
                market_quote = MarketDataResult(
                    data=WarrantQuoteSnapshot(
                        warrant_listing_id=UUID(listing["id"]),
                        bid=Decimal("7.77"),
                        ask=Decimal("7.80"),
                        currency="EUR",
                        provider_symbol=isin,
                        provider_exchange_code="XETR",
                        observed_at=at,
                        isin=isin,
                        venue_mic="XETR",
                    ),
                    provider=MarketDataProvider.FRANKFURT_QUOTES,
                    capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
                    correlation_id=uuid4(),
                    retrieved_at=at,
                    cache_status=CacheStatus.BYPASS,
                    quality_status=QualityStatus.VALID,
                    warnings=(),
                    retry_count=0,
                    provider_call_cost=0,
                )
                async with manager.session_context() as session:
                    session.add(
                        WarrantQuoteObservationModel(
                            workspace_id=UUID(WORKSPACE),
                            warrant_listing_id=UUID(listing["id"]),
                            provider=market_quote.provider.value,
                            identity_key="a" * 64,
                            payload=QUOTE_RESULT.dump_python(market_quote, mode="json"),
                        )
                    )
                    await session.commit()

            # The server rejects a different warrant even on the same underlying.
            wrong = await client.post(
                BASE + "/purchases/from-plan",
                json=payloads[0] | {"product_id": products[1]["id"], "request_id": str(uuid4())},
            )
            assert wrong.status_code == 409, wrong.text
            assert wrong.json()["code"] == "TRADE_PLAN_PRODUCT_MISMATCH"
            wrong_version = await client.post(
                BASE + "/purchases/from-plan",
                json=payloads[0]
                | {
                    "trade_plan_version_id": plans[1]["latest_version"]["id"],
                    "request_id": str(uuid4()),
                },
            )
            assert wrong_version.status_code == 404, wrong_version.text
            before_capture = await _state(manager.engine)
            assert before_capture["trades"] == before_capture["execution_records"] == []
            for plan, product, body in zip(plans, products, payloads, strict=True):
                replies = await asyncio.gather(
                    *[client.post(BASE + "/purchases/from-plan", json=body) for _ in range(3)]
                )
                assert [reply.status_code for reply in replies] == [201, 201, 201], [
                    r.text for r in replies
                ]
                captured = replies[0].json()
                assert {r.json()["execution"]["id"] for r in replies} == {
                    captured["execution"]["id"]
                }
                trade, execution, position = (
                    captured["trade"],
                    captured["execution"],
                    captured["position"],
                )
                assert trade["origin"] == "WORKSPACE_PLAN"
                assert trade["trade_plan_id"] == plan["plan"]["id"]
                assert trade["trade_plan_version_id"] == plan["latest_version"]["id"]
                assert trade["product_selection_id"] is trade["product_evaluation_id"] is None
                assert trade["product_id"] == execution["product_id"] == product["id"]
                assert Decimal(execution["price_per_unit"]) == Decimal(body["price_per_unit"])
                assert Decimal(position["cost_basis"]) == Decimal(body["price_per_unit"]) * 10
                assert execution["executed_on"] == body["executed_on"]
                assert (
                    execution["currency_resolution"]["currency_code"]
                    == body["currency_confirmation"]["currency_code"]
                )
                assert execution["currency_resolution"]["source"] == "USER_CONFIRMED"
                captures.append(captured)

            before_reads = await _state(manager.engine)
            assert (
                before_reads["product_selection_runs"] == before_reads["product_selections"] == []
            )
            assert len(before_reads["trades"]) == len(before_reads["execution_records"]) == 2
            assert {row["price_per_unit"] for row in before_reads["execution_records"]} == {
                Decimal("2.35"),
                Decimal("3.45"),
            }
            assert all(
                row["entry_price"] == Decimal("100.11")
                for row in before_reads["trade_plan_versions"]
            )
            assert all(
                QUOTE_RESULT.validate_python(row["payload"]).data.bid == Decimal("7.77")
                for row in before_reads["warrant_quote_observations"]
            )
            overview = (await client.get(PLANS)).json()
            for plan, captured in zip(plans, captures, strict=True):
                row = next(item for item in overview if item["id"] == plan["plan"]["id"])
                assert row["execution"]["status"] == "OPEN"
                assert row["execution"]["trades"][0]["opening_plan_timing"] == "BEFORE_APPROVAL"
                assert row["execution"]["trades"][0]["trade_id"] == captured["trade"]["id"]
                source = await client.get(BASE + f"/trades/{captured['trade']['id']}/sources/plan")
                assert source.status_code == 200, source.text
                assert source.json()["data"]["version"]["id"] == plan["latest_version"]["id"]
                assert (
                    source.json()["data"]["plan"]["warrant_id"] == captured["trade"]["product_id"]
                )
            async with manager.session_context() as session:
                resolutions = await SqlAlchemyMonitoringSubjectReader(
                    session, for_rule_evaluation=True
                ).list_resolutions()
            assert len(resolutions) == 2
            for result in resolutions:
                assert len(result.subject.rules) == 2
                assert {r.binding_issue for r in result.subject.rules} == {
                    "PLAN_PURCHASE_BEFORE_APPROVAL"
                }
            assert await _state(manager.engine) == before_reads

            trade_id = captures[0]["trade"]["id"]
            follow = {
                key: value
                for key, value in purchase(products[0]["id"], day="2026-08-18", quantity=2).items()
                if key != "product_id"
            }
            additional = await post(client, BASE + f"/trades/{trade_id}/purchases", follow)
            assert additional["execution"]["currency_resolution"]["source"] == "PRIOR_BUYS"
            assert additional["execution"]["currency_confirmation"] is None
            sell = await post(
                client,
                BASE + f"/trades/{trade_id}/sales",
                follow | {"request_id": str(uuid4()), "executed_on": "2026-08-19"},
            )
            assert sell["execution"]["currency_resolution"]["currency_code"] == "EUR"
            assert sell["execution"]["currency_confirmation"] is None
            correction = {
                k: v
                for k, v in payloads[0].items()
                if k in {"quantity", "executed_on", "execution_timezone"}
            }
            corrected = await post(
                client,
                BASE
                + f"/trades/{trade_id}/executions/{captures[0]['execution']['id']}/corrections",
                correction | {"price_per_unit": "2.40", "side": "BUY"},
            )
            assert corrected["execution"]["currency_resolution"]["source"] == "REPLACED_EXECUTION"
            assert corrected["execution"]["currency_resolution"]["currency_code"] == "EUR"
            after = await _state(manager.engine)
            assert len(after["execution_currency_confirmations"]) == 2
            first = next(
                row
                for row in after["execution_records"]
                if str(row["id"]) == captures[0]["execution"]["id"]
            )
            assert first["price_per_unit"] == Decimal("2.35")

            return tuple(plan["latest_version"]["id"] for plan in plans)

    versions = asyncio.run(exercise())
    with pytest.raises(AssertionError, match="recorded TradePlan price bindings exist"):
        _migrate(database, PUBLISHED_REVISION, action="downgrade")
    asyncio.run(remove_synthetic_plan_price_bindings(database, *versions))
    with pytest.raises(AssertionError, match="bound-plan purchase provenance exists"):
        _migrate(database, PUBLISHED_REVISION, action="downgrade")


def test_published_onboarding_upgrade_preserves_drafts_receipts_bookings_and_legacy_plan(database):
    _migrate(database, PUBLISHED_REVISION)

    async def seed():
        async with _client(database) as (client, manager):
            issuer_id, _, _ = await onboarding_references(client)
            sources = SyntheticCollector(onboarding_evidence(issuer_id))
            async with manager.session_context() as session:
                service = WarrantOnboardingService(session, sources)
                proposal = await service.prepare(UUID(WORKSPACE), isin=ONBOARDING_ISIN)
                pending = await service.prepare(UUID(WORKSPACE), isin=ONBOARDING_ISIN)
                confirmed = await service.confirm(
                    UUID(WORKSPACE),
                    proposal.proposal_id,
                    expected_fingerprint=proposal.fingerprint,
                )
                assert confirmed.outcome == "CONFIRMED" and confirmed.product_id is not None
            response = await client.get(f"/api/v1/warrants/{confirmed.product_id}")
            assert response.status_code == 200, response.text
            product = response.json()
            # Preserve a separate legacy holding; the confirmed onboarding product
            # must remain free for its later first purchase under the existing guard.
            legacy_product = await post(client, "/api/v1/warrants", await _product_payload(client))
            old = await post(client, BASE + "/purchases/external", purchase(legacy_product["id"]))
            assert old["trade"]["product_id"] == legacy_product["id"] != product["id"]
            plan_id, version_id = uuid4(), uuid4()
            params = {
                "plan": plan_id,
                "version": version_id,
                "workspace": WORKSPACE,
                "underlying": legacy_product["underlying_id"],
                "now": datetime.now(UTC),
                "actor": str(uuid4()),
            }
            # At the published revision, neither price-axis column exists yet.
            # Seed the old, approved unbound plan as it was actually stored.
            await sql(
                database,
                """
                INSERT INTO trade_plans (id, workspace_id, underlying_id, origin_type,
                                         created_at, created_by)
                VALUES (:plan, :workspace, :underlying, 'MANUAL', :now, :actor)
                """,
                params,
            )
            await sql(
                database,
                """
                INSERT INTO trade_plan_versions
                    (id, trade_plan_id, version, direction, thesis, entry_type, entry_currency,
                     entry_price, stop_price, risk_thesis, status, created_at, created_by)
                VALUES (:version, :plan, 1, 'LONG', 'Synthetic legacy plan', 'PRICE',
                        'EUR', 100.11, 99.11, 'Synthetic risk', 'APPROVED', :now, :actor)
                """,
                params,
            )
            await sql(
                database,
                """
                INSERT INTO trade_plan_targets (id, trade_plan_version_id, sequence, price)
                VALUES (:id, :version, 1, 101.11)
                """,
                {**params, "id": uuid4()},
            )
            await sql(
                database,
                """
                INSERT INTO trade_plan_approvals
                    (id, trade_plan_id, trade_plan_version_id, version, actor, approved_at)
                VALUES (:id, :plan, :version, 1, :actor, :now)
                """,
                {**params, "id": uuid4()},
            )
            plan = {
                "plan": {"id": str(plan_id)},
                "latest_version": {"id": str(version_id)},
            }
            return (
                await _state(manager.engine),
                plan,
                product,
                old,
                proposal,
                pending,
                legacy_product,
            )

    before, plan, product, old, proposal, pending, legacy_product = asyncio.run(seed())
    rows = before["warrant_onboarding_proposals"]
    assert len(rows) == 2
    assert sum(row["confirmed_at"] is not None for row in rows) == 1
    assert {row["product_id"] for row in rows} == {None, UUID(product["id"])}
    expected_state = {key: value for key, value in before.items() if key != "alembic_version"}
    # The new reference-price lane must start empty, preserving all prior rows.
    expected_state["sparcero_poll_slots"] = []
    expected_state["sparcero_trade_observations"] = []
    expected_state["alert_reactions"] = []
    expected_state["daily_telegram_status"] = []
    expected_state["trade_plan_versions"] = [
        dict(row, stop_price_binding=None) for row in before["trade_plan_versions"]
    ]
    expected_state["trade_plan_targets"] = [
        dict(row, price_binding=None) for row in before["trade_plan_targets"]
    ]
    _migrate(database, "head")

    async def verify():
        async with _client(database) as (client, manager):
            after = await _state(manager.engine)
            assert {k: v for k, v in after.items() if k != "alembic_version"} == expected_state
            blocked = await client.post(
                BASE + "/purchases/from-plan", json=plan_payload(plan, legacy_product)
            )
            assert blocked.status_code == 409, blocked.text
            assert blocked.json()["code"] == "TRADE_PLAN_WARRANT_UNRESOLVED"
            assert await _state(manager.engine) == after
            assert (
                await client.get(BASE + f"/trades/{old['trade']['id']}/timeline")
            ).status_code == 200
            sources = Mock(collect=AsyncMock(side_effect=AssertionError("Unexpected acquisition")))
            async with manager.session_context() as session:
                service = WarrantOnboardingService(session, sources)
                assert await service.get(UUID(WORKSPACE), pending.proposal_id) == pending
                replay = await service.confirm(
                    UUID(WORKSPACE),
                    proposal.proposal_id,
                    expected_fingerprint=proposal.fingerprint,
                )
                assert replay.replayed and str(replay.product_id) == product["id"]
            sources.collect.assert_not_awaited()
            assert await _state(manager.engine) == after

    asyncio.run(verify())
    _migrate(database, PUBLISHED_REVISION, action="downgrade")
    _migrate(database, "head")

    async def verify_round_trip_and_onboarding_handoff():
        async with _client(database) as (client, manager):
            after = await _state(manager.engine)
            assert {k: v for k, v in after.items() if k != "alembic_version"} == expected_state
            # Reuse the confirmed product ID, without another ISIN or product form.
            bound_plan = await make_plan(client, product)
            captured = await post(
                client,
                BASE + "/purchases/from-plan",
                plan_payload(bound_plan, product, currency="USD", price="2.35"),
            )
            assert captured["trade"]["origin"] == "WORKSPACE_PLAN"
            assert captured["trade"]["product_id"] == product["id"]
            assert captured["trade"]["trade_plan_id"] == bound_plan["plan"]["id"]
            assert Decimal(captured["execution"]["price_per_unit"]) == Decimal("2.35")
            assert captured["execution"]["currency_resolution"]["currency_code"] == "USD"
            assert captured["execution"]["currency_resolution"]["source"] == "USER_CONFIRMED"
            listings = (await client.get(f"/api/v1/warrants/{product['id']}/listings")).json()
            assert len(listings) == 1 and listings[0]["quotation_currency_code"] == "EUR"

    asyncio.run(verify_round_trip_and_onboarding_handoff())


def test_late_exact_purchase_keeps_its_version_and_rechecks_a_corrected_time(database):
    _migrate(database, "head")

    async def exercise():
        async with _client(database) as (client, manager):

            async def monitor():
                async with manager.session_context() as session:
                    (row,) = await SqlAlchemyMonitoringSubjectReader(
                        session, for_rule_evaluation=True
                    ).list_resolutions()
                    return row.subject.rules

            product = await post(client, "/api/v1/warrants", await _product_payload(client))
            before = datetime.now(UTC)
            plan = await make_plan(client, product)
            plan_id = plan["plan"]["id"]
            original = plan["latest_version"]["id"]
            path = f"{PLANS}/{plan_id}/versions"
            execution = datetime.now(UTC)
            amendment = await post(
                client,
                f"{path}/{original}/amendments",
                {**content("Revision", 12, product["underlying_id"]), "change_reason": "Update"},
            )
            for action in ("submit-review", "approve"):
                await post(client, f"{path}/{amendment['id']}/{action}")

            body = plan_payload(plan, product)
            del body["executed_on"], body["execution_timezone"]
            body["executed_at"] = execution.isoformat()
            capture = await post(client, BASE + "/purchases/from-plan", body)
            trade = capture["trade"]["id"]
            initial = capture["execution"]["id"]
            assert capture["trade"]["trade_plan_version_id"] == original
            assert (await client.get(PLANS)).json()[0]["execution"]["trades"][0][
                "opening_plan_timing"
            ] == "VALID_AT_EXECUTION"

            async def review():
                response = await client.get(f"/api/v1/post-trade/trades/{trade}/review-context")
                assert response.status_code == 200, response.text
                return response.json()

            assert (await review())["planning"]["purchase_timings"] == {
                initial: "VALID_AT_EXECUTION"
            }
            active = await monitor()
            assert len(active) == 2
            assert {r.plan_purchase_timing for r in active} == {"VALID_AT_EXECUTION"}
            corrected = await post(
                client,
                f"{BASE}/trades/{trade}/executions/{initial}/corrections",
                {
                    "side": "BUY",
                    "quantity": 10,
                    "price_per_unit": body["price_per_unit"],
                    "executed_at": before.isoformat(),
                },
            )
            view = await review()
            assert view["planning"]["bound_version_id"] == original
            assert view["planning"]["purchase_timings"] == {
                corrected["execution"]["id"]: "BEFORE_APPROVAL"
            }
            assert not view["levels"]
            assert len(view["executions"]) == 2
            blocked = await monitor()
            assert {r.binding_issue for r in blocked} == {"PLAN_PURCHASE_BEFORE_APPROVAL"}
            assert [(r.rule_key, r.threshold, r.price_binding) for r in blocked] == [
                (r.rule_key, r.threshold, r.price_binding) for r in active
            ]
            assert (await client.get(PLANS)).json()[0]["execution"]["trades"][0][
                "opening_plan_timing"
            ] == "BEFORE_APPROVAL"
            await post(
                client,
                BASE + f"/trades/{trade}/sales",
                {
                    "quantity": 10,
                    "price_per_unit": "2.50",
                    "executed_at": datetime.now(UTC).isoformat(),
                },
            )
            failed = await client.post(
                BASE + "/purchases/from-plan",
                json=body
                | {"request_id": str(uuid4()), "executed_at": datetime.now(UTC).isoformat()},
            )
            assert failed.status_code == 409
            assert failed.json()["code"] == "TRADE_PLAN_PURCHASE_NOT_APPROVED"
            external = await post(client, BASE + "/purchases/external", purchase(product["id"]))
            assert external["trade"]["trade_plan_id"] is None
            assert external["trade"]["trade_plan_version_id"] is None
            assert len((await client.get(PLANS)).json()[0]["execution"]["trades"]) == 1

    asyncio.run(exercise())
