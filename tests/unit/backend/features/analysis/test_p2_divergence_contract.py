"""Non-runtime validation controls for the proposed P2 diagnostic, with synthetic inputs."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from uuid import UUID

import pytest

from app.features.analysis.domain.product_comparison import SynchronizedPricePair, compare_product
from app.features.analysis.domain.vanilla_iv import MODEL_VERSION, VanillaInputs, price_and_vega

START = datetime(2026, 9, 14, 11, tzinfo=UTC)
CUTOFF = START + timedelta(days=1)
EXPIRY = START + timedelta(days=90)
MODEL = "BSM_CONTINUOUS_YIELD_ACT365_V1"


@dataclass(frozen=True)
class Observation:
    pair: SynchronizedPricePair
    ask_at: datetime
    assumptions: VanillaInputs
    model: str = MODEL
    quote_source: str = "synthetic-bid-ask"
    stock_source: str = "synthetic-stock"
    independent_iv_source: str = "synthetic-independent-iv"
    sessions_open: bool = True
    scale_confirmed: bool = True


def _case(direction: str) -> tuple[Observation, Observation]:
    """Two original two-sided quotes, not calibrated by inverting either tested price."""
    first = SynchronizedPricePair(
        underlying_id=UUID(int=1),
        underlying_listing_id=UUID(int=2),
        warrant_id=UUID(int=3),
        warrant_listing_id=UUID(int=4),
        terms_id=UUID(int=5),
        provider="SYNTHETIC",
        underlying_currency="EUR",
        warrant_currency="EUR",
        underlying_observed_at=START,
        warrant_observed_at=START,
        received_at=START,
        underlying_price=D(100),
        bid=D("0.80" if direction == "CALL" else "0.77"),
        ask=D("0.81" if direction == "CALL" else "0.78"),
        ratio=D("0.1"),
        direction=direction,
    )
    second = replace(
        first,
        underlying_observed_at=CUTOFF,
        warrant_observed_at=CUTOFF,
        received_at=CUTOFF,
        underlying_price=D(101 if direction == "CALL" else 99),
        bid=D("0.45" if direction == "CALL" else "0.42"),
        ask=D("0.46" if direction == "CALL" else "0.43"),
    )
    inputs = VanillaInputs(
        product_type="VANILLA_WARRANT",
        exercise_style="EUROPEAN",
        direction=direction,
        spot=first.underlying_price,
        strike=D(100),
        ratio=first.ratio,
        remaining_days=D(90),
        iv_decimal=D(".40"),
        rate_decimal=D(".02"),
        dividend_yield_decimal=D(".01"),
        currency="EUR",
        underlying_currency="EUR",
        strike_currency="EUR",
        quanto=False,
        dividend_model="CONTINUOUS_YIELD",
        ratio_convention="UNDERLYING_UNITS_PER_WARRANT",
    )
    later = replace(inputs, spot=second.underlying_price, remaining_days=D(89), iv_decimal=D(".20"))
    return Observation(first, START, inputs), Observation(second, CUTOFF, later)


def _control(start: Observation, end: Observation) -> str:
    """Only these two frozen instants. No live tolerance, severity or activation."""
    pairs = (start.pair, end.pair)
    if compare_product(pairs, as_of=CUTOFF, price_type="MID_INDICATION").status != "AVAILABLE":
        return "NOT_EVALUABLE"
    for point, instant in ((start, START), (end, CUTOFF)):
        pair, inputs = point.pair, point.assumptions
        if (
            point.model != MODEL
            or not pair.provider
            or not point.stock_source
            or not point.quote_source
            or not point.independent_iv_source
            or not point.sessions_open
            or not point.scale_confirmed
            or pair.warrant_observed_at != instant
            or point.ask_at != instant
            or pair.received_at != instant
            or pair.warrant_currency != inputs.currency
            or inputs.spot != pair.underlying_price
            or inputs.ratio != pair.ratio
            or inputs.direction != pair.direction
            or inputs.strike != start.assumptions.strike
            or inputs.remaining_days != (EXPIRY - instant).days
        ):
            return "NOT_EVALUABLE"
    # Is the model movement inside the entire bid/ask change interval?
    change = price_and_vega(end.assumptions).price - price_and_vega(start.assumptions).price
    assert start.pair.ask is not None and end.pair.ask is not None
    if end.pair.bid - start.pair.ask <= change <= end.pair.ask - start.pair.bid:
        return "SYNTHETIC_OVERLAP"
    return "SYNTHETIC_DISJOINT"


@pytest.mark.parametrize("direction", ["CALL", "PUT"])
def test_direction_opposed_by_iv_and_time_is_not_itself_a_model_anomaly(direction: str) -> None:
    assert MODEL_VERSION == MODEL
    start, end = _case(direction)
    result = compare_product((start.pair, end.pair), as_of=CUTOFF)
    assert result.policy_version == "SYNCHRONOUS_PRODUCT_COMPARISON_V1"
    assert result.descriptive_divergence and not result.execution_usable
    assert result.reasons == ("DESCRIPTIVE_ONLY_NO_MODEL_EXPECTATION",)
    assert _control(start, end) == "SYNTHETIC_OVERLAP"
    shifted = replace(end, pair=replace(end.pair, bid=D("0.60"), ask=D("0.61")))
    assert _control(start, shifted) == "SYNTHETIC_DISJOINT"
    # Same upper quote, but uncertainty now covers the expected movement.
    wide = replace(shifted, pair=replace(shifted.pair, bid=D("0.40")))
    assert _control(start, wide) == "SYNTHETIC_OVERLAP"


@pytest.mark.parametrize(
    "change",
    [
        {"underlying_observed_at": START},
        {"warrant_observed_at": CUTOFF.replace(tzinfo=None)},
        {"received_at": CUTOFF + timedelta(seconds=1)},
        {"underlying_currency": "USD"},
        {"warrant_listing_id": UUID(int=9)},
        {"underlying_listing_id": UUID(int=10)},
        {"terms_id": UUID(int=11)},
        {"ratio": D("0.2")},
        {"adjustment_basis": "UNKNOWN"},
        {"quality": "MISSING"},
        {"retained": True},
        {"ask": None},
        {"ask": D("0.30")},
    ],
)
def test_incomparable_source_pairs_block_the_control(change: dict[str, object]) -> None:
    start, end = _case("CALL")
    changed = replace(end, pair=replace(end.pair, **change))
    assert _control(start, changed) == "NOT_EVALUABLE"


def test_descriptive_prices_alone_cannot_establish_a_model_or_original_side_times() -> None:
    start, end = _case("PUT")
    for gap in (
        replace(end, model=""),
        replace(end, model="UNREVIEWED"),
        replace(end, ask_at=START),
        replace(end, quote_source=""),
        replace(end, stock_source=""),
        replace(end, independent_iv_source=""),
        replace(end, sessions_open=False),
        replace(end, scale_confirmed=False),
        replace(end, assumptions=replace(end.assumptions, remaining_days=D(90))),
        replace(end, assumptions=replace(end.assumptions, strike=D(105))),
    ):
        assert _control(start, gap) == "NOT_EVALUABLE"
    assert _control(replace(start, ask_at=CUTOFF), end) == "NOT_EVALUABLE"
    assert compare_product((), as_of=CUTOFF).status == "NOT_EVALUABLE"


@pytest.mark.parametrize("family", ["DISCOUNT", "CAP", "KNOCK_OUT", "UNKNOWN"])
def test_other_families_cannot_reuse_the_vanilla_model(family: str) -> None:
    start, _ = _case("CALL")
    with pytest.raises(ValueError, match="UNSUPPORTED_PRODUCT_OR_EXERCISE"):
        replace(start.assumptions, product_type=family)
    with pytest.raises(ValueError, match="FX_OR_QUANTO_UNSUPPORTED"):
        replace(start.assumptions, underlying_currency="USD")
