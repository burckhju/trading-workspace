"""Bound-plan handoff contains identities only and never manufactures a selection."""

from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.core.exceptions import ApplicationError
from app.features.trade_plan.domain.enums import TradePlanStatus
from app.features.trade_plan.service.purchase_context import (
    TradePlanPurchaseContextService,
)


class Uow:
    def __init__(self):
        self.plan = SimpleNamespace(
            id=uuid4(), workspace_id=uuid4(), warrant_id=uuid4(), underlying_id=uuid4()
        )
        self.version = SimpleNamespace(id=uuid4(), version=3, status=TradePlanStatus.APPROVED)
        self.approval = SimpleNamespace(
            trade_plan_id=self.plan.id, trade_plan_version_id=self.version.id, version=3
        )
        self.plans = SimpleNamespace(
            lock=AsyncMock(return_value=True), get=AsyncMock(return_value=self.plan)
        )
        self.versions = SimpleNamespace(get=AsyncMock(return_value=self.version))
        self.approvals = SimpleNamespace(get_for_version=AsyncMock(return_value=self.approval))
        self.commit = AsyncMock()
        self.rollback = AsyncMock()

    async def __aenter__(self):
        return self

    async def __aexit__(self, kind, value, tb):
        if kind:
            await self.rollback()


async def resolve(uow):
    return await TradePlanPurchaseContextService(uow=uow).resolve(
        uow.plan.workspace_id, uow.plan.id, uow.version.id
    )


@pytest.mark.asyncio
async def test_exact_approved_plan_handoff_has_no_price_currency_or_selection():
    uow = Uow()
    result = await resolve(uow)
    assert result.product_id == uow.plan.warrant_id
    assert result.trade_plan_id == uow.plan.id
    assert result.trade_plan_version_id == uow.version.id
    assert result.underlying_id == uow.plan.underlying_id
    assert set(result.__dataclass_fields__) == {
        "workspace_id",
        "trade_plan_id",
        "trade_plan_version_id",
        "product_id",
        "underlying_id",
    }
    uow.plans.lock.assert_awaited_once_with(uow.plan.workspace_id, uow.plan.id)
    uow.versions.get.assert_awaited_once_with(uow.plan.id, uow.version.id)
    uow.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("missing", ["lock", "plan", "version"])
async def test_unknown_or_foreign_plan_version_does_not_fall_back(missing):
    uow = Uow()
    if missing == "lock":
        uow.plans.lock.return_value = False
    elif missing == "plan":
        uow.plans.get.return_value = None
    else:
        uow.versions.get.return_value = None
    with pytest.raises(ValueError, match="not found"):
        await resolve(uow)
    uow.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_unbound_legacy_plan_stays_unmodified_and_blocked():
    uow = Uow()
    uow.plan.warrant_id = None
    with pytest.raises(ApplicationError) as error:
        await resolve(uow)
    assert error.value.code == "TRADE_PLAN_WARRANT_UNRESOLVED"
    assert uow.plan.warrant_id is None
    uow.approvals.get_for_version.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status",
    [
        TradePlanStatus.DRAFT,
        TradePlanStatus.READY_FOR_REVIEW,
        TradePlanStatus.SUPERSEDED,
        TradePlanStatus.ABANDONED,
    ],
)
async def test_only_exact_approved_version_can_start_direct_plan_purchase(status):
    uow = Uow()
    uow.version.status = status
    with pytest.raises(ApplicationError) as error:
        await resolve(uow)
    assert error.value.code == "TRADE_PLAN_PURCHASE_NOT_APPROVED"


@pytest.mark.asyncio
@pytest.mark.parametrize("mismatch", ["missing", "id", "number"])
async def test_approval_is_an_exact_persisted_fact(mismatch):
    uow = Uow()
    if mismatch == "missing":
        uow.approvals.get_for_version.return_value = None
    elif mismatch == "id":
        uow.approval.trade_plan_version_id = uuid4()
    else:
        uow.approval.version += 1
    with pytest.raises(ApplicationError) as error:
        await resolve(uow)
    assert error.value.code == "TRADE_PLAN_PURCHASE_NOT_APPROVED"
