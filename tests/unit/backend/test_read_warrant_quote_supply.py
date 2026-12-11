"""Synthetic local GET evidence; no providers, inventory writes or Linux changes."""

import copy
import importlib.util
import io
import json
from pathlib import Path
from urllib.error import HTTPError
from uuid import UUID

import pytest

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "read_warrant_quote_supply", ROOT / "scripts/read-warrant-quote-supply.py"
)
assert SPEC is not None and SPEC.loader is not None
reader = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reader)

WORKSPACE = "00000000-0000-4000-8000-000000000001"
POSITION = "00000000-0000-4000-8000-000000000002"
TRADE = "00000000-0000-4000-8000-000000000003"
WARRANT = "00000000-0000-4000-8000-000000000004"
LISTING = "00000000-0000-4000-8000-000000000005"
OBSERVED = "2026-01-05T12:00:00+00:00"
RECEIVED = "2026-01-05T12:01:00+00:00"
BASE = "/market-data"
PURPOSE_PATH = f"/position-monitoring/trades/{TRADE}/quote-acquisition"


@pytest.fixture
def responses():
    route = {
        "provider": "GETTEX_DELAYED",
        "listing_id": LISTING,
        "mic": "MUND",
        "currency": "EUR",
        "configured": True,
        "route_reason": "ROUTE_IDENTITY_VERIFIED",
        "observation_status": "BID_WITHIN_AGE_BUDGET",
        "observed_at": OBSERVED,
        "retrieved_at": RECEIVED,
        "bid": "1.20",
    }
    position = {
        "position_id": POSITION,
        "trade_id": TRADE,
        "warrant_id": WARRANT,
        "name": "Synthetic warrant alpha",
        "isin": "DE000AA00000",
        "selection_status": "SELECTED",
        "selection_reason": "SINGLE_VERIFIED_ROUTE",
        "policy_version": "VERIFIED_ROUTE_RECONCILIATION_V1",
        "selected_provider": "GETTEX_DELAYED",
        "warrant_listing_id": LISTING,
        "mic": "MUND",
        "currency": "EUR",
        # This broader flag must never qualify a strict rule in the helper.
        "monitoring_usable": True,
    }
    product = {
        "warrant_id": WARRANT,
        "name": position["name"],
        "isin": position["isin"],
        "coverage": "BID_WITHIN_AGE_BUDGET",
        "routes": [route],
        "discovery_reasons": [],
    }
    envelope = {
        "assessed_at": RECEIVED,
        "assessment_scope": reader.COVERAGE_SCOPE,
        "execution_usable": False,
    }
    return {
        BASE
        + "/refresh/status": {
            "workspace_id": WORKSPACE,
            "enabled": True,
            "leader": True,
            "last_scan_at": RECEIVED,
            "last_error": None,
        },
        BASE
        + "/positions/quote-coverage": {
            **envelope,
            "items": [position],
            "summary": {"open_positions": 1},
        },
        BASE + "/warrants/quote-coverage": {**envelope, "items": [product]},
        PURPOSE_PATH: {
            "status": "USABLE",
            "reason": "STORED_QUOTE_SUITABLE",
            "purpose": "INDICATIVE_ENTRY_V2",
            "selected_source": "GETTEX_DELAYED",
            "listing_id": LISTING,
            "bid": "1.20",
            "observed_at": OBSERVED,
            "retrieved_at": RECEIVED,
            "time_basis": "SHARED_QUOTE_TIME",
            "assessed_at": RECEIVED,
            "from_store": True,
            "stored_bid_suitable": True,
            "execution_usable": False,
            "trade_id": TRADE,
            "position_id": POSITION,
            "warrant_id": WARRANT,
            "attempts": [],
        },
    }


def fake_read(responses, calls):
    def read(path):
        calls.append(path)
        if path not in responses:
            raise reader.ReadError("HTTP_404")
        return copy.deepcopy(responses[path])

    return read


def test_reads_existing_positions_route_selection_and_backend_bid_assessment(responses):
    calls = []
    report = reader.collect(fake_read(responses, calls), workspace_id=UUID(WORKSPACE))
    item = report["items"][0]
    assert report["read_only"] is True
    assert report["workspace_id"] == WORKSPACE
    assert item["confirmed_route_present"] is True
    assert item["selection"]["selection_reason"] == "SINGLE_VERIFIED_ROUTE"
    assert item["purpose_assessment"]["stored_bid_suitable"] is True
    assert item["purpose_assessment"]["observed_at"] == OBSERVED
    assert item["purpose_assessment"]["retrieved_at"] == RECEIVED
    assert calls == [
        BASE + "/refresh/status",
        BASE + "/positions/quote-coverage",
        BASE + "/warrants/quote-coverage",
        PURPOSE_PATH,
    ]


@pytest.mark.parametrize("status", sorted(reader.ACQUISITION_STATUSES - {"USABLE"}))
def test_unqualified_purpose_is_never_replaced_by_coverage_or_monitoring_flag(responses, status):
    responses[PURPOSE_PATH].update(
        status=status,
        reason="ORIGINAL_BID_SOURCE_CONTRACT_UNSUPPORTED",
        stored_bid_suitable=False,
    )
    result = reader.collect(fake_read(responses, []))["items"][0]["purpose_assessment"]
    assert result["stored_bid_suitable"] is False
    assert result["status"] == status
    assert result["reason"] == "ORIGINAL_BID_SOURCE_CONTRACT_UNSUPPORTED"


def test_usable_indicative_rule_reference_is_not_a_usable_bid(responses):
    responses[PURPOSE_PATH + "?purpose=INDICATIVE_RULE"] = {
        **responses.pop(PURPOSE_PATH),
        "purpose": "INDICATIVE_RULE",
        "bid": None,
        "reference_price": "1.10",
        "reference_price_type": "LAST_TRADE",
        "stored_bid_suitable": False,
    }
    result = reader.collect(fake_read(responses, []), purpose="INDICATIVE_RULE")["items"][0][
        "purpose_assessment"
    ]
    assert result["status"] == "USABLE"
    assert result["stored_bid_suitable"] is False
    assert result["reference_price"] == "1.10"
    assert result["reference_price_type"] == "LAST_TRADE"


def test_passive_reference_also_requires_stored_evidence(responses):
    responses[PURPOSE_PATH].update(
        purpose="INDICATIVE_RULE", bid=None, stored_bid_suitable=False, from_store=False
    )
    result = reader.collect(fake_read(responses, []))["items"][0]["purpose_assessment"]
    assert result["status"] == "UNKNOWN"
    assert result["stored_bid_suitable"] is None
    assert result["read_error"] == "ACQUISITION_PASSIVE_CONTRACT_INVALID"


def test_provider_wait_is_read_without_starting_an_attempt(responses):
    responses[PURPOSE_PATH].update(
        status="PROVIDER_ERROR",
        reason="WARRANT_QUOTE_RETRY_PENDING",
        stored_bid_suitable=False,
        next_retry_at="2026-01-05T12:06:00+00:00",
    )
    calls = []
    result = reader.collect(fake_read(responses, calls))["items"][0]["purpose_assessment"]
    assert result["next_retry_at"] == "2026-01-05T12:06:00+00:00"
    assert result["reason"] == "WARRANT_QUOTE_RETRY_PENDING"
    assert len(calls) == 4


def test_older_backend_reports_unknown_without_active_fallback(responses):
    del responses[PURPOSE_PATH]
    calls = []
    result = reader.collect(fake_read(responses, calls))["items"][0]["purpose_assessment"]
    assert result["stored_bid_suitable"] is None
    assert result["read_error"] == "PURPOSE_ENDPOINT_UNAVAILABLE"
    assert len(calls) == 4
    assert all("product-valuation" not in path and "/refresh/run" not in path for path in calls)


def test_purpose_and_position_filters_select_only_existing_identity(responses):
    responses[BASE + f"/positions/quote-coverage?position_id={POSITION}"] = responses.pop(
        BASE + "/positions/quote-coverage"
    )
    responses[BASE + f"/warrants/quote-coverage?warrant_id={WARRANT}"] = responses.pop(
        BASE + "/warrants/quote-coverage"
    )
    responses[PURPOSE_PATH + "?purpose=ORIGINAL_BID"] = {
        **responses.pop(PURPOSE_PATH),
        "purpose": "ORIGINAL_BID",
        "status": "UNSUITABLE",
        "reason": "ORIGINAL_BID_SOURCE_CONTRACT_UNSUPPORTED",
        "stored_bid_suitable": False,
    }
    calls = []
    result = reader.collect(
        fake_read(responses, calls), purpose="ORIGINAL_BID", position_id=UUID(POSITION)
    )
    assert result["requested_purpose"] == "ORIGINAL_BID"
    assert result["items"][0]["purpose_assessment"]["stored_bid_suitable"] is False
    assert calls[-1] == PURPOSE_PATH + "?purpose=ORIGINAL_BID"


def test_no_confirmed_route_is_reported_without_product_creation(responses):
    responses[BASE + "/warrants/quote-coverage"]["items"][0]["routes"][0]["configured"] = False
    responses[PURPOSE_PATH].update(
        status="NO_CONFIRMED_ROUTE",
        reason="NO_CONFIRMED_ROUTE",
        bid=None,
        stored_bid_suitable=False,
    )
    item = reader.collect(fake_read(responses, []))["items"][0]
    assert item["confirmed_route_present"] is False
    assert item["confirmed_routes"] == []
    assert item["purpose_assessment"]["stored_bid_suitable"] is False


def test_all_open_positions_are_read_without_a_fixed_count_or_product_name(responses):
    positions = responses[BASE + "/positions/quote-coverage"]
    products = responses[BASE + "/warrants/quote-coverage"]
    for number in range(10, 14):
        identity = str(UUID(int=number))
        position = {
            **copy.deepcopy(positions["items"][0]),
            "position_id": identity,
            "trade_id": str(UUID(int=number + 10)),
            "warrant_id": str(UUID(int=number + 20)),
            "name": f"Synthetic warrant {number}",
        }
        positions["items"].append(position)
        products["items"].append(
            {**copy.deepcopy(products["items"][0]), "warrant_id": position["warrant_id"]}
        )
        path = f"/position-monitoring/trades/{position['trade_id']}/quote-acquisition"
        responses[path] = {
            **copy.deepcopy(responses[PURPOSE_PATH]),
            **{key: position[key] for key in ("trade_id", "position_id", "warrant_id")},
        }
    positions["summary"]["open_positions"] = 5
    calls = []
    report = reader.collect(fake_read(responses, calls))
    assert len(report["items"]) == 5
    assert len(calls) == 8
    assert {item["position_id"] for item in report["items"]} == {
        item["position_id"] for item in positions["items"]
    }


def test_wrong_workspace_stops_before_reading_positions(responses):
    calls = []
    with pytest.raises(reader.ReadError, match="WORKSPACE_MISMATCH"):
        reader.collect(fake_read(responses, calls), workspace_id=UUID(POSITION))
    assert calls == [BASE + "/refresh/status"]


@pytest.mark.parametrize("conflict", ["product", "duplicate_position", "active_report", "count"])
def test_inconsistent_coverage_cannot_qualify_an_instrument(responses, conflict):
    if conflict == "product":
        responses[BASE + "/warrants/quote-coverage"]["items"][0]["isin"] = "DE000BB00000"
    elif conflict == "duplicate_position":
        positions = responses[BASE + "/positions/quote-coverage"]["items"]
        positions.append(copy.deepcopy(positions[0]))
    elif conflict == "active_report":
        responses[BASE + "/positions/quote-coverage"]["execution_usable"] = True
    else:
        responses[BASE + "/positions/quote-coverage"]["summary"]["open_positions"] = 2
    with pytest.raises(reader.ReadError):
        reader.collect(fake_read(responses, []))


def test_mismatched_new_endpoint_purpose_fails_closed(responses):
    responses[PURPOSE_PATH + "?purpose=ORIGINAL_BID"] = responses[PURPOSE_PATH]
    result = reader.collect(fake_read(responses, []), purpose="ORIGINAL_BID")["items"][0]
    assert result["purpose_assessment"]["stored_bid_suitable"] is None
    assert result["purpose_assessment"]["read_error"] == "ACQUISITION_PURPOSE_MISMATCH"


@pytest.mark.parametrize("conflict", ["identity", "not_stored", "execution_permission"])
def test_new_endpoint_must_supply_exact_passive_evidence(responses, conflict):
    if conflict == "identity":
        responses[PURPOSE_PATH]["warrant_id"] = LISTING
    elif conflict == "not_stored":
        responses[PURPOSE_PATH]["from_store"] = False
    else:
        responses[PURPOSE_PATH]["execution_usable"] = True
    result = reader.collect(fake_read(responses, []))["items"][0]["purpose_assessment"]
    assert result["stored_bid_suitable"] is None
    assert result["read_error"] in {
        "ACQUISITION_IDENTITY_MISMATCH",
        "ACQUISITION_PASSIVE_CONTRACT_INVALID",
    }


@pytest.mark.parametrize("purpose", [None, *reader.PURPOSES])
def test_actual_cli_uses_only_bodyless_get_and_writes_only_stdout(
    responses, monkeypatch, capsys, tmp_path, purpose
):
    calls = []
    arguments = ["--workspace-id", WORKSPACE]
    if purpose is not None:
        responses[PURPOSE_PATH + "?purpose=" + purpose] = {
            **responses.pop(PURPOSE_PATH),
            "purpose": purpose,
        }
        arguments += ["--purpose", purpose]

    class Opener:
        def open(self, request, timeout):
            assert request.get_method() == "GET"
            assert request.data is None
            assert timeout == 30
            prefix = "http://localhost:8000/api/v1"
            assert request.full_url.startswith(prefix)
            path = request.full_url.removeprefix(prefix)
            calls.append(path)
            return io.BytesIO(json.dumps(responses[path]).encode())

    monkeypatch.setattr(reader, "build_opener", lambda *handlers: Opener())
    monkeypatch.chdir(tmp_path)
    assert reader.main(arguments) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert json.loads(output.out)["items"][0]["purpose_assessment"]["stored_bid_suitable"] is True
    assert list(tmp_path.iterdir()) == []
    assert len(calls) == 4


def test_cli_returns_incomplete_read_code_when_new_endpoint_is_not_installed(
    responses, monkeypatch, capsys
):
    del responses[PURPOSE_PATH]
    monkeypatch.setattr(reader, "BackendReader", lambda base: fake_read(responses, []))
    assert reader.main([]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["items"][0]["purpose_assessment"]["stored_bid_suitable"] is None


def test_transport_does_not_expose_provider_body_or_redirect_target(monkeypatch):
    class Opener:
        def open(self, request, timeout):
            raise HTTPError(request.full_url, 302, "private upstream body", {}, None)

    handler = reader.NoRedirect()
    assert handler.redirect_request(None, None, 302, "", {}, "https://provider.invalid") is None
    monkeypatch.setattr(reader, "build_opener", lambda *handlers: Opener())
    with pytest.raises(reader.ReadError, match=r"^HTTP_302$"):
        reader.BackendReader("http://localhost:8000/api/v1")("/market-data/refresh/status")


@pytest.mark.parametrize(
    "url",
    [
        "https://user:secret@localhost:8000",
        "http://localhost:8000?token=secret",
        "file:///private",
        "http://localhost:8000/unexpected-path",
    ],
)
def test_credentials_and_non_backend_urls_are_rejected(url):
    with pytest.raises(reader.argparse.ArgumentTypeError):
        reader.api_base(url)
