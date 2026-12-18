"""Fail-closed parser for official gettex MUND/MUNC delayed pre-trade CSV rows."""

from __future__ import annotations

import csv
import gzip
import re
import zlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from io import TextIOWrapper
from types import MappingProxyType
from typing import BinaryIO

_FILE_NAME = re.compile(
    r"^pretrade\.(?P<date>\d{8})\.(?P<hour>\d{2})\.(?P<minute>\d{2})\."
    r"(?P<mic>mund|munc)\.csv\.gz$",
    re.IGNORECASE,
)
_ISIN = re.compile(r"^[A-Z0-9]{12}$")
_CURRENCY = re.compile(r"^[A-Z]{3}$")


class GettexPayloadError(ValueError):
    """Raised when a delayed-data filename or row violates the verified contract."""


@dataclass(frozen=True, slots=True)
class GettexFileWindow:
    """Verified 15-minute UTC window encoded by one gettex filename."""

    mic: str
    starts_at: datetime
    ends_at: datetime


@dataclass(frozen=True, slots=True)
class GettexQuoteRow:
    """One exact instrument quote row from a verified gettex file window."""

    isin: str
    observed_at: datetime
    currency: str
    bid: Decimal | None
    ask: Decimal | None
    bid_volume: Decimal | None
    ask_volume: Decimal | None
    mic: str


@dataclass(frozen=True, slots=True)
class GettexQuoteBatch:
    """Valid products and per-ISIN failures from one fully verified gzip stream.

    Count keys preserve the actual normalized scan scope, including zero matches;
    the read-only mapping is produced only after the stream scan completes.
    """

    quotes: dict[str, GettexQuoteRow]
    errors: dict[str, str]
    matching_candidate_rows: Mapping[str, int]
    unverified_identifiers: frozenset[str] = frozenset()
    publication_format_verified: bool = False
    # Deliberately separate from strict discovery evidence. The mapped quote
    # caller must still check the route currency and identity.
    mapped_recoveries: Mapping[str, GettexQuoteRow] = field(default_factory=dict)


@dataclass(slots=True)
class _MappedRecovery:
    zero_ask: GettexQuoteRow
    latest_valid: GettexQuoteRow | None

    def add(self, row: GettexQuoteRow, *, zero_ask: bool) -> bool:
        if row.currency != self.zero_ask.currency:
            return False
        previous = self.zero_ask if zero_ask else self.latest_valid
        other = self.latest_valid if zero_ask else self.zero_ask
        if other is not None and row.observed_at == other.observed_at:
            return False
        if previous is not None and row.observed_at == previous.observed_at and row != previous:
            return False
        if previous is None or row.observed_at > previous.observed_at:
            if zero_ask:
                self.zero_ask = row
            else:
                self.latest_valid = row
        return True

    def recovered(self) -> GettexQuoteRow | None:
        row = self.latest_valid
        if (
            row is not None
            and row.observed_at > self.zero_ask.observed_at
            and row.bid is not None
            and row.ask is not None
            and row.bid_volume is not None
            and row.bid_volume > 0
            and row.ask_volume is not None
            and row.ask_volume > 0
        ):
            return row
        return None


def parse_file_window(file_name: str) -> GettexFileWindow:
    """Parse the observed 15-minute file-window convention without guessing from content."""

    match = _FILE_NAME.fullmatch(file_name.strip())
    if match is None:
        raise GettexPayloadError("GETTEX_FILE_NAME_INVALID")
    try:
        ends_at = datetime.strptime(
            f"{match.group('date')}{match.group('hour')}{match.group('minute')}",
            "%Y%m%d%H%M",
        ).replace(tzinfo=UTC)
    except ValueError as exc:
        raise GettexPayloadError("GETTEX_FILE_TIMESTAMP_INVALID") from exc
    if ends_at.minute not in {0, 15, 30, 45}:
        raise GettexPayloadError("GETTEX_FILE_WINDOW_NOT_QUARTER_HOUR")
    return GettexFileWindow(
        mic=match.group("mic").upper(),
        starts_at=ends_at - timedelta(minutes=15),
        ends_at=ends_at,
    )


def parse_quote_row(line: str, *, window: GettexFileWindow) -> GettexQuoteRow:
    """Parse one headerless seven-field quote row against its exact file window."""
    return _parse_quote_row(line, window=window)


def _parse_quote_row(
    line: str, *, window: GettexFileWindow, zero_ask_candidate: bool = False
) -> GettexQuoteRow:

    try:
        fields = next(csv.reader([line], strict=zero_ask_candidate))
    except (csv.Error, StopIteration) as exc:
        raise GettexPayloadError("GETTEX_ROW_CSV_INVALID") from exc
    if len(fields) != 7:
        raise GettexPayloadError("GETTEX_ROW_FIELD_COUNT_INVALID")

    isin, clock, currency, bid, bid_volume, ask, ask_volume = (value.strip() for value in fields)
    isin = isin.upper()
    currency = currency.upper()
    if _ISIN.fullmatch(isin) is None:
        raise GettexPayloadError("GETTEX_ROW_ISIN_INVALID")
    if _CURRENCY.fullmatch(currency) is None:
        raise GettexPayloadError("GETTEX_ROW_CURRENCY_INVALID")

    observed_at = _observed_at(clock, window)
    parsed_bid = _positive_decimal(bid, "BID")
    parsed_ask = None if zero_ask_candidate else _positive_decimal(ask, "ASK")
    parsed_bid_volume = _non_negative_decimal(bid_volume, "BID_VOLUME")
    parsed_ask_volume = _non_negative_decimal(ask_volume, "ASK_VOLUME")
    if zero_ask_candidate and (
        parsed_bid is None
        or parsed_bid_volume is None
        or parsed_bid_volume <= 0
        or not ask
        or _decimal(ask, "ASK") != 0
        or parsed_ask_volume != 0
    ):
        raise GettexPayloadError("GETTEX_ROW_ASK_NOT_POSITIVE")
    if parsed_bid is None and parsed_ask is None:
        raise GettexPayloadError("GETTEX_ROW_NO_QUOTE_SIDE")
    if parsed_bid is not None and parsed_ask is not None and parsed_ask < parsed_bid:
        raise GettexPayloadError("GETTEX_ROW_CROSSED_QUOTE")

    return GettexQuoteRow(
        isin=isin,
        observed_at=observed_at,
        currency=currency,
        bid=parsed_bid,
        ask=parsed_ask,
        bid_volume=parsed_bid_volume,
        ask_volume=parsed_ask_volume,
        mic=window.mic,
    )


def scan_gzip_quotes(
    source: BinaryIO,
    *,
    file_name: str,
    tracked_isins: set[str],
) -> dict[str, GettexQuoteRow]:
    """Strict compatibility entry point: reject a batch with any tracked row error."""

    batch = scan_gzip_quote_batch(source, file_name=file_name, tracked_isins=tracked_isins)
    if batch.errors:
        raise GettexPayloadError(next(iter(batch.errors.values())))
    return batch.quotes


def scan_gzip_quote_batch(
    source: BinaryIO,
    *,
    file_name: str,
    tracked_isins: set[str],
) -> GettexQuoteBatch:
    """Isolate row failures by ISIN; file integrity errors still reject every product.

    Keep strict quotes/errors unchanged for discovery. Separately, an already
    mapped quote may recover after the narrowly validated zero-ask shape, but
    only with a strictly newer, fully valid two-sided row. The zero row itself
    never qualifies as a quotation or as discovery evidence.
    """

    window = parse_file_window(file_name)
    tracked = {value.strip().upper() for value in tracked_isins}
    if any(_ISIN.fullmatch(value) is None for value in tracked):
        raise GettexPayloadError("GETTEX_TRACKED_ISIN_INVALID")
    if not tracked:
        return GettexQuoteBatch({}, {}, MappingProxyType({}))

    latest: dict[str, GettexQuoteRow] = {}
    errors: dict[str, str] = {}
    recoveries: dict[str, _MappedRecovery] = {}
    candidate_rows = dict.fromkeys(tracked, 0)
    unverified_identifiers: set[str] = set()
    accepted_row_seen = False
    unidentifiable_record_seen = False
    try:
        with gzip.GzipFile(fileobj=source, mode="rb") as compressed:
            text = TextIOWrapper(compressed, encoding="utf-8", newline="")
            for raw_line in text:
                candidate = raw_line.partition(",")[0].strip().upper()
                if candidate not in tracked:
                    # A quoted or BOM-prefixed first field is outside our qualified
                    # quote format. It cannot be negative evidence for route discovery.
                    possible_isin = candidate
                    if candidate.startswith(('"', "\ufeff")):
                        possible_isin = candidate.lstrip("\ufeff").strip().strip('"').strip()
                        if possible_isin in tracked:
                            unverified_identifiers.add(possible_isin)
                    if (
                        len(possible_isin) != 12
                        or not possible_isin.isascii()
                        or not possible_isin.isalnum()
                    ):
                        if raw_line.strip():
                            unidentifiable_record_seen = True
                    elif (
                        not accepted_row_seen
                        and not unidentifiable_record_seen
                        and candidate == possible_isin
                    ):
                        # Validate one normal publication row even if the requested
                        # ISINs are absent. No foreign quote or value enters the cache.
                        try:
                            parse_quote_row(raw_line.rstrip("\r\n"), window=window)
                        except GettexPayloadError:
                            pass
                        else:
                            accepted_row_seen = True
                    continue
                # Count the existing text-prefix recognition, even after this
                # instrument was rejected. Do not expand row acceptance.
                candidate_rows[candidate] += 1
                line = raw_line.rstrip("\r\n")
                if candidate in errors:
                    if recovery := recoveries.get(candidate):
                        try:
                            row = parse_quote_row(line, window=window)
                        except GettexPayloadError as exc:
                            zero = _zero_ask_candidate(line, window, exc)
                            if zero is None or not recovery.add(zero, zero_ask=True):
                                recoveries.pop(candidate)
                        else:
                            if not recovery.add(row, zero_ask=False):
                                recoveries.pop(candidate)
                    continue
                try:
                    row = parse_quote_row(line, window=window)
                    accepted_row_seen = True
                    previous = latest.get(row.isin)
                    if previous is not None and row.currency != previous.currency:
                        raise GettexPayloadError("GETTEX_ROW_CURRENCY_CONFLICT")
                    if previous is None or row.observed_at > previous.observed_at:
                        latest[row.isin] = row
                    elif row.observed_at == previous.observed_at and row != previous:
                        raise GettexPayloadError("GETTEX_DUPLICATE_TIMESTAMP_CONFLICT")
                except GettexPayloadError as exc:
                    errors[candidate] = str(exc)
                    old = latest.pop(candidate, None)
                    zero = _zero_ask_candidate(line, window, exc)
                    if zero is not None and (
                        old is None
                        or (old.currency == zero.currency and old.observed_at != zero.observed_at)
                    ):
                        recoveries[candidate] = _MappedRecovery(zero, old)
    except (EOFError, OSError, UnicodeDecodeError, zlib.error) as exc:
        raise GettexPayloadError("GETTEX_GZIP_INVALID") from exc
    return GettexQuoteBatch(
        latest,
        errors,
        MappingProxyType(candidate_rows),
        frozenset(unverified_identifiers),
        accepted_row_seen and not unidentifiable_record_seen,
        MappingProxyType(
            {
                isin: recovered_row
                for isin, recovery in recoveries.items()
                if not unidentifiable_record_seen
                and isin not in unverified_identifiers
                and (recovered_row := recovery.recovered()) is not None
            }
        ),
    )


def _zero_ask_candidate(
    line: str, window: GettexFileWindow, error: GettexPayloadError
) -> GettexQuoteRow | None:
    if str(error) == "GETTEX_ROW_ASK_NOT_POSITIVE":
        try:
            return _parse_quote_row(line, window=window, zero_ask_candidate=True)
        except GettexPayloadError:
            pass
    return None


def _observed_at(clock: str, window: GettexFileWindow) -> datetime:
    try:
        parsed_time = datetime.strptime(clock, "%H:%M:%S.%f").time()
    except ValueError as exc:
        raise GettexPayloadError("GETTEX_ROW_TIME_INVALID") from exc

    candidates = {
        datetime.combine(window.starts_at.date(), parsed_time, tzinfo=UTC),
        datetime.combine(window.ends_at.date(), parsed_time, tzinfo=UTC),
    }
    matching = [value for value in candidates if window.starts_at <= value < window.ends_at]
    if len(matching) != 1:
        raise GettexPayloadError("GETTEX_ROW_TIME_OUTSIDE_FILE_WINDOW")
    return matching[0]


def _positive_decimal(value: str, field: str) -> Decimal | None:
    if not value:
        return None
    parsed = _decimal(value, field)
    if parsed <= 0:
        raise GettexPayloadError(f"GETTEX_ROW_{field}_NOT_POSITIVE")
    return parsed


def _non_negative_decimal(value: str, field: str) -> Decimal | None:
    if not value:
        return None
    parsed = _decimal(value, field)
    if parsed < 0:
        raise GettexPayloadError(f"GETTEX_ROW_{field}_NEGATIVE")
    return parsed


def _decimal(value: str, field: str) -> Decimal:
    try:
        parsed = Decimal(value)
    except (InvalidOperation, ValueError) as exc:
        raise GettexPayloadError(f"GETTEX_ROW_{field}_INVALID") from exc
    if not parsed.is_finite():
        raise GettexPayloadError(f"GETTEX_ROW_{field}_INVALID")
    return parsed
