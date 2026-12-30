"""Additive published-calendar acquisition and passive reads for indicative scope."""

import base64
import hashlib
from dataclasses import asdict
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import httpx
from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market.persistence.models import TradingVenueModel
from app.features.market_data.domain.review_calendars import (
    NYSE_CALENDAR,
    VERIFICATION,
    ReviewDay,
    ReviewDayCalendarRead,
    calendar_days,
)
from app.features.market_data.persistence.review_calendars import ReviewCalendarModel
from app.features.product.persistence.models import WarrantListingModel
from app.features.product.persistence.price_scale_evidence import fingerprint

JSON_VALUE = TypeAdapter(dict[str, Any])
MAX_BYTES = 2_000_000


async def fetch_calendar_source(client: httpx.AsyncClient, url: str, digest: str) -> str:
    async with client.stream("GET", url, follow_redirects=False) as response:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError("REVIEW_CALENDAR_SOURCE_UNAVAILABLE")
        document = bytearray()
        async for chunk in response.aiter_bytes():
            document.extend(chunk)
            if len(document) > MAX_BYTES:
                raise ValueError("REVIEW_CALENDAR_SOURCE_TOO_LARGE")
    if hashlib.sha256(document).hexdigest() != digest:
        raise ValueError("REVIEW_CALENDAR_SOURCE_REVISION_CHANGED")
    return base64.b64encode(document).decode("ascii")


async def acquire_nyse_calendar(
    session: AsyncSession,
    client: httpx.AsyncClient,
    *,
    workspace_id: UUID,
    now: datetime,
) -> None:
    definition = NYSE_CALENDAR
    exists = await session.scalar(
        select(ReviewCalendarModel.id).where(
            ReviewCalendarModel.workspace_id == workspace_id,
            ReviewCalendarModel.source_version == definition.source_version,
        )
    )
    if exists is not None:
        return
    sources = []
    for url, digest in definition.sources:
        sources.append(
            {
                "url": url,
                "sha256": digest,
                "document_base64": await fetch_calendar_source(client, url, digest),
            }
        )
    payload = JSON_VALUE.dump_python(
        {
            "definition": asdict(definition),
            "days": [asdict(day) for day in calendar_days(definition)],
            "sources": sources,
            "verification": VERIFICATION,
        },
        mode="json",
    )
    await session.execute(
        insert(ReviewCalendarModel)
        .values(
            id=uuid4(),
            workspace_id=workspace_id,
            venue_mic=definition.binding.venue_mic,
            source_version=definition.source_version,
            recorded_at=now,
            payload=payload,
            fingerprint=fingerprint(payload),
        )
        .on_conflict_do_nothing(index_elements=["workspace_id", "source_version"])
    )


async def read_calendar(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    source_version: str,
    known_at: datetime,
) -> ReviewCalendarModel | None:
    with session.no_autoflush:
        row = await session.scalar(
            select(ReviewCalendarModel).where(
                ReviewCalendarModel.workspace_id == workspace_id,
                ReviewCalendarModel.source_version == source_version,
                ReviewCalendarModel.recorded_at <= known_at,
            )
        )
        if row is not None:
            if fingerprint(row.payload) != row.fingerprint:
                raise ValueError("REVIEW_CALENDAR_STORED_INTEGRITY_FAILURE")
            for source in row.payload["sources"]:
                raw = base64.b64decode(source["document_base64"], validate=True)
                if hashlib.sha256(raw).hexdigest() != source["sha256"]:
                    raise ValueError("REVIEW_CALENDAR_STORED_INTEGRITY_FAILURE")
        return row


XSTU_DAY_VERSION = "xstu-dates-2026-reviewed-20261118-v1"
XSTU_DAY_URL = "https://www.boerse-stuttgart.de/media/wabiiobs/2026-07-21_bk_handelskalender_2026_aktualisierung_20260721.pdf"
XSTU_DAY_SHA256 = "0426c32af27ae7c040f4ec15a50c5c483051ca97ee3215976982a5c3583ee717"
XSTU_2027_DAY_VERSION = "xstu-dates-2027-reviewed-20261228-v1"
XSTU_2027_DAY_URL = (
    "https://www.boerse-stuttgart.de/media/elxjmi3e/2026-12-08_bk_handelskalender_2027_de.pdf"
)
XSTU_2027_DAY_SHA256 = "2c56aef711281052b2cc61d7ef0d20f4cbd377b831191ebec4672df2eb27c453"
XSTU_IMPORT_VERIFICATION = "USER_SUPPLIED_ORIGINAL_NOT_INDEPENDENT_VERIFICATION"


def _xstu_spec(year: int) -> tuple[str, str, str]:
    if year == 2026:
        return XSTU_DAY_VERSION, XSTU_DAY_URL, XSTU_DAY_SHA256
    if year == 2027:
        return XSTU_2027_DAY_VERSION, XSTU_2027_DAY_URL, XSTU_2027_DAY_SHA256
    raise ValueError("REVIEW_CALENDAR_YEAR_UNSUPPORTED")


def _xstu_payload(source: str, year: int = 2026) -> dict[str, Any]:
    _, url, digest = _xstu_spec(year)
    return {
        "days": xstu_day_rows(year),
        "precision": "DAY_ONLY",
        "verification": VERIFICATION,
        "sources": [{"url": url, "sha256": digest, "document_base64": source}],
    }


def _validate_xstu_original(row: ReviewCalendarModel, year: int) -> None:
    version, url, digest = _xstu_spec(year)
    sources = row.payload.get("sources")
    if (
        row.venue_mic != "XSTU"
        or row.source_version != version
        or row.payload.get("precision") != "DAY_ONLY"
        or row.payload.get("verification") != VERIFICATION
        or row.payload.get("days") != xstu_day_rows(year)
        or not isinstance(sources, list)
        or len(sources) != 1
        or sources[0].get("url") != url
        or sources[0].get("sha256") != digest
    ):
        raise ValueError("REVIEW_CALENDAR_STORED_INTEGRITY_FAILURE")


async def _existing_xstu_original(
    session: AsyncSession, *, workspace_id: UUID, now: datetime, year: int = 2026
) -> ReviewCalendarModel | None:
    version, _, _ = _xstu_spec(year)
    row = await read_calendar(
        session, workspace_id=workspace_id, source_version=version, known_at=now
    )
    if row is not None:
        _validate_xstu_original(row, year)
        return row
    # A future-dated existing revision cannot be silently reused or replaced.
    if (
        await session.scalar(
            select(ReviewCalendarModel.id).where(
                ReviewCalendarModel.workspace_id == workspace_id,
                ReviewCalendarModel.source_version == version,
            )
        )
        is not None
    ):
        raise ValueError("REVIEW_CALENDAR_KNOWLEDGE_TIME_INVALID")
    return None


async def import_xstu_day_calendar_original(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    document: bytes,
    now: datetime,
    apply: bool = False,
) -> dict[str, Any]:
    """Preview/import one exact local original; caller owns the transaction.

    The source URL, digest, reviewed dates and coverage are fixed by this owner.
    Receipt is not an authenticated source fetch or publication time. Existing
    originals are reused unchanged, including their original acquisition basis.
    """
    if now.utcoffset() is None:
        raise ValueError("REVIEW_CALENDAR_KNOWLEDGE_TIME_INVALID")
    if not 0 < len(document) <= MAX_BYTES:
        raise ValueError("REVIEW_CALENDAR_SOURCE_SIZE_INVALID")
    digest = hashlib.sha256(document).hexdigest()
    year = 2027 if digest == XSTU_2027_DAY_SHA256 else 2026
    version, url, expected_digest = _xstu_spec(year)
    if digest != expected_digest:
        raise ValueError("REVIEW_CALENDAR_SOURCE_REVISION_CHANGED")
    row = await _existing_xstu_original(session, workspace_id=workspace_id, now=now, year=year)
    outcome = "ALREADY_AVAILABLE" if row is not None else "READY_TO_IMPORT"
    if apply and row is None:
        payload = _xstu_payload(base64.b64encode(document).decode("ascii"), year)
        payload["acquisition"] = {
            "method": "USER_SUPPLIED_ORIGINAL",
            "verification": XSTU_IMPORT_VERIFICATION,
            "time_basis": "FILE_RECEIVED_AT",
            "received_at": now.isoformat(),
        }
        inserted = await session.scalar(
            insert(ReviewCalendarModel)
            .values(
                id=uuid4(),
                workspace_id=workspace_id,
                venue_mic="XSTU",
                source_version=version,
                recorded_at=now,
                payload=payload,
                fingerprint=fingerprint(payload),
            )
            .on_conflict_do_nothing(index_elements=["workspace_id", "source_version"])
            .returning(ReviewCalendarModel.id)
        )
        row = await _existing_xstu_original(session, workspace_id=workspace_id, now=now, year=year)
        if row is None:
            raise ValueError("REVIEW_CALENDAR_IMPORT_NOT_RECORDED")
        outcome = "IMPORTED" if inserted is not None else "ALREADY_AVAILABLE"
    return {
        "mode": "APPLY" if apply else "PREVIEW",
        "outcome": outcome,
        "source_version": version,
        "source_reference": url,
        "document_sha256": expected_digest,
        "coverage_start": f"{year}-01-01",
        "coverage_end": f"{year}-12-31",
        "precision": "DAY_ONLY",
        "verification": VERIFICATION,
        "local_import_verification": XSTU_IMPORT_VERIFICATION,
        "stored_acquisition": (row.payload.get("acquisition") if row is not None else None),
        "provider_requests": False,
    }


async def acquire_xstu_day_calendar(
    session: AsyncSession,
    client: httpx.AsyncClient,
    *,
    workspace_id: UUID,
    now: datetime,
) -> None:
    if await _existing_xstu_original(session, workspace_id=workspace_id, now=now) is not None:
        return
    source = await fetch_calendar_source(client, XSTU_DAY_URL, XSTU_DAY_SHA256)
    payload = _xstu_payload(source)
    await session.execute(
        insert(ReviewCalendarModel)
        .values(
            id=uuid4(),
            workspace_id=workspace_id,
            venue_mic="XSTU",
            source_version=XSTU_DAY_VERSION,
            recorded_at=now,
            payload=payload,
            fingerprint=fingerprint(payload),
        )
        .on_conflict_do_nothing(index_elements=["workspace_id", "source_version"])
    )


async def read_review_deadline_calendar(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    warrant_id: UUID,
    listing_id: UUID,
    venue_mic: str,
    known_at: datetime,
    relevant_on: date | None = None,
) -> ReviewDayCalendarRead:
    # Keep historical 2026 projections identical. A 2027 deadline may span
    # both years, but only independently retained, exact originals qualify.
    year = 2027 if relevant_on is not None and relevant_on.year == 2027 else 2026
    rows: list[tuple[int, ReviewCalendarModel]] = []
    if venue_mic == "XSTU":
        for candidate in (2026, 2027) if year == 2027 else (2026,):
            version, _, _ = _xstu_spec(candidate)
            original = await read_calendar(
                session,
                workspace_id=workspace_id,
                source_version=version,
                known_at=known_at,
            )
            if original is not None:
                _validate_xstu_original(original, candidate)
                rows.append((candidate, original))
    row = next((original for y, original in rows if y == year), None)
    actual = await session.scalar(
        select(WarrantListingModel.id)
        .join(
            TradingVenueModel,
            TradingVenueModel.id == WarrantListingModel.trading_venue_id,
        )
        .where(
            WarrantListingModel.id == listing_id,
            WarrantListingModel.workspace_id == workspace_id,
            WarrantListingModel.warrant_id == warrant_id,
            TradingVenueModel.mic == venue_mic,
            TradingVenueModel.is_active.is_(True),
        )
    )
    reasons = (
        ("REVIEW_DAY_CALENDAR_BINDING_CHANGED",)
        if actual is None
        else ("REVIEW_DAY_CALENDAR_MISSING",) if row is None else ()
    )
    start, end = (date(rows[0][0], 1, 1), date(year, 12, 31)) if row else (None, None)
    days = (
        tuple(
            ReviewDay(date.fromisoformat(d["session_date"]), d["status"])
            for _, original in rows
            for d in original.payload["days"]
        )
        if row
        else ()
    )
    # Preserve the old single-source fingerprint, bind every source when a
    # cross-year range is used. The newest knowledge time covers all sources.
    calendar_fingerprint = (
        (row.fingerprint if row else None)
        if len(rows) <= 1 or row is None
        else fingerprint(
            [
                {
                    "year": y,
                    "revision_id": original.id,
                    "fingerprint": original.fingerprint,
                }
                for y, original in rows
            ]
        )
    )
    return ReviewDayCalendarRead(
        workspace_id,
        warrant_id,
        listing_id,
        venue_mic,
        "Europe/Berlin",
        known_at,
        max(original.recorded_at for _, original in rows) if row else None,
        row.id if row else None,
        fingerprint(
            {
                "calendar": calendar_fingerprint,
                "listing_id": listing_id,
                "reasons": reasons,
            }
        ),
        VERIFICATION,
        "UNSUITABLE" if actual is None else "MISSING" if row is None else "AVAILABLE",
        reasons,
        start,
        end,
        days,
        _xstu_spec(year)[1] if row else None,
        start,
        end,
    )


def xstu_day_rows(year: int = 2026) -> list[dict[str, str]]:
    if year == 2026:
        closed = {(1, 1), (4, 3), (4, 6), (5, 1), (12, 24), (12, 25), (12, 31)}
        unknown: set[tuple[int, int]] = set()
    elif year == 2027:
        # Official calendar dated 08.12.2026: 24/31 December have a
        # limited TradeRebel universe not established at the XSTU MIC.
        closed = {(1, 1), (3, 26), (3, 29), (5, 1), (12, 25), (12, 26)}
        unknown = {(12, 24), (12, 31)}
    else:
        raise ValueError("REVIEW_CALENDAR_YEAR_UNSUPPORTED")
    start = date(year, 1, 1)
    rows = []
    for n in range(365):
        day = start + timedelta(days=n)
        key = (day.month, day.day)
        status = (
            "CLOSED"
            if day.weekday() >= 5 or key in closed
            else "UNKNOWN" if key in unknown else "SESSION"
        )
        rows.append({"session_date": day.isoformat(), "status": status})
    return rows


async def read_xstu_original_days(
    session: AsyncSession, *, workspace_id: UUID, year: int, known_at: datetime
) -> tuple[ReviewDay, ...] | None:
    """The exact existing day-only XSTU original, without a new fetch or exit choice."""
    version, _, _ = _xstu_spec(year)
    row = await read_calendar(
        session, workspace_id=workspace_id, source_version=version, known_at=known_at
    )
    if row is None:
        return None
    _validate_xstu_original(row, year)
    return tuple(
        ReviewDay(date.fromisoformat(d["session_date"]), d["status"]) for d in row.payload["days"]
    )
