"""Regression coverage for queue ordering and a disappearing gettex setup request."""

import asyncio
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from tests.unit.backend.features.market_data.test_refresh import runtime

from app.features.market_data.service import refresh as module
from app.features.market_data.service.refresh import RefreshLane
from app.features.market_data.service.refresh_catalog import RefreshInstrument


def _scheduler(monkeypatch, warrants, *, vontobel=False):
    value = runtime(
        auto_configure=False,
        auto_configure_gettex=True,
        auto_configure_vontobel=vontobel,
    )
    value.container = SimpleNamespace(
        database=object(), gettex=object(), frankfurt=None, vontobel=object() if vontobel else None
    )
    catalog = AsyncMock(return_value=(warrants, []))
    pending = AsyncMock(return_value={item.id: item.isin for item in warrants})
    monkeypatch.setattr(module, "read_catalog", catalog)
    monkeypatch.setattr(module, "read_gettex_setup_requests", pending)
    return value, catalog, pending


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["missing", "changed", "removed", "cooldown", "available"])
async def test_gettex_first_quote_after_setup_acknowledgement_and_rescan(monkeypatch, case):
    first = RefreshInstrument(uuid4(), "New route", "DE000SYN0013", held=True)
    second = RefreshInstrument(uuid4(), "Slow discovery", "DE000SYN0021", held=True)
    value, catalog, pending = _scheduler(monkeypatch, [first, second])
    quote_started = asyncio.Event()
    release_quote = asyncio.Event()
    second_started = asyncio.Event()
    release_second = asyncio.Event()
    reads = []
    quote_key = f"WARRANT_QUOTES:{first.id}"
    setup_key = f"GETTEX_MAPPING:{first.id}:{first.isin}"

    async def discover(item, _scope):
        if item.id == first.id:
            await quote_started.wait()
            return {"status": "AVAILABLE", "reason": "GETTEX_DISCOVERY_VERIFIED"}
        second_started.set()
        await release_second.wait()
        return {"status": "BLOCKED", "reason": "GETTEX_DISCOVERY_NO_MATCH"}

    async def quote(item):
        success = {"status": "AVAILABLE", "reason": "QUOTE_OBSERVATIONS_AVAILABLE"}
        if item.id != first.id:
            return success
        reads.append(item.isin)
        if len(reads) > 1:
            return success
        quote_started.set()
        await release_quote.wait()
        if case == "available":
            return success
        result = {
            "status": "MISSING",
            "reason": "NO_USABLE_WARRANT_QUOTE",
            "attempted_route_count": 0,
            "source_attempts": [],
        }
        if case == "cooldown":
            result.update(
                retry_after_seconds=600,
                attempted_route_count=1,
                source_attempts=[
                    {
                        "source": "GETTEX_DELAYED",
                        "status": "ERROR",
                        "reason": "GETTEX_DELAYED_REQUEST_THROTTLED",
                    }
                ],
            )
        return result

    value._configure_gettex = discover
    value._warrant = quote
    try:
        await value.run_once(wait_for_completion=False)
        await asyncio.wait_for(second_started.wait(), timeout=2)
        assert value.jobs[setup_key]["status"] == "AVAILABLE"
        # Acknowledging the request drops only the setup job on the next scan.
        # The original quote read started before discovery and is still in flight.
        pending.return_value = {second.id: second.isin}
        if case == "changed":
            catalog.return_value = ([replace(first, isin="DE000SYN0039"), second], [])
        if case == "removed":
            catalog.return_value = ([second], [])
        await value.run_once(wait_for_completion=False)
        assert setup_key not in value.jobs
        assert reads == [first.isin]
        release_quote.set()
        await asyncio.wait_for(value._lane_tasks[RefreshLane.WARRANTS], timeout=2)
        release_second.set()
        await asyncio.wait_for(value._lane_tasks[RefreshLane.WARRANT_DISCOVERY], timeout=2)
        assert not value.status()["last_error"]
        if case == "missing":
            assert reads == [first.isin, first.isin]
            assert value.jobs[quote_key]["status"] == "AVAILABLE"
        else:
            assert reads == [first.isin]
        if case == "removed":
            assert quote_key not in value.jobs
        if case == "cooldown":
            assert value.jobs[quote_key]["retry_after_seconds"] == 600
        if case == "available":
            assert value.jobs[quote_key]["status"] == "AVAILABLE"
        before = list(reads)
        await value.run_once()
        assert reads == before
    finally:
        release_quote.set()
        release_second.set()
        await value.stop()


@pytest.mark.asyncio
async def test_held_vontobel_precedes_held_gettex_and_nonheld_discovery(monkeypatch):
    other = RefreshInstrument(uuid4(), "Catalog only", "DE000SYN0047", issuer="Vontobel")
    listed = RefreshInstrument(uuid4(), "Exchange", "DE000SYN0054", issuer="HSBC", held=True)
    direct = RefreshInstrument(uuid4(), "Issuer", "DE000SYN0062", issuer="Vontobel", held=True)
    value, _, _ = _scheduler(monkeypatch, [other, listed, direct], vontobel=True)
    order = []

    async def exchange(item, _scope):
        order.append(("gettex", item.id))
        return {"status": "BLOCKED", "reason": "GETTEX_DISCOVERY_NO_MATCH"}

    async def issuer(item):
        order.append(("vontobel", item.id))
        return {"status": "BLOCKED", "reason": "VONTOBEL_ACTIVE_LISTING_REQUIRED"}

    value._configure_gettex = exchange
    value._configure_vontobel = issuer
    value._warrant = AsyncMock(return_value={"status": "AVAILABLE"})
    await value.run_once()
    assert not value.status()["last_error"]
    assert order[0] == ("vontobel", direct.id)
    assert set(order[1:3]) == {("gettex", listed.id), ("gettex", direct.id)}
    assert order[3:] == [("vontobel", other.id), ("gettex", other.id)]
