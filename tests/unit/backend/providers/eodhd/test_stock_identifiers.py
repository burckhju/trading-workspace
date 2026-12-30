"""No provider requests. Cover sparse catalogs, alternatives and unbound EOD data."""

import asyncio
from datetime import date, timedelta
from decimal import Decimal

import pytest
from tests.unit.backend.providers.eodhd.test_stock_catalog import catalog, stock

from app.features.market_data.service.errors import (
    MarketDataBudgetExhaustedError,
    MarketDataInvalidResponseError,
)
from app.providers.eodhd.stock_identifiers import parse_identifiers

ISIN = "US0000000001"
SEARCH = f"/search/{ISIN}"
MAPPING = "/id-mapping"
XETRA = "/exchange-symbol-list/XETRA"
EXCHANGES = [
    {"Code": "XETRA", "OperatingMIC": "XETR"},
    {"Code": "US", "OperatingMIC": "XNAS, XNYS"},
    {"Code": "SW", "OperatingMIC": "XSWX"},
]


def page(*symbols, isin=ISIN):
    return {
        "meta": {"limit": 1000, "offset": 0, "total": len(symbols)},
        "links": {"next": None},
        "data": [{"isin": isin, "symbol": symbol} for symbol in symbols],
    }


def setup_catalog():
    adapter, client, data = catalog(exchanges=EXCHANGES)
    # Binary-exact refill increments keep the fake monotonic clock advancing.
    adapter._rate_limiter.requests_per_second = 8
    data[XETRA] = [stock(Code="ABC", Exchange="XETRA", Currency="EUR", Isin=None)]
    data[SEARCH] = [{"Code": "EXAMPLE", "Exchange": "US", "ISIN": ISIN}]
    data[MAPPING] = page("EXAMPLE.US", "ABC.XETRA")
    data["/exchange-symbol-list/NYSE"] = []
    return adapter, client, data


async def lookup(adapter, isin=ISIN):
    return await adapter.stock_catalog.discover_with_search(
        isin=isin, currency="EUR", mic="XETR", current_venue_only=True, allow_identifiers=True
    )


@pytest.mark.asyncio
async def test_exact_isin_on_other_venue_can_recover_locally_only_with_concordant_id_and_catalog():
    adapter, client, _ = setup_catalog()
    results = await asyncio.gather(*(lookup(adapter) for _ in range(5)))
    for result in results:
        assert result.search_reason == "EODHD_SEARCH_OTHER_VENUES_ONLY"
        assert result.id_mapping_reason == "EODHD_ID_MAPPING_VERIFIED"
        proof = result.identity
        assert proof.item.provider_symbol == "ABC"
        assert proof.mic == "XETR" and proof.item.currency == "EUR"
        assert proof.source == "EODHD_ID_MAPPING_AND_CATALOG"
        assert proof.search_endpoint == f"/id-mapping?filter[isin]={ISIN}"
    assert [c.args[0] for c in client.get_json.await_args_list] == [
        "/exchanges-list/",
        XETRA,
        SEARCH,
        MAPPING,
    ]
    assert client.get_json.await_args.kwargs["params"] == {
        "filter[isin]": ISIN,
        "page[limit]": 1000,
        "page[offset]": 0,
    }
    assert await adapter._budget.usage() == 4


@pytest.mark.asyncio
async def test_id_cache_separates_isins_retries_invalid_pages_and_expires_negative_proof():
    adapter, client, data = setup_catalog()
    data[SEARCH] = []
    data[MAPPING] = page("EXAMPLE.US")
    for _ in range(2):
        result = await lookup(adapter)
        assert not result.identity
        assert result.search_reason == "EODHD_SEARCH_ISIN_NOT_FOUND"
        assert result.id_mapping_reason == "EODHD_ID_MAPPING_OTHER_VENUES_ONLY"
    assert client.get_json.await_count == 4
    other = "US0000000002"
    data[f"/search/{other}"] = [{"Code": "ABC", "Exchange": "XETRA", "ISIN": None}]
    data[MAPPING] = page("ABC.XETRA")
    result = await lookup(adapter, other)
    assert result.search_reason == "EODHD_SEARCH_ISIN_MISSING"
    assert result.id_mapping_reason == "EODHD_ID_MAPPING_CONFLICT"
    data[MAPPING] = page("ABC.XETRA", isin=other)
    assert (await lookup(adapter, other)).identity.item.isin == other
    assert client.get_json.await_count == 7
    data[MAPPING] = page("ABC.XETRA")
    adapter._clock.mono += 86400
    adapter._clock.now += timedelta(days=1)
    assert (await lookup(adapter)).identity.item.isin == ISIN
    assert client.get_json.await_count == 11


@pytest.mark.parametrize(
    "change",
    [
        {"meta": {"total": 2, "offset": 0, "limit": 1000}},
        {"meta": {"total": True, "offset": 0, "limit": 1000}},
        {"meta": {"total": 1, "offset": 1, "limit": 1000}},
        {"links": {"next": "https://example.invalid/?api_token=secret"}},
        {"links": {}},
        {"data": [{"symbol": "ABC.XETRA", "isin": None}]},
        {"data": [{"symbol": "../ABC.XETRA", "isin": ISIN}]},
        {"data": [{"symbol": "ABC", "isin": ISIN}]},
    ],
)
def test_incomplete_or_conflicting_id_response_never_validates(change):
    parsed = parse_identifiers({**page("ABC.XETRA"), **change}, ISIN)
    assert parsed.issue and not parsed.symbols and "secret" not in repr(parsed)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "conflict",
    ["multiple", "other", "wrong_isin", "wrong_stock", "currency", "missing", "search"],
)
async def test_symbol_on_current_venue_requires_complete_proof(conflict):
    adapter, _, data = setup_catalog()
    if conflict == "multiple":
        data[MAPPING] = page("ABC.XETRA", "XYZ.XETRA")
    elif conflict == "other":
        data[MAPPING] = page("ABC.US")
    elif conflict == "search":
        data[SEARCH].append({"Code": "ABC", "Exchange": "XETRA", "ISIN": "US0000000002"})
    else:
        data[XETRA][0].update(
            {
                "wrong_isin": {"Isin": "US0000000002"},
                "wrong_stock": {"Type": "ETF"},
                "currency": {"Currency": "USD"},
                "missing": {"Code": "NOTABC"},
            }[conflict]
        )
    result = await lookup(adapter)
    assert not result.identity
    assert result.id_mapping_reason != "EODHD_ID_MAPPING_VERIFIED"


@pytest.mark.asyncio
async def test_budget_and_contradictions_prevent_fallback():
    adapter, client, data = setup_catalog()
    data[SEARCH] = [{"Code": "OTHER", "Exchange": "XETRA", "ISIN": ISIN, "Type": "ETF"}]
    assert not (await lookup(adapter)).identity
    assert client.get_json.await_count == 3
    adapter, client, _ = setup_catalog()
    adapter._budget.configured_budget = 3
    adapter._budget.safety_reserve_percent = 0
    with pytest.raises(MarketDataBudgetExhaustedError):
        await lookup(adapter)
    assert client.get_json.await_count == 3


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("isin", "code", "label", "currency", "expected"),
    [
        (ISIN, "US", "NASDAQ", "USD", "XNAS"),
        (ISIN, "US", "NYSE", "USD", "XNYS"),
        ("DE0000000001", "XETRA", "XETRA", "EUR", "XETR"),
        ("CH0000000001", "SW", "SW", "CHF", "XSWX"),
    ],
)
async def test_separate_daily_reference_by_isin(isin, code, label, currency, expected):
    adapter, client, data = setup_catalog()
    data["/exchange-symbol-list/NASDAQ"] = []
    data[f"/exchange-symbol-list/{label}"] = [
        stock(Isin=isin, Code="ONE", Exchange=label, Currency=currency)
    ]
    proof = await adapter.stock_catalog.display_identity(isin)
    assert proof.mic == expected and proof.item.currency == currency
    path = f"/eod/ONE.{code}"
    data[path] = [
        {"date": "2026-08-04", "open": 1, "high": 4, "low": 1, "close": "3.05"},
        {"date": "2026-08-03", "open": 1, "high": 4, "low": 1, "close": 2},
    ]
    first = await adapter.display_close(proof)
    assert first == (date(2026, 8, 4), Decimal("3.05"), adapter._clock.utcnow())
    assert client.get_json.await_args.args[0] == path
    assert client.get_json.await_args.kwargs["params"]["to"] == "2026-08-04"
    count = client.get_json.await_count
    adapter._clock.now += timedelta(hours=1)
    adapter._clock.mono += 3600
    assert await adapter.display_close(proof) == first
    assert client.get_json.await_count == count


@pytest.mark.asyncio
@pytest.mark.parametrize("sparse", [True, False])
async def test_cross_market_us_symbol_never_resolves_twice(sparse):
    adapter, _, data = setup_catalog()
    if sparse:
        data["/exchange-symbol-list/NASDAQ"][0]["Isin"] = None
    data["/exchange-symbol-list/NYSE"] = [stock(Exchange="NYSE", Isin=None)]
    assert await adapter.stock_catalog.display_identity(ISIN) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["today", "weekend", "negative", "duplicate", "mismatch"])
async def test_invalid_or_unfinished_daily_reference_is_not_a_display_price(case):
    adapter, _, data = setup_catalog()
    proof = await adapter.stock_catalog.display_identity(ISIN)
    row = {"date": "2026-08-04", "open": 1, "high": 4, "low": 1, "close": 2}
    row.update(
        {
            "today": {"date": "2026-08-05"},
            "weekend": {"date": "2026-08-02"},
            "negative": {"close": -1},
            "duplicate": {},
            "mismatch": {"close": 8},
        }[case]
    )
    data["/eod/EXAMPLE.US"] = [row] * (2 if case == "duplicate" else 1)
    with pytest.raises(MarketDataInvalidResponseError):
        await adapter.display_close(proof)
