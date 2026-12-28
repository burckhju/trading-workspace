"""Read exact-ISIN originals using existing owners and authorized transports.

No product, mapping, evidence revision, provider setting or execution is changed
here. The caller retains originals in the review proposal until confirmation.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import unicodedata
from collections.abc import Callable, Sequence
from contextlib import suppress
from datetime import UTC, date, datetime, timedelta
from typing import Protocol
from uuid import UUID

import httpx
from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.features.market.contracts import is_canonical_isin
from app.features.market.service.reference_data_service import ReferenceDataService
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.domain.review_calendars import NYSE_CALENDAR
from app.features.market_data.service.errors import MarketDataError
from app.features.market_data.service.quote_coverage import QuoteCoverageService
from app.features.market_data.service.review_calendars import (
    XSTU_DAY_SHA256,
    XSTU_DAY_URL,
    XSTU_DAY_VERSION,
    read_calendar,
)
from app.features.product.domain.onboarding import (
    OnboardingCheck,
    OnboardingDocument,
    OnboardingEvidence,
    OnboardingFact,
    OnboardingListing,
    OnboardingReadiness,
    OnboardingSource,
)
from app.features.product.domain.review_evidence import ExtractedProductFacts
from app.features.product.persistence.models import WarrantModel
from app.features.product.persistence.review_evidence import ProductReviewDocumentModel
from app.features.product.service.review_document_conflicts import advance_review_conflicts
from app.providers.gettex_delayed.adapter import GettexRouteEvidence
from app.providers.product_review_documents import (
    extract_kid,
    fetch_original,
    kid_source_matches,
    kid_url,
)

logger = logging.getLogger(__name__)


class GettexRouteDiscovery(Protocol):
    """The process-wide existing adapter; discovery itself does not write mappings."""

    async def discover_route(
        self,
        workspace_id: UUID,
        isin: str,
        *,
        as_of: datetime,
        discovery_isins: frozenset[str],
    ) -> GettexRouteEvidence | str: ...


class _Issuer(Protocol):
    id: UUID
    legal_name: str
    is_active: bool


def _now() -> datetime:
    return datetime.now(UTC)


def _name(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _problem(error: Exception, fallback: str) -> str:
    value = str(error)
    return value if re.fullmatch(r"[A-Z][A-Z0-9_]{3,100}", value) else fallback


def _as_text(value: object) -> str:
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _facts(
    facts: ExtractedProductFacts,
    source: OnboardingSource,
    issuers: Sequence[_Issuer],
) -> tuple[OnboardingFact, ...]:
    values = {
        "display_name": facts.display_name,
        "wkn": facts.wkn,
        "issuer_name": facts.issuer_name,
        "underlying_isin": facts.underlying_isin,
        "underlying_name": facts.underlying_name,
        "underlying_currency": facts.underlying_currency,
        "option_direction": facts.option_direction,
        "strike": facts.strike,
        "strike_currency_code": facts.strike_currency_code,
        "ratio": facts.ratio,
        "maturity_date": facts.product_end_on,
        "product_currency": facts.currency,
        "price_unit": facts.unit,
        "reference_venue_mic": facts.reference_venue_mic,
        "product_end_on": facts.product_end_on,
        "product_end_basis": facts.product_end_basis,
        "payment_on": facts.payment_on,
        "payment_qualifier": facts.payment_qualifier,
        "last_trading_on": facts.last_trading_on,
        "last_trading_venue_mic": facts.last_trading_venue_mic,
    }
    result = [
        OnboardingFact(key, _as_text(value), source)
        for key, value in values.items()
        if value is not None
    ]
    for key, alternatives in facts.field_conflicts:
        for value in alternatives:
            if key in {"product_end_on", "payment_on", "last_trading_on"}:
                # Preserve an invalid printed alternative as a visible conflict.
                with suppress(ValueError):
                    value = datetime.strptime(value, "%d.%m.%Y").date().isoformat()
            result.append(OnboardingFact(key, value, source))
            if key == "product_end_on":
                result.append(OnboardingFact("maturity_date", value, source))
    issuer_names = {fact.value for fact in result if fact.key == "issuer_name"}
    for printed_name in sorted(issuer_names):
        matches = [
            issuer
            for issuer in issuers
            if _name(issuer.legal_name) == _name(printed_name)
            and kid_source_matches(issuer.legal_name, facts.isin, source.reference)
        ]
        if len(matches) == 1:
            result.append(OnboardingFact("issuer_id", str(matches[0].id), source))
    return tuple(result)


class WarrantOnboardingSources:
    """One read-only collector for both user-entered and imported exact ISINs.

    The four supported KID routes already exist in product_review_documents.
    Fetches are bounded to one request per registered supported source and reuse
    a retained original for 24 hours, matching the existing readiness budget.
    Disabling a quote provider never enables its transport as a side effect.
    """

    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        *,
        reference_data: ReferenceDataService,
        gettex: GettexRouteDiscovery | None = None,
        coverage: QuoteCoverageService | None = None,
        allowed_providers: frozenset[MarketDataProvider] | None = None,
        client_factory: Callable[..., httpx.AsyncClient] = httpx.AsyncClient,
        clock: Callable[[], datetime] = _now,
    ) -> None:
        self._session = session
        self._settings = settings
        self._references = reference_data
        self._gettex = gettex
        self._coverage = coverage
        self._allowed_providers = allowed_providers
        self._client_factory = client_factory
        self._clock = clock

    @property
    def source_policy(self) -> str:
        """Fingerprint existing source permissions without credentials or new policy.

        Coverage describes configured adapters in their existing priority order;
        the injected public eligibility result also captures schema/readiness gates.
        Both belong to the review basis, independently of volatile market prices.
        """
        configuration = self._settings.market_data
        material = {
            "gettex_enabled": configuration.gettex_delayed.enabled,
            "gettex_private_use_confirmed": configuration.gettex_delayed.private_use_confirmed,
            "jpmorgan_documents_enabled": configuration.jpmorgan.enabled,
            "configured_quote_sources": self._coverage.sources if self._coverage else (),
            "allowed_quote_providers": (
                sorted(provider.value for provider in self._allowed_providers)
                if self._allowed_providers is not None
                else None
            ),
        }
        digest = hashlib.sha256(
            json.dumps(material, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return f"existing-allowed-sources-v2:{digest}"

    async def collect(
        self, workspace_id: UUID, isin: str, *, acquire: bool = True
    ) -> OnboardingEvidence:
        if not is_canonical_isin(isin):
            raise ValueError("PRODUCT_ONBOARDING_ISIN_INVALID")
        now = self._clock()
        if now.utcoffset() is None:
            raise ValueError("PRODUCT_ONBOARDING_CLOCK_INVALID")
        with self._session.no_autoflush:
            issuers = await self._references.list_active_issuers()
            stored, unresolved, issues = await self._stored_documents(workspace_id, isin, now)
        documents = {item.source.reference: item for item in stored}
        if acquire:
            urls = sorted(
                {
                    url
                    for issuer in issuers
                    if (url := kid_url(issuer.legal_name, isin, speculative=True)) is not None
                    and self._document_enabled(url)
                }
            )[:4]
            due = [
                url
                for url in urls
                if url not in documents
                or now - documents[url].source.observed_at >= timedelta(hours=24)
            ]
            if due:
                async with self._client_factory(
                    timeout=15.0,
                    follow_redirects=False,
                    headers={"User-Agent": "trading-workspace-document-review/1"},
                ) as client:
                    results = await asyncio.gather(*(self._fetch(client, url, isin) for url in due))
                for result in results:
                    if isinstance(result, str):
                        issues.append(result)
                    else:
                        documents[result.source.reference] = result
        facts: list[OnboardingFact] = []
        accepted: list[OnboardingDocument] = []
        for document in documents.values():
            try:
                parsed = extract_kid(
                    document.content, isin=isin, source_url=document.source.reference
                )
            except Exception as error:
                issues.append(_problem(error, "PRODUCT_DOCUMENT_PARSE_FAILED"))
                continue
            accepted.append(document)
            facts.extend(_facts(parsed, document.source, issuers))
            facts.extend(
                advance_review_conflicts(
                    unresolved.get(document.source.reference, ()), parsed, document.source
                )
            )
            issues.extend(parsed.issues)
        listings, route, bid = await self._existing_routes(workspace_id, isin, now)
        if acquire and not listings:
            candidate, problem = await self._discover_gettex(workspace_id, isin, now)
            if problem is not None:
                issues.append(problem)
            if candidate is not None:
                source = OnboardingSource(
                    kind="OFFICIAL_GETTEX_ROUTE",
                    reference=(
                        f"{self._settings.market_data.gettex_delayed.base_url.rstrip('/')}"
                        f"/{candidate.file_name}"
                    ),
                    label="gettex-Originaldatei: exakte ISIN, Handelsplatz und Notierungswährung",
                    observed_at=datetime.fromisoformat(candidate.row_time_utc),
                    sha256=candidate.sha256,
                )
                listings += (OnboardingListing(candidate.mic, candidate.currency, source),)
                # The companion file proves absence at the other MIC. Preserve
                # both original hashes rather than reducing this to a URL hint.
                facts.append(
                    OnboardingFact(
                        "quote_route_evidence",
                        json.dumps(candidate.payload(), sort_keys=True),
                        source,
                    )
                )
                route = OnboardingCheck(
                    "CONFIRMED",
                    "Kursweg durch gettex-Originaldateien belegt; Einrichtung nach Bestätigung.",
                )
        calendar_facts, calendar_issues = await self._calendars(workspace_id, facts, listings, now)
        facts.extend(calendar_facts)
        issues.extend(calendar_issues)
        if not accepted:
            issues.append("PRODUCT_ONBOARDING_DOCUMENT_UNAVAILABLE")
        return OnboardingEvidence(
            facts=tuple(facts),
            documents=tuple(accepted),
            listings=listings,
            issues=tuple(dict.fromkeys(issues)),
            readiness=OnboardingReadiness(
                route,
                bid,
                OnboardingCheck(
                    "OPEN",
                    "Der Einstandsvergleich benötigt die tatsächliche bestätigte Kaufbuchung "
                    "und die dazu passenden Produkt-, Währungs- und Kursbelege.",
                ),
            ),
        )

    def _document_enabled(self, url: str) -> bool:
        # This source has an explicit existing provider switch. The other three
        # public KID paths have no quote adapter or activation flag to alter.
        return (
            "www.jpmorgan-key-information-documents.com" not in url
            or self._settings.market_data.jpmorgan.enabled
        )

    async def _stored_documents(
        self, workspace_id: UUID, isin: str, now: datetime
    ) -> tuple[tuple[OnboardingDocument, ...], dict[str, tuple[OnboardingFact, ...]], list[str]]:
        rows = list(
            await self._session.scalars(
                select(ProductReviewDocumentModel)
                .join(
                    WarrantModel,
                    WarrantModel.id == ProductReviewDocumentModel.warrant_id,
                )
                .where(
                    WarrantModel.workspace_id == workspace_id,
                    WarrantModel.isin == isin,
                    ProductReviewDocumentModel.workspace_id == workspace_id,
                    ProductReviewDocumentModel.kind == "KID",
                    ProductReviewDocumentModel.recorded_at <= now,
                )
                .order_by(ProductReviewDocumentModel.revision_number.desc())
            )
        )
        seen: set[str] = set()
        result: list[OnboardingDocument] = []
        unresolved: dict[str, tuple[OnboardingFact, ...]] = {}
        issues: list[str] = []
        for row in rows:
            if row.source_reference in seen:
                continue
            seen.add(row.source_reference)
            if (
                row.binding.get("isin") != isin
                or hashlib.sha256(row.document).hexdigest() != row.document_sha256
                or row.retrieved_at.utcoffset() is None
                or row.retrieved_at > now
            ):
                issues.append("PRODUCT_REVIEW_DOCUMENT_CORRUPT")
                continue
            if row.facts.get("review_conflicts"):
                try:
                    parsed = TypeAdapter(ExtractedProductFacts).validate_python(row.facts)
                    if (
                        parsed.isin != isin
                        or parsed.review_proposal_id is None
                        or parsed.review_proposal_fingerprint is None
                    ):
                        raise ValueError("PRODUCT_REVIEW_DOCUMENT_CORRUPT")
                    unresolved[row.source_reference] = parsed.review_conflicts
                except ValueError:
                    issues.append("PRODUCT_REVIEW_DOCUMENT_CORRUPT")
                    continue
            result.append(
                OnboardingDocument(
                    OnboardingSource(
                        "OFFICIAL_KID",
                        row.source_reference,
                        "Gespeichertes Emittenten-Originaldokument",
                        row.retrieved_at,
                        row.document_sha256,
                    ),
                    row.document,
                )
            )
        return tuple(result), unresolved, issues

    async def _fetch(
        self, client: httpx.AsyncClient, url: str, isin: str
    ) -> OnboardingDocument | str:
        try:
            async with asyncio.timeout(20):
                content = await fetch_original(client, url)
                extract_kid(content, isin=isin, source_url=url)
            return OnboardingDocument(
                OnboardingSource(
                    "OFFICIAL_KID",
                    url,
                    "Offizielles Emittenten-Basisinformationsblatt",
                    self._clock(),
                    hashlib.sha256(content).hexdigest(),
                ),
                content,
            )
        except Exception as error:
            # A public document is an untrusted transport boundary. No exception
            # body, query payload or provider login detail reaches the preview.
            logger.info("product_onboarding_document_unavailable", extra={"isin": isin})
            return _problem(error, "PRODUCT_DOCUMENT_ACQUISITION_FAILED")

    async def _discover_gettex(
        self, workspace_id: UUID, isin: str, now: datetime
    ) -> tuple[GettexRouteEvidence | None, str | None]:
        settings = self._settings.market_data.gettex_delayed
        if not settings.enabled or not settings.private_use_confirmed or self._gettex is None:
            return None, "GETTEX_DISCOVERY_DISABLED"
        try:
            async with asyncio.timeout(20):
                result = await self._gettex.discover_route(
                    workspace_id, isin, as_of=now, discovery_isins=frozenset({isin})
                )
        except (MarketDataError, httpx.HTTPError, TimeoutError, ValueError) as error:
            return None, _problem(error, "GETTEX_DISCOVERY_SOURCE_ERROR")
        if isinstance(result, str):
            return None, result
        try:
            observed = datetime.fromisoformat(result.row_time_utc)
        except ValueError:
            return None, "GETTEX_DISCOVERY_EVIDENCE_MISMATCH"
        if (
            result.isin != isin
            or result.mic not in {"MUND", "MUNC"}
            or re.fullmatch(r"[A-Z]{3}", result.currency) is None
            or observed.utcoffset() is None
            or observed > now
        ):
            return None, "GETTEX_DISCOVERY_EVIDENCE_MISMATCH"
        return result, None

    async def _existing_routes(
        self, workspace_id: UUID, isin: str, now: datetime
    ) -> tuple[tuple[OnboardingListing, ...], OnboardingCheck, OnboardingCheck]:
        route = OnboardingCheck("OPEN", "Noch kein bestätigter Kursweg vorhanden.")
        bid = OnboardingCheck(
            "OPEN",
            "Noch kein für die Kursanzeige geeigneter gespeicherter Geldkurs belegt.",
        )
        if self._coverage is None:
            return (), route, bid
        with self._session.no_autoflush:
            warrant_id = await self._session.scalar(
                select(WarrantModel.id).where(
                    WarrantModel.workspace_id == workspace_id, WarrantModel.isin == isin
                )
            )
        if warrant_id is None:
            return (), route, bid
        report = await self._coverage.report(workspace_id, {}, as_of=now, warrant_id=warrant_id)
        listings: list[OnboardingListing] = []
        for product in report.items:
            if product.warrant_id != warrant_id or product.isin != isin:
                continue
            for item in product.routes:
                if not item.configured or item.route_reason != "ROUTE_IDENTITY_VERIFIED":
                    continue
                source = OnboardingSource(
                    "CONFIRMED_ROUTE",
                    f"market-data:mapping:{item.mapping_id or item.listing_id}",
                    f"Bestätigte Kurszuordnung ({item.provider})",
                    item.validated_at or report.assessed_at,
                )
                listings.append(OnboardingListing(item.mic, item.currency, source))
                route = OnboardingCheck("CONFIRMED", "Gespeicherter Kursweg ist bestätigt.")
                if item.observation_status == "BID_WITHIN_AGE_BUDGET":
                    bid = OnboardingCheck(
                        "CONFIRMED",
                        "Gespeicherter Geldkurs innerhalb des bestehenden Anzeige-Altersbudgets; "
                        "die Eignung für den Einstandsvergleich wird getrennt geprüft.",
                    )
        return tuple(listings), route, bid

    async def _calendars(
        self,
        workspace_id: UUID,
        facts: Sequence[OnboardingFact],
        listings: tuple[OnboardingListing, ...],
        now: datetime,
    ) -> tuple[list[OnboardingFact], list[str]]:
        """Expose retained finite calendar scope; never acquire or infer sessions."""
        scopes = []
        references = {fact.value for fact in facts if fact.key == "reference_venue_mic"}
        if references == {"XNYS"}:
            scopes.append(
                (
                    NYSE_CALENDAR.source_version,
                    "XNYS",
                    "REFERENCE_MARKET",
                    NYSE_CALENDAR.binding.valid_from.isoformat(),
                    NYSE_CALENDAR.binding.valid_through.isoformat(),
                    "CORE_CASH_EQUITIES_SCHEDULE",
                    NYSE_CALENDAR.sources,
                    "Referenzmarkt XNYS: 01.01.2025 bis 31.12.2027, Aktien-Kernhandel "
                    "(America/New_York); veröffentlichter Kalender, kein aktueller Handelsstatus.",
                )
            )
        if any(listing.venue_mic == "XSTU" for listing in listings):
            scopes.append(
                (
                    XSTU_DAY_VERSION,
                    "XSTU",
                    "LISTING",
                    "2026-01-01",
                    "2026-12-31",
                    "DAY_ONLY",
                    ((XSTU_DAY_URL, XSTU_DAY_SHA256),),
                    "Notierung XSTU: 01.01.2026 bis 31.12.2026, nur Handelstage; "
                    "keine Tageszeiten, kein aktueller Handelsstatus "
                    "oder gewählter Ausstiegsplatz.",
                )
            )
        result: list[OnboardingFact] = []
        issues = [] if scopes else ["PRODUCT_ONBOARDING_CALENDAR_BINDING_UNAVAILABLE"]
        for version, mic, role, start, end, precision, expected_sources, description in scopes:
            try:
                row = await read_calendar(
                    self._session,
                    workspace_id=workspace_id,
                    source_version=version,
                    known_at=now,
                )
                if row is None:
                    issues.append(f"PRODUCT_ONBOARDING_{role}_CALENDAR_UNAVAILABLE")
                    continue
                sources = tuple((item["url"], item["sha256"]) for item in row.payload["sources"])
                if (
                    row.source_version != version
                    or row.venue_mic != mic
                    or row.recorded_at.utcoffset() is None
                    or row.recorded_at > now
                    or sources != expected_sources
                    or (mic == "XSTU" and row.payload.get("precision") != "DAY_ONLY")
                ):
                    raise ValueError("REVIEW_CALENDAR_STORED_INTEGRITY_FAILURE")
                provenance = {
                    "source_version": version,
                    "role": role,
                    "venue_mic": mic,
                    "coverage_start": start,
                    "coverage_end": end,
                    "precision": precision,
                    "verification": row.payload.get("verification"),
                    "acquisition": row.payload.get("acquisition"),
                    "sources": [{"url": url, "sha256": digest} for url, digest in sources],
                }
                for url, digest in sources:
                    source = OnboardingSource(
                        "PUBLISHED_CALENDAR",
                        url,
                        f"Gespeicherter Kalenderbeleg {mic}; begrenzter Zeitraum",
                        row.recorded_at,
                        digest,
                    )
                    result.append(OnboardingFact("calendar", description, source))
                    result.append(
                        OnboardingFact(
                            "calendar_evidence", json.dumps(provenance, sort_keys=True), source
                        )
                    )
            except (ValueError, KeyError, TypeError) as error:
                issues.append(_problem(error, "PRODUCT_ONBOARDING_CALENDAR_UNAVAILABLE"))
        return result, issues
