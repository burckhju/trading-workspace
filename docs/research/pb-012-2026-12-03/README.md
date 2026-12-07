# PB-012 · Sektorranking zum 3. Dezember 2026

**Ergebnis.** Der Scanner wählt XLK (Informationstechnologie), XLY (zyklischer Konsum) und XLP (Basiskonsum). Alle drei haben positive Nettozuflüsse über 20 US-Handelstage. Die übrigen acht Sektoren weisen Nettoabflüsse auf. Der Import umfasst 220 belegte Tageswerte und null Aktien. Die Aktienwirkung des Filters bleibt offen.

| Rang | ETF | 20 Handelstage in USD | 5 Handelstage in USD |
|---:|:---|---:|---:|
| 1 | XLK | +3.298.937.743 | +808.823.838 |
| 2 | XLY | +1.019.833.320 | +946.888.871 |
| 3 | XLP | +807.467.030 | +198.511.193 |

Alle elf Positionen stehen in **ranking.csv**. **scanner-import.json** ist der direkt importierbare Datenstand. **scanner-lauf.json** ist das unveränderte inhaltliche Ergebnis des über die API gespeicherten und wieder gelesenen Marktlaufs. Die Anzeige „PARTIAL“ bezieht sich auf das Aktienuniversum. Alle elf ETF-Reihen sind vollständig. Quelle der Zuflussdaten ist ETFIQ, Datenstand 3. Dezember 2026. [Fondsdateien und Attribution](quellen/fund-sources.json) · [ETFIQ-Methode](https://etfiq.com/methodology/flows)

## Wo und was geprüft wurde

Isolierte Linux-Umgebung, Git-Commit `1e798dc6e59806d7c62b5ed60dbba39d5aa098b9`, identisch mit Main und Tag v1.5.61 bei der Prüfung am 7. Dezember. Das Repository enthält PR #387 sowie den bereits veröffentlichten US-Piloten. Der PB-012-Eintrag dokumentiert die vom Betreiber am 6. Dezember bestätigte PC-Installation mit vier gesunden Diensten. Die vorliegende Prüfung lief in einem frischen PostgreSQL 17.12 mit der Alembic-Migrationskette bis `20261206_0062`. Die API wurde als ASGI-Anwendung über ihren regulären Router angesprochen. Der PC-Bedientest und die fachliche Nutzerabnahme sind offen. [PR #387](https://github.com/burckhju/trading-workspace/pull/387) · [Handbuch](https://github.com/burckhju/trading-workspace/blob/1e798dc6e59806d7c62b5ed60dbba39d5aa098b9/docs/features/US_SECTOR_FLOW_SCANNER.md) · [Backlog](https://github.com/burckhju/trading-workspace/blob/docs/depot-data-supply-20261120/docs/planning/PRODUCT_BACKLOG.md#pb-012-scanner)

42 gezielte Originaltests mit Python 3.12.16 bestanden. Geprüft wurden Scanner-Eingaben, Auswahlregeln sowie die Werkzeuge für Datei- und Kursimporte. Der synthetische Referenzlauf mit 252 Sitzungen und zwei Beispielmitgliedern ergab XLE, XLB und XLI. Demo und Marktstand durchliefen jeweils Import, Auswertung und Rücklesen. Die beiden POST-Aufrufe lieferten HTTP 201, das Rücklesen HTTP 200. Wiederholung lieferte dieselben Datensatz- und Lauf-IDs. Ein neuer Client las beide Läufe identisch. Die leere Testdatenbank enthielt keine Modellaktivierung. Die Auswertung der ETF-Zuflüsse gelang unabhängig davon. [Originaltests](pruefung/originaltests.txt) · [API-Protokoll](pruefung/api-protokoll.txt) · [Demoexport](pruefung/synthetischer-demolauf.json)

## Datenstand und Rechte

- **Fenster und Einheit.** 5. November bis 3. Dezember 2026 einschließlich, elf ETFs mit identischen 20 NYSE-Sitzungen. Thanksgiving am 26. November war geschlossen. Die verkürzte Sitzung am 27. November zählt und eröffnet das Fünf-Tage-Fenster. Die Werte sind vorzeichenbehaftete Nettofondsflüsse in USD. Sieben Zeilen enthalten ausdrücklich null (XLB zwei, XLRE vier, XLU eine). Alle Kombinationen aus ETF und Handelstag sind eindeutig. [NYSE-Kalender](https://www.nyse.com/trade/hours-calendars) · [Tageswerte](quellen/fund-daily.csv)
- **Datumsbedeutung.** Bei State Street ordnet ETFIQ die Änderung der umlaufenden Anteile dem späteren Zähltag zu und bewertet sie mit dem NAV der vorherigen Sitzung. Die zugrunde liegenden Orders gehören zum vorherigen Handelstag. Alle 220 Zeilen verweisen auf den unmittelbaren Vorgänger. Es gab im Fenster keine gekennzeichneten Mehrtageswerte oder Round Trips. [ETFIQ-Methodik](https://etfiq.com/methodology/flows)
- **Kenntniszeit.** Die Fondsdateien trugen `asOf=2026-12-03`. Dieser konkrete Datenstand wurde am 7. Dezember zwischen 14:38:10 und 14:38:17 MEZ abgerufen. Jedes Flow-Objekt trägt die Empfangszeit seiner Fondsdatei. Das Manifest wurde um 14:45:13 MEZ eingefroren. Eine historische Verfügbarkeit aller 220 Werte bereits am 3. Dezember ist nicht belegt. [Quell-URLs, Zeiten, Dateigrößen und SHA-256](quellen/fund-sources.json)
- **Fondsvermögen.** ETFIQ nennt den 4. November als Basisdatum und verweist auf die Emittenten-AUM. Die ETFIQ-Lizenz gestattet das Weitergeben ihrer selbst berechneten Flüsse mit Name, Datum und Link. Für die veröffentlichten Emittentenbeträge gilt eine gesonderte Rechtebasis. Im Lieferumfang bleiben deshalb die Beträge und die darauf angewiesene Scannerkennzahl leer. Die von ETFIQ selbst veröffentlichten gerundeten Prozentwerte stehen ausschließlich in der Quellenkontrolle. [ETFIQ-Lizenz](https://etfiq.com/license/) · [ETFIQ-Angaben zur Quelle](https://etfiq.com/data/aum.json) · [Hinweise von State Street](https://www.ssga.com/us/en/footer/terms-and-conditions)
- **Aktienumfang.** Die 503 erwarteten Positionen stammen aus der Indexkennzahl von State Street für den 3. Dezember. Im Import sind null Mitglieder und null Kursreihen enthalten. `SPX` benennt die vorgesehene Benchmark. Fundamentaldaten, Szenarien und relative Stärke sind offen. [State Street, „Index Characteristics as of Dec 03 2026“](https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy)

## Kontrolle der Ergebnisse

Die 220 Felder `daily[].flow` der Fondsdateien wurden als ganze USD eingelesen. Die unabhängige Rechnung summiert die letzten 5 und alle 20 Handelstage, sortiert nach fallender 20-Tage-Summe und bei Gleichstand nach ETF-Symbol. Alle elf 20-Tage-Summen stimmen auch mit ETFIQs eigenem Feld `windows.1M.flow` überein. Das Monatsfenster deckt hier zufällig genau dieselben 20 Sitzungen ab.

Die separat veröffentlichten Tagesdateien desselben Anbieters bestätigen zusätzlich 198 Werte auf den Dollar. Der Bericht vom 13. November enthält keine der elf ETF-Zeilen, und der JSON-Abruf für den 1. Dezember ergab HTTP 404. Die 22 betroffenen Tageswerte sind in den elf Fondsdateien einzeln belegt. Für diesen Gegencheck wurden keine Werte ergänzt. [Tagesdateien mit Prüfsummen und Abdeckung](quellen/daily-report-sources.json) · [Vergleich der verfügbaren Zeilen](quellen/daily-report-check.csv)

### Offline wiederholen

Aus dem entpackten Ergebnisordner mit Python 3.11 oder neuer ausführen. Der erste Aufruf prüft die gelieferten Dateien. Der zweite summiert die belegten Tageswerte und vergleicht sie mit allen API-Rängen, 5-/20-Tage-Beträgen und Auswahlkennzeichen.

```bash
sha256sum -c SHA256SUMS
python3 pruefung/pruefe_ranking.py
```

Mit vorhandenem Checkout von v1.5.61 prüft derselbe Test zusätzlich, ob das Originalskript aus den CSV-Dateien unter `eingabe/` bytegenau denselben Import erzeugt. Das Skript schreibt dafür in ein temporäres Verzeichnis.

```bash
python3 pruefung/pruefe_ranking.py --repo /pfad/zu/trading-workspace
```

Wer die in `quellen/fund-sources.json` identifizierten Originalstände lokal archiviert hat, kann den lizenzierten Auszug erneut aus diesen Bytes erzeugen. Der Extraktor erwartet Dateinamen wie `XLK.json` und prüft die SHA-256-Werte vor der Extraktion. Die Live-URLs können sich bei einer späteren Veröffentlichung ändern.

```bash
python3 quellen/extract_fund_evidence.py /pfad/zu/originalen /pfad/zum/neuen/auszug
```

| Prüfgegenstand | SHA-256 |
|---|---|
| Importdatei in diesem Paket | `ac178c9eff4592d69426e1f5029109d50102b59f0e03b3dec3d954fff91e8974` |
| Normalisierte Nutzdaten laut Scanner-API | `aeee5932617660c24c0e76352ed648f3118c44053911e861c4a178c25a691bb4` |

## Aktienvergleich

Das Vergleichsskript des Releases wurde mit dem gespeicherten Teilexport aufgerufen. Es stoppte erwartungsgemäß mit Exitcode 1 und verlangte das vollständige Mitgliederuniversum. Der Bericht nennt 0 verwertbare vollständige Marktläufe. Die Zahl technisch qualifizierter Aktien und die Zahl fehlender Verläufe bleiben unbekannt. Für Mehrrendite und Drawdown gibt es daher in beiden Gruppen keinen Messwert. Bei einem vollständigen Signal mit Kenntnistag 7. Dezember wären die 21 Schlusskurse vom 8. Dezember 2026 bis 7. Januar 2027 nötig. Für einen sofort auswertbaren historischen Einstieg wäre ein vollständiger, damals nachweisbarer Signalstand mit Kenntnistag spätestens 4. November geeignet. [Vergleich und kleinster fehlender Nachweis](pruefung/vergleich.md) · [Ausgabe des Vergleichsskripts](pruefung/vergleich-sperre.txt)

Das ursprüngliche Vergleichsskript akzeptiert einen fehlenden Frühschlusstag. In einem gezielten synthetischen Test verschob sich dadurch das Ende vom 4. auf den 7. Dezember. Die Korrektur meldet den fehlenden 27. November. Der separate Branch ist einen Commit vor v1.5.61. Der echte ETF-Test oben wurde vollständig auf dem veröffentlichten Stand durchgeführt. [Korrektur b321871](https://github.com/burckhju/trading-workspace/commit/b321871cf2952bf731a5af80060dd74dbd654c39) · [Reproduktionsfall](pruefung/kalender-beispiel.py)
