"""Synthetic owner workflow on migrated, guarded disposable PostgreSQL only.

The collector supplies test evidence; reference data, products, plan binding and
actual external purchases use their existing owners. No provider is contacted or
enabled. An external purchase deliberately has no invented plan provenance.
"""

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, Mock
from uuid import UUID, uuid4

import httpx
import pytest
from pydantic import TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from tests.integration.backend.learning.test_journal_write_postgres import (
    journal_database as guarded_database,
)
from tests.integration.backend.test_trade_capture_safety import BASE, WORKSPACE, sql
from tests.integration.backend.test_usd_chf_currency_references import _client, _migrate

from app.features.learning.application.product_onboarding import (
    ProductImportIdentityError,
    ProductOnboardingImportService,
)
from app.features.learning.persistence.bulk_import_models import (
    ExternalObservationImportFileModel,
    ExternalObservationImportJobModel,
)
from app.features.learning.persistence.models import (
    ExternalObservationImportBatchModel,
    ExternalObservationImportRowModel,
)
from app.features.market_data.domain.enums import (
    CacheStatus,
    MarketDataCapability,
    MarketDataProvider,
    QualityStatus,
)
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.persistence.models import WarrantQuoteObservationModel
from app.features.market_data.service.types import MarketDataResult
from app.features.product.domain.onboarding import (
    OnboardingEvidence,
    OnboardingFact,
    OnboardingListing,
    OnboardingResult,
    OnboardingSource,
)
from app.features.product.service.onboarding import WarrantOnboardingService
from app.features.trade_position.api.dtos import InitialPurchaseResponse

WORKSPACE_ID = UUID(WORKSPACE)
ISIN = "DE000TEST124"
UNDERLYING_ISIN = "US00SYNTH011"
PLANS = "/api/v1/trade-plans"
QUOTE_RESULT = TypeAdapter(MarketDataResult[WarrantQuoteSnapshot | None])


@pytest.fixture
def onboarding_database() -> Iterator[str]:
    # The existing guard requires a configured database named trading_workspace_test;
    # its fixture creates and drops a separate random database for each test.
    yield from guarded_database.__wrapped__()


@pytest.fixture(autouse=True)
def no_external_http(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    external_async = AsyncMock(side_effect=AssertionError("External HTTP forbidden"))
    external_sync = Mock(side_effect=AssertionError("External HTTP forbidden"))
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", external_async)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", external_sync)
    yield
    external_async.assert_not_awaited()
    external_sync.assert_not_called()


class SyntheticCollector:
    def __init__(self, evidence: OnboardingEvidence) -> None:
        self.evidence = evidence
        self.calls: list[tuple[UUID, str, bool]] = []

    async def collect(
        self, workspace_id: UUID, isin: str, *, acquire: bool = True
    ) -> OnboardingEvidence:
        assert workspace_id == WORKSPACE_ID and isin == ISIN
        self.calls.append((workspace_id, isin, acquire))
        return self.evidence


async def references(client: httpx.AsyncClient) -> tuple[str, str, str]:
    issuer = await client.post(
        "/api/v1/market-reference-data/issuers",
        json={"legal_name": "Synthetic Onboarding AG", "display_name": "Synthetic Onboarding"},
    )
    assert issuer.status_code == 201, issuer.text
    venues = await client.get("/api/v1/market-reference-data/trading-venues")
    assert venues.status_code == 200, venues.text
    venue = next(item for item in venues.json()["items"] if item["mic"] == "XETR")
    underlying = await client.post(
        "/api/v1/underlyings",
        json={
            "name": "Synthetic Onboarding Stock",
            "isin": UNDERLYING_ISIN,
            "type": "STOCK",
            "primary_listing": {
                "trading_venue_id": venue["id"],
                "ticker": "SYNTHETICONBOARD",
                "currency_code": "USD",
            },
        },
    )
    assert underlying.status_code == 201, underlying.text
    return issuer.json()["id"], underlying.json()["id"], venue["id"]


def evidence(issuer_id: str) -> OnboardingEvidence:
    observed_at = datetime(2026, 12, 10, 9, tzinfo=UTC)
    document = OnboardingSource(
        "OFFICIAL_KID",
        f"https://example.invalid/synthetic/{ISIN}.pdf",
        "Synthetische Emittentenbedingungen für den Integrationstest",
        observed_at,
        "a" * 64,
    )
    listing = OnboardingSource(
        "MARKETPLACE_LISTING",
        f"https://example.invalid/synthetic/XETR/{ISIN}",
        "Synthetischer Notierungsbeleg für den Integrationstest",
        observed_at,
        "b" * 64,
    )
    values = {
        "display_name": "Synthetic Exact ISIN Call",
        "wkn": "TEST12",
        "issuer_id": issuer_id,
        # Resolve the basis through its exact public reference identity, not its name.
        "underlying_isin": UNDERLYING_ISIN,
        "option_direction": "CALL",
        "strike": "125",
        "strike_currency_code": "USD",
        "ratio": "0.1",
        "maturity_date": "2099-12-10",
        "product_currency": "EUR",
        "underlying_currency": "USD",
        "last_trading_on": "2099-12-09",
        "payment_on": "2099-12-15",
    }
    return OnboardingEvidence(
        facts=tuple(OnboardingFact(key, value, document) for key, value in values.items()),
        listings=(OnboardingListing("XETR", "EUR", listing),),
    )


async def seed_market_quote(session: AsyncSession, listing_id: str) -> None:
    """Store a synthetic quote in its actual format without a network/provider call."""
    at = datetime.now(UTC)
    quote = MarketDataResult(
        data=WarrantQuoteSnapshot(
            warrant_listing_id=UUID(listing_id),
            bid=Decimal("7.77"),
            ask=Decimal("7.80"),
            currency="EUR",
            provider_symbol=ISIN,
            provider_exchange_code="XETR",
            observed_at=at,
            isin=ISIN,
            venue_mic="XETR",
        ),
        provider=MarketDataProvider.FRANKFURT_QUOTES,
        capability=MarketDataCapability.WARRANT_LISTING_QUOTE,
        correlation_id=uuid4(),
        retrieved_at=at,
        cache_status=CacheStatus.BYPASS,
        quality_status=QualityStatus.VALID,
        warnings=(),
        retry_count=0,
        provider_call_cost=0,
    )
    session.add(
        WarrantQuoteObservationModel(
            workspace_id=WORKSPACE_ID,
            warrant_listing_id=UUID(listing_id),
            provider=quote.provider.value,
            identity_key="c" * 64,
            payload=QUOTE_RESULT.dump_python(quote, mode="json"),
        )
    )
    await session.commit()


def test_confirmed_product_handoff_preserves_actual_usd_purchase_and_status_replay(
    onboarding_database: str,
) -> None:
    _migrate(onboarding_database, "head")

    async def exercise() -> None:
        engine = create_async_engine(onboarding_database, poolclass=NullPool)
        sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
        try:
            async with _client(onboarding_database) as client:
                issuer_id, underlying_id, venue_id = await references(client)
                sources = SyntheticCollector(evidence(issuer_id))
                async with sessions() as session:
                    service = WarrantOnboardingService(session, sources)
                    preview = await service.prepare(WORKSPACE_ID, isin=ISIN)
                    assert preview.isin == ISIN and preview.existing_product_id is None
                    assert preview.can_confirm and preview.missing_required == ()
                    assert preview.conflicts == ()
                    assert preview.readiness.route.state == "OPEN"
                    assert preview.readiness.bid.state == "OPEN"
                    assert preview.readiness.cost_comparison.state == "OPEN"
                    fields = {field.key: field for field in preview.fields}
                    assert fields["underlying_id"].proposed_value == underlying_id
                    assert fields["product_currency"].proposed_value == "EUR"
                    assert fields["underlying_currency"].proposed_value == "USD"
                    assert len(preview.listings) == 1
                    assert preview.listings[0].venue_mic == "XETR"
                    assert preview.listings[0].quotation_currency == "EUR"
                    assert fields["maturity_date"].proposed_value == "2099-12-10"
                    assert fields["last_trading_on"].proposed_value == "2099-12-09"
                    assert fields["payment_on"].proposed_value == "2099-12-15"
                    assert await sql(onboarding_database, "SELECT id FROM warrants") == []
                    assert await sql(onboarding_database, "SELECT id FROM warrant_listings") == []
                    assert await sql(onboarding_database, "SELECT * FROM execution_records") == []
                    confirmed = await service.confirm(
                        WORKSPACE_ID,
                        preview.proposal_id,
                        expected_fingerprint=preview.fingerprint,
                    )
                assert confirmed.outcome == "CONFIRMED" and confirmed.product_id is not None
                assert not confirmed.replayed
                assert confirmed.underlying_id == UUID(underlying_id)
                product_id = str(confirmed.product_id)

                # The confirmed proposal adds the evidenced listing through its owner.
                # It does not interpret this listing as a chosen exit venue.
                listing = await client.get(f"/api/v1/warrants/{product_id}/listings")
                assert listing.status_code == 200, listing.text
                assert len(listing.json()) == 1
                assert listing.json()[0]["trading_venue_id"] == venue_id
                assert listing.json()[0]["quotation_currency_code"] == "EUR"
                async with sessions() as session:
                    await seed_market_quote(session, listing.json()[0]["id"])

                plan = await client.post(
                    PLANS,
                    json={
                        "origin_type": "MANUAL",
                        "warrant_id": product_id,
                        "underlying_id": underlying_id,
                        "thesis": "Synthetic confirmed product handoff",
                        "entry": {"type": "PRICE", "currency": "USD", "price": "100.11"},
                        "invalidation": {"stop_price": "95"},
                        "targets": [{"sequence": 1, "price": "110"}],
                        "risk_assumptions": {"thesis_risk": "Synthetic risk only"},
                    },
                )
                assert plan.status_code == 201, plan.text
                saved_plan = plan.json()
                assert saved_plan["plan"]["warrant_id"] == product_id
                assert saved_plan["plan"]["underlying_id"] == underlying_id
                assert Decimal(saved_plan["latest_version"]["entry"]["price"]) == Decimal("100.11")

                # This is the existing external-purchase command, not the unmerged
                # draft's from-plan command. Only the product ID crosses this boundary.
                body = {
                    "product_id": product_id,
                    "quantity": 11,
                    "price_per_unit": "2.35",
                    "executed_at": "2026-08-17T10:42:00+02:00",
                    "request_id": str(uuid4()),
                    "currency_confirmation": {
                        "currency_code": "USD",
                        "source": "USER_CONFIRMED",
                        "note": "Synthetic actual USD execution receipt",
                    },
                }
                bought = await client.post(BASE + "/purchases/external", json=body)
                assert bought.status_code == 201, bought.text
                captured = bought.json()
                trade, execution, position = (
                    captured["trade"],
                    captured["execution"],
                    captured["position"],
                )
                assert trade["product_id"] == execution["product_id"] == product_id
                assert position["product_id"] == product_id
                assert trade["origin"] == "EXTERNAL"
                assert trade["trade_plan_id"] is trade["trade_plan_version_id"] is None
                assert trade["product_selection_id"] is trade["product_evaluation_id"] is None
                assert execution["quantity"] == position["open_quantity"] == 11
                assert Decimal(execution["price_per_unit"]) == Decimal("2.35")
                assert Decimal(position["average_entry_price"]) == Decimal("2.35")
                assert Decimal(execution["gross_amount"]) == Decimal("25.85")
                assert Decimal(position["cost_basis"]) == Decimal("25.85")
                assert datetime.fromisoformat(execution["executed_at"]) == datetime(
                    2026, 8, 17, 8, 42, tzinfo=UTC
                )
                assert execution["currency_confirmation"]["currency_code"] == "USD"
                assert execution["currency_confirmation"]["source"] == "USER_CONFIRMED"
                assert execution["currency_resolution"]["currency_code"] == "USD"
                assert execution["currency_resolution"]["source"] == "USER_CONFIRMED"

                product = await client.get(f"/api/v1/warrants/{product_id}")
                assert product.status_code == 200, product.text
                assert product.json()["isin"] == ISIN
                inactive = await client.post(
                    f"/api/v1/warrants/{product_id}/deactivate",
                    json={"version": product.json()["version"]},
                )
                assert inactive.status_code == 200, inactive.text
                assert inactive.json()["lifecycle_status"] == "INACTIVE"
                async with sessions() as session:
                    replay = await WarrantOnboardingService(session, sources).confirm(
                        WORKSPACE_ID,
                        preview.proposal_id,
                        expected_fingerprint=preview.fingerprint,
                    )
                assert replay.outcome == "CONFIRMED" and replay.replayed
                assert replay.product_id == confirmed.product_id
                assert replay.underlying_id == confirmed.underlying_id
                assert replay.proposal is None
                assert sources.calls == [(WORKSPACE_ID, ISIN, True)]
                repeated = await client.post(BASE + "/purchases/external", json=body)
                assert repeated.status_code == 201, repeated.text
                # PostgreSQL returns the same instant in UTC on reload; an input's
                # +02:00 rendering is not a different execution or a new capture.
                assert InitialPurchaseResponse.model_validate(
                    repeated.json()
                ) == InitialPurchaseResponse.model_validate(captured)
                assert (
                    await client.get(f"/api/v1/warrants/{product_id}")
                ).json() == inactive.json()
                assert (
                    await client.get(f"{PLANS}/{saved_plan['plan']['id']}")
                ).json() == saved_plan

                for table in (
                    "warrants",
                    "warrant_terms_versions",
                    "warrant_listings",
                    "warrant_onboarding_proposals",
                    "trade_plans",
                    "trades",
                    "execution_records",
                    "positions",
                    "execution_currency_confirmations",
                ):
                    rows = await sql(onboarding_database, f"SELECT count(*) AS total FROM {table}")
                    assert rows[0]["total"] == 1, table
                receipts = await sql(
                    onboarding_database,
                    "SELECT product_id, evidence, confirmed_at FROM warrant_onboarding_proposals",
                )
                assert receipts[0]["product_id"] == confirmed.product_id
                assert receipts[0]["confirmed_at"] is not None
                assert receipts[0]["evidence"]["facts"][0]["source"]["sha256"] == "a" * 64
                quotes = await sql(
                    onboarding_database, "SELECT payload FROM warrant_quote_observations"
                )
                assert quotes[0]["payload"]["data"]["bid"] == "7.77"
                assert quotes[0]["payload"]["data"]["currency"] == "EUR"
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_concurrent_confirmation_sessions_share_one_product_and_receipt(
    onboarding_database: str,
) -> None:
    _migrate(onboarding_database, "head")

    async def exercise() -> None:
        engine = create_async_engine(onboarding_database, poolclass=NullPool)
        sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
        try:
            async with _client(onboarding_database) as client:
                issuer_id, _, _ = await references(client)
            sources = SyntheticCollector(evidence(issuer_id))
            async with sessions() as session:
                preview = await WarrantOnboardingService(session, sources).prepare(
                    WORKSPACE_ID, isin=ISIN
                )
            assert preview.can_confirm
            ready = asyncio.Barrier(2)
            backend_pids: set[int] = set()

            async def confirm() -> OnboardingResult:
                async with sessions() as session:
                    backend_pid = await session.scalar(text("SELECT pg_backend_pid()"))
                    assert isinstance(backend_pid, int)
                    backend_pids.add(backend_pid)
                    await ready.wait()
                    return await WarrantOnboardingService(session, sources).confirm(
                        WORKSPACE_ID,
                        preview.proposal_id,
                        expected_fingerprint=preview.fingerprint,
                    )

            results = await asyncio.wait_for(asyncio.gather(confirm(), confirm()), timeout=20)
            assert len(backend_pids) == 2
            assert [result.outcome for result in results] == ["CONFIRMED", "CONFIRMED"]
            assert {result.product_id for result in results} == {results[0].product_id}
            assert results[0].product_id is not None
            assert sorted(result.replayed for result in results) == [False, True]
            assert sources.calls == [(WORKSPACE_ID, ISIN, True)]
            rows = await sql(
                onboarding_database,
                "SELECT id FROM warrants WHERE workspace_id=:workspace AND isin=:isin",
                {"workspace": WORKSPACE_ID, "isin": ISIN},
            )
            assert rows == [{"id": results[0].product_id}]
            receipts = await sql(
                onboarding_database,
                "SELECT id, product_id FROM warrant_onboarding_proposals",
            )
            assert receipts == [{"id": preview.proposal_id, "product_id": results[0].product_id}]
            terms = await sql(onboarding_database, "SELECT warrant_id FROM warrant_terms_versions")
            assert terms == [{"warrant_id": results[0].product_id}]
        finally:
            await engine.dispose()

    asyncio.run(exercise())


async def seed_pending_import(session: AsyncSession) -> UUID:
    now = datetime.now(UTC)
    actor_id = UUID("00000000-0000-4000-8000-000000000002")
    batch_id, job_id, row_id = uuid4(), uuid4(), uuid4()
    session.add_all(
        [
            ExternalObservationImportBatchModel(
                id=batch_id,
                workspace_id=WORKSPACE_ID,
                original_filename="synthetic-onboarding.pdf",
                content_hash="c" * 64,
                content_type="application/pdf",
                file_size_bytes=123,
                imported_at=now,
                imported_by=actor_id,
            ),
            ExternalObservationImportJobModel(
                id=job_id,
                workspace_id=WORKSPACE_ID,
                status="REVIEW_REQUIRED",
                created_at=now,
                created_by=actor_id,
                updated_at=now,
            ),
        ]
    )
    await session.flush()
    session.add_all(
        [
            ExternalObservationImportRowModel(
                id=row_id,
                batch_id=batch_id,
                workspace_id=WORKSPACE_ID,
                source_row_number=1,
                raw_payload={
                    "derivative_isin": ISIN,
                    "derivative_wkn": "TEST12",
                    "derivative_indicated_price": "88.88",
                },
                validation_status="UNRESOLVED",
                disposition="PENDING",
                created_at=now,
                updated_at=now,
            ),
            ExternalObservationImportFileModel(
                id=uuid4(),
                job_id=job_id,
                workspace_id=WORKSPACE_ID,
                import_batch_id=batch_id,
                original_filename="synthetic-onboarding.pdf",
                content_hash="c" * 64,
                content_type="application/pdf",
                file_size_bytes=123,
                status="REVIEW_REQUIRED",
                created_at=now,
                updated_at=now,
            ),
        ]
    )
    await session.commit()
    return row_id


@pytest.mark.parametrize("fail_after_attachment", [False, True])
def test_import_attachment_commits_with_product_or_rolls_back_both(
    onboarding_database: str,
    monkeypatch: pytest.MonkeyPatch,
    fail_after_attachment: bool,
) -> None:
    _migrate(onboarding_database, "head")
    attach = ProductOnboardingImportService.attach_confirmed

    if fail_after_attachment:

        async def fail_after_flush(
            service: ProductOnboardingImportService,
            *args: object,
            **kwargs: object,
        ) -> None:
            await attach(service, *args, **kwargs)
            raise ProductImportIdentityError("SYNTHETIC_ATTACH_FAILURE", "Synthetic rollback test")

        monkeypatch.setattr(ProductOnboardingImportService, "attach_confirmed", fail_after_flush)

    async def exercise() -> None:
        engine = create_async_engine(onboarding_database, poolclass=NullPool)
        sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
        try:
            async with _client(onboarding_database) as client:
                issuer_id, underlying_id, _ = await references(client)
            sources = SyntheticCollector(evidence(issuer_id))
            async with sessions() as session:
                row_id = await seed_pending_import(session)
                service = WarrantOnboardingService(session, sources)
                entered = await service.prepare(WORKSPACE_ID, isin=ISIN)
                imported = await service.prepare(WORKSPACE_ID, import_row_id=row_id)
                assert imported.isin == entered.isin == ISIN
                assert imported.can_confirm and entered.can_confirm
                assert {field.key: field.proposed_value for field in imported.fields} == {
                    field.key: field.proposed_value for field in entered.fields
                }
                before = await sql(
                    onboarding_database,
                    "SELECT resolved_product_id, resolved_underlying_id, disposition, raw_payload "
                    "FROM external_observation_import_rows WHERE id=:id",
                    {"id": row_id},
                )
                assert before[0]["resolved_product_id"] is None
                assert before[0]["resolved_underlying_id"] is None
                assert before[0]["disposition"] == "PENDING"
                if fail_after_attachment:
                    failed = await service.confirm(
                        WORKSPACE_ID,
                        imported.proposal_id,
                        expected_fingerprint=imported.fingerprint,
                    )
                    assert failed.outcome == "REFRESHED" and failed.product_id is None
                    assert failed.proposal is not None and not failed.proposal.can_confirm
                    assert await sql(onboarding_database, "SELECT id FROM warrants") == []
                    assert await sql(onboarding_database, "SELECT id FROM warrant_listings") == []
                    after = await sql(
                        onboarding_database,
                        "SELECT resolved_product_id, resolved_underlying_id, "
                        "disposition, raw_payload "
                        "FROM external_observation_import_rows WHERE id=:id",
                        {"id": row_id},
                    )
                    assert after == before
                    assert await sql(
                        onboarding_database,
                        "SELECT product_id FROM warrant_onboarding_proposals WHERE id=:id",
                        {"id": imported.proposal_id},
                    ) == [{"product_id": None}]
                else:
                    confirmed = await service.confirm(
                        WORKSPACE_ID,
                        imported.proposal_id,
                        expected_fingerprint=imported.fingerprint,
                    )
                    assert confirmed.outcome == "CONFIRMED"
                    assigned = await sql(
                        onboarding_database,
                        "SELECT resolved_product_id, resolved_underlying_id, disposition, "
                        "validation_status FROM external_observation_import_rows WHERE id=:id",
                        {"id": row_id},
                    )
                    assert assigned == [
                        {
                            "resolved_product_id": confirmed.product_id,
                            "resolved_underlying_id": UUID(underlying_id),
                            "disposition": "PENDING",
                            "validation_status": "VALID",
                        }
                    ]
                    replay = await service.confirm(
                        WORKSPACE_ID,
                        imported.proposal_id,
                        expected_fingerprint=imported.fingerprint,
                    )
                    assert replay.replayed and replay.product_id == confirmed.product_id
                # The recommendation and its price are not accepted as an observation
                # or execution by confirming a product.
                assert await sql(onboarding_database, "SELECT id FROM external_observations") == []
                assert await sql(onboarding_database, "SELECT id FROM execution_records") == []
        finally:
            await engine.dispose()

    asyncio.run(exercise())
