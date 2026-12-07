# S&P-500-Mitglieder für den 3. Dezember 2026

Die CSV enthält 503 eindeutige Listings, 500 verschiedene SEC-CIKs und alle elf GICS-Sektoren. Sie ergänzt den PB-012-Export für diesen Handelstag. Jede Zeile gilt vom 03.12. bis exklusiv 04.12. Die GICS-Sektoren stammen aus der Mitgliederliste. Die zweistelligen Codes entsprechen dem veröffentlichten Workspace-Mapping v1.5.61. Der Gültigkeitsbereich begrenzt den Beleg auf einen Tag.

## Vollständiger Bestandsabgleich

| Beleg | Commitzeit UTC | SHA-256 der CSV |
|---|---|---|
| [DataHub-Gitstand 05c998c3](https://raw.githubusercontent.com/datasets/s-and-p-500-companies/05c998c3e714b8dc9b621239bbdef92bccefc376/data/constituents.csv) | 05.11.2026 03:55:16 | `5307d7ebfe868913b59c53463993b4ce4544a9bd031cf9d4fe4f093d743c4995` |
| [DataHub-Gitstand f2a06582](https://raw.githubusercontent.com/datasets/s-and-p-500-companies/f2a06582a608b31609e01458fb1e229dcfb803f0/data/constituents.csv) | 07.12.2026 04:52:32 | `dec7a7691f034865b70db563ef71850b546934c5ae9bf33055d20bf706b865f6` |

Beide Dateien enthalten je 503 verschiedene Symbole. Für alle 501 gemeinsamen Symbole stimmen sämtliche acht Quellfelder einschließlich GICS-Sektor überein. Die beiden Abgänge sind AES und TECH, die beiden Zugänge SN und RKT. Aus den datierten Beschlüssen des Indexanbieters folgt der Bestand zwischen diesen Änderungen.

| Erster Handelstag im neuen Bestand | Zugang | Abgang | Sektoren Zugang / Abgang |
|---|---|---|---|
| 02.12.2026 | SN (SharkNinja) | AES | Consumer Discretionary / Utilities |
| 04.12.2026 | RKT (Rocket Companies) | TECH (Bio-Techne) | Financials / Health Care |

Die Rekonstruktion aus dem ersten Stand nimmt nur den Wechsel vom 02.12. vor. Der zweite Kontrollweg geht vom späteren Stand aus und nimmt den Wechsel vom 04.12. zurück. Beide liefern identische Mitgliedszeilen für den 03.12. Der separat veröffentlichte Umfang des **Index** beträgt an diesem Tag 503. Auch die für den 21.12. angekündigten Neuzugänge LNG und ROIV bleiben außerhalb der Liste. [S&P DJI zum 02.12.](https://press.spglobal.com/2026-11-23-SharkNinja-Set-to-Join-S-P-500-Others-to-Join-S-P-MidCap-400-and-S-P-SmallCap-600) · [S&P DJI zum 04.12.](https://www.spglobal.com/spdji/en/documents/indexnews/announcements/20261201-1485892/1485892_tech5.pdf) · [S&P DJI zum 21.12.](https://press.spglobal.com/2026-12-04-Cheniere-Energy-and-Roivant-Sciences-Set-to-Join-S-P-500-Others-to-Join-S-P-MidCap-400-and-S-P-SmallCap-600) · [State Street, Index Characteristics as of Dec 03 2026](https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy)

Die Quelle der vollständigen Tabelle ist eine sekundäre Zusammenstellung der Wikipedia-Autorinnen und -Autoren. Der Indexanbieter bestätigt die wirksamen Wechsel. Die Quellenbytes beider Gitstände wurden am 07.12.2026 um 14:06:40 UTC gelesen. Die Quellenprüfung lag am 07.12.2026 um 14:08:13 UTC vor. Dieser Zeitpunkt steht in jeder Importzeile. Ein Anlagetestergebnis zum damaligen Kenntnisstand des 03.12. lässt sich aus dieser Rekonstruktion allein nicht ableiten.

## Attribution und Weitergabe

Wikipedia contributors, *List of S&P 500 companies*, über DataHub / datasets, *S&P 500 Companies*. Die Quelldaten und dieser bearbeitete Mitgliederauszug stehen gemäß der Lizenzangabe des Datensatzes unter CC BY-SA 4.0. Die Bearbeitung umfasst die stichtagsbezogene Zusammenführung, Symbolsortierung, Auswahl der Identitätsfelder, Zuordnung der zweistelligen Sektorcodes, Begrenzung des Gültigkeitstages und Ergänzung der Quellen- und Zeitkennzeichnung. Die Freigabe betrifft diesen Mitgliederdatensatz. Die Rechte an Originalveröffentlichungen und Marken liegen bei den jeweiligen Inhabern. [Wikipedia und Autorenhistorie](https://en.wikipedia.org/w/index.php?title=List_of_S%26P_500_companies&action=history) · [Datensatz](https://datahub.io/core/s-and-p-500-companies) · [Lizenzangabe am festgehaltenen Gitstand](https://github.com/datasets/s-and-p-500-companies/blob/f2a06582a608b31609e01458fb1e229dcfb803f0/README.md#source-and-licence) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

## Offline wiederholen

Die beiden oben verlinkten CSV-Dateien im lokalen Quellenordner unter dem vollen jeweiligen Commit-Hash mit der Endung `.csv` speichern. Der folgende Befehl verifiziert die Originaldateien und erzeugt die CSV in einer neuen Ausgabedatei. SHA-256 des Ergebnisses ist `a2c093bc27c64ae743a98f9643796a5fb23a7c2cbc0f19da07f3ee31f7e0c75b`.

```bash
python3 rebuild.py /pfad/zu/quellen neue-mitglieder.csv
```

## Zusätzliche Kontrolle mit der eingefrorenen Artikelversion

Zum Stichtag 03.12. stimmen für alle 503 Listings Symbol, Unternehmensname und GICS-Sektor mit der Wikipedia-Zwischenversion 1390038396 überein. Die spätere Version 1390039731 stimmt auf denselben drei Feldern mit der Liste nach dem Wechsel vom 04.12. überein. Beide Versionen wurden erst am 07.12. geschrieben. Der Direktvergleich erfolgte nach der Erstellung der Mitgliederdaten. Die Revisions-URLs, Abrufzeiten und Hashes stehen im [Prüfprotokoll](abgleich-revisionen.json). [Versionsgeschichte](https://en.wikipedia.org/w/index.php?title=List_of_S%26P_500_companies&action=history)

## Prüfung im veröffentlichten Scanner

Die Mitgliederdatei wurde zusammen mit den 220 ETFIQ-Zuflüssen und den 20 Sitzungen aus dem Rankingtest über das originale `scripts/scanner-data.py` gepackt. Der API-Decoder von v1.5.61 akzeptierte alle 503 Mitglieder. In der anschließenden isolierten Auswertung blieben alle elf ETF-Ränge und 5-/20-Tage-Beträge identisch zum gespeicherten Marktlauf. In XLK, XLY und XLP liegen 76, 48 und 33 Indexmitglieder. Für die technischen Gruppen des Aktienvergleichs fehlt eine auswertbare Kursbasis. Der Test verwendete keine Kursreihen und keine Modellregeln und meldete folgerichtig alle 503 Aktien als technisch nicht auswertbar. Der Umfang COMPLETE im isolierten Vertragstest bezeichnet ausschließlich die Mitgliederabdeckung. Dieser Test startet keine Nachbeobachtung. [Ergebnis](vertragstest-ergebnis.json) · [Ursprüngliche Rankingdateien](https://github.com/burckhju/trading-workspace/tree/520748cc01548542948178b0743034dc82fbecfa/docs/research/pb-012-2026-12-03)

## Lokale Modellprüfung

Der lokale Check befragt die Modellauflösung des installierten Scanners zum aktuellen Datenbankzeitpunkt. Die Abfrage läuft in einer schreibgeschützten PostgreSQL-Transaktion. Für einen echten Signalstand wird die wirksame Version beim späteren vollständigen Lauf zum tatsächlichen Kenntniszeitpunkt erneut aufgelöst. Für den Test wurde der reguläre Launcher-Containername verwendet. Der isolierte Test erfolgte über die gleiche Python-Standardeingabe mit einer Datenbank im Schema 0062. Der Docker-Aufruf selbst wurde im Testraum mangels Docker nicht ausgeführt.

```bash
docker exec -i trading-workspace-backend-1 python -B - < ~/Downloads/pb012_modellcheck.py
```
