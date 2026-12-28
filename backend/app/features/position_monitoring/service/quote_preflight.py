"""Passive route and prerequisite reads before a bounded quote command.

No selection, product fact, execution or monitoring state is changed here. A
missing product/unit/calendar declaration is reported before requesting prices.
Only the separate acquisition command may perform network work.
"""

from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from pydantic import TypeAdapter
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import DatabaseManager
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.domain.models import WarrantQuoteSnapshot
from app.features.market_data.domain.position_quote_source import (
    PositionQuoteSourceCandidate,
)
from app.features.market_data.domain.session_evidence import SessionEvidenceCurrent
from app.features.market_data.persistence.models import (
    PositionQuoteSourceSelectionModel,
)
from app.features.market_data.persistence.position_quote_source import (
    PositionQuoteSourceSelectionRepository,
)
from app.features.market_data.persistence.quote_identity import read_quote_identity
from app.features.market_data.service.quote_acquisition import QuoteAcquisitionRoute
from app.features.market_data.service.quote_suitability import (
    QuotePurpose,
    QuoteSuitability,
    assess_display_quote,
    assess_indicative_rule_quote,
    assess_quote_suitability,
)
from app.features.market_data.service.risk_read import RiskMarketDataReader
from app.features.market_data.service.session_evidence import SessionEvidenceReader
from app.features.market_data.service.types import MarketDataResult, WarrantQuoteRequest
from app.features.position_monitoring.domain.hebeltrader_original_bid import documented_session_at
from app.features.position_monitoring.domain.hebeltrader_sessions import SessionEntry
from app.features.position_monitoring.domain.indicative_entry import (
    qualify_review_quote,
)
from app.features.position_monitoring.domain.indicative_policy import (
    V1_POLICY,
    V2_POLICY,
)
from app.features.position_monitoring.service.hebeltrader_loss_inputs import (
    LossInputs,
    read_loss_inputs,
)
from app.features.position_monitoring.service.hebeltrader_original_bid_sessions import read_period
from app.features.position_monitoring.service.indicative_entry_inputs import (
    IndicativeInputs,
    _scale,
    _sessions,
    read_indicative_inputs,
)
from app.features.position_monitoring.service.product_valuation import (
    DEFAULT_MAX_PRODUCT_QUOTE_AGE_SECONDS,
)
from app.features.position_monitoring.service.subjects import SqlAlchemyMonitoringSubjectReader
from app.features.product.domain.listing_unit_evidence import ListingUnitRoute
from app.features.product.persistence.deadline_choice import (
    ProductDeadlineExitChoiceModel,
)
from app.features.product.persistence.models import WarrantListingModel, WarrantModel
from app.features.product.service.deadline_choice import (
    read_product_deadline_exit_choice,
)
from app.features.product.service.price_scale_evidence import (
    ProductPriceScaleEvidenceReader,
)
from app.features.product.service.review_evidence import ProductReviewEvidenceReader
from app.features.product_selection.persistence.models import ProductEvaluationModel
from app.features.trade_position.domain.price_binding import PriceBasis
from app.features.trade_position.persistence.models import PositionModel, TradeModel
from app.features.trade_position.persistence.repositories import (
    SqlAlchemyTradeRepository,
)
from app.features.trade_position.service.valuation_basis import (
    read_position_execution_basis,
)

# These facts depend on the missing/old quote, so they must not prevent obtaining
# a replacement. Unknown problems remain blockers; no provider can repair owner
# declarations, currency history, calendar evidence or a withdrawn product unit.
QUOTE_DEPENDENT_PROBLEMS = frozenset(
    {
        "PRODUCT_SCALE_QUALIFIED_BID_MISSING",
        "PRODUCT_SCALE_BID_BINDING_MISMATCH",
        "PRODUCT_SCALE_BID_OUTSIDE_DOCUMENTED_PERIOD",
        "PRODUCT_SCALE_INDICATION_BINDING_MISMATCH",
        "EXECUTION_BID_CURRENCY_MISMATCH",
        "REVIEW_PRICE_SUPPLY_INTERRUPTED",
        "REVIEW_SOURCE_STATUS_CONFLICT",
        "REVIEW_LATER_NEGATIVE_STATUS_OBSERVED",
        "REVIEW_NEGATIVE_STATUS_RECEIVED_AFTER_INDICATION",
        "ENTRY_AFTER_EVALUATION",
        "EVALUATION_OUTSIDE_BINDING_VALIDITY",
    }
)
INDICATIVE_PURPOSES = frozenset({QuotePurpose.INDICATIVE_DISPLAY, QuotePurpose.INDICATIVE_RULE})
_CURRENT_CALENDAR = TypeAdapter(SessionEvidenceCurrent | None)
_SESSION_ENTRY = TypeAdapter(SessionEntry | None)


@dataclass(frozen=True, slots=True)
class PositionQuotePreflight:
    workspace_id: UUID
    trade_id: UUID
    position_id: UUID
    warrant_id: UUID
    purpose: QuotePurpose
    routes: tuple[QuoteAcquisitionRoute, ...]
    prerequisite_reasons: tuple[str, ...]
    selection_policy: str | None = None
    selection_reason: str | None = None
    selection_id: UUID | None = None
    selection_status: str | None = None
    quote_context_reasons: tuple[str, ...] = ()


def review_prerequisite_reasons(inputs: IndicativeInputs) -> tuple[str, ...]:
    """Keep non-price owner gaps separate from refreshable quote problems."""
    # A comparison with an old quote can precede the buy or calendar validity.
    # The same problem at the actual read clock cannot be repaired by fetching.
    current_session_problems = inputs.review_count.reasons if inputs.review_count else ()
    return tuple(
        dict.fromkeys(
            (
                *(reason for reason in inputs.problems if reason not in QUOTE_DEPENDENT_PROBLEMS),
                *current_session_problems,
            )
        )
    )


async def original_prerequisite_reasons(
    session: AsyncSession, inputs: LossInputs, *, underlying_id: UUID, now: datetime
) -> tuple[str, ...]:
    """Use B04's actual owners, checking calendar facts at the real read clock.

    Old BID/session comparisons can be repaired by a new quote. The actual
    current calendar, purchase and product-unit declarations cannot. Inspect
    those owners without manufacturing a BID or changing the B04 evaluation.
    """
    material = inputs.material
    product = material.get("product_sessions") or {}
    underlying = material.get("underlying_sessions") or {}
    refreshable = {
        *QUOTE_DEPENDENT_PROBLEMS,
        *((material.get("bid") or {}).get("reasons") or ()),
        *((product.get("at_bid") or {}).get("reasons") or ()),
        *((product.get("at_read") or {}).get("reasons") or ()),
        *((underlying.get("count") or {}).get("reasons") or ()),
        "UNDERLYING_SESSIONS_UNQUALIFIED",
    }
    reasons = [reason for reason in inputs.problems if reason not in refreshable]
    calendars = SessionEvidenceReader(session)
    current = _CURRENT_CALENDAR.validate_python(product.get("calendar"))
    if current is None:
        reasons.append("PRODUCT_CALENDAR_ROUTE_MISSING")
    elif current.status != "AVAILABLE" or current.binding is None or current.reasons:
        reasons.extend(current.reasons or ("PRODUCT_SESSION_UNQUALIFIED",))
    else:
        day = now.astimezone(ZoneInfo(current.binding.timezone)).date()
        _period, evidence = await read_period(
            calendars, current, start=day - timedelta(days=1), end=day
        )
        if evidence.status != "COMPLETE" or evidence.reasons:
            reasons.extend(evidence.reasons or ("SESSION_DAYS_MISSING",))
        else:
            match = documented_session_at(days=evidence.days, event_at=now)
            if match.status != "IN_DOCUMENTED_INTERVAL":
                reasons.extend(match.reasons or ("PRODUCT_SESSION_UNQUALIFIED",))
    count, _material = await _sessions(
        calendars,
        workspace_id=inputs.workspace_id,
        underlying_id=underlying_id,
        entry=_SESSION_ENTRY.validate_python(material.get("entry")),
        now=now,
        event_at=now,
    )
    if count.status != "AVAILABLE":
        reasons.extend(count.reasons or ("UNDERLYING_SESSIONS_UNQUALIFIED",))
    return tuple(dict.fromkeys(reasons))


class PositionQuotePreflightReader:
    def __init__(
        self,
        database: DatabaseManager,
        allowed_providers: Iterable[MarketDataProvider],
        *,
        source_order: tuple[str, ...] = (),
    ) -> None:
        self._database = database
        self._allowed = frozenset(allowed_providers)
        self._source_order = source_order

    @asynccontextmanager
    async def _snapshot(self) -> AsyncIterator[AsyncSession]:
        async with self._database.session_context() as session:
            try:
                await session.execute(
                    text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                )
                await session.execute(text("SET LOCAL statement_timeout = '10000ms'"))
                with session.no_autoflush:
                    yield session
            finally:
                await session.rollback()

    async def read(
        self,
        trade_id: UUID,
        *,
        purpose: QuotePurpose,
        workspace_id: UUID | None = None,
        now: datetime | None = None,
    ) -> PositionQuotePreflight | None:
        when = now or datetime.now(UTC)
        if when.utcoffset() is None:
            raise ValueError("QUOTE_PREFLIGHT_CLOCK_INVALID")
        async with self._snapshot() as session:
            return await self._read(session, trade_id, purpose, workspace_id, when)

    async def _read(
        self,
        session: AsyncSession,
        trade_id: UUID,
        purpose: QuotePurpose,
        workspace_id: UUID | None,
        now: datetime,
    ) -> PositionQuotePreflight | None:
        row = (
            await session.execute(
                select(TradeModel, PositionModel, WarrantModel)
                .join(PositionModel, PositionModel.trade_id == TradeModel.id)
                .join(WarrantModel, WarrantModel.id == TradeModel.product_id)
                .where(
                    TradeModel.id == trade_id,
                    TradeModel.cancelled_at.is_(None),
                    PositionModel.product_id == TradeModel.product_id,
                    PositionModel.open_quantity > 0,
                    PositionModel.closed_at.is_(None),
                    WarrantModel.workspace_id == TradeModel.workspace_id,
                    *([TradeModel.workspace_id == workspace_id] if workspace_id else []),
                )
            )
        ).one_or_none()
        if row is None:
            return None
        trade, position, warrant = row
        selection = await session.scalar(
            select(PositionQuoteSourceSelectionModel).where(
                PositionQuoteSourceSelectionModel.workspace_id == trade.workspace_id,
                PositionQuoteSourceSelectionModel.position_id == position.id,
                PositionQuoteSourceSelectionModel.superseded_at.is_(None),
            )
        )
        candidates = await PositionQuoteSourceSelectionRepository(session).verified_candidates(
            trade.workspace_id, warrant.id
        )
        eligible = tuple(item for item in candidates if item.provider in self._allowed)
        reasons: list[str] = []
        quote_context_reasons: tuple[str, ...] = ()
        preferred_listing_id = None
        if selection is not None and selection.selection_status == "SELECTED":
            eligible = tuple(
                item
                for item in eligible
                if item.provider.value == selection.provider
                and item.listing_id == selection.warrant_listing_id
                and item.mapping_id == selection.warrant_provider_mapping_id
                and item.mapping_version == selection.mapping_version
                and item.identity_key == selection.identity_key
            )
            if not eligible:
                reasons.append("POSITION_QUOTE_SOURCE_IDENTITY_CHANGED_OR_DISABLED")
            if selection.selected_at > now:
                reasons.append("SAVED_QUOTE_SELECTION_AFTER_READ")
        elif purpose not in INDICATIVE_PURPOSES:
            eligible = ()
            reasons.append("NO_CONFIRMED_SAVED_QUOTE_SOURCE")
        elif selection is not None:
            # A negative/unknown historical decision is not authority to replace
            # its constraints. Existing source reconciliation owns any successor.
            eligible = ()
            reasons.append(selection.selection_reason)
        elif trade.product_evaluation_id is not None:
            evaluation = await session.get(ProductEvaluationModel, trade.product_evaluation_id)
            listing = (
                await session.get(WarrantListingModel, evaluation.warrant_listing_id)
                if evaluation is not None
                else None
            )
            if (
                listing is None
                or listing.workspace_id != trade.workspace_id
                or listing.warrant_id != warrant.id
            ):
                eligible = ()
                reasons.append("WARRANT_LISTING_PROVENANCE_UNAVAILABLE")
            else:
                preferred_listing_id = listing.id
                # The recorded listing remains the venue constraint. Multiple
                # confirmed providers for that same listing may be considered.
                eligible = tuple(item for item in eligible if item.listing_id == listing.id)

        # A recorded personal exit choice is a constraint, never permission to
        # infer another venue. Do not require a choice when none was recorded.
        has_choice = await session.scalar(
            select(ProductDeadlineExitChoiceModel.id)
            .where(
                ProductDeadlineExitChoiceModel.workspace_id == trade.workspace_id,
                ProductDeadlineExitChoiceModel.warrant_id == warrant.id,
                ProductDeadlineExitChoiceModel.recorded_at <= now,
            )
            .limit(1)
        )
        if has_choice is not None:
            choice = await read_product_deadline_exit_choice(
                session,
                workspace_id=trade.workspace_id,
                warrant_id=warrant.id,
                known_at=now,
            )
            if choice.status != "AVAILABLE":
                eligible = ()
                reasons.extend(choice.reasons)
            else:
                eligible = tuple(
                    item
                    for item in eligible
                    if item.listing_id == choice.exit_listing_id
                    and item.mic == choice.exit_venue_mic
                )
                if not eligible:
                    reasons.append("NO_CONFIRMED_ROUTE_ON_FIXED_VENUE")
        if purpose is QuotePurpose.INDICATIVE_RULE:
            resolved = await SqlAlchemyMonitoringSubjectReader(
                session, for_rule_evaluation=True, workspace_id=trade.workspace_id
            )._resolve(position, trade, warrant)
            subject = resolved.subject
            if subject is None:
                eligible = ()
                reasons.append("NO_CONFIRMED_WARRANT_RULE")
            else:
                # A historically recorded binding is not itself permission to
                # acquire. Apply the same per-side veto as the rule consumer.
                currencies = {
                    rule.price_binding.currency
                    for rule in subject.rules
                    if rule.binding_issue is None
                    and rule.price_binding is not None
                    and rule.price_binding.basis is PriceBasis.WARRANT
                    and rule.price_binding.instrument_id == warrant.id
                }
                if not currencies:
                    eligible = ()
                    blockers = [
                        rule.binding_issue
                        for rule in subject.rules
                        if rule.binding_issue
                        and rule.price_binding is not None
                        and rule.price_binding.basis is PriceBasis.WARRANT
                    ]
                    if any(rule.price_binding is None for rule in subject.rules):
                        blockers.append("RULE_PRICE_BASIS_UNCONFIRMED")
                    reasons.extend(blockers or ["NO_CONFIRMED_WARRANT_RULE"])
                else:
                    had_routes = bool(eligible)
                    eligible = tuple(item for item in eligible if item.currency in currencies)
                    if had_routes and not eligible:
                        reasons.append("WARRANT_QUOTE_IDENTITY_OR_CURRENCY_MISMATCH")
        ordered = self._ordered(eligible, preferred_listing_id)
        if ordered and not reasons:
            if purpose in INDICATIVE_PURPOSES:
                qualified, unit_reasons = await self._display_units(
                    session,
                    trade=trade,
                    position_id=position.id,
                    warrant=warrant,
                    routes=ordered,
                    now=now,
                )
                if qualified:
                    ordered = qualified
                else:
                    reasons.extend(unit_reasons)
            else:
                inputs: LossInputs | IndicativeInputs
                if purpose is QuotePurpose.ORIGINAL_BID:
                    original_inputs = await read_loss_inputs(
                        session,
                        workspace_id=trade.workspace_id,
                        trade_id=trade.id,
                        position_id=position.id,
                        now=now,
                    )
                    reasons.extend(
                        await original_prerequisite_reasons(
                            session, original_inputs, underlying_id=warrant.underlying_id, now=now
                        )
                    )
                    inputs = original_inputs
                else:
                    inputs = await read_indicative_inputs(
                        session,
                        workspace_id=trade.workspace_id,
                        trade_id=trade.id,
                        position_id=position.id,
                        now=now,
                        policy=(
                            V2_POLICY if purpose is QuotePurpose.INDICATIVE_ENTRY_V2 else V1_POLICY
                        ),
                    )
                    reasons.extend(review_prerequisite_reasons(inputs))
                quote_context_reasons = inputs.problems
                economic = inputs.material.get("economic_basis", {})
                expected_currency = economic.get("cost_basis_currency")
                if economic.get("currency_status") != "KNOWN" or expected_currency is None:
                    reasons.append("EXECUTION_CURRENCY_UNQUALIFIED")
                elif any(item.currency != expected_currency for item in ordered):
                    reasons.append("QUOTE_ROUTE_EXECUTION_CURRENCY_MISMATCH")
        return PositionQuotePreflight(
            trade.workspace_id,
            trade.id,
            position.id,
            warrant.id,
            purpose,
            tuple(
                QuoteAcquisitionRoute(
                    item.provider.value,
                    item.listing_id,
                    item.currency,
                    item.identity_key,
                )
                for item in ordered
            ),
            tuple(dict.fromkeys(reasons)),
            selection.policy_version if selection else None,
            (
                selection.selection_reason
                if selection
                else (
                    "VERIFIED_ROUTES_ON_PROVENANCE_LISTING"
                    if preferred_listing_id
                    else "VERIFIED_PRODUCT_ROUTES"
                )
            ),
            selection.id if selection else None,
            selection.selection_status if selection else None,
            quote_context_reasons,
        )

    def _ordered(
        self,
        candidates: tuple[PositionQuoteSourceCandidate, ...],
        preferred: UUID | None,
    ) -> tuple[PositionQuoteSourceCandidate, ...]:
        priorities = {provider: index for index, provider in enumerate(self._source_order)}
        return tuple(
            sorted(
                candidates,
                key=lambda item: (
                    item.listing_id != preferred if preferred is not None else False,
                    priorities.get(item.provider.value, len(priorities)),
                    item.provider.value,
                    str(item.listing_id),
                    str(item.mapping_id),
                ),
            )
        )

    async def _display_units(
        self,
        session: AsyncSession,
        *,
        trade: TradeModel,
        position_id: UUID,
        warrant: WarrantModel,
        routes: tuple[PositionQuoteSourceCandidate, ...],
        now: datetime,
    ) -> tuple[tuple[PositionQuoteSourceCandidate, ...], tuple[str, ...]]:
        basis = await read_position_execution_basis(
            session,
            trade=SqlAlchemyTradeRepository.to_domain(trade),
            position_id=position_id,
        )
        saved = await RiskMarketDataReader(session).saved_quote(
            workspace_id=trade.workspace_id,
            position_id=position_id,
            as_of=now,
            expected_warrant_id=warrant.id,
        )
        quote = qualify_review_quote(saved, now=now, selection_policy=None, policy=V2_POLICY)
        historical = await ProductPriceScaleEvidenceReader(session).current(
            workspace_id=trade.workspace_id, warrant_id=warrant.id, known_at=now
        )
        qualified: list[PositionQuoteSourceCandidate] = []
        reasons: list[str] = []
        for route in routes:
            current = await ProductReviewEvidenceReader(session).current_for_review(
                workspace_id=trade.workspace_id,
                warrant_id=warrant.id,
                known_at=now,
                listing_unit_route=(
                    ListingUnitRoute(
                        route.listing_id,
                        route.provider.value,
                        route.mic,
                        route.currency,
                    )
                    if route.provider is MarketDataProvider.GETTEX_DELAYED
                    and route.mic == "MUND"
                    and route.currency == "EUR"
                    else None
                ),
                listing_unit_event_at=now,
            )
            _material, problems = _scale(
                basis,
                historical,
                quote,
                isin=warrant.isin,
                underlying_id=warrant.underlying_id,
                now=now,
                policy=V2_POLICY,
                review_evidence=current,
            )
            blockers = tuple(item for item in problems if item not in QUOTE_DEPENDENT_PROBLEMS)
            if basis.valuation_basis.cost_basis_currency != route.currency:
                blockers += ("EXECUTION_CURRENCY_UNQUALIFIED",)
            if blockers:
                reasons.extend(blockers)
            else:
                qualified.append(route)
        return tuple(qualified), tuple(dict.fromkeys(reasons))

    async def qualify(
        self,
        preflight: PositionQuotePreflight,
        route: QuoteAcquisitionRoute,
        result: MarketDataResult[WarrantQuoteSnapshot | None],
        now: datetime,
    ) -> QuoteSuitability:
        if route not in preflight.routes:
            return QuoteSuitability(False, ("QUOTE_ROUTE_OUTSIDE_PREFLIGHT",))
        async with self._snapshot() as session:
            current = await self._read(
                session,
                preflight.trade_id,
                preflight.purpose,
                preflight.workspace_id,
                now,
            )
            if current is None:
                return QuoteSuitability(False, ("POSITION_CLOSED_OR_CANCELLED",))
            if (
                current.position_id != preflight.position_id
                or current.warrant_id != preflight.warrant_id
                or current.selection_id != preflight.selection_id
                or route not in current.routes
            ):
                return QuoteSuitability(
                    False, ("POSITION_QUOTE_CONSTRAINTS_CHANGED_DURING_ACQUISITION",)
                )
            if current.prerequisite_reasons:
                return QuoteSuitability(False, current.prerequisite_reasons)
            if current.quote_context_reasons:
                return QuoteSuitability(False, current.quote_context_reasons)
            identity = await read_quote_identity(
                session,
                WarrantQuoteRequest(preflight.workspace_id, route.listing_id, uuid4(), now),
                MarketDataProvider(route.provider),
            )
            if (
                identity is None
                or identity.key != route.identity_key
                or identity.warrant_id != preflight.warrant_id
            ):
                return QuoteSuitability(False, ("WARRANT_QUOTE_IDENTITY_CHANGED",))
            if preflight.purpose is QuotePurpose.INDICATIVE_DISPLAY:
                return assess_display_quote(
                    result, identity=identity, provider=route.provider, now=now
                )
            if preflight.purpose is QuotePurpose.INDICATIVE_RULE:
                return assess_indicative_rule_quote(
                    result,
                    identity=identity,
                    provider=route.provider,
                    now=now,
                    max_age_seconds=DEFAULT_MAX_PRODUCT_QUOTE_AGE_SECONDS,
                )
            saved = await RiskMarketDataReader(session).saved_quote(
                workspace_id=preflight.workspace_id,
                position_id=preflight.position_id,
                expected_warrant_id=preflight.warrant_id,
                as_of=now,
            )
            if saved.route is not None and (
                saved.route.selection_id != preflight.selection_id
                or saved.route.identity_key != route.identity_key
                or saved.provider != route.provider
            ):
                return QuoteSuitability(
                    False, ("POSITION_QUOTE_SOURCE_CHANGED_DURING_ACQUISITION",)
                )
            if result.data is not None and (result.data.refresh_error or result.data.retained):
                return QuoteSuitability(False, ("WARRANT_QUOTE_REFRESH_FAILED",))
            return assess_quote_suitability(
                saved,
                purpose=preflight.purpose,
                now=now,
                selection_policy=preflight.selection_policy,
            )
