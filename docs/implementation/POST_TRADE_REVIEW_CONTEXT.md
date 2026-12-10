# Nachbereitung: ursprünglicher Plan, Buchungen, Kursverlauf und Gesamtergebnis

## Auftrag und Umfang

Der Auftrag vom 09.12.2026 ergänzt vor den bestehenden Bewertungsfeldern die
Fragen **Was war geplant? Was wurde tatsächlich gemacht? Wie hat sich der Kurs
entwickelt?** Die Arbeitsgrundlage ist Main
`4a02824d652d97524eae63e5bc9a46a6bf828040` einschließlich der Optionsscheinbindung
aus PR #389. Der separate Branch heißt
`feature/post-trade-plan-verlauf-ergebnis`. Arbeits- und Abnahmestatus bleiben
im [Product Backlog, PB-019](../planning/PRODUCT_BACKLOG.md#pb-019-review-context).

Der anschließende Nutzerauftrag gibt den Merge bei grünen Prüfungen und die
PC-Bereitstellung frei. PR #392 wurde mit
`0d21146549b913fb3cf126c2e143280f3a18ec7e` integriert. Der danach parallel
integrierte [gemeinsame Versionsschnitt v1.5.64](../releases/V1.5.64-MANAGED-GETTEX-OPT-IN.md)
aus PR #390 enthält diese Nachbereitung vollständig; sein Main-Commit ist
`5fda1a7f0f9cda6f3339abeee0d1a8baf074e46c`. Dessen eigene Main-Gates und
zurückgelesener Tag bestimmen die PC-Bereitstellung. Wegen des gleichzeitig
geänderten Updatehelfervertrags ist der dazu qualifizierte neue Launcher nötig.
Der normale Updateaufruf erhält die bestehenden Einstellungen; der
Nachbereitungsauftrag aktiviert keine zusätzliche gettex-Automatik.

Die Erweiterung verwendet bestehende Quellen und Berechnungen. Sie ergänzt
keine Handelsentscheidung und keinen Bewertungsmaßstab. Die spätere
Kursentwicklung dient dem Lernen; die vier Bewertungen werden weiterhin nur
durch den Benutzer gespeichert. Ein Gewinn oder ein späteres Tageshoch setzt
keine Bewertung auf „Gut“.

Die vorhandenen Regeln aus PB-018/PB-019, dem
[Development Guide](../technical/DEVELOPMENT_GUIDE.md), den
[Coding Standards](../technical/CODING_STANDARDS.md), der
[Frontendarchitektur](../architecture/FRONTEND_ARCHITECTURE.md) und dem
[Visualisierungsvertrag](../ui/ux4-visualization-contract.md) gelten weiter.
Der Vergleich bezieht sich auf heute gespeicherte, wirksame Quellen; er ist
keine Rekonstruktion des damaligen Wissensstands.

## Repositorybefund

Die folgenden integrierten Arbeiten sind die Grundlage dieses Schnitts:

| Quelle | Wiederverwendeter Umfang |
|---|---|
| [PB-018](../planning/PRODUCT_BACKLOG.md#pb-018-observation) | Wirtschaftlicher Vollausstieg, gespeicherte Nachbeobachtung und Auswahl von bis zu 20 vorhandenen Tagesbeobachtungen nach dem Ausstieg. |
| [PR #270](https://github.com/burckhju/trading-workspace/pull/270), [ADR-S10-009](../decisions/ADR-S10-009-CLOSED-TRADE-COHORT-AND-GROSS-RESULT.md) | „Trades mit Vollabschluss im Zeitraum“ und `closed-trade-gross-v1`: gesamte wirksame Lebenszeit, tatsächlicher Vollabschluss, vollständige Währungsqualifikation. |
| [PR #272](https://github.com/burckhju/trading-workspace/pull/272), [PR #273](https://github.com/burckhju/trading-workspace/pull/273) | Exakte Plan-, Buchungs-, Bewertungs-, Journal- und Lernbelegquellen; historische Versionsbindungen ohne Ersatz durch den neuesten Stand. |
| [PR #195](https://github.com/burckhju/trading-workspace/pull/195), [PR #200](https://github.com/burckhju/trading-workspace/pull/200) | Ausführungsdatum, bekannte Uhrzeit, Zeitzone und Erfassungszeit sind unterschiedliche Angaben. |
| [PR #259](https://github.com/burckhju/trading-workspace/pull/259), [PR #283](https://github.com/burckhju/trading-workspace/pull/283) | Versionsgebundene Übergabe, Rücklesen und Sperren während laufender Bewertungsbefehle bzw. übergeordneter Aktualisierung. |
| [PR #316](https://github.com/burckhju/trading-workspace/pull/316) | Bestehende Charttechnik, getrennte Preisgrößen, zugängliche Originalwerttabellen und ehrliche Datenlücken. |

PB-018 und PB-019 sind Backlogkennungen. Bei der Bestandsaufnahme bestanden
keine offenen GitHub-Issues und zwölf offene PRs. Insbesondere der offene
Draft #391 (Erstkauf aus gebundenem Plan), der ältere Chartentwurf #205 und
die Währungsmaintenance #335 wurden nicht übernommen. Die Überschneidung
mit #391 betrifft unter anderem den Nachbereitungshost und den Product
Backlog und muss bei späterer Integration anhand des dann aktuellen Main
erneut geprüft werden.

## Datenweg bis zur Speicherung

`GET /api/v1/post-trade/trades/{trade_id}/review-context` liefert eine zusätzliche
lesende Projektion. Ein eigener kurzer PostgreSQL-Lesevorgang mit
`REPEATABLE READ READ ONLY`, abgeschaltetem Autoflush und bestehender
Statementgrenze hält die gelesenen Fakten zusammen. Es gibt keinen
Providerabruf, keine Reparatur und keine Änderung einer Bewertung. Die
bestehenden Schreibendpunkte und deren Request-/Responseverträge bleiben
erhalten.

| Anzeige | Gespeicherte Quelle und vorhandener Auswertungsweg | Grenze |
|---|---|---|
| Tatsächliche Käufe, Nachkäufe und Verkäufe | `trades`, `execution_records`, deren Ersetzungen, `execution_currency_confirmations` und `currency_source_evidence`; `RealizedGrossSnapshotReader` und die Quellen des bestehenden Abschlussberichts | Ersetzte Buchungen sind historische Quellen und werden nicht erneut als wirksame Ausführung gezählt. |
| Erster Kauf und tatsächlicher Vollausstieg | Vollständige wirksame Ausführungshistorie; `PositionProjector.project_with_trace()` und `closing_execution_id` des Abschlussberichts | Ein gesetztes Abschlusskennzeichen, Storno oder fehlende Position beweist keinen Vollverkauf. |
| Gesamtes tatsächliches Ergebnis | `closed-trade-gross-v1`, vorhandene Durchschnittskostenprojektion und deren ungerundetes Bruttoergebnis; Einstand/Erlöse aus den gespeicherten `ExecutionRecord.gross_amount`-Werten | Alle Käufe und Verkäufe müssen eine gemeinsame belegte Währung haben. Es gibt keine Fremdwährungsumrechnung. |
| Ursprünglicher Plan | `trades.trade_plan_id` und `trades.trade_plan_version_id` führen exakt zu `trade_plans`, `trade_plan_versions` und `trade_plan_targets` | Fehlende oder widersprüchliche Bindung erhält keinen Ersatz durch den aktuellen Plan. |
| Spätere Planversionen | Weitere gespeicherte Versionen desselben Plans nach der gebundenen Version | Eigene Versionskennung, Erstellzeit und Änderungsgrund; keine nachträgliche Übernahme in die Originalanzeige. |
| Managementänderungen | `trade_management_events`, wirksame Ersetzungen, `effective_at` und jeweilige `price_binding` | Stop/Ziel nur auf der Achse der belegten Instrumentkennung und Währung. Unbekannter Kursbezug bleibt als Lücke sichtbar. |
| Optionsscheinkurse | `warrant_quote_samples`; vorhandener `QuoteHistoryReader.prices()` und `compose_price_history()` | Nur vorhandene qualifizierte Kurspunkte. Kauf-/Verkaufspreise erzeugen keine Kurslinie. Stichprobengrenzen bleiben erkennbar. |
| Basiswertkurse | In `post_trade_observations.underlying_listing_id` gespeicherte historische Notierung, `daily_prices`, vorhandener `ChartService` und Zeitreihenleser | Kein stiller Wechsel zur heutigen Hauptnotierung. Fehlende Notierung oder Preise werden erklärt. |
| Nachbeobachtung | Vorhandene FT-011-Auswahl `select_observation_points()` nach dem tatsächlichen Ausstiegsdatum | Bis zu 20 vorhandene Tagesbeobachtungen; keine künstlich ergänzten Handelstage. |
| Bewertungs-/Journal-/Lernbelegquellen | Bestehende `exit_reviews`, `exit_review_versions` und bisherige Journal-/Materialisierungsdienste | Der neue Lesevorgang wird weder in bestehende Fingerprints aufgenommen noch zum zusätzlichen Finalisierungs- oder Übergabegate. |

Das aktuelle Produkt-/Basiswertetikett dient der Orientierung. Historische
Identität, Planversion und Kursnotierung werden gesondert belegt. Ein Ausfall
der neuen Übersicht überschreibt keine Eingabe und verhindert keine ansonsten
zulässige bestehende Bewertungsaktion. Das erneute Laden der Übersicht ist
ein eigener lesender Vorgang. Veraltete Antworten nach Tradewechsel oder
erneuter Abfrage werden verworfen.

## Darstellung und fachliche Grenzen

### Plan

Die gebundene Originalversion zeigt These/Begründung, geplanten Einstieg,
Stop/Invalidierung, Ziele und die Originalnotizen. FT-007 definiert diese
Planpreise als **Basiswertpreise in der Einstiegswährung**. Sie werden nicht
auf der Optionsscheinachse dargestellt.

Das bestehende Planschema besitzt keine strukturierten Teilverkaufsquoten.
Dokumentierte Regeln können in Zielbegründungen oder Risikonotizen stehen;
die Übersicht zeigt diese Texte im Wortlaut. Sie extrahiert daraus keine
vermeintlich verbindliche Stückzahl. Fehlen entsprechende Texte, bleibt das
sichtbar. Externe Trades und fehlende Planversionen behalten Buchungen,
Kursansicht und Ergebnisanzeige.

### Kursverlauf und Buchungen

Die bestehenden Renderer `PositionPricePlot` und `TimeSeriesChart` erhalten
optionale Darstellungsparameter. Ihre bisherigen Standardansichten bleiben
unverändert. Der Nachbereitungsbereich verwendet dieselbe Tagesachse vom
ersten Kauf bis zur vorhandenen Nachbeobachtung und getrennte, beschriftete
Preisachsen für Optionsschein und Basiswert. Unterschiedliche
Optionsscheinwährungen erhalten getrennte Darstellungen.

Der Vollausstieg markiert die Grenze zwischen tatsächlicher Haltedauer und
optisch abgesetzter Nachbeobachtung. Die Auflösung der gemeinsamen Achse ist
ein Kalendertag. Eine bekannte genaue Ausführungszeit bleibt im Marker und in
der Buchungstabelle erhalten. Bei `DATE_ONLY` steht ausdrücklich „Uhrzeit nicht
dokumentiert“; der interne Sortieranker wird nicht als Ausführungszeit gezeigt.

Einzelne Buchungsmarker bleiben auch ohne Optionsscheinkurse sichtbar.
Unbekannte Währung oder unzureichende Datumsbelege rechtfertigen keinen
Preisachsenmarker: Die Buchung bleibt mit gespeichertem Preis, Stückzahl,
Datum, Währungsstatus und Erklärung in der vollständigen Tabelle. Tabellen
bleiben auch beim Lade- oder Darstellungsfehler eines Diagramms zugänglich.

### Ergebnis

Ein Trade mit Vollabschluss im Januar kann ein Dezember-Teilergebnis enthalten.
Die Übersicht übernimmt deshalb das **gesamte** Ergebnis des Abschlussowners
und nicht die Summe der Januarverkäufe. Der bestehende Währungsresolver und
die vorhandenen Rundungsregeln bleiben zuständig. React formatiert bereits
berechnete Werte; es führt keine zweite Gewinnberechnung aus.

Gebühren sind im gegenwärtigen Ausführungsmodell nicht vollständig erfasst.
`net_pnl` bleibt deshalb `null` mit `FEES_NOT_RECORDED`. Die Oberfläche zeigt
keinen scheinbaren Nettogewinn und setzt fehlende Gebühren nicht auf null.
Unbekannte, gemischte oder widersprüchliche Ausführungswährungen verhindern
das monetäre Gesamtergebnis, lassen aber die Einzelbelege sichtbar.

### Deutsche Bewertungsansicht

Sichtbare Status- und Auswahltexte lauten unter anderem „Laufend“,
„Abgeschlossen“, „Entwurf“, „Finalisiert“, „Aktuell“, „Veraltet“,
„Zeitpunkt des Ausstiegs“, „Planbefolgung“, „Risikoentscheidung“,
„Gesamtbewertung“ und „Nicht beurteilbar“. Interne Werte wie `GOOD`,
`NOT_ASSESSABLE`, `DRAFT` oder `STALE`, URLs, Hashziele, Versionskennungen und
Idempotenzschlüssel bleiben unverändert. Technische oder unbekannte Fehler
erhalten eine deutsche Meldung.

## Genau ein vorbereitetes Folgeszenario

**Fragestellung:** „Was wäre gewesen, wenn die beim ersten Teilverkauf verkaufte
Stückzahl bis zum tatsächlichen Vollausstieg gehalten worden wäre?“

Dieser Schnitt implementiert keine Szenariozahl. Das folgende Protokoll ist
die Vorbereitung dieses einen späteren Vergleichs; es ist keine Voraussetzung
für die neue Übersicht und verändert das tatsächliche Ergebnis nicht.

1. Der bestehende Ausführungsowner identifiziert aus den wirksamen Quellen den
   ersten echten Teilverkauf, seine genaue Stückzahl und den tatsächlichen
   Vollausstieg. Ein Vollverkauf ohne vorangegangenen Teilverkauf erfüllt das
   Szenario nicht. Ersetzungen/Korrekturen bleiben an konkrete Quellen gebunden.
2. Der Vergleichszeitpunkt ist der tatsächliche Vollausstieg. Ist nur ein Datum
   bekannt, darf kein künstlicher Intradayzeitpunkt eingesetzt werden. Ein
   späterer Folgeauftrag muss die dann zulässige Zeitqualifikation ausdrücklich
   bestimmen; bis dahin ist eine zeitpunktgenaue Zahl nicht belastbar.
3. Die Preisbasis muss denselben Optionsschein, eine passende Währung,
   unveränderte bzw. vollständig belegte Produkteinheit und einen am
   Vergleichszeitpunkt gültigen Produktstatus nachweisen. Kursart, Handelsplatz,
   Originalkurszeit, Quellenkennung und Qualitätsgrenzen gehören zum Beleg.
   Ein späteres Tageshoch des Basiswerts erfüllt keine dieser Anforderungen.
4. Die vorhandene letzte Ausführung beweist nur den tatsächlich ausgeführten
   Umsatz. Sie belegt keine Handelbarkeit der zusätzlich gehaltenen Stückzahl
   zum selben Preis. Ein späterer Zahlenvergleich muss daher ausdrücklich
   zwischen einer mathematischen Preisannahme und belegbarer Handelbarkeit
   unterscheiden; Gebühren, Liquidität, Spread und zusätzliche Menge dürfen
   nicht stillschweigend bestätigt werden.
5. Fehlt eine notwendige Grundlage, lautet der sichtbare Zustand
   **„Nicht belastbar berechenbar“**, ergänzt um die konkreten fehlenden
   Nachweise. Es gibt keinen Ersatz durch einen Basiswertkurs, den heutigen
   Produktstatus, einen interpolierten Kurs oder eine Währungsumrechnung.
6. Ein eventuell später qualifizierter Bruttovergleich erhält einen eigenen
   Abschnitt mit Annahmen, Quellen und Vergleichszeitpunkt. Er wird weder zu den
   tatsächlichen Erlösen addiert noch als realisierter Gewinn oder automatische
   Bewertung gespeichert.

Es werden in diesem Schnitt keine weiteren „Was-wäre-wenn“-Varianten oder
Optimierungen vorbereitet.

## Synthetische Abnahme

Der vorhandene native Test
`tests/e2e/post-trade-journal-postgres.spec.ts` behält seine Testidentität und
die bestehenden Schutzbedingungen. Seine Erweiterung verwendet einen
eigenständigen synthetischen Trade mit derselben bereits angelegten
Testprodukt-/Emittentenidentität. Ein zusätzlicher Seeder läuft nur nach
derselben Prüfung der eigens angelegten, wegwerfbaren CI-Datenbank. Es gibt
keinen zweiten freizügigen Schreibtest-Runner.

Der unabhängige Referenzfall enthält:

| Ereignis | Stückzahl | Preis | Bruttobetrag |
|---|---:|---:|---:|
| Kauf am 20.12.2025 | 100 | 2,00 EUR | 200,00 EUR Einstand |
| Nachkauf am 22.12.2025, bekannte Uhrzeit | 100 | 4,00 EUR | 400,00 EUR Einstand |
| Erster Teilverkauf am 29.12.2025 | 50 | 4,00 EUR | 200,00 EUR Erlös |
| Zweiter Teilverkauf am 03.01.2026 | 50 | 5,00 EUR | 250,00 EUR Erlös |
| Vollausstieg am 07.01.2026 | 100 | 2,00 EUR | 200,00 EUR Erlös |

Erwartung: **600,00 EUR Einstand, 650,00 EUR Erlös, 50,00 EUR realisierter
Bruttogewinn**. Die Januarverkäufe allein ergeben 0,00 EUR Brutto und dürfen
das vollständige Tradeergebnis nicht ersetzen. Der Abschlussbericht für
Januar und die neue Nachbereitung müssen dasselbe vollständige Ergebnis und
alle drei Verkaufsbeiträge belegen.

Zusätzlich werden Originalplan und spätere Änderung, getrennte Preisachsen,
bekannte/fehlende Uhrzeit, fehlende Optionsscheinkurse, unvollständige
Basiswerthistorie, externe Trades ohne Plan, fehlende Gebühren und unklare
Währung geprüft. Der vorhandene Journalfall erhält seine Prüfungen für
Entwurf, Finalisierung, Quellenkorrektur, Folgeversion und Erkenntnisübergabe.
Ein Datenbankvergleich vor und nach dem neuen Leseendpunkt belegt dessen
Nichtmutation.

### Technische Prüfungen und Ergebnisbindung

Die Umsetzung ist in [PR #392](https://github.com/burckhju/trading-workspace/pull/392)
integriert. Dessen Prüfprotokoll nennt den abschließenden vollständigen Head,
die tatsächlichen CI-Läufe und deren Ergebnisse. Nur zum jeweiligen Head
gehörende Prüfungen gelten als Nachweis; ältere grüne Läufe sind kein Ersatz.

Der nachfolgende [PR #393](https://github.com/burckhju/trading-workspace/pull/393)
wartet im vorhandenen Browsertest nach einem Viewportwechsel auf das gerenderte
Layout: Die Bedingung bleibt `scrollWidth - innerWidth <= 0`, ohne Pixeltoleranz
oder geänderte Test-Timeouts und Retryregeln. Eine frühere Einzelmessung rund
fünf Millisekunden nach dem Wechsel auf 320 Pixel war einmal fehlgeschlagen;
der automatische Retry bestand. Auf dem isolierten Korrekturhead `282ee5b8`
bestand der Smoke mit 211 Fällen ohne Flake. Die anschließende Aktualisierung
auf den gemeinsamen Versionsstand benötigt eigene PR-Gates. Dieser Test- und
Statusnachtrag wird erst nach Veröffentlichung von v1.5.64 integriert, damit
er den bestehenden Publisher nicht durch einen neueren Main ohne die drei
erforderlichen natürlichen Pushläufe blockiert. Er ändert keinen Anwendungscode,
keine Version und keinen Updatevertrag.

Bei der lokalen Qualifikation am 09.12.2026 wurden folgende Prüfungen
erfolgreich ausgeführt:

| Prüfung | Ergebnis |
|---|---|
| Frontend vollständig, Node 22.16 | 216 Testdateien, 2.898 Tests; Zeilen/Statements 96,38 %, Funktionen 92,39 %, Verzweigungen 90,82 %. Typecheck, ESLint, Prettier und Produktionsbuild bestanden. |
| Backend, betroffene bestehende Owner | 882 Tests für Nachbereitung, Ergebnis und Ausführungen bestanden; zusätzliche neue Kontext-/Reader-/API- und Chartfälle separat bestanden. Ruff, Black und mypy für 700 Anwendungsdateien bestanden. |
| Browser, synthetischer Produktions-Preview | 16 Fälle ohne Skip/Flake bestanden; neue Kontextfälle plus bestehende Journal-, Übergabe-, Erkenntnis- und Navigationsfälle. Nach der letzten Hinweisübersetzung erneut fünf Übergabefälle bestanden. |
| Schutzverträge des nativen Runners | 91 Python-Contractfälle und neun API-Guardfälle bestanden; native Testidentitäten unverändert. |

Der lokale vollständige Backendlauf wurde nicht als bestanden gewertet:
Die Umgebung stellt keinen beschreibbaren temporären Bereich außerhalb eines
Git-Checkouts bereit; bestehende Tests für private Rechercheausgaben lehnen
diesen Zielpfad korrekt mit `OUTPUT_IN_GIT_REPOSITORY` ab. Der Lauf wurde
beendet, die Schutzregel unverändert gelassen. Die vollständige Backend- und
PostgreSQL-Qualifikation erfolgt deshalb in den unveränderten regulären
GitHub-Actions-Gates des PRs.

Diese technischen Nachweise ersetzen weder eine menschliche Fachabnahme noch
eine Installation auf dem Linux-PC.

## Im Browser prüfen

Für die Prüfung ausschließlich einen getrennten Entwicklungs-/Testcheckout
mit synthetischer Datenbank verwenden. Diese Anleitung ist kein Update- oder
Installationsauftrag für eine vorhandene PC-Installation.

1. Den Branch `feature/post-trade-plan-verlauf-ergebnis` im vorgesehenen
   Testcheckout öffnen und dessen vorhandene Backend-/Frontend-Startanleitung
   verwenden. Die Repository-Runner für echte PostgreSQL-Schreibtests sind
   ausdrücklich an ihren eigenen GitHub-Actions-Stack gebunden.
2. Einen synthetischen vollständig abgeschlossenen Trade im Depot öffnen und
   zur Nachbereitung wechseln, alternativ `/post-trade?trade_id=<synthetische-id>`.
   Den Tab **„Nachbeobachtung & Ausstiegsbewertung“** wählen.
3. Vor den Bewertungsfeldern Originalplan, datierte spätere Änderungen,
   Optionsschein-/Basiswertdiagramm, sämtliche Buchungen und das Gesamtergebnis
   prüfen. Originalquellen sind über die vorhandenen Quellenlinks erreichbar.
4. Bei einem Datum ohne Uhrzeit auf „Uhrzeit nicht dokumentiert“ achten. Ohne
   Optionsscheinhistorie müssen die Buchungsmarker und die Tabelle erhalten
   bleiben. Die nachgelagerte violette Fläche darf nicht zur Buchung werden.
5. Den Jahresgrenzenfall mit dem Abschlussbericht für Januar vergleichen:
   50,00 EUR für den gesamten Trade, trotz 0,00 EUR für die Januarverkäufe.
   Bei ungeklärter Währung darf keine dieser monetären Gesamtsummen erscheinen.
6. Einen Bewertungsentwurf mit **„Nicht beurteilbar“** speichern und erneut
   öffnen; eine finalisierte Bewertung bleibt schreibgeschützt. Quellenprüfung,
   neue Bewertungsversion, Journal und Übergabe an **„Erkenntnisse“** bleiben
   die bestehenden ausdrücklichen Aktionen.

Keine realen Depotdaten, Screenshots, lokalen Verbindungsdateien oder
Testartefakte gehören in den Commit. Branchbereitstellung, Review, Merge,
Release und PC-Installation sind getrennte Schritte.
