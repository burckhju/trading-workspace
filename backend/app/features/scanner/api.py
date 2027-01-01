"""Explicit scanner imports and runs; GET endpoints only read existing evidence."""

from __future__ import annotations

import asyncio
import hashlib
import json
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal, cast
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
)
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer, undefer
from starlette.concurrency import run_in_threadpool

from app.core.di.container import ApplicationContainer
from app.core.di.dependencies import get_container
from app.database.dependencies import get_database_session
from app.features.candidate.domain.runtime_definition import (
    CandidateRuntimeRules,
    adapt_candidate_runtime_definition,
)
from app.features.candidate.service.runtime_readiness import CANDIDATE_MODEL_KEY
from app.features.market_data.service.errors import MarketDataError
from app.features.model.service.runtime_activation_service import RuntimeActivationService
from app.features.notification.service.daily_status import latest_daily_status
from app.features.notification.service.scanner_status import (
    SCANNER_DESTINATION,
    read_scanner_status,
)
from app.features.scanner.gd50 import METHOD_VERSION as GD50_METHOD_VERSION
from app.features.scanner.gd50 import screen_gd50
from app.features.scanner.gd50_collect import Collect, latest_ready_session, sessions_for
from app.features.scanner.gd50_holdings import MAX_FILE_BYTES, Holdings, parse_holdings
from app.features.scanner.handoff import router as handoff_router
from app.features.scanner.inputs import PriceSeries, ScannerInput
from app.features.scanner.persistence import ScannerDataset, ScannerRun
from app.features.scanner.sector_comparison import sector_comparison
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
    method: Literal["FLOW", "GD50"] = "FLOW"


class RunSummary(DatasetSummary):
    dataset_id: UUID
    method_version: str


class RunDetail(RunSummary):
    governance: dict[str, Any]
    result: dict[str, Any]
    sector_comparison: dict[str, Any] | None = None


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
    if inputs.source.startswith(
        ("GD50 · EODHD Sektoren ·", "GD50 · State Street Originale + EODHD ·")
    ):
        raise HTTPException(422, "Quellkennung ist für intern erzeugte EODHD-Abrufe reserviert.")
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
    return await _store_inputs(inputs, payload, digest, session)


async def _store_inputs(
    inputs: ScannerInput, payload: dict[str, Any], digest: str, session: AsyncSession
) -> DatasetSummary:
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


def _detail(
    dataset: ScannerDataset, run: ScannerRun, comparison: dict[str, Any] | None = None
) -> RunDetail:
    return RunDetail(
        **_summary(dataset, run).model_dump(),
        result=run.result,
        governance=run.governance,
        sector_comparison=comparison,
    )


def _project_sectors(payload: dict[str, Any]) -> dict[str, Any]:
    return sector_comparison(ScannerInput.model_validate(payload))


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
    method_version = GD50_METHOD_VERSION if body.method == "GD50" else METHOD_VERSION
    if body.method == "GD50":
        rules, runtime_key, governance = None, "OBSERVATION_ONLY", {"status": "OBSERVATION_ONLY"}
    else:
        rules, runtime_key, governance = await _governance(session, dataset.known_at)
    run = await session.scalar(
        select(ScannerRun).where(
            ScannerRun.dataset_id == dataset.id,
            ScannerRun.method_version == method_version,
            ScannerRun.runtime_key == runtime_key,
        )
    )
    if run is None:
        inputs = await run_in_threadpool(ScannerInput.model_validate, dataset.payload)
        try:
            result = (
                await run_in_threadpool(screen_gd50, inputs)
                if body.method == "GD50"
                else await run_in_threadpool(screen, inputs, rules)
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        run = ScannerRun(
            id=uuid4(),
            dataset_id=dataset.id,
            created_at=utc_now(),
            method_version=method_version,
            runtime_key=runtime_key,
            governance=governance,
            result=result,
        )
        session.add(run)
    comparison = (
        await run_in_threadpool(_project_sectors, dataset.payload)
        if method_version == GD50_METHOD_VERSION
        else None
    )
    detail = _detail(dataset, run, comparison)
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
    dataset, run = row
    comparison = None
    if run.method_version == GD50_METHOD_VERSION:
        payload = await session.scalar(
            select(ScannerDataset.payload).where(
                ScannerDataset.id == dataset.id, ScannerDataset.workspace_id == WORKSPACE_ID
            )
        )
        if payload is not None:
            comparison = await run_in_threadpool(_project_sectors, payload)
    return _detail(dataset, run, comparison)


async def _collect_job(
    status: dict[str, Any],
    container: ApplicationContainer,
    originals: list[Holdings],
    source: str,
    as_of: date,
    cached: list[PriceSeries],
) -> None:
    try:
        inputs = await Collect(container, status).collect(originals, source, as_of, cached)
        payload = inputs.model_dump(mode="json", exclude_none=True)
        digest = hashlib.sha256(
            json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        async with container.database.session_context() as session:
            dataset = await _store_inputs(inputs, payload, digest, session)
            detail = await create_run(RunRequest(dataset_id=dataset.id, method="GD50"), session)
        status.update(state="COMPLETE", phase="Auswertung gespeichert", run_id=str(detail.id))
    except asyncio.CancelledError:
        status.update(state="FAILED", phase="Abruf unterbrochen; kein automatischer Wiederanlauf.")
        raise
    except MarketDataError as exc:
        status.update(state="FAILED", phase=f"EODHD-Abruf beendet ({exc.code}).")
    except ValueError as exc:
        status.update(
            state="FAILED",
            phase=(
                str(exc)[:200]
                if str(exc).startswith(("EODHD-", "Scanner-", "Stichtag", "Zu wenige"))
                else "Bestand oder Kursdaten nicht auswertbar."
            ),
        )
    except Exception:
        # Never expose credentials, paths, provider bodies or HTTP URLs.
        status.update(state="FAILED", phase="Scannerlauf konnte nicht gespeichert werden.")


@router.get("/gd50/telegram-preview")
async def scanner_telegram_preview(
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> dict[str, Any]:
    at = utc_now()
    enabled = container.settings.notification.telegram.scanner_status_opted_in
    delivery = await latest_daily_status(
        container.database, WORKSPACE_ID, destination=SCANNER_DESTINATION
    )
    try:
        market_day = latest_ready_session(at)
    except ValueError:
        return {"enabled": enabled, "last": delivery, "preview": "US-Handelskalender unbekannt."}
    body = await read_scanner_status(container.database, WORKSPACE_ID, market_day, at)
    return {"enabled": enabled, "last": delivery, "preview": body}


@router.get("/gd50/collection")
async def collection_status(request: Request) -> dict[str, Any]:
    value = getattr(request.app.state, "gd50_job", None)
    return cast(dict[str, Any], value).copy() if value is not None else {"state": "IDLE"}


@router.post("/gd50/collection", status_code=202)
async def collect_gd50(
    request: Request,
    background: BackgroundTasks,
    session: Session,
    container: Annotated[ApplicationContainer, Depends(get_container)],
    confirmed: Annotated[bool, Form()],
    originals: Annotated[list[UploadFile] | None, File()] = None,
    sector_only: Annotated[bool, Form()] = False,
) -> dict[str, Any]:
    if not confirmed:
        raise HTTPException(422, "Privaten Abruf aus dem vorhandenen EODHD-Tarif bestätigen.")
    if sector_only and originals:
        raise HTTPException(422, "Für den reinen Sektorvergleich keine Bestandsdateien mitsenden.")
    if not sector_only and not 1 <= len(originals or []) <= 11:
        raise HTTPException(422, "Ein bis elf stichtagsgleiche Originaldateien auswählen.")
    holdings = []
    for original in originals or []:
        try:
            raw = await original.read(MAX_FILE_BYTES + 1)
            holdings.append(await run_in_threadpool(parse_holdings, raw))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        finally:
            await original.close()
    try:
        as_of = latest_ready_session(utc_now()) if sector_only else holdings[0].as_of
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if len({h.etf for h in holdings}) != len(holdings) or any(h.as_of != as_of for h in holdings):
        raise HTTPException(422, "Pro ETF genau eine Originaldatei mit demselben Stichtag.")
    all_symbols = [m.symbol for h in holdings for m in h.members]
    if len(set(all_symbols)) != len(all_symbols) or len(all_symbols) > 800:
        raise HTTPException(422, "Bestandslisten überschneiden sich oder sind zu groß.")
    try:
        sessions_for(as_of, utc_now())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    key = hashlib.sha256("|".join(sorted(h.sha for h in holdings)).encode()).hexdigest()
    preview_source = f"GD50 · EODHD Sektoren · {as_of}"
    source = (
        preview_source
        if sector_only
        else f"GD50 · State Street Originale + EODHD · {as_of} · {key}"
    )
    previous = await session.scalar(
        select(ScannerRun.id)
        .join(ScannerDataset, ScannerRun.dataset_id == ScannerDataset.id)
        .where(
            ScannerDataset.workspace_id == WORKSPACE_ID,
            ScannerDataset.source == source,
            ScannerRun.method_version == GD50_METHOD_VERSION,
        )
        .limit(1)
    )
    if previous:
        return {
            "state": "COMPLETE",
            "phase": "Vorhandener Lauf; kein erneuter Abruf.",
            "run_id": str(previous),
        }
    cached: list[PriceSeries] = []
    if not sector_only:
        preview = await session.scalar(
            select(ScannerDataset.payload)
            .where(
                ScannerDataset.workspace_id == WORKSPACE_ID,
                ScannerDataset.source == preview_source,
            )
            .order_by(ScannerDataset.created_at.desc())
            .limit(1)
        )
        if preview is not None:
            cached = ScannerInput.model_validate(preview).prices
    active = getattr(request.app.state, "gd50_job", None)
    if active is not None and active["state"] == "RUNNING":
        raise HTTPException(409, "Ein Scannerabruf läuft bereits.")
    if container.eodhd is None:
        raise HTTPException(409, "EODHD ist nicht eingerichtet.")
    status = {
        "state": "RUNNING",
        "phase": "Bestandsbelege geprüft",
        "as_of": as_of.isoformat(),
        "processed": 0,
        "expected": 0,
        "call_units": 0,
        "selected_sectors": [],
    }
    request.app.state.gd50_job = status
    background.add_task(_collect_job, status, container, holdings, source, as_of, cached)
    return status.copy()


router.include_router(handoff_router)
