#!/usr/bin/env python3
"""Read stored warrant supply from an existing backend; never request a refresh.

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
        if any(object_fields(item["purpose_assessment"]).get("read_error") for item in items)
        else 0
    )


if __name__ == "__main__":
    raise SystemExit(main())
