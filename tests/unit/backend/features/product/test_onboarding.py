"""Synthetic proposal journeys with real ORM transactions and database constraints."""

from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event, func, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.database.base import Base
from app.features.learning.application.product_onboarding import (
    ImportedProductIdentity,
    ProductImportIdentityError,
)
from app.features.market.persistence.models import (
    CurrencyModel,
    IssuerModel,
    ListingModel,
    TradingVenueModel,
    UnderlyingModel,
    WorkspaceModel,
)
from app.features.market_data.persistence.models import WarrantProviderMappingModel
from app.features.product.domain.models import WarrantLifecycle
from app.features.product.domain.onboarding import (
    OnboardingCheck,
    OnboardingDocument,
    OnboardingEvidence,
    OnboardingFact,
    OnboardingListing,
    OnboardingReadiness,
    OnboardingSource,
)
from app.features.product.persistence.models import (
    GettexSetupRequestModel,
    WarrantListingModel,
    WarrantModel,
    WarrantTermsVersionModel,
)
from app.features.product.persistence.onboarding import WarrantOnboardingProposalModel
from app.features.product.persistence.review_evidence import ProductReviewDocumentModel
from app.features.product.service.application import WarrantService
from app.features.product.service.onboarding import WarrantOnboardingService
from app.features.product.service.onboarding_fields import canonical_value


def synthetic_isin(serial: int) -> str:
    prefix = f"DE000TST{serial:03}"
    expanded = "".join(str(int(char, 36)) for char in prefix)
    for digit in range(10):
        numbers = [int(value) for value in (expanded + str(digit))[::-1]]
        total = sum(
            (number * 2 // 10 + number * 2 % 10) if index % 2 else number
            for index, number in enumerate(numbers)
        )
        if total % 10 == 0:
            return prefix + str(digit)
    raise AssertionError("checksum")


class Sources:
    def __init__(self, evidence):
        self.evidence = evidence
        self.calls = 0
        self.acquisitions = []

    async def collect(self, workspace_id, isin, *, acquire=True):
        self.calls += 1
        self.acquisitions.append(acquire)
        return self.evidence


@pytest.fixture
def context():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")

    models = [
        WorkspaceModel,
        CurrencyModel,
        TradingVenueModel,
        IssuerModel,
        UnderlyingModel,
        ListingModel,
        WarrantModel,
        WarrantListingModel,
        WarrantTermsVersionModel,
        GettexSetupRequestModel,
        WarrantOnboardingProposalModel,
        ProductReviewDocumentModel,
        WarrantProviderMappingModel,
    ]
    Base.metadata.create_all(engine, tables=[model.__table__ for model in models])
    # SQLite ignores postgresql_where. Mirror the production partial uniqueness
    # rather than accidentally imposing uniqueness over all historical terms.
    with engine.begin() as connection:
        connection.exec_driver_sql("DROP INDEX uq_warrant_terms_versions_open")
        connection.exec_driver_sql(
            "CREATE UNIQUE INDEX uq_warrant_terms_versions_open ON "
            "warrant_terms_versions(warrant_id) WHERE effective_to IS NULL"
        )
    now = datetime.now(UTC)
    workspace, issuer, underlying, venue = (uuid4() for _ in range(4))
    underlying_isin = synthetic_isin(999)
    with engine.begin() as connection:
        connection.execute(
            insert(WorkspaceModel), {"id": workspace, "name": "Synthetic", "created_at": now}
        )
        connection.execute(
            insert(CurrencyModel),
            [
                dict(
                    code=code,
                    name=code,
                    minor_unit=2,
                    is_active=True,
                    reference_version="synthetic",
                    created_at=now,
                    updated_at=now,
                )
                for code in ("EUR", "USD")
            ],
        )
        connection.execute(
            insert(TradingVenueModel),
            dict(
                id=venue,
                mic="MUND",
                name="Synthetic venue",
                country_code="DE",
                timezone="Europe/Berlin",
                is_active=True,
                reference_version="synthetic",
                created_at=now,
                updated_at=now,
            ),
        )
        connection.execute(
            insert(IssuerModel),
            dict(
                id=issuer,
                legal_name="Synthetic Issuer",
                display_name="Synthetic Issuer",
                created_at=now,
                updated_at=now,
            ),
        )
        connection.execute(
            insert(UnderlyingModel),
            dict(
                id=underlying,
                workspace_id=workspace,
                type="STOCK",
                name="Synthetic underlying",
                isin=underlying_isin,
                lifecycle_status="ACTIVE",
                quality_status="COMPLETE",
                version=1,
                created_at=now,
                updated_at=now,
                data_origin="MANUAL",
            ),
        )
    with Session(engine, expire_on_commit=False, autoflush=False) as sync:
        session = MagicMock(spec=AsyncSession)
        for name in ("get", "scalar", "scalars", "execute", "flush", "commit", "rollback"):
            setattr(session, name, AsyncMock(side_effect=getattr(sync, name)))
        session.add_all.side_effect = sync.add_all
        session.add.side_effect = sync.add
        session.get_bind.return_value = sync.get_bind()
        session.no_autoflush = sync.no_autoflush
        source = OnboardingSource(
            "OFFICIAL_KID",
            "https://kid.bnpparibas.com/synthetic.pdf",
            "Synthetisches Original",
            now,
            "a" * 64,
        )
        values = {
            "display_name": "Gleicher synthetischer Produktname",
            "issuer_id": str(issuer),
            "underlying_isin": underlying_isin,
            "option_direction": "CALL",
            "strike": "125",
            "strike_currency_code": "USD",
            "ratio": "0.1",
            "maturity_date": "2099-12-10",
            "product_currency": "EUR",
            "payment_on": "2099-12-15",
        }
        evidence = OnboardingEvidence(
            facts=tuple(OnboardingFact(key, value, source) for key, value in values.items())
        )
        sources = Sources(evidence)
        imports = SimpleNamespace(read=AsyncMock())
        import_writer = SimpleNamespace(attach_confirmed=AsyncMock())
        service = WarrantOnboardingService(
            session, sources, imports=imports, import_writer=import_writer
        )
        yield SimpleNamespace(
            engine=engine,
            sync=sync,
            session=session,
            workspace=workspace,
            issuer=issuer,
            underlying=underlying,
            venue=venue,
            source=source,
            sources=sources,
            imports=imports,
            import_writer=import_writer,
            service=service,
            now=now,
        )
    engine.dispose()


def fields(preview):
    return {field.key: field for field in preview.fields}


async def prepare(context, serial=1):
    return await context.service.prepare(context.workspace, isin=synthetic_isin(serial))


async def confirm(context, preview):
    return await context.service.confirm(
        context.workspace, preview.proposal_id, expected_fingerprint=preview.fingerprint
    )


@pytest.mark.asyncio
async def test_exact_input_and_import_have_same_values_and_preview_does_not_create(context):
    manual = await prepare(context)
    row_id = uuid4()
    context.imports.read.return_value = ImportedProductIdentity(
        synthetic_isin(1),
        row_id,
        "learning-import:synthetic",
        "b" * 64,
        "c" * 64,
        context.now,
        context.underlying,
        None,
    )
    imported = await context.service.prepare(context.workspace, import_row_id=row_id)
    assert {key: value.proposed_value for key, value in fields(manual).items()} == {
        key: value.proposed_value for key, value in fields(imported).items()
    }
    assert manual.can_confirm and imported.can_confirm
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 0
    assert context.sync.scalar(select(func.count()).select_from(GettexSetupRequestModel)) == 0
    assert (
        context.sync.scalar(select(func.count()).select_from(WarrantOnboardingProposalModel)) == 2
    )
    assert any(fact.source.kind == "IMPORT" for fact in fields(imported)["underlying_id"].sources)


@pytest.mark.asyncio
async def test_confirmation_is_durable_idempotent_and_independent_from_missing_quote(context):
    preview = await prepare(context)
    assert preview.readiness.route.state == preview.readiness.bid.state == "OPEN"
    result = await confirm(context, preview)
    assert result.outcome == "CONFIRMED" and result.product_id is not None
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 1
    assert context.sync.scalar(select(func.count()).select_from(WarrantTermsVersionModel)) == 1
    assert context.sync.scalar(select(GettexSetupRequestModel.isin)) == synthetic_isin(1)
    stored = context.sync.get(WarrantOnboardingProposalModel, preview.proposal_id)
    assert stored.product_id == result.product_id
    assert stored.evidence["facts"][0]["source"]["sha256"] == "a" * 64
    owner = WarrantService(context.session)
    product = await owner.get(context.workspace, result.product_id)
    await owner.change_status(
        context.workspace, product.id, product.version, WarrantLifecycle.INACTIVE
    )
    context.sources.evidence = OnboardingEvidence(issues=("QUOTE_TEMPORARILY_UNAVAILABLE",))
    replay = await WarrantOnboardingService(context.session, context.sources).confirm(
        context.workspace, preview.proposal_id, expected_fingerprint=preview.fingerprint
    )
    assert replay.replayed and replay.product_id == result.product_id
    assert context.sources.calls == 1
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 1


@pytest.mark.asyncio
async def test_same_display_name_with_different_isins_stays_separate(context):
    first, second = await prepare(context, 1), await prepare(context, 2)
    one, two = await confirm(context, first), await confirm(context, second)
    assert one.product_id != two.product_id
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 2


@pytest.mark.asyncio
async def test_contradictory_documents_are_visible_and_require_one_reviewed_decision(context):
    alternative = replace(
        context.source, reference="https://kid.sgmarkets.com/synthetic", sha256="d" * 64
    )
    context.sources.evidence = replace(
        context.sources.evidence,
        facts=(*context.sources.evidence.facts, OnboardingFact("strike", "150", alternative)),
    )
    preview = await prepare(context)
    assert not preview.can_confirm
    assert fields(preview)["strike"].status == "CONFLICT"
    assert {fact.value for fact in fields(preview)["strike"].sources} == {"125", "150"}
    with pytest.raises(ApplicationError, match="Pflichtangaben"):
        await confirm(context, preview)
    reviewed = await context.service.review(
        context.workspace,
        preview.proposal_id,
        expected_fingerprint=preview.fingerprint,
        decisions={"strike": "150"},
    )
    assert reviewed.can_confirm
    assert (await confirm(context, reviewed)).outcome == "CONFIRMED"
    assert str(context.sync.scalar(select(WarrantTermsVersionModel.strike))) == "150.00000000"


@pytest.mark.asyncio
async def test_optional_conflict_blocks_only_its_fact_not_product_confirmation(context):
    context.sources.evidence = replace(
        context.sources.evidence,
        facts=(
            *context.sources.evidence.facts,
            OnboardingFact("payment_on", "2099-12-16", context.source),
        ),
    )
    preview = await prepare(context)
    assert preview.can_confirm
    assert fields(preview)["payment_on"].status == "CONFLICT"
    assert fields(preview)["payment_on"].proposed_value is None
    assert fields(preview)["maturity_date"].proposed_value == "2099-12-10"
    assert (await confirm(context, preview)).outcome == "CONFIRMED"


@pytest.mark.asyncio
async def test_stale_underlying_reference_returns_updated_preview_before_writing(context):
    preview = await prepare(context)
    underlying = context.sync.get(UnderlyingModel, context.underlying)
    underlying.name = "Updated synthetic name"
    underlying.version += 1
    context.sync.commit()
    result = await confirm(context, preview)
    assert result.outcome == "REFRESHED"
    assert result.proposal.fingerprint != preview.fingerprint
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 0
    assert (await confirm(context, result.proposal)).outcome == "CONFIRMED"


@pytest.mark.asyncio
async def test_changed_source_permission_refreshes_preview_before_product_write(context):
    preview = await prepare(context)
    # A later HTTP request receives the current source policy from the existing
    # provider owner. Its older preview must not authorize different routes.
    context.service = WarrantOnboardingService(
        context.session,
        context.sources,
        imports=context.imports,
        import_writer=context.import_writer,
        source_policy="changed-provider-permission",
    )
    result = await confirm(context, preview)
    assert result.outcome == "REFRESHED"
    assert result.proposal.fingerprint != preview.fingerprint
    assert result.proposal.can_confirm
    assert fields(result.proposal)["strike"].proposed_value == "125"
    assert context.sources.acquisitions[-1] is False
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 0
    assert (await confirm(context, result.proposal)).outcome == "CONFIRMED"


@pytest.mark.asyncio
async def test_stale_import_returns_current_preview_without_changing_import(context):
    row_id = uuid4()
    original = ImportedProductIdentity(
        synthetic_isin(1),
        row_id,
        "learning-import:synthetic",
        "b" * 64,
        "c" * 64,
        context.now,
        context.underlying,
        None,
    )
    context.imports.read.return_value = original
    preview = await context.service.prepare(context.workspace, import_row_id=row_id)
    context.imports.read.return_value = replace(original, source_fingerprint="d" * 64)
    result = await confirm(context, preview)
    assert result.outcome == "REFRESHED"
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 0


@pytest.mark.asyncio
async def test_existing_product_proposal_preserves_manual_mapping_and_terms_until_confirmation(
    context,
):
    created = await confirm(context, await prepare(context))
    owner = WarrantService(context.session)
    listing = await owner.add_listing(
        context.workspace,
        created.product_id,
        trading_venue_id=context.venue,
        symbol="SYNTH",
        quotation_currency_code="EUR",
    )
    mapping = WarrantProviderMappingModel(
        id=uuid4(),
        workspace_id=context.workspace,
        warrant_listing_id=listing.id,
        provider="GETTEX_DELAYED",
        provider_symbol=synthetic_isin(1),
        provider_exchange_code="MUND",
        status="DISABLED",
        validated_at=None,
        validation_message="Manual choice",
        identity_evidence={"manual": True},
        created_at=context.now,
        updated_at=context.now,
        version=7,
    )
    context.sync.add(mapping)
    context.sync.commit()
    context.sources.evidence = replace(
        context.sources.evidence,
        facts=tuple(
            replace(fact, value="130") if fact.key == "strike" else fact
            for fact in context.sources.evidence.facts
        ),
    )
    preview = await prepare(context)
    assert fields(preview)["strike"].current_value == "125"
    assert not preview.can_confirm
    assert context.sync.scalar(select(func.count()).select_from(WarrantTermsVersionModel)) == 1
    checked = await context.service.review(
        context.workspace,
        preview.proposal_id,
        expected_fingerprint=preview.fingerprint,
        decisions={"strike": "130"},
    )
    result = await confirm(context, checked)
    assert result.product_id == created.product_id
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 1
    assert context.sync.scalar(select(func.count()).select_from(WarrantTermsVersionModel)) == 2
    context.sync.refresh(mapping)
    assert mapping.version == 7 and mapping.status.value == "DISABLED"
    assert mapping.identity_evidence == {"manual": True}
    assert mapping.validation_message == "Manual choice"


@pytest.mark.asyncio
async def test_second_proposal_after_other_confirmation_refreshes_instead_of_duplicate(context):
    one, two = await prepare(context), await prepare(context)
    saved = await confirm(context, one)
    changed = await confirm(context, two)
    assert changed.outcome == "REFRESHED"
    assert changed.proposal.existing_product_id == saved.product_id
    repeated = await confirm(context, changed.proposal)
    assert repeated.product_id == saved.product_id
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 1


@pytest.mark.asyncio
async def test_unrelated_workspace_and_unreviewed_values_are_rejected(context):
    preview = await prepare(context)
    with pytest.raises(ApplicationError, match="nicht vorhanden"):
        await context.service.confirm(
            uuid4(), preview.proposal_id, expected_fingerprint=preview.fingerprint
        )
    with pytest.raises(ApplicationError, match="Belegfelder"):
        await context.service.review(
            context.workspace,
            preview.proposal_id,
            expected_fingerprint=preview.fingerprint,
            decisions={"execution_currency": "USD"},
        )
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 0


@pytest.mark.asyncio
async def test_later_quote_status_does_not_change_prepared_product_input(context):
    preview = await prepare(context)
    context.sources.evidence = replace(
        context.sources.evidence,
        readiness=OnboardingReadiness(
            OnboardingCheck("CONFIRMED", "Route ready"),
            OnboardingCheck("OPEN", "Quote stale"),
            OnboardingCheck("OPEN", "No purchase"),
        ),
    )
    result = await confirm(context, preview)
    assert result.outcome == "CONFIRMED"
    assert context.sources.calls == 1


@pytest.mark.asyncio
async def test_stale_reference_retains_reviewed_choice_and_never_fetches_under_locks(context):
    context.sources.evidence = replace(
        context.sources.evidence,
        facts=(*context.sources.evidence.facts, OnboardingFact("strike", "150", context.source)),
    )
    draft = await prepare(context)
    checked = await context.service.review(
        context.workspace,
        draft.proposal_id,
        expected_fingerprint=draft.fingerprint,
        decisions={"strike": "150"},
    )
    underlying = context.sync.get(UnderlyingModel, context.underlying)
    underlying.name = "Changed source label"
    underlying.version += 1
    context.sync.commit()
    stale = await confirm(context, checked)
    assert stale.outcome == "REFRESHED"
    assert fields(stale.proposal)["strike"].proposed_value == "150"
    assert fields(stale.proposal)["strike"].status == "DECIDED"
    assert context.sources.acquisitions == [True, False]
    assert (await confirm(context, stale.proposal)).outcome == "CONFIRMED"
    assert context.sources.acquisitions == [True, False]


@pytest.mark.asyncio
async def test_distinct_listing_currencies_remain_per_venue_and_not_contract_currency(context):
    other_venue = uuid4()
    context.sync.add(
        TradingVenueModel(
            id=other_venue,
            mic="XSTU",
            name="Second synthetic venue",
            country_code="DE",
            timezone="Europe/Berlin",
            is_active=True,
            reference_version="synthetic",
            created_at=context.now,
            updated_at=context.now,
        )
    )
    context.sync.commit()
    context.sources.evidence = replace(
        context.sources.evidence,
        listings=(
            OnboardingListing("MUND", "EUR", context.source),
            OnboardingListing("XSTU", "USD", context.source),
        ),
    )
    preview = await prepare(context)
    assert preview.can_confirm
    assert "quotation_currency" not in fields(preview)
    assert fields(preview)["product_currency"].proposed_value == "EUR"
    assert fields(preview)["strike_currency_code"].proposed_value == "USD"
    assert fields(preview)["underlying_currency"].proposed_value is None
    await confirm(context, preview)
    assert {
        (listing.trading_venue_id, listing.quotation_currency_code)
        for listing in context.sync.scalars(select(WarrantListingModel))
    } == {(context.venue, "EUR"), (other_venue, "USD")}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "failure",
    [RuntimeError("Synthetic owner failure"), IntegrityError("INSERT", {}, Exception("FK failed"))],
)
async def test_failed_document_save_rolls_back_product_and_does_not_hide_integrity_errors(
    context, failure
):
    draft = await prepare(context)
    context.service._save_documents = AsyncMock(side_effect=failure)
    with pytest.raises(type(failure)):
        await confirm(context, draft)
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 0
    assert context.sync.scalar(select(func.count()).select_from(GettexSetupRequestModel)) == 0
    assert context.sync.get(WarrantOnboardingProposalModel, draft.proposal_id).product_id is None


@pytest.mark.asyncio
async def test_import_identity_is_locked_and_attached_in_same_confirmation(context):
    identity = ImportedProductIdentity(
        synthetic_isin(1),
        uuid4(),
        "learning-import:synthetic",
        "b" * 64,
        "c" * 64,
        context.now,
        context.underlying,
        None,
        wkn="TST001",
    )
    context.imports.read.return_value = identity
    draft = await context.service.prepare(context.workspace, import_row_id=identity.import_row_id)
    assert fields(draft)["wkn"].proposed_value == "TST001"
    result = await confirm(context, draft)
    context.imports.read.assert_awaited_with(
        context.workspace, identity.import_row_id, identity.isin, lock=True
    )
    context.import_writer.attach_confirmed.assert_awaited_once_with(
        context.workspace, identity, result.product_id, context.underlying
    )
    assert context.sync.get(WarrantModel, result.product_id).wkn == "TST001"
    replay = await confirm(context, draft)
    assert replay.replayed
    assert context.import_writer.attach_confirmed.await_count == 1


@pytest.mark.asyncio
async def test_conflicting_import_wkn_requires_matching_original_decision(context):
    identity = ImportedProductIdentity(
        synthetic_isin(1),
        uuid4(),
        "learning-import:synthetic",
        "b" * 64,
        "c" * 64,
        context.now,
        context.underlying,
        None,
        wkn="TST001",
    )
    context.imports.read.return_value = identity
    context.sources.evidence = replace(
        context.sources.evidence,
        facts=(*context.sources.evidence.facts, OnboardingFact("wkn", "TST002", context.source)),
    )
    draft = await context.service.prepare(context.workspace, import_row_id=identity.import_row_id)
    wkn = fields(draft)["wkn"]
    assert wkn.required and wkn.status == "CONFLICT" and not draft.can_confirm
    assert {option.value for option in wkn.options} == {"TST001"}
    assert {fact.value for fact in wkn.sources} == {"TST001", "TST002"}
    with pytest.raises(ApplicationError, match="Importkennung"):
        await context.service.review(
            context.workspace,
            draft.proposal_id,
            expected_fingerprint=draft.fingerprint,
            decisions={"wkn": "TST002"},
        )


@pytest.mark.asyncio
async def test_import_attachment_failure_refreshes_without_partial_product(context):
    identity = ImportedProductIdentity(
        synthetic_isin(1),
        uuid4(),
        "learning-import:synthetic",
        "b" * 64,
        "c" * 64,
        context.now,
        context.underlying,
        None,
    )
    context.imports.read.return_value = identity
    context.import_writer.attach_confirmed.side_effect = ProductImportIdentityError(
        "IMPORT_IDENTITY_CONFLICT", "Die Importzuordnung hat sich geändert."
    )
    draft = await context.service.prepare(context.workspace, import_row_id=identity.import_row_id)
    result = await confirm(context, draft)
    assert result.outcome == "REFRESHED" and not result.proposal.can_confirm
    assert "Die Importzuordnung hat sich geändert." in result.proposal.open_evidence
    assert context.sync.scalar(select(func.count()).select_from(WarrantModel)) == 0
    assert context.sync.get(WarrantOnboardingProposalModel, draft.proposal_id).product_id is None


@pytest.mark.parametrize(
    ("key", "value", "expected"),
    [
        ("ratio", "0.100000000000000000000", "0.1"),
        ("ratio", "9999999999.9999999999", "9999999999.9999999999"),
        ("strike", "999999999999.99999999", "999999999999.99999999"),
        ("strike", "0", "0"),
    ],
)
def test_decimals_preserve_database_precision_and_ignore_only_trailing_zeroes(key, value, expected):
    assert canonical_value(key, value) == expected


@pytest.mark.parametrize(
    ("key", "value"),
    [("ratio", "10000000000"), ("ratio", "0.00000000001"), ("strike", "1000000000000")],
)
def test_decimal_overflow_is_rejected_before_a_database_write(key, value):
    with pytest.raises(ValueError, match="Datenformat"):
        canonical_value(key, value)


@pytest.mark.asyncio
async def test_unusable_required_source_keeps_original_visible_and_allows_one_explicit_answer(
    context,
):
    context.sources.evidence = replace(
        context.sources.evidence,
        facts=tuple(
            replace(fact, value="NaN") if fact.key == "strike" else fact
            for fact in context.sources.evidence.facts
        ),
    )
    draft = await prepare(context)
    field = fields(draft)["strike"]
    assert field.status == "CONFLICT" and field.input_kind == "decimal"
    assert field.sources[0].value == "NaN" and not draft.can_confirm
    checked = await context.service.review(
        context.workspace,
        draft.proposal_id,
        expected_fingerprint=draft.fingerprint,
        decisions={"strike": "125"},
    )
    assert checked.can_confirm and fields(checked)["strike"].status == "DECIDED"


@pytest.mark.asyncio
async def test_repeated_existing_product_preview_hides_unchanged_accepted_evidence(context):
    context.sources.evidence = replace(
        context.sources.evidence,
        listings=(OnboardingListing("MUND", "EUR", context.source),),
    )
    created = await confirm(context, await prepare(context))
    next_preview = await prepare(context)
    assert next_preview.existing_product_id == created.product_id
    assert next_preview.listings == ()
    for field in next_preview.fields:
        if field.proposed_value is not None:
            assert field.status == "UNCHANGED", field.key


@pytest.mark.asyncio
async def test_corrected_optional_original_is_a_reviewable_change_not_a_historical_conflict(
    context,
):
    created = await confirm(context, await prepare(context))
    context.sources.evidence = replace(
        context.sources.evidence,
        facts=tuple(
            (
                replace(fact, value="2099-12-16", source=replace(fact.source, sha256="f" * 64))
                if fact.key == "payment_on"
                else fact
            )
            for fact in context.sources.evidence.facts
        ),
    )
    corrected = await prepare(context)
    payment = fields(corrected)["payment_on"]
    assert corrected.existing_product_id == created.product_id and corrected.can_confirm
    assert payment.current_value == "2099-12-15"
    assert payment.proposed_value == "2099-12-16" and payment.status == "FOUND"
    assert (await confirm(context, corrected)).product_id == created.product_id


@pytest.mark.asyncio
async def test_wkn_search_only_proposes_a_new_product_with_matching_original(context):
    context.sources.evidence = replace(
        context.sources.evidence,
        facts=(*context.sources.evidence.facts, OnboardingFact("wkn", "TST001", context.source)),
        documents=(OnboardingDocument(context.source, b"synthetic"),),
    )
    preview = await context.service.prepare(context.workspace, wkn="tst001")
    assert preview.isin == synthetic_isin(1)
    assert fields(preview)["wkn"].proposed_value == "TST001"
    assert preview.can_confirm
    assert context.sources.calls == 1
    assert not context.sync.scalar(select(WarrantModel))


@pytest.mark.asyncio
@pytest.mark.parametrize("printed", [None, "OTHER1", "TST001"])
async def test_check_digit_alone_or_wrong_or_unbacked_wkn_is_never_an_identity(context, printed):
    if printed:
        context.sources.evidence = replace(
            context.sources.evidence,
            facts=(*context.sources.evidence.facts, OnboardingFact("wkn", printed, context.source)),
            documents=(
                (OnboardingDocument(context.source, b"wrong"),) if printed != "TST001" else ()
            ),
        )
    with pytest.raises(ApplicationError) as caught:
        await context.service.prepare(context.workspace, wkn="TST001")
    assert caught.value.code == "WARRANT_WKN_UNVERIFIED"
    assert not context.sync.scalar(select(WarrantOnboardingProposalModel))


@pytest.mark.asyncio
async def test_wkn_uses_existing_workspace_identity_and_rejects_mixed_inputs(context):
    result = await confirm(context, await prepare(context))
    stored = context.sync.get(WarrantModel, result.product_id)
    stored.wkn = "LOCAL1"
    context.sync.commit()
    preview = await context.service.prepare(context.workspace, wkn="LOCAL1")
    assert preview.existing_product_id == result.product_id
    assert preview.isin == synthetic_isin(1)
    for invalid in ({"isin": preview.isin}, {"import_row_id": uuid4()}):
        with pytest.raises(ApplicationError) as caught:
            await context.service.prepare(context.workspace, wkn="LOCAL1", **invalid)
        assert caught.value.code == "WARRANT_WKN_INVALID"
    assert context.sources.calls == 2
