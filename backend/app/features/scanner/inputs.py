"""Point-in-time source contract for the US equity sector scanner."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal
from functools import cache
from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.features.market.contracts import is_canonical_isin
from app.features.market.service.sector_proposals import SECTOR_PROPOSALS
from app.features.market_data.domain.review_calendars import NYSE_CALENDAR, calendar_days

DEMO_SOURCE = "Synthetische Beispieldaten · keine Marktbeobachtung"

Symbol = Annotated[str, Field(pattern=r"^[A-Z0-9][A-Z0-9.\-]{0,19}$")]
Source = Annotated[str, Field(min_length=1, max_length=400)]
Positive = Annotated[Decimal, Field(gt=0, le=Decimal("1e20"), max_digits=32, decimal_places=12)]
Number = Annotated[
    Decimal, Field(ge=Decimal("-1e20"), le=Decimal("1e20"), max_digits=32, decimal_places=12)
]


def unique[T](values: Iterable[T], label: str) -> None:
    items = list(values)
    if len(set(items)) != len(items):
        raise ValueError(f"Doppelte Werte in {label}.")


@cache
def published_sessions() -> dict[date, datetime]:
    return {
        d.session_date: d.intervals[-1].closes_at
        for d in calendar_days(NYSE_CALENDAR)
        if d.status == "SESSION"
    }


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class Evidence(InputModel):
    source: Source
    known_at: AwareDatetime


class StudyEvidence(Evidence):
    """Private archive references, independent of any later observation or outcome."""

    as_of: date
    roster_sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    history_rights: Literal["PERMITTED", "UNKNOWN", "DENIED"]
    rights_reference: Source
    adjustments_reference: Source


class Flow(Evidence):
    date: date
    net_flow_usd: Number
    prior_aum_usd: Positive | None = None
    file_date: dt.date | None = None
    reported_at: AwareDatetime | None = None
    prior_aum_date: dt.date | None = None
    prior_aum_file_date: dt.date | None = None
    prior_aum_reported_at: AwareDatetime | None = None

    def check_reporting(self, prior: dt.date | None) -> None:
        if self.file_date and not self.date <= self.file_date <= self.known_at.date():
            raise ValueError("Das Dateidatum liegt außerhalb der Flow-Belegzeit.")
        if self.reported_at and (
            self.reported_at > self.known_at
            or self.reported_at.date() < (self.file_date or self.date)
            or (
                self.date in published_sessions()
                and self.reported_at < published_sessions()[self.date]
            )
        ):
            raise ValueError("Die Flussmeldung liegt außerhalb der Belegzeit.")
        if (self.prior_aum_date or self.prior_aum_file_date or self.prior_aum_reported_at) and (
            self.prior_aum_usd is None
            or prior is None
            or self.prior_aum_date != prior
            or self.prior_aum_file_date is None
            or not prior <= self.prior_aum_file_date <= self.known_at.date()
            or (
                self.prior_aum_reported_at is not None
                and (
                    self.prior_aum_reported_at > self.known_at
                    or self.prior_aum_reported_at.date() < self.prior_aum_file_date
                    or (
                        prior in published_sessions()
                        and self.prior_aum_reported_at < published_sessions()[prior]
                    )
                )
            )
        ):
            raise ValueError("Fondsvermögen muss zum vorherigen Handelstag belegt sein.")


class SectorInput(InputModel):
    sector: str
    etf: Symbol
    flows: list[Flow] = Field(max_length=260)
    membership_as_of: date | None = None
    membership_source: Source | None = None
    expected_members: Annotated[int, Field(ge=0, le=800)] | None = None


class Bar(InputModel):
    date: date
    open: Positive
    high: Positive
    low: Positive
    close: Positive
    # Optional independent total-return close for the GD50 sector comparison.
    adjusted_close: Positive | None = None
    volume: Annotated[int, Field(ge=0, le=10**15)] | None = None
    quality_status: Literal["VALID", "INCOMPLETE", "SUSPICIOUS", "UNKNOWN"] = "UNKNOWN"
    warnings: list[Annotated[str, Field(min_length=1, max_length=200)]] = Field(
        default_factory=list, max_length=10
    )

    @model_validator(mode="after")
    def check_bounds(self) -> Self:
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("Open und Close müssen im Intervall Low bis High liegen.")
        return self


class PriceSeries(Evidence):
    symbol: Symbol
    closes: list[Bar] = Field(max_length=260)


class Member(Evidence):
    sector: str
    symbol: Symbol
    name: Annotated[str, Field(min_length=1, max_length=200)]
    valid_from: date
    valid_to: date | None = None
    isin: str | None = Field(default=None, max_length=12)
    mic: str | None = Field(default=None, pattern=r"^[A-Z0-9]{4}$")


def roster_digest(members: list[Member]) -> str:
    """Compare to the separately archived index roster, including historical GICS codes."""
    rows = sorted([m.symbol, m.isin, m.mic, m.sector] for m in members)
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


class Peer(InputModel):
    symbol: Symbol
    forward_pe: Number


class Fundamental(Evidence):
    symbol: Symbol
    period_end: date
    revenue_growth_pct: Number | None = None
    eps_growth_pct: Number | None = None
    forward_pe: Number | None = None
    outlook: Annotated[str, Field(max_length=1000)] | None = None
    peers: list[Peer] = Field(default_factory=list, max_length=4)


class Setup(Evidence):
    symbol: Symbol
    as_of: date
    entry: Positive | None = None
    stop: Positive | None = None
    target1: Positive | None = None
    target2: Positive | None = None


class ScannerInput(Evidence):
    schema_version: Literal["1"]
    study: StudyEvidence | None = None
    data_kind: Literal["MARKET", "SYNTHETIC"]
    universe_scope: Literal["COMPLETE", "PARTIAL"]
    expected_member_count: int = Field(gt=0, le=800)
    as_of: date
    benchmark_symbol: Literal["SPX", "SPY"] = "SPX"
    price_basis: Literal["SPLIT_ADJUSTED_USD_PRICE"] = "SPLIT_ADJUSTED_USD_PRICE"
    sessions: list[date] = Field(min_length=1, max_length=260)
    sectors: list[SectorInput] = Field(max_length=11)
    prices: list[PriceSeries] = Field(max_length=812)
    members: list[Member] = Field(max_length=800)
    fundamentals: list[Fundamental] = Field(default_factory=list, max_length=800)
    setups: list[Setup] = Field(default_factory=list, max_length=800)
    acquisition_gaps: dict[Symbol, Annotated[str, Field(max_length=200)]] | None = Field(
        default=None, max_length=812
    )

    @model_validator(mode="after")
    def validate_snapshot(self) -> Self:
        if self.data_kind == "MARKET" and self.source == DEMO_SOURCE:
            raise ValueError("Die Beispielvorlage enthält ausschließlich synthetische Daten.")
        if self.as_of > self.known_at.date():
            raise ValueError("Kenntnisstichtag liegt vor dem Bewertungsstichtag.")
        if self.sessions != sorted(set(self.sessions)) or self.sessions[-1] != self.as_of:
            raise ValueError("Handelstage müssen eindeutig, aufsteigend und bis Stichtag sein.")
        if any(d.weekday() >= 5 for d in self.sessions):
            raise ValueError("US-Handelstage können nicht auf ein Wochenende fallen.")
        calendar = published_sessions()
        bounds = NYSE_CALENDAR.binding
        checked = [d for d in self.sessions if bounds.valid_from <= d <= bounds.valid_through]
        expected = [d for d in calendar if self.sessions[0] <= d <= self.as_of]
        if checked != expected:
            raise ValueError("Der Handelskalender weicht vom dokumentierten NYSE-Kalender ab.")
        if self.as_of in calendar and self.known_at < calendar[self.as_of]:
            raise ValueError("Der Kenntnisstichtag liegt vor dem US-Handelsschluss.")
        if len(self.members) > self.expected_member_count:
            raise ValueError("Zahl der Mitglieder überschreitet den gemeldeten Universumsumfang.")
        if self.universe_scope == "COMPLETE" and len(self.members) != self.expected_member_count:
            raise ValueError("Eine volle Abdeckung verlangt sämtliche gemeldeten Mitglieder.")
        if (
            self.data_kind == "MARKET"
            and self.universe_scope == "COMPLETE"
            and self.expected_member_count < 500
        ):
            raise ValueError("Für unter 500 belegte US-Listings Teilabdeckung verwenden.")
        unique((row.sector for row in self.sectors), "Sektoren")
        for collection in (self.members, self.prices, self.fundamentals, self.setups):
            unique((row.symbol for row in collection), "Wertpapiersymbole")
        sector_etfs = {s.code: s.ticker for s in SECTOR_PROPOSALS}
        sessions = set(self.sessions)
        member_symbols = {row.symbol for row in self.members}
        if self.study:
            self.check_evidence(self.study, self.study.as_of)
            if self.study.history_rights == "DENIED":
                raise ValueError("Die Datenrechte schließen die historische Nutzung aus.")
            if self.study.as_of != self.as_of:
                raise ValueError("Der Indexbeleg gehört zu einem anderen Stichtag.")
            if self.universe_scope == "COMPLETE":
                if self.study.roster_sha256 != roster_digest(self.members):
                    raise ValueError("Mitglieder oder GICS weichen vom Indexbeleg ab.")
                unique(
                    ((m.isin, m.mic) for m in self.members if m.isin and m.mic),
                    "historischen Listings",
                )
        previous = dict(zip(self.sessions[1:], self.sessions[:-1], strict=True))
        for sector in self.sectors:
            if sector_etfs.get(sector.sector) != sector.etf:
                raise ValueError(f"Unbekannte Sektor-/ETF-Zuordnung {sector.sector}/{sector.etf}.")
            membership_fields = (
                sector.membership_as_of,
                sector.membership_source,
                sector.expected_members,
            )
            if any(value is not None for value in membership_fields):
                if any(value is None for value in membership_fields) or (
                    sector.membership_as_of != self.as_of
                ):
                    raise ValueError(
                        "Sektorbestandsbeleg muss vollständig und stichtagsgleich sein."
                    )
                assert sector.expected_members is not None
                if (
                    sum(member.sector == sector.sector for member in self.members)
                    > sector.expected_members
                ):
                    raise ValueError("Sektorbestand überschreitet die belegte Mitgliederzahl.")
            unique((flow.date for flow in sector.flows), f"Flowtage {sector.etf}")
            for flow in sector.flows:
                if flow.date not in sessions:
                    raise ValueError("Flow ausserhalb der angegebenen Handelstage.")
                self.check_evidence(flow, flow.date)
                flow.check_reporting(previous.get(flow.date))
        for member in self.members:
            if member.sector not in sector_etfs or member.symbol in {
                *sector_etfs.values(),
                "SPX",
                "SPY",
            }:
                raise ValueError(f"Ungültiges S&P-500-Mitglied {member.symbol}.")
            if member.valid_from > self.as_of or (
                member.valid_to and self.as_of >= member.valid_to
            ):
                raise ValueError(f"{member.symbol} ist zum Stichtag kein gültiges Mitglied.")
            if member.isin is not None and not is_canonical_isin(member.isin):
                raise ValueError(f"Keine gültige kanonische ISIN für {member.symbol}.")
            self.check_evidence(member)
        allowed = {self.benchmark_symbol, *sector_etfs.values(), *member_symbols}
        for series in self.prices:
            if series.symbol not in allowed:
                raise ValueError(f"Unbekanntes Kurssymbol {series.symbol}.")
            dates = [bar.date for bar in series.closes]
            if dates != sorted(set(dates)) or not sessions.issuperset(dates):
                raise ValueError(
                    f"Kursreihe {series.symbol} muss eindeutige Handelstage enthalten."
                )
            self.check_evidence(series, dates[-1] if dates else None)
            if dates and dates[-1] in calendar and series.known_at < calendar[dates[-1]]:
                raise ValueError("Tagesschlusskurse können erst nach Handelsschluss vorliegen.")
        for f in self.fundamentals:
            self.check_evidence(f, f.period_end)
            unique((p.symbol for p in f.peers), f"Vergleichsunternehmen von {f.symbol}")
            if f.symbol not in member_symbols or f.symbol in {p.symbol for p in f.peers}:
                raise ValueError(f"Unzulässige Zuordnung für Fundamentaldaten von {f.symbol}.")
        for setup in self.setups:
            self.check_evidence(setup, setup.as_of)
            if setup.symbol not in member_symbols:
                raise ValueError(f"Setup für ein unbekanntes Mitglied {setup.symbol}.")
        return self

    def check_evidence(self, row: Evidence, effective: date | None = None) -> None:
        if self.data_kind == "MARKET" and row.source == DEMO_SOURCE:
            raise ValueError("Synthetische Beispieldaten sind keine Marktdaten.")
        if row.known_at > self.known_at:
            raise ValueError("Ein Beleg wurde erst nach dem Kenntnisstichtag verfügbar.")
        if effective and (effective > self.as_of or effective > row.known_at.date()):
            raise ValueError("Belegdaten liegen nach ihrem Kenntnis- oder Bewertungsstichtag.")
