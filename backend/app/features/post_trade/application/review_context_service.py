"""Passive context read, deliberately independent of review commands/currentness."""

from typing import Protocol
from uuid import UUID

from app.features.post_trade.application.review_context_models import PostTradeReviewContext


class PostTradeReviewContextReader(Protocol):
    async def read(self, workspace_id: UUID, trade_id: UUID) -> PostTradeReviewContext | None: ...


class PostTradeReviewContextService:
    def __init__(self, reader: PostTradeReviewContextReader) -> None:
        self._reader = reader

    async def read(self, workspace_id: UUID, trade_id: UUID) -> PostTradeReviewContext | None:
        return await self._reader.read(workspace_id, trade_id)
