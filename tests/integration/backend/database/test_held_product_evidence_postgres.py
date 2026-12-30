"""Private evidence matrix on disposable PostgreSQL, with no quotes or exit choice."""

import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

from tests.integration.backend.database import test_product_document_reparse_postgres as source
from tests.integration.backend.test_realized_gross_report_postgres import _client, _state
from tests.integration.backend.test_trade_capture_safety import WORKSPACE
from tests.integration.backend.test_usd_chf_currency_references import _migrate
from tests.unit.backend.providers.product_review_document_fixture import synthetic_kid_pdf

from app.features.product.service.review_evidence import record_original_kid
from app.tools.audit_held_product_evidence import audit

quote_database = source.quote_database
forbid_outbound_http = source.forbid_outbound_http


def test_missing_document_then_conflicts_preserve_independent_dates_and_originals(quote_database):
    _migrate(quote_database, "head")

    async def exercise():
        async with _client(quote_database) as (client, database):
            workspace = UUID(WORKSPACE)
            product, capture, terms = await source.open_position(client)
            assert (await audit(database, uuid4()))["positions"] == []
            before = await _state(database.engine)
            missing = await audit(database, workspace)
            assert missing["open_positions"] == missing["distinct_products"] == 1
            (row,) = missing["positions"]
            assert "PRODUCT_REVIEW_DOCUMENT_MISSING" in row["dates"]["reasons"]
            assert row["dates"]["product_end_on"] is row["dates"]["payment_on"] is None
            assert row["terms_maturity_date"] == source.PAYMENT
            assert await _state(database.engine) == before

            venues = (await client.get("/api/v1/market-reference-data/trading-venues")).json()
            venue = next(v for v in venues["items"] if v["mic"] == "XETR")
            await source.post(
                client,
                f"/api/v1/warrants/{product['id']}/listings",
                {"trading_venue_id": venue["id"], "quotation_currency_code": "EUR"},
            )
            document = synthetic_kid_pdf(
                f"Basisinformationsblatt Optionsschein {source.ISIN} "
                "Währung des Produkts: EUR Währung des Produkts: CHF "
                "Kursnotierung: Stücknotiz Kursnotierung: Prozentnotiz "
                f"Bewertungstag Der Ausübungstag bzw. der {source.END:%d.%m.%Y} "
                f"Fälligkeitstag {source.PAYMENT:%d.%m.%Y}"
            )
            async with database.session_context() as session:
                now = datetime.now(UTC)
                revision = await record_original_kid(
                    session,
                    workspace_id=workspace,
                    warrant_id=UUID(product["id"]),
                    source_reference=source.SOURCE,
                    document=document,
                    retrieved_at=now,
                    now=now,
                )
                await session.commit()
            stored = await _state(database.engine)
            report = await audit(database, workspace)
            (row,) = report["positions"]
            assert row["position_id"] == UUID(capture["position"]["id"])
            assert row["kid"]["revision_id"] == revision
            assert row["kid"]["terms_id"] == row["terms_id"] == UUID(terms[0]["id"])
            assert row["kid"]["unit"] is row["kid"]["product_currency"] is None
            assert row["kid"]["underlying_isin"] is None
            assert row["underlying_isin"] == source.UNDERLYING_ISIN
            assert "PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS" in row["kid"]["issues"]
            assert row["kid"]["extraction_conflicts"]["product_currency"] == ("CHF", "EUR")
            assert "extracted_text" not in row["kid"]
            assert row["dates"]["product_end_on"] == source.END
            assert row["dates"]["payment_on"] == source.PAYMENT
            assert row["dates"]["terms_date_role"] == "PAYMENT"
            assert row["dates"]["reasons"] == []
            assert row["trading_days"] == []
            assert row["listing_original"]["status"] == "MISSING"
            (listing,) = row["listings"]
            assert listing["mic"] == "XETR" and listing["quotation_currency"] == "EUR"
            assert listing["day_calendar"]["status"] == "MISSING"
            assert listing["session_calendar"]["status"] == "MISSING"
            assert row["historical_scale_document"]["status"] == "MISSING"
            private = await audit(database, workspace, include_text=True)
            excerpts = private["positions"][0]["kid"].pop("extracted_text")
            assert "Währung des Produkts: CHF" in excerpts["spans"][0]["text"]
            assert private["positions"] == report["positions"]
            assert await _state(database.engine) == stored

    asyncio.run(exercise())
