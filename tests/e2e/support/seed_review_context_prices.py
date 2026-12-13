"""Synthetic sparse history in the existing independently guarded journal stack.

Economic executions, plans and selection provenance are created through their
ordinary REST owners. This fixture supplies the synthetic plan's historical
clock and completed underlying EOD prices. No warrant quotes, fees, execution
currency, plan content or hypothetical prices are invented.
"""

from __future__ import annotations

import asyncio
import sys
from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

from journal_database_guard import WORKSPACE, configured_target, verify
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine
from sqlalchemy.pool import NullPool


async def seed_plan_clock(
    connection: AsyncConnection,
    listing_id: UUID,
    trade_id: UUID,
    original_id: UUID,
    amendment_id: UUID,
) -> None:
    """Set only this exact synthetic pair's clock before exercising read-only UI."""
    plan_id = await connection.scalar(
        text(
            "SELECT p.id FROM trade_plans p "
            "JOIN trades t ON t.trade_plan_id = p.id "
            "JOIN listings l ON l.underlying_id = p.underlying_id "
            "JOIN trade_plan_versions original ON original.id = t.trade_plan_version_id "
            "JOIN trade_plan_versions amendment ON amendment.trade_plan_id = p.id "
            "WHERE t.id = :trade AND l.id = :listing AND t.workspace_id = :workspace "
            "AND p.workspace_id = :workspace AND l.workspace_id = :workspace "
            "AND t.origin = 'WORKSPACE_SELECTION' AND p.origin_type = 'MANUAL' "
            "AND p.warrant_id = t.product_id AND original.id = :original "
            "AND original.version = 1 AND original.status = 'APPROVED' "
            "AND original.thesis = :original_thesis AND amendment.id = :amendment "
            "AND amendment.version = 2 AND amendment.status = 'DRAFT' "
            "AND amendment.previous_version_id = original.id "
            "AND amendment.thesis = :amendment_thesis "
            "AND (SELECT count(*) FROM trade_plan_versions v WHERE v.trade_plan_id = p.id) = 2"
        ),
        {
            "trade": trade_id,
            "listing": listing_id,
            "workspace": UUID(WORKSPACE),
            "original": original_id,
            "amendment": amendment_id,
            "original_thesis": "Ursprüngliche synthetische These: Ausbruch nach Konsolidierung.",
            "amendment_thesis": "Spätere synthetische Anpassung nach neuer Information.",
        },
    )
    if plan_id is None:
        raise RuntimeError("Not this exact synthetic trade's original/amended plan pair")
    original_at = datetime(2025, 12, 1, 9, tzinfo=UTC)
    amendment_at = datetime(2025, 12, 30, 9, tzinfo=UTC)
    await connection.execute(
        text("UPDATE trade_plans SET created_at = :at WHERE id = :id"),
        {"at": original_at, "id": plan_id},
    )
    for version_id, created_at in ((original_id, original_at), (amendment_id, amendment_at)):
        await connection.execute(
            text("UPDATE trade_plan_versions SET created_at = :at WHERE id = :id"),
            {"at": created_at, "id": version_id},
        )
        events = (
            await connection.execute(
                text(
                    "SELECT id, event_type FROM trade_plan_events "
                    "WHERE trade_plan_version_id = :version ORDER BY occurred_at, id"
                ),
                {"version": version_id},
            )
        ).all()
        for index, event in enumerate(events):
            occurred_at = created_at + timedelta(minutes=index)
            await connection.execute(
                text("UPDATE trade_plan_events SET occurred_at = :at WHERE id = :id"),
                {"at": occurred_at, "id": event.id},
            )
            if event.event_type == "TRADE_PLAN_APPROVED":
                await connection.execute(
                    text(
                        "UPDATE trade_plan_approvals SET approved_at = :at "
                        "WHERE trade_plan_version_id = :version"
                    ),
                    {"at": occurred_at, "version": version_id},
                )


async def seed(listing_id: UUID, trade_id: UUID, original_id: UUID, amendment_id: UUID) -> None:
    # Keep every existing target/marker/schema/workspace/owner check. Never a PC DB.
    await verify()
    _, url = configured_target()
    engine = create_async_engine(url, poolclass=NullPool)
    holding_dates = [date(2025, 12, 22), date(2025, 12, 29), date(2026, 1, 5)]
    observation_dates: list[date] = []
    day = date(2026, 1, 8)
    while len(observation_dates) < 20:
        if day.weekday() < 5:
            observation_dates.append(day)
        day += timedelta(days=1)
    try:
        async with engine.begin() as connection:
            own_listing = await connection.scalar(
                text(
                    "SELECT EXISTS (SELECT 1 FROM listings l "
                    "JOIN underlyings u ON u.id = l.underlying_id "
                    "WHERE l.id = :listing AND l.workspace_id = :workspace "
                    "AND u.workspace_id = :workspace AND u.name LIKE 'Synthetic journal %' "
                    "AND l.currency_code = 'EUR')"
                ),
                {"listing": listing_id, "workspace": UUID(WORKSPACE)},
            )
            if not own_listing:
                raise RuntimeError("Not this journal journey's synthetic EUR listing")
            await seed_plan_clock(connection, listing_id, trade_id, original_id, amendment_id)
            now = datetime.now(UTC)
            for index, trading_date in enumerate(holding_dates + observation_dates):
                await connection.execute(
                    text(
                        "INSERT INTO daily_prices "
                        "(id,workspace_id,listing_id,trading_date,open,high,low,close,currency,"
                        "provider,provider_symbol,retrieved_at,source_updated_at,quality_status,"
                        "warnings,price_type,created_at,updated_at) "
                        "VALUES(:id,:workspace,:listing,:day,100,130,95,:close,'EUR','EODHD',"
                        "'SYNTHETIC-REVIEW-CONTEXT',:now,NULL,'VALID',"
                        "'Sparse synthetic EOD evidence, no complete calendar claim',"
                        "'EOD',:now,:now)"
                    ),
                    {
                        "id": uuid4(),
                        "workspace": UUID(WORKSPACE),
                        "listing": listing_id,
                        "day": trading_date,
                        "close": 102 + index,
                        "now": now,
                    },
                )
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed(*(UUID(argument) for argument in sys.argv[1:])))
