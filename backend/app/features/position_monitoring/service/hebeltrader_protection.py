"""Read existing FT-007/010 facts and the bound calendar inside the target snapshot."""

from dataclasses import asdict, dataclass
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market_data.domain.session_evidence import SessionBinding, SessionDay
from app.features.market_data.service.hebeltrader_history import HebeltraderPriceHistory
from app.features.market_data.service.session_evidence import SessionEvidenceReader
from app.features.position_monitoring.domain.hebeltrader_protection import VERSION, StopMark
from app.features.position_monitoring.domain.hebeltrader_sessions import (
    CompletedSessionCount,
    SessionAnchor,
    count_sessions_from_anchor,
)
from app.features.position_monitoring.domain.hebeltrader_targets import (
    TargetAssessment,
    TargetPositionBasis,
)
from app.features.trade_plan.persistence.models import (
    TradePlanApprovalModel,
    TradePlanModel,
    TradePlanVersionModel,
)
from app.features.trade_position.domain.enums import TradeManagementEventType
from app.features.trade_position.domain.models import Trade
from app.features.trade_position.domain.price_binding import PriceBinding
from app.features.trade_position.persistence.repositories import (
    SqlAlchemyTradeManagementEventRepository,
)


@dataclass(frozen=True, slots=True)
class ProtectionInputs:
    stops: tuple[StopMark, ...] = ()
    binding_issue: bool = False
    calendar_revision: UUID | None = None
    calendar: SessionBinding | None = None
    days: tuple[SessionDay, ...] = ()
    calendar_fingerprint: str | None = None

    def fingerprint_material(self, now: datetime) -> dict[str, object]:
        return {
            "version": VERSION,
            "stops": [asdict(stop) for stop in self.stops],
            "binding_issue": self.binding_issue,
            "calendar": self.calendar_fingerprint,
            "closed": [
                d.session_date
                for d in self.days
                if d.intervals and d.intervals[-1].closes_at <= now
            ],
        }

    def sessions(self, assessment: TargetAssessment) -> CompletedSessionCount | None:
        proof = assessment.z1.proof
        if (
            not proof
            or not self.calendar
            or (self.calendar.listing_id, self.calendar.timezone)
            != (proof.evidence.listing_id, proof.listing_timezone)
        ):
            return None
        return count_sessions_from_anchor(
            anchor=SessionAnchor(proof.evidence.trading_date, ()),
            binding=self.calendar,
            days=self.days,
            event_at=assessment.assessed_at,
        )


async def read_protection_inputs(
    session: AsyncSession,
    trade: Trade,
    position: TargetPositionBasis,
    history: HebeltraderPriceHistory,
    now: datetime,
) -> ProtectionInputs:
    marks: list[StopMark] = []
    binding_issue = False
    if trade.trade_plan_version_id is not None:
        row = (
            await session.execute(
                select(TradePlanVersionModel, TradePlanApprovalModel.approved_at)
                .join(
                    TradePlanApprovalModel,
                    TradePlanApprovalModel.trade_plan_version_id == TradePlanVersionModel.id,
                )
                .join(TradePlanModel, TradePlanModel.id == TradePlanVersionModel.trade_plan_id)
                .where(
                    TradePlanApprovalModel.trade_plan_id == TradePlanModel.id,
                    TradePlanApprovalModel.version == TradePlanVersionModel.version,
                    TradePlanApprovalModel.approved_at <= now,
                    TradePlanModel.workspace_id == trade.workspace_id,
                    TradePlanModel.id == trade.trade_plan_id,
                    TradePlanModel.warrant_id == trade.product_id,
                    TradePlanModel.underlying_id == history.underlying_id,
                    TradePlanVersionModel.id == trade.trade_plan_version_id,
                    TradePlanVersionModel.created_at <= now,
                )
            )
        ).one_or_none()
        if row is None:
            binding_issue = True
        elif row[0].stop_price is not None:
            version, approved_at = row
            if position.opened_at is None or approved_at >= position.opened_at:
                binding_issue = True
            else:
                assert version.stop_price is not None
                marks.append(
                    StopMark(
                        version.id,
                        approved_at,
                        version.stop_price,
                        PriceBinding.from_dict(version.stop_price_binding),
                        "PLAN",
                    )
                )
    events = await SqlAlchemyTradeManagementEventRepository(session).list_effective_for_trade(
        trade.id
    )
    for event in events:
        if event.event_type is TradeManagementEventType.STOP_CHANGED and event.recorded_at <= now:
            assert event.numeric_value is not None
            marks.append(
                StopMark(
                    event.id,
                    event.effective_at,
                    event.numeric_value,
                    event.price_binding,
                    "MANAGEMENT",
                )
            )
    listing = history.binding
    if not listing or listing.workspace_id != trade.workspace_id:
        return ProtectionInputs(tuple(marks), binding_issue)
    try:
        end = now.astimezone(ZoneInfo(listing.timezone)).date()
    except (ValueError, ZoneInfoNotFoundError):
        return ProtectionInputs(tuple(marks), binding_issue)
    if history.start_date > end:
        return ProtectionInputs(tuple(marks), binding_issue)
    evidence = await SessionEvidenceReader(session).read(
        workspace_id=trade.workspace_id,
        instrument_kind="UNDERLYING",
        instrument_id=history.underlying_id,
        start_date=history.start_date,
        end_date=end,
        known_at=now,
        expected_listing_id=listing.listing_id,
    )
    # Missing days before Z1 have no bearing on the complete period after Z1.
    # The counting owner checks every date and final close after the actual proof.
    valid = (
        evidence.status in {"COMPLETE", "INCOMPLETE"}
        and evidence.evidence_status == "ACTIVE"
        and evidence.binding is not None
        and evidence.binding.timezone == listing.timezone
        and evidence.binding.listing_id == listing.listing_id
        and evidence.binding.trading_venue_id == listing.trading_venue_id
        and evidence.binding.instrument_id == history.underlying_id
        and evidence.binding.instrument_kind == "UNDERLYING"
        and evidence.binding.venue_mic == listing.venue_mic
    )
    return ProtectionInputs(
        tuple(marks),
        binding_issue,
        evidence.revision_id,
        evidence.binding if valid else None,
        evidence.days if valid else (),
        evidence.fingerprint,
    )
