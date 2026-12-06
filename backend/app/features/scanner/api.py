"""Explicit scanner imports and runs; GET endpoints only read existing evidence."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, cast
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer, undefer
from starlette.concurrency import run_in_threadpool

from app.database.dependencies import get_database_session
from app.features.candidate.domain.runtime_definition import (
    CandidateRuntimeRules,
    adapt_candidate_runtime_definition,
)
from app.features.candidate.service.runtime_readiness import CANDIDATE_MODEL_KEY
from app.features.model.service.runtime_activation_service import RuntimeActivationService
from app.features.scanner.handoff import router as handoff_router
from app.features.scanner.inputs import ScannerInput
from app.features.scanner.persistence import ScannerDataset, ScannerRun
from app.features.scanner.service import METHOD_VERSION, screen
from app.features.scanner.template import synthetic_template
from app.shared.utils.datetime import utc_now

router = APIRouter(prefix="/api/v1/scanner", tags=["Aktien-Scanner"])
WORKSPACE_ID = UUID("00000000-0000-4000-8000-000000000001")
MAX_IMPORT_BYTES = 32 * 1024 * 1024
Session = Annotated[AsyncSession, Depends(get_database_session)]


class DatasetSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime
    sha256: str
    as_of: date
    known_at: datetime
    source: str
    data_kind: str
    universe_scope: str
    expected_member_count: int
    member_count: int


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dataset_id: UUID


class RunSummary(DatasetSummary):
    dataset_id: UUID
    method_version: str


class RunDetail(RunSummary):
    governance: dict[str, Any]
    result: dict[str, Any]


@router.get("/template", response_model_exclude_none=True)
def template() -> ScannerInput:
    return synthetic_template()


def _decode_input(raw: bytearray) -> tuple[ScannerInput, dict[str, Any], str]:
    try:
        # JSON decimals are source evidence; converting via binary floats can change sector ranks.
        inputs = ScannerInput.model_validate(json.loads(raw, parse_float=Decimal))
    except ValidationError as exc:
        issues = exc.errors(include_url=False, include_context=False, include_input=False)
        raise RequestValidationError(issues[:20]) from exc
    except (ValueError, RecursionError) as exc:
        raise HTTPException(422, "Der Scannerimport ist kein gültiges JSON-Dokument.") from exc
    if inputs.known_at > utc_now():
        raise HTTPException(422, "Der angegebene Kenntnisstand liegt in der Zukunft.")
    payload = inputs.model_dump(mode="json", exclude_none=True)
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    return inputs, payload, hashlib.sha256(canonical).hexdigest()


async def _read_input(request: Request) -> tuple[ScannerInput, dict[str, Any], str]:
    if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
        raise HTTPException(415, "Für den Scannerimport wird JSON erwartet.")
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > MAX_IMPORT_BYTES:
            raise HTTPException(413, "Der Scannerimport überschreitet 32 MiB.")
        raw.extend(chunk)
    return await run_in_threadpool(_decode_input, raw)


@router.post("/imports", response_model=DatasetSummary, status_code=201)
async def import_dataset(request: Request, session: Session) -> DatasetSummary:
    inputs, payload, digest = await _read_input(request)
    stmt = (
        insert(ScannerDataset)
        .values(
            id=uuid4(),
            workspace_id=WORKSPACE_ID,
            sha256=digest,
            as_of=inputs.as_of,
            source=inputs.source,
            known_at=inputs.known_at,
            created_at=utc_now(),
            expected_member_count=inputs.expected_member_count,
            member_count=len(inputs.members),
            data_kind=inputs.data_kind,
            universe_scope=inputs.universe_scope,
            payload=payload,
        )
        .on_conflict_do_nothing(constraint="uq_scanner_dataset_digest")
    )
    await session.execute(stmt)
    record = await session.scalar(
        select(ScannerDataset)
        .options(defer(ScannerDataset.payload))
        .where(ScannerDataset.workspace_id == WORKSPACE_ID, ScannerDataset.sha256 == digest)
    )
    assert record is not None
    summary = DatasetSummary.model_validate(record)
    await session.commit()
    return summary


@router.get("/imports", response_model=list[DatasetSummary])
async def list_imports(
    session: Session,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[DatasetSummary]:
    records = await session.scalars(
        select(ScannerDataset)
        .options(defer(ScannerDataset.payload))
        .where(ScannerDataset.workspace_id == WORKSPACE_ID)
        .order_by(ScannerDataset.created_at.desc(), ScannerDataset.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return [DatasetSummary.model_validate(row) for row in records]


@router.get("/imports/{dataset_id}")
async def get_input(dataset_id: UUID, session: Session) -> dict[str, Any]:
    value = await session.scalar(
        select(ScannerDataset.payload).where(
            ScannerDataset.workspace_id == WORKSPACE_ID, ScannerDataset.id == dataset_id
        )
    )
    if value is None:
        raise HTTPException(404, "Unbekannter Scannerimport.")
    return cast(dict[str, Any], value)


async def _governance(
    session: AsyncSession, known_at: datetime
) -> tuple[CandidateRuntimeRules | None, str, dict[str, Any]]:
    governance: dict[str, Any] = {"model_key": CANDIDATE_MODEL_KEY, "status": "UNAVAILABLE"}
    key = "UNAVAILABLE"
    try:
        model = await RuntimeActivationService(session).resolve_by_key(
            workspace_id=WORKSPACE_ID,
            model_key=CANDIDATE_MODEL_KEY,
            as_of=known_at,
        )
        if model is None:
            return None, key, governance
        key = str(model.activation_id)
        governance.update(
            activation_id=key,
            activated_at=model.activated_at.isoformat(),
            model_version_id=str(model.model_version_id),
            model_version=model.model_version,
            definition=model.definition,
        )
        rules = adapt_candidate_runtime_definition(
            model_key=model.model_key,
            version=model.model_version,
            definition=model.definition,
        )
    except ValueError as exc:
        governance["reason"] = str(exc)
        return None, key, governance
    governance["status"] = "EXECUTABLE"
    return rules, key, governance


def _summary(dataset: ScannerDataset, run: ScannerRun) -> RunSummary:
    data = DatasetSummary.model_validate(dataset).model_dump()
    data.update(
        id=run.id,
        dataset_id=dataset.id,
        created_at=run.created_at,
        method_version=run.method_version,
    )
    return RunSummary(**data)


def _detail(dataset: ScannerDataset, run: ScannerRun) -> RunDetail:
    return RunDetail(
        **_summary(dataset, run).model_dump(), result=run.result, governance=run.governance
    )


@router.post("/runs", response_model=RunDetail, status_code=201)
async def create_run(body: RunRequest, session: Session) -> RunDetail:
    # Serialize retries of this dataset while independent datasets can run concurrently.
    dataset = await session.scalar(
        select(ScannerDataset)
        .where(ScannerDataset.id == body.dataset_id, ScannerDataset.workspace_id == WORKSPACE_ID)
        .with_for_update()
    )
    if dataset is None:
        raise HTTPException(404, "Unbekannter Scannerimport.")
    rules, runtime_key, governance = await _governance(session, dataset.known_at)
    run = await session.scalar(
        select(ScannerRun).where(
            ScannerRun.dataset_id == dataset.id,
            ScannerRun.method_version == METHOD_VERSION,
            ScannerRun.runtime_key == runtime_key,
        )
    )
    if run is None:
        inputs = await run_in_threadpool(ScannerInput.model_validate, dataset.payload)
        run = ScannerRun(
            id=uuid4(),
            dataset_id=dataset.id,
            created_at=utc_now(),
            method_version=METHOD_VERSION,
            runtime_key=runtime_key,
            governance=governance,
            result=await run_in_threadpool(screen, inputs, rules),
        )
        session.add(run)
    detail = _detail(dataset, run)
    await session.commit()
    return detail


@router.get("/runs", response_model=list[RunSummary])
async def list_runs(
    session: Session,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[RunSummary]:
    rows = await session.execute(
        select(ScannerDataset, ScannerRun)
        .join(ScannerRun, ScannerRun.dataset_id == ScannerDataset.id)
        .options(
            defer(ScannerDataset.payload), defer(ScannerRun.result), defer(ScannerRun.governance)
        )
        .where(ScannerDataset.workspace_id == WORKSPACE_ID)
        .order_by(ScannerRun.created_at.desc(), ScannerRun.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return [_summary(dataset, run) for dataset, run in rows]


@router.get("/runs/{run_id}", response_model=RunDetail)
async def read_run(run_id: UUID, session: Session) -> RunDetail:
    rows = await session.execute(
        select(ScannerDataset, ScannerRun)
        .join(ScannerRun, ScannerRun.dataset_id == ScannerDataset.id)
        .options(defer(ScannerDataset.payload), undefer(ScannerRun.result))
        .where(ScannerDataset.workspace_id == WORKSPACE_ID, ScannerRun.id == run_id)
    )
    row = rows.one_or_none()
    if row is None:
        raise HTTPException(404, "Unbekannter Scannerlauf.")
    return _detail(row[0], row[1])


router.include_router(handoff_router)
