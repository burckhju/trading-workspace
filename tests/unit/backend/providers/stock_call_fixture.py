"""Synthetic German equity-option KID shapes, never private product identifiers."""

from tests.unit.backend.providers.index_call_fixture import INDEX, PRODUCT

HSBC_STOCK = f"""Basisinformationsblatt
Name des Produkts: Call Optionsschein auf SYN-Aktien
WKN / ISIN: TEST12 / {PRODUCT}
Hersteller des Produkts: HSBC Trinkaus & Burkhardt GmbH (Emittent) / Test
Das Produkt hat eine Höchstlaufzeit. Die Laufzeit des Produkts endet mit der
Ausübung, spätestens jedoch am letzten Tag der Ausübungsfrist.
Basiswert (ISIN) Synthetic Company, Inc.\n({INDEX}) Währung des Produkts Euro (EUR)
Währung des Basis-
werts US-Dollar (USD) Basispreis 123,45 USD
Bezugsverhältnis 0,10
Letzter Tag der Aus-
übungsfrist / letzter
Ausübungstag
16.05.2031
Ausübungsfrist 01.01.2030 (einschließlich) bis
16.05.2031, 10:00 Uhr, (einschließlich) Ausübungstage jeder Bankarbeitstag innerhalb der Aus-
übungsfrist
Ausübungsart
Amerikanisch (d.h. die Ausübung kann an
jedem Bankarbeitstag während der Aus-
übungsfrist erfolgen)
Optionsscheintyp Call (auf steigende Kurse setzend)
Mindestausübung 2,00 Stück Einlösungsart Zahlung
Letzter Börsenhandelstag 15.05.2031
Kleinste handelbare Einheit 1,00 Stück (Produkt) Notierung Stücknotiz"""

# Use one canonical synthetic ID with Swiss prefix, not any real underlying.
# The check digit is computed for the literal synthetic stem in the fixture.
SWISS = "CH00SYNTH012"
UNICREDIT_STOCK = f"""Basisinformationsblatt
Produkt
Call Optionsschein auf die Aktie der Synthetischen Gesellschaft AG
WKN: TEST12 / ISIN: {PRODUCT}
Hersteller des Produkts: UniCredit Bank GmbH (Emittent) - Test
Produktparameter
Bezeichnung Wert Bezeichnung Wert
Basiswert (ISIN) Synthetische Gesellschaft AG ({SWISS}) Emissionstag 01.01.2030
Festgelegte Währung EUR Referenzpreis Schlusskurs
Währung des Basiswerts CHF Maßgebliche Börse SIX Swiss Exchange
Basispreis CHF 123,45 Ausübungsart Amerikanisch
Finaler Bewertungstag 16.05.2031
Finaler Zahltag (Fälligkeit) 23.05.2031
Mindestausübung 100 Stück"""
