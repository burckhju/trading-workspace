"""Public documented Sparcero post-trade API. No provider quote interface."""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

import httpx

BASE_URL = "https://mifid.sparcero.com/api/1.0/cgi/"
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
BATCH_SIZE = 100


@dataclass(frozen=True, slots=True)
class TradePrice:
    isin: str
    venue_mic: str
    currency: str
    price: Decimal
    observed_at: datetime
    retrieved_at: datetime
    price_kind: Literal["LAST_TRADE", "PREVIOUS_CLOSE"]


class SparceroError(Exception):
    def __init__(self, status: str) -> None:
        super().__init__(status)
        self.status = status


def valid_isin(value: str) -> bool:
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", value):
        return False
    digits = "".join(c if c.isdigit() else str(ord(c) - 55) for c in value)
    values = [int(c) * (2 if i % 2 else 1) for i, c in enumerate(reversed(digits))]
    return sum(v - 9 if v > 9 else v for v in values) % 10 == 0


def _price(
    isin: str,
    mic: str,
    currency: str,
    raw: Any,
    retrieved: datetime,
    *,
    kind: Literal["LAST_TRADE", "PREVIOUS_CLOSE"],
) -> TradePrice | None:
    if (
        not valid_isin(isin)
        or not re.fullmatch(r"[A-Z0-9]{4}", mic)
        or not re.fullmatch(r"[A-Z]{3}", currency)
    ):
        return None
    if not isinstance(raw, dict) or raw.get("unit") is not None or raw.get("offBook"):
        return None
    try:
        p, t = ("p", "t") if kind == "LAST_TRADE" else ("c", "ct")
        if isinstance(raw.get(p), bool) or isinstance(raw.get(t), bool):
            return None
        value = Decimal(str(raw[p]))
        timestamp = Decimal(str(raw[t]))
        if (
            not value.is_finite()
            or not timestamp.is_finite()
            or not Decimal("0.0000000001") <= value < Decimal("100000000000000")
        ):
            return None
        if value.quantize(Decimal("0.0000000001")) != value:
            return None
        observed = datetime.fromtimestamp(float(timestamp), UTC)
    except (InvalidOperation, ValueError, TypeError, KeyError, OverflowError, OSError):
        return None
    if observed > retrieved or observed < datetime(2025, 1, 1, tzinfo=UTC):
        return None
    return TradePrice(isin, mic, currency, value, observed, retrieved, kind)


def parse_latest(data: Any, requested: set[str], retrieved: datetime) -> list[TradePrice]:
    if not isinstance(data, dict):
        raise SparceroError("INVALID_RESPONSE")
    prices = []
    for isin, venues in data.items():
        if isin not in requested or not isinstance(venues, dict):
            continue
        for mic, currencies in venues.items():
            if not isinstance(currencies, dict):
                continue
            for currency, raw in currencies.items():
                price = _price(isin, mic, currency, raw, retrieved, kind="LAST_TRADE")
                if price is not None:
                    prices.append(price)
    return prices


def parse_history(
    data: Any, isin: str, mic: str, retrieved: datetime, start: date, end: date
) -> list[TradePrice]:
    if not isinstance(data, dict):
        raise SparceroError("INVALID_RESPONSE")
    found = []
    for currency, days in data.items():
        if not isinstance(days, dict):
            continue
        for day, raw in days.items():
            try:
                session = date.fromisoformat(day)
            except (TypeError, ValueError):
                continue
            if (
                not start <= session <= end
                or not isinstance(raw, dict)
                or raw.get("incomplete")
                or raw.get("unit") is not None
            ):
                continue
            if not isinstance(raw.get("n"), int) or isinstance(raw["n"], bool) or raw["n"] <= 0:
                continue
            price = _price(isin, mic, currency, raw, retrieved, kind="PREVIOUS_CLOSE")
            if price and price.observed_at.date() == session:
                found.append(price)
    return found


class SparceroClient:
    def __init__(self, client: httpx.AsyncClient, api_key: str) -> None:
        self._client = client
        self._key = api_key

    async def _get(self, endpoint: str, params: dict[str, str]) -> tuple[Any, datetime]:
        try:
            async with self._client.stream(
                "GET",
                BASE_URL + endpoint + "/",
                params=params,
                headers={"Authorization": "Bearer " + self._key},
                follow_redirects=False,
            ) as response:
                if response.status_code != 200:
                    raise SparceroError(f"HTTP_{response.status_code}")
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > MAX_RESPONSE_BYTES:
                        raise SparceroError("RESPONSE_TOO_LARGE")
            import json

            return json.loads(body, parse_float=Decimal), datetime.now(UTC)
        except (httpx.HTTPError, ValueError):
            raise SparceroError("TRANSPORT_OR_JSON_ERROR") from None

    async def latest(self, isins: list[str]) -> list[TradePrice]:
        if not 1 <= len(isins) <= BATCH_SIZE or not all(valid_isin(i) for i in isins):
            raise ValueError("Invalid Sparcero batch")
        data, retrieved = await self._get("last-prices", {"isins": ",".join(isins)})
        return parse_latest(data, set(isins), retrieved)

    async def history(self, isin: str, mic: str, now: datetime) -> list[TradePrice]:
        if not valid_isin(isin) or not re.fullmatch(r"[A-Z0-9]{4}", mic):
            raise ValueError("Invalid Sparcero history identity")
        end = now.date() - timedelta(days=1)
        start = end - timedelta(days=30)
        data, retrieved = await self._get(
            "eod",
            {"isin": isin, "operatingVenue": mic, "from": start.isoformat(), "to": end.isoformat()},
        )
        return parse_history(data, isin, mic, retrieved, start, end)
