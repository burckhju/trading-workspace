"""The proposed personal membership contract never consumes scanner results."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from app.features.market.domain.personal_watchlist import PersonalWatchlistRevision


def test_owner_can_add_reorder_and_remove_even_after_an_instrument_disappears():
    workspace, owner, a, b = [UUID(int=k) for k in range(1, 5)]
    at = datetime(2026, 12, 1, tzinfo=UTC)
    first = PersonalWatchlistRevision(workspace, owner, 1, at, (a, b))
    first.validate_after(None, {a, b})
    second = replace(first, revision=2, recorded_at=at + timedelta(days=1), listing_ids=(b, a))
    second.validate_after(first, {b})
    third = replace(second, revision=3, recorded_at=at + timedelta(days=2), listing_ids=(b,))
    third.validate_after(second, {b})
    assert (
        first.listing_ids == (a, b) and second.listing_ids == (b, a) and third.listing_ids == (b,)
    )
    for invalid in (
        replace(second, workspace_id=owner),
        replace(second, owner_id=workspace),
        replace(second, revision=3),
        replace(second, recorded_at=at),
        replace(second, listing_ids=(a, a)),
        replace(second, listing_ids=(workspace,)),
    ):
        with pytest.raises(ValueError):
            invalid.validate_after(first, {a, b})
