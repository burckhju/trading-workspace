"""Bounded Leeway REST last-provider-price references; never a BID or executable quote."""

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime, time
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from app.providers.sparcero.client import valid_isin

BASE_URL = "https://api.leeway.tech/api/v1/public/live/"
MAX_RESPONSE_BYTES = 64 * 1024
BERLIN = ZoneInfo("Europe/Berlin")


class LeewayError(Exception):
    """Bounded reason only; never expose response, URL or key."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True, slots=True)
class CloseReference:
    isin: str
    mic: str
    currency: str
    price: Decimal
    observed_at: datetime
    retrieved_at: datetime
    delayed: bool
    stale: bool | None


def parse_reference(
    payload: Any, isin: str, close: datetime, retrieved: datetime
) -> CloseReference | None:
    if not isinstance(payload, dict) or payload.get("code") != f"{isin}.GETTEXD":
        return None
    if payload.get("delayed") is not True:
        # A paid real-time response is outside the permitted first-phase scope.
        raise LeewayError("DELAY_NOT_CONFIRMED")
    mic, currency = payload.get("mic"), payload.get("currency")
    # Free responses may omit these extended fields. Do not infer a MIC, price
    # unit or currency from the symbol, holdings or product name.
    if (
        mic not in ("MUND", "MUNC")
        or not isinstance(currency, str)
        or not re.fullmatch(r"[A-Z]{3}", currency)
        or payload.get("quotationType") != "MONE"
        or payload.get("priceUnit") is not None
        or not valid_isin(isin)
    ):
        return None
    stale = payload.get("stale")
    if stale is not None and type(stale) is not bool:
        return None
    if stale is True:
        return None
    # The top-level close may be a mid, prior close or print. Only lastTrade
    # with its own original timestamp is admitted. It may be a trade or
    # a price determination without turnover, never a proven closing BID.
    raw_time = payload.get("lastTradeTimestampMs")
    raw_price = payload.get("lastTrade")
    if type(raw_time) is not int or isinstance(raw_price, bool):
        return None
    try:
        price = Decimal(str(raw_price))
        if (
            not price.is_finite()
            or not Decimal("0.0000000001") <= price < Decimal("100000000000000")
            or price.quantize(Decimal("0.0000000001")) != price
        ):
            return None
        observed = datetime.fromtimestamp(raw_time / 1000, UTC)
    except (InvalidOperation, ValueError, OverflowError, OSError):
        return None
    session_start = datetime.combine(close.astimezone(BERLIN).date(), time(8), BERLIN)
    if not session_start <= observed <= close <= retrieved:
        return None
    return CloseReference(isin, mic, currency, price, observed, retrieved, True, stale)


class LeewayClient:
    """One exact symbol per request; no extended, history, stream or retry."""

    def __init__(self, client: httpx.AsyncClient, api_key: str) -> None:
        self._client = client
        self._key = api_key

    async def closing_reference(self, isin: str, close: datetime) -> CloseReference | None:
        if not valid_isin(isin):
            raise ValueError("Invalid Leeway ISIN")
        try:
            async with self._client.stream(
                "GET",
                BASE_URL + isin + ".GETTEXD",
                headers={"x-api-key": self._key},
                follow_redirects=False,
            ) as response:
                if response.status_code == 404:
                    return None
                if response.status_code != 200:
                    raise LeewayError(f"HTTP_{response.status_code}")
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > MAX_RESPONSE_BYTES:
                        raise LeewayError("RESPONSE_TOO_LARGE")
            payload = json.loads(body, parse_float=Decimal)
        except (httpx.HTTPError, ValueError):
            raise LeewayError("TRANSPORT_OR_JSON_ERROR") from None
        return parse_reference(payload, isin, close, datetime.now(UTC))
