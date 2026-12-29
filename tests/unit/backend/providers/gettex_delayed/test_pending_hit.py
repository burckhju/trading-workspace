"""A shared scan can hint at another discovery, but cannot prove a route."""

import gzip
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4

import httpx
import pytest
from tests.unit.backend.providers.gettex_delayed.test_gettex_delayed_adapter import _adapter

from app.providers.gettex_delayed import adapter as module
from app.providers.gettex_delayed.adapter import GettexDelayedWarrantQuoteAdapter

_TARGET = "DE000SYN0013"
_MAPPED = "DE000SYN0021"
_ROW = f"{_TARGET},10:10:00.000001,EUR,1.20,100,1.21,100"
_OTHER = _ROW.replace(_TARGET, _MAPPED)
_END = datetime(2026, 9, 16, 10, 15, tzinfo=UTC)
_CHECKED = _END - timedelta(minutes=15)
_NOW = _END + timedelta(minutes=5)


async def _loaded(
    workspace: UUID, mund: str | None = _ROW, munc: str | None = None
) -> GettexDelayedWarrantQuoteAdapter:
    files = {"MUND": mund, "MUNC": munc}

    def handler(request: httpx.Request) -> httpx.Response:
        rows = files["MUND" if ".mund." in request.url.path else "MUNC"]
        assert rows is not None
        return httpx.Response(200, content=gzip.compress(rows.encode()))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = _adapter(client=client)
        adapter.set_pending_targets(workspace, frozenset({_TARGET}))
        with patch.object(adapter, "_tracked_isins", AsyncMock(return_value={_MAPPED})):
            for mic, rows in files.items():
                if rows is not None:
                    entry, _ = await adapter._quotes_for(workspace, mic, _NOW)
                    adapter._cache[workspace, mic] = replace(entry, retrieved_at=_NOW)
    return adapter


@pytest.mark.asyncio
@pytest.mark.parametrize(("mund", "munc"), [(_ROW, None), (None, _ROW), (_ROW, _OTHER)])
async def test_new_shared_hit_is_local_and_scoped(mund: str | None, munc: str | None) -> None:
    workspace = uuid4()
    adapter = await _loaded(workspace, mund, munc)
    before = adapter._cache.copy()
    other = uuid4()
    adapter.set_pending_targets(other, frozenset({_TARGET}))
    # The HTTP client is closed and the database stub has no methods.
    for _ in range(2):
        assert adapter.has_pending_hit(workspace, _TARGET, checked_at=_CHECKED, as_of=_NOW)
    assert not adapter.has_pending_hit(other, _TARGET, checked_at=_CHECKED, as_of=_NOW)
    assert not adapter.has_pending_hit(workspace, _MAPPED, checked_at=_CHECKED, as_of=_NOW)
    assert not adapter.has_pending_hit(workspace, _TARGET.lower(), checked_at=_CHECKED, as_of=_NOW)
    adapter.set_pending_targets(workspace, frozenset())
    assert not adapter.has_pending_hit(workspace, _TARGET, checked_at=_CHECKED, as_of=_NOW)
    assert adapter._cache == before


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mund", "munc"),
    [
        (None, None),
        (_OTHER, None),
        (_ROW, _ROW),
        (_ROW, _ROW.replace("1.21", "0")),
        (_ROW, _ROW.replace(_TARGET, f'"{_TARGET}"')),
        (_ROW, "unrecognized publication"),
        (_ROW.replace("1.21", ""), None),
        (_ROW.replace("1.20", ""), None),
        (_ROW.replace("1.20", "0"), None),
        (_ROW.replace("1.20", "1.22"), None),
        (_ROW + "\n" + _ROW.replace("1.21", "1.23"), None),
        # A mapped recovery is not discovery evidence.
        (f"{_TARGET},10:01:00.000001,EUR,1.20,100,0,0\n{_ROW}", None),
    ],
)
async def test_missing_ambiguous_or_invalid_candidate_is_ignored(
    mund: str | None, munc: str | None
) -> None:
    workspace = uuid4()
    adapter = await _loaded(workspace, mund, munc)
    assert not adapter.has_pending_hit(workspace, _TARGET, checked_at=_CHECKED, as_of=_NOW)


@pytest.mark.asyncio
async def test_only_a_new_current_publication_can_be_a_hint() -> None:
    workspace = uuid4()
    adapter = await _loaded(workspace)
    assert adapter.has_pending_hit(workspace, _TARGET, checked_at=_CHECKED, as_of=_NOW)
    for checked, now in (
        (_END, _NOW),
        (_NOW, _NOW),
        (_CHECKED, _NOW - timedelta(microseconds=1)),
        (_CHECKED, _END + timedelta(minutes=15)),
        (_CHECKED.replace(tzinfo=None), _NOW),
        (_CHECKED, _NOW.replace(tzinfo=None)),
    ):
        assert not adapter.has_pending_hit(workspace, _TARGET, checked_at=checked, as_of=now)


@pytest.mark.asyncio
@pytest.mark.parametrize("setting", ["enabled", "private_use_confirmed"])
async def test_deactivation_overrides_a_cached_hit(setting: str) -> None:
    workspace = uuid4()
    adapter = await _loaded(workspace)
    adapter._settings = adapter._settings.model_copy(update={setting: False})
    assert not adapter.has_pending_hit(workspace, _TARGET, checked_at=_CHECKED, as_of=_NOW)


@pytest.mark.asyncio
@pytest.mark.parametrize("pause", ["provider", "failed", "missing"])
async def test_both_venue_deadlines_and_provider_pause_are_respected(
    monkeypatch: pytest.MonkeyPatch, pause: str
) -> None:
    workspace = uuid4()
    adapter = await _loaded(workspace)
    other = ("MUNC", adapter._candidate_file_names(_NOW, "MUNC")[0])
    if pause == "provider":
        adapter._rate_limited_until = 101.0
    elif pause == "failed":
        adapter._failed_until[other] = 101.0
    else:
        adapter._missing_until[other] = 101.0
    monkeypatch.setattr(module, "monotonic", lambda: 100.99)
    assert not adapter.has_pending_hit(workspace, _TARGET, checked_at=_CHECKED, as_of=_NOW)
    monkeypatch.setattr(module, "monotonic", lambda: 101.0)
    assert adapter.has_pending_hit(workspace, _TARGET, checked_at=_CHECKED, as_of=_NOW)
