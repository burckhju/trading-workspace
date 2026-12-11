"""Shared selection and monitoring contracts for verified issuer indications.

The policy identifies the permitted use of a quote, not a claim about its freshness.
Date/time uncertainty and the monitoring receipt-age checks remain mandatory.
"""

from datetime import datetime
from decimal import Decimal

ISSUER_INDICATIONS = {
    "JPMORGAN": (
        "OFFICIAL_ISSUER_INDICATION_TIME_ONLY",
        "DATE_AND_TIMEZONE_UNKNOWN",
        "JPMORGAN_ISSUER_INDICATION_V1",
        "QUOTE_TIMESTAMP_UNKNOWN_INDICATIVE_ANALYSIS_ONLY",
    ),
    "MORGAN_STANLEY": (
        "OFFICIAL_ISSUER_INDICATION_LOCAL_DATETIME",
        "LOCAL_DATETIME_TIMEZONE_UNKNOWN",
        "MORGAN_STANLEY_ISSUER_INDICATION_V1",
        "QUOTE_TIMEZONE_UNKNOWN_INDICATIVE_ANALYSIS_ONLY",
    ),
}

MAX_INDICATION_RECEIPT_AGE_SECONDS = 300


def issuer_indication_error(
    *,
    provider: str | None,
    quote_provider: str | None,
    source_mode: str | None,
    time_basis: str | None,
    selection_status: str | None,
    selection_policy: str | None,
    exchange: str | None,
    provider_identity: str | None,
    isin: str | None,
    time_text: str | None,
    bid: Decimal | None,
    reference_price: Decimal | None,
    reference_price_type: str | None,
    retained: bool,
    refresh_error: str | None,
    received_at: datetime | None,
    now: datetime,
) -> str | None:
    """Existing indicative rule contract; never certifies an original BID time."""
    contract = ISSUER_INDICATIONS.get(provider or "")
    if (
        contract is None
        or quote_provider != provider
        or source_mode != contract[0]
        or time_basis != contract[1]
        or selection_status != "SELECTED"
        or selection_policy != contract[2]
        or exchange != "ISSUER"
        or provider_identity != isin
        or not time_text
        or reference_price_type != "BID"
        or bid is None
        or reference_price != bid
    ):
        return "INVALID_QUOTE_TIMESTAMP"
    if retained or refresh_error:
        return "ISSUER_INDICATION_REFRESH_FAILED"
    if received_at is None or received_at.utcoffset() is None or received_at > now:
        return "INVALID_INDICATION_RECEIPT_TIMESTAMP"
    if (now - received_at).total_seconds() > MAX_INDICATION_RECEIPT_AGE_SECONDS:
        return "ISSUER_INDICATION_RECEIPT_TOO_OLD"
    return None
