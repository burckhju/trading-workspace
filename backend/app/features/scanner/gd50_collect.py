"""One explicit, bounded EODHD acquisition per scanner job; no quote or trade side effects."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from time import monotonic
from typing import Any

from pydantic import TypeAdapter

from app.core.di.container import ApplicationContainer
from app.features.market.contracts import is_canonical_isin
from app.features.market.service.sector_proposals import SECTOR_PROPOSALS
from app.features.market_data.domain.enums import MarketDataCapability
from app.features.market_data.service.errors import (
    MarketDataAuthenticationError,
    MarketDataAuthorizationError,
    MarketDataBudgetExhaustedError,
    MarketDataError,
    MarketDataRateLimitError,
)
from app.features.scanner.gd50 import _sector, _window
from app.features.scanner.gd50_holdings import Holdings
from app.features.scanner.inputs import (
    Bar,
    Member,
    PriceSeries,
    ScannerInput,
    SectorInput,
    published_sessions,
)
from app.providers.eodhd.dto import EodhdDailyPriceDto
from app.providers.eodhd.included_quota import included_quota
from app.shared.utils.datetime import utc_now

CAPABILITY = MarketDataCapability.HISTORICAL_DAILY_PRICES
MAX_CALL_UNITS = 1800
# EODHD documents a typical 2-3 hour lag after core close. Never label an
# unfinished or omitted bar as the latest close merely because the clock passed.
PUBLISHING_LAG = timedelta(hours=3)
PRICES = TypeAdapter(list[EodhdDailyPriceDto])


def sessions_for(as_of: date, now: datetime) -> list[date]:
    sessions = published_sessions()
    if as_of not in sessions or now < sessions[as_of] + PUBLISHING_LAG:
        raise ValueError("Stichtag noch nicht vollständig abgeschlossen oder Kalender unbekannt.")
    window = [day for day in sessions if day <= as_of][-140:]
    if len(window) < 85:
        raise ValueError("Zu wenige belegte US-Handelstage.")
    return window


def latest_ready_session(now: datetime) -> date:
    calendar = published_sessions()
    completed = [day for day, close in calendar.items() if close + PUBLISHING_LAG <= now]
    if not completed or now.date() > max(calendar) + timedelta(days=3):
        raise ValueError("Kein aktueller belegter US-Handelstag verfügbar.")
    return max(completed)


def _normalized(symbol: str) -> str:
    return symbol.replace(".", "-").upper()


def catalog_identity(
    catalog: list[dict[str, Any]], symbol: str, identifier: str, *, fund: bool
) -> str | None:
    matching = []
    for row in catalog:
        code = row.get("Code")
        isin = row.get("Isin")
        if (
            isinstance(code, str)
            and _normalized(code) == _normalized(symbol)
            and isinstance(isin, str)
            and is_canonical_isin(isin)
            and row.get("Currency") == "USD"
            and row.get("Type") in ({"ETF"} if fund else {"Common Stock"})
            and (isin == identifier if fund else isin[2:11] == identifier)
        ):
            matching.append(code)
    return matching[0] if len(matching) == 1 else None


def normalize_history(raw: object, splits: object, sessions: list[date]) -> list[Bar]:
    if (
        not isinstance(raw, list)
        or not isinstance(splits, list)
        or len(raw) > 260
        or len(splits) > 100
    ):
        raise ValueError("Kurs- oder Splitantwort unbrauchbar.")
    rows = PRICES.validate_python(raw)
    split_ratios: dict[date, Decimal] = {}
    for item in splits:
        day = date.fromisoformat(item["date"])
        new, old = map(Decimal, item["split"].split("/"))
        if (
            not sessions[0] <= day <= sessions[-1]
            or day in split_ratios
            or not new.is_finite()
            or not old.is_finite()
            or new <= 0
            or old <= 0
        ):
            raise ValueError("Splitbeleg unbrauchbar.")
        split_ratios[day] = new / old
    if len({r.date for r in rows}) != len(rows) or not set(r.date for r in rows).issubset(sessions):
        raise ValueError("Unerwartete oder doppelte US-Handelstage.")
    result = []
    for row in sorted(rows, key=lambda x: x.date):
        factor = Decimal(1)
        for day, ratio in split_ratios.items():
            if row.date < day:
                factor *= ratio

        def adjusted(price: Decimal, factor: Decimal = factor) -> Decimal:
            return (price / factor).quantize(Decimal("0.000000000001")).normalize()

        result.append(
            Bar(
                date=row.date,
                open=adjusted(row.open),
                high=adjusted(row.high),
                low=adjusted(row.low),
                close=adjusted(row.close),
                adjusted_close=(
                    row.adjusted_close.quantize(Decimal("0.000000000001")).normalize()
                    if row.adjusted_close is not None
                    else None
                ),
                volume=(
                    int(row.volume)
                    if row.volume is not None and row.volume == row.volume.to_integral_value()
                    else None
                ),
                quality_status="VALID",
            )
        )
    return result


class Collect:
    def __init__(self, container: ApplicationContainer, status: dict[str, Any]):
        self.container = container
        self.status = status
        self.runtime = container.eodhd
        if self.runtime is None:
            raise ValueError("EODHD ist nicht eingerichtet. Vorhandenen Zugang im PC aktivieren.")
        self.cost = container.settings.market_data.eodhd.historical_eod_call_cost
        self.units = 0
        self.quota_until = 0.0
        self.quota_day: date | None = None

    async def quota(self) -> None:
        assert self.runtime
        budget = self.runtime.call_budget
        today = budget.clock.utcnow().date()
        if self.quota_day == today and monotonic() < self.quota_until:
            return
        await self.runtime.rate_limiter.acquire()
        before = budget.charged
        raw = await self.runtime.client.get_json(
            "/user/", capability=MarketDataCapability.INSTRUMENT_MAPPING_VALIDATION
        )
        user = included_quota(raw, today)
        if isinstance(user, str):
            raise ValueError(f"EODHD-internes Tarifbudget nicht bestätigt ({user}).")
        reserve = max(1000, self.container.settings.market_data.eodhd.daily_call_safety_reserve)
        await budget.synchronize_usage(
            user.apiRequests,
            usage_day=today,
            ceiling=max(0, user.dailyRateLimit - reserve),
            charged_before=before,
        )
        self.quota_day = today
        self.quota_until = monotonic() + (30 if user.extraLimit > 0 else 120)

    async def request(self, path: str, params: dict[str, str]) -> Any:
        assert self.runtime
        if self.units + self.cost > MAX_CALL_UNITS:
            raise ValueError("Scanner-Aufrufgrenze erreicht.")
        await self.quota()
        await self.runtime.rate_limiter.acquire()
        if (
            self.quota_day != self.runtime.call_budget.clock.utcnow().date()
            or monotonic() >= self.quota_until
        ):
            raise ValueError("EODHD-Tarifbudget während Abruf abgelaufen.")
        await self.runtime.call_budget.consume(self.cost, capability=CAPABILITY)
        self.units += self.cost
        self.status["call_units"] = self.units
        return await self.runtime.client.get_json(path, capability=CAPABILITY, params=params)

    async def history(self, official: str, code: str, sessions: list[date]) -> PriceSeries:
        args = {"from": sessions[0].isoformat(), "to": sessions[-1].isoformat(), "fmt": "json"}
        raw = await self.request(f"/eod/{code}.US", {**args, "period": "d"})
        splits = await self.request(f"/splits/{code}.US", args)
        return PriceSeries(
            symbol=official,
            closes=normalize_history(raw, splits, sessions=sessions),
            known_at=utc_now(),
            source=f"EODHD {code}.US · EOD + belegte Splits (USD)",
        )

    async def collect(
        self,
        holdings: list[Holdings],
        source: str,
        as_of: date | None = None,
        cached: list[PriceSeries] | None = None,
    ) -> ScannerInput:
        as_of = as_of or holdings[0].as_of
        sessions = sessions_for(as_of, utc_now())
        holdings_by_sector = {data.sector: data for data in holdings}
        self.status["phase"] = "ETF-Kurse und Tarifbudget"
        catalog = await self.request("/exchange-symbol-list/US", {"fmt": "json"})
        if (
            not isinstance(catalog, list)
            or len(catalog) > 100000
            or not all(isinstance(row, dict) for row in catalog)
        ):
            raise ValueError("US-Symbolkatalog nicht auswertbar.")
        # A dated, previously acquired EODHD sector history is reused as one
        # whole series. Never splice adjusted closes from different snapshots.
        prior = {
            p.symbol: p
            for p in (cached or [])
            if _window({b.date: b for b in p.closes}, sessions, 61, adjusted=True) is not None
        }
        prices: list[PriceSeries] = []
        members = []
        sectors = []
        errors: dict[str, str] = {}

        # Rate, auth and budget failures stop the job immediately. Missing data
        # and per-symbol response errors are explicit, not replacement prices.
        async def retrieve(symbol: str, identifier: str, *, fund: bool) -> PriceSeries | None:
            code = catalog_identity(catalog, symbol, identifier, fund=fund)
            if code is None:
                errors[symbol] = "EODHD-Identität nicht eindeutig."
                return None
            try:
                return await self.history(symbol, code, sessions)
            except (
                MarketDataAuthenticationError,
                MarketDataAuthorizationError,
                MarketDataBudgetExhaustedError,
                MarketDataRateLimitError,
            ):
                raise
            except (MarketDataError, ValueError, KeyError, TypeError, ArithmeticError):
                errors[symbol] = "Kurs-/Splitbeleg fehlt oder ist unbrauchbar."
                return None

        for proposal in SECTOR_PROPOSALS:
            p = prior.get(proposal.ticker) or await retrieve(
                proposal.ticker, proposal.isin, fund=True
            )
            if p is not None:
                prices.append(p)
        spy = prior.get("SPY") or await retrieve("SPY", "US78462F1030", fund=True)
        if spy is not None:
            prices.append(spy)
        series = {p.symbol: {b.date: b for b in p.closes} for p in prices}
        selected = [
            p
            for p in SECTOR_PROPOSALS
            if _sector(series.get(p.ticker, {}), sessions, None)["selected"]
        ]
        self.status["phase"] = "Aktien aus positiven Sektoren"
        self.status["selected_sectors"] = [p.ticker for p in selected]
        self.status["expected"] = sum(
            len(h.members) for h in holdings if h.sector in {p.code for p in selected}
        )
        for proposal in selected:
            h = holdings_by_sector.get(proposal.code)
            if h is None:
                errors[proposal.ticker] = "Stichtagsgleicher Originalbestand fehlt."
                continue
            sectors.append(
                SectorInput(
                    sector=proposal.code,
                    etf=proposal.ticker,
                    flows=[],
                    membership_as_of=as_of,
                    membership_source=h.source,
                    expected_members=len(h.members) + h.unknown_rows,
                )
            )
            for stock in h.members:
                members.append(
                    Member(
                        sector=proposal.code,
                        symbol=stock.symbol,
                        name=stock.name,
                        valid_from=as_of,
                        source=h.source,
                        known_at=utc_now(),
                    )
                )
                p = await retrieve(stock.symbol, stock.identifier, fund=False)
                if p is not None:
                    prices.append(p)
                self.status["processed"] = len(members)
        self.status["data_gaps"] = errors
        return ScannerInput(
            schema_version="1",
            data_kind="MARKET",
            universe_scope="PARTIAL",
            expected_member_count=max(1, sum(len(h.members) + h.unknown_rows for h in holdings)),
            source=source,
            known_at=utc_now(),
            as_of=as_of,
            benchmark_symbol="SPY",
            sessions=sessions,
            sectors=sectors,
            prices=prices,
            members=members,
            acquisition_gaps=errors,
        )
