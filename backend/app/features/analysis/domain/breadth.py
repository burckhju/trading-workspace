"""Research proposal only. The caller supplies verified consecutive US closes."""

from collections.abc import Mapping, Set
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class ClosingBreadth:
    denominator: int
    advancing: int
    unchanged: int
    declining: int


def closing_breadth(
    universe: Set[str], close_pairs: Mapping[str, tuple[Decimal, Decimal]]
) -> ClosingBreadth | None:
    if not universe or close_pairs.keys() != universe:
        return None
    if any(not p.is_finite() or p <= 0 for pair in close_pairs.values() for p in pair):
        return None
    return ClosingBreadth(
        denominator=len(universe),
        advancing=sum(after > before for before, after in close_pairs.values()),
        unchanged=sum(after == before for before, after in close_pairs.values()),
        declining=sum(after < before for before, after in close_pairs.values()),
    )
