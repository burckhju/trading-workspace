# Vom Instrument zur Nachbereitung

## Bestandsaufnahme vor den Änderungen · 28.12.2026

Ausgangspunkt ist Main `bfc86329f08d6b4bd85e394e526272c471132dd5`, zugleich Tag
`v1.5.84` nach #418. Der ältere GitHub-Release `v1.0.0-product-selection`
ist für den installierbaren Stand nicht maßgeblich. Offene Arbeiten sind
[#419](https://github.com/burckhju/trading-workspace/pull/419) (Originalkalender 2027),
[#420](https://github.com/burckhju/trading-workspace/pull/420) (erster Kurs und Diagnose)
und der separate Forschungsentwurf #197. Hier werden weder Kalenderdaten noch
Providerjobs oder Releases dieser PRs vorweggenommen.

Der gemeldete Bestand mit 18 Bewertungen, 0 von 36 geprüften Regeln und 73 Hinweisen
ist ein Ausgangsbefund des Nutzers. Er ist kein lokal reproduzierter Live-Test.
Gemäß [Prozessmodell](../domain/TRADING_PROCESS_MODEL.md),
[Buchungsvertrag](../trade-capture-safety.md), [Preisbezug](../monitoring-price-basis.md)
und [Bewertungsregeln](positions-table.md) bleiben Produktauswahl, Schwellen,
Freigaben, tatsächliche Ausführungen und Nachbereitung in der Hand des Nutzers.
Die folgende Matrix beschreibt das Ziel vor dem ersten Produktdiff.

| Ansicht | Ist und entbehrliche Eingabe | Automatisch nutzbar | Soll für den Nutzer | Verbleibender Nachweis |
|---|---|---|---|---|
| Instrument und Stammdaten | ISIN-Vorschau und separate Suche, WKN führt nicht direkt zur Buchung | Exakter Bestand, vorhandene Dokument- und Zuordnungsvorschau | Eine Kennung, Treffer und nächste Aktion | Kein Raten bei mehrdeutiger WKN, fehlendem Original oder Widerspruch |
| Tradeplan | Produktbindung vorhanden, manuelle Währungswahl trotz eindeutiger Notierung möglich | Basiswert, eindeutige Währung, Preisbasis des Scheins | Instrument übernehmen, Planannahmen und Freigabe bewusst festlegen | Abweichender Bezug bleibt auswählbar, Freigabe bleibt ausdrücklich |
| Erst- und Nachkauf | Produktübergabe aus Plan vorhanden, Direkteinstieg und Zusatzfelder verstreut | Gebundenes Produkt, Datums- und Währungsvorschlag | Datum, Stück und Preis prüfen, weitere Angaben aufklappen | Ausführung laut Bank korrigierbar, keine Übernahme eines Plankurses als Kauf |
| Überwachung | Neue Schwellen fragen zweimal Instrument und Währung ab | Eindeutige Produktbindung je Regel | Standardmäßig nur Stop und Ziel eingeben | Unbestätigte Altbindungen nicht umdeuten, keine Änderung bestehender Werte |
| Produkttermine | Wahl des Ausstiegslistings als Voraussetzung für gemeinsame Auswertung, kein Pflichtfeld der Kauf-API | Bestätigtes Produktende, separate letzte Handelstage je Handelsplatz | Nächster Termin und belegter Platz, frühester Vergleich nur zur Orientierung | Kalender und Originale je Aussage, keine allgemeine Verkaufsfrist oder Brokerzeit |
| Depot | Große Tabelle mit Quellen, keine direkte Kurszahl, Regelwerte und Termine verstreut | Gespeicherte Bewertung, Regelprüfung und Terminnachweise | Kompakte Zeile mit Stück, Einstand, Bewertung, G/V, Stop, Ziel, Termin und höchstens einer Handlung | Währungsqualifikation, Zeit und passende Regelidentität, keine Prüfung aus Umsatzkursen |
| Jetzt prüfen | Verwaltung, Alarme, Zustell- und Datenprobleme als einzelne Karten | Trade, Ursache und aktuelle offene Fakten | Handlungen priorisieren und Datenversorgung zusammenfassen | Offene Alarme und Historie erhalten, neue Daten nur nach fachlicher Bestätigung berücksichtigen |
| Details und Diagnose | Diagnosebereich vorhanden, technische Angaben auch im Alltag | Belege, Zeitstempel, Prüfgründe und Abrufstand | Herkunft, technische Ursachen und Lösungswege auf Anfrage | Keine neue Providerabfrage durch Lesen, keine erfundenen Folgeabrufe |
| Verkauf | Restmenge und Währungsvorschlag vorhanden, vorzeitige Platzwahl am Produkt | Position, Buchungsbeleg und historischer Ausführungsnachweis | Tatsächliche Teil- oder Vollausführung erfassen, Platz nur aus Buchung | Keine Ausführung aus einem Kursplatz ableiten, Bestandsdaten erhalten |
| Nachbereitung | Vollabschluss, Bruttoergebnis, Nachbeobachtung und Journal bestehen | Planversion, Buchungen und Kursverlauf | Bestehende Übergänge und Rückwege erhalten | Persönliche Bewertung, keine automatische Handelsentscheidung |

## So läuft ein Trade jetzt ab

1. **Instrument finden.** In „Tradeplan“ oder „Ausführungen“ reicht eine ISIN oder WKN. Ein eindeutiger Bestandstreffer führt direkt weiter. Bei einem neuen Produkt liefert die bestehende Vorschau die belegbaren Daten zu Emittent, Basiswert, Typ, Bezugsverhältnis und Laufzeit. Die Zuordnung bleibt vor der Übernahme überprüfbar. Bei mehreren oder widersprüchlichen Treffern wird nichts automatisch gebucht.
2. **Plan oder Direktkauf.** Die bestätigte Planversion übergibt den gewählten Schein. Beim Direktkauf entfällt der Umweg über einen Plan. Datum, Menge und tatsächlich ausgeführter Preis werden mit der Bankbuchung abgeglichen. Der Plankurs wird nie als Ausführung übernommen. Die Währung ist bei eindeutiger Datenlage vorbelegt und vor dem Speichern änderbar. Weitere Angaben lassen sich aufklappen. Eine unzulässige Stückzahl erscheint sowohl am Eingabefeld als auch in der Fehlerübersicht. Die übrigen Angaben bleiben stehen.
3. **Regeln einrichten.** Ein gebundener Plan behält seine Regeln. Nach einem Direktkauf führt der Link zur optionalen Eingabe von Stop und Ziel. Jede neu angelegte Regel bezieht sich bei eindeutiger Notierungswährung auf den gehaltenen Schein. Wer ausdrücklich den Basiswert überwachen will, kann den Bezug ändern. Speichern bleibt eine eigene Entscheidung.
4. **Depot beobachten.** Der Kopf zählt bewertete Positionen und tatsächlich geprüfte Regeln getrennt. Direkt neben dem Produkt stehen Prüfstatus, nächster belegter Termin und höchstens eine vorrangige Handlung. „Datenherkunft“ zeigt die Einzelbelege. „Überwachung“ führt zum konkreten Trade. „Datenquellen & Diagnose“ zeigt Versorgungsprobleme und Abrufstände.
5. **Verkauf erfassen.** Handelsplatz und Verkaufszeitpunkt werden erst bei der Ausführung in der Bank-App entschieden. „Verkauf erfassen“ öffnet den richtigen Trade mit der Restmenge. Bei Teilverkauf wird die Stückzahl angepasst. Die tatsächliche Währung ist korrigierbar. Der Buchungsverlauf zeigt einen Ausführungsplatz nur bei passendem, eindeutigem, wirksamem Verkaufsbeleg. Widerrufene oder fremde Nachweise liefern keinen Platz.
6. **Nachbereiten.** Ein Teilverkauf lässt die Restposition offen. Nach dem Vollabschluss bleiben Bruttoergebnis, wirksame Ausführungen, Korrekturhistorie, Nachbeobachtung und Journal über die bestehenden Wege erreichbar. Persönliche Schlussfolgerungen bleiben offen, bis der Nutzer sie festhält.

### Wie viele Eingaben entfallen?

Gezählt werden manuell zu belegende Angaben im beschriebenen Ablauf. Vorschläge, Schaltflächen, optionale Angaben und bereits vorher übernommene Daten zählen nicht als entfallene Pflichtfelder.

| Vorgang | Vorher | Jetzt | Ersparnis |
|---|---|---|---|
| Zwei neue Regeln nach Direktkauf bei eindeutigem Produkt und eindeutiger Währung | 2 Preise, 2 Bezugsentscheidungen und 2 Währungen | 2 Preise | **4 von 6 Angaben** |
| Neue einzelne Regel im selben Fall | Preis, Bezug, Währung | Preis | 2 von 3 Angaben |
| Kauf eines gebundenen Produkts | Datum, Menge und tatsächlicher Preis | Dieselben drei Ausführungsdaten, Währung prüfen | Keine Streichung von Buchungsdaten |
| Ausstiegsplatz für Terminprüfung | 1 Vorabentscheidung | 0 | Eine Entscheidung entfällt. Sie war kein Pflichtfeld der Kauf-API. |

Die erste Kennung wird einmal erfasst. Eine bereits gebundene Planversion benötigt keine neue Kennung. Fehlt eine verlässliche Währung oder widersprechen sich Belege, ist eine Klärung weiterhin erforderlich. Bei einer Altregel ohne bestätigten Bezug gilt die Ersparnis für neue Regeln nicht.

## Beispiele mit synthetischen Testdaten

| Ansicht | Sichtbare Aussage | Bedeutung |
|---|---|---|
| Depotkopf | 18 von 18 bewertet · 0 von 36 Stop-/Zielregeln geprüft | Kein Rückschluss von der Bewertungsquote auf die Regelprüfung |
| Muster AG · Call 30 · 03/27 | 500 Stück · Ø 1,20 EUR · Umsatz 1,08 EUR, indikativ und veraltet · Marktwert 540 EUR · G/V −60 EUR | Nur bei bestätigter einheitlicher Kostenwährung, ohne Gebühren oder FX-Annahme |
| Dieselbe Position | Stop 1,00 EUR und Ziel 2,15 EUR jeweils „Nicht geprüft“ · „Bestätigter Geldkurs fehlt.“ | Der Umsatz löst keine Regel aus. |
| Zwei Originale | Letzter Handelstag XFRA 28.12.2099 zur Orientierung, XSTU 29.12.2099 in den Details, Produktende 30.12.2099 | Kein allgemeiner Verkaufsschluss. Fehlende weitere Plätze entwerten das Produktende nicht. |
| Aktuelles | 73 einzelne Fakten aus 18 Positionen ergeben im Test eine persönliche Aufgabe und fünf Ursachengruppen. | Die Zahl im echten Depot hängt von den aktuell offenen Ursachen ab. |

### Nachweise, Grenzen und Bestand

- Ein bestätigter Stop-Treffer kann rot werden. Ein älterer offener Alarm ohne passenden aktuellen Nachweis bleibt prüfbedürftig. Die [Farben und Filter](positions-table.md) unterscheiden auch eine fehlende Regel von einer unauffälligen Prüfung.
- Der Lesepfad verwendet gespeicherte Kurse. Sparcero-Referenzen bleiben indikativ. Eine Regel für den Optionsschein benötigt den bestätigten Geldkurs und den dazu passenden abgeschlossenen Überwachungslauf. Abweichende Basiswertregeln benötigen die passende Zuordnung und einen abgeschlossenen Tageskurs. Die Anzeige prüft die Identität und Gültigkeit der Nachweise, berechnet keine neue Handelsentscheidung und startet keinen kostenpflichtigen Abruf.
- Nach Neustart, bei fehlendem Lauf oder nach einer Kursänderung kann die Anzeige vorübergehend „Nicht geprüft“ melden. Die Gültigkeitsgrenze kommt aus der bestehenden Kurs- bzw. Tagesdatenregel. Auch eine geöffnete Ansicht verliert am Ablauf die positive Kennzeichnung. Die nächste erfolgreiche Abfrage übernimmt neue Belege.
- „Jetzt prüfen“ priorisiert je Trade. Gemeinsame Ursachen stehen unter „Datenversorgung“. Beim erneuten Öffnen, bei Rückkehr zum Tab und über „Aktualisieren“ ersetzen erfolgreiche Lesevorgänge den vorherigen Stand. Fehler lassen ihn ausdrücklich als alten Stand sichtbar. Frühere Zustellfehler bleiben zugänglich. Die Gruppierung quittiert oder löscht keine Alarme.
- Eine deutsche ISIN aus einer WKN ist nur ein Suchkandidat. Für neue Produkte muss das Original die WKN bestätigen. Andernfalls wird die ISIN benötigt. Fehlende oder widersprüchliche Dokumente, Notierungen oder Termine bleiben offen. Die Kalendererinnerung braucht weiterhin passende Originale und einen belegten Handelskalender. Ein Tagesdatum liefert keine Uhrzeit der Bank.
- Es gibt keine Datenmigration und keine neuen Zugänge. Bestandsbuchungen, Preise, Schwellen, historische Platzangaben und bereits bestätigte Regelbindungen bleiben erhalten. Die Berechnung der Beträge und der Umgang mit uneinheitlichen Kostenwährungen bleiben unverändert.

### Abnahme und offene Arbeiten

- Die Browserfälle in `tests/e2e` prüfen unter anderem beide Kennungseinstiege, Planübergabe, Währungsübernahme, Korrekturen, Teilverkauf, fehlende und alte Kurse, mehrere Plätze, Rücksprung und schmale Bildschirme. PostgreSQL-Tests prüfen die Zuordnung von Belegen, Planversionen, Terminereignissen und historischen Zustellfehlern. Unit-Tests prüfen zusätzlich Kurswechsel, Ablaufzeiten und falsche Zuordnungen.
- Die 2027-Kalenderdaten und die erste Kursbeschaffung nach Einrichtung verbleiben in #419 und #420. Nach deren Integration sind die kombinierten Abläufe erneut zu prüfen. Bei großen Beständen sollte die Lesezeit mit vielen unterschiedlichen Dokumenten gemessen werden.
- Nach Freigabe mit dem echten Bestand nur lesend nachprüfen, wie viele Regeln einen qualifizierten Geldkurs haben und wie viele persönliche Aufgaben verbleiben. Das Umgruppieren verbessert die Lesbarkeit, schafft aber keine fehlenden Geldkurse. Keine Aussage über eine bereits installierte Änderung.

### Nachtrag: Bereits vorhandener offener Trade

Bei einem ausdrücklich abgelehnten Direktkauf (`409 OPEN_TRADE_EXISTS`) bleiben die
Eingaben stehen. **Eingaben zum Nachkauf mitnehmen** liest den betroffenen offenen
Trade erneut, überprüft die genaue Produktidentität und öffnet die vorhandene
Nachkauferfassung mit Menge, Preis, Datum/Uhrzeit und der ausdrücklich eingegebenen
Ausführungswährung. Es wird dabei nichts gebucht. Die vorhandenen Buchungen und der
Beleg sind vor **Nachkauf speichern** zu prüfen; der normale Schutz vor doppelter
Buchung bleibt erhalten. Eine aus einem Beleg ermittelte Währung wird erneut aus
dem belegten Kontext gelesen, statt sie in eine manuelle Bestätigung umzuwandeln.
Bei einer unlesbaren, geschlossenen oder fremden Position im Vorabgleich bleibt
die ursprüngliche Eingabe erhalten. Die Übergabe ist nur einmalig im Arbeitsspeicher
verfügbar; eine vollständige Seitenneuladung stellt sie nicht wieder her.

Die bereits vorhandene Anzeige des Ø-Einstands (einschließlich 4/3, Null und
fehlendem Wert) und deren Betragsberechnung werden nicht geändert.
