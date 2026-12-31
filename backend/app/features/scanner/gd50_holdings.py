"""Read a local State Street daily holdings XLSX, without executing workbook content."""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from app.features.market.service.sector_proposals import SECTOR_PROPOSALS

_NS = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_MONTHS = {
    "Jan": 1,
    "Feb": 2,
    "Mar": 3,
    "Apr": 4,
    "May": 5,
    "Jun": 6,
    "Jul": 7,
    "Aug": 8,
    "Sep": 9,
    "Oct": 10,
    "Nov": 11,
    "Dec": 12,
}
_TICKER = re.compile(r"[A-Z][A-Z0-9.\-]{0,19}")
_CUSIP = re.compile(r"[A-Z0-9]{9}")
MAX_FILE_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True)
class Holding:
    name: str
    symbol: str
    identifier: str


@dataclass(frozen=True)
class Holdings:
    etf: str
    sector: str
    as_of: date
    sha: str
    members: tuple[Holding, ...]
    unknown_rows: int

    @property
    def source(self) -> str:
        return f"State Street {self.etf} Originalbestand {self.as_of} · SHA256 {self.sha}"


def _xml(archive: ZipFile, key: str) -> ET.Element:
    raw = archive.read(key)
    if len(raw) > 4_000_000 or b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError("Unzulässige XLSX-Struktur.")
    return ET.fromstring(raw)


def parse_holdings(raw: bytes) -> Holdings:
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError("Bestandsdatei überschreitet 2 MiB.")
    try:
        with ZipFile(BytesIO(raw)) as archive:
            if (
                len(archive.infolist()) > 100
                or sum(i.file_size for i in archive.infolist()) > 8_000_000
            ):
                raise ValueError("Unzulässige XLSX-Größe.")
            strings = [
                "".join(t.text or "" for t in s.findall(".//x:t", _NS))
                for s in _xml(archive, "xl/sharedStrings.xml").findall("x:si", _NS)
            ]
            rows = {}
            for x in _xml(archive, "xl/worksheets/sheet1.xml").findall(".//x:row", _NS):
                cells = {}
                for cell in x.findall("x:c", _NS):
                    col = re.sub(r"[0-9]+$", "", cell.attrib["r"])
                    v = cell.findtext("x:v", default="", namespaces=_NS)
                    if cell.get("t") == "s":
                        v = strings[int(v)]
                    elif cell.get("t") == "inlineStr":
                        v = "".join(t.text or "" for t in cell.findall(".//x:t", _NS))
                    cells[col] = v.strip()
                rows[int(x.attrib["r"])] = cells
        if rows[1].get("A") != "Fund Name:" or rows[2].get("A") != "Ticker Symbol:":
            raise ValueError("Unbekanntes State-Street-Bestandsformat.")
        etf = rows[2]["B"]
        proposal = next((p for p in SECTOR_PROPOSALS if p.ticker == etf), None)
        if proposal is None or rows[3].get("A") != "Holdings:":
            raise ValueError("Datei gehört zu keinem der elf Sektor-ETFs.")
        raw_date = rows[3]["B"]
        m = re.fullmatch(r"As of (\d{2})-([A-Za-z]{3})-(\d{4})", raw_date)
        if not m:
            raise ValueError("Stichtag der Bestandsdatei fehlt.")
        as_of = date(int(m[3]), _MONTHS[m[2]], int(m[1]))
        header = rows[5]
        for col, label in {
            "A": "Name",
            "B": "Ticker",
            "C": "Identifier",
            "E": "Weight",
            "H": "Local Currency",
        }.items():
            if header.get(col) != label:
                raise ValueError("Unbekannte Spalten im State-Street-Bestand.")
        members = []
        unknown = 0
        for index, row in sorted(rows.items()):
            if index < 6 or not row.get("E"):
                continue
            try:
                weight = Decimal(row["E"])
            except InvalidOperation as exc:
                raise ValueError("Ungültiges Fondsgewicht.") from exc
            if not weight.is_finite():
                raise ValueError("Ungültiges Fondsgewicht.")
            name, ticker, identifier = (row.get(key, "") for key in ("A", "B", "C"))
            # Explicit, recognisable fund cash / derivative / contra rows are
            # never treated as equity members. All other unknowns count as gaps.
            if name in {"US DOLLAR", "SSI US GOV MONEY MARKET CLASS"} or (
                "EMINI" in name
                or (
                    re.search(r"\b(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\d{2}\b", name)
                    and re.fullmatch(r"[A-Z]+[FGHJKMNQUVXZ]\d", ticker)
                )
                or name.startswith("CONTRA ")
            ):
                continue
            if (
                weight <= 0
                or row.get("H") != "USD"
                or not name
                or not _TICKER.fullmatch(ticker)
                or not _CUSIP.fullmatch(identifier)
            ):
                unknown += 1
                continue
            members.append(Holding(name, ticker, identifier))
        if not members or len(members) > 800 or len({m.symbol for m in members}) != len(members):
            raise ValueError("Bestandsliste leer, zu groß oder nicht eindeutig.")
        return Holdings(etf, proposal.code, as_of, sha256(raw).hexdigest(), tuple(members), unknown)
    except (BadZipFile, ET.ParseError, KeyError, IndexError, UnicodeError) as exc:
        raise ValueError("Original-Bestandsdatei konnte nicht gelesen werden.") from exc
