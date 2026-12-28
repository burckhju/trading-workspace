"""Synthetic, intercepted exact-ISIN acquisition; no writes or provider activation."""

import hashlib
import json
from contextlib import nullcontext
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import UUID

import httpx
import pytest
from sqlalchemy import func, select
from tests.unit.backend.features.product.test_onboarding import (
    context as original_onboarding_context,
)
from tests.unit.backend.features.product.test_onboarding import synthetic_isin
from tests.unit.backend.providers.product_review_document_fixture import (
    synthetic_kid_pdf,
)

from app.core.config import Settings
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.domain.review_calendars import NYSE_CALENDAR
from app.features.market_data.service.review_calendars import (
    XSTU_DAY_SHA256,
    XSTU_DAY_URL,
    XSTU_DAY_VERSION,
)
from app.features.product.domain.onboarding import (
    OnboardingFact,
    OnboardingListing,
    OnboardingSource,
)
from app.features.product.persistence.models import WarrantModel
from app.features.product.service import onboarding_sources as owner
from app.features.product.service.onboarding import WarrantOnboardingService
from app.features.product.service.onboarding_sources import WarrantOnboardingSources
from app.features.product.service.review_evidence import FACTS
from app.providers.gettex_delayed.adapter import GettexRouteEvidence

WORKSPACE = UUID(int=2101)
ISSUER = UUID(int=2102)
WARRANT = UUID(int=2103)
ISIN = "DE000TEST124"
UNDERLYING_ISIN = "US00SYNTH011"
NOW = datetime(2026, 12, 11, 12, tzinfo=UTC)
BNP_URL = f"https://kid.bnpparibas.com/{ISIN}_DE.pdf"
onboarding_context = original_onboarding_context


def document(*, issuer="BNP Paribas", fields=""):
    return synthetic_kid_pdf(
        f"Basisinformationsblatt Optionsschein {ISIN} Basiswert {UNDERLYING_ISIN}; "
        f"Produktname: Synthetischer Schein; Emittent: {issuer}; WKN: TEST12; "
        "Optionsart: Call; Basispreis: 100 USD; Bezugsverhältnis: 0,1; "
        "Währung des Produkts: EUR; Bewertungstag: 15.01.2027; "
        f"Fälligkeitstag: 20.01.2027; {fields}"
    )


def issuer(name="BNP Paribas", identifier=ISSUER):
    return SimpleNamespace(id=identifier, legal_name=name, is_active=True)


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch):
    request = AsyncMock(side_effect=AssertionError("Unexpected external request"))
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", request)
    yield
    request.assert_not_awaited()


@pytest.fixture
def context(monkeypatch):
    session = SimpleNamespace(
        no_autoflush=nullcontext(),
        scalars=AsyncMock(return_value=[]),
        scalar=AsyncMock(return_value=None),
        commit=AsyncMock(),
        flush=AsyncMock(),
        add=Mock(),
        add_all=Mock(),
        execute=AsyncMock(),
    )
    references = SimpleNamespace(list_active_issuers=AsyncMock(return_value=[issuer()]))
    calendar_reader = AsyncMock(return_value=None)
    monkeypatch.setattr(owner, "read_calendar", calendar_reader)
    requests = []
    payloads = {BNP_URL: document()}

    def handle(request):
        requests.append(request)
        content = payloads.get(str(request.url))
        if isinstance(content, httpx.Response):
            return content
        return httpx.Response(200, content=content) if content else httpx.Response(404)

    def client_factory(**kwargs):
        return httpx.AsyncClient(transport=httpx.MockTransport(handle), **kwargs)

    result = SimpleNamespace(
        session=session,
        references=references,
        requests=requests,
        payloads=payloads,
        client_factory=client_factory,
        calendar_reader=calendar_reader,
    )
    yield result
    session.commit.assert_not_awaited()
    session.flush.assert_not_awaited()
    session.add.assert_not_called()
    session.add_all.assert_not_called()
    session.execute.assert_not_awaited()


def collector(context, *, settings=None, gettex=None, coverage=None, allowed_providers=None):
    return WarrantOnboardingSources(
        context.session,
        settings or Settings(),
        reference_data=context.references,
        gettex=gettex,
        coverage=coverage,
        allowed_providers=allowed_providers,
        client_factory=context.client_factory,
        clock=lambda: NOW,
    )


@pytest.mark.parametrize(
    "provider",
    [
        MarketDataProvider.FRANKFURT_QUOTES,
        MarketDataProvider.VONTOBEL_MARKETS,
        MarketDataProvider.BOERSE_STUTTGART_DELAYED,
        MarketDataProvider.MORGAN_STANLEY,
    ],
)
async def test_disabling_any_existing_quote_source_refreshes_proposal_without_product_write(
    context,
    onboarding_context,
    provider,
):
    coverage = SimpleNamespace(sources=((provider.value, True),))
    permitted = collector(
        context, coverage=coverage, allowed_providers=frozenset({provider})
    ).source_policy
    service = WarrantOnboardingService(
        onboarding_context.session, onboarding_context.sources, source_policy=permitted
    )
    preview = await service.prepare(onboarding_context.workspace, isin=synthetic_isin(1))
    coverage.sources = ((provider.value, False),)
    disabled = collector(context, coverage=coverage, allowed_providers=frozenset()).source_policy
    assert disabled != permitted
    current_service = WarrantOnboardingService(
        onboarding_context.session, onboarding_context.sources, source_policy=disabled
    )
    result = await current_service.confirm(
        onboarding_context.workspace, preview.proposal_id, expected_fingerprint=preview.fingerprint
    )
    assert result.outcome == "REFRESHED"
    assert result.proposal.fingerprint != preview.fingerprint
    assert result.proposal.isin == preview.isin and result.proposal.can_confirm
    assert onboarding_context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 0
    assert onboarding_context.sources.acquisitions[-1] is False
    assert context.requests == []


def test_source_policy_tracks_readiness_gates_order_and_document_consent(context):
    coverage = SimpleNamespace(sources=(("GETTEX_DELAYED", True), ("JPMORGAN", True)))
    settings = Settings()
    original = collector(
        context,
        settings=settings,
        coverage=coverage,
        allowed_providers=frozenset(
            {MarketDataProvider.GETTEX_DELAYED, MarketDataProvider.JPMORGAN}
        ),
    ).source_policy
    assert (
        original
        == collector(
            context,
            settings=settings,
            coverage=coverage,
            allowed_providers=frozenset(
                {MarketDataProvider.JPMORGAN, MarketDataProvider.GETTEX_DELAYED}
            ),
        ).source_policy
    )
    assert (
        original
        != collector(
            context,
            settings=settings,
            coverage=coverage,
            allowed_providers=frozenset({MarketDataProvider.JPMORGAN}),
        ).source_policy
    )
    coverage.sources = tuple(reversed(coverage.sources))
    assert (
        original
        != collector(
            context,
            settings=settings,
            coverage=coverage,
            allowed_providers=frozenset(
                {MarketDataProvider.GETTEX_DELAYED, MarketDataProvider.JPMORGAN}
            ),
        ).source_policy
    )
    before = collector(context, settings=settings).source_policy
    settings.market_data.gettex_delayed.private_use_confirmed = True
    assert collector(context, settings=settings).source_policy != before
    before = collector(context, settings=settings).source_policy
    settings.market_data.jpmorgan.enabled = True
    assert collector(context, settings=settings).source_policy != before


def values(evidence, key):
    return {fact.value for fact in evidence.facts if fact.key == key}


def saved(content, *, retrieved=NOW - timedelta(hours=1), **overrides):
    return SimpleNamespace(
        **{
            "source_reference": BNP_URL,
            "document": content,
            "document_sha256": hashlib.sha256(content).hexdigest(),
            "binding": {"isin": ISIN},
            "retrieved_at": retrieved,
            "facts": {},
            **overrides,
        }
    )


async def test_exact_isin_fetch_produces_source_bound_facts_without_quote_or_execution(
    context,
):
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    assert [str(request.url) for request in context.requests] == [BNP_URL]
    assert values(evidence, "issuer_id") == {str(ISSUER)}
    assert values(evidence, "strike_currency_code") == {"USD"}
    assert values(evidence, "product_currency") == {"EUR"}
    assert values(evidence, "maturity_date") == {"2027-01-15"}
    assert values(evidence, "payment_on") == {"2027-01-20"}
    assert evidence.documents[0].content == context.payloads[BNP_URL]
    assert all(fact.source.sha256 == evidence.documents[0].source.sha256 for fact in evidence.facts)
    assert all(fact.source.reference == BNP_URL for fact in evidence.facts)
    assert not values(evidence, "purchase_price")
    assert not values(evidence, "booking_currency")
    assert evidence.readiness.route.state == "OPEN"
    assert evidence.readiness.bid.state == "OPEN"
    assert evidence.readiness.cost_comparison.state == "OPEN"


async def test_passive_snapshot_never_fetches_documents_or_probes_gettex(context):
    context.session.scalars.return_value = [saved(document())]
    gettex = SimpleNamespace(discover_route=AsyncMock())
    settings = Settings(
        market_data={"gettex_delayed": {"enabled": True, "private_use_confirmed": True}}
    )
    evidence = await collector(context, settings=settings, gettex=gettex).collect(
        WORKSPACE, ISIN, acquire=False
    )
    assert values(evidence, "display_name") == {"Synthetischer Schein"}
    assert context.requests == []
    gettex.discover_route.assert_not_awaited()
    query = context.session.scalars.call_args.args[0]
    assert ISIN in query.compile().params.values()
    assert WORKSPACE in query.compile().params.values()


async def test_recent_saved_original_reuses_its_receipt_time_and_hash(context):
    received = NOW - timedelta(hours=3)
    content = document()
    context.session.scalars.return_value = [saved(content, retrieved=received)]
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    assert context.requests == []
    assert evidence.documents[0].source.observed_at == received
    assert evidence.documents[0].source.sha256 == hashlib.sha256(content).hexdigest()


def pending_payment(content):
    source = OnboardingSource(
        "OFFICIAL_KID",
        BNP_URL,
        "Original A",
        NOW - timedelta(days=2),
        hashlib.sha256(content).hexdigest(),
    )
    other = OnboardingSource(
        "OFFICIAL_KID",
        "https://kid.sgmarkets.com/synthetic-original",
        "Original B",
        NOW - timedelta(days=2),
        "b" * 64,
    )
    return FACTS.dump_python(
        replace(
            owner.extract_kid(content, isin=ISIN, source_url=BNP_URL),
            review_proposal_id=UUID(int=2401),
            review_proposal_fingerprint="c" * 64,
            review_conflicts=(
                OnboardingFact("payment_on", "2027-01-20", source),
                OnboardingFact("payment_on", "2027-01-21", other),
            ),
        ),
        mode="json",
    )


async def test_passive_later_proposal_preserves_confirmed_cross_source_disagreement(context):
    original = document()
    context.session.scalars.return_value = [saved(original, facts=pending_payment(original))]
    evidence = await collector(context).collect(WORKSPACE, ISIN, acquire=False)
    assert values(evidence, "payment_on") == {"2027-01-20", "2027-01-21"}
    assert context.requests == []
    assert any(fact.source.sha256 == "b" * 64 for fact in evidence.facts)


async def test_fresh_document_releases_only_agreeing_pending_field(context):
    original = document()
    context.session.scalars.return_value = [
        saved(original, retrieved=NOW - timedelta(days=2), facts=pending_payment(original))
    ]
    context.payloads[BNP_URL] = original.replace(b"20.01.2027", b"21.01.2027")
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    assert len(context.requests) == 1
    assert values(evidence, "payment_on") == {"2027-01-21"}


async def test_refresh_replaces_only_the_same_sources_old_snapshot(context):
    old = document(fields="Bezugsverhältnis: 0,01")
    context.session.scalars.return_value = [saved(old, retrieved=NOW - timedelta(days=2))]
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    assert len(context.requests) == 1
    assert len(evidence.documents) == 1
    assert values(evidence, "ratio") == {"0.1"}
    assert evidence.documents[0].source.observed_at == NOW


async def test_document_failure_preserves_retained_original_without_claiming_new_receipt(
    context,
):
    received = NOW - timedelta(days=2)
    context.session.scalars.return_value = [saved(document(), retrieved=received)]
    context.payloads[BNP_URL] = httpx.Response(403, content=b"private transport details")
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    assert values(evidence, "display_name") == {"Synthetischer Schein"}
    assert evidence.documents[0].source.observed_at == received
    assert "PRODUCT_DOCUMENT_ACQUISITION_FAILED" in evidence.issues
    assert all("private" not in issue for issue in evidence.issues)


async def test_duplicate_registry_aliases_do_not_repeat_requests_and_disabled_provider_stays_off(
    context,
):
    context.references.list_active_issuers.return_value = [
        issuer(),
        issuer("BNP Paribas SA", UUID(int=2201)),
        issuer("JPMorgan", UUID(int=2202)),
        issuer("Société Générale", UUID(int=2203)),
        issuer("SG Effekten", UUID(int=2204)),
        issuer("UniCredit", UUID(int=2205)),
        issuer("Unknown", UUID(int=2206)),
    ]
    gettex = SimpleNamespace(discover_route=AsyncMock())
    settings = Settings()
    await collector(context, settings=settings, gettex=gettex).collect(WORKSPACE, ISIN)
    assert len(context.requests) == 3
    assert len({str(request.url) for request in context.requests}) == 3
    assert not any("jpmorgan" in str(request.url) for request in context.requests)
    assert settings.market_data.jpmorgan.enabled is False
    assert settings.market_data.gettex_delayed.enabled is False
    gettex.discover_route.assert_not_awaited()


async def test_at_most_four_existing_official_endpoints_and_never_name_search(context):
    context.references.list_active_issuers.return_value = [
        issuer(name, UUID(int=2250 + index))
        for index, name in enumerate(["BNP Paribas", "JPMorgan", "Société Générale", "UniCredit"])
    ]
    await collector(
        context, settings=Settings(market_data={"jpmorgan": {"enabled": True}})
    ).collect(WORKSPACE, ISIN)
    assert len(context.requests) == 4
    assert all(ISIN in str(request.url) for request in context.requests)


async def test_issuer_family_or_url_does_not_silently_choose_a_registered_legal_entity(
    context,
):
    context.payloads[BNP_URL] = document(issuer="BNP Paribas Emissionsgesellschaft")
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    assert values(evidence, "issuer_name") == {"BNP Paribas Emissionsgesellschaft"}
    assert values(evidence, "issuer_id") == set()


async def test_one_documents_contradictions_are_actual_alternatives_not_missing_fields(
    context,
):
    context.payloads[BNP_URL] = document(fields="Basispreis: 101 USD; Fälligkeitstag: 21.01.2027")
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    assert values(evidence, "strike") == {"100", "101"}
    assert values(evidence, "payment_on") == {"2027-01-20", "2027-01-21"}
    assert "PRODUCT_DOCUMENT_STRIKE_CONFLICT" in evidence.issues
    assert "PRODUCT_DOCUMENT_PAYMENT_CONFLICT" in evidence.issues


async def test_conflicting_official_documents_are_both_preserved(context):
    context.references.list_active_issuers.return_value = [
        issuer(),
        issuer("UniCredit", UUID(int=2301)),
    ]
    other_url = (
        f"https://www.onemarkets.de/content/onemarkets-relaunch/de.pdf?document=KID_DE_{ISIN}.pdf"
    )
    context.payloads[other_url] = document(issuer="UniCredit", fields="Basispreis: 105 USD")
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    assert len(evidence.documents) == 2
    assert values(evidence, "strike") == {"100", "105"}
    assert {item.source.reference for item in evidence.documents} == {
        BNP_URL,
        other_url,
    }


async def test_missing_bid_only_leaves_quote_readiness_open(context):
    gettex = SimpleNamespace(discover_route=AsyncMock(return_value="GETTEX_DISCOVERY_MISSING_BID"))
    settings = Settings(
        market_data={"gettex_delayed": {"enabled": True, "private_use_confirmed": True}}
    )
    evidence = await collector(context, settings=settings, gettex=gettex).collect(WORKSPACE, ISIN)
    assert values(evidence, "display_name") == {"Synthetischer Schein"}
    assert values(evidence, "strike") == {"100"}
    assert "GETTEX_DISCOVERY_MISSING_BID" in evidence.issues
    assert evidence.readiness.bid.state == evidence.readiness.cost_comparison.state == "OPEN"


def route_evidence(**changes):
    return GettexRouteEvidence(
        **{
            "isin": ISIN,
            "mic": "MUND",
            "currency": "EUR",
            "file_name": "synthetic-MUND.gz",
            "sha256": "a" * 64,
            "other_file_name": "synthetic-MUNC.gz",
            "other_sha256": "b" * 64,
            "row_time_utc": (NOW - timedelta(minutes=15)).isoformat(),
            **changes,
        }
    )


async def test_gettex_route_evidence_keeps_both_originals_but_does_not_claim_usable_bid(
    context,
):
    gettex = SimpleNamespace(discover_route=AsyncMock(return_value=route_evidence()))
    settings = Settings(
        market_data={"gettex_delayed": {"enabled": True, "private_use_confirmed": True}}
    )
    evidence = await collector(context, settings=settings, gettex=gettex).collect(WORKSPACE, ISIN)
    assert evidence.listings[0].venue_mic == "MUND"
    assert evidence.listings[0].quotation_currency == "EUR"
    assert evidence.readiness.route.state == "CONFIRMED"
    assert evidence.readiness.bid.state == "OPEN"
    assert evidence.readiness.cost_comparison.state == "OPEN"
    proof = json.loads(next(iter(values(evidence, "quote_route_evidence"))))
    assert proof["sha256"] == "a" * 64
    assert proof["other_sha256"] == "b" * 64
    assert not values(evidence, "reference_venue_mic")
    assert not values(evidence, "price_unit")
    assert not values(evidence, "exit_venue_mic")


@pytest.mark.parametrize(
    "changes", [{"isin": UNDERLYING_ISIN}, {"mic": "XSTU"}, {"currency": "???"}]
)
async def test_foreign_or_unverified_discovery_result_cannot_create_a_listing(context, changes):
    gettex = SimpleNamespace(discover_route=AsyncMock(return_value=route_evidence(**changes)))
    settings = Settings(
        market_data={"gettex_delayed": {"enabled": True, "private_use_confirmed": True}}
    )
    evidence = await collector(context, settings=settings, gettex=gettex).collect(WORKSPACE, ISIN)
    assert evidence.listings == ()
    assert "GETTEX_DISCOVERY_EVIDENCE_MISMATCH" in evidence.issues


async def test_existing_confirmed_manual_route_is_read_without_discovery_or_selection(
    context,
):
    context.session.scalar.return_value = WARRANT
    coverage = SimpleNamespace(
        report=AsyncMock(
            return_value=SimpleNamespace(
                assessed_at=NOW,
                items=[
                    SimpleNamespace(
                        warrant_id=WARRANT,
                        isin=ISIN,
                        routes=[
                            SimpleNamespace(
                                configured=True,
                                route_reason="ROUTE_IDENTITY_VERIFIED",
                                mapping_id=UUID(int=2401),
                                listing_id=UUID(int=2402),
                                provider="GETTEX_DELAYED",
                                mic="MUND",
                                currency="EUR",
                                validated_at=NOW - timedelta(days=1),
                                observation_status="BID_WITHIN_AGE_BUDGET",
                            )
                        ],
                    )
                ],
            )
        )
    )
    gettex = SimpleNamespace(discover_route=AsyncMock())
    evidence = await collector(context, coverage=coverage, gettex=gettex).collect(WORKSPACE, ISIN)
    assert evidence.readiness.route.state == evidence.readiness.bid.state == "CONFIRMED"
    assert evidence.readiness.cost_comparison.state == "OPEN"
    assert evidence.listings[0].source.reference == f"market-data:mapping:{UUID(int=2401)}"
    gettex.discover_route.assert_not_awaited()


@pytest.mark.parametrize("isin", ["", ISIN.lower(), "DE000TEST120", f" {ISIN}"])
async def test_noncanonical_isin_is_rejected_before_sources_are_accessed(context, isin):
    with pytest.raises(ValueError, match="PRODUCT_ONBOARDING_ISIN_INVALID"):
        await collector(context).collect(WORKSPACE, isin)
    context.references.list_active_issuers.assert_not_awaited()
    assert context.requests == []


def retained_calendar(*, mic="XNYS", **overrides):
    return SimpleNamespace(
        **{
            "source_version": NYSE_CALENDAR.source_version if mic == "XNYS" else XSTU_DAY_VERSION,
            "venue_mic": mic,
            "recorded_at": NOW - timedelta(days=10),
            "payload": {
                "precision": "DAY_ONLY" if mic == "XSTU" else "SCHEDULE",
                "verification": "SYNTHETIC_RETAINED_READ",
                "sources": [
                    {"url": url, "sha256": digest}
                    for url, digest in (
                        NYSE_CALENDAR.sources
                        if mic == "XNYS"
                        else ((XSTU_DAY_URL, XSTU_DAY_SHA256),)
                    )
                ],
            },
            **overrides,
        }
    )


async def test_retained_reference_calendar_keeps_every_hash_and_only_its_finite_scope(context):
    context.payloads[BNP_URL] = document(fields="Referenzstelle: New York Stock Exchange")
    row = retained_calendar()
    context.calendar_reader.return_value = row
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    context.calendar_reader.assert_awaited_once_with(
        context.session,
        workspace_id=WORKSPACE,
        source_version=NYSE_CALENDAR.source_version,
        known_at=NOW,
    )
    calendar_facts = [fact for fact in evidence.facts if fact.key == "calendar"]
    assert len(calendar_facts) == 3
    assert {fact.source.sha256 for fact in calendar_facts} == {
        digest for _, digest in NYSE_CALENDAR.sources
    }
    assert {fact.source.observed_at for fact in calendar_facts} == {row.recorded_at}
    proof = json.loads(next(iter(values(evidence, "calendar_evidence"))))
    assert proof["role"] == "REFERENCE_MARKET"
    assert proof["coverage_start"] == "2025-01-01"
    assert proof["coverage_end"] == "2027-12-31"
    assert proof["venue_mic"] == "XNYS"
    assert all("kein aktueller Handelsstatus" in fact.value for fact in calendar_facts)
    assert not values(evidence, "session_open")
    assert not values(evidence, "exit_venue_mic")
    assert len(context.requests) == 1  # Only the existing KID request.


@pytest.mark.parametrize(
    "reference",
    ["", "Referenzstelle: New York Stock Exchange; Maßgebliche Börse: Deutsche Börse Xetra"],
)
async def test_calendar_is_never_bound_from_missing_or_conflicting_reference(context, reference):
    context.payloads[BNP_URL] = document(fields=reference)
    context.calendar_reader.return_value = retained_calendar()
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    context.calendar_reader.assert_not_awaited()
    assert not values(evidence, "calendar")
    assert "PRODUCT_ONBOARDING_CALENDAR_BINDING_UNAVAILABLE" in evidence.issues


async def test_missing_calendar_does_not_remove_document_facts_or_require_input(context):
    context.payloads[BNP_URL] = document(fields="Referenzstelle: New York Stock Exchange")
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    assert values(evidence, "strike") == {"100"}
    assert values(evidence, "reference_venue_mic") == {"XNYS"}
    assert "PRODUCT_ONBOARDING_REFERENCE_MARKET_CALENDAR_UNAVAILABLE" in evidence.issues
    assert not values(evidence, "calendar")


async def test_calendar_integrity_failure_only_leaves_calendar_evidence_open(context):
    context.payloads[BNP_URL] = document(fields="Referenzstelle: New York Stock Exchange")
    context.calendar_reader.side_effect = ValueError("REVIEW_CALENDAR_STORED_INTEGRITY_FAILURE")
    evidence = await collector(context).collect(WORKSPACE, ISIN)
    assert values(evidence, "display_name") == {"Synthetischer Schein"}
    assert "REVIEW_CALENDAR_STORED_INTEGRITY_FAILURE" in evidence.issues
    assert not values(evidence, "calendar")


async def test_passive_xstu_calendar_requires_concrete_listing_and_keeps_day_precision(context):
    context.session.scalars.return_value = [saved(document())]
    context.calendar_reader.return_value = retained_calendar(mic="XSTU")
    sources = collector(context)
    route = owner.OnboardingCheck("CONFIRMED", "Synthetic confirmed route")
    bid = owner.OnboardingCheck("OPEN", "Synthetic missing bid")
    sources._existing_routes = AsyncMock(
        return_value=(
            (
                OnboardingListing(
                    "XSTU", "EUR", OnboardingSource("CONFIRMED_ROUTE", "synthetic", "Test", NOW)
                ),
            ),
            route,
            bid,
        )
    )
    evidence = await sources.collect(WORKSPACE, ISIN, acquire=False)
    context.calendar_reader.assert_awaited_once_with(
        context.session,
        workspace_id=WORKSPACE,
        source_version=XSTU_DAY_VERSION,
        known_at=NOW,
    )
    proof = json.loads(next(iter(values(evidence, "calendar_evidence"))))
    assert proof["role"] == "LISTING"
    assert proof["precision"] == "DAY_ONLY"
    assert proof["coverage_end"] == "2026-12-31"
    assert "keine Tageszeiten" in next(iter(values(evidence, "calendar")))
    assert not values(evidence, "reference_venue_mic")
    assert not values(evidence, "last_trading_on")
    assert not values(evidence, "exit_venue_mic")
    assert context.requests == []


async def test_known_issuer_dz_route_does_not_displace_speculative_sources(context):
    context.references.list_active_issuers.return_value = [
        issuer("DZ BANK AG", UUID(int=2108)),
        issuer(),
    ]
    await collector(context).collect(WORKSPACE, ISIN)
    assert [str(request.url) for request in context.requests] == [BNP_URL]
