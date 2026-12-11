"""Synthetic cross-source conflicts stay scoped after confirmed product creation."""

import hashlib
from contextlib import nullcontext
from dataclasses import replace
from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from sqlalchemy import select
from tests.unit.backend.features.product.test_onboarding import (
    confirm,
    prepare,
    synthetic_isin,
)
from tests.unit.backend.features.product.test_onboarding import context as onboarding_context
from tests.unit.backend.providers.product_review_document_fixture import synthetic_kid_pdf

from app.features.market.persistence.models import IssuerModel
from app.features.product.domain.onboarding import (
    OnboardingDocument,
    OnboardingFact,
    OnboardingSource,
)
from app.features.product.persistence.review_evidence import ProductReviewDocumentModel
from app.features.product.service.review_evidence import (
    ProductReviewEvidenceReader,
    record_original_kid,
)

context = onboarding_context


def document(*, payment="15.12.2099", reference="New York Stock Exchange", extra=""):
    return synthetic_kid_pdf(
        f"Basisinformationsblatt Optionsschein {synthetic_isin(1)}; "
        f"Basiswert: {synthetic_isin(999)}; "
        "Währung des Produkts: EUR; Kursnotierung: Stücknotiz; "
        "Bewertungstag: 10.12.2099; "
        f"Fälligkeitstag: {payment}; Maßgebliche Börse: {reference}; {extra}"
    )


async def confirmed(context):
    context.session.no_autoflush = nullcontext()  # The shared fixture already disables autoflush.
    issuer = context.sync.get(IssuerModel, context.issuer)
    issuer.legal_name = "BNP Paribas"
    context.sync.commit()
    original = document()
    source = OnboardingSource(
        "OFFICIAL_KID",
        f"https://kid.bnpparibas.com/{synthetic_isin(1)}_DE.pdf",
        "Synthetisches BNP-Original",
        context.now,
        hashlib.sha256(original).hexdigest(),
    )
    other_original = document(payment="16.12.2099", reference="Deutsche Börse Xetra")
    other = OnboardingSource(
        "OFFICIAL_KID",
        "https://www.onemarkets.de/content/onemarkets-relaunch/de.pdf"
        f"?document=KID_DE_{synthetic_isin(1)}.pdf",
        "Synthetisches zweites Original",
        context.now,
        hashlib.sha256(other_original).hexdigest(),
    )
    facts = tuple(replace(fact, source=source) for fact in context.sources.evidence.facts)
    context.sources.evidence = replace(
        context.sources.evidence,
        facts=(
            *facts,
            OnboardingFact("reference_venue_mic", "XNYS", source),
            OnboardingFact("reference_venue_mic", "XETR", other),
            OnboardingFact("payment_on", "2099-12-16", other),
        ),
        documents=(OnboardingDocument(source, original), OnboardingDocument(other, other_original)),
    )
    retained = []

    def stage(row):
        retained.append(row)  # Keep aware SQLite timestamps in their ORM instances.
        context.sync.add(row)

    context.session.add.side_effect = stage
    preview = await prepare(context)
    assert preview.can_confirm
    assert set(preview.conflicts) == {"reference_venue_mic", "payment_on"}
    outcome = await confirm(context, preview)
    assert outcome.outcome == "CONFIRMED"
    row = context.sync.scalar(select(ProductReviewDocumentModel))
    return preview, outcome, row, source, retained


async def read(context, product_id):
    reader = ProductReviewEvidenceReader(context.session)
    kwargs = dict(workspace_id=context.workspace, warrant_id=product_id, known_at=datetime.now(UTC))
    return await reader.current_for_review(**kwargs), await reader.reference_market_for_review(
        **kwargs
    )


async def acquire(context, product_id, source, content):
    identifier = await record_original_kid(
        context.session,
        workspace_id=context.workspace,
        warrant_id=product_id,
        source_reference=source.reference,
        document=content,
        retrieved_at=datetime.now(UTC),
        now=datetime.now(UTC),
    )
    context.sync.commit()
    return context.sync.get(ProductReviewDocumentModel, identifier)


async def test_confirmation_preserves_original_and_only_withholds_disputed_checks(context):
    preview, result, row, source, _retained = await confirmed(context)
    assert row.document == document()
    assert row.document_sha256 == source.sha256
    assert row.facts["review_proposal_id"] == str(preview.proposal_id)
    assert row.facts["review_proposal_fingerprint"] == preview.fingerprint
    assert {item["source"]["sha256"] for item in row.facts["review_conflicts"]} == {
        source.sha256,
        hashlib.sha256(
            document(payment="16.12.2099", reference="Deutsche Börse Xetra")
        ).hexdigest(),
    }
    # Raw extraction stays inspectable; only the effective reader masks conflict.
    assert row.facts["payment_on"] == "2099-12-15"
    price, (_original, _binding, facts, reasons) = await read(context, result.product_id)
    assert price.status == "AVAILABLE"
    assert price.currency == "EUR" and price.unit == "CURRENCY_PER_WARRANT"
    assert price.payment_on is None
    assert facts.reference_venue_mic is None
    assert reasons == ("PRODUCT_DOCUMENT_REFERENCE_VENUE_CONFLICT",)


async def test_same_original_and_unrelated_updates_cannot_erase_reviewed_conflict(context):
    _preview, result, initial, source, _retained = await confirmed(context)
    same = await acquire(context, result.product_id, source, document())
    assert same.id == initial.id
    changed = await acquire(context, result.product_id, source, document(extra="Neuer Stand"))
    assert changed.id != initial.id
    assert {item["key"] for item in changed.facts["review_conflicts"]} == {
        "reference_venue_mic",
        "payment_on",
    }
    price, (_original, _binding, facts, reasons) = await read(context, result.product_id)
    assert price.status == "AVAILABLE" and price.payment_on is None
    assert facts.reference_venue_mic is None
    assert "PRODUCT_DOCUMENT_REFERENCE_VENUE_CONFLICT" in reasons


async def test_changed_original_resolves_only_fields_that_now_agree(context):
    _preview, result, _row, source, _retained = await confirmed(context)
    changed = await acquire(context, result.product_id, source, document(payment="16.12.2099"))
    assert {item["key"] for item in changed.facts["review_conflicts"]} == {"reference_venue_mic"}
    price, (_original, _binding, facts, reasons) = await read(context, result.product_id)
    assert price.status == "AVAILABLE" and price.payment_on == date(2099, 12, 16)
    assert facts.reference_venue_mic is None and reasons
    resolved = await acquire(
        context,
        result.product_id,
        source,
        document(payment="16.12.2099", reference="Deutsche Börse Xetra"),
    )
    assert resolved.facts["review_conflicts"] == []
    assert resolved.facts["review_proposal_id"] is None
    price, (_original, _binding, facts, reasons) = await read(context, result.product_id)
    assert price.status == "AVAILABLE" and price.payment_on == date(2099, 12, 16)
    assert facts.reference_venue_mic == "XETR" and reasons == ()


async def test_document_review_rejects_an_unrelated_proposal_binding(context):
    _preview, result, row, source, _retained = await confirmed(context)
    with pytest.raises(ValueError, match="PROPOSAL_BINDING_MISMATCH"):
        await record_original_kid(
            context.session,
            workspace_id=context.workspace,
            warrant_id=result.product_id,
            source_reference=source.reference,
            document=row.document,
            retrieved_at=context.now,
            now=datetime.now(UTC),
            proposal_id=uuid4(),
        )
