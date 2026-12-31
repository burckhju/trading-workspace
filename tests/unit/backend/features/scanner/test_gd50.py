from datetime import UTC, date, datetime
from decimal import Decimal
from io import BytesIO
from zipfile import ZipFile

import pytest

from app.features.scanner.gd50 import METHOD_VERSION, screen_gd50
from app.features.scanner.gd50_collect import (
    catalog_identity,
    latest_ready_session,
    normalize_history,
    sessions_for,
)
from app.features.scanner.gd50_holdings import parse_holdings
from app.features.scanner.inputs import ScannerInput
from app.features.scanner.template import synthetic_template


def snapshot():
    raw = synthetic_template().model_dump(mode="json", exclude_none=True)
    for sector in raw["sectors"]:
        sector.update(
            membership_as_of=raw["as_of"],
            membership_source="synthetic holdings",
            expected_members=int(sector["sector"] in {"10", "15"}),
        )
    for series in raw["prices"]:
        for bar in series["closes"]:
            bar["adjusted_close"] = bar["close"]
        if series["symbol"] == "DEMO-A":
            closes = [100] * 200 + [115] * 25 + [90] * 22 + [102, 110, 111, 112, 113]
            for bar, price in zip(series["closes"], closes, strict=True):
                bar.update(open=str(price), high=str(price), low=str(price), close=str(price))
    return raw


def test_recovery_signal_and_chart_exact_prices_and_no_handoff():
    data = ScannerInput.model_validate(snapshot())
    result = screen_gd50(data)
    assert result["model_version"] == METHOD_VERSION
    assert result["stocks"] == []
    gd = result["gd50"]
    assert len(gd["sectors"]) == 11 and gd["complete"]
    stock = next(s for s in gd["stocks"] if s["symbol"] == "DEMO-A")
    assert stock["status"] == "RECOVERY"
    assert stock["close"] == "113" and stock["low"] == "90"
    assert stock["signal_date"] in [d.isoformat() for d in data.sessions[-5:]]
    assert Decimal(stock["signal_close"]) > Decimal(stock["signal_gd50"])
    assert len(stock["chart"]) == 80 and stock["chart"][-1]["close"] == "113"
    assert stock["chart"][-1]["gd50"] == stock["gd50"]


def test_missing_adjusted_sector_never_uses_raw_close_and_stock_gap_blocks():
    raw = snapshot()
    series = next(s for s in raw["prices"] if s["symbol"] == "XLE")
    del series["closes"][-1]["adjusted_close"]
    other = next(s for s in raw["prices"] if s["symbol"] == "DEMO-B")
    other["closes"][-7]["quality_status"] = "UNKNOWN"
    gd = screen_gd50(ScannerInput.model_validate(raw))["gd50"]
    assert not gd["complete"]
    xle = next(s for s in gd["sectors"] if s["etf"] == "XLE")
    assert xle["return_20"] is None and not xle["selected"]
    assert not any(s["symbol"] == "DEMO-A" for s in gd["stocks"])
    assert next(s for s in gd["stocks"] if s["symbol"] == "DEMO-B")["status"] == "NOT_EVALUABLE"


def test_failed_cross_not_signal_and_unproven_membership_partial():
    raw = snapshot()
    stock = next(s for s in raw["prices"] if s["symbol"] == "DEMO-A")
    stock["closes"][-1].update(open="80", high="80", low="80", close="80")
    raw["sectors"][0]["expected_members"] = 2
    gd = screen_gd50(ScannerInput.model_validate(raw))["gd50"]
    assert not gd["complete"]
    assert next(s for s in gd["stocks"] if s["symbol"] == "DEMO-A")["status"] == "NO_SIGNAL"


def test_split_normalization_and_dividend_adjusted_close_separate():
    days = [date(2026, 12, 29), date(2026, 12, 30)]
    rows = [
        {
            "date": str(days[0]),
            "open": 100,
            "high": 100,
            "low": 100,
            "close": 100,
            "adjusted_close": 48,
            "volume": 2000,
        },
        {
            "date": str(days[1]),
            "open": 50,
            "high": 50,
            "low": 50,
            "close": 50,
            "adjusted_close": 50,
            "volume": 4000,
        },
    ]
    prices = normalize_history(rows, [{"date": str(days[1]), "split": "2.0/1.0"}], days)
    assert prices[0].close == prices[1].close == Decimal(50)
    assert prices[0].adjusted_close == Decimal(48)
    with pytest.raises(ValueError):
        normalize_history(rows, [{"date": str(days[1]), "split": "0/1"}], days)
    with pytest.raises(ValueError):
        normalize_history([*rows, rows[1]], [], days)


def test_catalog_requires_exact_identity_currency_type_and_no_ambiguity():
    row = {
        "Code": "TEST",
        "Isin": "US0378331005",
        "Currency": "USD",
        "Type": "Common Stock",
    }
    assert catalog_identity([row], "TEST", "037833100", fund=False) == "TEST"
    assert catalog_identity([row, row], "TEST", "037833100", fund=False) is None
    assert catalog_identity([row], "TEST", "US0378331005", fund=True) is None
    assert catalog_identity([row], "TEST", "037833101", fund=False) is None


def test_calendar_excludes_in_progress_session_and_new_year_gap():
    with pytest.raises(ValueError):
        sessions_for(date(2026, 12, 31), datetime(2026, 12, 31, 21, 1, tzinfo=UTC))
    dates = sessions_for(date(2027, 1, 4), datetime(2027, 1, 5, 6, tzinfo=UTC))
    assert dates[-2:] == [date(2026, 12, 31), date(2027, 1, 4)]
    assert latest_ready_session(datetime(2026, 12, 31, 21, 1, tzinfo=UTC)) == date(2026, 12, 30)


def test_local_holdings_xlsx_only_real_equity_rows_and_unknown_counts():
    strings = [
        "Fund Name:",
        "Testfonds",
        "Ticker Symbol:",
        "XLE",
        "Holdings:",
        "As of 30-Dec-2026",
        "Name",
        "Ticker",
        "Identifier",
        "Weight",
        "Local Currency",
        "Test Aktie",
        "DEMO",
        "037833100",
        "USD",
        "US DOLLAR",
        "-",
        "Unbekannt",
    ]
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'

    def cell(col, row, idx):
        return f'<c r="{col}{row}" t="s"><v>{idx}</v></c>'

    def line(n, cells):
        return f'<row r="{n}">' + "".join(cell(c, n, i) for c, i in cells) + "</row>"

    raw = BytesIO()
    with ZipFile(raw, "w") as archive:
        archive.writestr(
            "xl/sharedStrings.xml",
            f"<sst {ns}>" + "".join(f"<si><t>{s}</t></si>" for s in strings) + "</sst>",
        )
        sheet = [
            line(1, [("A", 0), ("B", 1)]),
            line(2, [("A", 2), ("B", 3)]),
            line(3, [("A", 4), ("B", 5)]),
            line(5, [("A", 6), ("B", 7), ("C", 8), ("E", 9), ("H", 10)]),
            line(6, [("A", 11), ("B", 12), ("C", 13), ("H", 14)]).replace(
                "</row>", '<c r="E6"><v>90</v></c></row>'
            ),
            line(7, [("A", 15), ("B", 16), ("H", 14)]).replace(
                "</row>", '<c r="E7"><v>5</v></c></row>'
            ),
            line(8, [("A", 17), ("B", 16), ("H", 14)]).replace(
                "</row>", '<c r="E8"><v>5</v></c></row>'
            ),
        ]
        archive.writestr(
            "xl/worksheets/sheet1.xml",
            f"<worksheet {ns}><sheetData>" + "".join(sheet) + "</sheetData></worksheet>",
        )
    parsed = parse_holdings(raw.getvalue())
    assert parsed.etf == "XLE" and parsed.as_of == date(2026, 12, 30)
    assert [m.symbol for m in parsed.members] == ["DEMO"]
    assert parsed.unknown_rows == 1
    with pytest.raises(ValueError):
        parse_holdings(b"not a workbook")


def test_collect_only_selected_sectors_with_dated_originals(monkeypatch):
    import asyncio

    from app.features.market.service.sector_proposals import SECTOR_PROPOSALS
    from app.features.scanner.gd50_collect import Collect
    from app.features.scanner.gd50_holdings import Holding, Holdings
    from app.features.scanner.inputs import Bar, PriceSeries

    now = datetime(2026, 12, 31, 12, tzinfo=UTC)
    monkeypatch.setattr("app.features.scanner.gd50_collect.utc_now", lambda: now)
    status = {}
    collector = Collect.__new__(Collect)
    collector.status = status
    catalog = [
        {"Code": p.ticker, "Isin": p.isin, "Currency": "USD", "Type": "ETF"}
        for p in SECTOR_PROPOSALS
    ]
    catalog.extend(
        [
            {"Code": "SPY", "Isin": "US78462F1030", "Currency": "USD", "Type": "ETF"},
            {
                "Code": "DEMO",
                "Isin": "US0378331005",
                "Currency": "USD",
                "Type": "Common Stock",
            },
            {
                "Code": "OTHER",
                "Isin": "US0378331005",
                "Currency": "USD",
                "Type": "Common Stock",
            },
        ]
    )
    calls = []

    async def request(path, params):
        calls.append(path)
        assert path == "/exchange-symbol-list/US" and params == {"fmt": "json"}
        return catalog

    async def history(symbol, code, sessions):
        calls.append(code)
        return PriceSeries(
            symbol=symbol,
            known_at=now,
            source="Synthetische Prüfung",
            closes=[
                Bar(
                    date=day,
                    open=100,
                    high=100,
                    low=100,
                    close=100,
                    adjusted_close=100 + i if symbol == "XLE" else 100,
                    quality_status="VALID",
                )
                for i, day in enumerate(sessions)
            ],
        )

    monkeypatch.setattr(collector, "request", request)
    monkeypatch.setattr(collector, "history", history)
    originals = [
        Holdings(
            "XLE",
            "10",
            date(2026, 12, 30),
            "a" * 64,
            (
                Holding("Test Aktie", "DEMO", "037833100"),
                Holding("Nicht auflösbar", "GAP", "123456789"),
            ),
            1,
        ),
        Holdings(
            "XLK",
            "45",
            date(2026, 12, 30),
            "b" * 64,
            (Holding("Nicht positiv", "OTHER", "037833100"),),
            0,
        ),
    ]
    snapshot_data = asyncio.run(collector.collect(originals, "Synthetischer Import"))
    assert [member.symbol for member in snapshot_data.members] == ["DEMO", "GAP"]
    assert "OTHER" not in calls
    assert "GAP" not in calls
    assert status["selected_sectors"] == ["XLE"] and status["processed"] == 2
    result = screen_gd50(snapshot_data)["gd50"]
    xle = next(row for row in result["sectors"] if row["etf"] == "XLE")
    assert xle["expected"] == 3 and xle["checked"] == 1
    assert not result["complete"]
    gap = next(row for row in result["stocks"] if row["symbol"] == "GAP")
    assert gap["reason"] == "EODHD-Identität nicht eindeutig."
    calls.clear()
    preview = asyncio.run(collector.collect([], "Sektorvorschau", date(2026, 12, 30)))
    assert not preview.members and "DEMO" not in calls
    assert len(preview.prices) == 12
    calls.clear()
    again = asyncio.run(
        collector.collect(originals, "Synthetischer Import", date(2026, 12, 30), preview.prices)
    )
    assert calls == ["/exchange-symbol-list/US", "DEMO"]
    assert len(again.prices) == 13


def test_reserved_collection_provenance_cannot_be_forged_in_import():
    import json
    from fastapi import HTTPException
    from app.features.scanner.api import _decode_input

    data = snapshot()
    data["source"] = "GD50 · EODHD Sektoren · 2026-11-30"
    with pytest.raises(HTTPException) as exc:
        _decode_input(bytearray(json.dumps(data).encode()))
    assert exc.value.status_code == 422
