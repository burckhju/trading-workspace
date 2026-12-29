"""Revalidate a pending B04 event under the trade lock without acquiring quotes."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.features.position_monitoring.domain.hebeltrader_loss import RULE_SCOPE, RULE_VERSION
from app.features.position_monitoring.persistence.hebeltrader_loss import (
    HebeltraderLossEpisodeModel as Episode,
)
from app.features.position_monitoring.service.hebeltrader_b58_sources import B58SourceRegistry
from app.features.position_monitoring.service.hebeltrader_loss import (
    HebeltraderLossService,
    _owner_snapshot,
    _utc,
    latest_assessment,
)
from app.features.position_monitoring.service.hebeltrader_loss_inputs import read_loss_inputs


async def loss_delivery_problem(
    session: AsyncSession,
    *,
    sources: B58SourceRegistry | None,
    workspace_id: UUID,
    trade_id: UUID,
    position_id: UUID,
    alert_id: UUID,
    price_context: dict[str, str | None] | None,
    known_at: datetime,
) -> str | None:
    """Only transport the episode if its latest qualified loss still has all its evidence.

    OPEN is a point at the actual assessment, never an interval or a 900s status TTL.
    Re-read that point including newer contradictions, recheck current age, calendars,
    basis and scale, and require the identical evidence fingerprint. Any change waits
    for the normal evaluator. The transport cannot resolve or create an episode.
    """
    if sources is None:
        return "B04_DELIVERY_DISABLED"
    context = price_context or {}
    if context.get("rule_scope") != RULE_SCOPE or context.get("rule_version") != RULE_VERSION:
        return "B04_ALERT_INVALIDATED"
    engine = session.bind
    if not isinstance(engine, AsyncEngine):
        raise RuntimeError("Loss delivery validation requires an engine-backed session")
    async with _owner_snapshot(engine) as snapshot:
        episode = await snapshot.scalar(
            select(Episode).where(
                Episode.workspace_id == workspace_id,
                Episode.trade_id == trade_id,
                Episode.position_id == position_id,
                Episode.rule_version == RULE_VERSION,
                Episode.alert_id == alert_id,
            )
        )
        if (
            episode is None
            or str(episode.id) != context.get("episode_id")
            or str(episode.opening_assessment_id) != context.get("assessment_id")
        ):
            return "B04_ALERT_INVALIDATED"
        if episode.closed_at is not None:
            return "B04_ALERT_RESOLVED"
        previous = await latest_assessment(snapshot, workspace_id, position_id)
        if (
            previous is None
            or previous.trade_id != trade_id
            or previous.outcome != "LOSS"
            or _utc(previous.evaluated_at) > known_at
        ):
            return "B04_INPUTS_UNAVAILABLE"
        inputs = await read_loss_inputs(
            snapshot,
            workspace_id=workspace_id,
            trade_id=trade_id,
            position_id=position_id,
            now=known_at,
        )
        if inputs.closed:
            return "B04_POSITION_CLOSED"
        service = HebeltraderLossService(snapshot, sources=sources)
        problems = await service.source_problems(
            snapshot, inputs, evaluated_at=_utc(previous.evaluated_at), known_at=known_at
        )
        decision = service._decision(inputs, problems, previous)
        if (
            decision.outcome != "LOSS"
            or service._input_fingerprint(inputs, decision) != previous.input_fingerprint
        ):
            return "B04_INPUTS_UNAVAILABLE"
    return None
