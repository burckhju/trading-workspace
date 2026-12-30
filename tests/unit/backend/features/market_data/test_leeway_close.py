"""Free-only Leeway close lane: synthetic payloads and private opt-in."""

import json
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from app.core.config.settings import LeewayCloseSettings
from app.features.market_data.service.leeway_close import (
    daily_symbols,
    session_close_due,
)
from app.providers.leeway.client import LeewayClient, LeewayError, parse_reference

ISIN = "DE000ZZZZZZ5"
CLOSE = datetime(2026, 12, 30, 13, tzinfo=UTC)
NOW = CLOSE + timedelta(minutes=20)
OBSERVED = CLOSE - timedelta(minutes=5)


def sample() -> dict:
    return {
        "code": f"{ISIN}.GETTEXD",
        "mic": "MUND",
        "currency": "EUR",
        "quotationType": "MONE",
        "delayed": True,
        "stale": False,
        "lastTrade": "0.51",
        "lastTradeTimestampMs": int(OBSERVED.timestamp() * 1000),
        "close": "99.99",  # possibly mid, explicitly not the last trade
        "quoteTimestampMs": int(CLOSE.timestamp() * 1000),
    }


def test_close_slot_only_reviewed_same_session_after_delay():
    assert session_close_due(NOW) == CLOSE
    assert session_close_due(NOW - timedelta(seconds=1)) is None
    assert session_close_due(datetime(2026, 12, 30, 21, 20, tzinfo=UTC)) == CLOSE
    assert session_close_due(datetime(2026, 12, 29, 21, 20, tzinfo=UTC)) == datetime(
        2026, 12, 29, 21, tzinfo=UTC
    )
    for dt in (
        datetime(2026, 12, 31, 21, 20, tzinfo=UTC),
        datetime(2027, 1, 1, 21, 20, tzinfo=UTC),
        datetime(2027, 1, 3, 21, 20, tzinfo=UTC),
        datetime(2028, 1, 4, 21, 20, tzinfo=UTC),
        datetime(2026, 12, 30, 14),
        datetime(2026, 12, 30, 23, 1, tzinfo=UTC),
    ):
        assert session_close_due(dt) is None


def test_exact_mic_currency_monetary_unit_and_original_trade_clock():
    ref = parse_reference(sample(), ISIN, CLOSE, NOW)
    assert ref is not None
    assert (ref.isin, ref.mic, ref.currency, ref.price) == (
        ISIN,
        "MUND",
        "EUR",
        Decimal("0.51"),
    )
    assert ref.observed_at == OBSERVED
    assert ref.retrieved_at == NOW
    for changes in (
        {"mic": None},
        {"mic": "XSTU"},
        {"currency": None},
        {"quotationType": "PERC"},
        {"code": "OTHER.GETTEXD"},
        {"stale": True},
        {"lastTrade": "NaN"},
        {"lastTrade": True},
        {"lastTradeTimestampMs": int((OBSERVED - timedelta(days=1)).timestamp() * 1000)},
        {"lastTradeTimestampMs": int((CLOSE + timedelta(seconds=1)).timestamp() * 1000)},
    ):
        assert parse_reference(sample() | changes, ISIN, CLOSE, NOW) is None
    with pytest.raises(LeewayError, match="DELAY_NOT_CONFIRMED"):
        parse_reference(sample() | {"delayed": False}, ISIN, CLOSE, NOW)
    missing = sample()
    del missing["delayed"]
    with pytest.raises(LeewayError, match="DELAY_NOT_CONFIRMED"):
        parse_reference(missing, ISIN, CLOSE, NOW)


@pytest.mark.asyncio
async def test_simple_rest_only_key_in_header_and_no_403_fallback():
    requests = []

    def respond(request):
        requests.append(request)
        assert request.url.path.endswith(f"/live/{ISIN}.GETTEXD")
        assert not request.url.params
        assert request.headers["x-api-key"] == "synthetic"
        assert "synthetic" not in str(request.url)
        return httpx.Response(403)

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
        with pytest.raises(LeewayError, match="HTTP_403"):
            await LeewayClient(http, "synthetic").closing_reference(ISIN, CLOSE)
    assert len(requests) == 1


def test_private_file_must_explicitly_confirm_free_rights_and_no_paid_access(
    tmp_path: Path,
):
    path = tmp_path / "private.json"
    settings = LeewayCloseSettings(authorization_file=str(path))
    assert not settings.configured
    flags = {
        "api_key": "synthetic",
        "free_derivatives_confirmed": True,
        "private_automated_use_and_retention_confirmed": True,
        "dedicated_no_paid_entitlement_or_credit_confirmed": True,
    }
    path.write_text(json.dumps(flags))
    path.chmod(0o644)
    assert not settings.configured
    path.chmod(0o600)
    assert settings.configured
    for field in list(flags)[1:]:
        path.write_text(json.dumps(flags | {field: "true"}))
        assert not settings.configured
    path.unlink()
    assert not settings.configured


def test_daily_limit_and_rotation():
    isins = {f"synthetic{i:02}" for i in range(41)}
    first = daily_symbols(isins, date(2026, 12, 29))
    second = daily_symbols(isins, date(2026, 12, 30))
    assert len(set(first)) == len(set(second)) == 40
    assert set(first) != set(second)
    assert set(first) | set(second) == isins
    assert daily_symbols(set(), date(2026, 12, 30)) == []
