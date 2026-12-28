"""One local, read-only snapshot of held products, calendar revisions and stock EOD.

No provider client, price resolver, credentials, PDF payloads or economic amounts.
A listing's twenty-day import coverage is independent of the V2 session counter.
"""

import asyncio
import json
from collections import Counter
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database import DatabaseManager
from app.features.market.domain.enums import UnderlyingType
from app.features.market.persistence.models import (
    IssuerModel,
    ListingModel,
    TradingVenueModel,
    UnderlyingModel,
)
from app.features.market_data.persistence.models import (
    ProviderInstrumentMappingModel,
)
from app.features.market_data.service.held_stocks import stock_catalog_proof, valid_eod_dates
from app.features.market_data.service.review_calendars import (
    _existing_xstu_original,
    _xstu_spec,
)
from app.features.position_monitoring.domain.indicative_policy import V2_POLICY
from app.features.position_monitoring.service.eod_sessions import previous_import_sessions
from app.features.position_monitoring.service.indicative_entry import latest_indicative_assessment
from app.features.product.persistence.models import WarrantModel
from app.features.product.service.review_evidence import ProductReviewEvidenceReader
from app.features.trade_position.persistence.models import PositionModel, TradeModel

STAGES = (
    "catalog",
    "isin_verified",
    "listing_verified",
    "currency_verified",
    "symbol_verified",
    "mapping_active",
    "has_history",
    "complete_20",
)


async def _stock(session: AsyncSession, stock: UnderlyingModel, now: datetime) -> dict[str, Any]:
    result: dict[str, Any] = {
        "underlying_id": str(stock.id),
        "isin": stock.isin,
        "products": [],
        **dict.fromkeys(STAGES),
        "missing_sessions": None,
    }
    row = (
        await session.execute(
            select(ListingModel, TradingVenueModel, ProviderInstrumentMappingModel)
            .join(TradingVenueModel, TradingVenueModel.id == ListingModel.trading_venue_id)
            .outerjoin(
                ProviderInstrumentMappingModel,
                (ProviderInstrumentMappingModel.listing_id == ListingModel.id)
                & (ProviderInstrumentMappingModel.workspace_id == stock.workspace_id)
                & (ProviderInstrumentMappingModel.provider == "EODHD"),
            )
            .where(
                ListingModel.underlying_id == stock.id,
                ListingModel.workspace_id == stock.workspace_id,
                ListingModel.is_primary.is_(True),
                ListingModel.lifecycle_status == "ACTIVE",
            )
        )
    ).one_or_none()
    if not row:
        result["reason"] = "PRIMARY_LISTING_MISSING"
        return result
    listing, venue, mapping = row
    result.update(listing_id=str(listing.id), mic=venue.mic, currency=listing.currency_code)
    if not mapping:
        result.update(mapping_active=False, reason="MAPPING_MISSING")
        return result
    proof = stock_catalog_proof(mapping.validation_message)
    active = (
        mapping.status == "ACTIVE"
        and mapping.validated_at is not None
        and mapping.validated_at <= now
    )
    result.update(
        symbol=mapping.provider_symbol,
        exchange=mapping.provider_exchange_code,
        mapping_active=active,
        validated_at=mapping.validated_at,
    )
    if proof:
        result.update(
            catalog=True,
            isin_verified=bool(stock.isin and proof.isin == stock.isin),
            listing_verified=venue.is_active
            and proof.mic == venue.mic
            and proof.exchange == mapping.provider_exchange_code,
            currency_verified=proof.currency == listing.currency_code,
            symbol_verified=proof.symbol == mapping.provider_symbol,
        )
    dates = set(await session.scalars(valid_eod_dates(mapping, now)))
    result["held_only"] = proof.held_only if proof else None
    result.update(
        has_history=bool(dates), stored_days=len(dates), last_day=max(dates, default=None)
    )
    expected = previous_import_sessions(mic=venue.mic, today=now.date())
    if expected is not None:
        gaps = [day for day in expected if day not in dates]
        result.update(missing_sessions=gaps, complete_20=not gaps, covered_sessions=20 - len(gaps))
    result["catalog_matches"] = bool(
        proof
        and stock.lifecycle_status == "ACTIVE"
        and venue.is_active
        and proof.matches(
            isin=stock.isin,
            mic=venue.mic,
            currency=listing.currency_code,
            symbol=mapping.provider_symbol,
            exchange=mapping.provider_exchange_code,
        )
    )
    return result


async def snapshot(session: AsyncSession, workspace_id: UUID, now: datetime) -> dict[str, Any]:
    await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
    await session.execute(text("SET LOCAL statement_timeout = '10000ms'"))
    calendars = []
    for year in (2026, 2027):
        version, url, digest = _xstu_spec(year)
        item: dict[str, Any] = {"expected_revision": version, "expected_sha256": digest, "url": url}
        try:
            row = await _existing_xstu_original(
                session, workspace_id=workspace_id, now=now, year=year
            )
            item["stored"] = row is not None
            if row:
                item.update(
                    id=str(row.id),
                    known_at=row.recorded_at,
                    acquisition=row.payload.get("acquisition"),
                    fingerprint=row.fingerprint,
                    precision=row.payload["precision"],
                )
        except ValueError as exc:
            item.update(stored=None, error=str(exc))
        calendars.append(item)
    positions = (
        await session.execute(
            select(PositionModel.id, WarrantModel, IssuerModel.legal_name, UnderlyingModel)
            .join(TradeModel, TradeModel.id == PositionModel.trade_id)
            .join(WarrantModel, WarrantModel.id == PositionModel.product_id)
            .join(IssuerModel, IssuerModel.id == WarrantModel.issuer_id)
            .join(UnderlyingModel, UnderlyingModel.id == WarrantModel.underlying_id)
            .where(
                TradeModel.workspace_id == workspace_id,
                TradeModel.cancelled_at.is_(None),
                TradeModel.product_id == WarrantModel.id,
                PositionModel.open_quantity > 0,
                PositionModel.closed_at.is_(None),
                WarrantModel.workspace_id == workspace_id,
                UnderlyingModel.workspace_id == workspace_id,
            )
            .order_by(UnderlyingModel.id, WarrantModel.id, PositionModel.id)
        )
    ).all()
    stocks: dict[UUID, dict[str, Any]] = {}
    products: dict[UUID, dict[str, Any]] = {}
    reader = ProductReviewEvidenceReader(session)
    for position_id, warrant, issuer, underlying in positions:
        if warrant.id not in products:
            doc, binding, facts, issues = await reader.reference_market_for_review(
                workspace_id=workspace_id, warrant_id=warrant.id, known_at=now
            )
            unit_evidence = await reader.current_for_review(
                workspace_id=workspace_id, warrant_id=warrant.id, known_at=now
            )
            reference_ok = (
                not issues
                and binding
                and binding.underlying_id == underlying.id
                and facts
                and facts.underlying_isin
                and facts.underlying_isin == underlying.isin
            )
            product: dict[str, Any] = {
                "isin": warrant.isin,
                "issuer": issuer,
                "parser": doc.parser_version if doc else None,
                "sha256": doc.document_sha256 if doc else None,
                "retrieved_at": doc.retrieved_at if doc else None,
                "recorded_at": doc.recorded_at if doc else None,
                "reference_issues": issues,
                "v2": [],
                "reference_mic": facts.reference_venue_mic if reference_ok and facts else None,
                "reference_currency": facts.underlying_currency if reference_ok and facts else None,
                "unit_status": unit_evidence.status,
                "unit_issues": unit_evidence.reasons,
                "unit": unit_evidence.unit if unit_evidence.status == "AVAILABLE" else None,
                "product_currency": (
                    unit_evidence.currency if unit_evidence.status == "AVAILABLE" else None
                ),
            }
            products[warrant.id] = product
            if underlying.type == UnderlyingType.STOCK:
                if underlying.id not in stocks:
                    stocks[underlying.id] = await _stock(session, underlying, now)
                stock = stocks[underlying.id]
                product["same_reference_listing"] = (
                    product["reference_mic"] == stock.get("mic")
                    and product["reference_currency"] == stock.get("currency")
                    if product["reference_mic"]
                    and product["reference_currency"]
                    and stock.get("mic")
                    else None
                )
                stock["products"].append(warrant.isin)
        latest = await latest_indicative_assessment(session, workspace_id, position_id)
        if latest and latest.rule_version == V2_POLICY.version and latest.recorded_at <= now:
            products[warrant.id]["v2"].append(
                {
                    "evaluated_at": latest.evaluated_at,
                    "outcome": latest.outcome,
                    "comparison_sessions": latest.result.get("completed_sessions"),
                    "review_sessions": latest.result.get("review_completed_sessions"),
                    "reasons": latest.result.get("reasons"),
                }
            )
    return {
        "as_of": now,
        "read_only": True,
        "provider_calls": 0,
        "tariff_verified": False,
        "calendars": calendars,
        "products": list(products.values()),
        "issuers": dict(Counter(p["issuer"] for p in products.values())),
        "document_groups": [
            {
                "issuer": issuer,
                "parser": parser,
                "unit_status": status,
                "reference_issues": reasons,
                "products": count,
            }
            for (issuer, parser, status, reasons), count in Counter(
                (p["issuer"], p["parser"], p["unit_status"], p["reference_issues"])
                for p in products.values()
            ).items()
        ],
        "stock_count": len(stocks),
        "stocks": list(stocks.values()),
        "stock_counts": {key: sum(s[key] is True for s in stocks.values()) for key in STAGES},
    }


async def main() -> None:
    settings = get_settings()
    refresh = settings.market_data.refresh
    database = DatabaseManager(settings)
    try:
        async with database.session_context() as session:
            report = await snapshot(session, refresh.workspace_id, datetime.now(UTC))
            report.update(
                eodhd_enabled=settings.market_data.eodhd.enabled,
                refresh_enabled=refresh.enabled,
                auto_configure=refresh.auto_configure,
                held_eodhd_enabled=refresh.held_eodhd_enabled,
            )
            print(json.dumps(report, default=str, ensure_ascii=False, indent=2))
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(main())
