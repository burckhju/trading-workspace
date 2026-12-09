"""SQLAlchemy repositories for durable FT-008 selection snapshots."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import Subquery, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.product.persistence.models import WarrantModel
from app.features.product_selection.domain.models import (
    ProductEvaluation,
    ProductSelection,
    ProductSelectionRun,
)
from app.features.product_selection.persistence.mapping import (
    evaluation_from_models,
    evaluation_to_models,
    omission_from_model,
    omission_to_model,
    run_from_model,
    run_to_model,
    selection_from_model,
    selection_to_model,
)
from app.features.product_selection.persistence.models import (
    ProductEvaluationCriterionModel,
    ProductEvaluationInputModel,
    ProductEvaluationMetricModel,
    ProductEvaluationModel,
    ProductEvaluationReasonModel,
    ProductSelectionModel,
    ProductSelectionRunModel,
    ProductUniverseOmissionModel,
)
from app.features.product_selection.service.universe import UniverseOmission
from app.features.trade_plan.persistence.models import TradePlanModel, TradePlanVersionModel


def bound_run_warrants(workspace_id: UUID) -> Subquery:
    """Resolve plan identity for actionable runs across FT-008 and FT-009."""
    return (
        select(ProductSelectionRunModel.id.label("run_id"), TradePlanModel.warrant_id)
        .select_from(ProductSelectionRunModel)
        .join(
            TradePlanVersionModel,
            TradePlanVersionModel.id == ProductSelectionRunModel.trade_plan_version_id,
        )
        .join(TradePlanModel, TradePlanModel.id == TradePlanVersionModel.trade_plan_id)
        .join(WarrantModel, WarrantModel.id == TradePlanModel.warrant_id)
        .where(
            ProductSelectionRunModel.workspace_id == workspace_id,
            TradePlanModel.workspace_id == workspace_id,
            TradePlanModel.id == ProductSelectionRunModel.trade_plan_id,
            TradePlanModel.underlying_id == ProductSelectionRunModel.underlying_id,
            WarrantModel.workspace_id == workspace_id,
            WarrantModel.underlying_id == TradePlanModel.underlying_id,
        )
        .subquery("bound_run_warrants")
    )


class SqlAlchemyProductSelectionRunRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def add(self, run: ProductSelectionRun) -> None:
        self._session.add(run_to_model(run))

    async def get(self, workspace_id: UUID, run_id: UUID) -> ProductSelectionRun | None:
        model = await self._session.scalar(
            select(ProductSelectionRunModel).where(
                ProductSelectionRunModel.id == run_id,
                ProductSelectionRunModel.workspace_id == workspace_id,
            )
        )
        return run_from_model(model) if model else None

    async def bound_warrant_id(self, workspace_id: UUID, run_id: UUID) -> UUID | None:
        bindings = bound_run_warrants(workspace_id)
        return await self._session.scalar(
            select(bindings.c.warrant_id).where(bindings.c.run_id == run_id)
        )

    async def list_for_trade_plan_version(
        self, workspace_id: UUID, version_id: UUID
    ) -> Sequence[ProductSelectionRun]:
        rows = (
            await self._session.scalars(
                select(ProductSelectionRunModel)
                .where(
                    ProductSelectionRunModel.workspace_id == workspace_id,
                    ProductSelectionRunModel.trade_plan_version_id == version_id,
                )
                .order_by(ProductSelectionRunModel.evaluated_at.desc(), ProductSelectionRunModel.id)
            )
        ).all()
        return tuple(run_from_model(x) for x in rows)


class SqlAlchemyProductEvaluationRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def add(self, evaluation: ProductEvaluation) -> None:
        root, inputs, criteria, metrics, reasons = evaluation_to_models(evaluation)
        self._session.add(root)
        # These snapshot rows are mapped independently rather than through ORM
        # relationships. Flush the aggregate root first so every FK-dependent
        # evidence row sees an existing product_evaluations parent while the
        # surrounding unit of work remains one atomic transaction.
        await self._session.flush()
        self._session.add_all([*inputs, *criteria, *metrics, *reasons])

    async def _hydrate(
        self,
        model: ProductEvaluationModel,
    ) -> ProductEvaluation:
        inputs = (
            await self._session.scalars(
                select(ProductEvaluationInputModel)
                .where(ProductEvaluationInputModel.product_evaluation_id == model.id)
                .order_by(ProductEvaluationInputModel.sequence)
            )
        ).all()

        criteria = (
            await self._session.scalars(
                select(ProductEvaluationCriterionModel)
                .where(ProductEvaluationCriterionModel.product_evaluation_id == model.id)
                .order_by(ProductEvaluationCriterionModel.sequence)
            )
        ).all()

        metrics = (
            await self._session.scalars(
                select(ProductEvaluationMetricModel)
                .where(ProductEvaluationMetricModel.product_evaluation_id == model.id)
                .order_by(ProductEvaluationMetricModel.sequence)
            )
        ).all()

        reasons = (
            await self._session.scalars(
                select(ProductEvaluationReasonModel)
                .where(ProductEvaluationReasonModel.product_evaluation_id == model.id)
                .order_by(ProductEvaluationReasonModel.sequence)
            )
        ).all()

        return evaluation_from_models(
            model,
            inputs,
            criteria,
            metrics,
            reasons,
        )

    async def get(self, run_id: UUID, evaluation_id: UUID) -> ProductEvaluation | None:
        model = await self._session.scalar(
            select(ProductEvaluationModel).where(
                ProductEvaluationModel.id == evaluation_id, ProductEvaluationModel.run_id == run_id
            )
        )
        return await self._hydrate(model) if model else None

    async def list_for_run(self, run_id: UUID) -> Sequence[ProductEvaluation]:
        models = (
            await self._session.scalars(
                select(ProductEvaluationModel)
                .where(ProductEvaluationModel.run_id == run_id)
                .order_by(ProductEvaluationModel.id)
            )
        ).all()
        return tuple([await self._hydrate(x) for x in models])


class SqlAlchemyProductUniverseOmissionRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def add_all(self, run_id: UUID, omissions: Sequence[UniverseOmission]) -> None:
        self._session.add_all([omission_to_model(run_id, x) for x in omissions])

    async def list_for_run(self, run_id: UUID) -> Sequence[UniverseOmission]:
        rows = (
            await self._session.scalars(
                select(ProductUniverseOmissionModel)
                .where(ProductUniverseOmissionModel.run_id == run_id)
                .order_by(
                    ProductUniverseOmissionModel.warrant_id, ProductUniverseOmissionModel.reason
                )
            )
        ).all()
        return tuple(omission_from_model(x) for x in rows)


class SqlAlchemyProductSelectionRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def add(self, selection: ProductSelection) -> None:
        self._session.add(selection_to_model(selection))

    async def get_for_run(self, run_id: UUID) -> ProductSelection | None:
        model = await self._session.scalar(
            select(ProductSelectionModel).where(ProductSelectionModel.run_id == run_id)
        )
        return selection_from_model(model) if model else None
