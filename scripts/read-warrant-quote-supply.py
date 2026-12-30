#!/usr/bin/env python3
"""Read stored warrant supply and monitoring evidence; never request a refresh.

Only the Python standard library is needed. The report goes to stdout; no private
inventory, credentials or application state is written. HTTP redirects are not
followed, so a diagnostic endpoint cannot redirect this helper to a provider.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter
from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from typing import cast
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID

PURPOSES = (
    "INDICATIVE_DISPLAY",
    "INDICATIVE_RULE",
    "INDICATIVE_ENTRY_V1",
    "INDICATIVE_ENTRY_V2",
    "ORIGINAL_BID",
)
COVERAGE_SCOPE = "STORED_OBSERVATIONS_NOT_LIVE_VALUATION"
ACQUISITION_STATUSES = {
    "USABLE",
    "NO_CONFIRMED_ROUTE",
    "RUNNING",
    "UNSUITABLE",
    "PROVIDER_ERROR",
    "BLOCKED",
}
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
JsonObject = dict[str, object]
ReadJson = Callable[[str], JsonObject]
REVIEW_SCOPES = {"INDICATIVE_ENTRY_V1", "INDICATIVE_ENTRY_V2"}
LAST_CYCLE_SCOPE = "LAST_COMPLETED_CYCLE_NOT_CURRENT_POSITION_COVERAGE"
DEADLINE_SCOPE = "DOCUMENTED_PRODUCT_DEADLINE_REVIEW_V1"
REFERENCE_SCOPE = "POST_TRADE_REFERENCE_ONLY"
ATTRIBUTION = "Data by Sparcero"


class ReadError(Exception):
    """Bounded diagnostic code, without HTTP bodies or request credentials."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(
        self,
        req: Request,
        fp: object,
        code: int,
        msg: str,
        headers: object,
        newurl: str,
    ) -> None:
        return None


def api_base(value: str) -> str:
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or parsed.path.rstrip("/") not in {"", "/api/v1"}
    ):
        raise argparse.ArgumentTypeError("Backend-URL ohne Zugangsdaten oder Query erforderlich.")
    return value.rstrip("/") + ("" if parsed.path.rstrip("/") else "/api/v1")


class BackendReader:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url
        self.opener = build_opener(NoRedirect())

    def __call__(self, path: str) -> JsonObject:
        request = Request(
            self.base_url + path, headers={"Accept": "application/json"}, method="GET"
        )
        if path.endswith("/product-valuation"):
            request.add_header("X-Display-Reference", "true")
        try:
            with self.opener.open(request, timeout=30) as response:
                payload = response.read(MAX_RESPONSE_BYTES + 1)
            if len(payload) > MAX_RESPONSE_BYTES:
                raise ReadError("RESPONSE_TOO_LARGE")
            value: object = json.loads(payload)
        except HTTPError as error:
            raise ReadError(f"HTTP_{error.code}") from None
        except (URLError, TimeoutError, OSError):
            raise ReadError("BACKEND_READ_UNAVAILABLE") from None
        except (ValueError, UnicodeError):
            raise ReadError("JSON_RESPONSE_INVALID") from None
        return object_fields(value)


def object_fields(value: object) -> JsonObject:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ReadError("JSON_OBJECT_REQUIRED")
    return cast(JsonObject, value)


def identifier(value: object) -> str:
    if not isinstance(value, str):
        raise ReadError("UUID_REQUIRED")
    try:
        parsed = UUID(value)
    except ValueError:
        raise ReadError("UUID_INVALID") from None
    if parsed.int == 0:
        raise ReadError("UUID_INVALID")
    return str(parsed)


def coverage_items(report: JsonObject) -> list[JsonObject]:
    if (
        report.get("assessment_scope") != COVERAGE_SCOPE
        or report.get("execution_usable") is not False
    ):
        raise ReadError("PASSIVE_COVERAGE_CONTRACT_REQUIRED")
    values = report.get("items")
    if not isinstance(values, list):
        raise ReadError("COVERAGE_ITEMS_REQUIRED")
    return [object_fields(value) for value in values]


def fields(value: Mapping[str, object], names: tuple[str, ...]) -> JsonObject:
    return {name: value.get(name) for name in names}


def stored_rule_checks(result: JsonObject, positions: list[JsonObject]) -> JsonObject:
    """Filter process-wide historical checks by exact current inventory identities."""
    try:
        values = result.get("last_rule_checks")
        if not isinstance(values, list):
            raise ReadError("MONITORING_RULE_CHECKS_REQUIRED")
        inventory = {str(position["position_id"]): position for position in positions}
        checks = []
        for value in values:
            check = object_fields(value)
            if any(value is not None and not isinstance(value, str) for value in check.values()):
                raise ReadError("MONITORING_RULE_CHECK_INVALID")
            position_id = identifier(check.get("position_id"))
            trade_id = identifier(check.get("trade_id"))
            if not all(check.get(key) for key in ("rule_key", "status", "reason")):
                raise ReadError("MONITORING_RULE_CHECK_INVALID")
            position = inventory.get(position_id)
            if position is None:
                continue
            if trade_id != position["trade_id"] or check.get("isin") != position.get("isin"):
                raise ReadError("MONITORING_RULE_CHECK_IDENTITY_MISMATCH")
            checks.append(check)
        if values and not result.get("last_cycle_completed_at"):
            raise ReadError("MONITORING_RULE_CHECK_CYCLE_MISSING")
        return {
            "last_rule_checks": checks,
            "last_rule_checks_scope": LAST_CYCLE_SCOPE,
            "last_rule_checks_filter": "EXACT_CURRENT_OPEN_POSITION_TRADE_AND_ISIN",
            "last_rule_checks_excluded_count": len(values) - len(checks),
            "last_rule_checks_read_status": "READ_ONLY",
            "last_rule_checks_read_error": None,
        }
    except ReadError as error:
        return {
            "last_rule_checks": None,
            "last_rule_checks_read_status": "UNKNOWN",
            "last_rule_checks_read_error": str(error),
        }


def monitoring_runtime(read: ReadJson, positions: list[JsonObject]) -> JsonObject:
    """Keep the scheduler's last completed result separate from later failures."""
    try:
        result = read("/position-monitoring/runtime/status")
        if (
            any(
                type(result.get(key)) is not bool for key in ("enabled", "running", "cycle_running")
            )
            or result.get("scope") != "PROCESS_LOCAL_ALL_WORKSPACES"
            or not isinstance(result.get("review_scope"), str)
            or result.get("review_scope") not in {"DISABLED", *REVIEW_SCOPES}
            or not isinstance(result.get("hebeltrader_scope"), str)
            or result.get("hebeltrader_scope") not in {"DISABLED", "B04_B57_V1"}
        ):
            raise ReadError("MONITORING_RUNTIME_CONTRACT_INVALID")
        counters = result.get("last_result")
        if counters is not None and any(
            type(value) is not int or value < 0 for value in object_fields(counters).values()
        ):
            raise ReadError("MONITORING_RESULT_INVALID")
        return {
            **fields(
                result,
                (
                    "scope",
                    "enabled",
                    "running",
                    "cycle_running",
                    "review_scope",
                    "review_rule_version",
                    "hebeltrader_scope",
                    "interval_seconds",
                    "parallel_positions",
                    "last_cycle_started_at",
                    "last_cycle_completed_at",
                    "last_cycle_duration_seconds",
                    "next_run_at",
                    "last_error",
                    "last_error_at",
                    "last_result",
                    "review_notifications_enabled",
                    "telegram_enabled",
                    "telegram_configured",
                ),
            ),
            "last_result_scope": LAST_CYCLE_SCOPE,
            **stored_rule_checks(result, positions),
            "read_at": datetime.now(UTC).isoformat(),
            "read_status": "READ_ONLY",
            "read_error": None,
        }
    except ReadError as error:
        return {
            "read_status": "UNKNOWN",
            "read_error": (
                "MONITORING_ENDPOINT_UNAVAILABLE" if str(error) == "HTTP_404" else str(error)
            ),
        }


def refresh_jobs(runtime: JsonObject, position: JsonObject) -> JsonObject:
    """Retain concrete scheduler failures without reclassifying routes or prices."""
    scope = "PROCESS_LOCAL_REFRESH_JOBS_NOT_CURRENT_QUOTE_QUALIFICATION"
    try:
        values = runtime.get("jobs")
        if not isinstance(values, list):
            raise ReadError("REFRESH_JOBS_REQUIRED")
        warrant_id, isin = position["warrant_id"], position.get("isin")
        gettex_key = f"GETTEX_MAPPING:{warrant_id}:{isin}"
        expected = {
            gettex_key,
            *(
                f"{kind}:{warrant_id}"
                for kind in (
                    "WARRANT_QUOTES",
                    "ISSUER_QUOTES",
                    "FRANKFURT_MAPPING",
                    "VONTOBEL_MAPPING",
                )
            ),
            *(
                f"ISSUER_MAPPING:{provider}:{warrant_id}"
                for provider in ("JPMORGAN", "MORGAN_STANLEY")
            ),
        }
        jobs = []
        seen: set[str] = set()
        for value in values:
            job = object_fields(value)
            key = job.get("job")
            if not isinstance(key, str):
                raise ReadError("REFRESH_JOB_KEY_REQUIRED")
            if key not in expected and job.get("instrument_id") != warrant_id:
                continue
            if (
                key not in expected
                or identifier(job.get("instrument_id")) != warrant_id
                or job.get("isin") != isin
            ):
                raise ReadError("REFRESH_JOB_IDENTITY_MISMATCH")
            if key in seen:
                raise ReadError("DUPLICATE_REFRESH_JOB")
            seen.add(key)
            execution = object_fields(job.get("execution"))
            if not isinstance(job.get("status"), str) or type(execution.get("running")) is not bool:
                raise ReadError("REFRESH_JOB_STATE_INVALID")
            diagnostics = object_fields(job.get("diagnostics"))
            if diagnostics.get("scope") != "PROCESS_LOCAL" or not isinstance(
                diagnostics.get("checks"), list
            ):
                raise ReadError("REFRESH_DIAGNOSTICS_SCOPE_INVALID")
            checks = []
            for value in cast(list[object], diagnostics["checks"]):
                check = object_fields(value)
                if (
                    not isinstance(check.get("kind"), str)
                    or check["kind"] not in {"JOB", "SOURCE"}
                    or not isinstance(check.get("status"), str)
                    or any(
                        check.get(name) is not None and not isinstance(check[name], str)
                        for name in ("source", "category", "reason", "last_failure_reason")
                    )
                    or any(
                        type(check.get(name)) is not bool
                        for name in ("waiting", "qualified_success", "observed_in_latest_run")
                    )
                    or type(check.get("consecutive_failures")) is not int
                    or cast(int, check["consecutive_failures"]) < 0
                ):
                    raise ReadError("REFRESH_DIAGNOSTIC_INVALID")
                if check.get("listing_id") is not None:
                    identifier(check["listing_id"])
                checks.append(
                    fields(
                        check,
                        (
                            "kind",
                            "source",
                            "listing_id",
                            "status",
                            "category",
                            "reason",
                            "cause_reason",
                            "waiting",
                            "qualified_success",
                            "consecutive_failures",
                            "first_failure_at",
                            "last_failure_at",
                            "last_failure_reason",
                            "last_failure_category",
                            "last_success_at",
                            "recovered_at",
                            "last_checked_at",
                            "observed_in_latest_run",
                            "identity_key",
                            "provider_reachable",
                            "response_valid",
                            "retained_quote",
                            "quote_status",
                            "quote_usable",
                            "quote_observed_at",
                            "quote_retrieved_at",
                            "attempt_started_at",
                        ),
                    )
                )
            jobs.append(
                {
                    **fields(
                        job,
                        (
                            "job",
                            "instrument_id",
                            "isin",
                            "lane",
                            "status",
                            "reason",
                            "cause_reason",
                            "checked_at",
                            "started_at",
                            "duration_seconds",
                            "last_success_at",
                            "next_run_at",
                            "retry_after_seconds",
                        ),
                    ),
                    "execution": fields(
                        execution,
                        (
                            "running",
                            "started_at",
                            "elapsed_seconds",
                        ),
                    ),
                    "diagnostics": {"scope": "PROCESS_LOCAL", "checks": checks},
                }
            )
        return {
            "assessment_scope": scope,
            "gettex_mapping_job_present": gettex_key in seen,
            "items": jobs,
            "read_status": "READ_ONLY",
            "read_error": None,
        }
    except ReadError as error:
        return {
            "assessment_scope": scope,
            "items": None,
            "read_status": "UNKNOWN",
            "read_error": str(error),
        }


def discovery_lane(runtime: JsonObject) -> JsonObject:
    """Queue totals describe the process, never an individual warrant."""
    lanes = runtime.get("lanes")
    lane = lanes.get("WARRANT_DISCOVERY") if isinstance(lanes, dict) else None
    counts = ("pending_jobs", "due_jobs")
    if (
        not isinstance(lane, dict)
        or type(lane.get("running")) is not bool
        or any(type(lane.get(key)) is not int or lane[key] < 0 for key in counts)
    ):
        return {"state": "UNKNOWN"}
    return {
        "state": "RUNNING" if lane["running"] else "IDLE",
        **fields(lane, counts),
    }


def mapping_jobs(refresh: JsonObject) -> dict[str, JsonObject]:
    """Execution wins over a prior result, including PENDING on the first run."""
    missing = "UNKNOWN" if refresh["read_error"] else "ABSENT"
    result: dict[str, JsonObject] = {
        name: {"state": missing} for name in ("GETTEX_MAPPING", "VONTOBEL_MAPPING")
    }
    for job in cast(list[JsonObject], refresh["items"] or []):
        kind = str(job["job"]).split(":", 1)[0]
        if kind not in result and kind != "FRANKFURT_MAPPING":
            continue
        execution = object_fields(job["execution"])
        state = "RUNNING" if execution["running"] else str(job["status"])
        result[kind] = {"state": state if re.fullmatch("[A-Z_]{1,48}", state) else "UNKNOWN"}
        elapsed = execution.get("elapsed_seconds")
        if execution["running"] and type(elapsed) in (float, int) and 0 <= elapsed < float("inf"):
            result[kind]["elapsed_seconds"] = elapsed
    return result


def indicative_review(read: ReadJson, position: JsonObject) -> JsonObject:
    """Read an existing assessment; its stored outcome is no current quote verdict."""
    path = f"/position-monitoring/trades/{identifier(position['trade_id'])}/indicative-entry?"
    path += urlencode({"position_id": identifier(position["position_id"])})
    try:
        result = read(path)
        for key in ("trade_id", "position_id"):
            if identifier(result.get(key)) != identifier(position[key]):
                raise ReadError("REVIEW_IDENTITY_MISMATCH")
        if (
            result.get("read_status") != "READ_ONLY"
            or not isinstance(result.get("activation_status"), str)
            or result.get("activation_status") not in {"NOT_ACTIVATED", "SCOPE_ENABLED"}
            or not isinstance(result.get("scope"), str)
            or result.get("scope") not in REVIEW_SCOPES
            or type(result.get("runner_enabled")) is not bool
            or result.get("qualified_b04") is not False
            or result.get("full_baseline_activated") is not False
        ):
            raise ReadError("REVIEW_PASSIVE_CONTRACT_INVALID")
        latest = result.get("latest_assessment")
        assessment = None
        if latest is not None:
            saved = object_fields(latest)
            reasons = saved.get("reasons")
            if (
                not all(
                    isinstance(saved.get(key), str) and saved[key]
                    for key in ("evaluated_at", "recorded_at", "outcome", "rule_version")
                )
                or not isinstance(reasons, list)
                or any(not isinstance(value, str) for value in reasons)
            ):
                raise ReadError("REVIEW_ASSESSMENT_INVALID")
            assessment = {
                **fields(
                    saved,
                    (
                        "evaluated_at",
                        "recorded_at",
                        "outcome",
                        "reasons",
                        "rule_version",
                        "evaluation_mode",
                        "bid",
                        "currency",
                        "original_bid_at",
                        "source_quote_at",
                        "received_at",
                        "source_time_basis",
                        "source_freshness",
                    ),
                ),
                "source": fields(
                    object_fields(saved.get("source")),
                    ("provider", "listing_id", "venue_mic", "source_mode", "quote_time_basis"),
                ),
            }
        episodes = result.get("active_episodes")
        if not isinstance(episodes, list):
            raise ReadError("REVIEW_EPISODES_INVALID")
        return {
            **fields(
                result,
                (
                    "activation_status",
                    "runner_enabled",
                    "notifications_enabled",
                    "scope",
                    "definition_version",
                    "assessment_count",
                    "read_at",
                    "read_status",
                    "qualified_b04",
                    "full_baseline_activated",
                ),
            ),
            "assessment_scope": "STORED_REVIEW_NOT_CURRENT_QUOTE_QUALIFICATION",
            "latest_assessment": assessment,
            "active_episodes": [
                fields(object_fields(value), ("kind", "opened_at", "rule_version"))
                for value in episodes
            ],
            "read_error": None,
        }
    except ReadError as error:
        return {
            "read_status": "UNKNOWN",
            "latest_assessment": None,
            "read_error": (
                "REVIEW_ENDPOINT_OR_POSITION_UNAVAILABLE"
                if str(error) == "HTTP_404"
                else str(error)
            ),
        }


def product_deadline_review(read: ReadJson, position: JsonObject, workspace_id: str) -> JsonObject:
    """Keep the stored, price-independent date review and its original date roles."""
    path = (
        f"/position-monitoring/trades/{identifier(position['trade_id'])}/product-deadline-review?"
    )
    path += urlencode({"position_id": identifier(position["position_id"])})
    try:
        result = read(path)
        for key in ("trade_id", "position_id"):
            if identifier(result.get(key)) != identifier(position[key]):
                raise ReadError("DEADLINE_REVIEW_IDENTITY_MISMATCH")
        if (
            result.get("read_status") != "READ_ONLY"
            or result.get("scope") != DEADLINE_SCOPE
            or not isinstance(result.get("activation_status"), str)
            or result["activation_status"] not in {"NOT_ACTIVATED", "SCOPE_ENABLED"}
            or any(
                type(result.get(key)) is not bool
                for key in ("runner_enabled", "notifications_enabled")
            )
            or result.get("qualified_b05") is not False
            or result.get("product_cutoff_status") != "UNVERIFIED"
            or result.get("full_baseline_activated") is not False
            or not isinstance(result.get("definition_version"), str)
        ):
            raise ReadError("DEADLINE_REVIEW_PASSIVE_CONTRACT_INVALID")
        if any(
            type(result.get(key)) is not int or cast(int, result[key]) < 0
            for key in ("assessment_count", "episode_count")
        ):
            raise ReadError("DEADLINE_REVIEW_COUNTS_INVALID")
        latest = result.get("latest_assessment")
        assessment = None
        if latest is not None:
            saved = object_fields(latest)
            reasons = saved.get("reasons")
            if (
                not all(
                    isinstance(saved.get(key), str) and saved[key]
                    for key in ("evaluated_at", "recorded_at", "outcome", "owner_basis_id")
                )
                or not isinstance(reasons, list)
                or any(not isinstance(value, str) for value in reasons)
                or saved.get("qualified_b05") is not False
                or saved.get("product_cutoff_status") != "UNVERIFIED"
            ):
                raise ReadError("DEADLINE_REVIEW_ASSESSMENT_INVALID")
            evidence = saved.get("product_evidence")
            if evidence is not None:
                evidence = object_fields(evidence)
                if (
                    identifier(evidence.get("workspace_id")) != workspace_id
                    or identifier(evidence.get("warrant_id")) != position["warrant_id"]
                ):
                    raise ReadError("DEADLINE_REVIEW_EVIDENCE_IDENTITY_MISMATCH")
            calculation = saved.get("calculation")
            if calculation is not None:
                calculation = object_fields(calculation)
                rules = {
                    "DOCUMENTED_CALENDAR_CALCULATION_ONLY": "B05_NOT_ACTIVATED",
                    "DAY_ONLY_CALENDAR_REVIEW": "B05_PARTIAL_B20_UNVERIFIED",
                }
                if (
                    not isinstance(calculation.get("scope"), str)
                    or calculation["scope"] not in rules
                    or calculation.get("rule_status") != rules[cast(str, calculation["scope"])]
                ):
                    raise ReadError("DEADLINE_REVIEW_CALCULATION_SCOPE_INVALID")
            assessment = {
                **fields(
                    saved,
                    (
                        "id",
                        "previous_assessment_id",
                        "evaluated_at",
                        "recorded_at",
                        "outcome",
                        "reasons",
                        "scheduled_at",
                        "scheduled_on",
                        "owner_basis_id",
                        "qualified_b05",
                        "product_cutoff_status",
                    ),
                ),
                "product_evidence": evidence,
                "calculation": calculation,
            }
        episodes = result.get("active_episodes")
        if not isinstance(episodes, list):
            raise ReadError("DEADLINE_REVIEW_EPISODES_INVALID")
        return {
            **fields(
                result,
                (
                    "activation_status",
                    "runner_enabled",
                    "notifications_enabled",
                    "scope",
                    "definition_version",
                    "assessment_count",
                    "episode_count",
                    "read_at",
                    "read_status",
                    "qualified_b05",
                    "product_cutoff_status",
                    "full_baseline_activated",
                ),
            ),
            "assessment_scope": "STORED_PRODUCT_DEADLINE_REVIEW_NOT_CURRENT_QUALIFICATION",
            "latest_assessment": assessment,
            "active_episodes": [
                fields(object_fields(value), ("kind", "opened_at", "episode_number"))
                for value in episodes
            ],
            "read_error": None,
        }
    except ReadError as error:
        return {
            "read_status": "UNKNOWN",
            "latest_assessment": None,
            "read_error": (
                "DEADLINE_REVIEW_ENDPOINT_OR_POSITION_UNAVAILABLE"
                if str(error) == "HTTP_404"
                else str(error)
            ),
        }


def purpose_assessment(read: ReadJson, position: JsonObject, purpose: str | None) -> JsonObject:
    path = f"/position-monitoring/trades/{identifier(position['trade_id'])}/quote-acquisition"
    if purpose is not None:
        path += "?" + urlencode({"purpose": purpose})
    try:
        result = read(path)
        for key in ("trade_id", "position_id", "warrant_id"):
            if identifier(result.get(key)) != identifier(position[key]):
                raise ReadError("ACQUISITION_IDENTITY_MISMATCH")
        if (
            not isinstance(result.get("status"), str)
            or result["status"] not in ACQUISITION_STATUSES
        ):
            raise ReadError("ACQUISITION_STATUS_INVALID")
        if (
            not isinstance(result.get("purpose"), str)
            or result["purpose"] not in PURPOSES
            or (purpose is not None and result.get("purpose") != purpose)
        ):
            raise ReadError("ACQUISITION_PURPOSE_MISMATCH")
        if (
            type(result.get("stored_bid_suitable")) is not bool
            or result.get("execution_usable") is not False
            or (result["status"] == "USABLE" and result.get("from_store") is not True)
            or (
                result["stored_bid_suitable"]
                and (
                    result["status"] != "USABLE"
                    or result.get("bid") is None
                    or result.get("from_store") is not True
                )
            )
        ):
            raise ReadError("ACQUISITION_PASSIVE_CONTRACT_INVALID")
        return {
            **fields(
                result,
                (
                    "status",
                    "reason",
                    "purpose",
                    "selected_source",
                    "listing_id",
                    "bid",
                    "currency",
                    "reference_price",
                    "reference_price_type",
                    "observed_at",
                    "retrieved_at",
                    "time_basis",
                    "assessed_at",
                    "from_store",
                    "stored_bid_suitable",
                    "prerequisite_reasons",
                    "selection_status",
                    "selection_reason",
                    "attempts",
                    "next_retry_at",
                ),
            ),
            "read_error": None,
        }
    except ReadError as error:
        return {
            "purpose": purpose,
            "stored_bid_suitable": None,
            "status": "UNKNOWN",
            "reason": "PURPOSE_READ_UNAVAILABLE",
            "read_error": (
                "PURPOSE_ENDPOINT_UNAVAILABLE" if str(error) == "HTTP_404" else str(error)
            ),
        }


def stock_reference_job(key: str, candidates: list[JsonObject], basis: JsonObject) -> JsonObject:
    """Validate a display-only closing price without changing the primary listing's health."""
    try:
        if len(candidates) != 1:
            raise ReadError("STOCK_REFERENCE_DUPLICATE")
        job = candidates[0]
        isin = basis.get("isin")
        if (
            identifier(job.get("instrument_id")) != identifier(basis.get("underlying_id"))
            or identifier(job.get("listing_id")) != identifier(basis.get("listing_id"))
            or not isinstance(isin, str)
            or not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", isin)
            or job.get("isin") != isin
            or not re.fullmatch(r"[A-Z0-9]{4}", str(basis.get("venue_mic")))
            or not re.fullmatch(r"[A-Z]{3}", str(basis.get("currency")))
            or job.get("listing_mic") != basis["venue_mic"]
            or job.get("listing_currency") != basis["currency"]
            or job.get("held", True) is not True
        ):
            raise ReadError("STOCK_REFERENCE_IDENTITY_MISMATCH")
        execution = object_fields(job.get("execution", {}))
        if execution.get("running") is True:
            return {"job": key, "running": True}
        status = job.get("status")
        reason = job.get("reason")
        reference = job.get("stock_reference")
        if (
            execution.get("running", False) is not False
            or status not in ("PENDING", "BLOCKED", "MISSING", "ERROR", "DEFERRED", "AVAILABLE")
            or not isinstance(reason, str)
            or not re.fullmatch(r"[A-Z][A-Z_0-9]{0,139}", reason)
            or (status == "AVAILABLE") != (reason == "EODHD_REFERENCE_CLOSE")
            or (status == "AVAILABLE") != (reference is not None)
        ):
            raise ReadError("STOCK_REFERENCE_STATUS_CONFLICT")
        result = fields(job, ("job", "status", "reason", "checked_at", "next_run_at"))
        if status != "AVAILABLE":
            return result
        quote = object_fields(reference)
        symbol = quote.get("symbol")
        if (
            quote.get("isin") != isin
            or quote.get("provider") != "EODHD"
            or quote.get("price_type") != "EOD"
            or quote.get("execution_usable") is not False
            or quote.get("bid") is not None
            or quote.get("ask") is not None
            or not isinstance(symbol, str)
            or not re.fullmatch(r"[A-Z0-9][A-Z0-9._-]{0,63}", symbol)
            or (isin[:2], quote.get("mic"), quote.get("exchange"), quote.get("currency"))
            not in (
                ("US", "XNAS", "US", "USD"),
                ("US", "XNYS", "US", "USD"),
                ("DE", "XETR", "XETRA", "EUR"),
                ("CH", "XSWX", "SW", "CHF"),
            )
        ):
            raise ReadError("STOCK_REFERENCE_SCOPE_INVALID")
        close = quote.get("close")
        day = date.fromisoformat(str(quote.get("trading_date")))
        raw_time = str(quote.get("retrieved_at"))
        retrieved = datetime.fromisoformat(raw_time)
        if (
            not isinstance(close, str)
            or not re.fullmatch(r"[0-9]{1,14}(?:\.[0-9]{1,10})?", close)
            or Decimal(close) <= 0
            or day.isoformat() != quote.get("trading_date")
            or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                r"(?:\.[0-9]{1,6})?(?:Z|\+00:00)",
                raw_time,
            )
            or retrieved.utcoffset() != UTC.utcoffset(None)
            or retrieved > datetime.now(UTC)
            or day >= retrieved.date()
        ):
            raise ReadError("STOCK_REFERENCE_PRICE_OR_TIME_INVALID")
        result["stock_reference"] = fields(
            quote,
            (
                "isin",
                "provider",
                "mic",
                "exchange",
                "symbol",
                "currency",
                "price_type",
                "close",
                "trading_date",
                "retrieved_at",
                "execution_usable",
            ),
        )
        return result
    except (ReadError, ValueError, InvalidOperation, OverflowError) as error:
        reason = str(error) if isinstance(error, ReadError) else "STOCK_REFERENCE_INVALID"
        return {"job": key, "status": "UNKNOWN", "reason": reason, "read_error": reason}


def underlying_jobs(
    runtime: JsonObject, basis: JsonObject, *, include_reference: bool = False
) -> list[JsonObject]:
    """Keep process-local job outcomes separate from the saved daily price."""
    instrument = identifier(basis.get("underlying_id"))
    listing = identifier(basis.get("listing_id"))
    keys = {f"{kind}:{instrument}:{listing}" for kind in ("EODHD_MAPPING", "UNDERLYING_EOD")}
    reference_key = f"HELD_REFERENCE_EOD:{instrument}:{listing}"
    references = []
    jobs = []
    seen: set[str] = set()
    values = runtime.get("jobs")
    if not isinstance(values, list):
        raise ReadError("REFRESH_JOBS_REQUIRED")
    for value in values:
        job = object_fields(value)
        key = job.get("job")
        if include_reference and key == reference_key:
            references.append(job)
            continue
        if not isinstance(key, str) or key not in keys:
            continue
        if (
            key in seen
            or identifier(job.get("instrument_id")) != instrument
            or identifier(job.get("listing_id")) != listing
            or job.get("isin") != basis.get("isin")
            or job.get("listing_mic") not in (None, basis.get("venue_mic"))
            or job.get("listing_currency") not in (None, basis.get("currency"))
        ):
            raise ReadError("UNDERLYING_JOB_IDENTITY_MISMATCH")
        seen.add(key)
        result = fields(
            job,
            (
                "job",
                "status",
                "reason",
                "checked_at",
                "last_success_at",
                "next_run_at",
                "matching_isin_count",
                "candidate_currencies",
                "search_reason",
                "provider_exchange_code",
            ),
        )
        mapping_reason = job.get("id_mapping_reason")
        if (
            key.startswith("EODHD_MAPPING:")
            and isinstance(mapping_reason, str)
            and re.fullmatch(r"[A-Z][A-Z_0-9]{0,139}", mapping_reason)
        ):
            result["id_mapping_reason"] = mapping_reason
        execution = job.get("execution")
        if isinstance(execution, dict) and execution.get("running") is True:
            result["running"] = True
        jobs.append(result)
    if references:
        jobs.append(stock_reference_job(reference_key, references, basis))
    return jobs


def underlying_eod(read: ReadJson, runtime: JsonObject, position: JsonObject) -> JsonObject:
    """Read the backend's saved EODHD health, independently of warrant and rule readiness."""
    try:
        trade = identifier(position["trade_id"])
        health = read(f"/position-monitoring/trades/{trade}/health")
        if (
            identifier(health.get("trade_id")) != trade
            or identifier(health.get("position_id")) != position["position_id"]
        ):
            raise ReadError("UNDERLYING_POSITION_MISMATCH")
        status = health.get("status")
        if status not in ("OK", "STALE", "MISSING", "ERROR") or not isinstance(
            health.get("reason"), str
        ):
            raise ReadError("UNDERLYING_STATUS_INVALID")
        result = fields(health, ("status", "reason", "symbol"))
        result.update(read_error=None, basis=None, daily_price=None, refresh_jobs=[])
        settings = runtime.get("settings")
        if isinstance(settings, dict):
            for setting in ("auto_configure", "held_eodhd_enabled"):
                if type(settings.get(setting)) is bool:
                    result[setting] = settings[setting]
        basis = object_fields(health["basis"]) if health.get("basis") is not None else None
        if basis is not None:
            if basis.get("isin") and basis["isin"] == position.get("isin"):
                raise ReadError("UNDERLYING_IS_PRODUCT")
            result["basis"] = fields(
                basis, ("underlying_id", "name", "isin", "listing_id", "venue_mic", "currency")
            )
            result["refresh_jobs"] = underlying_jobs(
                runtime,
                basis,
                include_reference=(
                    status == "ERROR"
                    and health["reason"] == "NO_ACTIVE_MAPPING"
                    and result.get("held_eodhd_enabled") is not False
                ),
            )
        if status in ("MISSING", "ERROR"):
            if health.get("daily_price") is not None:
                raise ReadError("UNDERLYING_STATUS_CONFLICT")
            return result
        price = object_fields(health.get("daily_price"))
        age = health.get("age_days")
        if (
            basis is None
            or price.get("provider") != "EODHD"
            or not price.get("provider_symbol")
            or price.get("listing_id") != basis["listing_id"]
            or not basis.get("currency")
            or price.get("currency") != basis["currency"]
            or price.get("trading_date") != health.get("trading_date")
            or type(age) is not int
            or age < 0
        ):
            raise ReadError("UNDERLYING_EOD_IDENTITY_MISMATCH")
        close = Decimal(str(price.get("close")))
        day = date.fromisoformat(str(price.get("trading_date")))
        received = datetime.fromisoformat(str(price.get("retrieved_at")))
        if not close.is_finite() or close <= 0 or received.utcoffset() is None:
            raise ReadError("UNDERLYING_EOD_INVALID")
        if day > received.astimezone(UTC).date():
            raise ReadError("UNDERLYING_EOD_TIME_INVALID")
        if price.get("source_updated_at") is not None:
            source = datetime.fromisoformat(str(price["source_updated_at"]))
            if source.utcoffset() is None or source > received:
                raise ReadError("UNDERLYING_EOD_TIME_INVALID")
        result["age_days"] = age
        # market_data_observed_at can fall back to retrieval time. Never use it
        # to supply a missing original timestamp or compare EOD to a product BID.
        result["daily_price"] = fields(
            price,
            (
                "provider",
                "provider_symbol",
                "trading_date",
                "close",
                "currency",
                "source_updated_at",
                "retrieved_at",
            ),
        )
        return result
    except (ReadError, ValueError, InvalidOperation, OverflowError) as error:
        return {
            "status": "UNKNOWN",
            "daily_price": None,
            "read_error": str(error) if isinstance(error, ReadError) else "UNDERLYING_EOD_INVALID",
        }


def sparcero_status(read: ReadJson) -> JsonObject:
    try:
        status = read("/market-data/sparcero/status")
        if (
            type(status.get("configured")) is not bool
            or status.get("price_scope") != REFERENCE_SCOPE
            or status.get("attribution") != ATTRIBUTION
        ):
            raise ReadError("REFERENCE_SCOPE_INVALID")
        result = fields(status, ("configured", "price_scope", "attribution"))
        last = status.get("last_status")
        if isinstance(last, str) and re.fullmatch("[A-Z0-9_]{1,64}", last):
            result["last_status"] = last
        return result
    except ReadError as error:
        return {"configured": None, "read_error": str(error)}


def stored_reference(read: ReadJson, position: JsonObject) -> JsonObject | None:
    """Only a passive, separate display price. Never substitute it for the bound venue BID."""
    try:
        trade = identifier(position["trade_id"])
        value = read(f"/position-monitoring/trades/{trade}/product-valuation")
        if value.get("selected_source") != "SPARCERO":
            return None
        basis = object_fields(value.get("position_basis"))
        held = object_fields(basis.get("position"))
        isin = position.get("isin")
        currency = value.get("currency")
        mic = value.get("quote_venue_mic")
        if (
            identifier(value.get("trade_id")) != trade
            or identifier(value.get("position_id")) != position["position_id"]
            or identifier(held.get("trade_id")) != trade
            or identifier(held.get("id")) != position["position_id"]
            or identifier(held.get("product_id")) != position["warrant_id"]
            or not re.fullmatch("[A-Z]{2}[A-Z0-9]{9}[0-9]", str(isin))
            or value.get("isin") != isin
            or value.get("provider_identity") != isin
            or not re.fullmatch("[A-Z]{3}", str(currency))
            or position.get("currency") not in (None, currency)
            or basis.get("cost_basis_currency") not in (None, currency)
            or basis.get("currency_status") not in ("KNOWN", "UNKNOWN")
            or (basis["currency_status"] == "KNOWN" and not basis.get("cost_basis_currency"))
            or not isinstance(mic, str)
            or not re.fullmatch("[A-Z0-9]{4}", mic)
            or value.get("provider_exchange_code") != mic
        ):
            raise ReadError("REFERENCE_IDENTITY_MISMATCH")
        if (
            value.get("status") != "INDICATIVE"
            or value.get("reason") != "SPARCERO_POST_TRADE_REFERENCE_ONLY"
            or value.get("source_mode") != REFERENCE_SCOPE
            or value.get("reference_price_type") not in ("LAST_TRADE", "PREVIOUS_CLOSE")
            or value.get("quote_time_basis") != "ORIGINAL_TRADE_TIME"
            or value.get("analysis_usable") is not True
            or any(
                value.get(k) is not False
                for k in ("execution_usable", "monitoring_usable", "valuation_usable")
            )
            or any(
                value.get(k) is not None
                for k in (
                    "bid",
                    "ask",
                    "quote_original_bid_at",
                    "quote_listing_id",
                    "quote_provider",
                )
            )
        ):
            raise ReadError("REFERENCE_SCOPE_INVALID")
        price = Decimal(str(value.get("reference_price")))
        observed, received, assessed = (
            datetime.fromisoformat(str(value.get(k)))
            for k in ("quote_observed_at", "quote_retrieved_at", "quote_assessed_at")
        )
        if (
            not price.is_finite()
            or not Decimal("0.0000000001") <= price < Decimal("100000000000000")
            or any(t.utcoffset() is None for t in (observed, received, assessed))
            or not observed <= received <= assessed <= datetime.now(UTC)
            or type(value.get("quote_age_seconds")) is not int
            or value["quote_age_seconds"] != int((assessed - observed).total_seconds())
        ):
            raise ReadError("REFERENCE_PRICE_OR_TIME_INVALID")
        return {
            "attribution": ATTRIBUTION,
            **fields(
                value,
                (
                    "selected_source",
                    "source_mode",
                    "quote_venue_mic",
                    "currency",
                    "reference_price_type",
                    "reference_price",
                    "quote_observed_at",
                    "quote_retrieved_at",
                    "quote_assessed_at",
                    "quote_age_seconds",
                ),
            ),
        }
    except (ReadError, ValueError, InvalidOperation, OverflowError) as error:
        return {"read_error": str(error) if isinstance(error, ReadError) else "REFERENCE_INVALID"}


def rule_bid_check(position: JsonObject, assessment: JsonObject) -> tuple[bool | None, str | None]:
    """Reconcile sequential passive reads without granting a rule on a retained BID."""
    suitable = assessment.get("stored_bid_suitable")
    if suitable is not True:
        return (False if suitable is False else None), None
    if (
        position.get("refresh_error")
        or position.get("source_health") == "RETAINED_AFTER_REFRESH_ERROR"
    ):
        return False, "WARRANT_QUOTE_REFRESH_FAILED"
    if (
        position.get("source_verified") is not True
        or position.get("source_health") != "FRESH_QUOTE"
    ):
        return False, "FRESH_BOUND_BID_REQUIRED"
    if (
        not position.get("selected_provider")
        or position["selected_provider"] != assessment.get("selected_source")
        or not position.get("warrant_listing_id")
        or position["warrant_listing_id"] != assessment.get("listing_id")
        or not position.get("currency")
        or position["currency"] != assessment.get("currency")
        or not position.get("retrieved_at")
        or position["retrieved_at"] != assessment.get("retrieved_at")
    ):
        return None, "RULE_QUOTE_SNAPSHOT_MISMATCH"
    try:
        bid = Decimal(str(position.get("bid")))
        if not bid.is_finite() or bid <= 0 or bid != Decimal(str(assessment.get("bid"))):
            return None, "RULE_QUOTE_SNAPSHOT_MISMATCH"
    except InvalidOperation:
        return None, "RULE_QUOTE_SNAPSHOT_MISMATCH"
    status = position.get("trading_status")
    if status != "OPEN":
        reason = (
            f"WARRANT_TRADING_{status}"
            if status in ("CLOSED", "SUSPENDED", "HALTED", "EXPIRED")
            else "WARRANT_TRADING_STATUS_UNCONFIRMED"
        )
        return False, reason
    return True, None


def matrix_row(
    position: JsonObject, confirmed: list[JsonObject], assessment: JsonObject
) -> JsonObject:
    """Keep the bound valuation, candidate routes and passive rule check distinct."""
    suitable, conflict = rule_bid_check(position, assessment)
    alternatives = [
        route
        for route in confirmed
        if route["provider"] != position.get("selected_provider")
        or route["listing_id"] != position.get("warrant_listing_id")
    ]
    return {
        **fields(
            position,
            (
                "position_id",
                "isin",
                "selected_provider",
                "selection_status",
                "warrant_listing_id",
                "mapping_id",
                "mapping_version",
                "provider_exchange_code",
                "mic",
                "currency",
                "source_verified",
                "source_health",
                "selection_reason",
                "quote_type",
                "bid",
                "ask",
                "reference_price",
                "observed_at",
                "retrieved_at",
                "quote_time_text",
                "quote_time_basis",
                "age_seconds",
                "trading_status",
                "refresh_error",
            ),
        ),
        "alternative_candidates": alternatives,
        "usage_rights": "NOT_ASSESSED",
        "valuation_evidence": position.get("monitoring_usable"),
        "rule_bid_suitable": suitable,
        "rule_bid_conflict": conflict,
        "rule_prerequisite_reasons": assessment.get("prerequisite_reasons"),
        "rule_price_check": fields(
            assessment,
            (
                "status",
                "reason",
                "purpose",
                "selected_source",
                "listing_id",
                "currency",
                "bid",
                "observed_at",
                "retrieved_at",
                "time_basis",
                "assessed_at",
                "read_error",
            ),
        ),
    }


def collect(
    read: ReadJson,
    *,
    workspace_id: UUID | None = None,
    purpose: str | None = None,
    position_id: UUID | None = None,
    matrix: bool = False,
) -> JsonObject:
    if matrix:
        purpose = "INDICATIVE_RULE"
    runtime = read("/market-data/refresh/status")
    actual_workspace = identifier(runtime.get("workspace_id"))
    if workspace_id is not None and actual_workspace != str(workspace_id):
        raise ReadError("WORKSPACE_MISMATCH")
    position_path = "/market-data/positions/quote-coverage"
    if position_id is not None:
        position_path += "?" + urlencode({"position_id": str(position_id)})
    position_report = read(position_path)
    positions = coverage_items(position_report)
    summary = object_fields(position_report.get("summary"))
    if type(summary.get("open_positions")) is not int or summary["open_positions"] != len(
        positions
    ):
        raise ReadError("POSITION_INVENTORY_COUNT_MISMATCH")
    seen: set[str] = set()
    for position in positions:
        for key in ("position_id", "trade_id", "warrant_id"):
            position[key] = identifier(position.get(key))
        key = str(position["position_id"])
        if key in seen or (position_id is not None and key != str(position_id)):
            raise ReadError("POSITION_INVENTORY_MISMATCH")
        seen.add(key)
    if position_id is not None and not positions:
        raise ReadError("OPEN_POSITION_NOT_FOUND")

    product_path = "/market-data/warrants/quote-coverage"
    if position_id is not None:
        product_path += "?" + urlencode({"warrant_id": str(positions[0]["warrant_id"])})
    product_report = read(product_path)
    products: dict[str, JsonObject] = {}
    for product in coverage_items(product_report):
        key = identifier(product.get("warrant_id"))
        if key in products:
            raise ReadError("DUPLICATE_PRODUCT_COVERAGE")
        products[key] = product

    monitoring = monitoring_runtime(read, positions)
    items = []
    rows = []
    sparcero = None
    reference_count = 0
    stock_reference_count = 0
    underlying_counts = dict.fromkeys(("OK", "STALE", "MISSING", "ERROR", "UNKNOWN"), 0)
    for position in positions:
        product_key = str(position["warrant_id"])
        if product_key not in products:
            raise ReadError("PRODUCT_COVERAGE_IDENTITY_MISMATCH")
        product = products[product_key]
        if product.get("isin") != position.get("isin"):
            raise ReadError("PRODUCT_COVERAGE_IDENTITY_MISMATCH")
        routes = product.get("routes")
        if not isinstance(routes, list):
            raise ReadError("PRODUCT_ROUTES_REQUIRED")
        confirmed = [
            fields(
                route,
                (
                    "provider",
                    "listing_id",
                    "mic",
                    "currency",
                    "provider_identity",
                    "provider_exchange_code",
                    "mapping_id",
                    "validated_at",
                    "observation_status",
                    "bid",
                    "ask",
                    "reference_price",
                    "reference_price_type",
                    "observed_at",
                    "retrieved_at",
                    "quote_time_text",
                    "quote_time_basis",
                    "age_seconds",
                    "trading_status",
                    "refresh_error",
                ),
            )
            for value in routes
            if (route := object_fields(value)).get("configured") is True
            and route.get("route_reason") == "ROUTE_IDENTITY_VERIFIED"
        ]
        assessment = purpose_assessment(read, position, purpose)
        jobs = refresh_jobs(runtime, position)
        if matrix:
            row = matrix_row(position, confirmed, assessment)
            row["discovery_reasons"] = product.get("discovery_reasons")
            row["mapping_jobs"] = mapping_jobs(jobs)
            if (
                row["valuation_evidence"] is False
                and row["bid"] is None
                and row["reference_price"] is None
                and row["isin"]
            ):
                if sparcero is None:
                    sparcero = sparcero_status(read)
                if sparcero.get("configured") is True:
                    reference = stored_reference(read, position)
                    row["sparcero_reference"] = reference
                    if reference and "reference_price" in reference:
                        reference_count += 1
            eod = underlying_eod(read, runtime, position)
            row["underlying_eod"] = eod
            underlying_counts[str(eod["status"])] += 1
            if any(
                "stock_reference" in job
                for job in cast(list[JsonObject], eod.get("refresh_jobs") or [])
            ):
                stock_reference_count += 1
            rows.append(row)
        items.append(
            {
                **fields(position, ("position_id", "trade_id", "warrant_id", "name", "isin")),
                "confirmed_route_present": bool(confirmed),
                "confirmed_routes": confirmed,
                "selection": fields(
                    position,
                    (
                        "selection_status",
                        "selection_reason",
                        "policy_version",
                        "selected_provider",
                        "warrant_listing_id",
                        "mic",
                        "currency",
                    ),
                ),
                "product_coverage": product.get("coverage"),
                "discovery_reasons": product.get("discovery_reasons"),
                "refresh_jobs": jobs,
                "purpose_assessment": assessment,
                "indicative_review": indicative_review(read, position),
                "product_deadline_review": product_deadline_review(
                    read, position, actual_workspace
                ),
            }
        )
    return {
        "read_at": datetime.now(UTC).isoformat(),
        "read_only": True,
        "workspace_id": actual_workspace,
        **(
            {
                "matrix": rows,
                "open_positions": len(rows),
                "warrant_discovery": discovery_lane(runtime),
                "sparcero": sparcero,
                "sparcero_reference_count": reference_count,
                "stock_reference_count": stock_reference_count,
                "underlying_eod_by_position": underlying_counts,
                "matrix_summary": {
                    "assessment_scope": COVERAGE_SCOPE,
                    "open_positions": len(rows),
                    "bound_source_verified": sum(row["source_verified"] is True for row in rows),
                    "valuation_evidence_available": sum(
                        row["valuation_evidence"] is True for row in rows
                    ),
                    "rule_bid_suitable": sum(row["rule_bid_suitable"] is True for row in rows),
                    "rule_assessment_unknown": sum(
                        row["rule_bid_suitable"] is None for row in rows
                    ),
                    "live_product_routes_verified": None,
                    "usage_rights": "NOT_ASSESSED",
                },
            }
            if matrix
            else {}
        ),
        "requested_purpose": purpose or "CONFIGURED_MONITORING_POLICY",
        "position_coverage_assessed_at": position_report.get("assessed_at"),
        "product_coverage_assessed_at": product_report.get("assessed_at"),
        "runtime": fields(
            runtime,
            (
                "enabled",
                "running",
                "leader",
                "last_scan_at",
                "last_error",
                "quote_storage",
                "scheduling_mode",
            ),
        ),
        "monitoring_runtime": monitoring,
        "items": items,
    }


def wait_for_first_pass(read: ReadJson, seconds: int, expected: UUID | None) -> tuple[UUID, str]:
    """Wait for a new scan and held jobs only. Never wake the scheduler or an adapter."""
    deadline = time.monotonic() + seconds
    initial = None
    while True:
        runtime = read("/market-data/refresh/status")
        workspace = UUID(identifier(runtime.get("workspace_id")))
        if expected is not None and workspace != expected:
            raise ReadError("WORKSPACE_MISMATCH")
        if runtime.get("enabled") is False:
            return workspace, "Hintergrundabruf deaktiviert. Gespeicherter Stand folgt."
        scan = runtime.get("last_scan_at")
        if initial is None:
            expected = workspace
            initial = scan or ""
        jobs = runtime.get("jobs")
        if (
            runtime.get("leader") is True
            and not runtime.get("last_error")
            and isinstance(scan, str)
            and scan
            and scan != initial
            and isinstance(jobs, list)
            and all(_settled_or_unheld(job) for job in jobs)
        ):
            return workspace, "Kein offener Erstlauf im Bestand. Kursbelege folgen getrennt."
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return workspace, "Wartezeit abgelaufen. Zwischenstand folgt."
        time.sleep(min(15, remaining))


def _settled_or_unheld(job: object) -> bool:
    if not isinstance(job, dict):
        return False
    if job.get("held") is False:
        return True
    execution = job.get("execution")
    return (
        job.get("held") is True
        and job.get("status") not in (None, "PENDING")
        and bool(job.get("checked_at"))
        and isinstance(execution, dict)
        and execution.get("running") is False
    )


def _daily_import_lines(rows: list[JsonObject]) -> list[str]:
    """Count positions with a saved close, grouped by the separate import job outcome."""
    groups: dict[str, Counter[str]] = {"OK": Counter(), "STALE": Counter()}
    for row in rows:
        eod = object_fields(row["underlying_eod"])
        health = str(eod.get("status"))
        if health not in groups or not eod.get("daily_price"):
            continue
        # underlying_jobs has already checked identity and uniqueness for this listing.
        jobs = cast(list[JsonObject], eod.get("refresh_jobs") or [])
        daily = next((j for j in jobs if str(j["job"]).startswith("UNDERLYING_EOD:")), None)
        if daily is None:
            label = "ohne Importauftrag"
        elif daily.get("running") is True:
            label = "laufend"
        else:
            status = str(daily.get("status"))
            reason = str(daily.get("reason"))
            if status == "AVAILABLE" and reason == "COMPLETED_EOD_IMPORTED":
                label = "erfolgreich"
            elif status == "PENDING":
                label = "ausstehend"
            else:
                label = {
                    "BLOCKED": "blockiert",
                    "DEFERRED": "zurückgestellt",
                    "MISSING": "ohne Ergebnis",
                    "ERROR": "fehlgeschlagen",
                }.get(status, "ungeklärt")
                if re.fullmatch(r"[A-Z][A-Z_0-9]{0,139}", reason):
                    label += f" ({reason})"
        groups[health][label] += 1
    lines = []
    for health, outcomes in groups.items():
        if outcomes:
            details = " · ".join(f"{n} {label}" for label, n in outcomes.most_common())
            lines.append(
                f"EODHD · gespeicherter Tageskurs {health} · Positionen {sum(outcomes.values())}"
                f" · Tagesimport je Position · {details}"
            )
    return lines


def brief_report(report: JsonObject) -> str:
    """Local support excerpt with no trade IDs, amounts, rule values or provider URLs."""
    totals = object_fields(report["matrix_summary"])
    lane = object_fields(report["warrant_discovery"])
    rows = cast(list[JsonObject], report["matrix"])
    fresh_bids = sum(
        row.get("source_verified") is True
        and row.get("source_health") == "FRESH_QUOTE"
        and row.get("bid") is not None
        and not row.get("refresh_error")
        for row in rows
    )
    pending = running = missing = 0
    blocked: Counter[str] = Counter()
    for row in rows:
        eod = object_fields(row["underlying_eod"])
        if eod.get("reason") != "NO_ACTIVE_MAPPING":
            continue
        missing += 1
        for job in cast(list[JsonObject], eod.get("refresh_jobs") or []):
            if str(job.get("job")).startswith("EODHD_MAPPING:"):
                if job.get("running") is True:
                    running += 1
                elif job.get("status") == "PENDING":
                    pending += 1
                elif job.get("status") == "BLOCKED":
                    reason = str(job.get("reason"))
                    if re.fullmatch(r"[A-Z][A-Z_0-9]{0,139}", reason):
                        blocked[reason] += 1
    lines = [
        f"Kursprüfung {report['position_coverage_assessed_at']} · {totals['open_positions']} offen"
        f" · {totals['bound_source_verified']} gebunden"
        f" · {totals['valuation_evidence_available']} mit Bewertungsbeleg"
        f" · {fresh_bids} mit frischem Geldkurs"
        f" · {totals['rule_bid_suitable']} geeignete Regelgeldkurse"
        f" · {totals['rule_assessment_unknown']} unbekannt",
        f"EODHD {report['underlying_eod_by_position']}",
        *_daily_import_lines(rows),
        f"WARRANT_DISCOVERY {lane['state']} · gesamter Katalog"
        f" · Erstprüfung offen (inkl. laufend)={lane.get('pending_jobs', '?')}"
        f" · fällig={lane.get('due_jobs', '?')}",
    ]
    if missing:
        lines.append(
            f"EODHD · {missing} Positionen ohne aktive Zuordnung"
            f" · davon {pending} vor erster Suche und {running} in Prüfung"
        )
        for reason, count in blocked.most_common():
            lines.append(f"EODHD · Zuordnung blockiert · {count} · {reason}")
        lines.append(
            f"EODHD · separate Aktienreferenz bei {report['stock_reference_count']} von "
            f"{missing} Positionen ohne Zuordnung · nur Anzeige, keine Warnungen"
        )
    if report["sparcero"] is not None:
        status = object_fields(report["sparcero"])
        if status["configured"] is True:
            trades = closes = visible = 0
            days: Counter[str] = Counter()
            for row in rows:
                reference = object_fields(row.get("sparcero_reference") or {})
                if row.get("valuation_evidence") is True:
                    visible += 1
                elif reference.get("reference_price") is not None:
                    visible += 1
                    trades += reference["reference_price_type"] == "LAST_TRADE"
                    closes += reference["reference_price_type"] == "PREVIOUS_CLOSE"
                    observed = datetime.fromisoformat(str(reference["quote_observed_at"]))
                    days[observed.astimezone(UTC).date().isoformat()] += 1
            lines.append(
                f"{ATTRIBUTION} · {report['sparcero_reference_count']} separate Referenzen"
                f" ({trades} letzter Handel, {closes} früherer Schlusskurs)"
                " · nur Anzeige, kein Regelgeldkurs"
                f" · Abruf={status.get('last_status', '?')}"
            )
            for day, count in sorted(days.items(), reverse=True):
                lines.append(f"Referenzen mit Originalzeit vom {day} UTC · {count}")
            lines.append(f"Preisanzeige einschließlich Referenzen · {visible}/{len(rows)}")
        else:
            lines.append(f"Sparcero · {status.get('read_error', 'nicht eingerichtet')}")
    for row in rows:
        rule = object_fields(row["rule_price_check"])
        eod = object_fields(row["underlying_eod"])
        basis = object_fields(eod.get("basis") or {})
        price = object_fields(eod.get("daily_price") or {})
        discovery = row.get("discovery_reasons") or []
        fields_to_print = [
            row.get("isin"),
            row.get("selected_provider"),
            row.get("mic"),
            row.get("currency"),
            row.get("bid"),
            row.get("ask"),
            row.get("observed_at"),
            row.get("source_health"),
            row.get("refresh_error"),
            row.get("rule_bid_conflict") or rule.get("reason"),
            *discovery,
        ]
        for kind, job in cast(dict[str, JsonObject], row["mapping_jobs"]).items():
            if job["state"] == "ABSENT" and not (
                (kind == "GETTEX_MAPPING" and "GETTEX_ROUTE_SETUP_PENDING" in discovery)
                or (kind == "VONTOBEL_MAPPING" and "AWAITING_FIRST_REFRESH" in discovery)
            ):
                continue
            fields_to_print.extend([kind, job["state"]])
            if "elapsed_seconds" in job:
                fields_to_print.append(f"{job['elapsed_seconds']}s")
        reference = object_fields(row.get("sparcero_reference") or {})
        if reference:
            fields_to_print.extend(
                [
                    "| SPARCERO",
                    reference.get("read_error") or reference.get("reference_price_type"),
                    reference.get("quote_venue_mic"),
                    reference.get("currency"),
                    reference.get("reference_price"),
                    reference.get("quote_observed_at"),
                ]
            )
            if "quote_age_seconds" in reference:
                fields_to_print.append(f"Alter={reference['quote_age_seconds']}s")
        fields_to_print += [
            "| EODHD",
            eod.get("status"),
            basis.get("isin"),
            basis.get("venue_mic"),
            basis.get("currency"),
            price.get("trading_date"),
            eod.get("read_error") or eod.get("reason"),
        ]
        if "auto_configure" in eod:
            fields_to_print.append(f"Auto={eod['auto_configure']}")
        if "held_eodhd_enabled" in eod:
            fields_to_print.append(f"HeldEODHD={eod['held_eodhd_enabled']}")
        jobs = cast(list[JsonObject], eod.get("refresh_jobs") or [])
        if (
            basis
            and eod.get("reason") == "NO_ACTIVE_MAPPING"
            and not any(str(job["job"]).startswith("EODHD_MAPPING:") for job in jobs)
        ):
            fields_to_print.append("EODHD_MAPPING ABSENT")
        for job in jobs:
            fields_to_print.append(str(job["job"]).split(":", 1)[0])
            if job.get("running"):
                fields_to_print.append("RUNNING")
                continue
            fields_to_print.extend(
                [
                    job.get("status"),
                    job.get("reason"),
                    job.get("search_reason"),
                    job.get("id_mapping_reason"),
                    job.get("candidate_currencies"),
                    job.get("next_run_at"),
                ]
            )
            stock = job.get("stock_reference")
            if isinstance(stock, dict):
                fields_to_print.append(
                    f"| EODHD Aktienreferenz {stock['symbol']} {stock['mic']} "
                    f"{stock['currency']} {stock['close']} vom {stock['trading_date']}"
                )
        lines.append(" ".join(str(value) for value in fields_to_print if value is not None))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", type=api_base, default=api_base("http://localhost:8000"))
    parser.add_argument("--workspace-id", type=UUID, help="Erwarteten Runtime-Workspace prüfen.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--purpose", choices=PURPOSES, help="Sonst aktive Monitoring-Policy lesen.")
    mode.add_argument(
        "--matrix", action="store_true", help="Regelkurs und gespeicherten EODHD-Basiswert lesen."
    )
    mode.add_argument(
        "--kurz", action="store_true", help="Kompakte Kursmatrix ohne interne Positions-IDs."
    )
    parser.add_argument(
        "--position-id", type=UUID, help="Nur eine bestehende offene Position lesen."
    )
    parser.add_argument(
        "--warten",
        type=int,
        default=0,
        metavar="SEKUNDEN",
        help="Bis zu 900 s auf den nächsten Kataloglauf und die Erstprüfungen im Bestand warten.",
    )
    args = parser.parse_args(argv)
    if not 0 <= args.warten <= 900:
        parser.error("--warten benötigt einen Wert zwischen 0 und 900 Sekunden.")
    try:
        read = BackendReader(args.base_url)
        workspace = args.workspace_id
        if args.warten:
            print("Warte auf reguläre Erstprüfungen im Bestand …", file=sys.stderr)
            workspace, note = wait_for_first_pass(read, args.warten, workspace)
            print(note, file=sys.stderr)
        report = collect(
            read,
            workspace_id=workspace,
            purpose=args.purpose,
            position_id=args.position_id,
            matrix=args.matrix or args.kurz,
        )
    except ReadError as error:
        print(json.dumps({"read_only": True, "read_error": str(error)}), file=sys.stderr)
        return 2
    print(brief_report(report) if args.kurz else json.dumps(report, ensure_ascii=False, indent=2))
    items = cast(list[JsonObject], report["items"])
    return (
        2
        if object_fields(report["monitoring_runtime"]).get("read_error")
        or object_fields(report["monitoring_runtime"]).get("last_rule_checks_read_error")
        or (
            (args.matrix or args.kurz)
            and object_fields(report["underlying_eod_by_position"])["UNKNOWN"]
        )
        or any(
            object_fields(item[key]).get("read_error")
            for item in items
            for key in (
                "refresh_jobs",
                "purpose_assessment",
                "indicative_review",
                "product_deadline_review",
            )
        )
        else 0
    )


if __name__ == "__main__":
    raise SystemExit(main())
