# US-Sektor- und Aktienscanner

## Bedienung

Unter **Marktanalyse → Marktüberblick → Sektor- und Aktienscanner** (direkt `/scanner`) einen stichtagsbezogenen Datenstand importieren und den Lauf starten. Die Laufhistorie zeigt auch ältere Ergebnisse. Ein Klick auf einen Sektor öffnet dessen Aktien, die Aktienkarte erläutert den Befund. „Handelsidee“ verlangt eine ausdrückliche Auswahl eines bestehenden US-Aktienlistings. Dazu müssen ISIN, Ticker und Börsenplatz der Quelle zum lokalen Basiswert passen. Der zuständige Candidate-Service verwaltet die Handelsidee. Die Tradeplanung bleibt eine eigene Nutzeraktion.

Mit der herunterladbaren synthetischen Vorlage lassen sich Import und Auswertung ohne Providerzugang erproben. Die Anwendung kennzeichnet die Datenart und den Umfang der Grundgesamtheit. Synthetische Titel sind für die Übernahme gesperrt. Der Scanner wird vom Nutzer ausgelöst. Lesen, Installation und Testlauf führen keine Provider- oder Modellaktivierung aus.

## Auswertung

- Die elf US-Select-Sector-SPDR-ETFs repräsentieren je einen Sektor. „Zufluss“ bedeutet Nettofondsfluss dieses ETFs in USD. Die Sektoren werden nach der Summe der letzten 20 US-Handelstage sortiert. Bis zu drei Sektoren mit strikt positivem Wert werden ausgewählt. Bei gleichen Beträgen gilt die alphabetische ETF-Reihenfolge. Tageswerte von null sind gültig. Eine fehlende Tageslieferung lässt das 20-Tage-Ranking offen. Daneben stehen die 5-Tage-Summe sowie der Anteil des 20-Tage-Zuflusses am Fondsvermögen vor Beginn des Fensters.
- Der direkte S&P-500-Kursindex (`SPX`) ist die Standardreferenz. `SPY` ist als ausdrücklich ausgewiesener ETF-Ersatz möglich. Kursvergleiche erfolgen auf splitbereinigter USD-Preisbasis. Die tatsächlich gültigen Indexmitglieder und GICS-Sektoren stammen aus dem datierten Mitgliederbeleg. Anzahl der Listings und Datenlücken bleiben sichtbar.
- Der Scanner verwendet FT-006 Trend/Momentum und die FT-005-Kandidatenregeln der zum Kenntniszeitpunkt wirksamen Modellaktivierung. Positive relative Stärke verlangt über 60 Handelsintervalle mehr als zwei Prozentpunkte Mehrrendite, sowohl Sektor gegen Markt als auch Aktie gegen Sektor. Innerhalb eines Sektors ordnet die Ansicht nach der Mehrrendite der Aktie. Ohne eine am Kenntnisstichtag aktive Kandidatenversion bleiben Markt- und Zuflusszahlen lesbar. Den vorhandenen Aktivierungsstand kann der Nutzer unter **Modellverbesserung** prüfen. Eine spätere Aktivierung gilt erst ab ihrem tatsächlichen Zeitpunkt.
- Die Aktienkarte enthält Schlusskurs, GD50/GD200, das Hoch über 252 Sitzungen und den Abstand dazu. Für die fundamentale Einordnung dienen Umsatz- und EPS-Wachstum, Ausblick, erwartetes KGV und bis zu vier direkte Wettbewerber. Angaben haben Quelle und Kenntniszeitpunkt. Einstieg, Stopp und Ziele sind dokumentierte Annahmen. Das CRV bis Ziel 1 ist `(Ziel 1 − Einstieg) / (Einstieg − Stopp)`. Bei vollständigen Daten, technischer Qualifikation und einem schlüssigen Szenario mit CRV über 2 wird die Idee zur manuellen Prüfung hervorgehoben.
- Das Screening nach Aufwärtstrend, Fundamentaldaten und CRV sowie die Darstellung von GD50/GD200 und Wettbewerbern orientieren sich an der [öffentlichen HEBELTRADER-Leseprobe](https://cdn.boersenmedien.com/public/4576d341-2a42-407f-a1ed-e14469510c48/Hebeltrader_2026-04_LESEPROBE.pdf). Universum, ETF-Zuflussrang und Zeitfenster sind Regeln dieses Workspace-Piloten.

## Marktdaten importieren

Die JSON-Vorlage in der Oberfläche dokumentiert das vollständige Eingabeformat. Auch große Datensätze lassen sich aus Sammeldateien vorbereiten. Der folgende Aufruf im Repository benötigt nur Python 3.11 oder neuer und schreibt eine neue Datei.

```bash
python3 scripts/scanner-data.py /pfad/zum/tagesexport /pfad/zum/scanner-import.json
```

| Datei im Tagesexport | Inhalt |
|---|---|
| `manifest.json` | Siehe Beispiel unten. `known_at` ist der späteste zugelassene Informationsstand. |
| `sessions.csv` | Spalte `date`, US-Handelstage aufsteigend bis einschließlich `as_of`. Für alle Anzeigen 252 Sitzungen liefern, maximal 260. |
| `members.csv` | `symbol,name,sector,valid_from,valid_to,source,known_at`; optional `isin,mic` für Handelsideen. Sektor als zweistelliger GICS-Code, `valid_to` exklusiv oder leer. Die Grundgesamtheit stammt aus dem am Stichtag gültigen Indexbestand. |
| `prices.csv` | `symbol,date,open,high,low,close,source,known_at,quality_status`; optional `volume,warnings`. Eine Zeile je Handelstag und Symbol für Index, Sektor-ETFs und Aktien. USD-OHLC konsistent splitbereinigt. Qualitätsflag aus der Quelle übernehmen. Eine unbekannte Qualität als `UNKNOWN` kennzeichnen. |
| `flows.csv` | `sector,etf,date,net_flow_usd,prior_aum_usd,source,known_at`. Mindestens die letzten 20 Handelstage je ETF. Vermögen am vorherigen Handelstag, leere Werte bei fehlendem Beleg. |
| `fundamentals.json` | Optionales Array mit `symbol,period_end,known_at,source,revenue_growth_pct,eps_growth_pct,outlook,forward_pe,peers`. Peers enthalten `symbol,forward_pe`. Prozentwerte in Prozentpunkten der Skala 100, etwa 5.2 für 5,2 %. |
| `setups.json` | Optionales Array mit `symbol,as_of,known_at,source,entry,stop,target1,target2`. Die Quelle sollte die Ableitung der Marken dokumentieren. |

Beispielheader für einen **Teilexport**. Den erwarteten Mitgliederumfang aus dem tatsächlichen Indexbeleg übernehmen.

```json
{"schema_version":"1","data_kind":"MARKET","universe_scope":"PARTIAL","expected_member_count":503,"as_of":"2026-11-30","known_at":"2026-12-03T22:00:00Z","benchmark_symbol":"SPX","price_basis":"SPLIT_ADJUSTED_USD_PRICE","source":"Kennung und Revision des eigenen lizenzierten Tagesexports"}
```

Datumsspalten verwenden ISO-Daten, Kenntniszeiten ISO-Zeitstempel mit UTC-Offset. Bereits ausgewertete Läufe behalten ihren Datenstand und ihre Modellzuordnung. Für neu veröffentlichte Zahlen einen weiteren Datenstand importieren. Normierte Eingaben gleicher Herkunft und mit identischen Werten lassen sich ohne doppelte Anlage erneut liefern. Das API-Limit beträgt 32 MiB pro Import.

### ETF Global über Intrinio

Mit eigenem freigeschalteten Zugang für **ETF Global ETF Fund Flows** kann der vorhandene CSV-Import die elf ETFs in einem Schritt abrufen. Den Schlüssel im bereits gesetzten `INTRINIO_API_KEY` bereitstellen. Der Befehl sendet elf tickerbezogene Abrufe, bei Bedarf mit Folgeseiten. Er ist von Installation und automatischem Hintergrundbetrieb getrennt.

```bash
python3 scripts/scanner-flows.py /pfad/zum/tagesexport/sessions.csv /pfad/zum/tagesexport/flows.csv
```

Der Adapter verwendet die gemeldeten Nettofondsflüsse. Für das vorherige Fondsvermögen multipliziert er NAV mit ausstehenden Anteilen des unmittelbar vorangehenden Handelstags. Bei Korrekturen gilt das jüngste gelieferte Dateidatum je Wertstichtag. Als konservativer Kenntniszeitpunkt gilt der tatsächliche Abruf. Altwerte, die erst heute beschafft werden, erlauben folglich keinen knapp danach schon abgeschlossenen historischen 20-Tage-Vergleich. Historische Tests benötigen archivierte, datierte Lieferstände. Der Schlüssel bleibt im HTTP-Header. Lizenz, Abdeckung und Datenrechte richten sich nach dem eigenen Datenvertrag. [Anbieter-Dokumentation](https://docs.intrinio.com/documentation/web_api/get_etf_global_etf_fund_flows_v2)

### Aktien- und ETF-Kurse mit Alpaca SIP

Mit dem vorhandenen Backend-Python (3.12) und einem eigenen Zugang zu den historischen SIP-Daten lassen sich die Kurse für die Mitglieder aus `members.csv` und die elf Sektor-ETFs gemeinsam abrufen. `APCA_API_KEY_ID` und `APCA_API_SECRET_KEY` als Umgebungsvariablen setzen. Bei `benchmark_symbol: "SPX"` eine datierte CSV des direkten S&P-500-Kursindex im oben beschriebenen `prices.csv`-Format angeben. Bei `"SPY"` entfällt `--spx-csv`, der ETF wird im selben Abruf berücksichtigt.

```bash
backend/.venv/bin/python scripts/scanner-prices.py /pfad/zum/tagesexport /pfad/zum/tagesexport/prices.csv --spx-csv /pfad/zur/spx-originalreihe.csv
```

Der Abruf verwendet Tagesbalken in USD mit Splitbereinigung, den Symbolstand am Bewertungsstichtag und alle zugehörigen Folgeseiten. Zur bisherigen Symbolhistorie gilt die Zuordnung des Anbieters. Die Quelle und die tatsächliche Empfangszeit werden mit jedem Kurs gespeichert. Das API liefert für diese Balken keinen Originalqualitätsstatus, deshalb steht im Import `UNKNOWN`. Die Ausgabe nennt je unvollständigem Symbol die Zahl der vorhandenen und erwarteten Handelstage. Beim direkten Index bleiben Quelle und Kenntniszeit der eigenen Lieferung erhalten. Setze den Kenntnisstand im Manifest auf den spätesten tatsächlich verfügbaren Datenstand. [Alpaca Historical Bars](https://docs.alpaca.markets/us/reference/stockbars)

## Historischen Lauf belegen

Die normale Pilotansicht liest weiterhin das Importformat 1. Neue Auswertungen zeigen zusätzlich den Nenner, die technisch auswertbaren Aktien, Ausschlüsse und die beiden Vergleichsgruppen. Bei fehlendem Zuflussranking bleibt die gefilterte Gruppe offen. Alte Läufe bleiben als Archiv sichtbar.

Für den historischen Vergleich den [Studienvertrag](../planning/P2_SCANNER.md) beachten. Im Manifest den optionalen Block `study` mit `source`, `as_of`, `known_at`, `roster_sha256`, `history_rights`, `rights_reference` und `adjustments_reference` ergänzen. Jede Aktie benötigt ISIN und MIC. In `flows.csv` die zusätzlichen Spalten `file_date`, `reported_at`, `prior_aum_date`, `prior_aum_file_date`, `prior_aum_reported_at` für nachgewiesene Meldungen führen. Der Intrinio-Adapter übernimmt verfügbare Dateidaten. Genaue Veröffentlichungszeiten bleiben ohne Originalbeleg leer.

## Mehrwert des Zuflussfilters prüfen

In der Laufansicht den Ergebnisexport speichern. Die Studienrechnung prüft Stichtag, Mitgliederzahl und Gruppen vor der Auswertung. Sie berechnet die Prüfsumme aus den tatsächlich zugeordneten Symbolen, ISIN, MIC und Sektoren neu. Gemeinsame Mittelwerte setzen dieselbe Benchmark, Scanner- und Trendversion, Kandidatenversion und Regeldefinition voraus. Ein alter Export ohne Studienbeleg oder ein unvollständiges Quellenpaket reicht dafür nicht aus. Ein später rekonstruierter Lauf bleibt gesondert bezeichnet. Die Kalenderdatei enthält alle betreffenden Sitzungen einschließlich der Nachbeobachtung.

In `folgekurse.csv` die Spalten `symbol,isin,mic,date,close,known_at,quality_status,price_basis,source,adjustments_reference,history_rights,rights_reference` verwenden. `source` bezeichnet die konkrete Lieferrevision. Für die Referenz das im Lauf verwendete Symbol SPX oder SPY mit leeren ISIN- und MIC-Feldern angeben. Für Aktien gilt die historische ISIN mit MIC. Nur `VALID` und `SPLIT_ADJUSTED_USD_PRICE` mit belegtem Nutzungsrecht `PERMITTED` verwenden. Ein Tag ohne qualifizierte Lieferung bleibt offen. Jede Spalte genau einmal benennen und alle Zeilen mit derselben Feldzahl liefern. Leere Quellen- oder Rechtebelege sperren die Auswertung.

Mit `--observed-at` den tatsächlichen Auswertungszeitpunkt samt UTC-Offset festlegen. Das folgende Beispiel setzt den 24. Dezember 2026 um 20 Uhr UTC voraus. Jeder Lauf muss dann bereits gespeichert sein. Für jeden gültigen Folgekurs liegt der belegte Kenntniszeitpunkt `known_at` zwischen dem jeweiligen XNYS-Schluss und dem Auswertungszeitpunkt. Der Vergleich berücksichtigt verkürzte Sitzungen und weist spätere oder vorzeitig datierte Kurse zurück. Ein offener Horizont bleibt auch bei vollständig vorliegendem Sitzungskalender offen.

```bash
backend/.venv/bin/python scripts/scanner-compare.py --observed-at 2026-12-24T20:00:00Z --sessions handelstage.csv --prices folgekurse.csv lauf-1.json lauf-2.json
```

Die Vergleichsgruppe umfasst alle technisch qualifizierten Aktien, die gefilterte Gruppe deren Teilmenge aus den bis zu drei positiven Zuflusssektoren. Gemessen wird vom Schluss der ersten US-Sitzung nach dem Kenntnistag bis zum Schluss 20 Handelsintervalle später. Der Bericht nennt je Lauf und insgesamt die Ideenanzahl, auswertbare und fehlende Verläufe, die durchschnittliche Mehrrendite gegen dieselbe Benchmark und den größten zwischenzeitlichen Rückgang vom jeweiligen Hoch auf Schlusskursbasis. Mehrere Signale zählen als einzelne Beobachtungen, auch wenn sich ihre Zeiträume überschneiden. Das Ergebnis ist als Studienrechnung vor Kosten (`STUDY_ONLY`) gekennzeichnet und enthält den Auswertungszeitpunkt sowie den Modellstand. Mangelnde Daten und ausstehende Horizonte bleiben sichtbar.
