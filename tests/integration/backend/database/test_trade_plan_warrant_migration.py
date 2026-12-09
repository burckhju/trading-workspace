"""Upgrade a disposable PostgreSQL database containing pre-binding plans and purchases."""

import asyncio
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration.backend.learning.test_journal_write_postgres import (
    journal_database as guarded_database,
)
from tests.integration.backend.test_realized_gross_report_postgres import _state
from tests.integration.backend.test_trade_capture_safety import ACTOR, WORKSPACE
from tests.integration.backend.test_usd_chf_currency_references import (
    _client,
    _migrate,
    _product_payload,
)

PREVIOUS = "20261207_0063"
REVISION = "20261209_0064"


@pytest.fixture
def database():
    yield from guarded_database.__wrapped__()


async def _products(url):
    async with _client(url) as client:
        payload = await _product_payload(client)
        venues = (await client.get("/api/v1/market-reference-data/trading-venues")).json()
        venue = next(item["id"] for item in venues["items"] if item["mic"] == "XETR")
        products = []
        for label in ("A", "B"):
            response = await client.post(
                "/api/v1/warrants", json={**payload, "display_name": label}
            )
            assert response.status_code == 201, response.text
            warrant = response.json()["id"]
            listing = await client.post(
                f"/api/v1/warrants/{warrant}/listings",
                json={"trading_venue_id": venue, "quotation_currency_code": "EUR"},
            )
            assert listing.status_code == 201, listing.text
            terms = (await client.get(f"/api/v1/warrants/{warrant}/terms")).json()
            products.append(
                {"warrant": UUID(warrant), "terms": terms[0]["id"], "listing": listing.json()["id"]}
            )
        return payload["underlying_id"], products


async def _seed(url):
    underlying, (a, b) = await _products(url)
    engine = create_async_engine(url)
    expected = {}
    try:
        async with engine.begin() as conn:

            async def insert(table, fields, values, **params):
                await conn.execute(
                    text(f"INSERT INTO {table} ({fields}) VALUES ({values})"),
                    {"workspace": WORKSPACE, "actor": ACTOR, "underlying": underlying, **params},
                )

            async def plan(warrant=None, *, versions=1):
                pid = uuid4()
                await insert(
                    "trade_plans",
                    "id, workspace_id, underlying_id, origin_type, created_at, created_by",
                    ":id, :workspace, :underlying, 'MANUAL', now(), 'synthetic'",
                    id=pid,
                )
                version_ids = []
                for number in range(1, versions + 1):
                    vid = uuid4()
                    await insert(
                        "trade_plan_versions",
                        "id, trade_plan_id, version, direction, thesis, "
                        "entry_type, entry_currency, entry_price, risk_thesis, status, "
                        "created_at, created_by",
                        ":id, :pid, :version, 'LONG', 'synthetic', 'PRICE', 'EUR', 100, 'risk', "
                        "'APPROVED', now(), 'synthetic'",
                        id=vid,
                        pid=pid,
                        version=number,
                    )
                    version_ids.append(vid)
                expected[pid] = warrant
                return pid, version_ids

            async def evaluation(pid, vid, product, *, chosen=True, purchase=None, execution=None):
                run, evaluation_id, selection, trade = (uuid4() for _ in range(4))
                await insert(
                    "product_selection_runs",
                    "id, workspace_id, trade_plan_id, trade_plan_version_id, "
                    "trade_plan_version_status, underlying_id, evaluated_at, universe_model_id, "
                    "universe_model_version, eligibility_model_id, eligibility_model_version, "
                    "evaluation_model_id, evaluation_model_version, created_at, created_by",
                    ":id,:workspace,:pid,:vid,'APPROVED',:underlying,now(),'universe','1',"
                    "'eligibility','1','evaluation','1',now(),:actor",
                    id=run,
                    pid=pid,
                    vid=vid,
                )
                await insert(
                    "product_evaluations",
                    "id, run_id, warrant_id, warrant_terms_version_id, "
                    "warrant_listing_id, evaluated_at, eligibility_model_id, "
                    "eligibility_model_version, "
                    "evaluation_model_id, evaluation_model_version, eligibility_status",
                    ":id,:run,:warrant,:terms,:listing,now(),'eligibility','1',"
                    "'evaluation','1','ELIGIBLE'",
                    id=evaluation_id,
                    run=run,
                    **product,
                )
                if chosen:
                    await insert(
                        "product_selections",
                        "id, run_id, product_evaluation_id, selected_at, selected_by",
                        ":id,:run,:ev,now(),:actor",
                        id=selection,
                        run=run,
                        ev=evaluation_id,
                    )
                if purchase:
                    await insert(
                        "trades",
                        "id, workspace_id, product_id, origin, created_at, created_by, "
                        "trade_plan_id, trade_plan_version_id, product_selection_id, "
                        "product_evaluation_id",
                        ":id,:workspace,:warrant,'WORKSPACE_SELECTION',now(),:actor,:pid,:vid,:s,:ev",
                        id=trade,
                        warrant=purchase,
                        pid=pid,
                        vid=vid,
                        s=selection,
                        ev=evaluation_id,
                    )
                    await insert(
                        "execution_records",
                        "id, trade_id, product_id, side, quantity, price_per_unit, "
                        "executed_at, recorded_at, recorded_by",
                        ":id,:trade,:warrant,'BUY',1,5,now(),now(),:actor",
                        id=uuid4(),
                        trade=trade,
                        warrant=execution or purchase,
                    )

            selected, (v1, v2) = await plan(a["warrant"], versions=2)
            await evaluation(selected, v1, a)
            await evaluation(selected, v2, a)
            bought, (v,) = await plan(b["warrant"])
            await evaluation(bought, v, b, purchase=b["warrant"])
            ambiguous, (v1, v2) = await plan(versions=2)
            await evaluation(ambiguous, v1, a)
            await evaluation(ambiguous, v2, b)
            unselected, (v,) = await plan()
            await evaluation(unselected, v, a, chosen=False)
            await plan()  # No run at all.
            contrary_trade, (v,) = await plan()
            await evaluation(contrary_trade, v, a, purchase=b["warrant"])
            contrary_execution, (v,) = await plan()
            await evaluation(
                contrary_execution, v, a, purchase=a["warrant"], execution=b["warrant"]
            )
            first, (v1,) = await plan()
            second, (v2,) = await plan()
            await evaluation(first, v1, a)
            await evaluation(second, v2, a)
            await evaluation(first, v2, a)  # Contradictory plan/version pointers disqualify both.
        return expected, await _state(engine)
    finally:
        await engine.dispose()


def test_upgrade_only_binds_unanimous_explicit_evidence_and_preserves_history(database):
    _migrate(database, PREVIOUS)
    expected, before = asyncio.run(_seed(database))
    _migrate(database, REVISION)

    async def verify():
        engine = create_async_engine(database)
        try:
            after = await _state(engine)
            bindings = {plan["id"]: plan.pop("warrant_id") for plan in after["trade_plans"]}
            assert bindings == expected
            for state in (before, after):
                state["trade_plans"].sort(key=lambda row: row["id"])
                del state["alembic_version"]
            assert after == before  # Includes every version, selection, purchase and execution.
        finally:
            await engine.dispose()

    asyncio.run(verify())
    with pytest.raises(AssertionError, match="Stored TradePlan warrant bindings exist"):
        _migrate(database, PREVIOUS, action="downgrade")
