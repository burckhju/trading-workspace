"""Public REST entry points and migrated PostgreSQL, using synthetic warrants only."""

import asyncio

import pytest
from tests.integration.backend.test_trade_capture_safety import sql
from tests.integration.backend.test_usd_chf_currency_references import (
    _client,
    _migrate,
    _product_payload,
)
from tests.integration.backend.test_usd_chf_currency_references import (
    currency_database as base_database,
)

PLANS = "/api/v1/trade-plans"


@pytest.fixture
def database():
    yield from base_database.__wrapped__()


def content(thesis, entry_price, underlying_id):
    binding = {"basis": "UNDERLYING", "instrument_id": underlying_id, "currency": "EUR"}
    return {
        "thesis": thesis,
        "entry": {"type": "PRICE", "currency": "EUR", "price": str(entry_price)},
        "invalidation": {"stop_price": str(entry_price - 1), "price_binding": binding},
        "targets": [{"sequence": 1, "price": str(entry_price + 1), "price_binding": binding}],
        "risk_assumptions": {"thesis_risk": "Synthetic test risk"},
    }


def test_same_underlying_plans_keep_independent_warrant_ids_and_histories(database):
    _migrate(database, "head")

    async def exercise():
        async with _client(database) as client:
            product = await _product_payload(client)
            underlying_id = product["underlying_id"]
            plans = []
            for name, isin, entry in (("A", "DE000SYN0013", 9), ("B", "DE000SYN0021", 15)):
                warrant = await client.post(
                    "/api/v1/warrants", json={**product, "display_name": name, "isin": isin}
                )
                assert warrant.status_code == 201, warrant.text
                created = await client.post(
                    PLANS,
                    json={
                        "origin_type": "MANUAL",
                        "underlying_id": underlying_id,
                        "warrant_id": warrant.json()["id"],
                        **content(name, entry, underlying_id),
                    },
                )
                assert created.status_code == 201, created.text
                assert created.json()["plan"]["warrant_id"] == warrant.json()["id"]
                plans.append(created.json())

            a, b = plans
            aid, bid = a["plan"]["id"], b["plan"]["id"]
            overview = (await client.get(PLANS)).json()
            assert {(p["id"], p["warrant_name"], p["warrant_isin"]) for p in overview} == {
                (aid, "A", "DE000SYN0013"),
                (bid, "B", "DE000SYN0021"),
            }
            path = f"{PLANS}/{aid}/versions/{a['latest_version']['id']}"
            for action in ("submit-review", "approve"):
                result = await client.post(f"{path}/{action}")
                assert result.status_code == 200, result.text
            amendment = {**content("Revised A", 11, underlying_id), "change_reason": "Adjust entry"}
            mismatch = await client.post(
                f"{path}/amendments", json={**amendment, "warrant_id": b["plan"]["warrant_id"]}
            )
            assert mismatch.status_code == 422, mismatch.text
            amended = await client.post(f"{path}/amendments", json=amendment)
            assert amended.status_code == 201, amended.text
            assert amended.json()["previous_version_id"] == a["latest_version"]["id"]
            reloaded = (await client.get(f"{PLANS}/{aid}")).json()
            assert reloaded["plan"] == a["plan"]
            assert reloaded["latest_version"]["thesis"] == "Revised A"
            assert (await client.get(f"{PLANS}/{bid}")).json() == b

            venues = (await client.get("/api/v1/market-reference-data/trading-venues")).json()
            other = await client.post(
                "/api/v1/underlyings",
                json={
                    "name": "Other synthetic stock",
                    "primary_listing": {
                        "trading_venue_id": next(
                            v["id"] for v in venues["items"] if v["mic"] == "XETR"
                        ),
                        "ticker": "OTHER",
                        "currency_code": "EUR",
                    },
                },
            )
            assert other.status_code == 201, other.text
            conflicting = await client.post(
                PLANS,
                json={
                    "origin_type": "MANUAL",
                    "underlying_id": other.json()["id"],
                    "warrant_id": a["plan"]["warrant_id"],
                    **content("Invalid", 7, underlying_id),
                },
            )
            assert conflicting.status_code == 422, conflicting.text
            assert "warrant does not belong" in conflicting.json()["message"]
            assert len((await client.get(PLANS)).json()) == 2

            # Recreate an unresolved legacy record in this disposable database.
            await sql(
                database, "UPDATE trade_plans SET warrant_id = NULL WHERE id = :id", {"id": bid}
            )
            legacy = (await client.get(f"{PLANS}/{bid}")).json()
            assert legacy["plan"]["warrant_id"] is None
            assert legacy["latest_version"] == b["latest_version"]
            row = next(p for p in (await client.get(PLANS)).json() if p["id"] == bid)
            assert row["warrant_id"] is row["warrant_name"] is row["warrant_isin"] is None

    asyncio.run(exercise())
