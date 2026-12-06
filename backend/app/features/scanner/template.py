"""Downloadable synthetic import for an offline round trip through the scanner."""

from datetime import UTC, date, datetime, time
from decimal import Decimal

from app.features.market.service.sector_proposals import SECTOR_PROPOSALS
from app.features.market_data.domain.review_calendars import NYSE_CALENDAR, calendar_days
from app.features.scanner.inputs import (
    DEMO_SOURCE,
    Bar,
    Flow,
    Fundamental,
    Member,
    Peer,
    PriceSeries,
    ScannerInput,
    SectorInput,
    Setup,
)


def synthetic_template() -> ScannerInput:
    as_of = date(2026, 11, 30)
    cutoff = datetime.combine(as_of, time(22), UTC)
    sessions = [
        d.session_date
        for d in calendar_days(NYSE_CALENDAR)
        if d.status == "SESSION" and d.session_date <= as_of
    ][-252:]
    slopes = {"SPX": 0.05, "DEMO-A": 0.6, "DEMO-B": 0.4}
    sectors = []
    for index, sector in enumerate(SECTOR_PROPOSALS):
        slopes[sector.ticker] = 0.2 + index / 100
        sectors.append(
            SectorInput(
                sector=sector.code,
                etf=sector.ticker,
                flows=[
                    Flow(
                        date=d,
                        net_flow_usd=(12 - index) * 100_000,
                        prior_aum_usd=100_000_000,
                        known_at=datetime.combine(d, time(22), UTC),
                        source=DEMO_SOURCE,
                    )
                    for d in sessions[-20:]
                ],
            )
        )
    prices = []
    for symbol, slope in slopes.items():
        bars = []
        for i, d in enumerate(sessions):
            close = Decimal(str(round(50 + i * slope, 2)))
            bars.append(
                Bar(
                    date=d,
                    open=close - Decimal("0.1"),
                    high=close + Decimal("0.5"),
                    low=close - Decimal("0.5"),
                    close=close,
                    quality_status="VALID",
                    volume=100_000,
                )
            )
        prices.append(PriceSeries(symbol=symbol, closes=bars, known_at=cutoff, source=DEMO_SOURCE))
    members = [
        Member(
            symbol=symbol,
            name=f"Beispielaktie {symbol}",
            sector=sector,
            valid_from=sessions[0],
            known_at=cutoff,
            source=DEMO_SOURCE,
        )
        for symbol, sector in (("DEMO-A", "10"), ("DEMO-B", "15"))
    ]
    return ScannerInput(
        schema_version="1",
        data_kind="SYNTHETIC",
        universe_scope="PARTIAL",
        expected_member_count=503,
        source=DEMO_SOURCE,
        as_of=as_of,
        known_at=cutoff,
        sessions=sessions,
        sectors=sectors,
        prices=prices,
        members=members,
        fundamentals=[
            Fundamental(
                symbol=m.symbol,
                period_end=date(2026, 9, 30),
                known_at=cutoff,
                source=DEMO_SOURCE,
                revenue_growth_pct=10,
                eps_growth_pct=12,
                forward_pe=18,
                outlook="Beispielannahme: stabil",
                peers=[
                    Peer(symbol="DEMO-P1", forward_pe=17),
                    Peer(symbol="DEMO-P2", forward_pe=21),
                ],
            )
            for m in members
        ],
        setups=[
            Setup(
                symbol="DEMO-A",
                as_of=as_of,
                known_at=cutoff,
                source=DEMO_SOURCE,
                entry=200,
                stop=195,
                target1=213,
                target2=220,
            )
        ],
    )
