"""Offline membership proposal. No writes to the fixed chart catalog or candidates."""

from collections.abc import Set
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class PersonalWatchlistRevision:
    workspace_id: UUID
    owner_id: UUID
    revision: int
    recorded_at: datetime
    listing_ids: tuple[UUID, ...]

    def validate_after(
        self, previous: "PersonalWatchlistRevision | None", workspace_listings: Set[UUID]
    ) -> None:
        """Use listings resolved in this workspace at the time of this revision."""
        if self.recorded_at.utcoffset() is None:
            raise ValueError("Zeitangabe ohne Zeitzone.")
        if self.revision != (previous.revision + 1 if previous else 1):
            raise ValueError("Falsche Folgeversion.")
        if previous:
            if (self.workspace_id, self.owner_id) != (previous.workspace_id, previous.owner_id):
                raise ValueError("Andere persönliche Liste.")
            if self.recorded_at <= previous.recorded_at:
                raise ValueError("Rückdatierte Revision.")
        if len(set(self.listing_ids)) != len(self.listing_ids):
            raise ValueError("Ein Listing darf nur einmal auf der Liste stehen.")
        # An unavailable or delisted holding can stay on the list until explicitly removed.
        additions = set(self.listing_ids).difference(previous.listing_ids if previous else ())
        if not additions.issubset(workspace_listings):
            raise ValueError("Unbekanntes Listing.")
