# PB-019 · Verkäufe, Abschlüsse und hypothetischer Verkauf

Stand 28.12.2026 auf [99a35b85](https://github.com/burckhju/trading-workspace/commit/99a35b853eb66d1b36b9d83b896e7e8e78080dd6).
Der erste Teil dokumentiert den bestehenden FT-012-Vertrag und prüft dessen Abgleich.
Der hypothetische Verkauf ist ein **Entwurf ohne Produktivfreigabe**. Es gibt keine
neue Bewertungsdefinition in der Anwendung und keine Änderung früherer Belege.

## Was wird gezählt?

| Frage | Grundgesamtheit und Nenner | Ergebnis |
| --- | --- | --- |
| Welche Verkäufe wurden im Zeitraum ausgeführt? | [realized-gross-sell-v2](../../backend/app/features/performance/domain/report.py) betrachtet jeden wirksamen SELL einzeln. Teilverkäufe mit Restbestand zählen auch bei weiter offenem Trade. | Anzahl verwendbarer SELLs und Summe ihrer Bruttobeiträge. Potenziell relevante Lücken bleiben sichtbar. |
| Welche Trades endeten im Zeitraum? | [closed-trade-gross-v1](../../backend/app/features/performance/domain/closed_report.py) zählt jede Trade-ID einmal, wenn ein konkreter SELL den positiven Bestand auf null stellt. Der Zeitpunkt dieses SELL bestimmt die Kohorte. | Alle wirksamen SELLs des Trades seit dem ersten Kauf, einschließlich früherer Perioden. Ein früherer Teilverkauf wird beim Vollabschluss kein zweites Mal realisiert. |
| Wie verteilen sich die Ergebnisse? | [closed-trade-statistics-v1](../../backend/app/features/performance/domain/closed_statistics.py) setzt COMPLETE und N > 0 vollständig qualifizierte Abschlüsse voraus. | Trefferquote = 100 × positive / N. Mittel = Bruttosumme / N. Median der sortierten Rohwerte, bei geradem N Mittel der beiden mittleren Werte. Brutto-Profit-Faktor = Summe Gewinne / Betrag der Verlustsumme, ohne Verlust undefiniert. Neutrale Trades zählen zu N. |

Eigene, als EXTERNAL gebuchte Geschäfte sind Ausführungen. Fremdbeobachtungen,
Journalstatus, Verkaufsgrund und Entscheidungsbewertung zählen nicht mit.
Ein Storno schließt die Buchung gemäß Ausführungsvertrag aus. Es erzeugt keinen Exit.

### Berichts- und Wissenszeit

- Explizite inklusive Tagesgrenzen und IANA-Zeitzone ergeben das halboffene
  [Zeitintervall](../../backend/app/features/performance/domain/periods.py) vom
  lokalen Tagesbeginn bis zum Beginn des Folgetags nach dem letzten Berichtstag.
  Ein tagesgenauer Beleg braucht vollständige Überdeckung seines möglichen Tages.
  Teilüberschneidung bleibt mehrdeutig. Ein Sortierzeitpunkt belegt keine Uhrzeit.
- Maßgeblich sind die aktuell wirksamen Originale und Korrekturen des
  [Lesestands](../../backend/app/features/performance/service/reader.py)
  (`CURRENT_EFFECTIVE_FACTS`, PostgreSQL `REPEATABLE READ READ ONLY`).
  Bericht, Filter, Definition, Lesezeit, Berechnungszeit, Währungsreferenz,
  Quellen und Basis-ID zusammen aufbewahren. Die Basis-ID bindet auch die
  Definition. Die beiden Berichte haben daher verschiedene IDs. Zwei separate
  Abrufe garantieren keinen gemeinsamen Datenstand. Ein heutiger Neulauf
  rekonstruiert kein damals vorhandenes Wissen.
- Preis-, Mengen-, Datums- oder Währungskorrekturen können Ergebnis,
  Periodenzuordnung und Vollabschluss ändern. Die wirksame Nachfolge ersetzt den
  Beitrag, das Original bleibt als Quelle erhalten. Ein früherer Bericht und
  frühere Lernbelege werden nicht umgeschrieben.

### Beträge und Grenzen

[FT-010](../../backend/app/features/trade_position/domain/projector.py) projiziert
die vollständige wirksame Historie zuerst. Jeder SELL liefert Stückzahl ×
(Verkaufspreis − gewichteter Einstand unmittelbar vorher). Der verbleibende Einstand
sinkt um die verkaufte Menge zum Durchschnitt. Maßgeblich sind die Decimal-Rohwerte
in der Reihenfolge des Projektors. Erst die Anzeige rundet gemäß Währungsreferenz
mit ROUND_HALF_EVEN. Gebühren, Provisionen und Steuern bleiben unbewertet.
FIFO, Nettoergebnis und eine Wechselkursumrechnung sind nicht Teil des Vertrags.

Der [Währungsresolver](../../backend/app/features/trade_position/domain/currency_resolution.py)
prüft u. a. direkte Belege, qualifizierte historische Evidenz, zulässige Vorgänger
derselben Seite und den vollständigen wiederverwendbaren früheren Kaufbestand.
Für einen SELL müssen sein Preis und seine Kaufkosten dieselbe belegte Währung
haben. Für einen Abschluss gilt dies für **alle** Kauf- und Verkaufsbeiträge.
Die feste EUR-Auswahl der Oberfläche ist ein Filter. Eine vollständig in USD
belegte Historie fällt aus der EUR-Auswahl. Eine gemischte Historie kann einen
einzeln verwendbaren EUR-Verkauf enthalten und bleibt als Ganzes ungeklärt.
Keine Übernahme heutiger Notierungswährungen. Ein späterer Kauf heilt keine Lücke.

| Befund | Betrag und Statistik |
| --- | --- |
| EMPTY | Fachlich leere Auswahl, technischer Gesamtwert 0, N = 0, keine Quote. |
| COMPLETE | Auch exakt null ist gemessen. Nur ein ungerundetes Nullergebnis ist neutral. |
| PARTIAL | Nur qualifizierte Zwischensumme, kein Gesamtwert, keine Abschlussstatistik. |
| NOT_COMPUTABLE | Weder Gesamtwert noch Zwischensumme. Fehlende Kostenbasis, widersprüchliche Währung und ungültige Historie mit ihren Gründen erhalten. |

## Abgleich derselben Belege

Beide Auswertungen auf demselben materialisierten Snapshot mit derselben
Währungsreferenz und Zeitzone ausführen. Für jeden qualifizierten Abschluss die
gesamte Laufzeit im SELL-Bericht abdecken. Über Workspace, Trade-ID und
wirksame Ausführungs-ID jede Zeile genau einmal mit dem entsprechenden
Abschlussbeitrag verbinden. Produkt, Menge, Ausführungspräzision, Währung,
Kostenquellen, Bestätigungen, Restbestand und Rohbetrag müssen übereinstimmen.
Gleiche Preise, Mengen und Tage sind keine Identität. Fehlende, mehrfache oder
widersprüchliche Zuordnungen sperren den Abgleich. Nur der letzte SELL hat
Restbestand null. Offene Trades und Abschlüsse außerhalb der Kohorte gesondert
ausweisen. Eine Addition der Berichtssummen würde gemeinsame Verkäufe doppelt zählen.

Der [ausführbare Vergleich](../../tests/unit/backend/features/performance/test_p2_report_reconciliation.py)
nutzt die bestehende synthetische Referenz in EUR und Europe/Berlin.

| Datenstand | Verkäufe im Oktober | Vollabschluss im Oktober | Alle Verkäufe August bis Oktober |
| --- | ---: | ---: | ---: |
| Ursprünglich | 30 + 2 = 32 | 10 + 30 − 20 + 30 = 50 | 52 |
| September-SELL 105 durch 107 korrigiert | 32 | 10 + 30 + 0 + 30 = 70 | 72 |

Die 2 EUR stammen aus einem weiteren offenen Trade. Beleg 105 bleibt lesbar.
Zwei gleich hohe Verkäufe am selben Tag mit verschiedenen IDs zählen einzeln.
Der Test belegt den fachlichen Abgleich im gemeinsamen Snapshot. Es gibt keine
neue produktive Berichtsansicht und keinen Abgleich eines privaten Depots.

## Entscheidungsentwurf · Was wäre bei späterem Verkauf möglich gewesen?

**Empfehlung** ist ein einzelner vorab festgelegter späterer Bewertungszeitpunkt
für die tatsächlich zuletzt verkaufte Restmenge. Das begrenzt die Aussage,
verhindert aber eine nachträgliche Auswahl des besten Kurses. Ein Höchstkurs
im Fenster wäre allenfalls eine getrennte Rückschau mit belegter Abdeckung.
Die bestehenden [20 Basiswert-EOD-Beobachtungen](../../backend/app/features/post_trade/domain/observation_metrics.py)
nach dem Exit bleiben eigenständig. Sie belegen weder ein Optionsschein-Gebot
noch dessen Menge.

Vor Sichtung des Verlaufs Szenarioversion, tatsächlichen Schlussbeleg und
Berichtsbasis, Menge, Produkt und identische Bedingungen, Bewertungszeit und
Wissensstichtag fixieren. Die Beobachtungsquelle dokumentiert einen Kursweg,
ohne eine Verkaufsortwahl vor dem tatsächlichen Verkauf zu verlangen. Nur ein
zeitlich belegter Original-Geldkurs bei offener Sitzung, fortbestehendem Produkt,
durchgängigem Maßstab und nachgewiesener Geldmenge für die gesamte Restmenge
qualifiziert sich. Geltung, Anbieter, Nutzungsrecht, Notierung, Original- und
Eingangszeit samt Revision müssen nachvollziehbar sein. Keine fortgeschriebenen
Kurse, Höchstwerte, letzten Umsätze oder Mittelkurse als Ersatz. Ohne passende
Menge bleibt der monetäre Vergleich offen. Selbst ein gedecktes Gebot garantiert
keine Ausführung.

Nur bei derselben belegten Währung und ohne Kostenannahme ergibt sich die
**hypothetische Bruttoerlösdifferenz** aus Restmenge × (Geldkurs am Stichtag −
tatsächlicher Schlussverkaufspreis). Im synthetischen Test sind 3 Stück bereits
verkauft, 5 Stück gehen zu 3 EUR ab. Ein später belegtes Gebot über 5 Stück
zu 3,25 EUR ergibt +1,25 EUR Differenz. Der tatsächliche Bruttogewinn des Trades
bleibt 11 EUR. Für nur 4 angebotene Stück bleibt die Differenz offen. Keine
Rückrechnung auf Entscheidungsqualität, Grund des Verkaufs oder entgangenen Gewinn.

Vor einer Einführung sind Szenario, Horizont und zulässige Originalquellen fachlich
zu bestätigen. Eine FX- oder Nettovariante bräuchte einen eigenen Vertrag mit
Zeitpunkt, Seite, Umrechnungsrichtung, Quelle und Kostenbelegen. Bis dahin bleibt
der Entwurf im Test. Bestehende Daten und Auswertungen behalten ihre Definition.

Grundlagen sind [ADR-S10-004](../decisions/ADR-S10-004-AVERAGE-COST-AND-GROSS-REALIZED-PNL.md),
[ADR-S10-008 samt Nachträgen](../decisions/ADR-S10-008-EXECUTION-CURRENCY-AND-PERIOD-REALIZED-GROSS.md),
[ADR-S10-009](../decisions/ADR-S10-009-CLOSED-TRADE-COHORT-AND-GROSS-RESULT.md)
und [Statistik V1](../implementation/CLOSED_TRADE_STATISTICS_V1.md).
