"""Prove validity at execution, independently of capture time and purchase intent."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import StrEnum

from app.features.performance.domain.periods import day_interval


class PurchaseTiming(StrEnum):
    VALID_AT_EXECUTION = "VALID_AT_EXECUTION"
    APPROVAL_MISSING = "APPROVAL_MISSING"
    HISTORY_CONFLICT = "HISTORY_CONFLICT"
    BEFORE_APPROVAL = "BEFORE_APPROVAL"
    ORDER_UNPROVEN = "ORDER_UNPROVEN"
    AFTER_SUPERSESSION = "AFTER_SUPERSESSION"
    ENTRY_EXPIRED = "ENTRY_EXPIRED"
    DATE_ONLY = "DATE_ONLY"
    TIME_UNKNOWN = "TIME_UNKNOWN"


@dataclass(frozen=True, slots=True)
class ApprovalWindow:
    status: str | None
    created_at: datetime | None
    approved_at: datetime | None
    superseded_at: datetime | None
    valid_until: datetime | None

    def assess(
        self,
        executed_at: datetime | None,
        executed_on: date | None,
        execution_timezone: str | None = None,
    ) -> PurchaseTiming:
        """A date anchor or equal clock reading cannot establish event order."""
        start = self.approved_at
        end = self.superseded_at
        if start is None:
            return PurchaseTiming.APPROVAL_MISSING
        if (
            self.created_at is None
            or self.created_at > start
            or self.status not in {"APPROVED", "SUPERSEDED"}
            or (self.status == "SUPERSEDED") != (end is not None)
            or (end is not None and end <= start)
        ):
            return PurchaseTiming.HISTORY_CONFLICT
        if executed_on is not None:
            if not execution_timezone:
                return PurchaseTiming.DATE_ONLY
            try:
                first, after = day_interval(executed_on, executed_on, execution_timezone)
            except ValueError:
                return PurchaseTiming.DATE_ONLY
            # This is the entire possible local day [first, after), not a
            # midnight execution. A status change during that day is ambiguous.
            if executed_at is not None and executed_at != first:
                return PurchaseTiming.HISTORY_CONFLICT
            if after <= start:
                return PurchaseTiming.BEFORE_APPROVAL
            if end is not None and first > end:
                return PurchaseTiming.AFTER_SUPERSESSION
            if self.valid_until is not None and first > self.valid_until:
                return PurchaseTiming.ENTRY_EXPIRED
            if first <= start or any(
                bound is not None and bound < after for bound in (end, self.valid_until)
            ):
                return PurchaseTiming.DATE_ONLY
            return PurchaseTiming.VALID_AT_EXECUTION
        if executed_at is None or executed_at.utcoffset() is None:
            return PurchaseTiming.TIME_UNKNOWN
        instant = executed_at.astimezone(UTC)
        if instant < start:
            return PurchaseTiming.BEFORE_APPROVAL
        if instant in (start, end, self.valid_until):
            return PurchaseTiming.ORDER_UNPROVEN
        if end is not None and instant > end:
            return PurchaseTiming.AFTER_SUPERSESSION
        if self.valid_until is not None and instant > self.valid_until:
            return PurchaseTiming.ENTRY_EXPIRED
        return PurchaseTiming.VALID_AT_EXECUTION
