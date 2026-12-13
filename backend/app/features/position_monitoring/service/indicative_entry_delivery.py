"""Read-only indicative premises at the existing pre-dispatch trade lock."""

from dataclasses import replace
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.features.alert.domain.models import AlertType
from app.features.position_monitoring.domain.indicative_entry import EpisodeKind
from app.features.position_monitoring.domain.indicative_policy import (
    REVIEW_FAMILY_VERSIONS,
    V1_POLICY,
    V2_POLICY,
    ReviewActivationScope,
    review_policy,
)
from app.features.position_monitoring.persistence.indicative_entry import (
    IndicativeEntryEpisodeModel as Episode,
)
from app.features.position_monitoring.service.hebeltrader_loss import (
    _owner_snapshot,
    _utc,
)
from app.features.position_monitoring.service.indicative_entry import (
    IndicativeEntryService,
    latest_indicative_assessment,
    latest_indicative_price,
)
from app.features.position_monitoring.service.indicative_entry_inputs import (
    read_indicative_inputs,
)

_KINDS: dict[str, EpisodeKind] = {
    AlertType.INDICATIVE_ENTRY_LOSS.value: "ENTRY_LOSS",
    AlertType.POSITION_REVIEW_DUE.value: "REVIEW_DUE",
    AlertType.POSITION_DATA_UNAVAILABLE.value: "DATA_UNAVAILABLE",
}
_VERSIONS: dict[str, str] = {policy.scope: policy.version for policy in (V1_POLICY, V2_POLICY)}


async def indicative_review_delivery_problem(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    trade_id: UUID,
    position_id: UUID,
    alert_id: UUID,
    alert_type: str,
    price_context: dict[str, str | None] | None,
    scope: ReviewActivationScope,
    known_at: datetime,
) -> str | None:
    """Check this episode with the explicitly active policy, never refresh or write.

    An old V1 episode may remain active under V2. Its original context must be
    valid, but the current decision uses the runtime's policy, not its old one.
    Unknown or changed premises pause the same outbox item until the normal
    evaluator updates the episode. Invalid identity or an ended position is
    terminal. External requests already started retain the existing boundary.
    """
    if scope == "DISABLED":
        return "REVIEW_DELIVERY_DISABLED"
    policy = review_policy(scope)
    context = price_context or {}
    kind = _KINDS.get(alert_type)
    original_scope = context.get("scope")
    if (
        kind is None
        or original_scope not in _VERSIONS
        or context.get("rule_version") != _VERSIONS[original_scope]
    ):
        return "REVIEW_ALERT_INVALIDATED"
    if known_at.utcoffset() is None:
        raise ValueError("Indicative delivery validation requires an aware clock")
    engine = session.bind
    if not isinstance(engine, AsyncEngine):
        raise RuntimeError("Indicative delivery validation requires an engine-backed session")
    async with _owner_snapshot(engine) as snapshot:
        episode = await snapshot.scalar(
            select(Episode).where(
                Episode.workspace_id == workspace_id,
                Episode.trade_id == trade_id,
                Episode.position_id == position_id,
                Episode.alert_id == alert_id,
            )
        )
        if (
            episode is None
            or episode.kind != kind
            or episode.rule_version != context.get("rule_version")
            or str(episode.id) != context.get("episode_id")
            or str(episode.opening_assessment_id) != context.get("assessment_id")
        ):
            return "REVIEW_ALERT_INVALIDATED"
        if episode.closed_at is not None:
            return "REVIEW_ALERT_RESOLVED"
        previous = await latest_indicative_assessment(snapshot, workspace_id, position_id)
        if previous is None:
            return "REVIEW_INDICATIVE_INPUTS_UNAVAILABLE"
        if previous.trade_id != trade_id or previous.rule_version not in REVIEW_FAMILY_VERSIONS:
            return "REVIEW_ALERT_INVALIDATED"
        if _utc(previous.evaluated_at) > known_at:
            # Delivery's timestamp precedes acquisition of the trade lock. A
            # concurrent evaluator may have committed a newer premise meanwhile.
            return "REVIEW_INDICATIVE_INPUTS_UNAVAILABLE"
        inputs = await read_indicative_inputs(
            snapshot,
            workspace_id=workspace_id,
            trade_id=trade_id,
            position_id=position_id,
            now=known_at,
            policy=policy,
        )
        inputs = IndicativeEntryService._preserve_refresh_failure(inputs, previous, False)
        acquisition = previous.inputs.get("quote_acquisition") or {}
        if acquisition.get("usable") is False and not inputs.closed:
            # A passive delivery read cannot assert that the last rejected
            # acquisition succeeded. The normal evaluator clears this witness
            # after checking the actual command result, without user input.
            inputs = replace(
                inputs,
                problems=tuple(
                    dict.fromkeys(
                        (
                            *inputs.problems,
                            acquisition.get("reason") or "QUOTE_ACQUISITION_NOT_USABLE",
                        )
                    )
                ),
            )
        if policy.allow_assumed_product_history or previous.result.get("loss_evidence_floor"):
            floor = await IndicativeEntryService._recovery_floor(snapshot, inputs, previous)
            inputs = replace(inputs, material={**inputs.material, "loss_evidence_floor": floor})
        decision = IndicativeEntryService._decision(
            inputs, await latest_indicative_price(snapshot, inputs)
        )
        desired = IndicativeEntryService._desired(kind, decision)
        if desired is None:
            return "REVIEW_INDICATIVE_INPUTS_UNAVAILABLE"
        if desired is False:
            return (
                "REVIEW_POSITION_CLOSED"
                if decision.outcome == "CLOSED"
                else "REVIEW_INDICATIVE_CONDITION_NOT_CURRENT"
            )
        if kind == "REVIEW_DUE" and episode.event_key != IndicativeEntryService._review_event_key(
            inputs, decision
        ):
            return "REVIEW_INDICATIVE_CONDITION_NOT_CURRENT"
        return None
