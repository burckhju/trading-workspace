# Positionsübersicht mit farbigen Statusmarkierungen

## Bedienung

Der Depotkopf nennt die Anzahl der Positionen mit Bewertung und die Zahl der geprüften
Stop-/Zielregeln getrennt. Die Tabelle zeigt Basiswert und Produkt, Prüfstatus und Termin,
Stück und Einstand, Bewertungskurs mit Aktualität, Marktwert, nicht realisierten G/V sowie
Stop und Ziel. Pro Zeile erscheint höchstens eine priorisierte Handlung. Der Kaufzeitpunkt
steht unter **Datenherkunft**. Eine [Beispielansicht und der Ablauf vom Plan bis zum
Abschluss](depot-eingaben-und-pruefstatus.md) erläutern die Voraussetzungen.

Suche über Produktname, WKN, ISIN, Basiswertname und Symbol sowie Filter für Hinweise,
Datenprobleme, Gewinn und Verlust gelten für den gesamten geladenen Bestand.
Die Sortierung erfolgt vor der Aufteilung auf 25, 50 oder 100 Zeilen. Ansicht zurücksetzen
entfernt die Filter. Suche, Sortierung und Seite bleiben beim Rücksprung im selben
Browser-Tab erhalten. Gesperrte Sitzungsspeicherung blockiert die Nutzung nicht.

Sortierbare Spalten besitzen native Buttons und `aria-sort`. Tabellenkopf und Produktspalte
bleiben beim Scrollen stehen. Auf schmalen Bildschirmen scrollt nur der Tabellenbereich
horizontal. Die Aktionen sind mit der Tastatur erreichbar. Die Detailnavigation öffnet den
passenden Trade unabhängig vom Scrollstand.

## Farben und Prüfstatus

- Rot markiert einen aktuell belegten Stop-Treffer oder ein verfügbares kritisches Positionssignal.
- Gelb kennzeichnet eine konkrete Entscheidung, einen ungeklärten Bezug oder einen offenen Hinweis, dessen Aktualität noch zu prüfen ist.
- Blau kennzeichnet Informationen und indikative Bewertungen, darunter Umsatz- und Schlusskurse.
- Grün steht für belegte unauffällige Prüfungen. Die Gesamtbewertung erfordert auch ein verfügbares Positionssignal.
- Grau markiert fehlende oder nicht prüfbare Daten. Fehlende Regeln zählen nicht als geprüfte Regeln.
- Zahlen für G/V tragen zusätzlich ein Vorzeichen. Ein negativer Betrag allein löst keinen Alarm aus.

**Datenherkunft** zeigt Kursquelle, Handelsplatz, Original- und Abrufzeit, Kursalter zum
Bewertungszeitpunkt, Regelgründe, Kostenbasis und Produkttermine. **Überwachung** führt zu
Prüfungen und Belegen. **Datenquellen & Diagnose** bündelt die technische Fehlersuche.

Die Details laden außerdem den [historischen Positionskurs](position-price-history.md)
automatisch aus vorhandenen Optionsscheinbelegen. Einzelpunkte, Lücken, Quellenwechsel
und getrennte Währungen bleiben sichtbar. Es gibt keine zusätzliche Providerabfrage,
Preisinterpolation oder FX-Umrechnung. Sichere Kauf-/Verkaufsmarker und eine
Quellentabelle ergänzen die Grafik; fehlende Daten und Ladefehler sind explizit.
Belegte Handelsplätze und Providersegmente bleiben sichtbar; Zeiträume ohne
nachgewiesene Kurspunkte sind deaktiviert. Derselbe Kursbereich steht auch in den
bestehenden Trade-/Positionsdetails geschlossener Positionen zur Verfügung.

## Beträge und Zeitangaben

Bewertungssummen sind einklappbar und gelten für den gesamten offenen Bestand, nicht
nur Suchtreffer. Nur Werte mit bekannter Bewertungswährung werden je Währung addiert.
Die Abdeckung (z.B. 8/10 bewertet), indikative/veraltete Teilbeträge und ältester
berücksichtigter Kurs bzw. unbekannte Zeitpunkte sind sichtbar. Es gibt keine
Mischwährungssumme und keine implizite Wechselkursumrechnung. Geldsortierungen gruppieren
zuerst nach Währung. Fehlende Werte bleiben in beiden Sortierrichtungen zuletzt.
Summen und Geldsortierung nutzen exakte skalierte Ganzzahlen statt binärer Gleitkommazahlen;
Anzeige von Geldsummen mit zwei Dezimalstellen, gespeicherte Einzelwerte bleiben unverändert.

### Währungsqualifikation des nicht realisierten G/V

Der [Vertrag vom 28.10.2026](../implementation/POSITION_VALUATION_CURRENCY_QUALIFICATION.md)
trennt die Aussagequalität von Marktwert und G/V. Die Quote-Währung allein
qualifiziert keinen Kostenabzug. Nur ein vom Backend ausdrücklich nutzbares
G/V mit vollständig belegter gleicher Kaufkostenwährung erscheint als Geldwert,
Gewinner/Verlierer, positive/negative Zahl oder PnL-Summenbeitrag. Dies gilt auch
für indikative Analysewerte und zuletzt verfügbare Quotes. Ein exakt neutrales
qualifiziertes Ergebnis bleibt von einem fehlenden Wert unterscheidbar.

Unbekannte, gemischte oder von der Quote abweichende Kaufkostenwährungen werden
mit ihrem verständlichen Grund in Zeile/Details bzw. Trade-Management sichtbar.
Ein solcher G/V bleibt beim Sortieren fehlend und erhöht weder PnL-Summe noch
PnL-Abdeckung. Ein unabhängig gültiger Marktwert und seine Abdeckung bleiben
erhalten. Beide Abdeckungen sind getrennt ausgewiesen. Herkunft, Preisbindung,
Zeitstempel und Frischekennzeichnung bleiben zugänglich. Die konkrete
Projektions-/Währungsbasis verhindert, dass Kosten und Menge aus einem anderen
Korrekturstand in dieselbe Positionsbewertung geraten.

Das Kaufdatum ist `opened_on`, sonst der lokale Kalendertag von `opened_at`, nicht das
Erfassungsdatum. Es beschreibt den ersten effektiven Kauf. Nachkäufe/Teilverkäufe und
Datumskorrekturen bleiben im Trade-Bereich. Unbekannte Datumsangaben werden nicht erfunden.
Stop/Ziel werden nicht mit einem möglicherweise anderen Instrument oder einer anderen
Währung verrechnet. Prozent-G/V, Stop-Abstände und Sammelverkäufe sind nicht hinzugefügt.

**Verkauf erfassen** navigiert zum Formular des exakten Trades (`#sale-capture`) und
fokussiert es nach Laden. **Kauf-/Verkaufsdaten und Historie öffnen** führt zu
`#execution-dates`. Navigation und Filterung buchen oder stornieren nichts.

## Produktnamen und Architektur

Die Positionsabfrage liest WKN, ISIN und Basiswertnamen im vorhandenen SQL-Join mit;
keine zusätzlichen Requests pro Tabellenzelle. Optionale Positionssignale werden nach
Laden des Bestands mit höchstens sechs gleichzeitigen Requests ergänzt; Fehler bleiben
als nicht verfügbar sichtbar. Abbruch/Neuladen verwirft alte Antworten. Das bestehende
Backend berechnet Health/Bewertungen weiterhin über seine vorhandenen Fachservices;
diese Änderung ersetzt diese nicht durch einen neuen Bulk-Quote-Dienst.

Die TradePlan-Übersicht ergänzt in einer mengenbasierten Abfrage das zuletzt ausdrücklich
gewählte Produkt **der konkreten aktuellen Planversion**. Ein neuer Run ohne Auswahl
oder ein Versionswechsel darf kein Produkt aus einem anderen Kontext unterschieben.
Basiswert und Optionsschein bleiben separate Namen. Produktvergleich, Bestätigungsdialog
und ausgewähltes Produkt zeigen aktuelle Stammdaten plus WKN/ISIN; IDs bleiben erreichbar.
Fehlende Namen werden explizit gemeldet und können erneut geladen werden. Historische
Bewertungen und Buchungen werden nicht umbenannt oder geändert.

## Prüfung und Umfang

Regressionen umfassen 100 synthetische Positionen, globale Suche, Seitenwechsel,
Ansichtserhalt, gemischte Währungen, fehlende Kurse, exakte Dezimalsummen, Farb-/Textstatus,
Tastaturbedienung und mobile Layoutgrenzen. Browser-Layouttests nutzen kontrollierte
API-Fixtures; PostgreSQL-Integration prüft die tatsächliche Namenszuordnung und
Versionsisolation. Bestehende echte Browser-Kauf-/Verkaufs- und Datumsabläufe bleiben
Teil der normalen CI. Kein Test darf gegen eine persönliche Produktivdatenbank laufen.

Keine Schemaänderung: Backend-Migration `20260912_0036` bleibt Voraussetzung.
Deployment über `scripts/start-linux.sh` nach Backup und Fast-Forward-Update; das erhält
vorhandene Frankfurt-Zusatzkonfiguration. Keine lokalen Trades werden durch Installation
geändert. Konfigurierbare Spalten, serverseitig gespeicherte Ansichten, Gruppierung und
CSV-Export bleiben weitere Ausbaustufen.

Referenz für native sortierbare Tabellen: W3C WAI APG,
https://www.w3.org/WAI/ARIA/apg/patterns/table/examples/sortable-table/.
Dies behauptet keine vollständige WCAG-Zertifizierung oder Screenreader-Abnahme.
