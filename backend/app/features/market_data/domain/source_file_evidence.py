"""Immutable file-scan diagnostics, independent of price or original-event qualification."""

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from app.features.market_data.domain.errors import InvalidMarketDataValue


@dataclass(frozen=True, slots=True)
class SourceFileEvidence:
    """One requested instrument in a completed scan; never a live-quote or OPEN proof.

    The hash and byte count describe the gzip bytes after HTTP content decoding.
    Candidate rows use the producer's existing recognition rule. Zero candidates
    does not establish universal absence from every possible source representation.
    QUOTE_FOUND means a parser-accepted quote, not an accepted V2 bid or status.
    """

    file_name: str
    window_start: datetime
    window_end: datetime
    sha256: str
    byte_count: int
    gzip_integrity_verified: bool
    scan_completed_at: datetime
    requested_instrument_in_scan: bool
    matching_candidate_rows: int
    instrument_result: Literal["QUOTE_FOUND", "NO_MATCHING_CANDIDATE"]

    def __post_init__(self) -> None:
        if (
            not self.file_name
            or len(self.file_name) > 200
            or any(character in self.file_name for character in ("/", "\\", "\r", "\n"))
        ):
            raise InvalidMarketDataValue("Invalid source file name", field="file_name")
        for field in ("window_start", "window_end", "scan_completed_at"):
            value = getattr(self, field)
            if value.tzinfo is None or value.utcoffset() != UTC.utcoffset(value):
                raise InvalidMarketDataValue("File evidence requires UTC clocks", field=field)
        if self.window_start >= self.window_end:
            raise InvalidMarketDataValue("Invalid source file window", field="window_end")
        if re.fullmatch(r"[a-f0-9]{64}", self.sha256) is None:
            raise InvalidMarketDataValue("Invalid source file hash", field="sha256")
        if type(self.byte_count) is not int or self.byte_count <= 0:
            raise InvalidMarketDataValue("Invalid source file byte count", field="byte_count")
        if self.gzip_integrity_verified is not True:
            raise InvalidMarketDataValue(
                "A complete gzip scan is required", field="gzip_integrity_verified"
            )
        if self.requested_instrument_in_scan is not True:
            raise InvalidMarketDataValue(
                "The requested instrument must be in the scan",
                field="requested_instrument_in_scan",
            )
        if type(self.matching_candidate_rows) is not int or self.matching_candidate_rows < 0:
            raise InvalidMarketDataValue("Invalid candidate count", field="matching_candidate_rows")
        if self.instrument_result not in {"QUOTE_FOUND", "NO_MATCHING_CANDIDATE"} or (
            (self.instrument_result == "QUOTE_FOUND") != (self.matching_candidate_rows > 0)
        ):
            raise InvalidMarketDataValue(
                "Invalid instrument scan result", field="instrument_result"
            )
