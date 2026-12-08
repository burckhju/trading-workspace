"""Conflicting local routes remain intact when official file evidence differs."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from tests.integration.backend.database import test_gettex_warrant_setup_postgres as setup
from tests.integration.backend.test_realized_gross_report_postgres import _client
from tests.integration.backend.test_trade_capture_safety import WORKSPACE
from tests.integration.backend.test_usd_chf_currency_references import _migrate, _product_payload

from app.core.config import Settings
from app.features.market.persistence.models import TradingVenueModel
from app.features.market_data.domain.enums import MappingStatus, MarketDataProvider
from app.features.market_data.persistence.models import WarrantProviderMappingModel
from app.features.market_data.service.gettex_discovery import discover_gettex_route
from app.features.product.persistence.models import WarrantListingModel
from app.features.product.service.application import WarrantService
from app.providers.gettex_delayed.adapter import GettexRouteEvidence

indicative_database = setup.indicative_database
forbid_outbound_http = setup.forbid_outbound_http


@pytest.mark.asyncio
async def test_conflicting_listing_and_disabled_mapping_are_never_overwritten(indicative_database):
    _migrate(indicative_database, "head")
    workspace = UUID(WORKSPACE)
    isin = setup.SYNTHETIC_ISINS[0]
    evidence = GettexRouteEvidence(
        isin,
        "MUND",
        "EUR",
        "pretrade.20261001.10.00.mund.csv.gz",
        "1" * 64,
        "pretrade.20261001.10.00.munc.csv.gz",
        "2" * 64,
        "2026-10-01T09:59:00+00:00",
    )
    lookup = AsyncMock(return_value=evidence)
    async with _client(indicative_database) as (client, database):
        fields = await _product_payload(client)
        product_id, _ = await setup.create_position(client, fields, "Synthetic Bank", isin)
        product = UUID(product_id)
        container = SimpleNamespace(
            database=database,
            settings=Settings(environment="test", database_url=indicative_database),
            gettex=SimpleNamespace(discover_route=lookup),
        )

        assert (await discover_gettex_route(container, workspace, product))[
            "reason"
        ] == "GETTEX_DISCOVERY_DISABLED"
        lookup.assert_not_awaited()
        settings = container.settings.market_data.gettex_delayed
        settings.enabled = settings.private_use_confirmed = True
        async with database.session_context() as session:
            venue = await session.scalar(
                select(TradingVenueModel.id).where(TradingVenueModel.mic == "MUND")
            )
            listing = await WarrantService(session).add_listing(
                workspace,
                product,
                trading_venue_id=venue,
                symbol=None,
                quotation_currency_code="USD",
            )
            listing_id, listing_time = listing.id, listing.updated_at

        assert (await discover_gettex_route(container, workspace, product))[
            "reason"
        ] == "GETTEX_DISCOVERY_EXISTING_LISTING_CONFLICT"
        lookup.assert_awaited_once()
        async with database.session_context() as session:
            assert not list(await session.scalars(select(WarrantProviderMappingModel)))
            now = datetime.now(UTC)
            session.add(
                WarrantProviderMappingModel(
                    id=uuid4(),
                    workspace_id=workspace,
                    warrant_listing_id=listing_id,
                    provider=MarketDataProvider.GETTEX_DELAYED,
                    provider_symbol=isin,
                    provider_exchange_code="MUND",
                    status=MappingStatus.DISABLED,
                    validation_message="local decision",
                    version=5,
                    updated_at=now,
                    created_at=now,
                )
            )
            await session.commit()
        assert (await discover_gettex_route(container, workspace, product))[
            "reason"
        ] == "GETTEX_DISCOVERY_EXISTING_MAPPING_CONFLICT"
        lookup.assert_awaited_once()
        async with database.session_context() as session:
            listing = (await session.scalars(select(WarrantListingModel))).one()
            mapping = (await session.scalars(select(WarrantProviderMappingModel))).one()
            assert (
                listing.id,
                listing.version,
                listing.updated_at,
                listing.quotation_currency_code,
            ) == (
                listing_id,
                1,
                listing_time,
                "USD",
            )
            assert (mapping.status, mapping.version, mapping.validated_at, mapping.updated_at) == (
                MappingStatus.DISABLED,
                5,
                None,
                now,
            )
            assert mapping.validation_message == "local decision"
