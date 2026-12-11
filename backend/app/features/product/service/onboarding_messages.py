"""German explanations for optional source evidence; machine codes stay in receipts."""

MESSAGES = {
    "PRODUCT_ONBOARDING_DOCUMENT_UNAVAILABLE": (
        "Kein geeignetes Emittenten-Originaldokument gefunden. Belegte Stammdaten bleiben nutzbar."
    ),
    "PRODUCT_DOCUMENT_ACQUISITION_FAILED": "Ein Emittentendokument ist derzeit nicht abrufbar.",
    "PRODUCT_DOCUMENT_PARSE_FAILED": (
        "Ein Emittentendokument konnte nicht eindeutig ausgewertet werden."
    ),
    "PRODUCT_DOCUMENT_IDENTITY_UNVERIFIED": (
        "Ein Dokument belegt die genaue Produkt-ISIN nicht eindeutig und wurde nicht übernommen."
    ),
    "PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS": (
        "Die Kennung des Basiswerts ist im Dokument nicht eindeutig belegt."
    ),
    "PRODUCT_DOCUMENT_PAYMENT_BEFORE_END": (
        "Der dokumentierte Zahlungstag liegt vor dem Produktende. Die Terminprüfung bleibt"
        " gesperrt."
    ),
    "PRODUCT_REVIEW_DOCUMENT_CORRUPT": (
        "Ein gespeicherter Originalbeleg passt nicht mehr zu seiner Identität oder Prüfsumme."
    ),
    "GETTEX_DISCOVERY_DISABLED": (
        "gettex ist in den bestehenden Einstellungen nicht für diesen Abruf freigegeben."
    ),
    "GETTEX_DISCOVERY_MISSING_BID": (
        "Die gettex-Routenprüfung findet derzeit keinen geeigneten Geldkurs. Die Stammdatenanlage"
        " bleibt möglich."
    ),
    "GETTEX_DISCOVERY_SOURCE_ERROR": "Die vorhandene gettex-Quelle ist derzeit nicht erreichbar.",
    "GETTEX_DISCOVERY_NOT_FOUND": (
        "In den geprüften gettex-Dateien wurde keine passende Notierung gefunden."
    ),
    "GETTEX_DISCOVERY_AMBIGUOUS": (
        "Die gettex-Dateien liefern keine eindeutige Notierungszuordnung."
    ),
}
FIELD_NAMES = {
    "DISPLAY_NAME": "Produktname",
    "WKN": "WKN",
    "ISSUER_NAME": "Emittent",
    "UNDERLYING_NAME": "Basiswertname",
    "OPTION_DIRECTION": "Call/Put",
    "STRIKE": "Basispreis",
    "STRIKE_CURRENCY": "Basispreiswährung",
    "RATIO": "Bezugsverhältnis",
    "PRODUCT_CURRENCY": "Produktwährung",
    "UNDERLYING_CURRENCY": "Basiswertwährung",
    "UNIT": "Preiseinheit",
    "REFERENCE_VENUE": "vertraglicher Referenzmarkt",
    "PRODUCT_END": "Produktende",
    "PAYMENT": "Zahlungstag",
    "LAST_TRADING_DAY": "letzter Handelstag",
    "LAST_TRADING_VENUE": "Handelsplatz des letzten Handelstags",
}


def explain_issue(code: str) -> str:
    if code in MESSAGES:
        return MESSAGES[code]
    for suffix, explanation in (
        ("_CONFLICT", "Widersprüchliche Angaben bleiben sichtbar offen"),
        ("_UNPROVEN", "Der Originalbeleg ist nicht eindeutig auswertbar"),
    ):
        if code.startswith("PRODUCT_DOCUMENT_") and code.endswith(suffix):
            key = code.removeprefix("PRODUCT_DOCUMENT_").removesuffix(suffix)
            return f"{FIELD_NAMES.get(key, 'Produktangabe')}: {explanation}."
    if "CALENDAR" in code:
        return "Kalenderbeleg: die erforderliche Markt- und Zeitraumabdeckung ist noch offen."
    if code.startswith("GETTEX_"):
        return "gettex: der bestehende Datenweg liefert noch keinen passenden Notierungsbeleg."
    return (
        "Ein optionaler Quellennachweis ist derzeit nicht auswertbar. Die betroffene Prüfung bleibt"
        " offen."
    )
