"""Synthetic provider and UI-only boundaries; no live provider call."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest

from app.core.config.settings import SparceroSettings
from app.features.market_data.service.sparcero_refresh import current_slot
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductValuationStatus,
)
from app.features.position_monitoring.service.sparcero_valuation import (
    DisplayProductValuations,
    reference_value,
    with_sparcero_reference,
)
from app.providers.sparcero.client import (
    SparceroClient,
    SparceroError,
    parse_history,
    parse_latest,
    valid_isin,
)

ISIN = "DE000ZZZZZZ5"
SECOND = "DE000ZZZZZY8"
NOW = datetime(2026, 12, 28, 12, tzinfo=UTC)
TRADE_TIME = NOW - timedelta(minutes=45)


def test_exact_isin_currency_and_original_clock():
    good = {"p": Decimal("0.51000000"), "t": TRADE_TIME.timestamp()}
    data = {
        ISIN: {
            "XSTU": {"EUR": good, "USD": {**good, "p": -1}},
            "XMUN": {"EUR": {**good, "t": NOW.timestamp() + 1}},
            "OTHER": {"EUR": good},
            "XFRA": {"EUR": {**good, "unit": "percent"}},
        },
        SECOND: {"XSTU": {"EUR": good}},
    }
    values = parse_latest(data, {ISIN}, NOW)
    assert len(values) == 1
    p = values[0]
    assert p.isin == ISIN and p.venue_mic == "XSTU" and p.currency == "EUR"
    assert p.price == Decimal("0.51") and p.observed_at == TRADE_TIME and p.retrieved_at == NOW
    assert p.price_kind == "LAST_TRADE"
    assert valid_isin(ISIN) and not valid_isin(ISIN[:-1] + "8")
    for value in ("NaN", "Infinity", 0, True, 1e40, "0.00000000001"):
        assert not parse_latest({ISIN: {"XSTU": {"EUR": {**good, "p": value}}}}, {ISIN}, NOW)


def test_historical_close_requires_actual_time_volume_trade_and_completed_day():
    old = datetime(2026, 12, 23, 18, tzinfo=UTC)
    raw = {"c": 0.62, "ct": old.timestamp(), "n": 2}
    data = {
        "EUR": {
            "2026-12-23": raw,
            "2026-12-24": {**raw, "n": 0},
            "2026-12-22": {**raw, "ct": (old - timedelta(days=1)).timestamp(), "incomplete": True},
            "2026-12-28": {**raw, "ct": TRADE_TIME.timestamp()},
        }
    }
    values = parse_history(data, ISIN, "XSTU", NOW, date(2026, 12, 20), date(2026, 12, 27))
    assert len(values) == 1 and values[0].observed_at == old
    assert values[0].price_kind == "PREVIOUS_CLOSE"


@pytest.mark.asyncio
async def test_batch_auth_in_header_only_and_missing_records():
    requests = []

    def respond(request):
        requests.append(request)
        assert request.url.params["isins"] == f"{ISIN},{SECOND}"
        assert request.headers["Authorization"] == "Bearer synthetic"
        assert "synthetic" not in str(request.url)
        return httpx.Response(
            200,
            json={
                ISIN: {
                    "XSTU": {
                        "EUR": {
                            "p": "0.51",
                            "t": (datetime.now(UTC) - timedelta(minutes=20)).timestamp(),
                        }
                    }
                }
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
        result = await SparceroClient(http, "synthetic").latest([ISIN, SECOND])
    assert len(requests) == 1 and len(result) == 1 and result[0].isin == ISIN


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [401, 403, 429, 503])
async def test_failures_are_distinct_and_not_retried(code):
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(code, content=b"unexpected secret details")

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
        with pytest.raises(SparceroError, match=f"HTTP_{code}"):
            await SparceroClient(http, "synthetic").latest([ISIN])
    assert len(requests) == 1


def test_schedule_is_berlin_dst_and_never_replays_past_slot():
    assert current_slot(datetime(2026, 12, 28, 8, 59, tzinfo=UTC)) is None
    assert current_slot(datetime(2026, 12, 28, 9, 1, tzinfo=UTC)) == (date(2026, 12, 28), 1)
    assert current_slot(datetime(2026, 12, 28, 16, 31, tzinfo=UTC)) == (date(2026, 12, 28), 2)
    assert current_slot(datetime(2026, 7, 6, 8, 1, tzinfo=UTC)) == (date(2026, 7, 6), 1)
    assert current_slot(datetime(2026, 12, 27, 18, tzinfo=UTC)) is None


def test_key_file_opt_in_rejects_world_readable_and_symlink(tmp_path):
    path = tmp_path / "key"
    settings = SparceroSettings(key_file=str(path))
    assert not settings.configured
    path.write_text("synthetic\n")
    path.chmod(0o644)
    assert not settings.configured
    path.chmod(0o600)
    assert settings.configured and settings.resolve_key().get_secret_value() == "synthetic"
    link = tmp_path / "link"
    link.symlink_to(path)
    assert not SparceroSettings(key_file=str(link)).configured
    path.unlink()
    assert not settings.configured


def _base(status=ProductValuationStatus.UNAVAILABLE):
    pos = SimpleNamespace(open_quantity=10, cost_basis=Decimal(4), product_id=uuid4())
    basis = SimpleNamespace(position=pos, currency_status="KNOWN", cost_basis_currency="EUR")
    return ProductPositionValuation(
        uuid4(), uuid4(), status, "NO_VERIFIED_QUOTE_SOURCE", position_basis=basis
    )


def test_indicative_pnl_does_not_make_trade_execution_or_monitoring_usable():
    observation = SimpleNamespace(
        price=Decimal("0.51"),
        price_kind="LAST_TRADE",
        currency="EUR",
        venue_mic="XSTU",
        isin=ISIN,
        observed_at=TRADE_TIME,
        retrieved_at=NOW,
    )
    value = reference_value(_base(), observation, NOW)
    assert value.status == ProductValuationStatus.INDICATIVE
    assert value.analysis_market_value == Decimal("5.10")
    assert value.analysis_unrealized_gross_pnl == Decimal("1.10")
    assert not (value.valuation_usable or value.execution_usable or value.monitoring_usable)
    assert value.bid is None and value.ask is None and value.quote_listing_id is None
    assert value.reference_price_type == "LAST_TRADE" and value.quote_original_bid_at is None
    assert value.quote_observed_at == TRADE_TIME and value.quote_age_seconds == 2700
    assert value.selected_source == "SPARCERO" and value.quote_provider is None


@pytest.mark.asyncio
async def test_display_only_never_replaces_existing_price_or_queries_when_disabled():
    base = _base(ProductValuationStatus.AVAILABLE)
    from dataclasses import replace

    base = replace(base, valuation_usable=True)
    database = SimpleNamespace(
        session_context=AsyncMock(side_effect=AssertionError("No storage read expected"))
    )
    source = SimpleNamespace(for_trade=AsyncMock(return_value=base))
    assert await with_sparcero_reference(database, base) is base
    assert (
        await DisplayProductValuations(source, database, enabled=False).for_trade(base.trade_id)
        is base
    )
    database.session_context.assert_not_called()


@pytest.mark.asyncio
async def test_display_reference_cannot_satisfy_warrant_rule_even_if_reader_miswired():
    from app.features.position_monitoring.service.rule_prices import rule_price
    from app.features.trade_position.domain.price_binding import PriceBasis

    base = _base()
    observation = SimpleNamespace(
        price=Decimal("0.51"),
        price_kind="LAST_TRADE",
        currency="EUR",
        venue_mic="XSTU",
        isin=ISIN,
        observed_at=TRADE_TIME,
        retrieved_at=NOW,
    )
    shown = reference_value(base, observation, NOW)
    subject = SimpleNamespace(
        warrant_id=base.position_basis.position.product_id, trade_id=base.trade_id
    )
    rule = SimpleNamespace(
        binding_issue=None,
        price_binding=SimpleNamespace(basis=PriceBasis.WARRANT, instrument_id=subject.warrant_id),
    )
    result = await rule_price(
        subject=subject,
        rule=rule,
        market_data=None,
        products=SimpleNamespace(for_trade=AsyncMock(return_value=shown)),
        now=NOW,
        max_age_days=4,
    )
    assert result.status == "MISSING" and result.observation is None


def test_local_setup_helper_writes_only_private_key_not_compose(tmp_path, monkeypatch, capsys):
    import importlib.util
    import json
    import os
    from pathlib import Path

    root = Path(__file__).resolve().parents[5]
    module_file = root / "scripts/configure-sparcero-linux.py"
    spec = importlib.util.spec_from_file_location("configure_sparcero_linux", module_file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def docker(*args):
        if args[0] == "inspect":
            return json.dumps(
                [
                    {
                        "Type": "bind",
                        "Destination": module.TARGET,
                        "Source": str(tmp_path),
                        "RW": False,
                    }
                ]
            )
        if args[-1] == "-u":
            return str(os.geteuid())
        if args[-1] == "-g":
            return str(os.getegid())
        if "key_file" in args[-1]:
            return f"{module.TARGET}/{module.NAME}"
        return "OK"

    monkeypatch.setattr(module, "docker", docker)
    monkeypatch.setattr(module.getpass, "getpass", lambda _: "synthetic-private-key")
    module.main()
    keyfile = tmp_path / module.NAME
    assert keyfile.read_text() == "synthetic-private-key\n"
    assert keyfile.stat().st_mode & 0o777 == 0o600
    assert list(tmp_path.iterdir()) == [keyfile]
    assert "synthetic-private-key" not in capsys.readouterr().out
