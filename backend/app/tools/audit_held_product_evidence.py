"""Private product evidence for open positions. No refresh, reparse, exit choice or writes."""

import argparse
import asyncio
import inspect
import json
import re
from dataclasses import asdict
from datetime import UTC, date, datetime
from io import BytesIO
from typing import Any, TypedDict
from uuid import UUID

from pypdf import PdfReader
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.database import DatabaseManager
from app.features.market.persistence.models import TradingVenueModel, UnderlyingModel
from app.features.market_data.service.review_calendars import read_review_deadline_calendar
from app.features.market_data.service.session_evidence import SessionEvidenceReader
from app.features.product.domain.models import WarrantLifecycle
from app.features.product.domain.review_evidence import ProductDeadlineEvidence
from app.features.product.persistence.models import (
    WarrantListingModel,
    WarrantModel,
    WarrantTermsVersionModel,
)
from app.features.product.service.deadline_listing_terms import read_product_listing_terms
from app.features.product.service.price_scale_evidence import ProductPriceScaleEvidenceReader
from app.features.product.service.review_evidence import ProductReviewEvidenceReader
from app.features.trade_position.service.open_position_reader import OpenPositionReader
from app.providers.product_review_documents import MAX_BYTES, PARSER_VERSION

_LABEL = re.compile(
    r"\b(?:ISIN|Basiswert|Währung|Notierung|Kursnotierung|Referenzstelle|Maßgebliche Börse|"
    r"Bewertungstag|Ausübungsfrist|Ausübungszeitraum|Fälligkeitstag|Rückzahlungstermin|"
    r"Letzter (?:Börsen)?Handelstag)\b",
    re.IGNORECASE,
)


class _Scope(TypedDict):
    workspace_id: UUID
    warrant_id: UUID
    known_at: datetime


def passages(document: bytes) -> dict[str, Any]:
    """Bounded verbatim spans of extracted text for local review, never parser inputs."""
    snippets: list[dict[str, Any]] = []
    try:
        if not document.startswith(b"%PDF-") or len(document) > MAX_BYTES:
            raise ValueError
        pdf = PdfReader(BytesIO(document))
        if len(pdf.pages) > 12:
            raise ValueError
        for number, page in enumerate(pdf.pages, start=1):
            content = page.extract_text()
            previous = 0
            for match in _LABEL.finditer(content):
                if match.start() < previous:
                    continue
                if len(snippets) >= 40:
                    return {"spans": snippets, "truncated": True}
                start = max(previous, match.start() - 24)
                previous = match.end() + 120
                snippets.append({"page": number, "offset": start, "text": content[start:previous]})
    except Exception:
        return {"spans": [], "reason": "KID_TEXT_EXTRACTION_FAILED"}
    return {"spans": snippets, "truncated": False}


def product_dates(evidence: ProductDeadlineEvidence) -> dict[str, Any]:
    # The legacy reader exposes raw dates even for a superseded KID. Keep the
    # owner's product-level blockers independent of listing/calendar readiness.
    blockers = [
        code
        for code in evidence.reasons
        if code.startswith(("PRODUCT_DOCUMENT_", "PRODUCT_REVIEW_"))
    ]
    end = None if blockers else evidence.product_end_on or evidence.maturity_on
    payment = None if blockers else evidence.payment_on
    return {
        "product_end_on": end,
        "product_end_basis": evidence.product_end_basis if end else None,
        "payment_on": payment,
        "payment_basis": evidence.payment_basis if payment else None,
        "payment_qualifier": evidence.payment_qualifier if payment else None,
        "terms_date_role": evidence.current_terms_date_role if not blockers else None,
        "reasons": blockers
        + ([] if end else ["PRODUCT_MATURITY_EVIDENCE_MISSING"])
        + ([] if payment else ["PRODUCT_PAYMENT_DATE_UNPROVEN"]),
    }


async def _listings(
    session: AsyncSession,
    workspace_id: UUID,
    warrant_id: UUID,
    now: datetime,
    product_end: date | None,
    trading_days: dict[str, date],
) -> list[dict[str, Any]]:
    rows = await session.execute(
        select(WarrantListingModel, TradingVenueModel.mic)
        .join(TradingVenueModel, TradingVenueModel.id == WarrantListingModel.trading_venue_id)
        .where(
            WarrantListingModel.workspace_id == workspace_id,
            WarrantListingModel.warrant_id == warrant_id,
            WarrantListingModel.lifecycle_status == WarrantLifecycle.ACTIVE,
            WarrantListingModel.updated_at <= now,
            TradingVenueModel.is_active.is_(True),
            TradingVenueModel.updated_at <= now,
        )
        .order_by(TradingVenueModel.mic, WarrantListingModel.id)
    )
    items: list[dict[str, Any]] = []
    for listing, mic in rows:
        item: dict[str, Any] = {
            "listing_id": listing.id,
            "mic": mic,
            "quotation_currency": listing.quotation_currency_code,
        }
        items.append(item)
        # Bind the calendar to this venue's own day. A different listing's
        # date and the stored terms value are never fallbacks.
        relevant = min(
            (d for d in (product_end, trading_days.get(mic)) if d is not None), default=None
        )
        item["calendar_reference_on"] = relevant
        options: dict[str, Any] = {}
        # Earlier readers expose only a single fixed calendar range.
        if "relevant_on" in inspect.signature(read_review_deadline_calendar).parameters:
            options["relevant_on"] = relevant
        try:
            timed = await SessionEvidenceReader(session).current(
                workspace_id=workspace_id,
                instrument_kind="WARRANT",
                instrument_id=warrant_id,
                known_at=now,
                expected_listing_id=listing.id,
            )
            daily = await read_review_deadline_calendar(
                session,
                workspace_id=workspace_id,
                warrant_id=warrant_id,
                listing_id=listing.id,
                venue_mic=mic,
                known_at=now,
                **options,
            )
            for key, calendar in (("session_calendar", timed), ("day_calendar", daily)):
                item[key] = {
                    "status": calendar.status,
                    "reasons": calendar.reasons,
                    "revision_id": calendar.revision_id,
                    "coverage_start": calendar.coverage_start,
                    "coverage_end": calendar.coverage_end,
                    "reference_in_range": (
                        calendar.coverage_start <= relevant <= calendar.coverage_end
                        if calendar.status == "AVAILABLE"
                        and calendar.coverage_start
                        and calendar.coverage_end
                        and relevant
                        else None
                    ),
                }
            item["day_calendar"]["unknown_days"] = [
                d.session_date for d in daily.days if d.status == "UNKNOWN"
            ]
        except (ApplicationError, ValueError):
            item["calendar_error"] = "PRODUCT_CALENDAR_READ_FAILED"
    return items


async def _product(
    session: AsyncSession, workspace_id: UUID, warrant_id: UUID, now: datetime, include_text: bool
) -> dict[str, Any]:
    warrant = await session.scalar(
        select(WarrantModel).where(
            WarrantModel.workspace_id == workspace_id, WarrantModel.id == warrant_id
        )
    )
    if warrant is None:
        return {"error": "PRODUCT_NOT_FOUND_IN_WORKSPACE"}
    underlying = await session.scalar(
        select(UnderlyingModel.isin).where(
            UnderlyingModel.workspace_id == workspace_id,
            UnderlyingModel.id == warrant.underlying_id,
        )
    )
    terms = await session.scalar(
        select(WarrantTermsVersionModel).where(
            WarrantTermsVersionModel.warrant_id == warrant_id,
            WarrantTermsVersionModel.effective_to.is_(None),
            WarrantTermsVersionModel.effective_from <= now,
            WarrantTermsVersionModel.created_at <= now,
        )
    )
    owner = ProductReviewEvidenceReader(session)
    scope = _Scope(workspace_id=workspace_id, warrant_id=warrant_id, known_at=now)
    acquisition = await owner.acquisition_state(**scope)
    row, binding, facts, market_problems = await owner.reference_market_for_review(**scope)
    current = await owner.current_for_review(**scope)
    deadline = await owner.deadline_for_review(**scope)
    listing = await read_product_listing_terms(session, **scope)
    days = getattr(deadline, "trading_days", None)
    if days is None:
        # Legacy product evidence has one listing original and separate exit
        # preferences. Only the listing original can identify this venue.
        days = (listing,) if listing.status == "AVAILABLE" else ()
    dates = product_dates(deadline)
    listings = await _listings(
        session,
        workspace_id,
        warrant_id,
        now,
        dates["product_end_on"],
        {
            day.venue_mic: day.last_trading_on
            for day in days
            if day.last_trading_on and day.venue_mic
        },
    )
    result: dict[str, Any] = {
        "isin": warrant.isin,
        "underlying_isin": underlying,
        "terms_id": terms.id if terms else None,
        "terms_maturity_date": terms.maturity_date if terms else None,
        "acquisition": asdict(acquisition) if acquisition else None,
        "kid": {
            "revision_id": current.revision_id,
            "sha256": current.source_document_sha256,
            "parser": row.parser_version if row else None,
            "installed_parser": PARSER_VERSION,
            "retrieved_at": row.retrieved_at if row else None,
            "terms_id": binding.current_terms_id if binding else None,
            "issues": facts.issues if facts else current.reasons,
            "extraction_conflicts": dict(facts.field_conflicts) if facts else {},
            "proposal_conflicts": (
                [
                    {"field": fact.key, "value": fact.value, "sha256": fact.source.sha256}
                    for fact in facts.review_conflicts
                ]
                if facts
                else []
            ),
            "underlying_isin": facts.underlying_isin if facts else None,
            "underlying_currency": facts.underlying_currency if facts else None,
            "reference_mic": current.reference_venue_mic,
            "reference_problems": market_problems,
            "product_currency": current.currency,
            "unit": current.unit,
            "unit_review_status": current.status,
            "unit_review_problems": current.reasons,
        },
        "dates": dates,
        "earliest_documented_trading_day_for_orientation": min(
            (day.last_trading_on for day in days if day.last_trading_on), default=None
        ),
        "trading_days": [
            {
                "mic": d.venue_mic,
                "last_trading_on": d.last_trading_on,
                "revision_id": d.revision_id,
                "verification": d.verification,
            }
            for d in days
        ],
        "listing_original": {
            "status": listing.status,
            "revision_id": listing.revision_id,
            "sha256": listing.document_sha256,
            "reasons": listing.reasons,
        },
        "listing_problems": [
            code
            for code in deadline.reasons
            if code.startswith(("PRODUCT_CALENDAR_", "PRODUCT_LAST_TRADING_DAY_"))
            and code != "PRODUCT_LAST_TRADING_DAY_EXIT_VENUE_MISMATCH"
        ]
        + ([] if listings else ["NO_ACTIVE_PRODUCT_LISTING"]),
        "listings": listings,
    }
    if include_text and row and facts:
        result["kid"]["extracted_text"] = passages(row.document)
    try:
        scale = await ProductPriceScaleEvidenceReader(session).current(**scope)
        result["historical_scale_document"] = {
            "status": scale.status,
            "reasons": scale.reasons,
            "revision_id": scale.revision_id,
            "valid_from": scale.manifest.valid_from if scale.manifest else None,
            "valid_until": scale.manifest.valid_until if scale.manifest else None,
            "purchase_continuity": "NOT_ASSESSED",
        }
    except (ApplicationError, ValueError):
        result["historical_scale_document"] = {"error": "PRODUCT_PRICE_SCALE_READ_FAILED"}
    return result


async def audit(
    database: DatabaseManager, workspace_id: UUID, *, include_text: bool = False
) -> dict[str, Any]:
    """Use one server snapshot and cache only inside this invocation."""
    async with database.session_context() as session:
        try:
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
            await session.execute(text("SET LOCAL statement_timeout = '10000ms'"))
            now = datetime.now(UTC)
            products: dict[UUID, dict[str, Any]] = {}
            rows = []
            for position in await OpenPositionReader(session).list_open():
                if position.workspace_id != workspace_id:
                    continue
                key = position.warrant_id
                if key not in products:
                    try:
                        products[key] = await _product(
                            session, workspace_id, key, now, include_text
                        )
                    except ApplicationError as error:
                        products[key] = {"error": error.code}
                    except ValueError:
                        products[key] = {"error": "PRODUCT_EVIDENCE_READ_FAILED"}
                rows.append(
                    {"position_id": position.position_id, "warrant_id": key, **products[key]}
                )
            return {
                "schema": "HELD_PRODUCT_EVIDENCE_V1",
                "known_at": now,
                "read_only": True,
                "open_positions": len(rows),
                "distinct_products": len(products),
                "positions": rows,
            }
        finally:
            await session.rollback()


async def _run(include_text: bool) -> None:
    settings = get_settings()
    database = DatabaseManager(settings)
    try:
        report = await audit(
            database, settings.market_data.refresh.workspace_id, include_text=include_text
        )
        print(json.dumps(report, ensure_ascii=False, default=str, indent=2))
    finally:
        await database.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--passages", action="store_true", help="Include local KID text excerpts")
    asyncio.run(_run(parser.parse_args().passages))
