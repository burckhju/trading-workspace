# Aktienvergleich mit und ohne Zuflussfilter

Geprüft am 7. Dezember 2026 im isolierten Checkout von Trading Workspace v1.5.61, Commit `1e798dc6e59806d7c62b5ed60dbba39d5aa098b9`. Das Ergebnis für beide Gruppen bleibt offen. Es liegen 0 verwertbare vollständige Marktläufe vor. Ohne technisch qualifizierte Grundgesamtheit sind die Zahl der Signale und die Zahl fehlender Aktienverläufe unbestimmt.

| Kennzahl | Ohne Zuflussfilter | Mit Zuflussfilter |
|---|---|---|
| Vollständige, belegte Marktläufe | 0 | 0 |
| Technisch qualifizierte Aktien in der Gruppe | unbekannt | unbekannt |
| Fehlende Verläufe unter diesen Aktien | unbekannt | unbekannt |
| Mittlere Mehrrendite in Prozentpunkten | nicht berechenbar | nicht berechenbar |
| Größter individueller Rückgang vom Hoch in Prozent | nicht berechenbar | nicht berechenbar |

## Vorhandene Evidenz

Die Benchmark-Angaben von State Street nennen für den 3. Dezember 503 Positionen im **S&P-500-Index**. Das belegt die Sollzahl für den Teilexport. Für die Zuordnung einzelner Aktien fehlen die zeitgültige Liste der Listings und ihre GICS-Sektoren. Auf derselben Seite sind separat 505 Positionen für den Fonds SPYM angegeben. [State Street, SPYM, Abschnitt „Index Characteristics as of Dec 03 2026“](https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-portfolio-sp-500-etf-spym)

Der untersuchte Main-Stand enthält den Scanner, seine synthetische Vorlage, Tests und die Datenadapter. Unter den versionierten JSON-Dateien findet sich kein realer vollständiger Scanner-Ergebnisexport. Die Recherche in den Scanner-PRs und -Commits ergab zuletzt PR #387. Im PB-012-Backlog stehen echte historische Lieferstände und ihre Vollabdeckung noch offen. [PR #387](https://github.com/burckhju/trading-workspace/pull/387) · [PB-012](https://github.com/burckhju/trading-workspace/blob/docs/depot-data-supply-20261120/docs/planning/PRODUCT_BACKLOG.md#pb-012-scanner)

Für einen rückblickenden Lauf fehlen ein damals archivierter Stand der Fondsflüsse, datierte Mitglieder mit GICS, die damals verfügbaren splitbereinigten USD-Kurshistorien für Aktien und Sektor-ETFs, der direkte Kursindex SPX und der im Workspace zu diesem Kenntniszeitpunkt wirksame FT-005-Modellstand. Ein explizit vereinbarter SPY-Ersatz müsste in beiden Gruppen dieselbe Referenz bilden. Der amtierende Modellstand wird aus der Aktivierungshistorie am Kenntniszeitpunkt aufgelöst. Ein Blick in ein öffentliches Kursarchiv ersetzt diesen Workspace-Nachweis nicht. [Importvertrag](https://github.com/burckhju/trading-workspace/blob/1e798dc6e59806d7c62b5ed60dbba39d5aa098b9/docs/features/US_SECTOR_FLOW_SCANNER.md) · [Modellauflösung](https://github.com/burckhju/trading-workspace/blob/1e798dc6e59806d7c62b5ed60dbba39d5aa098b9/backend/app/features/scanner/api.py#L166)

## Kalender und Messung

Die Datei `nyse-sessions.csv` enthält 44 planmäßige NYSE-Sitzungen vom 4. November 2026 bis 7. Januar 2027. Jede Zeile enthält Börsentag und geplanten Schluss in New Yorker Ortszeit. Die Börse war am 26. November geschlossen. Für den 25. Dezember und 1. Januar sieht der Kalender ebenfalls keine Sitzung vor. Der 27. November und der 24. Dezember sind verkürzte volle Zählsitzungen mit geplantem Schluss um 13 Uhr. Die Termine wurden aus dem Repository-Kalender exportiert und anhand des offiziellen Feiertags- und Handelszeitenplans unabhängig nachgezählt. [NYSE](https://www.nyse.com/trade/hours-calendars) · [Kalender im Release](https://github.com/burckhju/trading-workspace/blob/1e798dc6e59806d7c62b5ed60dbba39d5aa098b9/backend/app/features/market_data/domain/review_calendars.py)

| Kenntnistag in New York | Erster geplanter Schluss | 21. geplanter Schluss | Bedeutung |
|---|---|---|---|
| 03.12.2026 | 04.12.2026 | 05.01.2027 | Nur bei nachgewiesenem, damals verfügbarem Signal |
| 04.12.2026 | 07.12.2026 | 06.01.2027 | Nur bei nachgewiesenem, damals verfügbarem Signal |
| 07.12.2026 | 08.12.2026 | 07.01.2027 | Frühestes Fenster für einen an diesem Tag erstmals bezogenen Stand |

Das Skript verwendet den späteren Tag aus Bewertungsstichtag und Kenntnistag in New York. Nach diesem Tag zählen 21 Schlusskurse für 20 Handelsintervalle. Alle technisch qualifizierten Aktien bilden die Basis. Die Filtergruppe ist die Teilmenge aus den höchstens drei ausgewählten positiven Sektoren. Je Aktie ergibt sich die Mehrrendite aus Aktienrendite minus Benchmarkrendite. Der Rückgang misst den größten Verlust vom jeweils vorherigen Schlusshoch der einzelnen Aktie. Fehlende Schlusskurse bei Aktie oder Benchmark machen den Verlauf unvollständig. Am 7. Dezember ist keines der drei Fenster abgelaufen. [Vergleichsskript](https://github.com/burckhju/trading-workspace/blob/1e798dc6e59806d7c62b5ed60dbba39d5aa098b9/scripts/scanner-compare.py)

## Kleinster nächster Nachweis

Zum Prüfzeitpunkt vor US-Handelsbeginn am 7. Dezember war der 4. Dezember der letzte abgeschlossene Handelstag. Das jüngste bereits abgelaufene 20-Intervall-Fenster begann am 5. November. Der Kenntnistag eines dafür verwendbaren Signals wäre spätestens der 4. November in New York. Der kürzeste Einstieg ist ein vollständiger `MARKET / COMPLETE`-Export für einen solchen Stichtag mitsamt Quellen- und Modellnachweis. Fehlt ein alter Lauf, kann er aus damals tatsächlich archivierten Eingangsdaten und der damals wirksamen Modellversion reproduziert werden. Für die Auswertung werden die Schlusskurse aller qualifizierten Aktien und derselben Benchmark für sämtliche 21 Sitzungen benötigt. Für einen prospektiven Test muss der vollständige Lauf zum tatsächlichen Kenntniszeitpunkt mit seinen Eingaben und dem wirksamen Modell eingefroren werden. Das Erreichen des letzten Handelstags allein behebt die fehlende Aktiengrundlage nicht.

## Reproduzierter Kalenderfehler in v1.5.61

Ein synthetischer Test zeigt, dass `scripts/scanner-compare.py` beim Zählen der Schlusskurse auf Vollständigkeit der mitgelieferten Sitzungen vertraut. Der Test enthält einen Kursrückgang am verkürzten Handelstag 27. November. Entfernt man ausschließlich dieses Datum aus dem Kalender, akzeptiert v1.5.61 den späteren 7. Dezember als letzten Schluss. Beide Kennzahlen verändern sich.

| Eingabe | Erster / letzter Schluss | Vollständige Verläufe | Mehrrendite | Größter Rückgang |
|---|---|---:|---:|---:|
| Vollständiger NYSE-Kalender | 05.11. / 04.12.2026 | 1 | +5 Prozentpunkte | −20 % |
| Kalender ohne 27.11.2026 auf v1.5.61 | 05.11. / 07.12.2026 | 1 | +15 Prozentpunkte | 0 % |
| Kalender ohne 27.11.2026 auf dem Korrekturstand | Abbruch mit Meldung zur fehlenden NYSE-Sitzung am 27.11. | entfällt | entfällt | entfällt |

Die Werte stammen aus künstlichen Kursen und prüfen ausschließlich die Software. Die Korrektur verwendet die gemeinsame dokumentierte NYSE-Abdeckung 2025–2027. Sie prüft fehlende Sitzungen innerhalb des jeweiligen Messfensters und unzulässige Schließtage. Ein zulässig endender Teilkalender zählt weiterhin als ausstehender Verlauf. Für Daten außerhalb der dokumentierten Jahre muss die gelieferte Sitzungsliste separat belegt werden.

Die Korrektur ist auf dem separaten Branch `fix/pb-012-vergleich-nyse-kalender` unter Commit `b321871cf2952bf731a5af80060dd74dbd654c39` bereitgestellt. Der Git-Tree `773b5a927ee6767a2c6605cd5693f985d9965053` ist identisch mit dem lokal getesteten Tree. Die Regression wurde zuerst auf dem veröffentlichten Code ausgelöst. Die 65 gezielten Scanner-, Adapter- und Kalender-Tests bestanden anschließend im korrigierten Checkout. Sämtliche 1.095 Tage des Backend-Kalenders wurden zusätzlich zwischen dem Release und dem Korrekturstand verglichen und stimmten überein. [Branch](https://github.com/burckhju/trading-workspace/tree/fix/pb-012-vergleich-nyse-kalender) · [Prüfung auf dem zurückgelesenen Commit](kalenderkorrektur.txt)
