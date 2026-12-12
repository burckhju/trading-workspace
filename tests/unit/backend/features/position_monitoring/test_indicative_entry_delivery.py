"""Current indicative premises over synthetic durable history, without source requests."""

from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import Session
from tests.unit.backend.features.notification import (
    test_product_deadline_delivery as deadlines,
)
from tests.unit.backend.features.position_monitoring import (
    test_indicative_entry as legacy,
)
from tests.unit.backend.features.position_monitoring.test_hebeltrader_loss import (
    SqlSession,
)
from tests.unit.backend.features.position_monitoring.test_indicative_entry_v2 import (
    step,
    with_facts,
)

from app.features.alert.persistence.models import AlertModel
from app.features.notification.persistence.models import (
    NotificationDeliveryAttemptModel,
    NotificationModel,
)
from app.features.position_monitoring.domain.indicative_policy import (
    V1_POLICY,
    V2_POLICY,
)
from app.features.position_monitoring.persistence.indicative_entry import (
    IndicativeEntryAssessmentModel as Assessment,
)
from app.features.position_monitoring.persistence.indicative_entry import (
    IndicativeEntryEpisodeModel as Episode,
)
from app.features.position_monitoring.service import (
    indicative_entry_delivery as recheck,
)

durable = legacy.durable
no_external_http = deadlines.no_external_http
NOW = legacy.NOW


def persisted_state(engine):
    with Session(engine) as session:
        return {
            model.__tablename__: session.execute(select(model.__table__)).mappings().all()
            for model in (
                AlertModel,
                Assessment,
                Episode,
                NotificationModel,
                NotificationDeliveryAttemptModel,
            )
        }


@pytest.fixture
async def guard(durable, monkeypatch):
    engine, base = durable
    original = with_facts(base, policy=V1_POLICY)
    await step(engine, original)
    with Session(engine) as session:
        alerts = {
            episode.kind: session.get(AlertModel, episode.alert_id)
            for episode in session.scalars(select(Episode))
        }
    # Constructing this engine does not connect. The snapshot is redirected to
    # the real synthetic SQLite history, and every external transport is denied.
    async_engine = create_async_engine("postgresql+asyncpg://unused.invalid/synthetic_review")
    parent = SimpleNamespace(bind=async_engine, add=Mock(), commit=AsyncMock(), flush=AsyncMock())

    @asynccontextmanager
    async def owner_snapshot(selected_engine):
        assert selected_engine is async_engine
        with Session(engine) as raw:
            yield SqlSession(raw)

    monkeypatch.setattr(recheck, "_owner_snapshot", owner_snapshot)
    current = with_facts(base, offset=2)
    reader = AsyncMock(return_value=current)
    monkeypatch.setattr(recheck, "read_indicative_inputs", reader)

    async def check(kind="ENTRY_LOSS", *, scope=V2_POLICY.scope, context=None, **options):
        alert = alerts[kind]
        before = persisted_state(engine)
        try:
            return await recheck.indicative_review_delivery_problem(
                parent,
                workspace_id=base.workspace_id,
                trade_id=base.trade_id,
                position_id=base.position_id,
                alert_id=alert.id,
                alert_type=alert.alert_type,
                price_context={**alert.price_context, **(context or {})},
                scope=scope,
                known_at=options.get("known_at", NOW + timedelta(seconds=10)),
            )
        finally:
            assert persisted_state(engine) == before
            parent.add.assert_not_called()
            parent.commit.assert_not_awaited()
            parent.flush.assert_not_awaited()

    yield SimpleNamespace(
        check=check,
        reader=reader,
        inputs=current,
        base=base,
        alerts=alerts,
        engine=engine,
    )
    await async_engine.dispose()


@pytest.mark.parametrize(
    "scope,policy", [(V1_POLICY.scope, V1_POLICY), (V2_POLICY.scope, V2_POLICY)]
)
async def test_delivery_uses_explicit_active_policy_not_latest_assessment_version(
    guard, scope, policy
):
    guard.reader.return_value = with_facts(
        guard.base,
        policy=policy,
        mode="SOURCE_BID" if policy == V1_POLICY else "DELAYED_SOURCE_BID",
        offset=2,
    )
    assert guard.alerts["ENTRY_LOSS"].price_context["scope"] == V1_POLICY.scope
    assert await guard.check(scope=scope) is None
    assert guard.reader.await_args.kwargs["policy"] == policy
    with Session(guard.engine) as session:
        assert {row.rule_version for row in session.scalars(select(Assessment))} == {
            V1_POLICY.version
        }


@pytest.mark.parametrize("problem", ["quote_gap", "early_comparison", "weaker_recovery", "old_bid"])
async def test_unproven_loss_condition_pauses_its_open_episode(guard, problem):
    value = guard.inputs
    if problem == "quote_gap":
        value = replace(value, quote=replace(value.quote, bid=None), problems=("NO_BID",))
    elif problem == "early_comparison":
        value = replace(value, comparison_count=SimpleNamespace(completed_sessions=19))
    elif problem == "weaker_recovery":
        value = with_facts(guard.base, mode="DELAYED_SOURCE_BID", price="2", offset=2)
    else:
        value = with_facts(guard.base, price="2", offset=-1)
    guard.reader.return_value = value
    assert await guard.check() == "REVIEW_INDICATIVE_INPUTS_UNAVAILABLE"


@pytest.mark.parametrize("condition", ["recovery", "closed"])
async def test_changed_loss_waits_for_owner_but_full_sale_is_terminal(guard, condition):
    guard.reader.return_value = (
        replace(guard.inputs, closed=True)
        if condition == "closed"
        else with_facts(guard.base, price="2", offset=2)
    )
    assert await guard.check() == (
        "REVIEW_POSITION_CLOSED"
        if condition == "closed"
        else "REVIEW_INDICATIVE_CONDITION_NOT_CURRENT"
    )


async def test_confirmed_review_due_survives_quote_gap_but_unknown_calendar_pauses(
    guard,
):
    gap = replace(guard.inputs, quote=replace(guard.inputs.quote, bid=None), problems=("NO_BID",))
    guard.reader.return_value = gap
    assert await guard.check("REVIEW_DUE") is None
    guard.reader.return_value = replace(gap, review_count=None)
    assert await guard.check("REVIEW_DUE") == "REVIEW_INDICATIVE_INPUTS_UNAVAILABLE"


@pytest.mark.parametrize("change", ["threshold", "entry"])
async def test_review_due_requires_the_same_current_event(guard, change):
    guard.reader.return_value = (
        replace(guard.inputs, review_count=SimpleNamespace(completed_sessions=19))
        if change == "threshold"
        else replace(guard.inputs, material={**guard.inputs.material, "entry": "corrected-entry"})
    )
    assert await guard.check("REVIEW_DUE") == "REVIEW_INDICATIVE_CONDITION_NOT_CURRENT"


async def test_data_notice_is_deliverable_only_while_currently_unavailable(guard):
    gap = replace(guard.inputs, problems=("NO_BID",))
    await step(guard.engine, gap, index=3)
    with Session(guard.engine) as session:
        episode = session.scalar(select(Episode).where(Episode.kind == "DATA_UNAVAILABLE"))
        guard.alerts["DATA_UNAVAILABLE"] = session.get(AlertModel, episode.alert_id)
    guard.reader.return_value = gap
    assert await guard.check("DATA_UNAVAILABLE") is None
    guard.reader.return_value = guard.inputs
    assert await guard.check("DATA_UNAVAILABLE") == "REVIEW_INDICATIVE_CONDITION_NOT_CURRENT"


@pytest.mark.parametrize("failure", ["refresh", "acquisition"])
async def test_passive_read_does_not_clear_a_rejected_acquisition(guard, failure):
    with Session(guard.engine) as session:
        previous = session.scalar(select(Assessment))
        previous.inputs = {
            **previous.inputs,
            **(
                {"current_refresh_failed": True}
                if failure == "refresh"
                else {
                    "quote_acquisition": {
                        "usable": False,
                        "reason": "NO_CONFIRMED_ROUTE",
                    }
                }
            ),
        }
        session.commit()
    assert await guard.check() == "REVIEW_INDICATIVE_INPUTS_UNAVAILABLE"
    assert await guard.check("REVIEW_DUE") is None


@pytest.mark.parametrize(
    "context",
    [
        {"scope": "UNKNOWN"},
        {"scope": "DISABLED"},
        {"scope": None},
        {"rule_version": "unknown-review-version"},
        {"rule_version": V2_POLICY.version},
        {"episode_id": str(uuid4())},
        {"assessment_id": str(uuid4())},
    ],
)
async def test_unknown_or_mismatched_original_identity_never_authorizes_delivery(guard, context):
    assert await guard.check(context=context) == "REVIEW_ALERT_INVALIDATED"
    guard.reader.assert_not_awaited()


async def test_disabled_or_unknown_active_scope_cannot_authorize_delivery(guard):
    assert await guard.check(scope="DISABLED") == "REVIEW_DELIVERY_DISABLED"
    with pytest.raises(ValueError, match="Unknown indicative review activation scope"):
        await guard.check(scope="UNRECOGNIZED")
    guard.reader.assert_not_awaited()


async def test_newer_assessment_than_pre_lock_clock_pauses_without_changing_history(guard):
    assert await guard.check(known_at=NOW) == "REVIEW_INDICATIVE_INPUTS_UNAVAILABLE"
    guard.reader.assert_not_awaited()


async def test_false_then_true_before_owner_evaluation_preserves_same_episode_and_outbox(guard):
    original = persisted_state(guard.engine)
    guard.reader.return_value = with_facts(guard.base, price="2", offset=2)
    assert await guard.check() == "REVIEW_INDICATIVE_CONDITION_NOT_CURRENT"
    guard.reader.return_value = with_facts(guard.base, price="1", offset=3)
    assert await guard.check() is None
    assert persisted_state(guard.engine) == original


async def test_episode_closed_by_owner_is_terminal_without_reading_current_prices(guard):
    with Session(guard.engine) as session:
        episode = session.scalar(select(Episode).where(Episode.kind == "ENTRY_LOSS"))
        episode.closed_at = NOW + timedelta(seconds=2)
        session.commit()
    assert await guard.check() == "REVIEW_ALERT_RESOLVED"
    guard.reader.assert_not_awaited()
