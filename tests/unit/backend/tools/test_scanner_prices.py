"""Exercise Alpaca pagination, dates and CSV publication offline."""

import csv
import json
import runpy
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest

ROOT = Path(__file__).resolve().parents[4]
NOW = datetime(2026, 12, 3, 22, tzinfo=UTC)


def script():
    return runpy.run_path(str(ROOT / "scripts" / "scanner-prices.py"))


def test_http_auth_is_header_only_and_provider_errors_do_not_echo_response(monkeypatch):
    fetch = script()["fetch_page"]
    connection = Mock()
    constructor = Mock(return_value=connection)
    monkeypatch.setitem(fetch.__globals__, "HTTPSConnection", constructor)
    response = connection.getresponse.return_value
    response.status = 200
    response.read.return_value = b'{"bars":{},"next_page_token":null}'
    assert fetch({"symbols": "XLE,SPY"}, ("fake-id", "fake-secret"))["bars"] == {}
    constructor.assert_called_once_with("data.alpaca.markets", timeout=45)
    request = connection.request.call_args
    assert request.args == ("GET", "/v2/stocks/bars?symbols=XLE%2CSPY")
    assert request.kwargs["headers"]["APCA-API-SECRET-KEY"] == "fake-secret"
    assert request.kwargs["headers"]["APCA-API-KEY-ID"] == "fake-id"
    connection.close.assert_called_once()
    response.status = 403
    response.read.return_value = b"opaque server diagnostics fake-secret"
    with pytest.raises(ValueError, match=r"^Alpaca HTTP 403\.$"):
        fetch({}, ("fake-id", "fake-secret"))
    with pytest.raises(ValueError, match=r"^Ungültiges Format der Alpaca-Zugangsdaten\.$"):
        fetch({}, ("fake-id", "bad\nsecret"))


def inputs(folder, benchmark, size=1):
    (folder / "manifest.json").write_text(
        json.dumps({"as_of": "2026-11-30", "data_kind": "MARKET", "benchmark_symbol": benchmark})
    )
    (folder / "sessions.csv").write_text("date\n2026-11-27\n2026-11-30\n")
    header = "symbol,sector,name,valid_from,source,known_at\n"
    (folder / "members.csv").write_text(
        header
        + "".join(
            f"S{i},45,Fixture {i},2026-01-02,Mitgliederbeleg,2026-11-30T22:00:00Z\n"
            for i in range(size)
        )
    )


def bar(day):
    return {"t": f"2026-11-{day}T05:00:00Z", "o": 90, "h": 93, "l": 89, "c": 92, "v": 125}


def test_batches_all_500_members_plus_etfs_and_spy_and_reads_partial_pages(tmp_path):
    inputs(tmp_path, "SPY", 500)
    calls = []

    def page(params, credentials):
        assert credentials == ("fake-id", "fake-secret")
        assert params["currency"] == "USD" and params["asof"] == "2026-11-30"
        assert (params["feed"], params["adjustment"], params["timeframe"]) == (
            "sip",
            "split",
            "1Day",
        )
        assert params["start"] == "2026-11-27T00:00:00-05:00"
        calls.append(dict(params))
        symbols = params["symbols"].split(",")
        if "page_token" not in params:
            return {"bars": {symbols[0]: [bar(27)]}, "next_page_token": "next"}
        assert params["page_token"] == "next"
        return {"bars": {symbols[0]: [bar(30)], symbols[-1]: [bar(27)]}, "next_page_token": None}

    output = tmp_path / "prices.csv"
    counts, days = script()["export"](
        tmp_path, output, None, ("fake-id", "fake-secret"), fetch=page, clock=lambda: NOW
    )
    assert len(calls) == 12 and days == 2
    requested = [
        symbol
        for call in calls
        if "page_token" not in call
        for symbol in call["symbols"].split(",")
    ]
    assert len(set(requested)) == len(requested) == 512
    assert {
        "XLE",
        "XLB",
        "XLI",
        "XLY",
        "XLP",
        "XLV",
        "XLF",
        "XLK",
        "XLC",
        "XLU",
        "XLRE",
        "SPY",
    } <= set(requested)
    assert "SPX" not in counts and counts[requested[1]] == 0
    assert counts[requested[0]] == 2
    with output.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == sum(counts.values()) == 18
    assert {r["quality_status"] for r in rows} == {"UNKNOWN"}
    assert all("Alpaca" in r["source"] and r["known_at"] == NOW.isoformat() for r in rows)


def test_direct_index_preserves_separate_source_and_never_requests_spx_from_alpaca(tmp_path):
    inputs(tmp_path, "SPX")
    index = tmp_path / "index.csv"
    index.write_text(
        "symbol,date,open,high,low,close,source,known_at,quality_status\n"
        "SPX,2026-11-30,6000,6010,5980,6006,Indexexport,2026-12-01T09:00:00Z,VALID\n"
    )

    def page(params, _credentials):
        assert "SPY" not in params["symbols"] and "SPX" not in params["symbols"]
        return {"bars": {"XLE": [bar(30)]}, "next_page_token": None}

    output = tmp_path / "prices.csv"
    counts, _ = script()["export"](tmp_path, output, index, ("fake", "fake"), page, lambda: NOW)
    assert counts["SPX"] == 1 and "SPY" not in counts
    with output.open() as source:
        original = next(row for row in csv.DictReader(source) if row["symbol"] == "SPX")
    assert (original["source"], original["close"], original["quality_status"]) == (
        "Indexexport",
        "6006",
        "VALID",
    )
    assert original["known_at"] == "2026-12-01T09:00:00+00:00"
    with pytest.raises(ValueError, match="existiert"):
        script()["export"](tmp_path, output, index, ("fake", "fake"), page, lambda: NOW)


@pytest.mark.parametrize("failure", ["symbol", "duplicate", "intraday", "token", "http"])
def test_second_page_errors_leave_no_partial_output(tmp_path, failure):
    inputs(tmp_path, "SPY")

    def page(params, _credentials):
        if "page_token" not in params:
            return {"bars": {"S0": [bar(27)]}, "next_page_token": "once"}
        if failure == "http":
            raise ValueError("Alpaca HTTP 403.")
        if failure == "token":
            return {"bars": {}, "next_page_token": "once"}
        if failure == "duplicate":
            return {"bars": {"S0": [bar(27)]}}
        if failure == "intraday":
            return {"bars": {"S0": [{**bar(30), "t": "2026-11-30T21:00:00Z"}]}}
        return {"bars": {"UNREQUESTED": [bar(30)]}}

    output = tmp_path / "prices.csv"
    with pytest.raises(ValueError):
        script()["export"](tmp_path, output, None, ("fake", "fake"), page, lambda: NOW)
    assert not output.exists()


def test_rejects_unclosed_early_close_and_future_or_foreign_index_data(tmp_path):
    inputs(tmp_path, "SPX")
    with pytest.raises(ValueError, match="noch nicht abgeschlossen"):
        script()["universe"](tmp_path, datetime(2026, 11, 30, 18, tzinfo=UTC))
    with pytest.raises(ValueError, match="vorliegen"):
        script()["universe"](tmp_path, datetime(2026, 11, 29, 23, tzinfo=UTC))
    index = tmp_path / "index.csv"
    index.write_text(
        "symbol,date,open,high,low,close,source,known_at\n"
        "SPY,2026-11-30,100,100,100,100,Benchmark,2026-12-01T09:00:00Z\n"
    )
    with pytest.raises(ValueError, match="ausschließlich SPX"):
        script()["export"](
            tmp_path,
            tmp_path / "prices.csv",
            index,
            ("fake", "fake"),
            lambda *_: pytest.fail("unerwarteter Abruf"),
            lambda: NOW,
        )
