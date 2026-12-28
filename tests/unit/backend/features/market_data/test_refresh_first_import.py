"""First EOD import after enabling held-stock discovery on a running scheduler."""

import asyncio
from dataclasses import replace
from unittest.mock import AsyncMock, call
from uuid import uuid4

import pytest
from tests.unit.backend.features.market_data.test_refresh import runtime

from app.features.market_data.service import refresh as module
from app.features.market_data.service.refresh import RefreshLane
from app.features.market_data.service.refresh_catalog import RefreshInstrument

BLOCKED = {"status": "BLOCKED", "reason": "VALIDATED_EODHD_MAPPING_REQUIRED"}
IMPORTED = {"status": "AVAILABLE", "reason": "COMPLETED_EOD_IMPORTED"}


def enable(marker):
    marker.write_bytes(b"held-stocks-v1\n")
    marker.chmod(0o644)


def daily_key(item):
    return f"UNDERLYING_EOD:{item.id}:{item.listing_id}"


@pytest.fixture
def scheduler(monkeypatch, tmp_path):
    marker = tmp_path / "held"
    value = runtime(held_eodhd_file=str(marker), underlyings_interval_seconds=3600)
    item = RefreshInstrument(uuid4(), "Synthetic", "XX000SYN0011", listing_id=uuid4(), held=True)
    catalog = AsyncMock(return_value=([], [item]))
    mapping = AsyncMock(
        return_value={
            "status": "AVAILABLE",
            "reason": "EODHD_MAPPING_ACTIVE",
            "mapping_id": str(uuid4()),
            "isin": item.isin,
        }
    )
    monkeypatch.setattr(module, "read_catalog", catalog)
    monkeypatch.setattr(module, "discover_underlying", mapping)
    value._underlying = AsyncMock(return_value=BLOCKED)
    return value, marker, item, catalog, mapping


@pytest.mark.asyncio
async def test_opt_in_mid_cycle_retries_only_the_newly_verified_listing(scheduler):
    value, marker, item, catalog, mapping = scheduler
    sibling = replace(item, listing_id=uuid4())
    catalog.return_value = ([], [item, sibling])
    started, release = asyncio.Event(), asyncio.Event()

    async def daily(stock):
        if stock == sibling:
            started.set()
            await release.wait()
        return BLOCKED

    async def discover(_container, _workspace, listing_id, **kwargs):
        if listing_id == sibling.listing_id:
            return {"status": "BLOCKED", "reason": "HELD_PRIMARY_STOCK_REQUIRED"}
        return mapping.return_value

    value._underlying.side_effect = daily
    mapping.side_effect = discover
    try:
        await value.run_once(wait_for_completion=False)
        await asyncio.wait_for(started.wait(), timeout=1)
        assert value._due[daily_key(item)] == 4600
        enable(marker)
        value.timer = lambda: 1030
        await value.run_once(wait_for_completion=False)
        mapping.assert_not_awaited()
        release.set()
        await value._lane_tasks[RefreshLane.UNDERLYINGS]
        sibling_due = value._due[daily_key(sibling)]
        value._underlying.side_effect = None
        value._underlying.return_value = IMPORTED
        value.timer = lambda: 1060
        await value.run_once()
        assert value.jobs[daily_key(item)]["reason"] == "COMPLETED_EOD_IMPORTED"
        assert value._due[daily_key(item)] == 4660
        assert value._due[daily_key(sibling)] == sibling_due
        await value.run_once()
        assert value._underlying.await_args_list == [call(item), call(sibling), call(item)]
        assert mapping.await_count == 2
        assert all(c.kwargs["held_only"] is value._held_stocks for c in mapping.await_args_list)
    finally:
        release.set()
        await value.stop()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "change",
    [
        "preserved",
        "disabled",
        "error",
        "missing_id",
        "cooldown",
        "imported",
        "unrelated_block",
        "previous_error",
    ],
)
async def test_keep_daily_deadline_without_a_resolved_mapping_block(scheduler, change):
    value, marker, item, _, mapping = scheduler
    if change == "preserved":
        mapping.return_value = {"status": "AVAILABLE", "reason": "EXISTING_MAPPING_PRESERVED"}
    if change == "disabled":
        mapping.return_value = {"status": "BLOCKED", "reason": "EODHD_DISABLED"}
    if change == "error":
        mapping.side_effect = RuntimeError("offline")
    if change == "missing_id":
        mapping.return_value.pop("mapping_id")
    if change == "cooldown":
        value._underlying.return_value = {**BLOCKED, "retry_after_seconds": 3600}
    if change == "imported":
        value._underlying.return_value = IMPORTED
    if change == "unrelated_block":
        value._underlying.return_value = {"status": "BLOCKED", "reason": "EODHD_DISABLED"}
    if change == "previous_error":
        value._underlying.side_effect = RuntimeError("offline")
    await value.run_once()
    before = value._due[daily_key(item)]
    enable(marker)
    value.timer = lambda: 1030
    await value.run_once()
    mapping.assert_awaited_once()
    value._underlying.assert_awaited_once_with(item)
    assert value._due[daily_key(item)] == before


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["different_isin", "closed", "removed"])
async def test_rescan_during_mapping_does_not_reopen_stale_catalog_work(scheduler, change):
    value, marker, item, catalog, mapping = scheduler
    await value.run_once()
    before = value._due[daily_key(item)]
    enable(marker)
    started, release = asyncio.Event(), asyncio.Event()

    async def delayed(*args, **kwargs):
        started.set()
        await release.wait()
        return mapping.return_value

    mapping.side_effect = delayed
    try:
        await value.run_once(wait_for_completion=False)
        await asyncio.wait_for(started.wait(), timeout=1)
        if change == "removed":
            catalog.return_value = ([], [])
        elif change == "closed":
            catalog.return_value = ([], [replace(item, held=False)])
        else:
            catalog.return_value = ([], [replace(item, isin="XX000SYN0029")])
        await value.run_once(wait_for_completion=False)
        release.set()
        await value._lane_tasks[RefreshLane.UNDERLYINGS]
        value._underlying.assert_awaited_once_with(item)
        if change == "removed":
            assert value.jobs == value._due == {}
        else:
            assert value._due[daily_key(item)] == before
    finally:
        release.set()
        await value.stop()
