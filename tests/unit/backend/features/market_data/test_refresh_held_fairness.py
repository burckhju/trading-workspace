"""A catalog tail must not hold an already-due open position until the next scan."""

import asyncio
from dataclasses import replace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from tests.unit.backend.features.market_data.test_refresh import runtime

from app.features.market_data.service import refresh as module
from app.features.market_data.service.refresh import RefreshLane
from app.features.market_data.service.refresh_catalog import RefreshInstrument

pytestmark = pytest.mark.asyncio


@pytest.mark.parametrize("issuer_lane", [False, True])
@pytest.mark.parametrize("catalog_seconds", [50, 301])
async def test_due_held_quotes_are_rechecked_between_catalog_jobs_without_starving_catalog(
    monkeypatch, issuer_lane, catalog_seconds
):
    value = runtime(auto_configure=False, auto_discover_issuer_routes=False)
    clock = [1000.0]
    value.timer = lambda: clock[0]
    held = RefreshInstrument(uuid4(), "Synthetic held", None, held=True)
    catalog = [RefreshInstrument(uuid4(), f"Synthetic catalog {i}", None) for i in range(3)]
    instruments = [held, *catalog]
    monkeypatch.setattr(module, "read_catalog", AsyncMock(return_value=(instruments, [])))
    if issuer_lane:
        value.container = replace(value.container, jpmorgan=object())
        ids = {item.id for item in instruments}
        monkeypatch.setattr(module, "read_issuer_route_groups", AsyncMock(return_value=(ids, ids)))
    lane = RefreshLane.ISSUER_QUOTES if issuer_lane else RefreshLane.WARRANTS
    calls = []
    active = 0

    async def quote(item, **_kwargs):
        nonlocal active
        active += 1
        assert active == 1
        calls.append((item.id, clock[0]))
        if not item.held:
            clock[0] += catalog_seconds
        await asyncio.sleep(0)
        active -= 1
        return {"reason": "QUOTE_OBSERVATIONS_AVAILABLE"}

    value._warrant = quote
    await value.run_once()

    assert [item_id for item_id, _ in calls if item_id != held.id] == [item.id for item in catalog]
    held_times = [at for item_id, at in calls if item_id == held.id]
    assert held_times == ([1000, 1301, 1602, 1903] if catalog_seconds == 301 else [1000])
    if catalog_seconds == 301:
        assert [item_id for item_id, _ in calls] == [
            held.id,
            catalog[0].id,
            held.id,
            catalog[1].id,
            held.id,
            catalog[2].id,
            held.id,
        ]
    assert value._current_jobs[lane] is None
    assert all(job["status"] == "AVAILABLE" for job in value.jobs.values())


async def test_active_catalog_scan_updates_held_membership_before_the_next_catalog_job(monkeypatch):
    value = runtime(auto_configure=False)
    clock = [1000.0]
    value.timer = lambda: clock[0]
    former_held = RefreshInstrument(uuid4(), "Synthetic former position", None, held=True)
    first = RefreshInstrument(uuid4(), "Synthetic catalog first", None)
    last = RefreshInstrument(uuid4(), "Synthetic catalog last", None)
    new_held = RefreshInstrument(uuid4(), "Synthetic new position", None, held=True)
    catalog = AsyncMock(return_value=([former_held, first, last], []))
    monkeypatch.setattr(module, "read_catalog", catalog)
    entered, release = asyncio.Event(), asyncio.Event()
    calls = []

    async def quote(item):
        calls.append(item.id)
        if item.id == first.id:
            entered.set()
            await release.wait()
        return {"reason": "QUOTE_OBSERVATIONS_AVAILABLE"}

    value._warrant = quote
    try:
        await value.run_once(wait_for_completion=False)
        await asyncio.wait_for(entered.wait(), timeout=1)
        catalog.return_value = ([replace(former_held, held=False), first, last, new_held], [])
        clock[0] += 301
        await value.run_once(wait_for_completion=False)
        assert calls == [former_held.id, first.id]
        release.set()
        await value._lane_tasks[RefreshLane.WARRANTS]
        assert calls == [former_held.id, first.id, new_held.id, last.id]
        assert value.jobs[f"WARRANT_QUOTES:{former_held.id}"]["held"] is False
        assert value.jobs[f"WARRANT_QUOTES:{new_held.id}"]["status"] == "AVAILABLE"
    finally:
        release.set()
        await value.stop()


async def test_provider_retry_deadline_still_prevents_held_recheck(monkeypatch):
    value = runtime(auto_configure=False)
    clock = [1000.0]
    value.timer = lambda: clock[0]
    held = RefreshInstrument(uuid4(), "Synthetic waiting position", None, held=True)
    catalog = [RefreshInstrument(uuid4(), f"Synthetic catalog {i}", None) for i in range(3)]
    monkeypatch.setattr(module, "read_catalog", AsyncMock(return_value=([held, *catalog], [])))
    key = f"WARRANT_QUOTES:{held.id}"
    value._due[key] = 4600
    calls = []

    async def quote(item):
        calls.append(item.id)
        clock[0] += 301
        return {"reason": "QUOTE_OBSERVATIONS_AVAILABLE"}

    value._warrant = quote
    await value.run_once()
    assert calls == [item.id for item in catalog]
    assert value._due[key] == 4600
