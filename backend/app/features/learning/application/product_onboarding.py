"""Public import identity and confirmed-product handoff for Product onboarding.

Reading does not accept an observation or change its manual resolution. Attaching
a confirmed product fills only unresolved identities in the caller's transaction.
Prices in an imported recommendation are deliberately not exposed as execution facts.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.learning.application.bulk_import_service import (
    BulkImportError,
    ExternalObservationBulkImportService,
)
from app.features.learning.persistence.bulk_import_models import (
    ExternalObservationImportFileModel,
)
from app.features.learning.persistence.models import ExternalObservationImportRowModel
from app.features.market.contracts import is_canonical_isin
from app.features.product.service.application import WarrantService
from app.features.product.service.errors import WarrantNotFound

LOCAL_ACTOR_ID = UUID("00000000-0000-4000-8000-000000000002")


class ProductImportIdentityError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class ImportedProductIdentity:
    isin: str
    import_row_id: UUID
    source_reference: str
    source_sha256: str
    source_fingerprint: str
    observed_at: datetime
    underlying_id: UUID | None
    product_id: UUID | None
    job_id: UUID | None = None
    row_fingerprint: str | None = None
    wkn: str | None = None


def _conflict(message: str) -> ProductImportIdentityError:
    return ProductImportIdentityError("IMPORT_IDENTITY_CONFLICT", message)


def _isin(value: object) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not is_canonical_isin(value.strip().upper()):
        raise ProductImportIdentityError(
            "IMPORT_ISIN_INVALID", "Die Produkt-ISIN im Import ist ungültig."
        )
    return value.strip().upper()


def _hash(material: dict[str, object]) -> str:
    return hashlib.sha256(
        json.dumps(material, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _row_fingerprint(
    row: ExternalObservationImportRowModel, file: ExternalObservationImportFileModel
) -> str:
    # Product creation may change WKN lookup results, but must never change the
    # exact source row/file already reviewed and locked by the caller.
    return _hash(
        {
            "workspace_id": str(row.workspace_id),
            "row_id": str(row.id),
            "batch_id": str(row.batch_id),
            "row_updated_at": row.updated_at.isoformat(),
            "disposition": row.disposition,
            "validation_status": row.validation_status,
            "payload": row.raw_payload,
            "resolved_product_id": str(row.resolved_product_id),
            "resolved_underlying_id": str(row.resolved_underlying_id),
            "accepted_version_id": str(row.accepted_external_observation_version_id),
            "file_id": str(file.id),
            "job_id": str(file.job_id),
            "file_updated_at": file.updated_at.isoformat(),
            "file_status": file.status,
            "file_sha256": file.content_hash,
        }
    )


async def _read_source(
    session: AsyncSession, workspace_id: UUID, import_row_id: UUID, *, lock: bool
) -> tuple[ExternalObservationImportRowModel, ExternalObservationImportFileModel]:
    row_query = select(ExternalObservationImportRowModel).where(
        ExternalObservationImportRowModel.id == import_row_id,
        ExternalObservationImportRowModel.workspace_id == workspace_id,
    )
    if lock:
        row_query = row_query.with_for_update().execution_options(populate_existing=True)
    row = await session.scalar(row_query)
    if row is None:
        raise ProductImportIdentityError(
            "IMPORT_ROW_NOT_FOUND", "Die Importzeile ist in diesem Arbeitsbereich nicht vorhanden."
        )
    if row.disposition == "DISCARDED":
        raise ProductImportIdentityError(
            "IMPORT_ROW_DISCARDED", "Die Importzeile wurde bereits verworfen."
        )
    file_query = select(ExternalObservationImportFileModel).where(
        ExternalObservationImportFileModel.import_batch_id == row.batch_id,
        ExternalObservationImportFileModel.workspace_id == workspace_id,
    )
    if lock:
        file_query = file_query.with_for_update().execution_options(populate_existing=True)
    files = list(await session.scalars(file_query))
    if len(files) != 1 or files[0].status not in {"PARSED", "REVIEW_REQUIRED", "COMPLETED"}:
        raise ProductImportIdentityError(
            "IMPORT_SOURCE_UNAVAILABLE", "Der genaue Dateibeleg des Imports fehlt oder ist unklar."
        )
    return row, files[0]


class ProductOnboardingImportReader:
    def __init__(self, session: AsyncSession, products: WarrantService | None = None) -> None:
        self._session = session
        self._products = products if products is not None else WarrantService(session)

    async def read(
        self,
        workspace_id: UUID,
        import_row_id: UUID,
        explicit_isin: str | None = None,
        *,
        lock: bool = False,
    ) -> ImportedProductIdentity:
        row, file = await _read_source(self._session, workspace_id, import_row_id, lock=lock)
        payload = row.raw_payload
        issues = payload.get("validation_issues")
        if isinstance(issues, list) and any(
            isinstance(issue, dict)
            and issue.get("code") in {"DERIVATIVE_ISIN_CONFLICT", "DERIVATIVE_ISIN_INVALID"}
            for issue in issues
        ):
            raise _conflict(
                "Die Produktkennungen im Originalimport sind widersprüchlich oder ungültig."
            )
        source_isin = _isin(payload.get("derivative_isin"))
        supplied_isin = _isin(explicit_isin)
        source_wkn = payload.get("derivative_wkn")
        wkn = source_wkn.strip().upper() if isinstance(source_wkn, str) else None
        product = None
        if row.resolved_product_id is not None:
            try:
                product = await self._products.get(workspace_id, row.resolved_product_id)
            except WarrantNotFound as error:
                raise _conflict(
                    "Der zugeordnete Optionsschein ist nicht mehr verfügbar."
                ) from error
            if wkn and product.wkn != wkn:
                raise _conflict("Die zugeordnete Produkt-ID passt nicht zur WKN des Imports.")
        elif wkn:
            matches = [item for item in await self._products.list(workspace_id) if item.wkn == wkn]
            if len(matches) > 1:
                raise _conflict("Die Produkt-WKN ist im vorhandenen Bestand nicht eindeutig.")
            product = matches[0] if matches else None
        known_isin = _isin(product.isin) if product is not None else None
        identities = {value for value in (source_isin, supplied_isin, known_isin) if value}
        if len(identities) > 1:
            raise _conflict(
                "Import, angegebene ISIN und vorhandener Optionsschein widersprechen sich."
            )
        if not identities:
            raise ProductImportIdentityError(
                "IMPORT_ISIN_REQUIRED",
                "Im Import fehlt die Produkt-ISIN. Bitte die genaue ISIN einmal ergänzen.",
            )
        underlying_id = row.resolved_underlying_id
        if product is not None:
            if underlying_id is not None and product.underlying_id != underlying_id:
                raise _conflict("Der zugeordnete Optionsschein gehört zu einem anderen Basiswert.")
            underlying_id = product.underlying_id
        isin = next(iter(identities))
        source_reference = (
            f"learning-import:{file.job_id}/file:{file.id}/row:{row.id};"
            f"batch:{row.batch_id};sha256:{file.content_hash}"
        )
        row_fingerprint = _row_fingerprint(row, file)
        fingerprint = _hash(
            {
                "row_fingerprint": row_fingerprint,
                "product_id": str(product.id) if product is not None else None,
                "product_isin": known_isin,
                "product_wkn": product.wkn if product is not None else None,
                "underlying_id": str(underlying_id),
                "isin": isin,
            }
        )
        return ImportedProductIdentity(
            isin=isin,
            import_row_id=row.id,
            source_reference=source_reference,
            source_sha256=file.content_hash,
            source_fingerprint=fingerprint,
            observed_at=row.updated_at,
            underlying_id=underlying_id,
            product_id=product.id if product is not None else None,
            job_id=file.job_id,
            row_fingerprint=row_fingerprint,
            wkn=wkn,
        )


class ProductOnboardingImportService:
    """Attach only the reviewed exact product; the caller commits or rolls back.

    The caller reads with ``lock=True`` and checks the proposal fingerprint before
    creating/updating a product. This method retains those locks and validates the
    unchanged import source without resolving its WKN again after product creation.
    Observation acceptance remains the existing, separately confirmed import step.
    """

    def __init__(
        self,
        session: AsyncSession,
        products: WarrantService | None = None,
        imports: ExternalObservationBulkImportService | None = None,
    ) -> None:
        self._session = session
        self._products = products if products is not None else WarrantService(session)
        self._imports = (
            imports if imports is not None else ExternalObservationBulkImportService(session)
        )

    async def attach_confirmed(
        self,
        workspace_id: UUID,
        identity: ImportedProductIdentity,
        product_id: UUID,
        underlying_id: UUID,
        *,
        actor_id: UUID = LOCAL_ACTOR_ID,
    ) -> None:
        row, file = await _read_source(
            self._session, workspace_id, identity.import_row_id, lock=True
        )
        if identity.job_id != file.job_id or identity.source_sha256 != file.content_hash:
            raise _conflict("Der Importbeleg hat sich seit der Vorschau geändert.")
        try:
            product = await self._products.get(workspace_id, product_id)
        except WarrantNotFound as error:
            raise _conflict("Der bestätigte Optionsschein ist nicht mehr verfügbar.") from error
        source_isin = _isin(row.raw_payload.get("derivative_isin"))
        source_wkn = row.raw_payload.get("derivative_wkn")
        wkn = source_wkn.strip().upper() if isinstance(source_wkn, str) else None
        if product.isin != identity.isin or (source_isin and source_isin != product.isin):
            raise _conflict("Der bestätigte Optionsschein passt nicht zur ISIN des Imports.")
        if wkn and product.wkn != wkn:
            raise _conflict("Der bestätigte Optionsschein passt nicht zur WKN des Imports.")
        if product.underlying_id != underlying_id:
            raise _conflict("Der bestätigte Optionsschein gehört zu einem anderen Basiswert.")
        if row.resolved_product_id not in {None, product_id} or row.resolved_underlying_id not in {
            None,
            underlying_id,
        }:
            raise _conflict("Eine bestehende manuelle Importzuordnung bleibt unverändert.")
        if (
            row.resolved_product_id == product_id
            and row.resolved_underlying_id == underlying_id
            and row.validation_status == "VALID"
            and row.disposition in {"PENDING", "ACCEPTED"}
        ):
            return
        if identity.row_fingerprint != _row_fingerprint(row, file):
            raise _conflict("Die Importzeile hat sich seit der Vorschau geändert.")
        if row.disposition != "PENDING":
            raise _conflict("Eine bereits abgeschlossene Importzeile wird nicht neu zugeordnet.")
        try:
            await self._imports.resolve_review_row(
                workspace_id=workspace_id,
                job_id=file.job_id,
                row_id=row.id,
                underlying_id=underlying_id,
                product_id=product_id,
                actor_id=actor_id,
                commit=False,
            )
        except BulkImportError as error:
            raise _conflict(
                "Die Importzuordnung ist nicht mehr möglich; bitte die Vorschau prüfen."
            ) from error
