"""Synthetic local GET evidence; no providers, inventory writes or Linux changes."""

import copy
import importlib.util
import io
import json
from pathlib import Path
from types import SimpleNamespace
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
DEADLINE_PATH = (
    f"/position-monitoring/trades/{TRADE}/product-deadline-review?position_id={POSITION}"
)
GETTEX_JOB = f"GETTEX_MAPPING:{WARRANT}:DE000AA00000"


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
            "jobs": [
                {
                    "job": GETTEX_JOB,
                    "instrument_id": WARRANT,
                    "isin": "DE000AA00000",
                    "status": "ERROR",
                    "reason": "MarketDataUnavailableError",
                    "checked_at": RECEIVED,
                    "last_success_at": OBSERVED,
                    "next_run_at": "2026-01-05T13:01:00+00:00",
                    "execution": {"running": False, "started_at": None, "elapsed_seconds": None},
                    "diagnostics": {
                        "scope": "PROCESS_LOCAL",
                        "checks": [
                            {
                                "kind": "JOB",
                                "source": None,
                                "listing_id": None,
                                "status": "ERROR",
                                "category": "PROVIDER_ERROR",
                                "reason": "GETTEX_DELAYED_RECENT_FILE_NOT_AVAILABLE",
                                "waiting": False,
                                "qualified_success": False,
                                "consecutive_failures": 2,
                                "first_failure_at": OBSERVED,
                                "last_failure_at": RECEIVED,
                                "last_failure_reason": "GETTEX_DELAYED_RECENT_FILE_NOT_AVAILABLE",
                                "last_failure_category": "PROVIDER_ERROR",
                                "last_success_at": None,
                                "recovered_at": None,
                                "last_checked_at": RECEIVED,
                                "observed_in_latest_run": True,
                            }
                        ],
                    },
                }
            ],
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
            "last_rule_checks": [
                {
                    "trade_id": TRADE,
                    "position_id": POSITION,
                    "isin": "DE000AA00000",
                    "rule_key": "TAKE_PROFIT_PRICE:1",
                    "threshold": "1.50",
                    "status": "BLOCKED",
                    "reason": "RULE_PRICE_BASIS_UNCONFIRMED",
                }
            ],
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
        DEADLINE_PATH: {
            "trade_id": TRADE,
            "position_id": POSITION,
            "activation_status": "SCOPE_ENABLED",
            "runner_enabled": True,
            "notifications_enabled": False,
            "latest_assessment": {
                "evaluated_at": EVALUATED,
                "recorded_at": "2026-01-05T12:02:01+00:00",
                "outcome": "UNAVAILABLE",
                "reasons": ["PRODUCT_EXIT_LISTING_MISSING"],
                "scheduled_at": None,
                "scheduled_on": None,
                "owner_basis_id": "synthetic-owner-basis",
                "product_evidence": {
                    "workspace_id": WORKSPACE,
                    "warrant_id": WARRANT,
                    "known_at": EVALUATED,
                    "status": "MISSING",
                    "reasons": ["PRODUCT_EXIT_LISTING_MISSING"],
                    "maturity_on": "2026-12-18",
                    "product_end_on": "2026-12-18",
                    "product_end_basis": "FINAL_VALUATION_DAY",
                    "payment_on": "2026-12-28",
                    "payment_basis": "FINAL_PAYMENT_DAY",
                    "payment_qualifier": "EXPECTED_LATEST",
                    "last_trading_on": "2026-12-17",
                    "exit_listing_id": None,
                    "exit_venue_mic": None,
                    "source_reference": "https://issuer.example/synthetic.pdf",
                },
                "calculation": None,
                "qualified_b05": False,
                "product_cutoff_status": "UNVERIFIED",
            },
            "active_episodes": [
                {"kind": "DATA_UNAVAILABLE", "opened_at": EVALUATED, "episode_number": 1}
            ],
            "assessment_count": 1,
            "episode_count": 1,
            "read_at": "2026-01-05T12:02:02+00:00",
            "definition_version": "product-deadline-review-v1",
            "scope": reader.DEADLINE_SCOPE,
            "qualified_b05": False,
            "product_cutoff_status": "UNVERIFIED",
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


HEALTH_PATH = f"/position-monitoring/trades/{TRADE}/health"
VALUATION_PATH = f"/position-monitoring/trades/{TRADE}/product-valuation"
SPARCERO_PATH = BASE + "/sparcero/status"
UNDERLYING = "00000000-0000-4000-8000-000000000006"
PRIMARY = "00000000-0000-4000-8000-000000000007"


@pytest.fixture
def matrix_responses(responses):
    responses[HEALTH_PATH] = {
        "trade_id": TRADE,
        "position_id": POSITION,
        "status": "STALE",
        "reason": "COMPLETED_DAILY_PRICE_STALE",
        "age_days": 4,
        "trading_date": "2026-01-01",
        "market_data_observed_at": RECEIVED,
        "basis": {
            "underlying_id": UNDERLYING,
            "listing_id": PRIMARY,
            "isin": "US0000000000",
            "currency": "USD",
            "venue_mic": "XNAS",
        },
        "daily_price": {
            "listing_id": PRIMARY,
            "provider": "EODHD",
            "provider_symbol": "TEST.US",
            "trading_date": "2026-01-01",
            "currency": "USD",
            "close": "142.90",
            "source_updated_at": None,
            "retrieved_at": RECEIVED,
        },
    }
    responses[PURPOSE_PATH + "?purpose=INDICATIVE_RULE"] = {
        **responses[PURPOSE_PATH],
        "purpose": "INDICATIVE_RULE",
        "status": "BLOCKED",
        "reason": "NO_VERIFIED_QUOTE_SOURCE",
        "stored_bid_suitable": False,
    }
    return responses


@pytest.fixture
def elapsed(monkeypatch):
    elapsed = [0]
    monkeypatch.setattr(
        reader,
        "time",
        SimpleNamespace(
            monotonic=lambda: elapsed[-1],
            sleep=lambda seconds: elapsed.append(elapsed[-1] + seconds),
        ),
    )
    return elapsed


def test_optional_wait_reads_only_status_until_a_new_scan_and_first_held_results(elapsed):
    snapshots = iter(
        [
            (OBSERVED, "BLOCKED", False),
            (OBSERVED, "BLOCKED", False),
            (RECEIVED, "PENDING", False),
            (RECEIVED, "PENDING", True),
            (RECEIVED, "AVAILABLE", True),
            (RECEIVED, "BLOCKED", False),
        ]
    )

    def read(path):
        assert path == BASE + "/refresh/status"
        scan, status, running = next(snapshots)
        return {
            "workspace_id": WORKSPACE,
            "enabled": True,
            "leader": True,
            "last_scan_at": scan,
            "jobs": [
                {"held": False, "status": "PENDING"},
                {
                    "held": True,
                    "status": status,
                    "execution": {"running": running},
                    "checked_at": None if status == "PENDING" else scan,
                },
            ],
        }

    workspace, note = reader.wait_for_first_pass(read, 100, None)
    assert str(workspace) == WORKSPACE
    assert elapsed == [0, 15, 30, 45, 60, 75]
    assert "Kein offener Erstlauf" in note


def test_optional_wait_is_bounded_and_never_switches_workspaces(elapsed):
    status = {"workspace_id": WORKSPACE, "leader": False}
    _, note = reader.wait_for_first_pass(lambda _: status, 19, None)
    assert elapsed == [0, 15, 19] and "Zwischenstand" in note
    status["enabled"] = False
    _, note = reader.wait_for_first_pass(lambda _: status, 19, None)
    assert "deaktiviert" in note and elapsed == [0, 15, 19]
    status.pop("enabled")
    snapshots = iter([status, {**status, "workspace_id": TRADE}])
    with pytest.raises(reader.ReadError, match="WORKSPACE_MISMATCH"):
        reader.wait_for_first_pass(lambda _: next(snapshots), 30, None)


def test_matrix_keeps_independent_saved_eod_and_scoped_refresh_job(matrix_responses):
    jobs = matrix_responses[BASE + "/refresh/status"]["jobs"]
    jobs.append(
        {
            "job": f"UNDERLYING_EOD:{UNDERLYING}:{PRIMARY}",
            "instrument_id": UNDERLYING,
            "listing_id": PRIMARY,
            "isin": "US0000000000",
            "status": "ERROR",
            "reason": "EODHD_DISABLED",
        }
    )
    calls = []
    report = reader.collect(fake_read(matrix_responses, calls), matrix=True)
    row = report["matrix"][0]
    eod = row["underlying_eod"]
    assert row["rule_bid_suitable"] is False
    assert eod["daily_price"]["close"] == "142.90"
    assert eod["daily_price"]["source_updated_at"] is None
    assert eod["daily_price"]["retrieved_at"] == RECEIVED
    assert eod["daily_price"]["currency"] == "USD"
    assert eod["status"] == "STALE" and eod["age_days"] == 4
    assert [job["reason"] for job in eod["refresh_jobs"]] == ["EODHD_DISABLED"]
    assert report["underlying_eod_by_position"]["STALE"] == 1
    brief = reader.brief_report(report)
    assert "gespeicherter Tageskurs STALE · Positionen 1" in brief
    assert "Tagesimport je Position · 1 fehlgeschlagen (EODHD_DISABLED)" in brief
    assert calls.count(HEALTH_PATH) == 1
    assert all("/refresh/run" not in path and "/import" not in path for path in calls)


def test_saved_close_does_not_imply_successful_import(matrix_responses):
    matrix_responses[HEALTH_PATH].update(status="OK", reason="COMPLETED_DAILY_PRICE_CURRENT")
    jobs = matrix_responses[BASE + "/refresh/status"]["jobs"]
    daily = {
        "job": f"UNDERLYING_EOD:{UNDERLYING}:{PRIMARY}",
        "instrument_id": UNDERLYING,
        "listing_id": PRIMARY,
        "isin": "US0000000000",
        "status": "BLOCKED",
        "reason": "EODHD_QUOTA_EXTRA_PRESENT",
        "last_success_at": OBSERVED,
        "checked_at": RECEIVED,
        "execution": {"running": False},
    }
    jobs.append(
        {
            **daily,
            "job": f"EODHD_MAPPING:{UNDERLYING}:{PRIMARY}",
            "status": "AVAILABLE",
            "reason": "EXISTING_MAPPING_PRESERVED",
        }
    )
    without_job = reader.collect(fake_read(matrix_responses, []), matrix=True)
    assert "Tagesimport je Position · 1 ohne Importauftrag" in reader.brief_report(without_job)
    jobs.append(daily)
    blocked = reader.collect(fake_read(matrix_responses, []), matrix=True)
    assert "1 blockiert (EODHD_QUOTA_EXTRA_PRESENT)" in reader.brief_report(blocked)
    daily.update(status="AVAILABLE", reason="COMPLETED_EOD_IMPORTED")
    imported = reader.collect(fake_read(matrix_responses, []), matrix=True)
    # Multiple positions can share one listing. Count positions, never HTTP requests.
    rows = blocked["matrix"] * 2 + imported["matrix"] * 4
    assert reader._daily_import_lines(rows) == [
        "EODHD · gespeicherter Tageskurs OK · Positionen 6 · Tagesimport je Position"
        " · 4 erfolgreich · 2 blockiert (EODHD_QUOTA_EXTRA_PRESENT)"
    ]
    assert blocked["underlying_eod_by_position"]["OK"] == 1
    assert "Zuordnung blockiert" not in reader.brief_report(blocked)


@pytest.mark.parametrize(
    ("status", "reason", "running", "label"),
    [
        ("BLOCKED", "EODHD_QUOTA_EXTRA_PRESENT", True, "laufend"),
        ("AVAILABLE", "COMPLETED_EOD_IMPORTED", True, "laufend"),
        ("PENDING", "AWAITING_FIRST_REFRESH", False, "ausstehend"),
        ("DEFERRED", "EODHD_HELD_IMPORT_RECENT", False, "zurückgestellt"),
        ("AVAILABLE", "OTHER", False, "ungeklärt"),
        ("MISSING", "NO_COMPLETED_EOD_RETURNED", False, "ohne Ergebnis"),
    ],
)
def test_import_summary_separates_unsettled_outcomes(
    matrix_responses, status, reason, running, label
):
    jobs = matrix_responses[BASE + "/refresh/status"]["jobs"]
    jobs.append(
        {
            "job": f"UNDERLYING_EOD:{UNDERLYING}:{PRIMARY}",
            "instrument_id": UNDERLYING,
            "listing_id": PRIMARY,
            "isin": "US0000000000",
            "status": status,
            "reason": reason,
            "execution": {"running": running},
        }
    )
    brief = reader.brief_report(reader.collect(fake_read(matrix_responses, []), matrix=True))
    assert f"Tagesimport je Position · 1 {label}" in brief
    assert "1 erfolgreich" not in brief
    if running:
        assert reason not in brief


@pytest.mark.parametrize(
    "change",
    [
        {"provider": "OTHER"},
        {"currency": "EUR"},
        {"listing_id": LISTING},
        {"source_updated_at": EVALUATED},
        {"close": "NaN"},
        {"trading_date": "2026-01-02"},
    ],
)
def test_matrix_rejects_mismatched_underlying_without_losing_product(matrix_responses, change):
    matrix_responses[HEALTH_PATH]["daily_price"].update(change)
    report = reader.collect(fake_read(matrix_responses, []), matrix=True)
    row = report["matrix"][0]
    assert row["underlying_eod"]["daily_price"] is None
    assert row["underlying_eod"]["read_error"]
    assert report["underlying_eod_by_position"]["UNKNOWN"] == 1
    assert row["selected_provider"] == "GETTEX_DELAYED"


def test_unmapped_listing_retains_scoped_job_without_claiming_a_daily_price(matrix_responses):
    matrix_responses[HEALTH_PATH].update(
        status="ERROR", reason="NO_ACTIVE_MAPPING", daily_price=None
    )
    runtime = matrix_responses[BASE + "/refresh/status"]
    runtime["settings"] = {"auto_configure": False}
    runtime["jobs"].append(
        {
            "job": f"EODHD_MAPPING:{UNDERLYING}:{PRIMARY}",
            "instrument_id": UNDERLYING,
            "listing_id": PRIMARY,
            "isin": "US0000000000",
            "listing_currency": "USD",
            "listing_mic": "XNAS",
            "candidate_currencies": "EUR",
            "search_reason": "NO_MATCH",
            "search_endpoint": "private",
        }
    )
    report = reader.collect(fake_read(matrix_responses, []), matrix=True)
    eod = report["matrix"][0]["underlying_eod"]
    assert eod["basis"]["venue_mic"] == "XNAS"
    assert eod["status"] == "ERROR" and eod["daily_price"] is None
    assert eod["auto_configure"] is False
    assert eod["refresh_jobs"][0]["candidate_currencies"] == "EUR"
    assert "search_endpoint" not in eod["refresh_jobs"][0]
    brief = reader.brief_report(report)
    assert "US0000000000 XNAS USD NO_ACTIVE_MAPPING Auto=False" in brief
    assert "EODHD_MAPPING NO_MATCH EUR" in brief
    assert "Tagesimport je Position" not in brief
    assert all(value not in brief for value in (PRIMARY, POSITION, TRADE, WORKSPACE, "private"))
    runtime["jobs"][-1]["listing_currency"] = "EUR"
    report = reader.collect(fake_read(matrix_responses, []), matrix=True)
    assert report["matrix"][0]["underlying_eod"]["status"] == "UNKNOWN"


@pytest.fixture
def stock_reference_responses(matrix_responses):
    health = matrix_responses[HEALTH_PATH]
    health.update(status="ERROR", reason="NO_ACTIVE_MAPPING", daily_price=None)
    health["basis"].update(venue_mic="MUND", currency="EUR")
    runtime = matrix_responses[BASE + "/refresh/status"]
    runtime["settings"] = {"auto_configure": False, "held_eodhd_enabled": True}
    identity = {
        "instrument_id": UNDERLYING,
        "listing_id": PRIMARY,
        "isin": "US0000000000",
        "listing_currency": "EUR",
        "listing_mic": "MUND",
        "held": True,
    }
    runtime["jobs"].extend(
        [
            {
                **identity,
                "job": f"EODHD_MAPPING:{UNDERLYING}:{PRIMARY}",
                "status": "BLOCKED",
                "reason": "EODHD_ISIN_NOT_FOUND_ON_VENUE",
                "search_reason": "EODHD_SEARCH_ISIN_NOT_FOUND",
                "id_mapping_reason": "EODHD_ID_MAPPING_NOT_FOUND",
            },
            {
                **identity,
                "job": f"HELD_REFERENCE_EOD:{UNDERLYING}:{PRIMARY}",
                "status": "AVAILABLE",
                "reason": "EODHD_REFERENCE_CLOSE",
                "stock_reference": {
                    "isin": identity["isin"],
                    "provider": "EODHD",
                    "mic": "XNAS",
                    "exchange": "US",
                    "symbol": "SYN",
                    "currency": "USD",
                    "price_type": "EOD",
                    "close": "103.45",
                    "trading_date": "2026-01-02",
                    "retrieved_at": RECEIVED,
                    "execution_usable": False,
                    "endpoint": "secret",
                },
            },
        ]
    )
    return matrix_responses


@pytest.mark.parametrize(
    ("prefix", "mic", "exchange", "currency"),
    [
        ("US", "XNAS", "US", "USD"),
        ("US", "XNYS", "US", "USD"),
        ("DE", "XETR", "XETRA", "EUR"),
        ("CH", "XSWX", "SW", "CHF"),
    ],
)
def test_stock_reference_is_separate_from_primary_health_product_and_rule(
    stock_reference_responses, prefix, mic, exchange, currency
):
    responses = stock_reference_responses
    jobs = responses[BASE + "/refresh/status"]["jobs"]
    isin = prefix + "0000000000"
    responses[HEALTH_PATH]["basis"]["isin"] = isin
    jobs[-1]["isin"] = jobs[-2]["isin"] = isin
    jobs[-1]["stock_reference"].update(isin=isin, mic=mic, exchange=exchange, currency=currency)
    calls = []
    report = reader.collect(fake_read(responses, calls), matrix=True)
    brief = reader.brief_report(report)
    assert report["stock_reference_count"] == 1
    assert report["sparcero_reference_count"] == 0
    row = report["matrix"][0]
    eod = row["underlying_eod"]
    assert eod["status"] == "ERROR" and eod["daily_price"] is None
    assert eod["basis"]["venue_mic"] == "MUND" and eod["basis"]["currency"] == "EUR"
    assert eod["refresh_jobs"][-1]["stock_reference"]["retrieved_at"] == RECEIVED
    assert "EODHD_SEARCH_ISIN_NOT_FOUND EODHD_ID_MAPPING_NOT_FOUND" in brief
    assert "separate Aktienreferenz bei 1 von 1" in brief
    assert f"EODHD Aktienreferenz SYN {mic} {currency} 103.45 vom 2026-01-02" in brief
    assert all(value not in brief for value in (PRIMARY, POSITION, TRADE, WORKSPACE, "secret"))
    assert "secret" not in json.dumps(report)
    jobs.pop()
    before_calls = []
    before = reader.collect(fake_read(responses, before_calls), matrix=True)
    assert before_calls == calls
    assert report["matrix_summary"] == before["matrix_summary"]
    assert report["underlying_eod_by_position"] == before["underlying_eod_by_position"]
    assert row["rule_bid_suitable"] is False


@pytest.mark.parametrize(
    "change",
    [
        {"isin": "US0000000001"},
        {"mic": "XNYS", "currency": "EUR"},
        {"mic": "XETR", "exchange": "XETRA", "currency": "EUR"},
        {"exchange": "XETRA"},
        {"provider": "OTHER"},
        {"symbol": "https://secret"},
        {"price_type": "BID"},
        {"bid": "120"},
        {"ask": "125"},
        {"execution_usable": 0},
        {"close": 42},
        {"close": "-1"},
        {"close": "0"},
        {"close": "NaN"},
        {"retrieved_at": "2026-01-05T12:01:00"},
        {"retrieved_at": "2026-01-05T12:01:00+01:00"},
        {"retrieved_at": "2026-01-05!12:01:00+00:00"},
        {"retrieved_at": "9999-12-29T12:01:00Z"},
        {"trading_date": "2026-01-05"},
        {"trading_date": "2026-01-06"},
        {"trading_date": "2026-02-31"},
    ],
)
def test_malformed_stock_reference_leaves_primary_result_visible(stock_reference_responses, change):
    responses = stock_reference_responses
    responses[BASE + "/refresh/status"]["jobs"][-1]["stock_reference"].update(change)
    report = reader.collect(fake_read(responses, []), matrix=True)
    assert report["stock_reference_count"] == 0
    assert report["underlying_eod_by_position"]["ERROR"] == 1
    assert report["matrix"][0]["underlying_eod"]["refresh_jobs"][-1]["read_error"]
    assert "103.45" not in reader.brief_report(report)


@pytest.mark.parametrize(
    "change",
    [
        {"instrument_id": WARRANT},
        {"listing_id": LISTING},
        {"listing_currency": "USD"},
        {"listing_mic": None},
        {"listing_mic": "XNAS"},
        {"isin": "DE000AA00000"},
        {"held": False},
        {"status": "BLOCKED"},
        {"reason": "WRONG_REASON"},
        {"execution": {"running": True}},
        {"stock_reference": None},
        {"job": f"HELD_REFERENCE_EOD:{UNDERLYING}:{LISTING}"},
    ],
)
def test_stock_reference_requires_one_finished_scoped_job(stock_reference_responses, change):
    responses = stock_reference_responses
    responses[BASE + "/refresh/status"]["jobs"][-1].update(change)
    report = reader.collect(fake_read(responses, []), matrix=True)
    assert report["stock_reference_count"] == 0
    assert report["underlying_eod_by_position"]["ERROR"] == 1
    assert "103.45" not in reader.brief_report(report)


def test_reference_blocker_duplicate_and_recovered_primary(stock_reference_responses):
    responses = stock_reference_responses
    runtime = responses[BASE + "/refresh/status"]
    jobs = runtime["jobs"]

    def brief():
        return reader.brief_report(reader.collect(fake_read(responses, []), matrix=True))

    jobs.append(copy.deepcopy(jobs[-1]))
    assert "STOCK_REFERENCE_DUPLICATE" in brief()
    jobs.pop()
    runtime["settings"]["held_eodhd_enabled"] = False
    assert "HELD_REFERENCE_EOD" not in brief()
    runtime["settings"]["held_eodhd_enabled"] = True
    responses[HEALTH_PATH].update(reason="NO_DAILY_PRICE", status="MISSING")
    assert "HELD_REFERENCE_EOD" not in brief()
    responses[HEALTH_PATH].update(reason="NO_ACTIVE_MAPPING", status="ERROR")
    jobs[-1].pop("stock_reference")
    jobs[-1].update(status="BLOCKED", reason="EODHD_INCLUDED_QUOTA_LOW")
    jobs[-2]["id_mapping_reason"] = "https://secret"
    assert "HELD_REFERENCE_EOD BLOCKED EODHD_INCLUDED_QUOTA_LOW" in brief()
    assert "separate Aktienreferenz bei 0 von 1" in brief()
    assert "secret" not in brief()


def test_matrix_distinguishes_no_mapping_from_missing_health_endpoint(matrix_responses):
    matrix_responses[HEALTH_PATH].update(
        status="ERROR", reason="NO_ACTIVE_MAPPING", basis=None, daily_price=None
    )
    report = reader.collect(fake_read(matrix_responses, []), matrix=True)
    assert report["matrix"][0]["underlying_eod"]["reason"] == "NO_ACTIVE_MAPPING"
    assert report["underlying_eod_by_position"]["ERROR"] == 1
    del matrix_responses[HEALTH_PATH]
    report = reader.collect(fake_read(matrix_responses, []), matrix=True)
    assert report["matrix"][0]["underlying_eod"]["read_error"] == "HTTP_404"
    assert report["underlying_eod_by_position"]["UNKNOWN"] == 1


def test_held_mapping_shows_absence_running_and_outcome_with_global_auto_off(matrix_responses):
    runtime = matrix_responses[BASE + "/refresh/status"]
    runtime["settings"] = {"auto_configure": False, "held_eodhd_enabled": True}
    matrix_responses[HEALTH_PATH].update(
        status="ERROR", reason="NO_ACTIVE_MAPPING", daily_price=None
    )

    def brief():
        return reader.brief_report(reader.collect(fake_read(matrix_responses, []), matrix=True))

    assert "Auto=False HeldEODHD=True EODHD_MAPPING ABSENT" in brief()
    runtime["jobs"].append(
        {
            "job": f"EODHD_MAPPING:{UNDERLYING}:{PRIMARY}",
            "instrument_id": UNDERLYING,
            "listing_id": PRIMARY,
            "isin": "US0000000000",
            "status": "BLOCKED",
            "reason": "EODHD_DISABLED",
            "execution": {"running": True},
        }
    )
    assert "EODHD_MAPPING RUNNING" in brief() and "EODHD_DISABLED" not in brief()
    assert "davon 0 vor erster Suche und 1 in Prüfung" in brief()
    assert "Zuordnung blockiert" not in brief()
    runtime["jobs"][-1]["execution"]["running"] = False
    assert "EODHD_MAPPING BLOCKED EODHD_DISABLED" in brief()
    runtime["jobs"][-1]["reason"] = "EODHD_QUOTA_EXTRA_INVALID"
    assert "Zuordnung blockiert · 1 · EODHD_QUOTA_EXTRA_INVALID" in brief()


def test_discovery_states_are_position_specific_and_separate_from_lane(matrix_responses):
    runtime = matrix_responses[BASE + "/refresh/status"]
    runtime["lanes"] = {
        "WARRANT_DISCOVERY": {
            "running": True,
            "pending_jobs": 15,
            "due_jobs": 14,
            "current_job": GETTEX_JOB,
        }
    }
    product = matrix_responses[BASE + "/warrants/quote-coverage"]["items"][0]
    product["discovery_reasons"] = ["AWAITING_FIRST_REFRESH", "GETTEX_ROUTE_SETUP_PENDING"]
    jobs = runtime["jobs"]
    jobs[0].update(status="PENDING", reason="AWAITING_FIRST_REFRESH")
    jobs.append(dict(jobs[0], job=f"VONTOBEL_MAPPING:{WARRANT}"))
    jobs[0]["execution"] = {"running": True, "elapsed_seconds": 18.5}
    report = reader.collect(fake_read(matrix_responses, []), matrix=True)
    brief = reader.brief_report(report)
    assert "WARRANT_DISCOVERY RUNNING" in brief and "fällig=14" in brief
    assert "GETTEX_MAPPING RUNNING 18.5s" in brief and "VONTOBEL_MAPPING PENDING" in brief
    assert WARRANT not in brief
    jobs.pop(0)
    report = reader.collect(fake_read(matrix_responses, []), matrix=True)
    assert "GETTEX_MAPPING ABSENT" in reader.brief_report(report)
    jobs[0]["isin"] = "DE000BB00000"
    report = reader.collect(fake_read(matrix_responses, []), matrix=True)
    assert report["matrix"][0]["mapping_jobs"]["VONTOBEL_MAPPING"]["state"] == "UNKNOWN"


@pytest.fixture
def reference_responses(matrix_responses):
    position = matrix_responses[BASE + "/positions/quote-coverage"]["items"][0]
    position.update(monitoring_usable=False, selected_provider=None, source_verified=False)
    matrix_responses[SPARCERO_PATH] = {
        "configured": True,
        "price_scope": "POST_TRADE_REFERENCE_ONLY",
        "attribution": "Data by Sparcero",
    }
    matrix_responses[VALUATION_PATH] = {
        "trade_id": TRADE,
        "position_id": POSITION,
        "position_basis": {
            "position": {"id": POSITION, "trade_id": TRADE, "product_id": WARRANT},
            "currency_status": "KNOWN",
            "cost_basis_currency": "EUR",
        },
        "selected_source": "SPARCERO",
        "status": "INDICATIVE",
        "source_mode": "POST_TRADE_REFERENCE_ONLY",
        "reason": "SPARCERO_POST_TRADE_REFERENCE_ONLY",
        "isin": position["isin"],
        "provider_identity": position["isin"],
        "provider_exchange_code": "XSTU",
        "quote_venue_mic": "XSTU",
        "currency": "EUR",
        "reference_price_type": "LAST_TRADE",
        "reference_price": "1.21",
        "quote_observed_at": OBSERVED,
        "quote_retrieved_at": RECEIVED,
        "quote_assessed_at": EVALUATED,
        "quote_age_seconds": 120,
        "quote_time_basis": "ORIGINAL_TRADE_TIME",
        "analysis_usable": True,
        "execution_usable": False,
        "monitoring_usable": False,
        "valuation_usable": False,
    }
    return matrix_responses


@pytest.mark.parametrize("kind", ["LAST_TRADE", "PREVIOUS_CLOSE"])
def test_sparcero_display_is_separate_from_bid_and_binding(reference_responses, kind):
    reference_responses[VALUATION_PATH]["reference_price_type"] = kind
    calls = []

    class Opener:
        def open(self, request, timeout):
            path = request.full_url.removeprefix("http://localhost:8000/api/v1")
            assert request.get_method() == "GET"
            header = request.get_header("X-display-reference")
            assert header == ("true" if path == VALUATION_PATH else None)
            calls.append(path)
            return io.BytesIO(json.dumps(reference_responses[path]).encode())

    transport = reader.BackendReader("http://localhost:8000/api/v1")
    transport.opener = Opener()
    report = reader.collect(transport, matrix=True)
    assert calls.count(SPARCERO_PATH) == calls.count(VALUATION_PATH) == 1
    assert report["sparcero_reference_count"] == 1
    row = report["matrix"][0]
    assert row["bid"] is None and row["selected_provider"] is None
    assert row["valuation_evidence"] is False
    assert row["rule_bid_suitable"] is False
    assert report["matrix_summary"]["valuation_evidence_available"] == 0
    assert report["matrix_summary"]["bound_source_verified"] == 0
    brief = reader.brief_report(report)
    assert "Data by Sparcero" in brief
    assert f"SPARCERO {kind} XSTU EUR 1.21 {OBSERVED} Alter=120s" in brief
    assert f"Referenzen mit Originalzeit vom {OBSERVED[:10]} UTC · 1" in brief
    assert "Preisanzeige einschließlich Referenzen · 1/1" in brief
    assert "0 mit frischem Geldkurs" in brief
    if kind == "LAST_TRADE":
        assert "1 letzter Handel, 0 früherer Schlusskurs" in brief
    else:
        assert "0 letzter Handel, 1 früherer Schlusskurs" in brief


@pytest.mark.parametrize(
    "change",
    [
        {"isin": "DE000BB00000"},
        {"position_id": LISTING},
        {"trade_id": LISTING},
        {"currency": "USD"},
        {"quote_venue_mic": "XFRA"},
        {"quote_observed_at": EVALUATED},
        {"quote_age_seconds": 0},
        {"quote_time_basis": "RETRIEVAL"},
        {"bid": "1.21"},
        {"reference_price_type": "BID"},
        {"reference_price": "NaN"},
        {"monitoring_usable": True},
        {"selected_source": "OTHER"},
    ],
)
def test_sparcero_conflict_preserves_independent_eod_and_rule(reference_responses, change):
    reference_responses[VALUATION_PATH].update(change)
    report = reader.collect(fake_read(reference_responses, []), matrix=True)
    assert report["sparcero_reference_count"] == 0
    assert report["underlying_eod_by_position"]["STALE"] == 1
    assert report["matrix"][0]["rule_bid_suitable"] is False
    assert "1.21" not in reader.brief_report(report)
    assert "Preisanzeige einschließlich Referenzen · 0/1" in reader.brief_report(report)


def test_sparcero_only_reads_when_needed_and_configured(reference_responses):
    position = reference_responses[BASE + "/positions/quote-coverage"]["items"][0]
    position["monitoring_usable"] = True
    calls = []
    read = fake_read(reference_responses, calls)
    reader.collect(read, matrix=True)
    assert SPARCERO_PATH not in calls
    position["monitoring_usable"] = False
    reference_responses[SPARCERO_PATH]["configured"] = False
    reader.collect(read, matrix=True)
    assert calls.count(SPARCERO_PATH) == 1 and VALUATION_PATH not in calls
    del reference_responses[SPARCERO_PATH]
    report = reader.collect(read, matrix=True)
    assert report["sparcero"]["read_error"] == "HTTP_404"
    assert report["sparcero_reference_count"] == 0 and VALUATION_PATH not in calls


def test_sparcero_missing_endpoint_and_changed_product_are_optional(reference_responses):
    read = fake_read(reference_responses, [])
    reference_responses[VALUATION_PATH]["position_basis"]["position"]["product_id"] = LISTING
    report = reader.collect(read, matrix=True)
    assert "REFERENCE_IDENTITY_MISMATCH" in reader.brief_report(report)
    assert report["sparcero_reference_count"] == 0
    del reference_responses[VALUATION_PATH]
    report = reader.collect(read, matrix=True)
    assert "SPARCERO HTTP_404" in reader.brief_report(report)
    assert report["sparcero_reference_count"] == 0
    assert report["matrix"][0]["underlying_eod"]["daily_price"]["close"] == "142.90"


def test_matrix_keeps_weekend_valuation_separate_from_rule_and_other_routes(responses):
    position = responses[BASE + "/positions/quote-coverage"]["items"][0]
    position.update(
        bid="1.20",
        ask="1.23",
        observed_at=OBSERVED,
        retrieved_at=RECEIVED,
        source_health="LAST_AVAILABLE",
        source_verified=True,
    )
    routes = responses[BASE + "/warrants/quote-coverage"]["items"][0]["routes"]
    routes.append(dict(routes[0], provider="FRANKFURT_QUOTES"))
    responses[PURPOSE_PATH + "?purpose=INDICATIVE_RULE"] = {
        **responses[PURPOSE_PATH],
        "purpose": "INDICATIVE_RULE",
        "status": "UNSUITABLE",
        "stored_bid_suitable": False,
        "reason": "WARRANT_QUOTE_STALE",
    }
    report = reader.collect(fake_read(responses, []), matrix=True)
    assert report["open_positions"] == 1
    row = report["matrix"][0]
    assert row["valuation_evidence"] and row["rule_bid_suitable"] is False
    assert row["observed_at"] == OBSERVED and row["bid"] == "1.20" and row["ask"] == "1.23"
    assert row["usage_rights"] == "NOT_ASSESSED"
    assert row["retrieved_at"] == RECEIVED
    assert [r["provider"] for r in row["alternative_candidates"]] == ["FRANKFURT_QUOTES"]
    alternative = row["alternative_candidates"][0]
    assert alternative["bid"] == "1.20"
    assert alternative["observed_at"] == OBSERVED
    assert alternative["retrieved_at"] == RECEIVED
    assert report["matrix_summary"] == {
        "assessment_scope": reader.COVERAGE_SCOPE,
        "open_positions": 1,
        "bound_source_verified": 1,
        "valuation_evidence_available": 1,
        "rule_bid_suitable": 0,
        "rule_assessment_unknown": 0,
        "live_product_routes_verified": None,
        "usage_rights": "NOT_ASSESSED",
    }
    del responses[PURPOSE_PATH + "?purpose=INDICATIVE_RULE"]
    missing = reader.collect(fake_read(responses, []), matrix=True)
    assert missing["matrix"][0]["rule_bid_suitable"] is None
    assert missing["matrix_summary"]["rule_assessment_unknown"] == 1
    assert missing["matrix_summary"]["live_product_routes_verified"] is None


def test_matrix_vetoes_retained_or_changed_bid_despite_positive_separate_read(responses):
    position = responses[BASE + "/positions/quote-coverage"]["items"][0]
    position.update(
        bid="1.200",
        observed_at=OBSERVED,
        retrieved_at=RECEIVED,
        source_health="RETAINED_AFTER_REFRESH_ERROR",
        source_verified=True,
        refresh_error="WARRANT_NO_QUOTE_RETURNED",
    )
    responses[PURPOSE_PATH + "?purpose=INDICATIVE_RULE"] = {
        **responses[PURPOSE_PATH],
        "purpose": "INDICATIVE_RULE",
        "currency": "EUR",
    }
    report = reader.collect(fake_read(responses, []), matrix=True)
    row = report["matrix"][0]
    assert row["valuation_evidence"] and row["rule_bid_suitable"] is False
    assert row["rule_bid_conflict"] == "WARRANT_QUOTE_REFRESH_FAILED"
    assert report["matrix_summary"]["rule_bid_suitable"] == 0
    position.update(source_health="FRESH_QUOTE", refresh_error=None)
    for status in (None, "UNKNOWN", "HALTED", "CLOSED", "SUSPENDED", "EXPIRED"):
        position["trading_status"] = status
        report = reader.collect(fake_read(responses, []), matrix=True)
        assert report["matrix_summary"]["rule_bid_suitable"] == 0
        assert report["matrix"][0]["valuation_evidence"]
        assert report["matrix"][0]["rule_bid_conflict"] == (
            f"WARRANT_TRADING_{status}"
            if status and status != "UNKNOWN"
            else "WARRANT_TRADING_STATUS_UNCONFIRMED"
        )
    position["trading_status"] = "OPEN"
    report = reader.collect(fake_read(responses, []), matrix=True)
    assert report["matrix_summary"]["rule_bid_suitable"] == 1
    position["bid"] = "1.21"
    report = reader.collect(fake_read(responses, []), matrix=True)
    assert report["matrix"][0]["rule_bid_conflict"] == "RULE_QUOTE_SNAPSHOT_MISMATCH"
    assert report["matrix_summary"]["rule_assessment_unknown"] == 1


def test_matrix_keeps_rule_prerequisites_separate_from_quote_supply(responses):
    responses[PURPOSE_PATH + "?purpose=INDICATIVE_RULE"] = {
        **responses[PURPOSE_PATH],
        "purpose": "INDICATIVE_RULE",
        "status": "BLOCKED",
        "stored_bid_suitable": False,
        "reason": "RULE_PRICE_BASIS_UNCONFIRMED",
        "prerequisite_reasons": ["RULE_PRICE_BASIS_UNCONFIRMED"],
    }
    report = reader.collect(fake_read(responses, []), matrix=True)
    row = report["matrix"][0]
    assert row["valuation_evidence"] is True
    assert row["rule_prerequisite_reasons"] == ["RULE_PRICE_BASIS_UNCONFIRMED"]
    assert row["rule_price_check"]["reason"] == "RULE_PRICE_BASIS_UNCONFIRMED"
    assert row["rule_price_check"]["purpose"] == "INDICATIVE_RULE"
    assert row["selected_provider"] == "GETTEX_DELAYED"
    assert report["items"][0]["confirmed_route_present"] is True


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
        DEADLINE_PATH,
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
    assert len(calls) == 7


def test_older_backend_reports_unknown_without_active_fallback(responses):
    del responses[PURPOSE_PATH]
    calls = []
    result = reader.collect(fake_read(responses, calls))["items"][0]["purpose_assessment"]
    assert result["stored_bid_suitable"] is None
    assert result["read_error"] == "PURPOSE_ENDPOINT_UNAVAILABLE"
    assert len(calls) == 7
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
    assert calls[-3] == PURPOSE_PATH + "?purpose=ORIGINAL_BID"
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
        deadline_path = (
            f"/position-monitoring/trades/{position['trade_id']}/product-deadline-review"
            f"?position_id={position['position_id']}"
        )
        responses[deadline_path] = {
            **copy.deepcopy(responses[DEADLINE_PATH]),
            **{key: position[key] for key in ("trade_id", "position_id")},
        }
        responses[deadline_path]["latest_assessment"]["product_evidence"]["warrant_id"] = position[
            "warrant_id"
        ]
    positions["summary"]["open_positions"] = 5
    calls = []
    report = reader.collect(fake_read(responses, calls))
    assert len(report["items"]) == 5
    assert len(calls) == 19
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
    assert len(calls) == 7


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
        last_rule_checks=[],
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
        (
            DEADLINE_PATH,
            "product_deadline_review",
            "DEADLINE_REVIEW_ENDPOINT_OR_POSITION_UNAVAILABLE",
        ),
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
    assert len(calls) == 7
    assert calls.count(path) == 1
    assert set(calls) == {
        BASE + "/refresh/status",
        BASE + "/positions/quote-coverage",
        BASE + "/warrants/quote-coverage",
        MONITORING_PATH,
        PURPOSE_PATH,
        REVIEW_PATH,
        DEADLINE_PATH,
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


def test_concrete_gettex_failure_preserves_scheduler_and_provider_evidence(responses):
    report = reader.collect(fake_read(responses, []))
    item = report["items"][0]
    jobs = item["refresh_jobs"]
    assert jobs["read_status"] == "READ_ONLY"
    assert jobs["assessment_scope"] == "PROCESS_LOCAL_REFRESH_JOBS_NOT_CURRENT_QUOTE_QUALIFICATION"
    assert jobs["gettex_mapping_job_present"] is True
    job = jobs["items"][0]
    assert job["job"] == GETTEX_JOB
    assert job["reason"] == "MarketDataUnavailableError"
    assert job["next_run_at"] == "2026-01-05T13:01:00+00:00"
    check = job["diagnostics"]["checks"][0]
    assert check["reason"] == "GETTEX_DELAYED_RECENT_FILE_NOT_AVAILABLE"
    assert check["last_failure_reason"] == check["reason"]
    assert check["consecutive_failures"] == 2
    assert check["last_failure_at"] == RECEIVED
    assert check["provider_reachable"] is None
    # A scheduler error is neither a missing confirmed route nor a current BID verdict.
    assert item["confirmed_route_present"] is True
    assert item["purpose_assessment"]["stored_bid_suitable"] is True


def test_retained_source_and_waiting_do_not_reset_diagnostics_or_qualify_bid(responses):
    job = responses[BASE + "/refresh/status"]["jobs"][0]
    job.update(job=f"WARRANT_QUOTES:{WARRANT}", status="AVAILABLE", reason=None)
    check = job["diagnostics"]["checks"][0]
    check.update(
        kind="SOURCE",
        source="GETTEX_DELAYED",
        listing_id=LISTING,
        status="DEFERRED",
        reason="GETTEX_DELAYED_REQUEST_THROTTLED",
        waiting=True,
        retained_quote=True,
        observed_in_latest_run=False,
        quote_observed_at=OBSERVED,
        quote_retrieved_at=RECEIVED,
    )
    responses[PURPOSE_PATH].update(
        status="UNSUITABLE", reason="WARRANT_BID_TOO_OLD", stored_bid_suitable=False
    )
    item = reader.collect(fake_read(responses, []))["items"][0]
    jobs = item["refresh_jobs"]
    assert jobs["gettex_mapping_job_present"] is False
    saved = jobs["items"][0]["diagnostics"]["checks"][0]
    assert saved["waiting"] is True
    assert saved["qualified_success"] is False
    assert saved["consecutive_failures"] == 2
    assert saved["last_failure_reason"] == "GETTEX_DELAYED_RECENT_FILE_NOT_AVAILABLE"
    assert saved["retained_quote"] is True
    assert saved["observed_in_latest_run"] is False
    assert saved["quote_observed_at"] == OBSERVED
    assert saved["quote_retrieved_at"] == RECEIVED
    assert item["purpose_assessment"]["stored_bid_suitable"] is False


def test_no_matching_process_job_is_not_a_nonlisting_or_missing_route_claim(responses):
    job = responses[BASE + "/refresh/status"]["jobs"][0]
    job.update(
        instrument_id=LISTING, job=f"GETTEX_MAPPING:{LISTING}:DE000BB00000", isin="DE000BB00000"
    )
    item = reader.collect(fake_read(responses, []))["items"][0]
    assert item["refresh_jobs"]["read_status"] == "READ_ONLY"
    assert item["refresh_jobs"]["items"] == []
    assert item["refresh_jobs"]["gettex_mapping_job_present"] is False
    assert item["confirmed_route_present"] is True


@pytest.mark.parametrize(
    "conflict", ["product", "isin", "key", "duplicate", "scope", "kind", "missing"]
)
def test_bad_refresh_diagnostic_only_invalidates_that_read_path(
    responses, monkeypatch, capsys, conflict
):
    jobs = responses[BASE + "/refresh/status"]["jobs"]
    if conflict == "product":
        jobs[0]["instrument_id"] = LISTING
    elif conflict == "isin":
        jobs[0]["isin"] = "DE000BB00000"
    elif conflict == "key":
        jobs[0]["job"] = f"GETTEX_MAPPING:{WARRANT}:DE000BB00000"
    elif conflict == "duplicate":
        jobs.append(copy.deepcopy(jobs[0]))
    elif conflict == "scope":
        jobs[0]["diagnostics"]["scope"] = "CURRENT_VERIFIED_QUOTE"
    elif conflict == "kind":
        jobs[0]["diagnostics"]["checks"][0]["kind"] = []
    else:
        del responses[BASE + "/refresh/status"]["jobs"]
    monkeypatch.setattr(reader, "BackendReader", lambda base: fake_read(responses, []))
    assert reader.main([]) == 2
    item = json.loads(capsys.readouterr().out)["items"][0]
    assert item["refresh_jobs"]["read_status"] == "UNKNOWN"
    assert item["refresh_jobs"]["read_error"]
    assert item["purpose_assessment"]["stored_bid_suitable"] is True
    assert item["indicative_review"]["read_status"] == "READ_ONLY"
    assert item["product_deadline_review"]["read_status"] == "READ_ONLY"


def test_last_rule_checks_are_filtered_by_identity_and_keep_last_completed_cycle_scope(responses):
    runtime = responses[MONITORING_PATH]
    runtime["last_rule_checks"].append(
        {
            **runtime["last_rule_checks"][0],
            "trade_id": WARRANT,
            "position_id": LISTING,
        }
    )
    runtime.update(cycle_running=True, last_cycle_started_at="2026-01-05T12:17:00+00:00")
    report = reader.collect(fake_read(responses, []))
    saved = report["monitoring_runtime"]
    assert saved["scope"] == "PROCESS_LOCAL_ALL_WORKSPACES"
    assert saved["last_rule_checks_scope"] == "LAST_COMPLETED_CYCLE_NOT_CURRENT_POSITION_COVERAGE"
    assert saved["last_rule_checks_excluded_count"] == 1
    assert saved["last_cycle_completed_at"] == EVALUATED
    assert saved["cycle_running"] is True
    assert len(saved["last_rule_checks"]) == 1
    assert saved["last_rule_checks"][0]["position_id"] == POSITION
    assert saved["last_rule_checks"][0]["reason"] == "RULE_PRICE_BASIS_UNCONFIRMED"
    assert saved["last_rule_checks_read_error"] is None
    assert report["items"][0]["purpose_assessment"]["stored_bid_suitable"] is True


@pytest.mark.parametrize("conflict", ["trade", "isin", "missing", "malformed", "cycle"])
def test_inconsistent_last_rule_checks_leave_other_monitoring_evidence_available(
    responses, monkeypatch, capsys, conflict
):
    runtime = responses[MONITORING_PATH]
    if conflict == "trade":
        runtime["last_rule_checks"][0]["trade_id"] = WARRANT
    elif conflict == "isin":
        runtime["last_rule_checks"][0]["isin"] = "DE000BB00000"
    elif conflict == "missing":
        del runtime["last_rule_checks"]
    elif conflict == "malformed":
        runtime["last_rule_checks"][0]["status"] = {"invalid": "value"}
    else:
        runtime["last_cycle_completed_at"] = None
    monkeypatch.setattr(reader, "BackendReader", lambda base: fake_read(responses, []))
    assert reader.main([]) == 2
    report = json.loads(capsys.readouterr().out)
    saved = report["monitoring_runtime"]
    assert saved["read_status"] == "READ_ONLY"
    assert saved["last_rule_checks"] is None
    assert saved["last_rule_checks_read_status"] == "UNKNOWN"
    assert saved["last_rule_checks_read_error"]
    assert saved["last_result"]["review_data_problems"] == 0
    assert report["items"][0]["product_deadline_review"]["read_status"] == "READ_ONLY"


def test_deadline_review_preserves_different_contract_dates_and_actual_missing_choice(responses):
    item = reader.collect(fake_read(responses, []))["items"][0]
    deadline = item["product_deadline_review"]
    assert deadline["read_status"] == "READ_ONLY"
    assert deadline["scope"] == "DOCUMENTED_PRODUCT_DEADLINE_REVIEW_V1"
    assert (
        deadline["assessment_scope"] == "STORED_PRODUCT_DEADLINE_REVIEW_NOT_CURRENT_QUALIFICATION"
    )
    assert deadline["qualified_b05"] is False
    assert deadline["product_cutoff_status"] == "UNVERIFIED"
    saved = deadline["latest_assessment"]
    assert saved["reasons"] == ["PRODUCT_EXIT_LISTING_MISSING"]
    assert saved["evaluated_at"] == EVALUATED
    assert saved["recorded_at"] == "2026-01-05T12:02:01+00:00"
    evidence = saved["product_evidence"]
    assert evidence["product_end_on"] == evidence["maturity_on"] == "2026-12-18"
    assert evidence["payment_on"] == "2026-12-28"
    assert evidence["payment_qualifier"] == "EXPECTED_LATEST"
    assert evidence["last_trading_on"] == "2026-12-17"
    assert evidence["source_reference"] == "https://issuer.example/synthetic.pdf"
    assert evidence["exit_listing_id"] is None
    assert evidence["exit_venue_mic"] is None
    assert item["confirmed_routes"][0]["mic"] == "MUND"
    assert item["purpose_assessment"]["stored_bid_suitable"] is True


def test_price_block_does_not_hide_stored_day_only_deadline_review(responses):
    responses[PURPOSE_PATH].update(
        status="BLOCKED",
        reason="PRODUCT_UNIT_EVIDENCE_MISSING",
        stored_bid_suitable=False,
        prerequisite_reasons=["PRODUCT_UNIT_EVIDENCE_MISSING"],
        attempts=[],
    )
    saved = responses[DEADLINE_PATH]["latest_assessment"]
    saved.update(outcome="WARNING_DAY_REACHED", reasons=[], scheduled_on="2026-11-18")
    saved["calculation"] = {
        "scope": "DAY_ONLY_CALENDAR_REVIEW",
        "rule_status": "B05_PARTIAL_B20_UNVERIFIED",
        "calendar_precision": "DAY_ONLY",
        "calendar_fingerprint": "a" * 64,
        "warning_session_date": "2026-11-18",
        "exit_session_date": "2026-11-19",
        "warning_at": None,
        "calendar_session_closes_at": None,
    }
    item = reader.collect(fake_read(responses, []))["items"][0]
    assert item["purpose_assessment"]["attempts"] == []
    assert item["purpose_assessment"]["status"] == "BLOCKED"
    deadline = item["product_deadline_review"]["latest_assessment"]
    assert deadline["outcome"] == "WARNING_DAY_REACHED"
    assert deadline["scheduled_on"] == "2026-11-18"
    assert deadline["scheduled_at"] is None
    assert deadline["calculation"]["calendar_fingerprint"] == "a" * 64
    assert deadline["calculation"]["warning_at"] is None
    assert deadline["calculation"]["calendar_session_closes_at"] is None
    assert deadline["qualified_b05"] is False


@pytest.mark.parametrize("key", ["trade_id", "position_id", "workspace_id", "warrant_id"])
def test_deadline_review_requires_existing_position_and_product_owner_identity(responses, key):
    target = responses[DEADLINE_PATH]
    if key in {"workspace_id", "warrant_id"}:
        target = target["latest_assessment"]["product_evidence"]
    target[key] = LISTING
    item = reader.collect(fake_read(responses, []))["items"][0]
    assert item["product_deadline_review"]["read_status"] == "UNKNOWN"
    assert item["product_deadline_review"]["latest_assessment"] is None
    assert item["product_deadline_review"]["read_error"] in {
        "DEADLINE_REVIEW_IDENTITY_MISMATCH",
        "DEADLINE_REVIEW_EVIDENCE_IDENTITY_MISMATCH",
    }
    assert item["purpose_assessment"]["read_error"] is None


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("read_status", "REFRESHED"),
        ("scope", []),
        ("qualified_b05", True),
        ("product_cutoff_status", "VERIFIED"),
        ("full_baseline_activated", True),
        ("runner_enabled", "true"),
        ("assessment_count", -1),
    ],
)
def test_deadline_review_rejects_changed_passive_scope_and_false_qualification(
    responses, key, value
):
    responses[DEADLINE_PATH][key] = value
    item = reader.collect(fake_read(responses, []))["items"][0]
    assert item["product_deadline_review"]["read_status"] == "UNKNOWN"
    assert item["product_deadline_review"]["read_error"]
    assert item["indicative_review"]["read_status"] == "READ_ONLY"


def test_no_saved_deadline_assessment_is_a_complete_read_without_inferred_schedule(responses):
    responses[DEADLINE_PATH].update(
        activation_status="NOT_ACTIVATED",
        runner_enabled=False,
        latest_assessment=None,
        assessment_count=0,
        episode_count=0,
        active_episodes=[],
    )
    result = reader.collect(fake_read(responses, []))["items"][0]["product_deadline_review"]
    assert result["read_status"] == "READ_ONLY"
    assert result["read_error"] is None
    assert result["latest_assessment"] is None
    assert result["runner_enabled"] is False
    assert result["qualified_b05"] is False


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
