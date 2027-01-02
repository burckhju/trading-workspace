"""Real scanner import, replay, provenance and explicitly confirmed FT-005 handoff."""

import asyncio
import json
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tests.integration.backend.test_usd_chf_currency_references import (
    _client,
    _migrate,
)
from tests.integration.backend.test_usd_chf_currency_references import (
    currency_database as disposable_database,
)

from app.features.model.service.application import ModelGovernanceService
from app.features.model.service.runtime_activation_service import (
    RuntimeActivationService,
)
from app.features.scanner.api import WORKSPACE_ID
from app.features.scanner.inputs import DEMO_SOURCE

PATH = "/api/v1/scanner"


@pytest.fixture
def database():
    yield from disposable_database.__wrapped__()


async def _activate(url, monkeypatch):
    # Bind executable model provenance to a historical cutoff in this disposable test database.
    now = datetime(2026, 11, 1, 0, tzinfo=UTC)
    monkeypatch.setattr(
        "app.features.model.service.runtime_activation_service.utc_now", lambda: now
    )
    engine = create_async_engine(url)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            owner = ModelGovernanceService(session)
            actor = uuid4()
            model, version = await owner.create_model(
                workspace_id=WORKSPACE_ID,
                model_key="TOP_DOWN_CANDIDATE",
                name="Test",
                purpose="historical integration fixture",
                actor=actor,
                initial_definition={
                    "schema": "TOP_DOWN_CANDIDATE/1.0",
                    "direction": "LONG",
                    "market_context_allowed": ["FAVORABLE", "CAUTIOUS"],
                },
            )
            await owner.approve_initial_version(
                workspace_id=WORKSPACE_ID,
                model_id=model.id,
                version_id=version.id,
                actor=actor,
                correlation_id=None,
            )
            runtime = RuntimeActivationService(session)
            await runtime.activate(
                workspace_id=WORKSPACE_ID,
                model_id=model.id,
                model_version_id=version.id,
                actor=actor,
                correlation_id=None,
            )
            assert (
                await runtime.resolve_by_key(
                    workspace_id=WORKSPACE_ID,
                    model_key=model.model_key,
                    as_of=datetime(2026, 10, 31, tzinfo=UTC),
                )
                is None
            )
    finally:
        await engine.dispose()


def test_snapshot_run_and_confirmed_handoff_are_atomic_and_repeatable(database, monkeypatch):
    _migrate(database, "head")

    async def exercise():
        await _activate(database, monkeypatch)
        async with _client(database) as client:
            source = (await client.get(PATH + "/template")).json()
            # Reads leave sources, runs and FT-005 candidates untouched.
            assert (await client.get(PATH + "/imports")).json() == []
            assert (await client.get(PATH + "/runs")).json() == []
            invalid = await client.post(PATH + "/imports", json={**source, "data_kind": "MARKET"})
            assert invalid.status_code == 422 and invalid.json()["details"]
            a = await client.post(PATH + "/imports", json=source)
            assert a.status_code == 201, a.text
            run = await client.post(PATH + "/runs", json={"dataset_id": a.json()["id"]})
            assert run.status_code == 201, run.text
            assert (
                await client.get(PATH + f"/runs/{run.json()['id']}/stocks/DEMO-A/matches")
            ).status_code == 409

            # Separate controlled market-feed fixture for the explicit handoff test.
            raw = json.loads(
                json.dumps(source, ensure_ascii=False)
                .replace(DEMO_SOURCE, "Testlieferant")
                .replace("DEMO-A", "SCANTEST")
            )
            raw["data_kind"] = "MARKET"
            raw["members"][0].update(isin="US0378331005", mic="XNAS")
            imports = await asyncio.gather(
                *(client.post(PATH + "/imports", json=raw) for _ in range(2))
            )
            assert {r.status_code for r in imports} == {201}
            assert imports[0].json() == imports[1].json()
            ds_id = imports[0].json()["id"]
            assert (await client.get(PATH + "/imports/" + ds_id)).json()[
                "source"
            ] == "Testlieferant"
            runs = await asyncio.gather(
                *(client.post(PATH + "/runs", json={"dataset_id": ds_id}) for _ in range(2))
            )
            assert {r.status_code for r in runs} == {201}
            detail = runs[0].json()
            assert detail == runs[1].json() and detail["governance"]["status"] == "EXECUTABLE"
            study = detail["result"]["study"]
            assert study["denominator"] == detail["expected_member_count"]
            assert study["evaluated_count"] + len(study["not_evaluable"]) == detail["member_count"]
            assert "HISTORY_RIGHTS_UNCONFIRMED" in study["gaps"]
            assert "PARTIAL_UNIVERSE" in study["gaps"]
            prefix = PATH + f"/runs/{detail['id']}/stocks/SCANTEST"
            assert (await client.get(prefix + "/matches")).json() == {
                "choices": [],
                "candidate_id": None,
            }

            venues = (await client.get("/api/v1/market-reference-data/trading-venues")).json()[
                "items"
            ]
            venue = next((item for item in venues if item["mic"] == "XNAS"), None)
            if venue is None:
                result = await client.post(
                    "/api/v1/market-reference-data/trading-venues",
                    json={
                        "mic": "XNAS",
                        "name": "Nasdaq",
                        "country_code": "US",
                        "timezone": "America/New_York",
                    },
                )
                assert result.status_code == 201, result.text
                venue = result.json()
            underlying = await client.post(
                "/api/v1/underlyings",
                json={
                    "name": "Scanner integration test",
                    "isin": "US0378331005",
                    "type": "STOCK",
                    "primary_listing": {
                        "trading_venue_id": venue["id"],
                        "ticker": "SCANTEST",
                        "currency_code": "USD",
                    },
                },
            )
            assert underlying.status_code == 201, underlying.text
            matches = (await client.get(prefix + "/matches")).json()
            (match,) = matches["choices"]
            body = {
                "confirmed": True,
                "listing_id": match["listing_id"],
                "underlying_id": match["underlying_id"],
            }
            assert (
                await client.post(prefix + "/handoff", json={**body, "confirmed": False})
            ).status_code == 422
            assert (
                await client.post(prefix + "/handoff", json={**body, "listing_id": str(uuid4())})
            ).status_code == 409
            assert (await client.get("/api/v1/candidates")).json() == []
            other = await client.post(PATH + "/imports", json={**raw, "source": "Testlieferant B"})
            other_run = await client.post(PATH + "/runs", json={"dataset_id": other.json()["id"]})
            other_path = PATH + f"/runs/{other_run.json()['id']}/stocks/SCANTEST"
            confirmed = await asyncio.gather(
                *(
                    client.post(path + "/handoff", json=body)
                    for path in (prefix, other_path, prefix)
                )
            )
            assert {r.status_code for r in confirmed} == {200}, [r.text for r in confirmed]
            assert confirmed[0].json() == confirmed[1].json() == confirmed[2].json()
            (candidate,) = (await client.get("/api/v1/candidates")).json()
            assert candidate["id"] == confirmed[0].json()["candidate_id"]
            assert (await client.get(prefix + "/matches")).json()["candidate_id"] == candidate["id"]
            assert (await client.get(PATH + "/runs/" + detail["id"])).json() == detail
            assert len((await client.get(PATH + "/runs")).json()) == 3

    asyncio.run(exercise())


def test_gd50_run_persisted_separately_and_cannot_handoff(database):
    _migrate(database, "head")

    async def exercise():
        async with _client(database) as client:
            assert (await client.get(PATH + "/gd50/collection")).json() == {"state": "IDLE"}
            raw = (await client.get(PATH + "/template")).json()
            for series in raw["prices"]:
                for bar in series["closes"]:
                    bar["adjusted_close"] = bar["close"]
            ds = await client.post(PATH + "/imports", json=raw)
            assert ds.status_code == 201, ds.text
            body = {"dataset_id": ds.json()["id"], "method": "GD50"}
            first = await client.post(PATH + "/runs", json=body)
            second = await client.post(PATH + "/runs", json=body)
            assert first.status_code == second.status_code == 201
            assert first.json() == second.json()
            run = first.json()
            assert run["method_version"] == "gd50-1.0.0"
            assert run["governance"]["status"] == "OBSERVATION_ONLY"
            assert len(run["result"]["gd50"]["sectors"]) == 11
            periods = run["sector_comparison"]["periods"]
            assert [period["sessions"] for period in periods] == [5, 20, 60, 120]
            assert len(periods[1]["series"]) == 12
            assert periods[1]["dates"][-1] == run["as_of"]
            assert "sector_comparison" not in run["result"]
            assert run["result"]["stocks"] == []
            assert (await client.get(PATH + "/runs/" + run["id"])).json() == run
            assert (
                await client.get(PATH + "/runs/" + run["id"] + "/stocks/DEMO-A/matches")
            ).status_code == 409
            legacy = await client.post(PATH + "/runs", json={"dataset_id": ds.json()["id"]})
            assert legacy.status_code == 201 and legacy.json()["id"] != run["id"]
            assert "gd50" not in legacy.json()["result"]
            assert legacy.json()["sector_comparison"] is None

    asyncio.run(exercise())
