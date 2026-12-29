"""Synthetic layout probes for HSBC and JPMorgan index calls."""

PRODUCT = "DE000TEST124"
INDEX = "US00SYNTH011"
HSBC = f"""Basisinformationsblatt
Name des Produkts: Call Optionsschein auf S&P 500®-Kursindex
WKN / ISIN: TEST12 / {PRODUCT}
Hersteller des Produkts: HSBC Trinkaus & Burkhardt GmbH (Emittent) / Test
Das Produkt hat eine feste Laufzeit, die am Ausübungstag endet.
Basiswert (ISIN) S&P 500®
({INDEX}) Währung des Produkts Euro (EUR)
Währung des Basis-
werts US-Dollar (USD) Basispreis 1.234,00 Pkt.
Bezugsverhältnis 0,10 Ausübungstag 16.05.2031
Ausübungsart Europäisch (Test)
Mindestausübung 1,00 Stück Einlösungsart Zahlung
Letzter Börsenhandelstag 15.05.2031
Kleinste handelbare Einheit 1,00 Stück (Produkt) Notierung Stücknotiz"""
JPM = f"""Basisinformationsblatt
Name des Produkts Call Optionsschein bezogen auf einen Index
Produktkennnummern ISIN: {PRODUCT} | WKN: TEST12
PRIIP-Hersteller J.P. Morgan SE (Test)
Die Emittentin des Produkts ist J.P. Morgan SE.
Beispiel mit 5.555,00 EUR am Rückzahlungstermin: 1. falls die Bedingung eintritt
Richtung Call Währung des Basiswerts EUR
Ausübungsart Europäisch Emissionstag 01.01.2030
Ausübungstag 16.05.2031 Referenzstand Der endgültige Abrechnungspreis des
Derivatekontrakts auf den Basiswert gemäß der Referenzstelle
Basiswert Deutsche Boerse AG German Stock Index DAX (Performance-Index) (ISIN:
{INDEX}; Bloomberg: DAX Index)
Referenzstelle EUREX
Zugrundeliegender Markt Aktien Endgültiger Referenzstand Der Referenzstand am Bewertungstag
Bezugsverhältnis 0,10 Bewertungstag 16.05.2031
Emissionspreis 1,23 EUR Rückzahlungstermin Der 5. Geschäftstag nach dem
Bewertungstag, voraussichtich am 23.05.2031
Währung des Produkts Euro (EUR)
Börsennotierung Börse Stuttgart Kursnotierung Stücknotiz"""
