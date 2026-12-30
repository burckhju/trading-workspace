"""Bounded original PRIIPs extraction; no quotes, consent gates or historical claims."""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from io import BytesIO
from urllib.parse import urlparse

import httpx
from pypdf import PdfReader

from app.features.market.contracts import is_canonical_isin
from app.features.product.domain.review_evidence import (
    ExtractedProductFacts,
    ProductEndBasis,
    ProductPaymentBasis,
    ProductPaymentQualifier,
)

PARSER_VERSION = "current-product-document-v8"
REPARSEABLE_PARSER_VERSIONS = frozenset(
    {
        "current-product-document-v1",
        "current-product-document-v2",
        "current-product-document-v3",
        "current-product-document-v4",
        "current-product-document-v5",
        "current-product-document-v6",
        "current-product-document-v7",
    }
)
MAX_BYTES = 2_000_000

# Only values in labelled fields are onboarding facts. In particular a product
# name, investment example or hypothetical payoff is not a terms table.
_FIELD_LABELS = (
    r"Produktname|Produktbezeichnung|Name des Produkts|Emittent(?:in)?|Hersteller|"
    r"WKN|Produkt-ISIN|ISIN des Produkts|ISIN|"
    r"Basiswert(?:-ISIN)?|ISIN des Basiswerts|Name des Basiswerts|Basiswertname|"
    r"Währung des Basiswerts|Basiswertwährung|Optionsart|Optionstyp|"
    r"Optionsrichtung|Produkttyp|Basispreis|Ausübungspreis|Basispreiswährung|"
    r"Währung des Basispreises|Bezugsverhältnis|Währung des Produkts|Festgelegte Währung|"
    r"Kursnotierung|Notierung|Referenzstelle|Maßgebliche Börse|Finaler Bewertungstag|"
    r"Bewertungstag|Ausübungszeitraum|Ausübungsfrist|Fälligkeitstag|Finaler Zahltag|"
    r"Rückzahlungstermin|Letzter (?:Börsen)?handelstag|Letzter Handelstag|"
    r"Handelsplatz des letzten Handelstags|Was ist dieses Produkt"
)


def _label_values(text: str, label: str) -> set[str]:
    """Stop at a printed field/line boundary, never synthesize an identifying name."""
    return {
        " ".join(value.strip().split())
        for value in re.findall(
            rf"\b(?:{label})\s*:\s*([^\n;]+?)" rf"(?=\s+\b(?:{_FIELD_LABELS})\b\s*:|[\n;]|$)",
            text,
            re.I,
        )
    }


def _one_field(
    values: set[str],
    key: str,
    issues: list[str],
    conflicts: dict[str, tuple[str, ...]],
    field: str,
) -> str | None:
    if len(values) > 1:
        issues.append(f"PRODUCT_DOCUMENT_{key}_CONFLICT")
        conflicts[field] = tuple(sorted(values))
        return None
    return next(iter(values)) if values else None


def _number(value: str) -> Decimal | None:
    """Recognize explicit decimal notation without guessing an ambiguous separator."""
    if re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+),[0-9]+", value):
        value = value.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value) is None or re.fullmatch(
        r"[1-9][0-9]*\.[0-9]{3}", value
    ):
        return None
    try:
        return Decimal(value)
    except InvalidOperation:
        return None


@dataclass(frozen=True, slots=True)
class _MasterData:
    display_name: str | None
    wkn: str | None
    issuer_name: str | None
    underlying_name: str | None
    direction: str | None
    strike: Decimal | None
    strike_currency: str | None
    ratio: Decimal | None
    last_trading_on: date | None
    last_trading_mic: str | None
    underlying_currency: str | None
    issues: tuple[str, ...]
    conflicts: tuple[tuple[str, tuple[str, ...]], ...]


def _master_data(text: str) -> _MasterData:
    issues: list[str] = []
    conflicts: dict[str, tuple[str, ...]] = {}
    names = []
    for label, key, field in (
        (
            r"Produktname|Produktbezeichnung|Name des Produkts",
            "DISPLAY_NAME",
            "display_name",
        ),
        (r"WKN", "WKN", "wkn"),
        (r"Emittent(?:in)?", "ISSUER_NAME", "issuer_name"),
        (r"Name des Basiswerts|Basiswertname", "UNDERLYING_NAME", "underlying_name"),
    ):
        value = _one_field(_label_values(text, label), key, issues, conflicts, field)
        if value is not None and (len(value) > 200 or not value):
            issues.append(f"PRODUCT_DOCUMENT_{key}_INVALID")
            value = None
        if key == "WKN" and value is not None and not re.fullmatch(r"[A-Z0-9]{6}", value):
            issues.append("PRODUCT_DOCUMENT_WKN_INVALID")
            value = None
        names.append(value)
    direction_values = _label_values(text, r"Optionsart|Optionstyp|Optionsrichtung|Produkttyp")
    directions = {
        value.upper().removesuffix(" OPTIONSSCHEIN")
        for value in direction_values
        if re.fullmatch(r"(?:Call|Put)(?: Optionsschein)?", value, re.I)
    }
    direction = _one_field(directions, "OPTION_DIRECTION", issues, conflicts, "option_direction")
    if any(
        re.fullmatch(r"(?:Call|Put)(?: Optionsschein)?", value, re.I) is None
        for value in direction_values
    ):
        issues.append("PRODUCT_DOCUMENT_OPTION_DIRECTION_UNPROVEN")
        direction = None
    strike_values = _label_values(text, r"Basispreis|Ausübungspreis")
    prices: set[Decimal] = set()
    currencies = _label_values(text, r"Basispreiswährung|Währung des Basispreises")
    for value in strike_values:
        match = re.fullmatch(r"([0-9][0-9.,]*)(?:\s+([A-Z]{3}))?", value)
        number = _number(match[1]) if match else None
        if number is None:
            issues.append("PRODUCT_DOCUMENT_STRIKE_UNPROVEN")
        else:
            prices.add(number)
            if match is not None and match[2]:
                currencies.add(match[2])
    strike = next(iter(prices)) if len(prices) == 1 else None
    if len(prices) > 1:
        issues.append("PRODUCT_DOCUMENT_STRIKE_CONFLICT")
        conflicts["strike"] = tuple(sorted(str(value) for value in prices))
    if "PRODUCT_DOCUMENT_STRIKE_UNPROVEN" in issues:
        strike = None
    currency = _one_field(currencies, "STRIKE_CURRENCY", issues, conflicts, "strike_currency_code")
    if currency is not None and not re.fullmatch(r"[A-Z]{3}", currency):
        issues.append("PRODUCT_DOCUMENT_STRIKE_CURRENCY_UNPROVEN")
        currency = None
    ratios = {_number(value) for value in _label_values(text, r"Bezugsverhältnis")}
    ratio = next(iter(ratios)) if len(ratios) == 1 else None
    if None in ratios or (ratio is not None and ratio <= 0):
        issues.append("PRODUCT_DOCUMENT_RATIO_UNPROVEN")
        ratio = None
    elif len(ratios) > 1:
        issues.append("PRODUCT_DOCUMENT_RATIO_CONFLICT")
        conflicts["ratio"] = tuple(sorted(str(value) for value in ratios))
    last = _one_field(
        _label_values(text, r"Letzter Börsenhandelstag|Letzter Handelstag"),
        "LAST_TRADING_DAY",
        issues,
        conflicts,
        "last_trading_on",
    )
    last_on = _one_date(r"^(\d{2}\.\d{2}\.\d{4})$", last) if last else None
    if last is not None and last_on is None:
        issues.append("PRODUCT_DOCUMENT_LAST_TRADING_DAY_UNPROVEN")
    mic = _one_field(
        _label_values(text, "Handelsplatz des letzten Handelstags"),
        "LAST_TRADING_VENUE",
        issues,
        conflicts,
        "last_trading_venue_mic",
    )
    if mic is not None and re.fullmatch(r"[A-Z0-9]{4}", mic) is None:
        issues.append("PRODUCT_DOCUMENT_LAST_TRADING_VENUE_UNPROVEN")
        mic = None
    underlying_currency = _one_field(
        _label_values(text, r"Währung des Basiswerts|Basiswertwährung"),
        "UNDERLYING_CURRENCY",
        issues,
        conflicts,
        "underlying_currency",
    )
    if underlying_currency is not None and re.fullmatch(r"[A-Z]{3}", underlying_currency) is None:
        issues.append("PRODUCT_DOCUMENT_UNDERLYING_CURRENCY_UNPROVEN")
        underlying_currency = None
    return _MasterData(
        names[0],
        names[1],
        names[2],
        names[3],
        direction,
        strike,
        currency,
        ratio,
        last_on,
        mic,
        underlying_currency,
        tuple(issues),
        tuple(conflicts.items()),
    )


def kid_url(issuer: str, isin: str, *, speculative: bool = False) -> str | None:
    if not is_canonical_isin(isin):
        return None
    name = re.sub(r"[^a-z0-9]", "", issuer.casefold().replace("é", "e"))
    if name.startswith(("jpmorgan", "jpmorganse")):
        return f"https://www.jpmorgan-key-information-documents.com/priips/document/{isin}/de/pop"
    if name.startswith("bnpparibas"):
        return f"https://kid.bnpparibas.com/{isin}_DE.pdf"
    if name.startswith(("societegenerale", "sgeffekten")):
        return f"https://kid.sgmarkets.com/public/api/kid/isin/{isin}?lang=ger"
    if name.startswith(("unicredit", "hvb")):
        return (
            "https://www.onemarkets.de/content/onemarkets-relaunch/de.pdf"
            f"?document=KID_DE_{isin}.pdf"
        )
    if name in {"hsbc", "hsbctrinkausburkhardtgmbh"} and not speculative:
        return f"https://kid.hsbc-zertifikate.de/DE/{isin}.pdf"
    if name.startswith("dzbank") and not speculative:
        return f"https://www.dzbank-wertpapiere.de/product/detail/bib/isin/{isin}"
    if name.startswith("vontobelfinancialproducts") and not speculative:
        return f"https://derinet.vontobel.ch/api/kid?isin={isin}&language=de"
    if name.startswith("morganstanley") and not speculative:
        return (
            "https://api.priiphub.com/hub/kid-portal/kid/identifier/"
            f"{isin}?documentType=pdf&jurisdiction=DE&language=DE"
        )
    return None


def kid_fetch_url(issuer: str, isin: str) -> str | None:
    """Known issuer readiness uses the current exact issuer-published route."""
    legacy = kid_url(issuer, isin)
    if legacy and urlparse(legacy).hostname == "www.jpmorgan-key-information-documents.com":
        return f"https://priips.jpmorgan.com/priips/document/{isin}/DE/pop"
    return legacy


def kid_source_matches(issuer: str, isin: str, source_url: str) -> bool:
    # Preserve the exact historical source reference; never re-label original bytes.
    return source_url in {kid_url(issuer, isin), kid_fetch_url(issuer, isin)}


async def _response_pdf(response: httpx.Response) -> bytes:
    response.raise_for_status()
    if response.status_code != 200:
        raise ValueError("PRODUCT_DOCUMENT_HTTP_UNSUITABLE")
    data = bytearray()
    async for chunk in response.aiter_bytes():
        data.extend(chunk)
        if len(data) > MAX_BYTES:
            raise ValueError("PRODUCT_DOCUMENT_TOO_LARGE")
    if not data.startswith(b"%PDF-"):
        raise ValueError("PRODUCT_DOCUMENT_NOT_PDF")
    return bytes(data)


def _ms_redirect(source: str, target: str) -> bool:
    """One exact issuer-published signed delivery host, never an arbitrary redirect."""
    parsed = urlparse(source)
    match = re.fullmatch(r"/hub/kid-portal/kid/identifier/([A-Z0-9]{12})", parsed.path)
    if not match or source != kid_url("Morgan Stanley", match[1]):
        return False
    try:
        location = urlparse(target)
        path = re.fullmatch(
            rf"/{match[1]}\.pdf-[0-9a-f]{{8}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-"
            r"[0-9a-f]{4}-[0-9a-f]{12}-[0-9]+\.pdf",
            location.path,
        )
        return bool(
            location.scheme == "https"
            and location.hostname == "com-priipcloud-hub-docs-ms-etp.s3.eu-central-1.amazonaws.com"
            and location.port in {None, 443}
            and location.username is None
            and location.password is None
            and not location.fragment
            and location.query
            and path
        )
    except ValueError:
        return False


async def fetch_original(client: httpx.AsyncClient, url: str) -> bytes:
    """Exact public-document routes; only the pinned MS one-hop delivery is supported."""
    async with client.stream("GET", url, follow_redirects=False) as response:
        if response.status_code not in {301, 302, 303, 307, 308}:
            return await _response_pdf(response)
        target = response.headers.get("location", "")
        if response.status_code != 302 or not _ms_redirect(url, target):
            if urlparse(url).hostname == "api.priiphub.com":
                raise ValueError("PRODUCT_DOCUMENT_HTTP_UNSUITABLE")
            response.raise_for_status()
            raise ValueError("PRODUCT_DOCUMENT_HTTP_UNSUITABLE")
    # The temporary signed URL is transport-only. It is not stored, returned,
    # or exposed through chained exception messages.
    try:
        async with client.stream("GET", target, follow_redirects=False) as response:
            return await _response_pdf(response)
    except httpx.HTTPError:
        raise ValueError("PRODUCT_DOCUMENT_HTTP_UNSUITABLE") from None


def _one_date(pattern: str, text: str) -> date | None:
    values = set(re.findall(pattern, text, re.I))
    if len(values) != 1:
        return None
    value = next(iter(values))
    try:
        return date.fromisoformat("-".join(reversed(value.split("."))))
    except ValueError:
        return None


def _payment_date(
    text: str, host: str
) -> tuple[date | None, ProductPaymentBasis | None, ProductPaymentQualifier | None, set[str]]:
    """Only a date printed in the same labelled payment field, never date arithmetic."""
    payment = None
    basis: ProductPaymentBasis | None = None
    qualifier: ProductPaymentQualifier | None = None
    printed_dates: set[str] = set()
    if host == "kid.bnpparibas.com":
        pattern = r"\bFälligkeitstag\s*:?\s*(\d{2}\.\d{2}\.\d{4})\b"
        payment = _one_date(pattern, text)
        printed_dates = set(re.findall(pattern, text, re.I))
        basis = "MATURITY_PAYMENT_DAY"
    elif host == "api.priiphub.com":
        pattern = (
            r"\bDas Produkt hat eine feste Laufzeit und wird am (\d{2}\.\d{2}\.\d{4}) fällig\."
        )
        payment = _one_date(pattern, text)
        printed_dates = set(re.findall(pattern, text, re.I))
        basis = "MATURITY_PAYMENT_DAY"
    elif host == "www.onemarkets.de":
        pattern = r"\bFinaler Zahltag(?:\s*\(Fälligkeit\))?\s*:?\s*(\d{2}\.\d{2}\.\d{4})\b"
        payment = _one_date(pattern, text)
        printed_dates = set(re.findall(pattern, text, re.I))
        basis = "FINAL_PAYMENT_DAY"
    else:
        # The observed JPM original spells the qualifier "voraussichtich".
        # Preserve its expected/latest meaning instead of promoting it to a fixed date.
        fields = re.findall(
            r"\bRückzahlungstermin\s*:?\s*"
            r"((?:Der \d+\. Geschäftstag nach dem Bewertungstag,?\s*)?"
            r"(?:voraussichtl?ich\s*)?(?:spätestens\s*)?(?:den\s*)?)"
            r"(\d{2}\.\d{2}\.\d{4})\b",
            text,
            re.I,
        )
        printed_dates = {value for _, value in fields}
        if len({value for _, value in fields}) == 1:
            payment = _one_date(r"(\d{2}\.\d{2}\.\d{4})", fields[0][1])
            prefixes = " ".join(prefix.casefold() for prefix, _ in fields)
            qualifier = (
                "EXPECTED_LATEST"
                if "spätestens" in prefixes
                else "EXPECTED" if "voraussicht" in prefixes else "DOCUMENTED_DATE"
            )
        basis = "REDEMPTION_DAY"
    return (
        payment,
        basis if payment is not None else None,
        (qualifier or "DOCUMENTED_DATE") if payment is not None else None,
        printed_dates,
    )


def _dz_kid(text: str, *, isin: str) -> ExtractedProductFacts:
    """Known issuer only: exact labelled product and table fields in the DZ original.

    Payment, exercise, exchange sale and quotation scale are separate concepts.
    This new source participates in the existing append-only parser revisions.
    """
    identities = set(
        re.findall(
            r"(?m)^[ \t]*WKN\s*/\s*ISIN\s*:\s*([A-Z0-9]{6})\s*/\s*([A-Z0-9]{12})\b",
            text,
        )
    )
    if len(identities) != 1 or next(iter(identities))[1] != isin:
        raise ValueError("PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED")
    product = set(re.findall(r"(?m)^Produkt:[ \t]*(Optionsschein:[^\r\n]+)$", text))
    issuers = set(
        re.findall(r"(?m)^Hersteller / Emittent des Produkts:[ \t]*(DZ BANK AG[^\r\n]*)$", text)
    )
    if len(product) != 1 or len(issuers) != 1:
        raise ValueError("PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED")

    issues: list[str] = []
    conflicts: dict[str, tuple[str, ...]] = {}

    def field(pattern: str, key: str, name: str) -> str | None:
        return _one_field(set(re.findall(pattern, text, re.M)), key, issues, conflicts, name)

    # The underlying identity is explicitly nested in the Basiswert table row.
    underlying_rows = set(
        re.findall(
            r"(?m)^Basiswert[ \t]+([^\r\n(]{1,160})\s*\(ISIN:[ \t]*([A-Z0-9]{12})\)"
            r"[ \t]+Maßgebliche Börse[ \t]+([^\r\n]+)$",
            text,
        )
    )
    underlyings = {row[1] for row in underlying_rows}
    underlying = next(iter(underlyings)) if len(underlyings) == 1 else None
    if underlying is None or underlying == isin or not is_canonical_isin(underlying):
        issues.append("PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS")
        underlying = None
    if len(underlyings) > 1:
        conflicts["underlying_isin"] = tuple(sorted(underlyings))
    venue = _one_field(
        {row[2].strip() for row in underlying_rows},
        "REFERENCE_VENUE",
        issues,
        conflicts,
        "reference_venue_mic",
    )
    # Only the observed exact venue label is recognized; do not infer other markets.
    reference_venue = "XPAR" if venue == "Euronext Paris" else None
    currencies = set(
        re.findall(
            r"(?m)^Basiswertwährung[ \t]+[^\r\n]+?\(([A-Z]{3})\)"
            r"[ \t]+Produktwährung[ \t]+[^\r\n]+?\(([A-Z]{3})\)$",
            text,
        )
    )
    product_currency = _one_field(
        {row[1] for row in currencies},
        "CURRENCY",
        issues,
        conflicts,
        "product_currency",
    )
    underlying_currency = _one_field(
        {row[0] for row in currencies},
        "UNDERLYING_CURRENCY",
        issues,
        conflicts,
        "underlying_currency",
    )
    end = field(
        r"^Ausübungsfrist[ \t]+Vom \d{2}\.\d{2}\.\d{4} bis zum (\d{2}\.\d{2}\.\d{4})[ \t]*$",
        "PRODUCT_END",
        "product_end_on",
    )
    end_on = _one_date(r"^(\d{2}\.\d{2}\.\d{4})$", end) if end else None
    payment = field(
        r"^Laufzeit:[ \t]+Dieses Produkt hat eine feste Laufzeit und wird am "
        r"(\d{2}\.\d{2}\.\d{4}) \(Rückzahlungstermin\) fällig\.",
        "PAYMENT",
        "payment_on",
    )
    payment_on = _one_date(r"^(\d{2}\.\d{2}\.\d{4})$", payment) if payment else None
    if end_on and payment_on and payment_on < end_on:
        issues.append("PRODUCT_DOCUMENT_PAYMENT_BEFORE_END")
    amounts = set(
        re.findall(
            r"(?m)^Bezugsverhältnis[ \t]+([0-9.,]+)[ \t]+Basispreis"
            r"[ \t]+([0-9.,]+)[ \t]+([A-Z]{3})[ \t]*$",
            text,
        )
    )
    raw_ratio = _one_field({r[0] for r in amounts}, "RATIO", issues, conflicts, "ratio")
    raw_strike = _one_field({r[1] for r in amounts}, "STRIKE", issues, conflicts, "strike")
    strike_currency = _one_field(
        {r[2] for r in amounts},
        "STRIKE_CURRENCY",
        issues,
        conflicts,
        "strike_currency_code",
    )
    ratio = _number(raw_ratio) if raw_ratio else None
    strike = _number(raw_strike) if raw_strike else None
    direction = field(
        r"^Optionsscheintyp[ \t]+(Call|Put)[ \t]+\(",
        "OPTION_DIRECTION",
        "option_direction",
    )
    return ExtractedProductFacts(
        isin=isin,
        underlying_isin=underlying,
        currency=product_currency,
        unit=None,
        reference_venue_mic=reference_venue,
        maturity_on=end_on,
        issues=tuple(issues),
        product_end_on=end_on,
        product_end_basis="EXERCISE_PERIOD_END" if end_on else None,
        payment_on=payment_on,
        payment_basis="REDEMPTION_DAY" if payment_on else None,
        payment_qualifier="DOCUMENTED_DATE" if payment_on else None,
        display_name=next(iter(product)),
        wkn=next(iter(identities))[0],
        issuer_name=next(iter(issuers)),
        underlying_name=(
            next(iter(underlying_rows))[0].strip() if len(underlying_rows) == 1 else None
        ),
        underlying_currency=underlying_currency,
        option_direction=direction.upper() if direction else None,
        strike=strike if strike is not None and strike > 0 else None,
        strike_currency_code=strike_currency,
        ratio=ratio if ratio is not None and ratio > 0 else None,
        field_conflicts=tuple(conflicts.items()),
    )


def _vontobel_kid(text: str, *, isin: str) -> ExtractedProductFacts:
    """Exact issuer PDF linked by the venue, not a quotation or final terms."""
    rows = "\n".join(line.strip() for line in text.splitlines())
    identities = set(
        re.findall(r"(?m)^ISIN:[ \t]*([A-Z0-9]{12})[ \t]*/[ \t]*WKN:[ \t]*([A-Z0-9]{6})$", rows)
    )
    products = set(re.findall(r"(?m)^Produkt\n(Optionsschein auf [^\r\n]+)$", rows))
    if (
        len(identities) != 1
        or next(iter(identities))[0] != isin
        or len(products) != 1
        or re.search(r"(?m)^Emittent: Vontobel Financial Products GmbH,", rows) is None
    ):
        raise ValueError("PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED")
    issues: list[str] = []
    conflicts: dict[str, tuple[str, ...]] = {}

    def field(pattern: str, key: str, name: str) -> str | None:
        return _one_field(set(re.findall(pattern, rows, re.M)), key, issues, conflicts, name)

    underlying_rows = set(
        re.findall(
            r"(?m)^Basiswert\n([^\r\n]{1,160})\nTyp [^\r\n]+\nISIN ([A-Z0-9]{12})"
            r"\nWährung ([A-Z]{3})\nReferenzbörse ([^\r\n]+)$",
            rows,
        )
    )
    values = {row[1] for row in underlying_rows}
    underlying = next(iter(values)) if len(values) == 1 else None
    if underlying is None or underlying == isin or not is_canonical_isin(underlying):
        issues.append("PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS")
        underlying = None
    if len(values) > 1:
        conflicts["underlying_isin"] = tuple(sorted(values))
    venue = _one_field(
        {row[3] for row in underlying_rows},
        "REFERENCE_VENUE",
        issues,
        conflicts,
        "reference_venue_mic",
    )
    underlying_currency = _one_field(
        {row[2] for row in underlying_rows},
        "UNDERLYING_CURRENCY",
        issues,
        conflicts,
        "underlying_currency",
    )
    # pypdf splits the printed word "Produkts" in this issuer's observed font.
    currency = field(r"^Währung des Pr[ \t]*odukts ([A-Z]{3})$", "CURRENCY", "product_currency")
    months = (
        "Januar",
        "Februar",
        "März",
        "April",
        "Mai",
        "Juni",
        "Juli",
        "August",
        "September",
        "Oktober",
        "November",
        "Dezember",
    )
    raw_end = field(
        r"^Bewertungstag (\d{1,2}\. (?:" + "|".join(months) + r") \d{4})$",
        "PRODUCT_END",
        "product_end_on",
    )
    end_on = None
    if raw_end:
        day, month, year = raw_end.split()
        try:
            end_on = date(int(year), months.index(month) + 1, int(day.rstrip(".")))
        except ValueError:
            issues.append("PRODUCT_DOCUMENT_PRODUCT_END_UNPROVEN")
    ratio_text = field(r"^Bezugsverhältnis ([0-9.,]+)$", "RATIO", "ratio")
    ratio = _number(ratio_text) if ratio_text else None
    strikes = set(re.findall(r"(?m)^Basispreis ([A-Z]{3}) ([0-9.,]+)$", rows))
    strike_text = _one_field({row[1] for row in strikes}, "STRIKE", issues, conflicts, "strike")
    strike_currency = _one_field(
        {row[0] for row in strikes},
        "STRIKE_CURRENCY",
        issues,
        conflicts,
        "strike_currency_code",
    )
    strike = _number(strike_text) if strike_text else None
    direction = field(r"^Optionstyp (Call|Put)$", "OPTION_DIRECTION", "option_direction")
    return ExtractedProductFacts(
        isin=isin,
        underlying_isin=underlying,
        currency=currency,
        unit=None,
        reference_venue_mic={"XETRA": "XETR", "NYSE": "XNYS"}.get(venue or ""),
        maturity_on=end_on,
        product_end_on=end_on,
        product_end_basis="FINAL_VALUATION_DAY" if end_on else None,
        # The printed relative redemption term is NOT a date, nor a sale cutoff.
        payment_on=None,
        issues=tuple(issues),
        display_name=next(iter(products)),
        wkn=next(iter(identities))[1],
        issuer_name="Vontobel Financial Products GmbH",
        underlying_name=(next(iter(underlying_rows))[0] if len(underlying_rows) == 1 else None),
        underlying_currency=underlying_currency,
        option_direction=direction.upper() if direction else None,
        strike=strike if strike is not None and strike > 0 else None,
        strike_currency_code=strike_currency,
        ratio=ratio if ratio is not None and ratio > 0 else None,
        field_conflicts=tuple(conflicts.items()),
    )


def _index_call(text: str, *, isin: str, hsbc: bool) -> ExtractedProductFacts:
    """Two observed German index tables. Never read strike from a payoff example."""
    rows = "\n".join(line.strip() for line in text.splitlines())
    error = "PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"
    if not is_canonical_isin(isin) or "Basisinformationsblatt" not in rows.splitlines():
        raise ValueError(error)
    digits = r"(\d{2}\.\d{2}\.\d{4})"
    flat = " ".join(rows.split())
    payment = None
    payment_basis: ProductPaymentBasis | None = None
    qualifier: ProductPaymentQualifier | None = None
    last = None
    strike = None
    if hsbc:
        issuer = "HSBC Trinkaus & Burkhardt GmbH"
        header = re.search(
            r"(?m)^Name des Produkts: (Call Optionsschein auf S&P 500®-Kursindex)\n"
            r"WKN / ISIN: ([A-Z0-9]{6}) / ([A-Z0-9]{12})\n"
            r"Hersteller des Produkts: HSBC Trinkaus & Burkhardt GmbH \(Emittent\) /",
            rows,
        )
        table = re.search(
            r"(?m)^Basiswert \(ISIN\) (S&P 500®)\n\(([A-Z0-9]{12})\) "
            r"Währung des Produkts Euro \(EUR\)\nWährung des Basis-\n"
            r"werts US-Dollar \(USD\) Basispreis ([0-9.]+,[0-9]+) Pkt\.\n"
            r"Bezugsverhältnis (0,[0-9]+) Ausübungstag " + digits + r"\nAusübungsart Europäisch \(",
            rows,
        )
        if (
            not header
            or not table
            or header[3] != isin
            or rows.count("WKN / ISIN:") != 1
            or rows.count("Basiswert (ISIN)") != 1
            or "Das Produkt hat eine feste Laufzeit, die am Ausübungstag endet." not in flat
        ):
            raise ValueError(error)
        name, wkn = header[1], header[2]
        underlying_name, underlying = table[1], table[2]
        currency = "USD"
        strike = _number(table[3])  # points, no strike currency printed
        ratio = _number(table[4])
        end = _one_date(digits, table[5])
        basis: ProductEndBasis = "VALUATION_OR_EXERCISE_DAY"
        last = _one_date(r"\bLetzter Börsenhandelstag " + digits + r"\b", flat)
        quoted = "Kleinste handelbare Einheit 1,00 Stück (Produkt) Notierung Stücknotiz" in flat
    else:
        issuer = "J.P. Morgan SE"
        header = re.search(
            r"(?m)^Name des Produkts (Call Optionsschein bezogen auf einen Index)\n"
            r"Produktkennnummern ISIN: ([A-Z0-9]{12}) \| WKN: ([A-Z0-9]{6})$",
            rows,
        )
        table = re.search(
            r"\bRichtung Call Währung des Basiswerts EUR Ausübungsart Europäisch "
            r"Emissionstag \d{2}\.\d{2}\.\d{4} Ausübungstag "
            + digits
            + r" Referenzstand Der endgültige Abrechnungspreis des Derivatekontrakts "
            r"auf den Basiswert gemäß der Referenzstelle Basiswert "
            r"(Deutsche Boerse AG German Stock Index DAX \(Performance-Index\)) "
            r"\(ISIN: ([A-Z0-9]{12}); Bloomberg: DAX Index\) Referenzstelle EUREX "
            r"Zugrundeliegender Markt Aktien Endgültiger Referenzstand Der Referenzstand am "
            r"Bewertungstag Bezugsverhältnis (0,[0-9]+) Bewertungstag "
            + digits
            + r" Emissionspreis [0-9.,]+ EUR Rückzahlungstermin Der 5\. Geschäftstag nach dem "
            r"Bewertungstag, voraussichtl?ich am " + digits + r" Währung des Produkts Euro \(EUR\)",
            flat,
        )
        if (
            not header
            or not table
            or header[2] != isin
            or rows.count("Produktkennnummern") != 1
            or "PRIIP-Hersteller J.P. Morgan SE (" not in flat
            or "Die Emittentin des Produkts ist J.P. Morgan SE." not in flat
            or table[1] != table[5]
            or len(re.findall(r"\bBewertungstag\s*:?\s*\d", flat)) != 1
            or len(
                re.findall(
                    r"\bRückzahlungstermin\s*:?\s*(?:Der \d+\. Geschäftstag|\d{2}\.\d{2}\.\d{4})",
                    flat,
                )
            )
            != 1
        ):
            raise ValueError(error)
        name, wkn = header[1], header[3]
        underlying_name, underlying = table[2], table[3]
        currency = "EUR"
        ratio = _number(table[4])
        end = _one_date(digits, table[5])
        basis = "FINAL_VALUATION_DAY"
        payment = _one_date(digits, table[6])
        if payment is not None:
            payment_basis = "REDEMPTION_DAY"
            qualifier = "EXPECTED"
        quoted = "Börsennotierung Börse Stuttgart Kursnotierung Stücknotiz" in flat

    if (
        not is_canonical_isin(underlying)
        or underlying == isin
        or (isin.startswith("DE000") and isin[5:11] != wkn)
        or re.findall(r"\b[A-Z]{2}[A-Z0-9]{9}\d\b", flat) != [isin, underlying]
        or len(re.findall(r"\bWKN\b", flat)) != 1
        or len(re.findall(r"\bBezugsverhältnis\s*:?\s*\d", flat)) != 1
        or len(re.findall(r"\bAusübungstag\s*:?\s*\d", flat)) != 1
        or len(re.findall(r"\bWährung des Produkts\s*:?\s*(?:Euro |[A-Z]{3}\b)", flat)) != 1
    ):
        raise ValueError(error)
    issues = []
    if payment and end and payment < end:
        issues.append("PRODUCT_DOCUMENT_PAYMENT_BEFORE_END")
    return ExtractedProductFacts(
        isin=isin,
        wkn=wkn,
        issuer_name=issuer,
        display_name=name,
        underlying_isin=underlying,
        underlying_name=underlying_name,
        underlying_currency=currency,
        currency="EUR",
        option_direction="CALL",
        strike=strike if strike and strike > 0 else None,
        ratio=ratio if ratio and ratio > 0 else None,
        unit="CURRENCY_PER_WARRANT" if quoted and "Prozentnotiz" not in flat else None,
        reference_venue_mic=None,
        maturity_on=end,
        product_end_on=end,
        product_end_basis=basis if end else None,
        payment_on=payment,
        payment_basis=payment_basis,
        payment_qualifier=qualifier,
        last_trading_on=last,
        issues=tuple(issues),
    )


def _hsbc_stock_call(text: str, *, isin: str) -> ExtractedProductFacts:
    """Observed American equity call layout; a turbo is not this product family."""
    error = "PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"
    rows = "\n".join(line.strip() for line in text.splitlines())
    flat = " ".join(rows.split())
    digits = r"(\d{2}\.\d{2}\.\d{4})"
    header = re.search(
        r"(?m)^Name des Produkts: (Call Optionsschein auf [^\r\n]{1,120}-Aktien)\n"
        r"WKN / ISIN: ([A-Z0-9]{6}) / ([A-Z0-9]{12})\n"
        r"Hersteller des Produkts: HSBC Trinkaus & Burkhardt GmbH \(Emittent\) /",
        rows,
    )
    table = re.search(
        r"\bBasiswert \(ISIN\) ([\w .,&'\u2019/\-]{1,160}?)\s*\(([A-Z0-9]{12})\) "
        r"Währung des Produkts Euro \(EUR\) Währung des Basis- werts US-Dollar \(USD\) "
        r"Basispreis ([0-9.,]+) USD Bezugsverhältnis ([0-9.,]+) "
        r"Letzter Tag der Aus- übungsfrist / letzter Ausübungstag "
        + digits
        + r" Ausübungsfrist "
        + digits
        + r" \(einschließlich\) bis\s*"
        + digits
        + r", \d{2}:\d{2} Uhr, \(einschließlich\) Ausübungstage jeder Bankarbeitstag "
        r"innerhalb der Aus-\s*übungsfrist Ausübungsart Amerikanisch \(d\.h\. die Ausübung kann an "
        r"jedem Bankarbeitstag während der Aus- übungsfrist erfolgen\) "
        r"Optionsscheintyp Call \(auf steigende Kurse setzend\)",
        flat,
    )
    if (
        not is_canonical_isin(isin)
        or "Basisinformationsblatt" not in rows.splitlines()
        or not header
        or not table
        or header[3] != isin
        or (isin.startswith("DE000") and isin[5:11] != header[2])
        or not is_canonical_isin(table[2])
        or table[2] == isin
        or "Das Produkt hat eine Höchstlaufzeit. Die Laufzeit des Produkts endet mit der "
        "Ausübung, spätestens jedoch am letzten Tag der Ausübungsfrist." not in flat
        or re.findall(r"\b[A-Z]{2}[A-Z0-9]{9}\d\b", flat) != [isin, table[2]]
        or len(re.findall(r"\bWKN\b", flat)) != 1
        or rows.count("Basiswert (ISIN)") != 1
        or len(re.findall(r"\bBasispreis\s*:?\s*\d", flat)) != 1
        or len(re.findall(r"\bBezugsverhältnis\s*:?\s*\d", flat)) != 1
        or len(re.findall(r"\bAusübungstag\s*:?\s*\d", flat)) != 1
        or len(re.findall(r"\bAusübungsfrist\s*:?\s*\d", flat)) != 1
        or len(re.findall(r"\bOptionsscheintyp\b", flat)) != 1
        or len(re.findall(r"\bWährung des Produkts\s*:?\s*(?:Euro |[A-Z]{3}\b)", flat)) != 1
        or len(re.findall(r"\bWährung des Basis-?\s*werts\b", flat)) != 1
    ):
        raise ValueError(error)
    start = _one_date(digits, table[6])
    end = _one_date(digits, table[5])
    strike, ratio = _number(table[3]), _number(table[4])
    last_dates = re.findall(r"\bLetzter (?:Börsen)?handelstag\s*:?\s*" + digits, flat, re.I)
    last = _one_date(digits, last_dates[0]) if len(last_dates) == 1 else None
    if (
        end is None
        or start is None
        or end < start
        or table[5] != table[7]
        or strike is None
        or strike <= 0
        or ratio is None
        or ratio <= 0
        or len(last_dates) > 1
        or (last_dates and (last is None or last > end))
    ):
        raise ValueError(error)
    quoted = "Kleinste handelbare Einheit 1,00 Stück (Produkt) Notierung Stücknotiz" in flat
    return ExtractedProductFacts(
        isin=isin,
        display_name=header[1],
        wkn=header[2],
        issuer_name="HSBC Trinkaus & Burkhardt GmbH",
        underlying_isin=table[2],
        underlying_name=table[1],
        underlying_currency="USD",
        currency="EUR",
        option_direction="CALL",
        strike=strike,
        strike_currency_code="USD",
        ratio=ratio,
        unit="CURRENCY_PER_WARRANT" if quoted and "Prozentnotiz" not in flat else None,
        last_trading_on=last,
        maturity_on=end,
        product_end_on=end,
        product_end_basis="EXERCISE_PERIOD_END",
        payment_on=None,  # Relative five-bank-day payment language is not a fixed date.
        reference_venue_mic=None,
    )


@dataclass(frozen=True, slots=True)
class _UniCreditRow:
    wkn: str
    name: str | None
    underlying_isins: frozenset[str]
    underlying_conflict: bool
    swiss: bool


def _unicredit_nested_row(text: str, *, isin: str) -> _UniCreditRow | None:
    """A bounded product-parameter row; never infer identity from the product title.

    Only explicitly named issuers and one exact identity heading qualify, and
    the old KID's legal name is NOT a current issuer-substitution instruction.
    """
    if "Basiswert (ISIN)" not in text:
        return None  # The legacy flat-field format remains unchanged.
    error = "PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED"
    heading = re.findall(
        r"\bProdukt (?:Call|Put) Optionsschein auf die Aktien? (?:der|von) "
        r"[\w .,&'\u2019/\-]{1,160}? WKN:\s*([A-Z0-9]{6})\s*/\s*ISIN:\s*([A-Z0-9]{12})\b",
        text,
    )
    manufacturer = re.findall(
        r"\bHersteller des Produkts:\s*(UniCredit Bank GmbH|UniCredit S\.p\.A\.) \(Emittent\)",
        text,
    )
    if (
        len(heading) != 1
        or heading[0][1] != isin
        or (isin.startswith("DE000") and heading[0][0] != isin[5:11])
        or len(manufacturer) != 1
        or len(re.findall(r"\bWKN\b", text)) != 1
    ):
        raise ValueError(error)
    pattern = (
        r"\bBasiswert \(ISIN\)\s+([\w .,&'\u2019/\-]{1,160}?)\s*\(([A-Z0-9]{12})\)\s+"
        r"Emissionstag\s+\d{2}\.\d{2}\.\d{4}\b"
    )
    rows = re.findall(pattern, text)
    identifiers = frozenset(
        value for _, value in rows if value != isin and is_canonical_isin(value)
    )
    count = text.count("Basiswert (ISIN)")
    if count > 1:
        return _UniCreditRow(heading[0][0], None, identifiers, True, False)
    if (
        len(rows) != 1
        or len(identifiers) != 1
        or not re.search(
            r"\bProduktparameter\s+(?:Bezeichnung Wert Bezeichnung Wert\s+)?" + pattern,
            text,
        )
    ):
        # The product ID is independently bound, so preserve separately labelled
        # dates while leaving its underlying and reference market unproven.
        return _UniCreditRow(heading[0][0], None, frozenset(), False, False)
    # Bound Swiss closing-reference semantics to the actual neighbouring labels.
    # A stock name, product expiry, price or listing venue does not establish SIX.
    swiss = bool(
        re.search(
            pattern + r" Festgelegte Währung EUR Referenzpreis Schlusskurs "
            r"Währung des Basiswerts CHF Maßgebliche Börse "
            r"SIX Swiss (?:Stock )?Exchange Basispreis\b",
            text,
        )
    )
    return _UniCreditRow(heading[0][0], rows[0][0], identifiers, False, swiss)


def extract_kid_text(text: str, *, isin: str, source_url: str) -> ExtractedProductFacts:
    """Recognize only observed labeled fields, never investment/ratio example amounts."""
    host = urlparse(source_url).hostname
    hsbc_stock = bool(
        re.search(r"(?m)^Name des Produkts: Call Optionsschein auf [^\r\n]+-Aktien\s*$", text)
    )
    if (
        hsbc_stock
        and host != "kid.hsbc-zertifikate.de"
        and ("Hersteller des Produkts: HSBC Trinkaus & Burkhardt GmbH (Emittent)" in text)
    ):
        raise ValueError("PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH")
    if (
        host != "www.onemarkets.de"
        and "Basiswert (ISIN)" in text
        and re.search(
            r"Hersteller des Produkts:\s*(?:UniCredit Bank GmbH|UniCredit S\.p\.A\.) \(Emittent\)",
            text,
        )
    ):
        raise ValueError("PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH")
    if host == "kid.hsbc-zertifikate.de":
        if source_url != kid_url("HSBC", isin):
            raise ValueError("PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH")
        if hsbc_stock:
            return _hsbc_stock_call(text, isin=isin)
        return _index_call(text, isin=isin, hsbc=True)
    if host in {
        "priips.jpmorgan.com",
        "www.jpmorgan-key-information-documents.com",
    } and ("Name des Produkts Call Optionsschein bezogen auf einen Index" in text):
        if not kid_source_matches("JPMorgan", isin, source_url):
            raise ValueError("PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH")
        return _index_call(text, isin=isin, hsbc=False)
    if host == "derinet.vontobel.ch":
        if source_url != kid_url("Vontobel Financial Products GmbH", isin):
            raise ValueError("PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH")
        if "Basisinformationsblatt" not in text:
            raise ValueError("PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED")
        return _vontobel_kid(text, isin=isin)
    if host == "www.dzbank-wertpapiere.de":
        if source_url != kid_url("DZ BANK", isin):
            raise ValueError("PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH")
        if "Basisinformationsblatt" not in text:
            raise ValueError("PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED")
        return _dz_kid(text, isin=isin)
    master = _master_data(text)
    rows = text
    text = " ".join(text.split())
    if (
        not is_canonical_isin(isin)
        or re.search(r"\b" + re.escape(isin) + r"\b", text) is None
        or "Basisinformationsblatt" not in text
        or "Optionsschein" not in text
    ):
        raise ValueError("PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED")
    if host not in {
        "www.jpmorgan-key-information-documents.com",
        "priips.jpmorgan.com",
        "api.priiphub.com",
        "kid.bnpparibas.com",
        "kid.sgmarkets.com",
        "www.onemarkets.de",
    }:
        raise ValueError("PRODUCT_DOCUMENT_SOURCE_UNSUPPORTED")
    assert host is not None
    if not any(
        kid_source_matches(issuer, isin, source_url)
        for issuer in (
            "JPMorgan",
            "BNP Paribas",
            "Société Générale",
            "UniCredit",
            "Morgan Stanley",
        )
    ):
        raise ValueError("PRODUCT_DOCUMENT_SOURCE_BINDING_MISMATCH")
    labelled_product_isins = set(
        re.findall(r"\b(?:Produkt-ISIN|ISIN des Produkts)\s*:\s*([A-Z0-9]{12})\b", text)
    )
    jpm_rows = set()
    jpm_underlying_offsets = set()
    jpm_hosts = {"www.jpmorgan-key-information-documents.com", "priips.jpmorgan.com"}
    if host in jpm_hosts | {"api.priiphub.com"}:
        # The exact current issuer layout labels product and underlying separately.
        # Only the nested ISIN of a bounded Basiswert row may be excluded from
        # product identity comparison, never a generic parenthesized ISIN.
        product_rows = set(
            re.findall(
                r"\bProduktkennnummern ISIN:\s*([A-Z0-9]{12})\s*\|\s*WKN:\s*[A-Z0-9]{6}\b",
                text,
            )
        )
        if product_rows and product_rows != {isin}:
            raise ValueError("PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED")
        if host in {"priips.jpmorgan.com", "api.priiphub.com"} and product_rows != {isin}:
            raise ValueError("PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED")
        if host == "api.priiphub.com" and not re.search(
            r"\bPRIIP-Hersteller Morgan Stanley & Co\. International plc\b", text
        ):
            raise ValueError("PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED")
        if product_rows == {isin}:
            for row in re.finditer(
                r"\bBasiswert\s+(?:Stammaktien|Stammaktie|Aktien)\s+(?:der|von)\s+"
                r"[^();:]{1,160}?\s+\(ISIN:\s*([A-Z0-9]{12});\s*"
                r"Bloomberg:\s*[^();:]{1,80}(?:;\s*RIC:\s*[^();:]{1,80})?\)\s+Referenzstelle\b",
                text,
            ):
                jpm_rows.add(row[1])
                jpm_underlying_offsets.add(row.start(1))
    for match in re.finditer(r"(?<![A-Za-z0-9-])ISIN\s*:\s*([A-Z0-9]{12})\b", text):
        if match.start(1) in jpm_underlying_offsets:
            continue
        prefix = text[max(0, match.start() - 40) : match.start()]
        if re.search(r"\bBasiswert\s*:?\s+$", prefix, re.I):
            continue
        labelled_product_isins.add(match[1])
    if labelled_product_isins and labelled_product_isins != {isin}:
        raise ValueError("PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED")
    field_conflicts = dict(master.conflicts)
    unicredit = _unicredit_nested_row(text, isin=isin) if host == "www.onemarkets.de" else None
    # A comparison/example ISIN elsewhere in a KID is not its underlying. Only
    # an explicitly bound identity label is admissible for an automatic match.
    underlyings = {
        value
        for value in re.findall(
            r"\b(?:Basiswert(?:-ISIN|\s+ISIN)?|ISIN des Basiswerts)\s*:?\s*"
            r"([A-Z]{2}[A-Z0-9]{9}[0-9])\b",
            text,
        )
        if value != isin and is_canonical_isin(value)
    }
    underlyings.update(value for value in jpm_rows if value != isin and is_canonical_isin(value))
    if unicredit:
        underlyings.update(unicredit.underlying_isins)
        if unicredit.name is None and len(underlyings) < 2:
            # Never qualify a different, unbound label elsewhere if the required
            # nested row is missing or duplicate/conflicting.
            underlyings.clear()
    if host == "kid.bnpparibas.com":
        # The BNP table puts "name (ISIN, website)" in the Basiswert row.
        # Keep the original line breaks: the match cannot cross another field
        # and must be followed by the table's underlying-currency label.
        # The printed hostname is a syntax boundary, never a document URL.
        bnp_rows = re.findall(
            r"(?m)^[ \t]*Basiswert[ \t]*:?(?:[ \t]+|[ \t]*(?:\r?\n[ \t]*){1,2})"
            r"[\w][\w .,&'\u2019+/\-]{0,159}?[ \t]+"
            r"\(([A-Z]{2}[A-Z0-9]{9}[0-9]),[ \t]*"
            r"(?=[A-Za-z0-9.-]{1,253}\))"
            r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+"
            r"[A-Za-z]{2,63}\)[ \t]*"
            r"(?=(?:\r?\n[ \t]*){1,2}Währung des Basiswerts[ \t]*:?[ \t]*(?:[A-Z]{3})?[ \t]*\r?$)",
            rows,
        )
        underlyings.update(
            value for value in bnp_rows if value != isin and is_canonical_isin(value)
        )
    currency_matches = set(
        re.findall(
            r"(?:Währung des Produkts|Festgelegte Währung)\s*:?\s*(?:Euro\s*\()?([A-Z]{3})",
            text,
        )
    )
    currency = next(iter(currency_matches)) if len(currency_matches) == 1 else None
    units = set(re.findall(r"(?:Kursnotierung|Notierung)\s*:?\s*(Stücknotiz|Prozentnotiz)\b", text))
    unit = "CURRENCY_PER_WARRANT" if units == {"Stücknotiz"} else None
    venues = set()
    if re.search(r"(?:Referenzstelle|Maßgebliche Börse)\s*:?\s*New York Stock Exchange", text):
        venues.add("XNYS")
    if re.search(r"Maßgebliche Börse\s*:?\s*Deutsche Börse Xetra", text):
        venues.add("XETR")
    if host == "api.priiphub.com" and re.search(r"\bReferenzstelle Xetra Assetklasse\b", text):
        venues.add("XETR")
    if host in jpm_hosts and re.search(
        r"\bReferenzstelle\s*:?\s*NASDAQ/NMS \(Global Market\)\s+Zugrundeliegender Markt\b",
        text,
    ):
        venues.add("XNMS")
    underlying_currency = master.underlying_currency
    underlying_name = master.underlying_name
    extra_issues: list[str] = []
    if unicredit:
        if unicredit.underlying_conflict:
            extra_issues.append("PRODUCT_DOCUMENT_UNDERLYING_CONFLICT")
        if unicredit.name is not None and "underlying_name" not in field_conflicts:
            underlying_name = _one_field(
                {value for value in (underlying_name, unicredit.name) if value is not None},
                "UNDERLYING_NAME",
                extra_issues,
                field_conflicts,
                "underlying_name",
            )
        if unicredit.swiss:
            venues.add("XSWX")
            if text.count("Maßgebliche Börse") != 1 and len(venues) == 1:
                # A second unrecognized market label is not a confirmation.
                venues.clear()
                extra_issues.append("PRODUCT_DOCUMENT_REFERENCE_VENUE_CONFLICT")
            if "underlying_currency" not in field_conflicts:
                underlying_currency = _one_field(
                    {value for value in (underlying_currency, "CHF") if value is not None},
                    "UNDERLYING_CURRENCY",
                    extra_issues,
                    field_conflicts,
                    "underlying_currency",
                )
            if underlying_currency != "CHF":
                venues.clear()
                extra_issues.append("PRODUCT_DOCUMENT_REFERENCE_VENUE_CONFLICT")
    maturity = None
    end_basis: ProductEndBasis | None = None
    end_values: set[str] = set()
    if host == "kid.bnpparibas.com":
        end_values = set(
            re.findall(
                r"Bewertungstag\s*:?\s*(?:Der Ausübungstag bzw\. der\s*)?" r"(\d{2}\.\d{2}\.\d{4})",
                text,
            )
        )
        end_basis = "VALUATION_OR_EXERCISE_DAY"
    elif host == "api.priiphub.com":
        end_values = set(
            re.findall(
                r"\bBewertungstag \(1\) (\d{2}\.\d{2}\.\d{4}) \(endgültiger Bewertungstag\)",
                text,
            )
        )
        end_basis = "FINAL_VALUATION_DAY"
    elif host == "www.onemarkets.de":
        end_values = set(re.findall(r"Finaler Bewertungstag\s*:?\s*(\d{2}\.\d{2}\.\d{4})", text))
        end_basis = "FINAL_VALUATION_DAY"
    if len(end_values) == 1:
        maturity = _one_date(r"(\d{2}\.\d{2}\.\d{4})", next(iter(end_values)))
    # Dates expressed as month names are parsed only in the exercise-period field.
    if host in jpm_hosts | {"kid.sgmarkets.com"}:
        months = {
            name: n
            for n, name in enumerate(
                (
                    "Januar",
                    "Februar",
                    "März",
                    "April",
                    "Mai",
                    "Juni",
                    "Juli",
                    "August",
                    "September",
                    "Oktober",
                    "November",
                    "Dezember",
                ),
                1,
            )
        }
        periods = re.finditer(
            r"Ausübungs(?:zeitraum|frist)\s*:?(.{0,170}?)\b(?:Referenzpreis|Ausübungstag|Basiswert)\b",
            text,
        )
        ends = set()
        for period in periods:
            dates = re.findall(r"(\d{1,2})\. (" + "|".join(months) + r") (\d{4})", period[1])
            if len(dates) == 2:
                day, month, year = dates[-1]
                try:
                    ends.add(date(int(year), months[month], int(day)))
                except ValueError:
                    continue
        maturity = next(iter(ends)) if len(ends) == 1 else None
        end_values = {value.strftime("%d.%m.%Y") for value in ends}
        end_basis = "EXERCISE_PERIOD_END"
    payment, payment_basis, payment_qualifier, payment_values = _payment_date(text, host)
    issues = [*master.issues, *extra_issues]
    if unicredit:
        # The validated combined WKN / ISIN heading includes a separator that
        # the generic colon-field extractor treats as part of the WKN.
        issues = [issue for issue in issues if issue != "PRODUCT_DOCUMENT_WKN_INVALID"]
    for key, field, values in (
        ("UNDERLYING", "underlying_isin", underlyings),
        ("CURRENCY", "product_currency", currency_matches),
        ("REFERENCE_VENUE", "reference_venue_mic", venues),
        ("UNIT", "price_unit", units),
        ("PRODUCT_END", "product_end_on", end_values),
        ("PAYMENT", "payment_on", payment_values),
    ):
        if len(values) > 1:
            issues.append(f"PRODUCT_DOCUMENT_{key}_CONFLICT")
            field_conflicts[field] = tuple(sorted(values))
    if len(underlyings) != 1:
        issues.append("PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS")
        if unicredit:
            underlying_name = None
            underlying_currency = None
            venues.clear()
    if maturity is not None and payment is not None and payment < maturity:
        issues.append("PRODUCT_DOCUMENT_PAYMENT_BEFORE_END")
    return ExtractedProductFacts(
        isin=isin,
        underlying_isin=next(iter(underlyings)) if len(underlyings) == 1 else None,
        currency=currency,
        unit=unit,
        reference_venue_mic=next(iter(venues)) if len(venues) == 1 else None,
        maturity_on=maturity,
        issues=tuple(dict.fromkeys(issues)),
        product_end_on=maturity,
        product_end_basis=end_basis if maturity is not None else None,
        payment_on=payment,
        payment_basis=payment_basis,
        payment_qualifier=payment_qualifier,
        display_name=master.display_name,
        wkn=unicredit.wkn if unicredit else master.wkn,
        issuer_name=master.issuer_name,
        underlying_name=underlying_name,
        underlying_currency=underlying_currency,
        option_direction=master.direction,
        strike=master.strike,
        strike_currency_code=master.strike_currency,
        ratio=master.ratio,
        last_trading_on=master.last_trading_on,
        last_trading_venue_mic=master.last_trading_mic,
        field_conflicts=tuple(field_conflicts.items()),
    )


def extract_kid(document: bytes, *, isin: str, source_url: str) -> ExtractedProductFacts:
    if not 0 < len(document) <= MAX_BYTES or not document.startswith(b"%PDF-"):
        raise ValueError("PRODUCT_DOCUMENT_INVALID")
    reader = PdfReader(BytesIO(document))
    if len(reader.pages) > 12:
        raise ValueError("PRODUCT_DOCUMENT_PAGE_LIMIT")
    return extract_kid_text(
        "\n".join(page.extract_text() for page in reader.pages),
        isin=isin,
        source_url=source_url,
    )
