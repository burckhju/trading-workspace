"""Explicit preparation and one confirmation; no writes to product data on GET."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.di import ApplicationContainer, get_container
from app.database.dependencies import get_database_session
from app.features.market.service.reference_data_service import ReferenceDataService
from app.features.market.service.unit_of_work import SqlAlchemyMarketUnitOfWork
from app.features.market_data.api.quote_coverage import get_quote_coverage_service
from app.features.market_data.service.provider_eligibility import allowed_warrant_quote_providers
from app.features.market_data.service.quote_coverage import QuoteCoverageService
from app.features.product.api.errors import translate_product_error
from app.features.product.domain.onboarding import OnboardingPreview, OnboardingResult
from app.features.product.service.onboarding import WarrantOnboardingService
from app.features.product.service.onboarding_sources import WarrantOnboardingSources

router = APIRouter(prefix="/proposals")
WORKSPACE_ID = UUID("00000000-0000-4000-8000-000000000001")


class PrepareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    isin: str | None = Field(default=None, max_length=30)
    wkn: str | None = Field(default=None, max_length=6)
    import_row_id: UUID | None = None


class ConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")


class ReviewRequest(ConfirmRequest):
    decisions: dict[str, str] = Field(max_length=20)


def get_onboarding_service(
    session: Annotated[AsyncSession, Depends(get_database_session)],
    container: Annotated[ApplicationContainer, Depends(get_container)],
    coverage: Annotated[QuoteCoverageService, Depends(get_quote_coverage_service)],
) -> WarrantOnboardingService:
    sources = WarrantOnboardingSources(
        session,
        container.settings,
        reference_data=ReferenceDataService(SqlAlchemyMarketUnitOfWork(session)),
        gettex=container.gettex,
        coverage=coverage,
        allowed_providers=allowed_warrant_quote_providers(container),
    )
    return WarrantOnboardingService(
        session,
        sources,
        source_policy=sources.source_policy,
    )


@router.post("", response_model=OnboardingPreview)
async def prepare_proposal(
    payload: PrepareRequest,
    service: Annotated[WarrantOnboardingService, Depends(get_onboarding_service)],
) -> OnboardingPreview:
    try:
        return await service.prepare(
            WORKSPACE_ID, isin=payload.isin, wkn=payload.wkn, import_row_id=payload.import_row_id
        )
    except Exception as error:
        raise translate_product_error(error) from error


@router.get("/{proposal_id}", response_model=OnboardingPreview)
async def read_proposal(
    proposal_id: UUID, service: Annotated[WarrantOnboardingService, Depends(get_onboarding_service)]
) -> OnboardingPreview:
    return await service.get(WORKSPACE_ID, proposal_id)


@router.post("/{proposal_id}/review", response_model=OnboardingPreview)
async def review_proposal(
    proposal_id: UUID,
    payload: ReviewRequest,
    service: Annotated[WarrantOnboardingService, Depends(get_onboarding_service)],
) -> OnboardingPreview:
    try:
        return await service.review(WORKSPACE_ID, proposal_id, **payload.model_dump())
    except Exception as error:
        raise translate_product_error(error) from error


@router.post("/{proposal_id}/confirm", response_model=OnboardingResult)
async def confirm_proposal(
    proposal_id: UUID,
    payload: ConfirmRequest,
    service: Annotated[WarrantOnboardingService, Depends(get_onboarding_service)],
) -> OnboardingResult:
    try:
        return await service.confirm(
            WORKSPACE_ID, proposal_id, expected_fingerprint=payload.expected_fingerprint
        )
    except Exception as error:
        raise translate_product_error(error) from error
