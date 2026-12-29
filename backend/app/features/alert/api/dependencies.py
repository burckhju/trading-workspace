from typing import Annotated
from uuid import UUID

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.identity import RequestIdentity, get_request_identity
from app.database.dependencies import get_database_session
from app.features.alert.service.reactions import AlertReactionService

WORKSPACE_ID = UUID("00000000-0000-4000-8000-000000000001")


def get_alert_reaction_service(
    session: Annotated[AsyncSession, Depends(get_database_session)],
    identity: Annotated[RequestIdentity, Depends(get_request_identity)],
) -> AlertReactionService:
    return AlertReactionService(session, workspace_id=WORKSPACE_ID, actor_id=identity.actor_id)
