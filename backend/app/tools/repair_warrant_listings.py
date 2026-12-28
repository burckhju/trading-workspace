"""Preview missing XSTU warrant listings from reviewed local evidence on stdin.

This is an operator attestation, not a downloader or an entitlement. The source
URL is checked against the exact product but is never opened. Only missing
listing records can be added. Provider, selection and quote state are untouched.
"""

import argparse
import asyncio
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database import DatabaseManager
from app.features.market.contracts import is_canonical_isin, underlying_reference_eligibility
from app.features.market.persistence.models import (
    CurrencyModel,
    IssuerModel,
    TradingVenueModel,
    UnderlyingModel,
)
from app.features.market_data.persistence.position_quote_source import (
    PositionQuoteSourceSelectionRepository,
)
from app.features.product.domain.models import ProductFamily, WarrantLifecycle
from app.features.product.persistence.models import (
    WarrantListingModel,
    WarrantModel,
    WarrantTermsVersionModel,
)
from app.features.product.service.application import WarrantService
from app.features.product.service.errors import WarrantServiceError

_WORKSPACE = UUID("00000000-0000-4000-8000-000000000001")
_BERLIN = ZoneInfo("Europe/Berlin")
_TERM_FIELDS = {"option_direction", "strike", "strike_currency_code", "ratio"}
_PATHS = (
    "https://www.boerse-stuttgart.de/en/products/leverage-products/warrants/stuttgart/",
    "https://www.boerse-stuttgart.de/de-de/produkte/hebelprodukte/optionsscheine/stuttgart/",
)


@dataclass(frozen=True)
class Evidence:
    isin: str
    underlying_isin: str
    issuer_name: str
    mic: str
    trading_currency: str
    source_url: str
    last_trading_day: str
    option_direction: str | None = None
    strike: str | None = None
    strike_currency_code: str | None = None
    ratio: str | None = None


def _issuer_key(name: str) -> str:
    clean = unicodedata.normalize("NFKC", name).casefold()
    return "".join(char for char in clean if char.isalnum())


def _issuer_matches(recorded: str, expected: str) -> bool:
    key = _issuer_key(expected)
    dz_bank = _issuer_key("DZ BANK AG Deutsche Zentral-Genossenschaftsbank")
    aliases = {
        dz_bank: {"dzbankag"},
        "dzbankag": {dz_bank},
        "jpmorganse": {"jpmorgan"},
        "morganstanleycointernationalplc": {"morganstanley"},
        "vontobelfinancialproductsgmbh": {"vontobel", "vontfinl", "vontobelfinancialproducts"},
    }
    return _issuer_key(recorded) in {key, *aliases.get(key, set())}


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("DUPLICATE_EVIDENCE_FIELD")
    return row


def _positive_decimal(value: str) -> bool:
    return re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value) is not None and Decimal(value) > 0


def parse_evidence(payload: str) -> list[Evidence]:
    rows = json.loads(payload, object_pairs_hook=_unique_fields)
    if not isinstance(rows, list) or not rows:
        raise ValueError("LISTING_EVIDENCE_ARRAY_REQUIRED")
    result: dict[str, Evidence] = {}
    fields = set(Evidence.__dataclass_fields__)
    for row in rows:
        if (
            not isinstance(row, dict)
            or not fields - _TERM_FIELDS <= set(row) <= fields
            or not all(isinstance(value, str) for value in row.values())
        ):
            raise ValueError("INVALID_LISTING_FIELDS")
        item = Evidence(**row)
        if (
            item.option_direction not in {None, "CALL", "PUT"}
            or (
                item.strike_currency_code is not None
                and not re.fullmatch(r"[A-Z]{3}", item.strike_currency_code)
            )
            or (item.strike is not None and not _positive_decimal(item.strike))
            or (item.ratio is not None and not _positive_decimal(item.ratio))
        ):
            raise ValueError("INVALID_TERMS_EVIDENCE")
        isin = item.isin
        if (
            not isin.startswith("DE")
            or not is_canonical_isin(isin)
            or not is_canonical_isin(item.underlying_isin)
            or item.underlying_isin == isin
            or not _issuer_key(item.issuer_name)
            or item.mic != "XSTU"
            or item.trading_currency != "EUR"
            or item.source_url not in {f"{path}{isin[5:11].lower()}/" for path in _PATHS}
            or date.fromisoformat(item.last_trading_day).isoformat() != item.last_trading_day
            or isin in result
        ):
            raise ValueError("INVALID_OR_DUPLICATE_LISTING_EVIDENCE")
        result[isin] = item
    return list(result.values())


def _terms_conflict(terms: WarrantTermsVersionModel, item: Evidence) -> str | None:
    if (
        item.option_direction is None
        or item.strike is None
        or item.strike_currency_code is None
        or item.ratio is None
    ):
        return "TERMS_EVIDENCE_REQUIRED"
    if terms.option_direction != item.option_direction:
        return "OPTION_DIRECTION_CONFLICT"
    if terms.strike != Decimal(item.strike):
        return "STRIKE_CONFLICT"
    ratio = Decimal(item.ratio)
    if terms.ratio != ratio:
        # Compare exact fractions without rounding or changing either convention.
        if terms.ratio.as_integer_ratio() == ratio.as_integer_ratio()[::-1]:
            return "RATIO_RECIPROCAL_CONFLICT"
        return "RATIO_CONFLICT"
    if not terms.strike_currency_code:
        return "STRIKE_CURRENCY_MISSING"
    if terms.strike_currency_code != item.strike_currency_code:
        return "STRIKE_CURRENCY_CONFLICT"
    return None


async def repair(session: AsyncSession, workspace_id: UUID, item: Evidence, *, apply: bool) -> str:
    """Revalidate against current rows, including inactive listings and closed positions."""
    today = datetime.now(_BERLIN).date()
    last_day = date.fromisoformat(item.last_trading_day)
    if last_day <= today:
        return "LAST_TRADING_DAY_REACHED"
    query = (
        select(WarrantModel, UnderlyingModel, IssuerModel)
        .join(UnderlyingModel, UnderlyingModel.id == WarrantModel.underlying_id)
        .join(IssuerModel, IssuerModel.id == WarrantModel.issuer_id)
        .where(
            WarrantModel.workspace_id == workspace_id,
            WarrantModel.isin == item.isin,
            WarrantModel.product_family == ProductFamily.WARRANT,
            WarrantModel.lifecycle_status == WarrantLifecycle.ACTIVE,
            UnderlyingModel.workspace_id == workspace_id,
            IssuerModel.is_active.is_(True),
        )
    )
    row = (await session.execute(query.with_for_update() if apply else query)).one_or_none()
    if row is None:
        return "ACTIVE_PRODUCT_NOT_FOUND"
    warrant, underlying, issuer = row
    if not _issuer_matches(issuer.legal_name, item.issuer_name):
        return "ISSUER_CONFLICT"
    if (
        warrant.wkn not in {None, item.isin[5:11]}
        or underlying.isin != item.underlying_isin
        or not underlying_reference_eligibility(underlying.lifecycle_status).eligible
    ):
        return "PRODUCT_OR_UNDERLYING_CONFLICT"
    existing = await session.scalar(
        select(WarrantListingModel.id).where(WarrantListingModel.warrant_id == warrant.id)
    )
    if existing is not None:
        return "EXISTING_LISTING_PRESERVED"
    repository = PositionQuoteSourceSelectionRepository(session)
    positions = await repository.open_positions(workspace_id, warrant.id)
    if not positions or (
        apply and not await repository.lock_open_position(workspace_id, positions[0], warrant.id)
    ):
        return "OPEN_POSITION_REQUIRED"
    terms_query = select(WarrantTermsVersionModel).where(
        WarrantTermsVersionModel.warrant_id == warrant.id,
        WarrantTermsVersionModel.effective_to.is_(None),
        WarrantTermsVersionModel.effective_from <= datetime.now(UTC),
    )
    terms = await session.scalar(terms_query.with_for_update() if apply else terms_query)
    if terms is None or terms.maturity_date < last_day:
        return "CURRENT_TERMS_MISSING_OR_CONFLICTING"
    conflict = _terms_conflict(terms, item)
    if conflict:
        return conflict
    venue_query = select(TradingVenueModel).where(
        TradingVenueModel.mic == item.mic, TradingVenueModel.is_active.is_(True)
    )
    venue = await session.scalar(venue_query.with_for_update() if apply else venue_query)
    currency = await session.get(CurrencyModel, item.trading_currency, with_for_update=apply)
    if venue is None or currency is None or not currency.is_active:
        return "ACTIVE_VENUE_OR_CURRENCY_MISSING"
    listing = await WarrantService(session).prepare_listing(
        workspace_id,
        warrant.id,
        underlying_id=warrant.underlying_id,
        trading_venue_id=venue.id,
        symbol=None,
        quotation_currency_code=item.trading_currency,
    )
    if not apply:
        return "WOULD_ADD_LISTING"
    session.add(listing)
    await session.commit()
    return "LISTING_ADDED"


async def run(
    items: list[Evidence], workspace: UUID, *, apply: bool, confirmed: bool
) -> list[dict[str, str]]:
    if apply and not confirmed:
        raise ValueError("CONFIRM_OFFICIAL_LISTING_EVIDENCE_REQUIRED")
    database = DatabaseManager(get_settings())
    try:
        results = []
        for item in items:
            try:
                async with database.session_context() as session:
                    status = await repair(session, workspace, item, apply=apply)
            except (WarrantServiceError, IntegrityError):
                status = "LISTING_CONFLICT"
            results.append({"isin": item.isin, "source_url": item.source_url, "status": status})
        return results
    finally:
        await database.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-id", type=UUID, default=_WORKSPACE)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm-evidence", action="store_true")
    args = parser.parse_args()
    try:
        items = parse_evidence(sys.stdin.read())
        results = asyncio.run(
            run(items, args.workspace_id, apply=args.apply, confirmed=args.confirm_evidence)
        )
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
