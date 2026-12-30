"""Parse one complete ISIN result, retaining no pagination URLs or other identifiers."""

import re
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class _Page(BaseModel):
    model_config = ConfigDict(strict=True)
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1, le=1000)


class _Links(BaseModel):
    next: str | None


class _Record(BaseModel):
    symbol: str = Field(max_length=100)
    isin: str


class _Response(BaseModel):
    meta: _Page
    links: _Links
    data: list[_Record] = Field(max_length=1000)


@dataclass(frozen=True, slots=True)
class StockIdentifiers:
    symbols: frozenset[tuple[str, str]]
    issue: str | None = None

    def symbol_at(self, exchange: str) -> tuple[str | None, str | None]:
        if self.issue:
            return None, self.issue
        symbols = {symbol for symbol, code in self.symbols if code == exchange}
        if not symbols:
            return None, (
                "EODHD_ID_MAPPING_OTHER_VENUES_ONLY"
                if self.symbols
                else "EODHD_ID_MAPPING_ISIN_NOT_FOUND"
            )
        if len(symbols) != 1:
            return None, "EODHD_ID_MAPPING_AMBIGUOUS"
        return next(iter(symbols)), None


def parse_identifiers(payload: object, isin: str) -> StockIdentifiers:
    """Require an exact, complete result. Never follow provider-supplied links."""
    try:
        result = _Response.model_validate(payload)
    except ValidationError:
        return StockIdentifiers(frozenset(), "EODHD_ID_MAPPING_INVALID")
    if (
        result.meta.offset != 0
        or result.meta.total != len(result.data)
        or result.meta.limit < result.meta.total
        or result.links.next is not None
    ):
        return StockIdentifiers(frozenset(), "EODHD_ID_MAPPING_INCOMPLETE")
    symbols = set()
    for row in result.data:
        symbol, _, exchange = row.symbol.rpartition(".")
        if (
            row.isin != isin
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", symbol)
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", exchange)
        ):
            return StockIdentifiers(frozenset(), "EODHD_ID_MAPPING_CONFLICT")
        symbols.add((symbol.upper(), exchange.upper()))
    return StockIdentifiers(frozenset(symbols))
