import json
from copy import deepcopy
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.features.scanner.api import _decode_input
from app.features.scanner.inputs import ScannerInput
from app.features.scanner.template import synthetic_template


@pytest.fixture(scope="module")
def template():
    return synthetic_template().model_dump(mode="json")


def test_synthetic_example_has_full_session_history_but_declares_partial_universe(template):
    assert len(template["sessions"]) == 252
    assert len(template["sectors"]) == 11
    assert template["universe_scope"] == "PARTIAL"
    assert len(template["members"]) < template["expected_member_count"]
    assert "2026-11-26" not in template["sessions"]


@pytest.mark.parametrize("area", ["member", "flow", "prices", "fundamental", "setup"])
def test_rejects_future_evidence_in_each_input(area, template):
    raw = deepcopy(template)
    member = {
        "member": raw["members"][0],
        "flow": raw["sectors"][0]["flows"][0],
        "prices": raw["prices"][0],
        "fundamental": raw["fundamentals"][0],
        "setup": raw["setups"][0],
    }[area]
    member["known_at"] = "2026-12-01T22:00:00Z"
    with pytest.raises(ValidationError, match="Kenntnisstichtag"):
        ScannerInput.model_validate(raw)


@pytest.mark.parametrize(
    "change", ["holiday", "missing_session", "membership", "full", "demo", "isin"]
)
def test_invalid_calendar_coverage_and_identities_are_rejected(change, template):
    raw = deepcopy(template)
    if change == "holiday":
        raw["sessions"] = sorted([*raw["sessions"], "2026-11-26"])
    if change == "missing_session":
        raw["sessions"].pop(-2)
    if change == "membership":
        raw["members"][0]["valid_to"] = raw["as_of"]
    if change == "full":
        raw["universe_scope"] = "COMPLETE"
    if change == "demo":
        raw["data_kind"] = "MARKET"
    if change == "isin":
        raw["members"][0]["isin"] = "US0378331004"
    with pytest.raises(ValidationError):
        ScannerInput.model_validate(raw)


def test_explicitly_missing_optional_sources_are_accepted_without_fabrication(template):
    inputs = ScannerInput.model_validate(
        {**template, "prices": [], "fundamentals": [], "setups": []}
    )
    assert inputs.prices == inputs.fundamentals == inputs.setups == []


def test_numeric_json_cash_flows_retain_cent_precision(template):
    raw = deepcopy(template)
    raw["sectors"][0]["flows"][0]["net_flow_usd"] = "sentinel"
    data = json.dumps(raw).replace('"sentinel"', "9007199254740992.01").encode()
    inputs, _, _ = _decode_input(bytearray(data))
    assert inputs.sectors[0].flows[0].net_flow_usd == Decimal("9007199254740992.01")
