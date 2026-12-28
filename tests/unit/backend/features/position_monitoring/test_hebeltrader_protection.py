"""Synthetic full-day evidence, one clock and no provider or delivery side effects."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from pydantic import TypeAdapter
from tests.unit.backend.features.position_monitoring import test_hebeltrader_targets as targets

from app.features.market_data.domain.session_evidence import (
    SessionBinding,
    SessionDay,
    SessionWindow,
)
from app.features.position_monitoring.domain.hebeltrader_protection import (
    ProtectionReview,
    StopMark,
    evaluate_protection,
)
from app.features.position_monitoring.service.hebeltrader_protection import ProtectionInputs

case = targets.case
NOW = targets.NOW
BINDING = targets.BINDING
MARK = StopMark(UUID(int=501), NOW - timedelta(days=12), Decimal("95"), BINDING, "MANAGEMENT")


def review(data, assessment, *, previous=None, stops=(MARK,), count=None, low="97"):
    return evaluate_protection(
        **data,
        assessment=assessment,
        previous=previous,
        stops=stops,
        count=count,
        calendar_revision=UUID(int=701) if count else None,
        lows={r.source_row_id: Decimal(low) for r in data["history"].rows},
    )


def test_durable_z1_z2_and_stop_same_day_restart_gap_and_recovery(case):
    data = targets.changed_history(case, [targets.row(high="121")])
    result = targets.evaluate(data)
    original = review(data, result, low="95")
    assert result.guidance_priority[0] == "B03"
    assert original.priority == "REMAINDER"
    assert original.touches[0].group == ("STOP", "Z2", "Z1")
    assert original.touches[0].mark == MARK
    assert original.touches[0].low == 95
    assert original.proposal.effective_at == NOW
    adapter = TypeAdapter(ProtectionReview)
    saved = adapter.dump_json(original)
    restored = adapter.validate_json(saved)
    gap = {
        **data,
        "history": replace(data["history"], rows=(), status="MISSING"),
        "qualification": None,
    }
    after_gap = targets.evaluate(gap, previous=result, assessment_id=UUID(int=102))
    retained = review(gap, after_gap, previous=restored)
    assert retained.touches == original.touches and retained.proposal == original.proposal
    recovered = review(data, result, low="95", previous=retained)
    assert recovered.touches == original.touches and recovered.proposal == original.proposal
    assert adapter.dump_json(original) == saved


def test_before_and_at_twentieth_real_calendar_close_and_higher_floor(case):
    data = {**case, "position": replace(case["position"], personal_underlying_entry=Decimal("70"))}
    anchor = data["history"].rows[0].trading_date
    binding = SessionBinding(
        "UNDERLYING",
        targets.UNDERLYING,
        targets.LISTING,
        UUID(int=650),
        "XETR",
        "Europe/Berlin",
        "synthetic",
        date(2026, 1, 1),
        date(2026, 12, 31),
    )
    days = []
    for offset in range(1, 29):
        day = anchor + timedelta(days=offset)
        close = datetime(day.year, day.month, day.day, 15, tzinfo=UTC)
        windows = (SessionWindow(close - timedelta(hours=7), close),) if day.weekday() < 5 else ()
        days.append(
            SessionDay(day, "SESSION" if windows else "CLOSED", windows, "synthetic session")
        )
    inputs = ProtectionInputs(calendar=binding, days=tuple(days))
    before = targets.evaluate(data, assessed_at=close - timedelta(microseconds=1))
    first = review(data, before, stops=(), count=inputs.sessions(before))
    assert first.sessions == 19 and first.proposal.price == 70
    at = targets.evaluate(data, assessed_at=close, previous=before, assessment_id=UUID(int=103))
    due = review(data, at, previous=first, stops=(), count=inputs.sessions(at))
    assert due.sessions == 20 and due.proposal.price == 88
    assert due.proposal.effective_at == close
    assert review(data, at, previous=due, count=inputs.sessions(at)).proposal.price == 95
    missing = replace(inputs, days=tuple(days[1:])).sessions(at)
    assert review(data, at, previous=due, stops=(), count=missing).proposal == due.proposal


def test_add_partial_and_full_sale_do_not_reset_the_proof_or_create_an_order(case):
    initial = targets.evaluate(case)
    first = review(case, initial)
    assert first.proposal.price == 106 and not first.touches
    for i, (qty, sold) in enumerate([(130, 40), (120, 50), (0, 50)]):
        data = {
            **case,
            "position": replace(
                case["position"],
                personal_underlying_entry=Decimal("90"),
                remaining_quantity=qty,
                assigned_z1_sold_quantity=sold,
                closed=qty == 0,
            ),
        }
        result = targets.evaluate(data, previous=initial, assessment_id=UUID(int=200 + i))
        current = review(data, result, previous=first)
        assert current.proposal == first.proposal and result.z1.proof == initial.z1.proof
        assert result.z1_orientation.original_quantity == 100
        assert result.z1_orientation.status == (
            "POSITION_CLOSED" if not qty else "COVERED" if sold == 50 else "READY"
        )
        assert current.priority == ("PROTECTION" if qty else "NONE")


def test_late_stop_not_backdated_and_later_distinct_episodes(case):
    initial = targets.evaluate(case)
    intraday = replace(
        MARK, effective_at=case["history"].rows[0].interval_start + timedelta(hours=1)
    )
    first = review(case, initial, low="90", stops=(intraday,))
    assert not first.touches and any("Reihenfolge" in i for i in first.issues)
    rows = [*case["history"].rows, targets.row(21, day=date(2026, 9, 11), high="100")]
    data = targets.changed_history(
        case, rows, end_date=date(2026, 9, 11), known_at=NOW + timedelta(days=2)
    )
    next_result = targets.evaluate(
        data, assessed_at=data["history"].known_at, previous=initial, assessment_id=UUID(int=222)
    )
    after = review(data, next_result, previous=first, low="90", stops=(intraday,))
    assert {t.mark.kind for t in after.touches} == {"MANAGEMENT", "PROPOSAL"}
    assert len({t.episode_id for t in after.touches}) == 2
    assert all(t.trading_date == date(2026, 9, 11) for t in after.touches)


def test_replacement_and_split_keep_original_and_block_unverified_scale(case):
    initial = targets.evaluate(case)
    prior = review(case, initial, low="90")
    changed = targets.changed_history(case, [targets.row(41, high="55")])
    for data in (changed, {**case, "source": replace(case["source"], scale_reference="split")}):
        corrected = targets.evaluate(data, previous=initial, assessment_id=UUID(int=102))
        check = review(data, corrected, previous=prior, low="45")
        assert check.priority == "REVIEW" and check.proposal == prior.proposal
        assert check.touches == prior.touches and corrected.z1.proof == initial.z1.proof
        assert corrected.z1.event_id == initial.z1.event_id


def test_revised_stop_stays_in_review_after_restart(case):
    initial = targets.evaluate(case)
    first = review(case, initial, low="94")
    changed = replace(MARK, id=UUID(int=730), price=Decimal("91"))
    after = review(case, initial, previous=first, stops=(changed,))
    repeated = review(case, initial, previous=after, stops=(changed,))
    assert repeated.priority == "REVIEW" and repeated.correction_pending
    assert repeated.proposal == first.proposal and repeated.touches == first.touches
    assert repeated.documented_stop == changed


def test_backfill_recovers_only_the_proposal_that_was_published_at_that_time(case):
    initial = targets.evaluate(case)
    first = review(case, initial, stops=())
    data = {**case, "position": replace(case["position"], personal_underlying_entry=Decimal("109"))}
    later = targets.evaluate(
        data, previous=initial, assessment_id=UUID(int=710), assessed_at=NOW + timedelta(days=4)
    )
    higher = review(data, later, previous=first, stops=())
    assert higher.proposal.price == 109 and len(higher.announced) == 2
    new = targets.changed_history(
        data,
        [*case["history"].rows, targets.row(40, day=date(2026, 9, 11))],
        end_date=date(2026, 9, 14),
        known_at=NOW + timedelta(days=5),
    )
    next_result = targets.evaluate(
        new, previous=later, assessment_id=UUID(int=711), assessed_at=new["history"].known_at
    )
    with_history = review(new, next_result, previous=higher, stops=(), low="106")
    assert len(with_history.touches) == 1 and with_history.touches[0].mark == first.proposal
    assert with_history.proposal == higher.proposal
