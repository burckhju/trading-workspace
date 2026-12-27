"""Product/purchase endpoints, discovery, selection and saved quotes on disposable PostgreSQL."""

import asyncio
import gzip
import hashlib
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

import httpx
import pytest
from sqlalchemy import func, select
from tests.integration.backend.database import test_indicative_entry_postgres as indicative
from tests.integration.backend.test_realized_gross_report_postgres import DECLARATION
from tests.integration.backend.test_trade_capture_safety import BASE, purchase
from tests.integration.backend.test_usd_chf_currency_references import _migrate, _product_payload

from app.core.config import Settings
from app.features.market_data.domain.gettex_sessions import gettex_closed_day_last_session_close
from app.features.market_data.persistence.models import (
    WarrantProviderMappingModel,
    WarrantQuoteObservationModel,
)
from app.features.market_data.service.gettex_discovery import discover_gettex_route
from app.features.position_monitoring.domain.indicative_policy import V2_POLICY
from app.features.product.persistence.models import GettexSetupRequestModel, WarrantListingModel
from app.main import create_application
from app.providers.gettex_delayed import adapter
from app.providers.gettex_delayed.parser import parse_file_window
from app.providers.product_review_documents import kid_url

indicative_database = indicative.indicative_database
forbid_outbound_http = indicative.forbid_outbound_http
SYNTHETIC_ISINS = ("DE000SYN0013", "DE000SYN0021")


async def create_position(
    client, product_fields, issuer_name, isin, *, setup_reason="GETTEX_ROUTE_SETUP_DISABLED"
):
    issuer = await client.post(
        "/api/v1/market-reference-data/issuers",
        json={"legal_name": issuer_name, "display_name": issuer_name},
    )
    assert issuer.status_code == 201, issuer.text
    response = await client.post(
        "/api/v1/warrants",
        json={**product_fields, "issuer_id": issuer.json()["id"], "isin": isin},
    )
    assert response.status_code == 201, response.text
    product_id = response.json()["id"]
    # The product owner can show the pending route before a position even exists.
    detail = await client.get(
        "/api/v1/market-data/warrants/quote-coverage", params={"warrant_id": product_id}
    )
    assert detail.status_code == 200, detail.text
    (row,) = detail.json()["items"]
    assert (row["warrant_id"], row["coverage"], row["routes"]) == (
        product_id,
        "NO_USABLE_ROUTE",
        [],
    )
    assert setup_reason in row["discovery_reasons"]
    captured = await client.post(
        BASE + "/purchases/external",
        json={
            **purchase(product_id, day=(datetime.now(UTC).date() - timedelta(days=10)).isoformat()),
            "currency_confirmation": DECLARATION,
        },
    )
    assert captured.status_code == 201, captured.text
    return product_id, captured.json()


async def coverage(client):
    response = await client.get("/api/v1/market-data/positions/quote-coverage")
    assert response.status_code == 200, response.text
    return {row["isin"]: row for row in response.json()["items"]}


@pytest.mark.parametrize("select_position_sources", [False, True], ids=["product", "position"])
@pytest.mark.parametrize("initial_gettex_switch", [None, False], ids=["unset", "disabled"])
def test_saved_warrants_resume_after_opt_in_and_source_failure_and_hsbc_review_stays_blocked(
    indicative_database, monkeypatch, select_position_sources, initial_gettex_switch
):
    _migrate(indicative_database, "head")

    async def exercise():
        settings = Settings(
            environment="test",
            database_url=indicative_database,
            market_data={
                "gettex_delayed": {
                    "enabled": True,
                    "private_use_confirmed": True,
                    "fallback_windows": 1,
                },
                "refresh": {
                    "enabled": True,
                    "auto_configure": False,
                    "auto_configure_gettex": initial_gettex_switch,
                    "auto_select_position_sources": select_position_sources,
                    "request_spacing_seconds": 1,
                },
            },
        )
        creating_app = create_application(settings)
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=creating_app), base_url="http://test"
            ) as client:
                product_fields = await _product_payload(client)
                scopes = [
                    await create_position(
                        client,
                        product_fields,
                        issuer,
                        isin,
                        setup_reason="GETTEX_AUTOMATION_DISABLED",
                    )
                    for issuer, isin in zip(
                        ("BNP Paribas Synthetic", "HSBC Synthetic"), SYNTHETIC_ISINS, strict=True
                    )
                ]
                assert {row["source_health"] for row in (await coverage(client)).values()} == {
                    "NO_VERIFIED_QUOTE_SOURCE"
                }
                # The requests already exist while only gettex automation is disabled.
                expected_requests = {
                    (UUID(product_id), isin)
                    for (product_id, _), isin in zip(scopes, SYNTHETIC_ISINS, strict=True)
                }
                for _ in range(2):
                    await creating_app.state.market_data_refresh.run_once()
                    response = await client.get("/api/v1/market-data/refresh/status")
                    assert response.status_code == 200, response.text
                    status = response.json()
                    assert status["enabled"] is True
                    assert status["settings"]["auto_configure"] is False
                    assert status["settings"]["gettex_setup_enabled"] is False
                    assert not any(
                        job["job"].startswith("GETTEX_MAPPING:") for job in status["jobs"]
                    )
                    async with creating_app.state.container.database.session_context() as session:
                        pending = await session.execute(
                            select(GettexSetupRequestModel.warrant_id, GettexSetupRequestModel.isin)
                        )
                        assert set(pending) == expected_requests
                        assert not await session.scalar(select(WarrantProviderMappingModel.id))
                        assert not await session.scalar(
                            select(WarrantQuoteObservationModel.payload)
                        )
        finally:
            await creating_app.state.container.close()

        # A backend restart loads only the gettex opt-in. No product input is repeated.
        enabled_settings = settings.model_copy(deep=True)
        enabled_settings.market_data.refresh.auto_configure_gettex = True
        app = create_application(enabled_settings)
        runtime = app.state.market_data_refresh
        container = app.state.container
        requests = []
        served_files = {}
        available = False
        clock = 1_000.0
        runtime.timer = lambda: clock
        monkeypatch.setattr(adapter, "monotonic", lambda: clock)

        # Keep both passes in the same published quarter even across a wall-clock boundary.
        sample_at = datetime.now(UTC)
        last_session_close = gettex_closed_day_last_session_close(sample_at)
        file_names = container.gettex._candidate_file_names
        monkeypatch.setattr(
            container.gettex, "_candidate_file_names", lambda _at, mic: file_names(sample_at, mic)
        )

        def respond(request):
            assert request.url.host == "erdk.bayerische-boerse.de"
            name = request.url.path.split("/")[-1]
            window = parse_file_window(name)
            requests.append(window.mic)
            if not available:
                return httpx.Response(503)
            row_time = (window.ends_at - timedelta(seconds=2)).strftime("%H:%M:%S.%f")
            rows = "".join(f"{isin},{row_time},EUR,1.20,10,1.25,20\n" for isin in SYNTHETIC_ISINS)
            # A different valid product in the other venue's fully scanned file.
            if window.mic == "MUNC":
                rows = f"DE000SYN0039,{row_time},EUR,2.00,10,2.05,20\n"
            content = gzip.compress(rows.encode())
            served_files[window.mic] = (name, hashlib.sha256(content).hexdigest())
            return httpx.Response(200, content=content)

        try:
            async with (
                httpx.AsyncClient(transport=httpx.MockTransport(respond)) as feed,
                httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app), base_url="http://test"
                ) as client,
            ):
                status_response = await client.get("/api/v1/market-data/refresh/status")
                assert status_response.status_code == 200, status_response.text
                enabled = status_response.json()["settings"]
                assert enabled["auto_configure"] is False
                assert enabled["auto_configure_gettex"] is enabled["gettex_setup_enabled"] is True
                for product_id, _ in scopes:
                    detail = await client.get(
                        "/api/v1/market-data/warrants/quote-coverage",
                        params={"warrant_id": product_id},
                    )
                    assert detail.status_code == 200, detail.text
                    (product,) = detail.json()["items"]
                    assert product["coverage"] == "NO_USABLE_ROUTE"
                    assert product["refresh_status"] == "NOT_SCHEDULED"
                    assert "GETTEX_ROUTE_SETUP_PENDING" in product["discovery_reasons"]
                with monkeypatch.context() as patch:
                    patch.setattr(container.gettex, "_client", feed)
                    await runtime.run_once()
                    assert requests == ["MUND"]
                    assert not any(
                        key.startswith(
                            ("FRANKFURT_MAPPING:", "VONTOBEL_MAPPING:", "EODHD_MAPPING:")
                        )
                        for key in runtime.jobs
                    )
                    # One upstream HTTP 503; the other products reuse the shared
                    # scan cooldown, rather than retrying or claiming no listing.
                    statuses = []
                    for (product_id, _), isin in zip(scopes, SYNTHETIC_ISINS, strict=True):
                        job = runtime.jobs[f"GETTEX_MAPPING:{product_id}:{isin}"]
                        status = job["status"]
                        statuses.append(status)
                        assert job["checked_at"] and job["next_run_at"] > job["checked_at"]
                        detail = await client.get(
                            "/api/v1/market-data/warrants/quote-coverage",
                            params={"warrant_id": product_id},
                        )
                        assert detail.status_code == 200, detail.text
                        reasons = detail.json()["items"][0]["discovery_reasons"]
                        outage = "GETTEX_DELAYED_UPSTREAM_UNAVAILABLE"
                        if status == "ERROR":
                            assert reasons == [outage]
                            assert job["reason"] == outage
                        else:
                            # The other product waited locally after HTTP 503.
                            # No second request or HTTP 429 was observed.
                            assert reasons == ["GETTEX_DELAYED_REQUEST_THROTTLED", outage]
                            assert job["cause_reason"] == outage
                            assert job["retry_after_seconds"] == 300
                    assert statuses.count("ERROR") == 1
                    assert statuses.count("DEFERRED") == len(scopes) - 1
                    first = await coverage(client)
                    assert all(
                        row["source_health"] == "NO_VERIFIED_QUOTE_SOURCE" for row in first.values()
                    )
                    await runtime.run_once()
                    assert requests == ["MUND"]  # no tight retry loop
                    available = True
                    clock += 299
                    await runtime.run_once()
                    assert requests == ["MUND"]
                    clock += runtime.settings.discovery_interval_seconds - 299 + 1
                    await runtime.run_once()
                    assert requests == ["MUND", "MUND", "MUNC"]
                    for (product_id, _), isin in zip(scopes, SYNTHETIC_ISINS, strict=True):
                        job = runtime.jobs[f"GETTEX_MAPPING:{product_id}:{isin}"]
                        assert job["status"] == "AVAILABLE"
                        assert job["reason"] == "GETTEX_DISCOVERY_VERIFIED"
                    await runtime.run_once()
                    assert requests == ["MUND", "MUND", "MUNC"]
                # Replaying the acknowledged job (e.g. post-commit restart) must reuse the mapping.
                replay = await discover_gettex_route(
                    container,
                    runtime.workspace_id,
                    UUID(scopes[0][0]),
                    expected_isin=SYNTHETIC_ISINS[0],
                )
                assert replay["status"] == "EXISTING"
                for (product_id, _), isin in zip(scopes, SYNTHETIC_ISINS, strict=True):
                    detail = await client.get(
                        "/api/v1/market-data/warrants/quote-coverage",
                        params={"warrant_id": product_id},
                    )
                    assert detail.status_code == 200, detail.text
                    (product,) = detail.json()["items"]
                    (route,) = product["routes"]
                    # The synthetic feed returns the exact requested file. On a
                    # holiday the adapter now requests the last session, not a
                    # fictitious current-day file. Coverage must remain historical.
                    assert product["coverage"] == (
                        "HISTORICAL_BID_ONLY"
                        if last_session_close is not None
                        else "BID_WITHIN_AGE_BUDGET"
                    )
                    window = parse_file_window(served_files["MUND"][0])
                    assert datetime.fromisoformat(route["observed_at"]) == (
                        window.ends_at - timedelta(seconds=2)
                    )
                    if last_session_close is not None:
                        assert window.ends_at == last_session_close
                        assert route["observation_status"] == "OLDER_BID"
                    assert route["route_reason"] == "ROUTE_IDENTITY_VERIFIED"
                    assert (route["provider_identity"], route["mic"], route["currency"]) == (
                        isin,
                        "MUND",
                        "EUR",
                    )
                    assert Decimal(route["bid"]) == Decimal("1.20")
                    assert route["observed_at"] and route["retrieved_at"]
                    if isin == SYNTHETIC_ISINS[0]:
                        assert route["mapping_id"] == replay["mapping_id"]
                async with container.database.session_context() as session:
                    assert (
                        await session.scalar(select(func.count()).select_from(WarrantListingModel))
                        == 2
                    )
                    mappings = (await session.scalars(select(WarrantProviderMappingModel))).all()
                    assert len(mappings) == 2
                    assert {mapping.provider_symbol for mapping in mappings} == set(SYNTHETIC_ISINS)
                    for mapping in mappings:
                        evidence = mapping.identity_evidence
                        assert (evidence["isin"], evidence["mic"], evidence["currency"]) == (
                            mapping.provider_symbol,
                            "MUND",
                            "EUR",
                        )
                        assert (evidence["file_name"], evidence["sha256"]) == served_files["MUND"]
                        assert (
                            evidence["other_file_name"],
                            evidence["other_sha256"],
                        ) == served_files["MUNC"]
                    assert not await session.scalar(select(GettexSetupRequestModel.warrant_id))
                    # Durable quote storage is a separate proof from the configured mapping.
                    observations = (
                        await session.scalars(select(WarrantQuoteObservationModel))
                    ).all()
                    assert len(observations) == 2
                    assert {row.warrant_listing_id for row in observations} == {
                        mapping.warrant_listing_id for mapping in mappings
                    }
                    assert {row.provider for row in observations} == {"GETTEX_DELAYED"}
                report = await coverage(client)
                if not select_position_sources:
                    for isin in SYNTHETIC_ISINS:
                        assert report[isin]["source_health"] == "NO_VERIFIED_QUOTE_SOURCE"
                        assert report[isin]["mapping_id"] is None
                    return

                assert replay["mapping_id"] == report[SYNTHETIC_ISINS[0]]["mapping_id"]
                for isin in SYNTHETIC_ISINS:
                    row = report[isin]
                    assert row["source_health"] == (
                        "LAST_AVAILABLE" if last_session_close is not None else "FRESH_QUOTE"
                    ), row
                    assert (row["selected_provider"], row["mic"], row["currency"]) == (
                        "GETTEX_DELAYED",
                        "MUND",
                        "EUR",
                    )
                    assert Decimal(row["bid"]) == Decimal("1.20")
                    assert row["observed_at"] and row["retrieved_at"]
                _, hsbc = scopes[1]
                assert kid_url("HSBC Synthetic", SYNTHETIC_ISINS[1]) is None
                result = await indicative.evaluate(
                    container.database.engine,
                    {"capture": hsbc},
                    datetime.now(UTC),
                    notifications_enabled=False,
                    policy=V2_POLICY,
                )
                assert result.outcome == "UNAVAILABLE"
                report = await client.get(
                    f"/api/v1/position-monitoring/trades/{hsbc['trade']['id']}/indicative-entry",
                    params={"position_id": hsbc["position"]["id"]},
                )
                assert report.status_code == 200, report.text
                assessment = report.json()["latest_assessment"]
                assert assessment["outcome"] == "UNAVAILABLE"
                assert "PRODUCT_REVIEW_DOCUMENT_MISSING" in assessment["reasons"]
        finally:
            await container.close()

    asyncio.run(exercise())
