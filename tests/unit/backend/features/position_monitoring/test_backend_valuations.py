import json
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import httpx
import pytest
from tests.unit.backend.features.position_monitoring.test_cli import result
from tests.unit.backend.features.position_monitoring.test_rule_price_binding import (
    NOW,
    RULE,
    SUBJECT,
    valuation,
)

from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.service.quote_suitability import QuotePurpose
from app.features.position_monitoring import cli
from app.features.position_monitoring.api.dtos import ProductPositionValuationResponse
from app.features.position_monitoring.backend_valuations import (
    BackendProductValuations,
    backend_origin,
)
from app.features.position_monitoring.service.product_valuation import ProductValuationStatus
from app.features.position_monitoring.service.rule_prices import (
    CycleProductValuations,
    rule_price,
)
from app.features.trade_position.domain.models import Position
from app.features.trade_position.service.valuation_basis import PositionValuationBasis


def payload(**kwargs):
    return ProductPositionValuationResponse.model_validate(asdict(valuation(**kwargs))).model_dump(
        mode="json"
    )


def qualified_payload(**kwargs):
    position = Position(
        SUBJECT.position_id,
        SUBJECT.trade_id,
        SUBJECT.warrant_id,
        1,
        Decimal("2"),
        Decimal("2"),
        NOW - timedelta(days=30),
        NOW - timedelta(days=30),
    )
    fields = {
        "bid": Decimal("0.24"),
        "quote_observed_at": NOW - timedelta(seconds=10),
        "quote_original_bid_at": NOW - timedelta(seconds=20),
        "quote_retrieved_at": NOW,
        "selected_source": "FRANKFURT_QUOTES",
        "quote_provider": MarketDataProvider.FRANKFURT_QUOTES,
        "position_basis": PositionValuationBasis(
            "position-unrealized-gross-v1",
            "synthetic",
            position,
            "EUR",
            "KNOWN",
            (),
            (),
        ),
    }
    fields.update(kwargs)
    return payload(**fields)


def acquisition_payload(value, *, purpose=QuotePurpose.ORIGINAL_BID, **kwargs):
    original = purpose not in {QuotePurpose.INDICATIVE_DISPLAY, QuotePurpose.INDICATIVE_RULE} or (
        purpose is QuotePurpose.INDICATIVE_RULE and value["quote_original_bid_at"] is not None
    )
    result = {
        "purpose": purpose.value,
        "status": "USABLE",
        "reason": "QUOTE_SUITABLE_FOR_PURPOSE",
        "assessed_at": NOW.isoformat(),
        "route_count": 1,
        "selected_source": value["selected_source"],
        "listing_id": value["quote_listing_id"],
        "observed_at": value["quote_original_bid_at" if original else "quote_observed_at"],
        "retrieved_at": value["quote_retrieved_at"],
        "time_basis": "ORIGINAL_BID_TIME" if original else "SOURCE_QUOTE_TIME",
        "from_store": True,
        "bid": value["bid"],
        "currency": value["currency"],
        "stored_bid_suitable": True,
        "trade_id": value["trade_id"],
        "position_id": value["position_id"],
        "warrant_id": value["position_basis"]["position"]["product_id"],
    }
    if purpose is QuotePurpose.INDICATIVE_RULE:
        result.update(
            reference_price=value["reference_price"],
            reference_price_type=value["reference_price_type"],
        )
    result.update(kwargs)
    return result


def command_client(acquired, value, calls, *, post_status=200, get_status=200):
    def handler(request):
        calls.append(request)
        assert request.content == b""
        if request.method == "POST":
            assert request.url.path == (
                f"/api/v1/position-monitoring/trades/{SUBJECT.trade_id}/quote-acquisition"
            )
            return httpx.Response(post_status, json=acquired)
        assert request.method == "GET"
        assert request.url.path == (
            f"/api/v1/position-monitoring/trades/{SUBJECT.trade_id}/product-valuation"
        )
        expected_params = (
            {
                "quote_source": acquired["selected_source"],
                "quote_listing_id": acquired["listing_id"],
            }
            if acquired and acquired.get("status") == "USABLE"
            else {}
        )
        assert dict(request.url.params) == expected_params
        return httpx.Response(get_status, json=value)

    return httpx.AsyncClient(base_url="http://backend", transport=httpx.MockTransport(handler))


@pytest.mark.parametrize("purpose", list(QuotePurpose))
async def test_purpose_command_consumes_only_the_same_qualified_observation(purpose):
    data = qualified_payload()
    acquired = acquisition_payload(data, purpose=purpose)
    calls, diagnostics = [], []
    async with command_client(acquired, data, calls) as client:
        observed = await BackendProductValuations(
            client, diagnostics=diagnostics, purpose=purpose
        ).for_trade(SUBJECT.trade_id)
    assert [request.method for request in calls] == ["POST", "GET"]
    assert dict(calls[0].url.params) == {"purpose": purpose.value}
    assert observed.quote_acquisition_usable is True
    assert observed.quote_acquisition_reason is None
    assert observed.monitoring_usable is True
    assert observed.bid == Decimal(data["bid"])
    assert observed.quote_original_bid_at != observed.quote_observed_at
    assert diagnostics[0]["quote_acquisition_usable"] is True


@pytest.mark.parametrize("kind", ["BID", "LAST_TRADE", "PREVIOUS_CLOSE"])
async def test_rule_uses_acquired_bid_but_not_acquired_reference_prices(kind):
    data = qualified_payload(
        bid=Decimal("0.24") if kind == "BID" else None,
        reference_price_type=kind,
    )
    acquired = acquisition_payload(
        data,
        purpose=QuotePurpose.INDICATIVE_RULE,
        **(
            {"status": "UNSUITABLE", "reason": "WARRANT_RULE_BID_REQUIRED"} if kind != "BID" else {}
        ),
    )
    calls = []
    async with command_client(acquired, data, calls) as client:
        observed = await rule_price(
            subject=SUBJECT,
            rule=RULE,
            market_data=None,
            products=BackendProductValuations(client, purpose=QuotePurpose.INDICATIVE_RULE),
            now=NOW,
            max_age_days=4,
        )
    assert [request.method for request in calls] == ["POST", "GET"]
    if kind == "BID":
        assert observed.observation is not None
        assert observed.observation.value == Decimal("0.24")
        assert observed.observation.context["price_type"] == "BID"
        assert observed.observation.context["execution_usable"] == "false"
        assert observed.observation.observed_at == NOW - timedelta(seconds=20)
    else:
        assert observed.reason == "WARRANT_RULE_BID_REQUIRED"
        assert observed.observation is None


@pytest.mark.parametrize(
    ("field", "changed"),
    [
        ("reference_price", "0.25"),
        ("reference_price_type", "PREVIOUS_CLOSE"),
        ("bid", "0.24"),
    ],
)
async def test_reference_change_between_command_and_read_is_also_blocked(field, changed):
    data = qualified_payload(bid=None, reference_price_type="LAST_TRADE")
    acquired = acquisition_payload(data, purpose=QuotePurpose.INDICATIVE_RULE)
    received = {**data, field: changed}
    calls = []
    async with command_client(acquired, received, calls) as client:
        observed = await BackendProductValuations(
            client, purpose=QuotePurpose.INDICATIVE_RULE
        ).for_trade(SUBJECT.trade_id)
    assert observed.quote_acquisition_usable is False
    assert observed.monitoring_usable is False
    assert observed.reason == "WARRANT_QUOTE_ACQUISITION_CHANGED"


@pytest.mark.parametrize(
    "status",
    ["NO_CONFIRMED_ROUTE", "RUNNING", "UNSUITABLE", "PROVIDER_ERROR", "BLOCKED"],
)
async def test_unsuccessful_command_cannot_promote_an_otherwise_usable_saved_price(
    status,
):
    data = qualified_payload()
    acquired = acquisition_payload(data, status=status, reason="SYNTHETIC_ACQUISITION_BLOCKER")
    calls, diagnostics = [], []
    async with command_client(acquired, data, calls) as client:
        observed = await BackendProductValuations(
            client, diagnostics=diagnostics, purpose=QuotePurpose.ORIGINAL_BID
        ).for_trade(SUBJECT.trade_id)
    assert [request.method for request in calls] == ["POST", "GET"]
    assert observed.monitoring_usable is False
    assert observed.quote_acquisition_usable is False
    assert observed.quote_acquisition_reason == "SYNTHETIC_ACQUISITION_BLOCKER"
    assert observed.reason == "SYNTHETIC_ACQUISITION_BLOCKER"
    assert diagnostics[0]["reason"] == "SYNTHETIC_ACQUISITION_BLOCKER"
    assert diagnostics[0]["quote_acquisition_usable"] is False


@pytest.mark.parametrize(
    ("field", "changed"),
    [
        ("selected_source", "GETTEX_DELAYED"),
        ("quote_provider", "GETTEX_DELAYED"),
        ("quote_listing_id", str(uuid4())),
        ("quote_listing_id", None),
        ("currency", "USD"),
        ("bid", "0.25"),
        ("bid", None),
        ("reference_price", "0.25"),
        ("reference_price_type", "LAST_TRADE"),
        ("quote_original_bid_at", (NOW - timedelta(seconds=21)).isoformat()),
        ("quote_original_bid_at", None),
        ("quote_retrieved_at", (NOW + timedelta(seconds=1)).isoformat()),
        ("quote_retrieved_at", None),
        ("quote_refresh_error", "FRANKFURT_REQUEST_FAILED"),
        ("quote_retained", True),
        ("position_basis", None),
    ],
)
async def test_changed_observation_after_post_is_not_consumed_as_qualified(field, changed):
    original = qualified_payload()
    acquired = acquisition_payload(original)
    received = {**original, field: changed}
    calls, diagnostics = [], []
    async with command_client(acquired, received, calls) as client:
        observed = await BackendProductValuations(
            client, diagnostics=diagnostics, purpose=QuotePurpose.ORIGINAL_BID
        ).for_trade(SUBJECT.trade_id)
    assert [request.method for request in calls] == ["POST", "GET"]
    assert observed.quote_acquisition_usable is False
    assert observed.monitoring_usable is False
    assert observed.quote_acquisition_reason == "WARRANT_QUOTE_ACQUISITION_CHANGED"
    assert observed.reason == "WARRANT_QUOTE_ACQUISITION_CHANGED"
    assert diagnostics[0]["reason"] == "WARRANT_QUOTE_ACQUISITION_CHANGED"
    assert diagnostics[0]["quote_acquisition_usable"] is False


@pytest.mark.parametrize(
    ("purpose", "time_basis"),
    [
        (QuotePurpose.INDICATIVE_DISPLAY, "SOURCE_QUOTE_TIME"),
        (QuotePurpose.INDICATIVE_ENTRY_V2, "SHARED_QUOTE_TIME"),
    ],
)
async def test_shared_source_clock_must_match_when_it_is_the_qualified_clock(purpose, time_basis):
    original = qualified_payload(quote_original_bid_at=None)
    acquired = acquisition_payload(
        original,
        purpose=purpose,
        observed_at=original["quote_observed_at"],
        time_basis=time_basis,
    )
    received = {
        **original,
        "quote_observed_at": (NOW - timedelta(seconds=11)).isoformat(),
    }
    calls = []
    async with command_client(acquired, received, calls) as client:
        observed = await BackendProductValuations(client, purpose=purpose).for_trade(
            SUBJECT.trade_id
        )
    assert observed.quote_acquisition_usable is False
    assert observed.reason == "WARRANT_QUOTE_ACQUISITION_CHANGED"


@pytest.mark.parametrize(
    "original_time",
    [None, NOW.replace(tzinfo=None), NOW + timedelta(seconds=1)],
)
async def test_original_bid_clock_cannot_be_missing_or_invalid_in_both_http_responses(
    original_time,
):
    data = qualified_payload(quote_original_bid_at=original_time)
    acquired = acquisition_payload(data)
    calls = []
    async with command_client(acquired, data, calls) as client:
        observed = await BackendProductValuations(
            client, purpose=QuotePurpose.ORIGINAL_BID
        ).for_trade(SUBJECT.trade_id)
    assert observed.quote_acquisition_usable is False
    assert observed.reason == "WARRANT_QUOTE_ACQUISITION_CHANGED"


@pytest.mark.parametrize(
    ("field", "changed", "reason"),
    [
        ("trade_id", str(uuid4()), "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH"),
        (
            "purpose",
            "INDICATIVE_DISPLAY",
            "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH",
        ),
        ("position_id", None, "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH"),
        (
            "position_id",
            str(UUID(int=0)),
            "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH",
        ),
        ("warrant_id", None, "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH"),
        ("warrant_id", str(UUID(int=0)), "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH"),
        ("status", "UNKNOWN", "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID"),
        ("execution_usable", True, "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID"),
        ("position_id", "invalid", "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID"),
        ("selected_source", None, "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID"),
        ("selected_source", "UNKNOWN", "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID"),
        ("listing_id", None, "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID"),
        ("listing_id", str(UUID(int=0)), "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID"),
    ],
)
async def test_invalid_purpose_response_is_rejected_before_the_followup_read(
    field, changed, reason
):
    data = qualified_payload()
    acquired = acquisition_payload(data)
    acquired[field] = changed
    calls, diagnostics = [], []
    async with command_client(acquired, data, calls) as client:
        with pytest.raises(RuntimeError, match=reason):
            await BackendProductValuations(
                client, diagnostics=diagnostics, purpose=QuotePurpose.ORIGINAL_BID
            ).for_trade(SUBJECT.trade_id)
    assert [request.method for request in calls] == ["POST"]
    assert dict(calls[0].url.params) == {"purpose": "ORIGINAL_BID"}
    assert diagnostics[0]["reason"] == reason


@pytest.mark.parametrize("field", ["position_id", "warrant_id"])
async def test_acquisition_identity_must_match_the_followup_owner_read(field):
    data = qualified_payload()
    acquired = acquisition_payload(data, **{field: str(uuid4())})
    calls, diagnostics = [], []
    async with command_client(acquired, data, calls) as client:
        with pytest.raises(RuntimeError, match="BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH"):
            await BackendProductValuations(
                client, diagnostics=diagnostics, purpose=QuotePurpose.ORIGINAL_BID
            ).for_trade(SUBJECT.trade_id)
    assert [request.method for request in calls] == ["POST", "GET"]
    assert diagnostics[0]["reason"] == "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH"


@pytest.mark.parametrize(
    ("field", "reason"),
    [
        ("trade_id", "BACKEND_TRADE_IDENTITY_MISMATCH"),
        ("position_id", "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH"),
        ("position_basis.position.id", "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH"),
        (
            "position_basis.position.trade_id",
            "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH",
        ),
        (
            "position_basis.position.product_id",
            "BACKEND_QUOTE_ACQUISITION_IDENTITY_MISMATCH",
        ),
    ],
)
async def test_foreign_followup_identity_never_returns_a_foreign_valuation(field, reason):
    data = qualified_payload()
    acquired = acquisition_payload(data)
    received = deepcopy(data)
    target = received
    *parents, key = field.split(".")
    for parent in parents:
        target = target[parent]
    target[key] = str(uuid4())
    calls, diagnostics = [], []
    async with command_client(acquired, received, calls) as client:
        with pytest.raises(RuntimeError, match=reason):
            await BackendProductValuations(
                client, diagnostics=diagnostics, purpose=QuotePurpose.ORIGINAL_BID
            ).for_trade(SUBJECT.trade_id)
    assert [request.method for request in calls] == ["POST", "GET"]
    assert diagnostics[0]["reason"] == reason


@pytest.mark.parametrize(
    ("code", "reason"),
    [
        (503, "BACKEND_QUOTE_ACQUISITION_HTTP_503"),
        (302, "BACKEND_QUOTE_ACQUISITION_HTTP_302"),
        (200, "BACKEND_QUOTE_ACQUISITION_SCHEMA_INVALID"),
    ],
)
async def test_failed_or_invalid_command_response_never_falls_back_to_saved_valuation(code, reason):
    calls, diagnostics = [], []
    async with command_client(
        {"detail": "SECRET"}, qualified_payload(), calls, post_status=code
    ) as client:
        with pytest.raises(RuntimeError, match=reason):
            await BackendProductValuations(
                client, diagnostics=diagnostics, purpose=QuotePurpose.ORIGINAL_BID
            ).for_trade(SUBJECT.trade_id)
    assert [request.method for request in calls] == ["POST"]
    assert diagnostics[0]["reason"] == reason
    assert "SECRET" not in json.dumps(diagnostics)


@pytest.mark.parametrize("closed_on", ["POST", "GET"])
async def test_position_missing_at_either_stage_remains_missing(closed_on):
    data = qualified_payload()
    calls, diagnostics = [], []
    async with command_client(
        acquisition_payload(data),
        data,
        calls,
        post_status=404 if closed_on == "POST" else 200,
        get_status=404 if closed_on == "GET" else 200,
    ) as client:
        assert (
            await BackendProductValuations(
                client, diagnostics=diagnostics, purpose=QuotePurpose.ORIGINAL_BID
            ).for_trade(SUBJECT.trade_id)
            is None
        )
    assert [request.method for request in calls] == (
        ["POST"] if closed_on == "POST" else ["POST", "GET"]
    )
    assert diagnostics[0]["reason"] == "BACKEND_OPEN_POSITION_NOT_FOUND"


@pytest.mark.parametrize("failed_method", ["POST", "GET"])
async def test_transport_failure_at_either_stage_has_no_price_or_secret_leak(
    failed_method,
):
    data = qualified_payload()
    calls, diagnostics = [], []

    def handler(request):
        calls.append(request.method)
        if request.method == failed_method:
            raise httpx.ConnectError("SECRET", request=request)
        return httpx.Response(200, json=acquisition_payload(data))

    async with httpx.AsyncClient(
        base_url="http://backend", transport=httpx.MockTransport(handler)
    ) as client:
        with pytest.raises(RuntimeError, match="BACKEND_TRANSPORT_ERROR"):
            await BackendProductValuations(
                client, diagnostics=diagnostics, purpose=QuotePurpose.ORIGINAL_BID
            ).for_trade(SUBJECT.trade_id)
    assert calls == (["POST"] if failed_method == "POST" else ["POST", "GET"])
    assert diagnostics[0]["reason"] == "BACKEND_TRANSPORT_ERROR"
    assert "SECRET" not in json.dumps(diagnostics)


async def test_legacy_reader_without_purpose_only_reads_and_has_no_acquisition_claim():
    data = payload()
    calls = []
    async with command_client(None, data, calls) as client:
        observed = await BackendProductValuations(client).for_trade(SUBJECT.trade_id)
    assert [request.method for request in calls] == ["GET"]
    assert observed.quote_acquisition_usable is None
    assert observed.quote_acquisition_reason is None
    assert observed.monitoring_usable is True


@pytest.mark.parametrize("kind", ["BID", "LAST_TRADE"])
async def test_backend_payload_keeps_provenance_and_is_shared_by_both_rules(kind):
    calls = []
    data = payload(reference_price_type=kind)

    def handler(request):
        calls.append(request)
        assert request.method == "GET"
        return httpx.Response(200, json=data)

    diagnostics = []
    async with httpx.AsyncClient(
        base_url="http://backend", transport=httpx.MockTransport(handler)
    ) as client:
        reader = CycleProductValuations(BackendProductValuations(client, diagnostics=diagnostics))
        for rule in (RULE, replace(RULE, rule_key="CURRENT_STOP")):
            checked = await rule_price(
                subject=SUBJECT,
                rule=rule,
                products=reader,
                market_data=None,
                now=NOW,
                max_age_days=4,
            )
            if kind == "BID":
                assert checked.observation.value == valuation().reference_price
                assert checked.observation.context["price_type"] == "BID"
                assert (
                    checked.observation.context["observed_at"]
                    == valuation().quote_observed_at.isoformat()
                )
                assert checked.observation.context["execution_usable"] == "false"
                assert checked.observation.context["warning"] is None
            else:
                assert checked.reason == "WARRANT_RULE_BID_REQUIRED"
                assert checked.observation is None
    assert len(calls) == len(diagnostics) == 1
    assert diagnostics[0]["trade_id"] == str(SUBJECT.trade_id)


@pytest.mark.parametrize(
    ("code", "data", "reason"),
    [
        (503, {"detail": "SECRET"}, "BACKEND_HTTP_503"),
        (302, {}, "BACKEND_HTTP_302"),
        (200, {}, "BACKEND_VALUATION_SCHEMA_INVALID"),
        (200, {"wrong": "schema"}, "BACKEND_VALUATION_SCHEMA_INVALID"),
        (200, payload(trade_id=uuid4()), "BACKEND_TRADE_IDENTITY_MISMATCH"),
    ],
)
async def test_invalid_backend_response_never_becomes_a_price(code, data, reason):
    diagnostics = []
    async with httpx.AsyncClient(
        base_url="http://backend",
        transport=httpx.MockTransport(lambda r: httpx.Response(code, json=data)),
    ) as client:
        with pytest.raises(RuntimeError, match=reason):
            await BackendProductValuations(client, diagnostics=diagnostics).for_trade(
                SUBJECT.trade_id
            )
    assert diagnostics[0]["reason"] == reason
    assert "SECRET" not in json.dumps(diagnostics)


async def test_missing_position_remains_missing():
    async with httpx.AsyncClient(
        base_url="http://backend",
        transport=httpx.MockTransport(lambda r: httpx.Response(404)),
    ) as client:
        assert await BackendProductValuations(client).for_trade(SUBJECT.trade_id) is None


@pytest.mark.parametrize("data", [{"status": "not_ready"}, [], None])
async def test_readiness_failure_prevents_a_cycle(data):
    async with httpx.AsyncClient(
        base_url="http://backend",
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json=data)),
    ) as client:
        with pytest.raises(RuntimeError, match="BACKEND_NOT_READY"):
            await BackendProductValuations(client).check_ready()


async def test_transport_failure_has_bounded_diagnostic():
    def handler(request):
        raise httpx.ConnectError("SECRET", request=request)

    diagnostics = []
    async with httpx.AsyncClient(
        base_url="http://backend", transport=httpx.MockTransport(handler)
    ) as client:
        with pytest.raises(RuntimeError, match="BACKEND_NOT_READY"):
            await BackendProductValuations(client).check_ready()
        with pytest.raises(RuntimeError, match="BACKEND_TRANSPORT_ERROR"):
            await BackendProductValuations(client, diagnostics=diagnostics).for_trade(
                SUBJECT.trade_id
            )
    assert "SECRET" not in json.dumps(diagnostics)


@pytest.mark.parametrize(
    "url",
    [
        "ftp://backend",
        "http://user:secret@backend",
        "http://backend/api",
        "http://backend?token=x",
        "http://backend/#x",
        "",
    ],
)
def test_backend_origin_rejects_credentials_and_ambiguous_addresses(url):
    with pytest.raises(ValueError):
        backend_origin(url)


async def test_cli_backend_mode_uses_http_port_and_closes_resources(monkeypatch):
    container = SimpleNamespace(
        database=object(),
        eodhd=None,
        close=AsyncMock(),
    )
    monkeypatch.setattr(
        cli,
        "get_settings",
        lambda: SimpleNamespace(
            notification=SimpleNamespace(telegram=SimpleNamespace(enabled=False)),
            position_monitoring=SimpleNamespace(review_scope="INDICATIVE_ENTRY_V2"),
        ),
    )
    monkeypatch.setattr(cli.ApplicationContainer, "build", lambda s: container)
    monkeypatch.setattr(
        cli,
        "PositionQuoteAcquisitionService",
        lambda c: pytest.fail("isolated provider"),
    )
    runtime = SimpleNamespace(run=AsyncMock(return_value=result()))
    selected = []

    def build_runtime(**kwargs):
        selected.append(kwargs["products"])
        return runtime

    monkeypatch.setattr(cli, "build_position_monitoring_runtime", build_runtime)
    client = httpx.AsyncClient(
        base_url="http://backend",
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"status": "ready"})),
    )
    monkeypatch.setattr(cli.httpx, "AsyncClient", lambda **kwargs: client)
    assert await cli.run_once(allow_telegram=False, backend_url="http://backend") == result()
    assert isinstance(selected[0], BackendProductValuations)
    assert client.is_closed
    container.close.assert_awaited_once()
    runtime.run.assert_awaited_once()


def test_cli_detail_output_marks_cache_context_and_exposes_missing_reasons(monkeypatch, capsys):
    async def once(**kwargs):
        kwargs["quote_diagnostics"].append({"reason": "FRANKFURT_REQUEST_THROTTLED"})
        return result()

    monkeypatch.setattr(cli, "run_once", once)
    monkeypatch.setattr(
        "sys.argv",
        ["monitor", "--backend-url", "http://127.0.0.1:8000", "--include-rule-checks"],
    )
    cli.main()
    output = json.loads(capsys.readouterr().out)
    assert output["quote_context"] == "RUNNING_BACKEND"
    assert output["subject_errors"] == 0
    assert output["product_valuations"][0]["reason"] == "FRANKFURT_REQUEST_THROTTLED"
    assert output["rule_checks"] == []


@pytest.mark.parametrize("changed", [False, True])
async def test_remote_closed_day_pause_requires_same_stored_observation(changed):
    reason = "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE"
    observed = datetime(2026, 12, 23, 20, 45, tzinfo=UTC)
    retrieved = observed + timedelta(minutes=15)
    data = qualified_payload(
        selected_source="GETTEX_DELAYED",
        quote_provider=MarketDataProvider.GETTEX_DELAYED,
        quote_venue_mic="MUND",
        trading_status="UNKNOWN",
        source_selection_status="SELECTED",
        status=ProductValuationStatus.LAST_AVAILABLE,
        reason=reason,
        quote_observed_at=observed,
        quote_original_bid_at=None,
        quote_retrieved_at=retrieved,
    )
    acquired = acquisition_payload(
        data,
        purpose=QuotePurpose.INDICATIVE_RULE,
        status="UNSUITABLE",
        reason=reason,
        selected_source=None,
        listing_id=None,
        stored_bid_suitable=False,
        attempts=[
            {
                "source": "GETTEX_DELAYED",
                "listing_id": data["quote_listing_id"],
                "phase": "STORED",
                "status": "UNSUITABLE",
                "reasons": ["WARRANT_QUOTE_STALE"],
                "observed_at": data["quote_observed_at"],
                "retrieved_at": data["quote_retrieved_at"],
                "bid": data["bid"],
                "currency": data["currency"],
            }
        ],
    )
    if changed:
        data["bid"] = "0.25"
    calls = []
    async with command_client(acquired, data, calls) as client:
        value = await BackendProductValuations(
            client, purpose=QuotePurpose.INDICATIVE_RULE
        ).for_trade(SUBJECT.trade_id)
    assert value.monitoring_usable is False and value.quote_acquisition_usable is False
    assert value.reason == ("WARRANT_QUOTE_ACQUISITION_CHANGED" if changed else reason)
