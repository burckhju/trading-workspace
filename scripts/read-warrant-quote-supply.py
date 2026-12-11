#!/usr/bin/env python3
"""Read stored warrant supply and monitoring evidence; never request a refresh.

Only the Python standard library is needed. The report goes to stdout; no private
inventory, credentials or application state is written. HTTP redirects are not
followed, so a diagnostic endpoint cannot redirect this helper to a provider.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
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


def monitoring_runtime(read: ReadJson) -> JsonObject:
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
            "last_result_scope": "LAST_COMPLETED_CYCLE_NOT_CURRENT_POSITION_COVERAGE",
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


def collect(
    read: ReadJson,
    *,
    workspace_id: UUID | None = None,
    purpose: str | None = None,
    position_id: UUID | None = None,
) -> JsonObject:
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

    monitoring = monitoring_runtime(read)
    items = []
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
                    "observation_status",
                    "observed_at",
                    "retrieved_at",
                    "refresh_error",
                ),
            )
            for value in routes
            if (route := object_fields(value)).get("configured") is True
            and route.get("route_reason") == "ROUTE_IDENTITY_VERIFIED"
        ]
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
                "purpose_assessment": purpose_assessment(read, position, purpose),
                "indicative_review": indicative_review(read, position),
            }
        )
    return {
        "read_at": datetime.now(UTC).isoformat(),
        "read_only": True,
        "workspace_id": actual_workspace,
        "requested_purpose": purpose or "CONFIGURED_MONITORING_POLICY",
        "position_coverage_assessed_at": position_report.get("assessed_at"),
        "product_coverage_assessed_at": product_report.get("assessed_at"),
        "runtime": fields(runtime, ("enabled", "leader", "last_scan_at", "last_error")),
        "monitoring_runtime": monitoring,
        "items": items,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", type=api_base, default=api_base("http://localhost:8000"))
    parser.add_argument("--workspace-id", type=UUID, help="Erwarteten Runtime-Workspace prüfen.")
    parser.add_argument("--purpose", choices=PURPOSES, help="Sonst aktive Monitoring-Policy lesen.")
    parser.add_argument(
        "--position-id", type=UUID, help="Nur eine bestehende offene Position lesen."
    )
    args = parser.parse_args(argv)
    try:
        report = collect(
            BackendReader(args.base_url),
            workspace_id=args.workspace_id,
            purpose=args.purpose,
            position_id=args.position_id,
        )
    except ReadError as error:
        print(json.dumps({"read_only": True, "read_error": str(error)}), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    items = cast(list[JsonObject], report["items"])
    return (
        2
        if object_fields(report["monitoring_runtime"]).get("read_error")
        or any(
            object_fields(item[key]).get("read_error")
            for item in items
            for key in ("purpose_assessment", "indicative_review")
        )
        else 0
    )


if __name__ == "__main__":
    raise SystemExit(main())
