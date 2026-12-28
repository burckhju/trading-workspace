# P2 · Zielhistorie, Schutzprüfung und Neueinstieg

Der [Integrationsvertrag](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md)
enthält den Wortlaut B01–B58. Diese Ergänzung beschreibt die Grenzen des
vorliegenden Entwurfs nach dem [F207-Abgleich](../reviews/F207_CHAIN_VERIFICATION_2026-11-17.md).
Die Freigabe zur produktiven Aktivierung fehlt weiterhin.

## Was eine gespeicherte Prüfung aussagt

Der bisherige Zielauftrag bleibt die einzige Schreibgrenze. Ein GET liest nur.
Ein ausdrücklicher Auftrag sperrt den Trade wie bisher und liest die
Ausführungen, Quelle, Kursbelege, Stopereignisse und Kalender in einem
konsistenten Datenbankstand. Die Version der Schutzprüfung, dokumentierte
Stopmarken, Kalenderfingerprint und bereits abgeschlossene Sitzungen gehören zur
Vergleichsbasis. Ein neuer Schluss, eine Korrektur oder ein anderer Stop kann
daher einen neuen Prüfstand erfordern. Unveränderte Wiederholungen verwenden
denselben Beleg. Die unveränderliche Kette und die eindeutigen Belege je
Vorgangskennung aus Migration 0051 bleiben erhalten. Ältere Bewertungen
haben keine nachträglich berechnete Schutzangabe.

| Sachverhalt | Ergebnis und Grenze |
|---|---|
| B01/09/21/31/52/55 | Der vorhandene Zielkern behält das früheste im geprüften Material belegte Tageshoch, die ursprüngliche Quellversion und die Ereignis-ID. Nachkauf und Teilverkauf setzen den Treffer nicht zurück. Nur ausdrücklich zugeordnete Verkäufe zählen gegen die einmalige Orientierung. |
| B02/06/11/12/14/15/28–30/54 | Bei belegtem Z1 gilt der persönliche, vom Ausführungsdienst gewichtete Basiswerteinstand. Nach 20 vollständig abgeschlossenen Sitzungen kommt 0,8 × ursprüngliches Z1 hinzu. Tag des belegten Treffers zählt als null. Der höchste vergleichbare dokumentierte Stop und jeder höhere bisherige Vorschlag bleiben Untergrenzen. Ein fehlender Tag ist kein Feiertag. Ohne passenden Kalender bleibt die 20er-Prüfung offen. |
| B03/22/23/45/56 | Für den gesamten qualifizierten Tageszeitraum muss dieselbe Marke gegolten haben. Ein Tief auf oder unter der Marke belegt eine Berührung. Eine Änderung innerhalb des Tages verhindert die Zuordnung für diese Reihe. Z2 und die Prüfung des Restbestands haben Vorrang. Gleichzeitige Tagesbelege bleiben ohne Reihenfolge erhalten. |
| B33–38/41–46 | Der Vorschlag wird mit dem ausdrücklichen Prüfstand bereitgestellt. Sein Zeitbezug ist der gespeicherte Prüfzeitpunkt. Das belegt weder Lesen noch externe Zustellung. Ein späterer Prüflauf prüft auch nachgelieferte Tagesbelege gegen die damals bereitgestellten Stufen. Die erste Berührung je Markenversion erhält eine stabile eigene ID. Vollverkauf oder Storno belässt die historische Anzeige und sperrt neue Aufträge. |
| B49/50 | Ausschließlich vergleichbarer ursprünglicher Maßstab, unveränderte Zielquelle und passende Instrument-/Währungsbindung. Geänderte Originale erfordern Klärung. Kein Umschreiben früherer Preise und keine Ableitung von Produktstückzahlen aus Aktiensplits. |
| B04/05/16–20/24–27/47/57/58 | Getrennte Verlust-, Originalgeldkurs- und Fristenpfade bleiben unverändert. Kein Verkaufsort als zusätzliche Eingabe. Die Wahl des Verkaufsorts bleibt beim tatsächlichen Verkauf in der Bank-App. |

### Korrektur oder Lücke

Ein später erfasster, früherer Treffer stellt den bisherigen Zeitanker zur
Prüfung. Das frühere Hoch bleibt mit seiner ursprünglichen Ereignisgruppe
erhalten. Ein korrigiertes Tief oder eine nachträglich in das Tagesintervall
fallende Stopänderung kennzeichnet die betreffende Stopberührung dauerhaft
als strittig. Auch wenn der Kurs später im Cache fehlt, gilt die Korrektur
weiterhin. Eine unabhängig nachgewiesene Berührung einer anderen gültigen
Marke bleibt sichtbar. Ein künftiger Korrekturbeleg verdrängt den am
Prüfzeitpunkt gültigen Stop erst bei Erreichen seiner Belegzeit.
Der Ursprung einer höheren Marke bleibt auch nach einer weiteren
dokumentierten Stopänderung prüfbar.

Der Planstop ist nur relevant, wenn die gebundene Freigabe den tatsächlichen
Erstkauf abdeckt. Für ein bloßes Datum muss der gesamte lokale Kauftag ins
Zeitfenster fallen. Eine intratägige Freigabe oder Ablösung reicht dann
nicht. Bei Integration von [#425](https://github.com/burckhju/trading-workspace/pull/425)
das dortige Zeitfenster direkt als gemeinsame Quelle verwenden. Der
[reguläre Monitoringpfad in #430](https://github.com/burckhju/trading-workspace/pull/430)
beurteilt den aktuellen Regelzustand. Diese zeitlich begrenzte Abfrage
dient ausschließlich dem historischen Prüfstand und aktiviert keine
weitere laufende Prüfung.

**Abgrenzung.** Der [Schutzkern](../../backend/app/features/position_monitoring/domain/hebeltrader_protection.py)
verwendet den [bestehenden Tagesbeleg](../../backend/app/features/position_monitoring/domain/hebeltrader_targets.py)
und den [Sitzungszähler](../../backend/app/features/position_monitoring/domain/hebeltrader_sessions.py).
Die Alternative, den aktuellen ATR-Kandidaten nach Neustart als historischen
Schutz zu verwenden, würde alte Stufen und den jeweiligen Bekanntgabezeitpunkt
verlieren. Ohne belegte Umrechnung wird eine Maßstabsänderung gesperrt.
Eine geprüfte Umrechnungsstrecke, die Auflösung strittiger Altbelege, der
aktuelle Intradaypunkt bei Bekanntgabe (B48), der automatische Nachlauf und
eine gemeinsame externe Meldung aller Regeln sind hier noch offen.
Die neue Ansicht erzeugt keine zweite Outbox. Sie liest keine Reaktion als
Buchung. Planstop, wirksames Managementereignis, Schutzvorschlag und echte
Ausführungen haben getrennte Herkunft. Für unklare Planzeitpunkte gilt
zusätzlich die Grenze des eigenen Zeitnachweises in #425.

## B07 in der Planansicht

[FT-007](../features/FT-007_TRADEPLAN.md) trennt Planannahme und aktuelle
Prüfung. Die historische [Formel](https://github.com/burckhju/trading-workspace/blob/bad00a420f56994216ad1def6a580b00b0f5772f/backend/app/features/trade_plan/domain/hebeltrader.py),
[Kursbindung](https://github.com/burckhju/trading-workspace/blob/bad00a420f56994216ad1def6a580b00b0f5772f/backend/app/features/trade_plan/api/hebeltrader_router.py)
und [Eingabepolicy](https://github.com/burckhju/trading-workspace/blob/bad00a420f56994216ad1def6a580b00b0f5772f/docs/features/HEBELTRADER_INPUT_POLICY.md)
aus #187 konkretisieren den Bezug. Nur der eigenständige Abstand wird verwendet.

1. In der jüngsten verwendbaren Version die Prüfung aufklappen. Der vorhandene,
   eindeutig am Basiswert gebundene Stop und die aktive Notierung bestimmen
   die Achse. Nur LONG mit passender CALL-Bedingung ist abgedeckt.
2. Geld und Brief derselben aktuellen Basiswerttaxierung, Quelle und abgelesene
   Ortszeit eintragen. Instrument und Einheit ausdrücklich bestätigen.
   Eine Änderung entzieht die Bestätigung. Diese freiwillige Angabe ist ein
   manueller Beleg in der Ansicht, keine unabhängige Providerprüfung.
3. Der Abstand beträgt (Geld − Stop) / Geld. Die Anwendung vergleicht vor jeder
   Anzeigeformatierung exakt mit 2 %. Unter 2 % sieht B07 keinen Neueinstieg
   vor. Genau 2 % und darüber bestehen ausschließlich diese Prüfung.
   Die technische Zeitgrenze der ursprünglichen Vorschau beträgt einschließlich
   3.600 Sekunden. Sie ist von der B58-Regel getrennt. Ungeeignete Daten ergeben
   nur einen Grund. Weder Planpreis, Brief, letzter Umsatz noch Produktpreis
   ersetzt das Geld des Basiswerts.

Kein B08, keine allgemeine Einstiegserlaubnis, keine Positionsüberwachung,
keine Änderung des Kandidatenscores und kein Speichern der Taxierung.
Die vollständige historische Quellen- und Einstiegsvorschau aus #187 wird
dadurch nicht freigegeben.
