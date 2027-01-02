"""F207-2. Append-only, review-only protection on a qualified original CALL axis."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from app.features.position_monitoring.domain.hebeltrader_sessions import CompletedSessionCount
from app.features.position_monitoring.domain.hebeltrader_targets import (
    TargetAssessment,
    TargetComparisonQualification,
    TargetHistoryBasis,
    TargetPositionBasis,
    TargetSourceBasis,
    qualified_target_rows,
)
from app.features.trade_position.domain.price_binding import PriceBinding

VERSION = "hebeltrader-protection-v1"


@dataclass(frozen=True, slots=True)
class StopMark:
    id: UUID
    effective_at: datetime
    price: Decimal
    binding: PriceBinding | None
    kind: Literal["PLAN", "MANAGEMENT", "PROPOSAL"]
    floor_origins: tuple[UUID, ...] = ()


@dataclass(frozen=True, slots=True)
class StopTouch:
    episode_id: UUID
    mark: StopMark
    source_row_id: UUID
    fingerprint: str
    trading_date: date
    low: Decimal
    detected_at: datetime
    group: tuple[str, ...]
    interval_end: datetime


@dataclass(frozen=True, slots=True)
class ProtectionReview:
    position_id: UUID
    binding: PriceBinding | None
    scale: str | None
    proposal: StopMark | None
    documented_stop: StopMark | None
    touches: tuple[StopTouch, ...]
    sessions: int | None
    calendar_revision: UUID | None
    priority: Literal["REMAINDER", "PROTECTION", "REVIEW", "NONE"]
    issues: tuple[str, ...]
    announced: tuple[StopMark, ...] = ()
    correction_pending: bool = False
    disputed_episodes: tuple[UUID, ...] = ()
    version: str = VERSION


def _touches(
    *,
    assessment: TargetAssessment,
    position: TargetPositionBasis,
    source: TargetSourceBasis,
    history: TargetHistoryBasis,
    qualification: TargetComparisonQualification | None,
    lows: dict[UUID, Decimal],
    documented: tuple[StopMark, ...],
    proposals: tuple[StopMark, ...],
    disputed_marks: set[UUID],
    retained: tuple[StopTouch, ...],
    issues: list[str],
) -> tuple[StopTouch, ...]:
    rows, _ = qualified_target_rows(
        position, source, history, qualification, assessment.assessed_at
    )
    if not rows:
        issues.append("Keine vergleichbaren Tageskurse für die Stopprüfung.")
    episodes = {touch.mark.id: touch for touch in retained}
    for row in rows:
        start, end = row.interval_start, row.interval_end
        assert start is not None and end is not None
        low = lows.get(row.source_row_id)
        if low is None or not low.is_finite() or not 0 < low <= row.high:
            issues.append("Kein geeignetes Originaltief.")
            continue
        for changes in (documented, proposals):
            if any(start < mark.effective_at < end for mark in changes):
                issues.append("Stopwechsel im Tagesintervall. Reihenfolge nicht belegt.")
                continue
            mark = next((m for m in reversed(changes) if m.effective_at <= start), None)
            if mark is None or mark.id in episodes or mark.binding != source.binding:
                continue
            if mark.id in disputed_marks or low > mark.price:
                continue
            group = tuple(
                target.target
                for target in (assessment.z2, assessment.z1)
                if target.proof and target.proof.evidence.trading_date == row.trading_date
            )
            episodes[mark.id] = StopTouch(
                uuid5(NAMESPACE_URL, f"{VERSION}/{position.position_id}/{mark.kind}/{mark.id}"),
                mark,
                row.source_row_id,
                row.fingerprint,
                row.trading_date,
                low,
                assessment.assessed_at,
                ("STOP", *group),
                end,
            )
    return tuple(episodes.values())


def evaluate_protection(
    *,
    assessment: TargetAssessment,
    position: TargetPositionBasis,
    source: TargetSourceBasis | None,
    history: TargetHistoryBasis,
    qualification: TargetComparisonQualification | None,
    lows: dict[UUID, Decimal],
    stops: tuple[StopMark, ...],
    count: CompletedSessionCount | None,
    calendar_revision: UUID | None,
    previous: ProtectionReview | None,
    binding_issue: bool = False,
    scale_verified: bool = False,
) -> ProtectionReview:
    """The timestamp of an explicit published assessment never backdates its proposal."""
    if (assessment.position_id, assessment.workspace_id, assessment.trade_id) != (
        position.position_id,
        position.workspace_id,
        position.trade_id,
    ) or (
        previous and (previous.position_id != position.position_id or previous.version != VERSION)
    ):
        raise ValueError("Incompatible protection history")
    now = assessment.assessed_at
    issues: list[str] = []
    proposal = previous.proposal if previous else None
    announced = previous.announced if previous else ()
    touches = previous.touches if previous else ()
    binding = previous.binding if previous else None
    scale = previous.scale if previous else None
    proof = assessment.z1.proof
    sessions = None
    if (
        proof
        and assessment.z1.status == "PROVEN"
        and count
        and count.status == "AVAILABLE"
        and calendar_revision
        and count.anchor_date == proof.evidence.trading_date
        and count.evaluated_at == now
    ):
        sessions = count.completed_sessions
    if proof and sessions is None:
        issues.append("B06 nicht beurteilbar. Sitzungen ab dem Z1-Beleg fehlen.")
    correction_pending = previous.correction_pending if previous else False
    review = any(t.status == "REVIEW_REQUIRED" for t in (assessment.z1, assessment.z2))
    if review:
        issues.append("Geänderte Ziel- oder Einstiegsbelege erfordern Klärung.")
    if (
        source
        and binding is None
        and source.binding == history.binding
        and source.scale_reference
        and assessment.z1.current_assessability == "ASSESSABLE"
    ):
        binding, scale = source.binding, source.scale_reference
    if not source or not binding or (source.binding, source.scale_reference) != (binding, scale):
        review = True
        issues.append("Ursprungsachse oder Maßstab ungeklärt. Keine automatische Umrechnung.")
    if not scale_verified or any(
        r.scale_status != "REQUIRES_EXPLICIT_COMPARISON_QUALIFICATION" for r in history.rows
    ):
        review = True
        issues.append("Maßstabskontinuität ungeklärt. Die Schutzprüfung bleibt gesperrt.")
    comparable = not review
    if binding_issue or any(m.binding is None for m in stops):
        review = True
        issues.append("Ein dokumentierter Stop hat keine eindeutige Bindung.")
    valid = tuple(m for m in stops if m.effective_at <= now)
    documented = valid[-1] if valid else None
    if any(m.binding != binding for m in valid):
        issues.append("Stop auf anderer Preisachse vom Basiswertvergleich ausgeschlossen.")
    if previous and previous.documented_stop and previous.documented_stop not in valid:
        correction_pending = True
    current_ids = {mark.id for mark in valid if mark.binding == binding}
    disputed_marks = {
        mark.id for mark in announced if not current_ids.issuperset(mark.floor_origins)
    }
    if disputed_marks:
        correction_pending = True
    if correction_pending:
        review = True
        issues.append("Dokumentierter Stop korrigiert. Früherer Schutz bleibt nachvollziehbar.")
    disputed = set(previous.disputed_episodes if previous else ())
    for touch in touches:
        if (
            (
                touch.mark.kind != "PROPOSAL"
                and (
                    touch.mark not in valid
                    or any(
                        mark.effective_at < touch.interval_end
                        for mark in valid[valid.index(touch.mark) + 1 :]
                    )
                )
            )
            or touch.mark.id in disputed_marks
            or any(
                (row.source_row_id == touch.source_row_id or row.trading_date == touch.trading_date)
                and (row.source_row_id, row.fingerprint) != (touch.source_row_id, touch.fingerprint)
                for row in history.rows
            )
        ):
            disputed.add(touch.episode_id)
    if disputed:
        review = True
        issues.append("Stop oder Originaltief korrigiert. Betroffene Berührung bleibt ungeklärt.")
    closed = position.closed or position.cancelled or not position.remaining_quantity
    if comparable and not closed and source is not None:
        touches = _touches(
            assessment=assessment,
            position=position,
            source=source,
            history=history,
            qualification=qualification,
            lows=lows,
            documented=valid if not binding_issue else (),
            proposals=announced,
            disputed_marks=disputed_marks,
            retained=touches,
            issues=issues,
        )
        entry = assessment.protection_basis
        if (
            not review
            and proof
            and entry.status == "READY"
            and entry.personal_underlying_entry is not None
            and assessment.z1.current_assessability == "ASSESSABLE"
        ):
            levels = [entry.personal_underlying_entry]
            levels.extend(mark.price for mark in valid if mark.binding == binding)
            if proposal:
                levels.append(proposal.price)
            if sessions is not None and sessions >= 20:
                levels.append(Decimal("0.8") * proof.source.target_1)
            if proposal is None or max(levels) > proposal.price:
                floor = max(levels)
                origins = tuple(m.id for m in valid if m.binding == binding and m.price == floor)
                proposal = StopMark(
                    assessment.assessment_id, now, floor, binding, "PROPOSAL", origins
                )
                announced = (*announced, proposal)
                issues.append(
                    "B48 nicht beurteilbar. Zur Bekanntgabe fehlt ein qualifizierter "
                    "aktueller Basiswertkurs. Ein früheres Tagestief genügt nicht."
                )
    priority: Literal["REMAINDER", "PROTECTION", "REVIEW", "NONE"] = "NONE"
    if not closed:
        if comparable and (
            any(t.episode_id not in disputed for t in touches) or assessment.z2.status == "PROVEN"
        ):
            priority = "REMAINDER"
        elif review:
            priority = "REVIEW"
        elif proposal is not None:
            priority = "PROTECTION"
    return ProtectionReview(
        position.position_id,
        binding,
        scale,
        proposal,
        documented,
        touches,
        sessions,
        calendar_revision,
        priority,
        tuple(dict.fromkeys(issues)),
        announced,
        correction_pending,
        tuple(sorted(disputed)),
    )
