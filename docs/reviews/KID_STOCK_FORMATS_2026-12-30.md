# Eng begrenzte Aktien-Optionsschein-Dokumente · Parser v8

Ergänzung der [KID-Quellenprüfung](KID_SOURCE_ROUTE_REVIEW_2026-12-28.md),
kein neuer Kursprovider, kein zusätzlicher Abrufpfad, keine Freigabe für
Stop/Ziel, kein Order- oder Stammdatenänderungsauftrag. Die jeweils
aktuelle Emittentenbindung, Vertragsversion und gegebenenfalls bereits
vorhandene Konflikte bleiben Aufgabe des bestehenden Product-Owners.

## HSBC · amerikanischer Aktien-Call

Zwei öffentlich angebotene deutsche KIDs wurden am 30.12.2026 zwischen
14:02:39 und 14:02:44 UTC einmalig als unveränderte PDFs abgerufen und
mit dem im Projekt festgelegten `pypdf==6.0.0` gelesen. Beide haben drei
Seiten, getrennt beschriftete Produkt-ISIN/WKN, Basiswert-ISIN und Tabelle
mit USD-Basispreis, EUR-Produktwährung, Bezugsverhältnis und eindeutigem
Ende der Ausübungsfrist. Die beiden Belege unterscheiden sich bei
Basispreis und Laufzeit. Der zweite öffentliche Formatbeleg ist
[HSBC HM55L0](https://kid.hsbc-zertifikate.de/DE/DE000HM55L08.pdf) mit
SHA-256 `368391d6954eac3ae7e78d247cc05fccb9d200f869fa8c30beca0fdb51859d5b`.
Er liefert den letzten Börsenhandelstag 18.03.2027, Ablauf 19.03.2027,
Basispreis 490 USD, Verhältnis 0,10 und ausdrücklich Stücknotiz in EUR.
Der [unvereinbare öffentliche Open-End-Turbo-Beleg](https://kid.hsbc-zertifikate.de/DE/DE000HM55FY8.pdf)
(SHA-256 `f0e1684f4e5fd408f31fd58d1ad48f2c67f8467977b0da64d0b30acc925479fd`,
14:02:52 UTC) bleibt abgewiesen. Die erste Formatprobe und alle Originalbytes
werden nicht im Repository gespeichert. Sämtliche Testkennungen sind synthetisch.

Der letzte Börsenhandelstag ist nicht der Ausübungstag, und die
Ausübungsfrist ist kein Broker- oder Ausstiegsplatz-Cutoff. Die relative
Zahlungsfrist belegt kein festes Datum. Mehrere Börsen im Text sind keine
persönliche Wahl und kein bestimmter MIC. Stücknotiz wird nur aus der
ausdrücklich bezeichneten Notierung, nicht aus der Mindestausübung abgeleitet.
Andere Optionsscheinfamilien bleiben bis zu eigenen Belegen offen.

## UniCredit · geschachtelte ISIN und Schweizer Referenzmarkt

Die bisherige Quellenadresse bleibt unverändert. Eine historische
WKN/ISIN-Überschrift und ein explizit genannter Hersteller müssen zum
angefragten Produkt passen. Der originale Produktparameter-Tabelleneintrag
verbindet Basiswertname mit ISIN und dem darauffolgenden Emissionstag. Die
CHF-Schlusskurs-Referenz und SIX werden nur aus den benachbarten ausdrücklichen
Feldern erkannt. Eine fehlende oder doppelte Zeile darf nicht durch einen
Beispiel-ISIN-Eintrag, Namen oder Preis ersetzt werden. Widersprüche im
Basiswert oder Referenzmarkt bleiben sichtbar; unabhängig belegte
Produktend- und Zahlungsdaten bleiben benutzbar. Eine Mindestausübung
belegt weder Stücknotiz noch Ausstiegsplatz. Ein historischer Name oder
nachfolgender aktueller Hersteller in der KID-Überschrift ist kein Auftrag,
den Emittenten der vorhandenen Buchung umzuschreiben.

Die erwartete Tabellenform lässt sich anhand veröffentlichter Dokumentansichten
beurteilen. Beide offiziellen Abrufwege des zu prüfenden Schweizer Beispiels
lieferten am 30.12.2026 HTTP 403. Es gab keinen erneuten Versuch an diesen
Adressen und keine Umgehung. **Die Prüfung des exakten Schweizer PDF-Originals
mit seinen Bytes, Hash und gespeicherter Version steht aus**. Die synthetische
Regression belegt das Verhalten nur für die begrenzte Tabellenform und ersetzt
weder dieses Original noch einen gültigen Listing-/Kalenderbeleg. Bei einem
bereits gespeicherten passenden Original kann die bestehende append-only
Reparse-Funktion v8 ausführen, ohne das Abrufbudget auszuweiten.

## Prüfungen und Versionsgrenze

Der bestehende v7-Stand bleibt lesbar; v8 nimmt vorhandene autorisierte
Originalbytes lokal in eine neue Revision auf und bewahrt Hash, Original-URL,
Abrufzeit, Vertragsbindung, frühere Befunde und ursprüngliche Buchungen.
Die [synthetischen Parserfälle](../../tests/unit/backend/providers/test_stock_call_documents.py)
prüfen falsche Quelle/ISIN/WKN, falschen Emittenten, Produktfamilie,
abweichende Rollen, doppelte Basiswertdaten und widersprüchliche Märkte.
Der [Product-Owner-Test](../../tests/unit/backend/features/product/test_product_document_reparse.py)
belegt die erneute Verarbeitung einer v7-Revision ohne neuen Anbieterabruf,
mit gleicher Budgetgrenze, getrennten Datumrollen und idempotentem Readback.
Die bisherigen Indexparser und die getrennte Geldkurs-Prüflogik bleiben erhalten.
Keine Migration, kein Merge, keine PC-Installation in diesem Entwurf.
