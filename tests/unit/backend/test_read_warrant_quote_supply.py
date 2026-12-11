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
EVALUATED = "2026-01-05T12:02:00+00:00"
BASE = "/market-data"
PURPOSE_PATH = f"/position-monitoring/trades/{TRADE}/quote-acquisition"
MONITORING_PATH = "/position-monitoring/runtime/status"
REVIEW_PATH = f"/position-monitoring/trades/{TRADE}/indicative-entry?position_id={POSITION}"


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
        MONITORING_PATH: {
            "scope": "PROCESS_LOCAL_ALL_WORKSPACES",
            "enabled": True,
            "running": True,
            "cycle_running": False,
            "review_scope": "INDICATIVE_ENTRY_V2",
            "review_rule_version": "indicative-entry-review-v2",
            "hebeltrader_scope": "DISABLED",
            "interval_seconds": 900,
            "parallel_positions": 1,
            "last_cycle_started_at": RECEIVED,
            "last_cycle_completed_at": EVALUATED,
            "last_cycle_duration_seconds": 60,
            "next_run_at": "2026-01-05T12:17:00+00:00",
            "last_error": None,
            "last_error_at": None,
            "last_result": {"review_positions_evaluated": 1, "review_data_problems": 0},
            "review_notifications_enabled": False,
            "telegram_enabled": False,
            "telegram_configured": False,
        },
        REVIEW_PATH: {
            "trade_id": TRADE,
            "position_id": POSITION,
            "activation_status": "SCOPE_ENABLED",
            "runner_enabled": True,
            "notifications_enabled": False,
            "latest_assessment": {
                "evaluated_at": EVALUATED,
                "recorded_at": "2026-01-05T12:02:01+00:00",
                "outcome": "AT_OR_ABOVE_ENTRY",
                "reasons": ["INDICATIVE_BID_AT_OR_ABOVE_GROSS_ENTRY"],
                "evaluation_mode": "SOURCE_BID",
                "bid": "1.20",
                "currency": "EUR",
                "original_bid_at": None,
                "received_at": RECEIVED,
                "source_quote_at": OBSERVED,
                "source_time_basis": "SHARED_QUOTE_TIME",
                "source_freshness": "WITHIN_1800_SECONDS",
                "rule_version": "indicative-entry-review-v2",
                "source": {
                    "provider": "GETTEX_DELAYED",
                    "listing_id": LISTING,
                    "venue_mic": "MUND",
                    "source_mode": "OFFICIAL_DELAYED_FILE",
                    "quote_time_basis": "SHARED_QUOTE_TIME",
                },
            },
            "active_episodes": [],
            "assessment_count": 1,
            "read_at": "2026-01-05T12:02:02+00:00",
            "definition_version": "indicative-entry-review-v2",
            "scope": "INDICATIVE_ENTRY_V2",
            "qualified_b04": False,
            "full_baseline_activated": False,
            "read_status": "READ_ONLY",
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
    assert report["monitoring_runtime"]["last_cycle_completed_at"] == EVALUATED
    assert item["indicative_review"]["latest_assessment"]["evaluated_at"] == EVALUATED
    assert item["indicative_review"]["latest_assessment"]["source_quote_at"] == OBSERVED
    assert item["indicative_review"]["latest_assessment"]["received_at"] == RECEIVED
    assert item["indicative_review"]["latest_assessment"]["original_bid_at"] is None
    assert calls == [
        BASE + "/refresh/status",
        BASE + "/positions/quote-coverage",
        BASE + "/warrants/quote-coverage",
        MONITORING_PATH,
        PURPOSE_PATH,
        REVIEW_PATH,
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
    assert len(calls) == 6


def test_older_backend_reports_unknown_without_active_fallback(responses):
    del responses[PURPOSE_PATH]
    calls = []
    result = reader.collect(fake_read(responses, calls))["items"][0]["purpose_assessment"]
    assert result["stored_bid_suitable"] is None
    assert result["read_error"] == "PURPOSE_ENDPOINT_UNAVAILABLE"
    assert len(calls) == 6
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
    assert calls[-2] == PURPOSE_PATH + "?purpose=ORIGINAL_BID"
    review = result["items"][0]["indicative_review"]
    assert review["scope"] == "INDICATIVE_ENTRY_V2"
    assert review["qualified_b04"] is False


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
        review_path = (
            f"/position-monitoring/trades/{position['trade_id']}/indicative-entry"
            f"?position_id={position['position_id']}"
        )
        responses[review_path] = {
            **copy.deepcopy(responses[REVIEW_PATH]),
            **{key: position[key] for key in ("trade_id", "position_id")},
        }
    positions["summary"]["open_positions"] = 5
    calls = []
    report = reader.collect(fake_read(responses, calls))
    assert len(report["items"]) == 5
    assert len(calls) == 14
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
    assert len(calls) == 6


def test_cli_returns_incomplete_read_code_when_new_endpoint_is_not_installed(
    responses, monkeypatch, capsys
):
    del responses[PURPOSE_PATH]
    monkeypatch.setattr(reader, "BackendReader", lambda base: fake_read(responses, []))
    assert reader.main([]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["items"][0]["purpose_assessment"]["stored_bid_suitable"] is None


def test_stored_review_and_previous_success_never_hide_later_failure_or_bad_quote(responses):
    responses[MONITORING_PATH].update(
        last_cycle_started_at="2026-01-05T12:17:00+00:00",
        last_error="MONITORING_CYCLE_FAILED",
        last_error_at="2026-01-05T12:18:00+00:00",
    )
    responses[PURPOSE_PATH].update(
        status="UNSUITABLE", reason="WARRANT_BID_TOO_OLD", stored_bid_suitable=False
    )
    report = reader.collect(fake_read(responses, []))
    runtime = report["monitoring_runtime"]
    assert runtime["last_cycle_completed_at"] == EVALUATED
    assert runtime["last_error"] == "MONITORING_CYCLE_FAILED"
    assert runtime["last_error_at"] > runtime["last_cycle_completed_at"]
    assert runtime["last_result"]["review_data_problems"] == 0
    assert runtime["last_result_scope"] == "LAST_COMPLETED_CYCLE_NOT_CURRENT_POSITION_COVERAGE"
    item = report["items"][0]
    review = item["indicative_review"]
    assert review["assessment_scope"] == "STORED_REVIEW_NOT_CURRENT_QUOTE_QUALIFICATION"
    assert review["latest_assessment"]["outcome"] == "AT_OR_ABOVE_ENTRY"
    assert review["latest_assessment"]["evaluated_at"] == EVALUATED
    assert item["purpose_assessment"]["stored_bid_suitable"] is False


@pytest.mark.parametrize("activated", [True, False])
def test_no_stored_review_is_a_valid_read_and_never_qualifies_monitoring(
    responses, monkeypatch, capsys, activated
):
    responses[MONITORING_PATH].update(
        enabled=activated,
        running=activated,
        review_scope="INDICATIVE_ENTRY_V2" if activated else "DISABLED",
        last_cycle_started_at=None,
        last_cycle_completed_at=None,
        last_result=None,
    )
    responses[REVIEW_PATH].update(
        activation_status="SCOPE_ENABLED" if activated else "NOT_ACTIVATED",
        runner_enabled=activated,
        latest_assessment=None,
        assessment_count=0,
    )
    monkeypatch.setattr(reader, "BackendReader", lambda base: fake_read(responses, []))
    # Exit 0 means these reads succeeded, even when the runner is disabled/unproven.
    assert reader.main([]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["monitoring_runtime"]["last_cycle_completed_at"] is None
    assert report["monitoring_runtime"]["enabled"] is activated
    review = report["items"][0]["indicative_review"]
    assert review["runner_enabled"] is activated
    assert review["latest_assessment"] is None
    assert review["assessment_count"] == 0


def test_stored_data_problem_is_preserved_with_exact_source_and_time_fields(responses):
    responses[REVIEW_PATH]["latest_assessment"].update(
        outcome="UNAVAILABLE",
        reasons=["WARRANT_QUOTE_RETRY_PENDING"],
        original_bid_at="2026-01-05T11:59:55+00:00",
    )
    responses[REVIEW_PATH]["active_episodes"] = [
        {
            "kind": "DATA_UNAVAILABLE",
            "opened_at": EVALUATED,
            "rule_version": "indicative-entry-review-v2",
        }
    ]
    report = reader.collect(fake_read(responses, []))
    review = report["items"][0]["indicative_review"]
    assert review["active_episodes"][0]["kind"] == "DATA_UNAVAILABLE"
    saved = review["latest_assessment"]
    assert saved["outcome"] == "UNAVAILABLE"
    assert saved["reasons"] == ["WARRANT_QUOTE_RETRY_PENDING"]
    assert saved["source"]["listing_id"] == LISTING
    assert saved["original_bid_at"] != saved["source_quote_at"]
    assert saved["source_quote_at"] == OBSERVED
    assert saved["received_at"] == RECEIVED
    assert saved["evaluated_at"] == EVALUATED
    assert saved["recorded_at"] == "2026-01-05T12:02:01+00:00"
    # A newly usable quote does not rewrite a previously persisted rule result.
    assert report["items"][0]["purpose_assessment"]["stored_bid_suitable"] is True


@pytest.mark.parametrize(
    ("path", "section", "code"),
    [
        (MONITORING_PATH, "monitoring_runtime", "MONITORING_ENDPOINT_UNAVAILABLE"),
        (REVIEW_PATH, "indicative_review", "REVIEW_ENDPOINT_OR_POSITION_UNAVAILABLE"),
    ],
)
def test_missing_monitoring_read_stays_unknown_without_active_fallback(
    responses, monkeypatch, capsys, path, section, code
):
    del responses[path]
    calls = []
    monkeypatch.setattr(reader, "BackendReader", lambda base: fake_read(responses, calls))
    assert reader.main([]) == 2
    report = json.loads(capsys.readouterr().out)
    value = report[section] if section in report else report["items"][0][section]
    assert value["read_status"] == "UNKNOWN"
    assert value["read_error"] == code
    assert len(calls) == 6
    assert calls.count(path) == 1
    assert set(calls) == {
        BASE + "/refresh/status",
        BASE + "/positions/quote-coverage",
        BASE + "/warrants/quote-coverage",
        MONITORING_PATH,
        PURPOSE_PATH,
        REVIEW_PATH,
    }


@pytest.mark.parametrize("key", ["trade_id", "position_id"])
def test_stored_review_requires_same_existing_position(responses, key):
    responses[REVIEW_PATH][key] = WARRANT
    review = reader.collect(fake_read(responses, []))["items"][0]["indicative_review"]
    assert review["read_error"] == "REVIEW_IDENTITY_MISMATCH"
    assert review["latest_assessment"] is None


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("read_status", "REFRESHED"),
        ("qualified_b04", True),
        ("full_baseline_activated", True),
        ("runner_enabled", "true"),
        ("scope", []),
    ],
)
def test_review_does_not_accept_changed_passive_or_rule_contract(responses, key, value):
    responses[REVIEW_PATH][key] = value
    review = reader.collect(fake_read(responses, []))["items"][0]["indicative_review"]
    assert review["read_status"] == "UNKNOWN"
    assert review["read_error"] == "REVIEW_PASSIVE_CONTRACT_INVALID"


@pytest.mark.parametrize(
    ("key", "value"),
    [("enabled", "true"), ("review_scope", []), ("scope", "CURRENT_POSITION")],
)
def test_monitoring_runtime_does_not_infer_scope_or_activation(responses, key, value):
    responses[MONITORING_PATH][key] = value
    runtime = reader.collect(fake_read(responses, []))["monitoring_runtime"]
    assert runtime["read_status"] == "UNKNOWN"
    assert runtime["read_error"] == "MONITORING_RUNTIME_CONTRACT_INVALID"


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
