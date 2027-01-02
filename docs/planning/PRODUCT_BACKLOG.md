# Product Backlog

## P2 · Sieben Teilumfänge vom 28.12.2026

**Ist/Soll vor der Umsetzung** auf [Main 99a35b85](https://github.com/burckhju/trading-workspace/commit/99a35b853eb66d1b36b9d83b896e7e8e78080dd6).
Die Einordnung unterscheidet technische Lücken, fehlende Daten und offene Entscheidungen.
Frühere Freigaben gelten nur für die damals benannten Lieferungen.

| Umfang und Soll | Ist am Ausgangsstand | Grenze vor der Bearbeitung |
|---|---|---|
| 1 · F207-2/3/4/5, Z1/Z2, Stop, B06 dauerhaft | Unveränderliche Zielbewertungen, Preisachsen, Kaufbelege, Sitzungen und Meldungsepisoden vorhanden. Historischer Schutzboden, Berührung und Bekanntgabe fehlen im Zielpfad. | Technisch unvollständig. Originalkurs, Maßstab, Kalender und persönliche Einstiegsevidenz je Position unqualifiziert, solange unbelegt. |
| 2 · FT-007 B07 eigenständig | 2-%-Vertrag und LONG-Formel aus #187 vorhanden. Der gleichnamige GOOD-Test ist unabhängig. | Technische Lücke. Geeigneter zeitgebundener Basiswertbezug erforderlich. B08 ausgeschlossen. |
| 3 · FT-005/006/019/020, PB-012/013 | US-Pilot, historische Mitgliedschaft, 20-Tage-Auswertung und feste Chartliste vorhanden. #197 bleibt Forschungsentwurf. | Datenrechte, Kapitalmaßnahmen und zeitgerechte Flüsse unqualifiziert. Generische Liste und Marktbreitenvertrag offen. |
| 4 · PB-014/015, verständliche Bindung und Vergleich | FT-007 bindet seit 09.12. einen Optionsschein. Mehrere Notierungen sind keine Produktauswahl. | Bestehender Pfad vorhanden. Marktabdeckung unbelegt, Mehrproduktplan fachlich offen. |
| 5 · PB-017, Produktwechsel | FT-010 erhält getrennte Ausführungen und feste Produktidentität. FT-011 kennt den abgeschlossenen Ausgangstrade. | Wechselbezug, Korrektur und Storno fachlich offen. Nur Entwurf und Testfälle. |
| 6 · PB-019, Vergleich von Verkauf und Abschluss | Bruttoberichte pro SELL und Abschluss, Abschlussstatistik und 20-EOD-Beobachtung vorhanden. | Technischer Abgleich zu prüfen. Alternativverkauf, Kosten und FX gesondert zu entscheiden bzw. zu belegen. |
| 7 · PB-020, belastbare Divergenz | FT-013 und europäisches Vanilla-Labor vorhanden. IV_READINESS_V2 bleibt bei Lücken nicht beurteilbar. | Keine Divergenzfamilie freigegeben. Synchronisierte Originalpaare und Modellvalidierung fehlen. |


### Bearbeitung, Belege und Grenzen

Die [Eingangsmatrix](https://github.com/burckhju/trading-workspace/commit/503d20dc0a2a73874aa6ab37e6aa914f306651c4) hält den Ausgangspunkt getrennt von folgenden Ergebnissen.
Der [Integrationsvertrag](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md) enthält alle 58 Regeltexte.
Die folgenden Zahlen sind lokale, teils überlappende Prüfmengen auf synthetischen Daten.
Sie werden nicht addiert. Die reguläre CI ist am jeweiligen PR-Head zu prüfen.

| Umfang | Bearbeitung und fachliche Grenze | Lokaler Nachweis und Quellstand |
|---|---|---|
| 1 · Schutz | [Ziel und Schutz](P2_RULES.md) führt Tagesberührungen, Ereignisgruppen und höhere Vorschläge am bestehenden Prüfauftrag fort. Die alternative ATR-Neuberechnung hätte das frühere Niveau verloren. Kalendertag null und B06 nach 20 Sitzungen gelten nur auf gebundener Basiswertachse. Strittige Korrektur, Splitumrechnung, Intraday-B48, laufende Zustellung und Gesamtbetrieb bleiben offen. | [7428b464](https://github.com/burckhju/trading-workspace/commit/7428b46450a78d3fba020923da8251adcfae92ad) · 307 Unit-Fälle zu Belegen, Sitzungen und Schutz. 21 PostgreSQL-Fälle auf dem Zwischenstand zu Historie, Bindung und Episoden. 389 gemeinsame Vitest-Fälle für 1/2. Kein Echtdepotnachweis. |
| 2 · Neueinstieg | [B07](P2_RULES.md#b07-in-der-planansicht) nutzt die bestätigte Basiswerttaxierung aus der Planansicht. Ein Plan- oder Produktpreis wäre fachlich ungeeignet. Offene Kursbelege bleiben ohne Wertung. | [c2f0dc86](https://github.com/burckhju/trading-workspace/commit/c2f0dc860db991b612274163a7ca74e7ebc73244) · 6 Vitest-Fälle und 4 Chromium-Fälle mit simulierten Lesedaten, einschließlich 1,99/2,00/2,01 %, ungültiger Achse und Zeitablauf. |
| 3 · Analyse | [Scannervertrag](P2_SCANNER.md) friert Studienbelege und Vergleichsgruppen ein. Heutige Mitglieder und stiller SPY-Ersatz sind ausgeschlossen. Persönliche Liste und vollständige Tagesbreite sind getrennt getestet, fachlich offen und nicht aktiviert. Keine Freigabe privater Datenrechte oder vollständiger Historien. | [18fe6deb](https://github.com/burckhju/trading-workspace/commit/18fe6deb6e26b0641a4286cd3bf70b668e6215a5) · 94 Unit-, 29 PostgreSQL-, 5 Vitest- und 5 Chromium-Fälle einschließlich fester Liste. Zwei lokale Zoomfälle im Zeitlimit abgebrochen. |
| 4 · Bindung | [Planentscheid](P2_PLAN.md) trennt einen gebundenen Schein von seinen Notierungen. Empfehlung ist ein optionaler neutraler Vorentwurf vor dem gebundenen Plan. Er erhält historische Versionen und benötigt einen eigenen Auswahlbeleg. Entscheidung vor Strukturänderung. | [5cf93c40](https://github.com/burckhju/trading-workspace/commit/5cf93c40f5bae9cd80316101e89c046e3bb3676f) · für 4/5 gemeinsam 94 Unit-, 7 Integrations-, 121 Vitest- und 8 Chromium-Fälle. |
| 5 · Wechsel | [ADR](../decisions/ADR-PB017-PRODUCT-CHANGE.md) empfiehlt getrennte Trades und eine widerrufbare Belegbeziehung. Gemeinsame Trade-ID würde Kosten und Beobachtung vermischen. Keine Verknüpfung aktiviert. | [5cf93c40](https://github.com/burckhju/trading-workspace/commit/5cf93c40f5bae9cd80316101e89c046e3bb3676f) · sechs synthetische Vertragsfälle und PostgreSQL-Fall mit separatem Kauf, Verkaufskorrektur und expliziter Nachbeobachtung in obiger Auswahl. |
| 6 · Statistik | [Berichtsvertrag](P2_REPORTS.md) versöhnt effektive Verkäufe mit dem Abschluss am gleichen Datenstand. Ein isolierter späterer Geldkurs mit Mengennachweis ist einem nachträglich gewählten Hoch vorzuziehen. Szenario, Kosten und FX bleiben vor Aktivierung freizugeben. | [5cf93c40](https://github.com/burckhju/trading-workspace/commit/5cf93c40f5bae9cd80316101e89c046e3bb3676f) · 6 neue Abgleichfälle. Für 6/7 gemeinsam 326 Unit-, 37 Integrations-, 414 Vitest- und 9 erfolgreiche Browserfälle. Ein lokaler Zoomfall im Zeitlimit abgebrochen. |
| 7 · Modelle | [Divergenzvertrag](P2_DIVERGENCE.md) prüft Mechanik und Nachweislücken. Richtungsunterschiede allein rechtfertigen keinen Hinweis. Zunächst getrennte Offlinevalidierung je Familie. Ohne Beleg und Freigabe bleibt das Ergebnis nicht beurteilbar. | [5cf93c40](https://github.com/burckhju/trading-workspace/commit/5cf93c40f5bae9cd80316101e89c046e3bb3676f) · 20 neue synthetische Validierungsfälle innerhalb obiger Auswahl. Keine Freigabe einer Divergenzfamilie. |

**Abhängigkeiten.** #420 ist in Main. Der Tag `v1.5.86` wurde auf
`99a35b853eb66d1b36b9d83b896e7e8e78080dd6` zurückgelesen.
Die Main-Läufe [Backend](https://github.com/burckhju/trading-workspace/actions/runs/52318642967),
[Frontend](https://github.com/burckhju/trading-workspace/actions/runs/52318643167) und
[E2E](https://github.com/burckhju/trading-workspace/actions/runs/52318642988) waren erfolgreich.
Das belegt nur den Ausgangsstand. In der dokumentierten PC-Rückmeldung
vom 30.11. ist v1.5.58 installiert. Der aktuelle Linux-PC wurde nicht gelesen.

Beim Abgleich waren #419 (Kalender 2027, v1.5.87), #421 (Planung und Depot),
#422 (Originalbedingungen), #423 (gemeinsame Alarmtransaktion), #424 (B04),
#425 (Planzeit), #426 (Produkttermine), #427 (Originalzeit und Wiederanlauf)
und #428 (Reaktionen) eigene offene Änderungen. #197 bleibt separat.
Der Wechseltest steht außerhalb des Anhangs von #425. Die gemeinsamen
Dateien mit #419, #421, #425 und #428 vor einer Integration erneut prüfen.
Keine konkurrierende Lieferung oder neue Version.

**Nachprüfung im [Entwurf #429](https://github.com/burckhju/trading-workspace/pull/429).**
Bei [Schutz und Korrekturen](https://github.com/burckhju/trading-workspace/commit/74e55b9c5d96345a6f1022d2d17256cb180c38e9)
bleibt ein strittiger Treffer über Datenlücken sichtbar. Ein künftiger
Korrekturbeleg verdrängt den gültigen Stop nicht vorzeitig. Ein später
belegter früherer Zieltag verlangt eine neue Prüfung des Sitzungsbeginns.
Erneut bestanden 315 Unit- und 389 Frontendfälle. Die 10 PostgreSQL-Fälle
für Zielhistorie und gebundenen Produktwechsel umfassen auch den Lesezugriff
auf die gebundene Planversion. [#430](https://github.com/burckhju/trading-workspace/pull/430)
betrifft den regulären Monitoringpfad auf Basis von #425. Das gemeinsame
Freigabefenster vor Integration abgleichen.
Der [Studienvergleich](https://github.com/burckhju/trading-workspace/commit/775693a8eecace276df8db1583413de5baf19a5c)
prüft zusätzlich die Zuordnung von ISIN und Handelsplatz, den Datenstand
je Folgeschluss, Vergleichsgruppe und Modellversion. Erneut bestanden
61 Unit-Fälle zu Scanner, Dateien und persönlicher Liste. Die
[PR-Prüfungen](https://github.com/burckhju/trading-workspace/pull/429/checks)
weisen den Stand der vollständigen CI je Revision aus.

**Lieferstatus aller sieben Zeilen.** Dieser Stand ist ein Entwicklungsentwurf.
Für die P2-Änderungen liegen weder Freigabe und Main-Integration noch ein
veröffentlichter Tag, eine PC-Installation oder eine reale Datenabnahme vor.
Die Quellen- und Testgrenzen der früheren Einträge bleiben bestehen.

## Alt-PR-Bereinigung · 27.12.2026

Der damalige Auftrag erlaubte die eigenständige Prüfung, gezielte Sicherung,
Schließung überholter PRs und Merge neuer kleiner Änderungen bei vollständig
grünen Prüfungen. Die [Entscheidung je Alt-PR](#pr-abgleich) ist gegen
`e97b0b12825c98d44fd566e070205df55ea8cf24` / v1.5.76 geprüft. Sie ersetzt die
älteren offenen PR-Listen nur für diesen Bereinigungsumfang. Die datierten
Liefer- und Betriebsnachweise unten behalten ihren historischen Geltungsbereich.
Der laufende Auftrag zur Wochenend-Kursversorgung wird nicht neu priorisiert.

<a id="p1-abnahme"></a>

## P0 und P1 · Sieben Prüfaufträge vom 28.12.2026

**Freigabe vom 29.12.2026.** Der Nutzer hat für
[PR #431](https://github.com/burckhju/trading-workspace/pull/431)
den Merge bei vollständig grüner CI und die Bereitstellung für den PC
freigegeben. Der erste Prüfstand `6b2e26fc` bestand alle vier Workflows.
Inzwischen ist #421 auf Main `890f8501` als v1.5.88 veröffentlicht.
Die [gemeinsame Lieferung v1.5.89](../releases/V1.5.89-P1-DEPOT-UND-QUELLEN.md)
setzt dort auf. Sie enthält die Kalenderfunktion aus #419, die Parserbasis
aus #422 und die Planzeitprüfung aus #425. Die Kalenderanleitung und der
Test ohne persönliche Platzwahl sind mit #432 abgestimmt. Dessen weitere
Änderungen und die Migration 0070 sind nicht Teil dieser Lieferung.
Für die Veröffentlichung zählen die neuen PR-Prüfungen, die Prüfungen
auf Main und der auf denselben Commit zeigende Tag. Die Tabelle hält den
Ausgangsbefund vom 28.12. fest. Ein lokaler Installationsnachweis steht aus.

Eine persönliche Wahl des Verkaufsplatzes erfolgt erst bei der Ausführung
in der Bank-App. Ein vorhandener Beleg kann einen bestimmten Platz benennen.

**Ausgangslage und Parallelstand.** Main [`99a35b85`](https://github.com/burckhju/trading-workspace/commit/99a35b853eb66d1b36b9d83b896e7e8e78080dd6)
enthält #418 (`v1.5.84`) und #420 (`v1.5.86`). Der Tag `v1.5.86`
zeigt auf diesen Main mit grünen Backend-, Frontend- und Browserläufen.
Der [gemeinsame Prüfstand](https://github.com/burckhju/trading-workspace/commit/a7ff2accfd92845b63ef9fd02ef76dc48c0684c2)
enthält die Patches von #419 (`74ebf3f4`), #421 (`53c519c2`) und
#422 (`d07f1939`). Dazu kam die parallel entwickelte Planprüfung aus
#425 (`9ff69507`). Beim Abgleich um 15:37 UTC waren alle vier PRs offen.
#422 hatte vier grüne Prüfungen. Bei #419, #421 und #425 lief das Backend
noch, die anderen drei Prüfungen waren grün. Die Versionsangabe `1.5.87`
kommt aus #419. Es gibt dafür noch keinen bestätigten Tag.

**PC-Nachweis.** Der jüngste hier ausdrücklich vom Nutzer bestätigte Stand
ist `v1.5.66` auf `f0818de7` mit vier gesunden Diensten, `ready` und
`20261211_0065` am 12.12.2026. Weder der aktuelle Rechner noch sein
Datenbestand, die Anbieterberechtigungen oder der Bankzugang standen
für diese Prüfung zur Verfügung. Die letzte Spalte benennt den jeweils
ausstehenden lokalen Beleg.

| Auftrag und ursprüngliches Soll | Ist am Start und Abhängigkeit | Änderung im Entwurf | Ausgeführte Prüfung und Befund | Veröffentlichung | PC-Nachweis offen |
| --- | --- | --- | --- | --- | --- |
| FT-004 A04–12 · Originalbedingungen nach einmaliger Kennung | #422 dokumentiert sechs Proben aus vier Gruppen mit Parser v6. Für HSBC und eine weitere JPMorgan-Tabelle fehlte eine belastbare Zuordnung. | [`d995e46d`](https://github.com/burckhju/trading-workspace/commit/d995e46d7faf972a94936f27986b274f890e1a0a) erweitert den vorhandenen Parser auf v7. Zwei eng gebundene Index-Call-Tabellen, getrennte Produkt- und Basiswert-ID, WKN, Stück, Währungen und Datumsrollen. Alte Originale v1–v6 werden unverändert erneut gelesen. | [Zwei öffentliche Originale mit Hash und Zeit](../reviews/KID_SOURCE_ROUTE_REVIEW_2026-12-28.md) erfolgreich gelesen. 515 gemeinsame Fälle mit Kalender bestanden, darunter falsche Identität, widersprüchliche Daten, Terms, Originalhistorie, Feldkonflikte und erneute Bestätigung. | P1 unveröffentlicht | Emittentengruppen und Varianten im eigenen Bestand prüfen. UBS und weitere individuelle JPMorgan-Belege fehlen. |
| B05/16/19/20 · belegte Frist ohne vorzeitige Platzwahl | #419 liefert XSTU über den Jahreswechsel. #421 zeigt Termine ohne persönliche Exitbindung. Tagesdaten belegen keinen individuellen Handelsschluss. | [`d995e46d`](https://github.com/burckhju/trading-workspace/commit/d995e46d7faf972a94936f27986b274f890e1a0a) prüft die bestehende Kalenderlogik an der Grenze 2026/27. Zahlung, Bewertung, letzter Handel und Ende bleiben getrennt. | In den 515 Fällen bestand der Test zum 15.01.2027. Bei 19 Sitzungen fehlt der Termin, bei 20 ergibt sich der 14.12., bei 21 zusätzlich der Warnhinweis am 11.12.2026. Lücken, UNKNOWN, fehlendes Vorjahr, Feiertage, Wochenende und Wiederholung ohne doppelte Episode geprüft. | #419 vorgesehen für v1.5.87 | Beide erneuten öffentlichen Abrufe endeten mit HTTP 403. Originalimport, SHA-256, Revision, Wissenszeit und Auswertung je Jahr fehlen lokal. B20 bleibt ohne individuellen Schluss und Ausführungsbelege gesperrt. |
| TC-001 / V2 · geeignete Aktienkurse je Basiswert | Nach #418/#420 konnten Folgeimporte einer bereits aktiven Zuordnung einen Widerruf übergehen. Hauptnotierung, Referenzmarkt und verwendbare Sitzung sind unabhängig. | [`f6450eb6`](https://github.com/burckhju/trading-workspace/commit/f6450eb610a78f4da97d93c63a6c37de52b35476) bindet Folgeabrufe an Herkunft, laufende Freigabe, unveränderte Identität und Budget. Ein gültiger frischer Empfang wahrt das Restintervall über den Neustart. [`da56915a`](https://github.com/burckhju/trading-workspace/commit/da56915a980f3e3dd9a76b91e6d280f98910ee7b) gruppiert Beleglücken und zählt jede Versorgungsstufe getrennt. | 541 Tests bestanden. Synthetisches PostgreSQL mit 19 Kerzen, fehlender Sitzung, Widerruf während der Wartezeit und Neustart ohne Zusatzabruf. Katalogfehler, falsches Listing, Kontingent, Cache, Sperre sowie 19/20 und 20/20 beim Verbraucher geprüft. | Basis v1.5.84 und v1.5.86, P1 offen | Tarif, Börsenrechte, aktive Schalter, genaue Referenznotierung und tatsächliche Import- und V2-Zählungen je Aktie fehlen. |
| FT-010/012 E10/H04 · gleicher Ø-Einstand | Die Anzeigegrenze von zehn Nachkommastellen verwarf 4/3 trotz gültigem G/V. | [`07ce95a7`](https://github.com/burckhju/trading-workspace/commit/07ce95a7712cbed3ea1402f2d07e083245308f29) formatiert Dezimalstellen ohne Gleitkommakonvertierung. Maximal vier Nachkommastellen beim Ø, Kennzeichnung der Näherung und voller gelieferter Wert im Detail. Wirtschaftliche Berechnung unverändert. | 33 Backend- und 393 gemeinsame UI-Tests für Anzeige und Erfassung bestanden. 4/3, Null, fehlende und sehr lange Werte, Exponent, bekannte und offene Währung sowie G/V und Summen geprüft. 4/3 auch im Browser in Liste und Trade. | P1 unveröffentlicht | Reale Anzeige mit belegter oder ungeklärter Währung vergleichen. |
| FT-009/010 · Erfassung bis Belegkorrektur | #421 vereinfacht die Übernahme. Für Verlust der Serverantwort und konkurrierende Korrektur fehlte der durchgehende Beleg. | [`07ce95a7`](https://github.com/burckhju/trading-workspace/commit/07ce95a7712cbed3ea1402f2d07e083245308f29) erhält Eingaben, fokussiert Fehler und nutzt den vorhandenen Wiederholungsschlüssel. Direkter Kauf, Plan, Nachkauf, Ergänzung, Korrektur und Verkauf bleiben getrennt. | 14/14 Chromium-Fälle nach Einbindung von #425 bestanden. „Jetzt prüfen“, 422, Kauf von 7, Doppelklick, Antwortverlust nach Speicherung, Neuladen, Teilverkauf von 2, 409, drei Belegstände, Rückkehr und Verkauf der übrigen 5. Genau drei wirtschaftliche Buchungen. Kein Verkaufsplatz erfunden. | P1 unveröffentlicht | Installierte Eingabewege und vorhandenen Verlauf passiv prüfen. Keine Testbuchung im Depot. |
| FT-011/012 G01–12 · nachvollziehbares Lernen | Die dritte Alternative aus ADR-S11-002 und die zeitliche Gültigkeit der Planversion waren im Lernpfad unvollständig. | [`d7b4d2e5`](https://github.com/burckhju/trading-workspace/commit/d7b4d2e5f8a8fc5989288b7adadd7a0a1b609e4c) prüft die alternative Notierung über ISIN, Währung, MIC und gebundene Sitzungskette. [`11ba3907`](https://github.com/burckhju/trading-workspace/commit/11ba390749f2a2f1a8bf91a16a772ebaf8135377) nutzt die Freigabefenster aus #425 für jeden wirksamen Kauf. Deutsche Marker und Gültigkeitsenden trennen frühere Grenzen, spätere Kurse und Korrekturen. | Nach #425 bestanden 193 Unitfälle, 17 Kernintegrationen und 93 UI-Tests. Dazu 47 Prüfungen zum Plankauf mit Überschneidungen. Kauf 10, Nachkauf 5, Verkauf 5 und 10, Start erst nach Vollverkauf. Bei 19/20 offen, bei 20/20 vollständig. Korrektur von 1,25 auf 0,75 EUR mit ursprünglichen Review-, Journal- und Beleg-IDs und einer wiederverwendeten Lektion. | P1 unveröffentlicht | Individuelle Listing- und Planbelege fehlen. Ohne eindeutige zeitliche Zuordnung bleibt der Aspekt unbeurteilbar. |
| PB-004 · sicherer Wiederanlauf | Der Launcher prüft Version, Images und Eingaben. Ein lesbares Archiv allein ließ die Wiederherstellung und den Dienststart mit falschem Schema offen. | [`095d6176`](https://github.com/burckhju/trading-workspace/commit/095d617676dd7a42f69701206f0773fb323c9aca) prüft beim ASGI-Start die ausgelieferte Alembic-Revision vor den Hintergrundaufgaben. [Reproduzierbarer Ablauf und Rückfall](../technical/LINUX_UPDATE_RECOVERY.md) mit isoliertem PostgreSQL 17.12. | 173 Betriebsfälle, 10 Start- und Datenbankfälle sowie die echte Restore-Probe bestanden. Sicherungsabbruch bei 1.024 Bytes, Vorbereitung, Migrationsrollback, Versionswechsel, falscher Dump und unzulässiger Rückschritt geprüft. 132 Tabellen identisch. Nur der fällige zweite Zustellversuch erreichte den Testadapter. | P1 unveröffentlicht | Linux-Images und lokaler Sicherungsbestand ungeprüft. Docker, externe Anbieter und Zustellung waren simuliert. #428 mit Schema 0070 erfordert eine neue Probe, falls übernommen. |

**Geltung der Belege.** Die Testgruppen überschneiden sich. Die Zahlen
werden nicht addiert. Im isolierten Lauf mit #426 (`aca9d331`) und #427
(`8322aa2a`) bestanden zusätzlich 108 gezielte Kompatibilitätsprüfungen.
Auch mit dem aktualisierten #427 (`60c7af82`) bestanden alle 108 Fälle.
Ruff, Black, mypy, TypeScript, ESLint, Prettier und neun lokale Prüfungen
zur Tagvergabe waren grün. Der lokale Vitest-Gesamtlauf wurde bei hoher
Speicherlast abgebrochen. Die betroffene Diagrammdatei bestand anschließend
alle 24 Tests. Für den Gesamtstand sind die Prüfungen am jeweiligen PR-Head
maßgeblich.
#426 bleibt für die ausführliche Produkt- und Kalenderdiagnose zuständig,
#427 für den Originalzeitpunkt des Geldkurses. #423, #424, #428, #429 und
#430 bleiben eigene PRs. #430 verwendet dieselben Planzeitmodule wie #425.
Die Wiederherstellung auf [`da56915a`](https://github.com/burckhju/trading-workspace/commit/da56915a980f3e3dd9a76b91e6d280f98910ee7b) verglich das Schema
`20261228_0069` und den Dump mit SHA-256
`b036b10a84d05ae2531d11a0827186ccdaf8e59c07585bbcdee5a26085492ce2`.
In einer getrennten Arbeitskopie mit dem Patch aus #428 (`3481d92e`)
bestand dieselbe Wiederherstellungsprobe mit `20261228_0070` und 133 Tabellen.
Der Dump hatte SHA-256
`5ce2f5f451f981d2cb4cb8797dfaff9b47dfdbc346592ac3763376cc9ebc9c6f`.
Diese Probe erfasst die zusätzliche Tabelle im synthetischen Testbestand.
Ein späteres gemeinsames Release benötigt seine eigene Qualifikation.
Prozesslokale Anbieterbudgets, Wartezeiten und Caches sind kein Bestandteil
des Datenbankarchivs. Der Bestandsimport gleicht vor einem neuen Abruf
das Tageskontingent ab.

**Freigabe für Bestandsaktien.** Für diesen Entwurf gilt beim Widerruf
gegenüber der früheren Beschreibung von v1.5.84 eine engere Regel.
Neue Zuordnungen speichern die Herkunft `held_only`. Bestandsgebundene
Importe pausieren bei Widerruf. Historische Zuordnungen und Kurse bleiben
erhalten. Ist die Herkunft eines älteren automatischen Belegs mehrdeutig,
gilt die Sperre vorsorglich für gehaltene EUR-Aktien auf XETR, XFRA und
XSTU ohne allgemeine Automatik. Getrennte allgemeine und manuelle
Zuordnungen behalten ihren eigenen Geltungsbereich.

**Passiver Nachweis nach einer gemeinsamen Veröffentlichung.** Im
installierten Backend liest `python -m app.tools.audit_held_sources`
eine schreibgeschützte Momentaufnahme ohne Anbieterzugriff. Die Ausgabe
bleibt lokal. Pro Aktie werden Katalog, ISIN, Listing, Währung, Symbol,
aktive Zuordnung, Historie und vollständige Importkette getrennt gezählt.
Nur bestätigte Stufen zählen. `null` bezeichnet fehlenden Nachweis. Die
letzte V2-Auswertung steht je Position getrennt neben der passiven
FWB-Importabdeckung. Ein EUR-Kurs ersetzt keinen USD- oder CHF-Beleg.
Ein Aktien-EOD belegt weder Optionsschein-BID noch Ausführung.

**Integration.** Der [ursprüngliche P1-Vergleich](https://github.com/burckhju/trading-workspace/compare/7a73dfd50218ccd44e8d2e886f814a9043d724aa..da56915a980f3e3dd9a76b91e6d280f98910ee7b)
isoliert die sieben Aufträge auf dem damaligen P0-Prüfstand. Der Abgleich
mit v1.5.88 erhält die inzwischen veröffentlichte Korrektur des
Wissenszeitpunkts bei Widerruf eines Handelskalenders. Der für 2027
ergänzte Test prüft ausdrücklich das Ausbleiben einer Exitwahl und einer
Kursbeobachtung. Der Anwendungscode aus dem grünen P1-Stand bleibt gleich.
Für spätere P0-Lieferungen sind die bereits enthaltenen Änderungen beim
Abgleich mit dem dann aktuellen Main zu berücksichtigen.

## #391 und #396 · freigegebene gemeinsame PC-Lieferung v1.5.68 · 13.12.2026

Der Nutzer hat beide offenen PRs ausdrücklich zur fachlichen Prüfung, zum
Merge bei grünen aktuellen Gates und zur PC-Bereitstellung freigegeben.
#397 hat diese beiden Umfänge nicht ersetzt. #396 wurde mit dem veröffentlichten Main `caebc2df` / v1.5.67
abgeglichen. Sein aktueller Head `4cd35f005684827773d0b10ab046407df986048a`
ist mit vollständiger Historie in den gemeinsamen #391-Lieferstand übernommen. Die ursprünglichen datierten Aufträge unten
behalten ihre damaligen Grenzen; die neue Freigabe gilt für diesen Schnitt.

Die [Liefernotiz v1.5.68](../releases/V1.5.68-BOUND-PURCHASE-AND-UNDERLYING.md)
verbindet die vollständige bestehende Basiswertsuche mit dem direkten ersten
Kauf aus einer freigegebenen, produktgebundenen Planversion. Der ISIN-Einstieg,
die Produkt-ID-Übergabe, Quellenbelege, externe Buchungen, Kurswege und
Reviewzustellung bleiben beim jeweiligen bestehenden Owner. Ein tatsächlicher
USD-Kauf darf auch bei bekannter EUR-Notierung als USD gespeichert werden.
Eine Marktnotierung oder ein Plankurs liefert keine ausgeführte Menge, keinen
Kaufpreis und keine Ausführungszeit.

Die unveröffentlichte Plankaufmigration wird zu `20261213_0066` nach dem
unveränderten veröffentlichten `20261211_0065`. Alle aktuellen Schema-Guards
werden auf den einzelnen neuen Head abgestimmt; der reale Updatefall umfasst
den Bestand einschließlich gespeicherter Produktvorschläge. Die fünf
Versionswerte steigen gemeinsam auf `1.5.68`. Eigene reguläre PR-/Main-Gates,
ein zurückgelesener veröffentlichter Tag und spätere PC-Installation sind
weiterhin getrennt nachzuweisen. Historische grüne Branchläufe werden dem
neuen gemeinsamen Stand nicht zugerechnet.

Auf ausdrücklichen Nutzerauftrag sind #315, #335 und #341 als technisch ersetzt
geschlossen. Ihre geprüften Nachfolger sind #314, #377 beziehungsweise
#343/#375. #204 ist bereits gemergt; sein Head und Mergecommit sind vollständig
Vorfahren des aktuellen Main. Die PR-Historien bleiben als Nachweise erhalten.
Der Status einer ergänzenden Quellbranchentfernung ist gesondert zu prüfen.

Beide aktuellen PR-Heads müssen ihre eigenen vollständigen regulären Gates
gegen unverändertes Main bestehen. Der geschützte Merge von #391 enthält
anschließend auch den geprüften Head von #396; beide Commitfolgen bleiben
erhalten. Danach sind die GitHub-Mergestatus beider PRs, die erreichbaren
Heads, der gemeinsame Main-Tree und die natürlichen Main-Prüfungen direkt
zurückzulesen. Ein unerwarteter Main- oder Headwechsel erfordert neuen Abgleich.
Der manuelle Browserweg öffnet den bestehenden ausdrücklichen Einstieg;
der eng belegte Journal-Testabgleich bewahrt erfolgreiche Nachfolger
überholter passiver Kontextreads. Keine Qualitätsgrenze wird umgangen.

Im gemeinsamen realen Kauf-Browserlauf wurde eine späte USD-Vorschlagsantwort
während der EUR-Texteingabe als Eingabekonflikt nachgewiesen. Der vorhandene
Währungsdialog erhält einen Schutz für die begonnene Codeeingabe und eine
deterministische Regression. Fokus allein bestätigt keine Währung und
verändert keine Belegherkunft; die EUR-Erwartung des vollständigen realen
Browserfalls bleibt unverändert. Erst der aktuelle korrigierte Head kann
erneut qualifiziert und gemergt werden.


## Fachabnahme und Reviewzustellung · Folgeschnitt v1.5.67 · 12.12.2026

Der Nutzer bestätigt die Installation von **v1.5.66** auf
`f0818de7fef0a2a148e1eef58b7c895e97836036`: vier gesunde Dienste,
Bereitschaft `ready` und Schema `20261211_0065`. Der veröffentlichte Mainstand
aus [#395](https://github.com/burckhju/trading-workspace/pull/395) und dieser
technische PC-Beleg ersetzen keine fachliche Kurs-/Review- oder Telegramabnahme.
Die folgenden älteren Einträge behalten ihren jeweiligen datierten Umfang.

Der neue Auftrag lautet, die nächsten Schritte der fachlichen Abnahme und der
Telegram-/Reviewbereitstellung möglichst selbstständig umzusetzen. Die bereits
erteilte Freigabe für Merge bei grünen Prüfungen und PC-Bereitstellung gilt für
diesen anschließenden Schnitt. Ausgangspunkt ist unverändertes Main `f0818de7`;
der separate Branch ist `feat/review-notification-acceptance`.

Der [v1.5.67-Lieferumfang](../releases/V1.5.67-REVIEW-NOTIFICATIONS.md) erweitert
die bestehenden Diagnose- und Aktivierungswege. Er erstellt keine zweite
Kursbeschaffung oder Benachrichtigungspipeline. Die gespeicherte Zustellvorschau
deckt alle Arbeitsbereiche, beide Reviewfamilien und wartende ältere Meldungen
ab. Gegenprüfung vor Versand verwendet die vorhandenen Regelentscheidungen;
eine fehlende Verlustprämisse pausiert nur den betreffenden Hinweis. Die
20-Sitzungen-Erinnerung bleibt bei ausreichend belegten Sitzungen auch ohne
aktuellen Geldkurs möglich.

**Noch gesondert nachzuweisen:** eigene reguläre PR-/Main-Prüfungen,
zurückgelesener veröffentlichter Tag, spätere PC-Installation, ausdrücklich
angewandte Reviewfreigabe und tatsächliche Zustellung aus der normalen Outbox.
Ein Telegram-Preflight bestätigt Bot und vorhandenes Ziel, versendet aber keine
Testnachricht. Er beweist weder Schreibberechtigung noch Zustellung. Die
Vorbereitung enthält keine privaten Depotdaten, aktiviert keine Anbieter und
ändert weder Kaufwährungen noch Stammdaten oder manuelle Kurszuordnungen.

**Fachliche Restarbeit nach dem erweiterten privaten Read:** konkrete
gettex-Auftragsfehler und Regel-/Termingründe auswerten; bei Parserproblemen die
tatsächlich gespeicherte Originalform beim Product-Owner prüfen. HSBC-KID,
nicht erkannte BNP-Feldformen, fehlende Listing-Einheiten und Kalenderabdeckung
werden nicht durch eine Telegramfreigabe gelöst. Bestehende zulässige
Readiness-/Reparse-/Originalimportpfade bleiben zuständig. Eine fehlende
persönliche Ausstiegsplatzwahl und echte Belegwidersprüche bleiben konkrete
Nutzerentscheidungen. Die offenen Entwürfe #391/#396/#335 und andere PRs sind
kein Bestandteil dieses Schnitts.

## Optionsschein-Vorschlag · freigegebene PC-Bereitstellung v1.5.66 · 11.12.2026

Der Nutzer hat [PR #395](https://github.com/burckhju/trading-workspace/pull/395)
bei grünen Prüfungen zum Merge und zur PC-Bereitstellung freigegeben. Der
Feature-Head `470fbba109847da0fa4a2309558602ac9665248b` auf Main
`72c1e85c3b711db9eb1c64438c6c619d5a675274` hat seine regulären Prüfungen
bestanden. Die nun ergänzte Versionsvorbereitung auf `1.5.66` benötigt ihre
eigenen PR-Prüfungen und nach dem Merge die natürlichen Main-Pushprüfungen.
Der veröffentlichte Tag `v1.5.65` bleibt unverändert auf `72c1e85c`.

Die [Liefernotiz](../releases/V1.5.66-WARRANT-ONBOARDING.md) nennt Umfang,
Migration `20261211_0065`, Veröffentlichungsfolge und die spätere gepinnte
PC-Übergabe. Der bestehende Launcher erhält Konfiguration, Compose-Kette,
Zustimmungen und Sicherungen. Diese Bereitstellung führt keine PC-Installation,
Produktbestätigung, Buchung oder Anbieteraktivierung aus. #391 und #396 bleiben
separate Entwürfe. Die folgenden datierten Einträge behalten ihren damaligen
Nachweisumfang.

## Optionsschein aus exakter ISIN · Branch-Entwurf 11.12.2026

Der separate Branch `feat/warrant-confirmed-onboarding` ergänzt einen gemeinsamen
Vorschau- und Bestätigungsablauf für einmalige ISIN-Eingabe und bestehende
Importzeilen. Nach dem zwischenzeitlichen Merge von #394 ist die Basis `main`
auf `72c1e85c3b711db9eb1c64438c6c619d5a675274`; ursprünglicher Ausgangspunkt
war `fb714d11f4c4d69426e5e16ef11079ef5b26337c`. Beim Abgleich war
`v1.5.64` auf `5fda1a7f0f9cda6f3339abeee0d1a8baf074e46c` veröffentlicht,
während `main` bereits 1.5.65 vorbereitet.
Die zusammengeführten gettex-Schnitte #388/#390 werden wiederverwendet.
Der offene Entwurf #391 bleibt getrennt. Die nun integrierte Kursversorgung aus
#394 bleibt für die zweckgebundene Prüfung tatsächlicher Positionen zuständig.

Stammdaten, Originalbelege, Notierungen und drei getrennte Kurs-/Prüfzustände
werden vorgelegt. Erst eine Bestätigung übernimmt den geprüften Stand und
gegebenenfalls die Importzuordnung atomar. Geänderte Grundlagen führen zu
einer aktualisierten Vorschau; bestätigte Vorschläge bleiben idempotent.
Die Produkt-ID führt zum bestehenden Tradeplan und zur ausdrücklich externen
tatsächlichen Kauferfassung. Markt- oder Plankurse füllen keine Buchungsdaten.

[Umfang, Quellen, echte Entscheidungen, Transaktionsvertrag und Prüfstand](../implementation/WARRANT_ONBOARDING.md).
Die gezielten Backend-/PostgreSQL-Prüfungen und der Frontend-/Browserablauf sind
dort getrennt dokumentiert. Die vollständige Qualifikation ist an die
[regulären Prüfungen von PR #395](https://github.com/burckhju/trading-workspace/pull/395/checks)
und dessen jeweiligen Head gebunden. Ein lokal wegen der temporären Ablage
abgebrochener Komplettversuch zählt nicht als bestandener Gesamtnachweis.
Keine eigene Versionsänderung gegenüber `main`, kein PR-Merge oder Release und kein Zugriff auf den
Linux-PC. Die folgenden datierten gettex- und Betriebsnachweise behalten ihren
historischen Geltungsbereich.

## Vorhandene Aktie als Optionsschein-Basiswert · Arbeitsstand 11.12.2026

Der aktuelle Fehlerkorrekturauftrag wird auf Main `72c1e85` in
`fix/existing-warrant-underlying` umgesetzt. Belegt sind die auf 100 aktive
Einträge begrenzte einmalige Formularladung und eine abweichende Normalisierung
formatierter Kennungen gegenüber der Duplikatprüfung. Serverseitige Suche und
Folgeseiten, bewusste Übernahme der bestehenden ID bei eindeutigem Duplikat und
konkrete Sperrgründe sind implementiert; fachliche Abnahme und Integration bleiben
separate Schritte. [Ursache, Schutzgrenzen und synthetische Prüfungen](../implementation/WARRANT_UNDERLYING_SELECTION.md).
PR #395 wurde isoliert auf exakte Wiederverwendung geprüft und bleibt separat.
Dieser Auftrag erlaubt keinen Merge, Release oder Eingriff am Linux-PC; die
folgenden älteren Lieferaufträge werden dadurch nicht erneut ausgeführt.

## Gezielte Kursversorgung und Depotprüfung · Arbeitsstand 11.12.2026

Der Nutzer hat den ergänzten Schnitt aus [PR #394](https://github.com/burckhju/trading-workspace/pull/394)
bei erfolgreichen Prüfungen zum Merge und zur PC-Bereitstellung freigegeben.
Die [Versionsvorbereitung v1.5.65](../releases/V1.5.65-TARGETED-WARRANT-QUOTES.md)
baut auf Main `fb714d11f4c4d69426e5e16ef11079ef5b26337c` auf. Eigene neue PR-Gates,
natürliche Main-Pushprüfungen, Tagveröffentlichung und spätere PC-Abnahme bleiben
getrennte Arbeitsschritte. Frühere CI-Ergebnisse werden keinem neuen Head
zugeschrieben.

Implementiert werden der gemeinsame gespeicherten-Kurs-zuerst-Abruf innerhalb
bestätigter zulässiger Routen, konkrete Zweckqualifikation, passive Anzeige-/
Diagnosepfade, weitergereichte lokale Rendererfristen, ein endlicher erneuter
Depotdurchgang zwischen Katalogaufgaben und der kombinierte lesende Nachweis von
Kursversorgung, eigenständigem Monitoringlauf und gespeicherter indikativer
Bewertung. Bestehende feste Quellenbindungen und fehlende Fachbelege bleiben
verbindlich. Der Schnitt aktiviert keine Anbieter, Zustimmung oder Regel und
enthält keine privaten Depotdaten.

**Nächster Liefernachweis:** Den vollständigen ergänzten Versionshead qualifizieren,
bei grünen Pflichtgates mergen, die natürlichen Mainläufe abwarten und den vom
bestehenden Publisher veröffentlichten Tag direkt zurücklesen. Anschließend den
normalen gepinnten PC-Updatebefehl und den rein lesenden Abnahmehelper übergeben.
Die tatsächliche Installation und Versorgung jeder bestehenden Position sind
dadurch nicht vorweggenommen. Eine echte verbleibende Quellenlücke wird erst nach
dieser lokalen Abnahme bewertet. Die folgenden datierten Einträge behalten ihren
historischen Umfang.

## Gebundener Plan bis zum ersten Kauf · Auftrag 09.12.2026

**Aktiver enger Schnitt:** Auf `main` `4a02824d652d97524eae63e5bc9a46a6bf828040`
(`1.5.63`) den direkten Kaufweg für den gebundenen Optionsschein vervollständigen:
bekannte Stammdaten anzeigen, nur fehlende tatsächliche Ausführungsangaben
erfassen und eine eindeutige Notierungswährung als änderbaren Vorschlag erst
mit der bewussten Buchung übernehmen. Produktbindung und bestehende Herkunft
für Nachkäufe, Verkäufe und Korrekturen bleiben erhalten. Plan-/Marktpreise
werden keine Kaufpreise; frühere Buchungen und ungebundene Altpläne bleiben
unverändert. Kein neuer Brokerimport.

**Abnahme und Stand:** Umsetzung und synthetische Qualifikation auf separatem
Branch. Zwei Scheine desselben Basiswerts, Währungspriorität/Lücken/Konflikte,
drei verschiedene Plan-/Markt-/Kaufpreise sowie Herkunft und Wiederholung
sind im [Abnahmevertrag](../implementation/BOUND_PLAN_INITIAL_PURCHASE.md)
festgelegt. Testnachweisstellen und die tatsächlichen Laufnachweise sind dort
sowie im [Entwurfs-PR #391](https://github.com/burckhju/trading-workspace/pull/391)
mit dem jeweils geprüften Stand verknüpft.

**Freigabegrenze:** Keine echten Buchungen, kein Merge, Release oder Eingriff
am Linux-PC beauftragt. Die nachfolgenden datierten Betriebs-, Liefer- und
Quellennachweise bleiben historische Nachweise ihres jeweiligen Umfangs;
sie erteilen keine zusätzliche Freigabe für diesen Auftrag.

## Neue Optionsscheine mit ISIN · Arbeitsstand 07.12.2026

Der Schnitt baut auf Main und Softwaretag `v1.5.61` (`1e798dc6`) auf. Er betrifft neu angelegte
Optionsscheine und nachträglich korrigierte ISINs. Die historischen P01-Abnahmen betreffen das
damals gebundene Produkt. Die Zuordnung eines neuen Optionsscheins erfordert einen eigenen Beleg.

| Schritt | Verhalten |
|---|---|
| Produkt speichern | Die Anlage über `POST /api/v1/warrants` speichert die Produktbedingungen und bei prüfziffergültiger ISIN einen dauerhaften Einrichtungsauftrag in einer Transaktion (Schema `20261207_0063`). Das Formular erlaubt die Anlage mit ISIN ohne Notierungsangaben. Eine bekannte Notierung kann weiterhin mitgespeichert werden. |
| Import | API-Clients übergeben die vorhandene ISIN direkt im Anlageaufruf. Der Originaldokumentimport ordnet Dokumente bestehenden Produkten zu. Der Hebeltrader-Import erfasst historische Beobachtungen. Beide haben einen eigenen Zweck und erzeugen keine neuen Produktstammsätze. |
| Notierung einrichten | Der Kataloglauf verarbeitet offene Aufträge bei aktivem Refresh, freigegebener gettex-Einrichtung (`auto_configure_gettex`, ohne eigenen Wert gilt `auto_configure`) und aktiviertem gettex-Adapter mit bestätigter Privatnutzung. Der Adapter scannt MUND und MUNC für die ausstehenden ISINs im selben Viertelstundenfenster. Ein eindeutiger Treffer mit gültigem Geldkurs, MIC und Währung belegt die Route. Produktnotierung und validierte Quellenzuordnung werden gemeinsam gespeichert. Ein widersprüchlicher oder unvollständiger Beleg lässt den Auftrag offen. |
| Kursversorgung | Der nächste fällige Hintergrundlauf verwendet die vorhandene Quellenwahl und Kursspeicherung. Der Einrichtungsbeleg enthält die Dateinamen, Prüfsummen und die Zeit der gefundenen Kurszeile. Den ersten verwendbaren Geldkurs belegt erst die gespeicherte Beobachtung. Im Produktdetail ist der Stand bereits vor einer Position über „Kursversorgung lesen“ abrufbar. Die Positionsansicht zeigt den gespeicherten Kurs der ausgewählten Route mit Quellen- und Abrufzeit. |
| Einstandsvergleich | Der gespeicherte indikative Prüfstand nennt fehlende Produktdokumente, Preiseinheiten und Referenzmarkt-/Kalenderbelege. Die aktuelle Stücknotiz benötigt Product-Evidenz aus dem gebundenen Dokument oder dem qualifizierten Listing-Einheitenbeleg. Die gemeinsame Quotezeit, die Abrufzeit und die historische Kontinuität behalten jeweils ihren eigenen Belegstatus. |

Die allgemeine Erkennung kann ausgeschaltet bleiben, während gettex für neue Optionsscheine aktiv ist. [Gettex-Einstellung für den Betrieb](../automatic-market-data.md#set-up-only-gettex-routes-for-new-warrants)

Die Migration lässt den Bestand ohne neuen Auftrag. Vorhandene Mappings und ausdrückliche
Deaktivierungen werden respektiert. Fehlgeschlagene Versuche werden im konfigurierten
Discovery-Intervall wiederholt. Bei zeitversetzter Veröffentlichung der beiden Handelsplätze
prüft der Lauf einmal früher, sobald die kürzere Wartefrist für eine fehlende Datei verstrichen ist.
Netzwerkzugriffe laufen außerhalb der Produktanlage. Die
bestehenden Einstellungen für die automatische Positionsquellenauswahl gelten auch für die neue Route.

**HSBC-Folgeschnitt beim Product-Owner.** Den bereits beobachteten KID-Host anhand eines
Originals und geeigneter Negativproben für die automatische Beschaffung qualifizieren.
Die Bindung an Produkt-ISIN, Basiswert, Währung und Stücknotiz, die unterschiedlichen
Terminrollen sowie die Revisionsbildung sind vor der Freigabe zu testen. Der Aktien- und der
Indexfall benötigen jeweils passende Referenzmarktbelege. Die bekannte öffentliche Probe ist ein
Ausgangspunkt für die Entwicklung. [HSBC-Originalprobe](../reviews/ISSUER_AUTOMATED_SUPPLY_PROBES_2026-11-28.md#tatsächlich-ausgeführter-hsbc-handabruf)
· [Qualifiziertes gettex-Regelpaket](../reviews/GETTEX_LISTING_UNIT_ORIGINALS_2026-11-25.md)

**Spätere PC-Abnahme.** Nach freigegebener Auslieferung beim nächsten regulär neu angelegten
Optionsschein mit ISIN nach einem gewöhnlichen Hintergrundzyklus einmal den gespeicherten Stand
lesen. Bei eindeutiger Evidenz müssen Route, MIC/Währung und Kurs- oder Abrufstand zum
Optionsschein passen. Für eine bereits dazu erfasste Position zusätzlich auf den separaten
Einstandsvergleich und seine konkreten Beleglücken achten. Der Test benötigt weder einen Kauf
noch eine manuelle Zuordnung. Release, Installation und dieser PC-Nachweis stehen für den Schnitt aus.

## Dokumentinformationen

| Feld | Wert |
|---|---|
| Scanner-Fortschreibung | 06.12.2026: Nutzer bestätigt Betrieb v1.5.60 und beauftragt den US-Scanner aus PB-012 einschließlich Prüfung und PC-Bereitstellung. [Scanner und Scanner-Modell](#pb-012-scanner). |
| Revision | 03.12.2026: Main-Backend für den integrierten Dateievidenzschnitt v1.5.59 ist mit 6.636 bestandenen und zwei fehlgeschlagenen Tests abgeschlossen; 90,22 % Coverage, Testabschluss 23:36:09 Uhr MEZ. Ursache sind zwei bestehende Havana-Zeitzonenfixtures mit einer durch IANA 2026f überholten Annahme zum Herbstwechsel 2026. Neuer enger Folgeschnitt v1.5.60 ersetzt nur diese Datensätze durch den historisch belegten 01.11.2020 und synchronisiert die Versionen. Produktionslogik, gettex-Dateievidenz und Prüfanforderungen bleiben unverändert. Eigene neue Qualifikation und Veröffentlichung stehen aus; weder v1.5.59 noch v1.5.60 sind als Tag verfügbar. PC bleibt belegt auf v1.5.58; noch kein neuer PC-Updateauftrag. |
| Erstprüfung | 19.11.2026, 19:31:38 Uhr MEZ (Europe/Berlin), auf `254f0bbd52ab42e0120d381e915dc96c1118796c` / `v1.5.51` |
| Fortschreibung | 03.12.2026: tatsächlichen Main-CI-Fehlschlag, den Vergleich der unterschiedlichen Runner-/tzdata-Stände und den minimalen Fixture-Folgeschnitt dokumentiert. Vollständig grüne PR-385-Qualifikation und tatsächlicher Merge bleiben historisch gültig, ersetzen aber nicht das fehlgeschlagene Main-Gate. Die erfolgreiche Main-Frontend-/E2E-Qualifikation bleibt an b55579fb… gebunden. Aktuelle Docsfassung 481c89beb27f89d6c07db341866e674b6ae2b37e bytegenau als Ausgangspunkt übernommen; abgeschlossene PC-Reads und alle früheren Original-/Liefernachweise bleiben erhalten. Keine unveränderte CI-Wiederholung, kein veralteter tzdata-Pin, keine übernommene Abnahme für v1.5.60. |
| Geprüfter Produktstand | Ursprünglicher Daten-/Readervertrag auf `c7db441de36297a98d47cdf28c64b4e5d9994692` / v1.5.52; der ergänzende P01-Anschluss und P02-Resolverfix sind auf Release-Head `2701efa08c84c603c356e0312c0aefd409f4a4b0` und dem damaligen Main `eb7f89a30a1772f2c140c5a11cdfb0284d80fc3c` jeweils eigenständig qualifiziert. Die Oberfläche behält ihre eigenen #372-Nachweise. Direkter Deltaabgleich am 30.11. zwischen eb7f89a… und Main 1f90b35…: Market Data, Position Monitoring, Product, Market, Provider und Datenbankpfade unverändert. Keine Übertragung alter CI-Ergebnisse auf neuere Heads. Die vier technischen Nachfolger #374/#375/#376/#377 und der Versionsschnitt #379 wurden separat im Alt-PR-Abgleich auf f0cf1b3e… geprüft; diese CI bleibt an ihren tatsächlichen Head gebunden. Zusätzlicher Dateievidenzschnitt auf PR-Head `1214f12fc44091a6a5231570f2807658f071b373`, Tree `831142fa6cae2188fcecf16ab3bf8b45da8f3775`, tatsächlicher GitHub-Testmerge `429435edd2f9944b3b9b06bcbb3f9562faa83b34` vollständig durch eigene neue PR-Gates qualifiziert. Diese Nachweise gelten nicht vorab als erfolgreiche Main-Pushprüfung. Die spätere Main-Qualifikation auf identischem Tree ist wegen zweier veralteter Zeitzonenfixtures gescheitert; die neue Dateievidenz selbst besteht dort alle 20 Contract-/drei Historyfälle und vier Listing-Einheiten-PostgreSQL-Fälle. Der v1.5.60-Folgeschnitt braucht eigene neue Gates. |
| Aktueller Main | Unverändert `b55579fbd72e7b65f8224423650598be3c82f8d5`, VERSION 1.5.59, Tree `831142fa6cae2188fcecf16ab3bf8b45da8f3775`; Merge #385 am 03.12., 22:54:51 Uhr MEZ. Der Tree ist identisch zum erfolgreich geprüften PR-Head. Natürlicher Main-Backendlauf 47211748583 ist jedoch fehlgeschlagen: 6.636 bestanden, zwei überholte Havana-Fixtureannahmen fehlgeschlagen. Frontend 47211748883 und alle vier E2E-Jobs 47211748671 sind auf diesem Commit erfolgreich. Das Publikationsgate ist damit nicht erfüllt; v1.5.59 und v1.5.60 wurden als fehlende Tags zurückgelesen. Der vorbereitete Fixture-/Versionsschnitt v1.5.60 ist kein bereits integrierter oder veröffentlichter Nachfolger. Vorheriger veröffentlichter Stand und letzter PC bleiben v1.5.58 / 64b56b64d16bf68064b49db6b343ca06b8bdc879. |
| Tatsächlicher PC | Weiterhin kein v1.5.59-/v1.5.60-Installationsbeleg. Der fehlgeschlagene Main-Lieferlauf und die vorbereitete Fixturekorrektur verändern den PC nicht. Neuester enger Ursachenread am 03.12., 21:44:43,760744–21:44:43,871791 Uhr MEZ: vor/nach unveränderte Backendinstanz, Start 02.12., 21:02:35,465893075 Uhr MEZ, Image 64b56b64… und healthy; passiver gespeicherter Quellen-/Runtime-/Verbraucherread erfolgreich. Neue Speicherung um 21:40:42,722817 Uhr mit passender Quellen-/Sitzungsbindung. Das ist weiterhin v1.5.58, keine v1.5.59-Installation und kein vollständiger neuer Vier-Dienste-/Readiness-/Schemaread. Vorheriger enger Nutzerbeleg vom 03.12.: vor/nach unveränderter Backendstart 02.12., 21:02:35,465893075 Uhr MEZ, erwartetes Image 64b56b64… und jeweils healthy; passiver GET um 03.12., 21:23:10,102277 Uhr MEZ. Neue auswertbare Speicherung und wieder geschlossene Tageslücken sind direkt enthalten. Gleichbleibender Docker-Start und healthy belegen keine ununterbrochene Hostaktivität; kein neuer Vier-Dienste-/Readiness-/Schemaread. Historischer späterer enger Beleg vom 02.12.: unveränderter Backendstart 21:02:35,465893075 Uhr MEZ und erwartetes Image 64b56b64…, Health vor/nach healthy; passiver GET um 22:04:21,435274 Uhr mit neuer gespeicherter auswertbarer Bewertung und neuem Quoteempfang nach Start. Kein neuer vollständiger Vier-Dienste-/Readiness-/Schemabeleg im übergebenen Auszug. Früher Anlaufbeleg vom 02.12.: Backendstart 21:02:35,465893075 Uhr MEZ, vor/nach identisches Image trading-workspace-backend:migration-64b56b64d16bf68064b49db6b343ca06b8bdc879, Health jeweils starting; GET um 21:02:47,152927 Uhr MEZ erfolgreich. Das ist weder ein neuer Vier-Dienste-/Readiness-/Schemaread noch ein abgeschlossener Monitoringzyklus. Historischer Nutzerstatus am 30.11.: v1.5.58 auf 64b56b64d16bf68064b49db6b343ca06b8bdc879, alle vier Dienste healthy, Bereitschaft ready; Anwendungsimages tragen denselben Commit. Der Auszug enthält keinen absoluten PC-Ausführungszeitpunkt, keinen erneuten Schemaread und keine P01-Bewertung. Historischer enger DB-/Verbraucherbeleg: Vollständige Installations-/Schema-/Containerbindung im passiven P01-Read vom 30.11., 14:19:12,696927–14:19:15,123872 Uhr MEZ: v1.5.57 auf 1f90b3515b8ffe028e2c71a074095a11e877655c, Schema 20261124_0061, vier gesunde Dienste, vor/nach identisch. Neue gespeicherte Bewertung nach Backendstart 13:39:14 MEZ belegt technischen Wiederanlauf; jüngste Bewertung 13:58:59 MEZ bleibt UNAVAILABLE. Drei frühere V2-BELOW_ENTRY-Eingänge direkt bestätigt. Keine neue Gesamtinventur; letzte vollständige Inventur weiterhin 22.11. |
| Softwareversionstag im Alt-PR-Abgleich vom 29.11.2026 | `v1.5.56` wurde damals direkt als Commitref auf `f0cf1b3e2ad0f024eb14f67e53c959ac6218cfff` aufgelöst. Veröffentlichter Git-Tag und GitHub-Release-Objekt sind getrennte Nachweisarten; dies ist kein erneuter aktueller Tagabruf. |
| GitHub-Release-Auswahl `latest` im Read vom 29.11.2026 | `v1.0.0-product-selection` war das von GitHub als `latest` gelieferte Release-Objekt, nicht der neueste veröffentlichte Softwareversionstag. |
| Historischer Repository-PC-Beleg des Alt-PR-Audits | v1.5.54-Readback auf `9a5e59dac3bb219cbc40641e62e75871eb2ed131` im Quellenkandidatenpaket vom 24.11.2026, 20:33 Uhr MEZ, vor/nach verifiziert; letzte vollständige Inventur weiterhin vom 22.11. Die späteren engen P01-Belege sind eigenständig unten dokumentiert. |
| Begrenzte Betreiberreferenz des Alt-PR-Audits vom 27.11.2026 | Die übermittelte Referenz nannte v1.5.55, P01-Produktbindung und gettex-Listing; dieser Alt-PR-Audit führte keinen eigenen PC-Read aus und konnte daraus allein weder Mappinganwendung noch V2-Abnahme ableiten. Die gesonderten [P01-Anwendungsbelege](#p01-anwendung-20261127) und der [Verbraucherbeleg vom 30.11.](#p01-verbraucher-20261130) bleiben davon getrennt und werden nicht zurückgesetzt. |
| Übermittelter Betreiberbeleg vom 29.11.2026 | Der in [#379](https://github.com/burckhju/trading-workspace/pull/379) abgegrenzte Statusauszug nennt `1.5.56`, `f0cf1b3e2ad0f024eb14f67e53c959ac6218cfff`, vier Dienste `healthy` und Bereitschaft `ready`. Er belegt die Softwareinstallation, enthält aber weder absoluten Ausführungszeitpunkt noch explizite Schemarevision. Private Bestände, Backup-/Recoveryqualifikation, P01-Verbraucher und Fachabnahme werden dadurch nicht bestätigt. Der Audit hat den PC nicht selbst ausgelesen. |
| Funktion | Einzige maßgebliche Quelle des aktuellen Aufgabenstatus; bestehende PB-/FT-/M-Kennungen und Owner bleiben erhalten |
| Prüfgrenze | P01-Original-/Product-/Mappingqualifikation, erste auswertbare V2-Eingänge und Wiederanlauf-/Preiserholung vom 02.12. bleiben geschlossen. Der Mehrstundenread vom 03.12. belegt wiederkehrende Tageslücken. Der anschließende Ursachenread typisiert aktuelle NO_QUOTE-/Cache- und Fehlerbefunde am PC, enthält jedoch weder die konkreten Originaldateien noch sämtliche historischen Gap-Bewertungsinputs. Zeitnahe Samples und Episoden sind keine vollständige Kausalkette; 50 jüngste Einzelsamples sind vom 177-Slot-Aggregat getrennt. Der neue Dateievidenzschnitt verbessert künftige Diagnosen, beweist keine aktuelle Lieferreparatur und lockert keine Preiseingangs-, Ask-, Frische-, Cache-/Throttle- oder Schedulerregel. Keine ununterbrochene Hostaktivität aus Containerstatus abgeleitet. Kein eigener PC-Zugang, keine neue PC-Installation, keine volle B04/B57/B58-Abnahme oder Gesamtquote. Historische Gzip-/Ask-Ursachen werden neuen Lücken nicht pauschal zugeschrieben. Der Dateievidenzanschluss ist nun auf eigenem PR-Head technisch qualifiziert und integriert; Veröffentlichung und reale PC-Dateievidenz sind dadurch noch nicht belegt. Die nachgewiesene Testdatenursache des Main-Fehlschlags ist kein belegter Produktionsfehler des Dateievidenzpfads. Der minimale Fixture-Fix lockert weder fachliche Regeln noch Tests; neue Qualifikation und Tagveröffentlichung bleiben ausstehend. |

Die folgenden datierten Fortschreibungen beschreiben jeweils ihren damaligen
Stand. Insbesondere werden frühere Liefer- und Installationsvorbereitungen
nicht erneut zum Auftrag. Der [einzige nächste P01-Arbeitsauftrag](#naechster-schnitt)
behält seine Priorität; die davon getrennte Alt-PR-Konsolidierung erteilt keine
neue Betriebs-, Quellen- oder Handelsfreigabe.

<a id="p01-main-ci-blocker-20261203"></a>
## Fortschreibung — Main-Liefergate durch überholte Zeitzonenfixtures gesperrt, Folgeschnitt v1.5.60 vorbereitet

**Tatsächlicher Main-Abschluss:** Der [Backendlauf 47211748583](https://github.com/burckhju/trading-workspace/actions/runs/47211748583)
auf **`b55579fbd72e7b65f8224423650598be3c82f8d5`** endet mit
**6.636 bestandenen und zwei fehlgeschlagenen Tests**, **90,22 % Coverage**
und einer bekannten Starlette-/AnyIO-DeprecationWarning. Testabschluss:
**03.12.2026, 23:36:09 Uhr MEZ**. Das ist ein fehlgeschlagenes Pflichtgate;
die zuvor grüne PR-Qualifikation wird nicht zu einer Main-Abnahme umgedeutet.

Die beiden Fehler liegen in den vorhandenen Performance-Periodentests
[test_periods.py](../../tests/unit/backend/features/performance/test_periods.py):
`test_invalid_or_unsupported_report_boundaries_are_input_errors` im
Havana-Fall und `test_invalid_source_dates_are_unknown_without_invented_anchor_time`
im Fall `ambiguous`. Beide Datensätze setzen lokale Mitternacht am
**01.11.2026 in America/Havana** als mehrdeutig voraus. Die **20 neuen
Dateievidenz-Contractfälle**, **drei Historyfälle** und **vier bestehenden
Listing-Einheiten-PostgreSQL-Fälle** sind auch im Mainlauf tatsächlich
bestanden und in den 6.636 enthalten. Die beiden Fehler werden daher nicht
als Regression dieser Dateievidenzfälle ausgegeben.

| Natürlicher Mainlauf auf b55579fb… | Tatsächliches Ergebnis |
|---|---|
| [Backend](https://github.com/burckhju/trading-workspace/actions/runs/47211748583) | Fehlgeschlagen: 6.636 bestanden / zwei Havana-Fixtures fehlgeschlagen; 90,22 % Coverage, eine bekannte Warnung |
| [Frontend](https://github.com/burckhju/trading-workspace/actions/runs/47211748883) | Erfolgreich: 2.860 Tests in 212 Dateien und Build; Abschluss 03.12., 22:59:01 Uhr MEZ |
| [End-to-End](https://github.com/burckhju/trading-workspace/actions/runs/47211748671) | Alle vier Jobs erfolgreich; Smoke 208 bestanden / fünf vorgesehene Skips. Separate Owner-Journeys 1 + 2 + 1 + 1 tatsächlich bestanden; Workflowabschluss 03.12., 23:01:01 Uhr MEZ |

**Belegte Ursache:** PR-Testmerge und Main haben denselben Tree
`831142fa6cae2188fcecf16ab3bf8b45da8f3775`, liefen aber auf unterschiedlichen
Ubuntu-26.04-Runner-Images. Die Joblogs nennen die Imageversionen; ihre
zugehörigen offiziellen Manifeste nennen unterschiedliche tzdata-Pakete:

| Lauf | Protokolliertes Runner-Image | Paket laut passendem offiziellem Manifest |
|---|---|---|
| Grüner PR-Lauf 47204259040 | 20261122.9.1 | [tzdata 2026e-0ubuntu0.26.04.1](https://github.com/actions/runner-images/blob/ubuntu26/20261122.9/images/ubuntu/Ubuntu2604-Readme.md) |
| Fehlgeschlagener Mainlauf 47211748583 | 20261129.15.1 | [tzdata 2026f-0ubuntu0.26.04.1](https://github.com/actions/runner-images/blob/ubuntu26/20261129.15/images/ubuntu/Ubuntu2604-Readme.md) |

[IANA 2026f](https://www.iana.org/time-zones/releases/2026f) hebt den
kubanischen Herbst-Rücksprung am 01.11.2026 auf. Damit ist die getestete
Mitternacht in den neuen Regeln eindeutig; die Produktionsfunktion darf
keinen Mehrdeutigkeitsfehler erfinden. Die Paketstände stammen aus den
exakt passenden Image-Manifesten, nicht aus einem behaupteten nachträglichen
`dpkg`-Read im beendeten Job. Zusätzlich wurden die tatsächlichen
Periodenfunktionen isoliert mit **2026c** und **2026f** ausgeführt: Der
alte 2026-Datensatz reproduziert genau die Abweichung; der historische
**01.11.2020** erhält die Mehrdeutigkeit und sämtliche bisherigen Assertions.

**Minimaler nächster Lieferumfang:** Zwei Testdatensätze wechseln auf
**America/Havana, 01.11.2020**. Testfälle, Assertions und fachliche
Produktionsregeln bleiben gleich. Es gibt keinen unveränderten Retry,
keinen Pin auf veraltete Zeitzonendaten, keine abgeschwächte Assertion und
keinen zusätzlichen Testskip. Der vorhandene Dateievidenzanschluss wird
nicht neu implementiert. Der [Folgeschnitt v1.5.60](../releases/V1.5.60-HISTORICAL-PERIOD-FIXTURES.md)
synchronisiert die fünf Versionswerte; dadurch greifen die vorhandenen
regulären PR-Prüfungen und später alle drei natürlichen Main-Pushgates,
ohne Workflow- oder Dependencyänderung.

**Veröffentlichung und PC bleiben offen:** v1.5.59 und v1.5.60 wurden als
fehlende Tags zurückgelesen. Der Publisher hat wegen des fehlgeschlagenen
Pflichtgates keine fertige v1.5.59-Lieferung erzeugt. Eigene neue PR-/Main-
Qualifikation und tatsächlicher Tagcommit des v1.5.60-Folgeschnitts sind
noch nicht belegt. Die erfolgreichen alten PR-, Frontend- und E2E-Ergebnisse
werden nicht auf den neuen Head übertragen. Noch kein neuer PC-Befehl;
zuletzt tatsächlicher Stand bleibt **v1.5.58 / 64b56b64…**. Die neue
Dateievidenz ist eine Diagnoseverbesserung, keine abgenommene regelmäßige
P01-Versorgung oder vollständige B04-/B57-/B58-/B06-Abnahme.

<a id="p01-auslieferung-20261203"></a>
## Fortschreibung — gettex-Dateievidenz vollständig PR-qualifiziert und integriert, 03.12.2026

**Nachfolgender Stand:** Das hier noch laufende Main-Backendgate ist
[inzwischen wegen zweier überholter Zeitzonenfixtures fehlgeschlagen](#p01-main-ci-blocker-20261203).
Die grüne PR-Qualifikation und Integration bleiben erhalten; v1.5.59 ist
nicht veröffentlicht. Der datierte Zwischenstand wird nicht nachträglich umgeschrieben.

**Tatsächliche Integration:** [PR #385](https://github.com/burckhju/trading-workspace/pull/385)
ist am **03.12.2026, 22:54:51 Uhr MEZ** nach vollständig grüner eigener
Qualifikation gemergt. Neuer Main: `b55579fbd72e7b65f8224423650598be3c82f8d5`.
Der geprüfte PR-Head ist `1214f12fc44091a6a5231570f2807658f071b373`, sein Tree
`831142fa6cae2188fcecf16ab3bf8b45da8f3775`, die Base
`64b56b64d16bf68064b49db6b343ca06b8bdc879` / v1.5.58. Der tatsächliche
GitHub-Testmerge **`429435edd2f9944b3b9b06bcbb3f9562faa83b34`** ist in den
Checkoutlogs der neuen PR-Workflows direkt belegt.

| Neue PR-Prüfung | Tatsächliches Ergebnis |
|---|---|
| [Backend](https://github.com/burckhju/trading-workspace/actions/runs/47204259040) | 6.638 Tests bestanden, 90,22 % Coverage, eine bekannte Starlette-/AnyIO-DeprecationWarning. Testabschluss 03.12., 22:53:29 Uhr MEZ. Ruff, Black, mypy und beide Nebenjobs erfolgreich. Vier Listing-Einheiten-PostgreSQL-Fälle und die neuen 20 Contract-/drei Historyfälle tatsächlich ausgeführt; sie sind bereits in der Gesamtsumme enthalten. |
| [Frontend](https://github.com/burckhju/trading-workspace/actions/runs/47204258681) | 2.860 Tests in 212 Dateien, 96,63 % Statementcoverage; Typ-, Lint-, Format- und Buildprüfungen erfolgreich. |
| [End-to-End](https://github.com/burckhju/trading-workspace/actions/runs/47204258700) | Alle vier Jobs erfolgreich: Smoke 208 bestanden / fünf vorgesehene Skips; die entsprechenden Owner-Journeys separat tatsächlich ausgeführt: Governance 1, Journal/Evidenz 2, Realized Gross 1 und Full-close 1. |
| [Version](https://github.com/burckhju/trading-workspace/actions/runs/47204258847) | Versions-/Publikationsguards erfolgreich; der Tagjob auf dem PR ist bestimmungsgemäß übersprungen. Das ist kein Release-Tag. |

**Integrierter Umfang:** Der ohnehin bestehende gemeinsame gettex-Scan
liefert optionale `source_file_evidence` bis zum vorhandenen passiven
Quotehistory-Read: verwendete Datei und UTC-Dateifenster, Hash/Byteumfang der
Gzip-Dateibytes nach HTTP-Content-Decoding, Scanabschluss, tatsächliche
Zielmitgliedschaft und nach bestehender Präfixregel gezählte Kandidaten.
Cachetreffer bewahren die ursprünglichen Dateifakten. Legacy-Samples und
unvollständige Fehlerpfade erfinden keine Dateievidenz; der rohe neue
Abrufversuch bleibt vom gehaltenen letzten Erfolgsquote getrennt.

Quoteauswahl, Bid-/Askregeln, Frische, Cache-/Throttlefristen, Scheduler und
vorhandene Limits bleiben unverändert. Keine zusätzliche Beschaffung,
kein zweiter Scan, keine Migration. Der Rohpayload-Fingerprint darf den
Diagnosezusatz abbilden; Preis-/Samplefingerprints und fachliche
Bewertungsidentität bleiben getrennt. Die API erlaubt `days=1..31`, Standard
7; die 24 Stunden gehören nur zum gewählten Ursachenread mit `days=1`.
50 produktweite Einzelsamples und erster Capture je Route/5-Minuten-UTC-Slot
bleiben die vorhandenen Aufnahme-/Readergrenzen.

**Tatsächlich begonnene Main-Qualifikation:** Der neue Main-Tree
`831142fa6cae2188fcecf16ab3bf8b45da8f3775` ist direkt identisch zum geprüften
PR-Tree zurückgelesen. Die folgenden natürlichen **Push**-Läufe gehören
exakt zu Main `b55579fbd72e7b65f8224423650598be3c82f8d5`; im Read vom
**03.12., 22:55:11 Uhr MEZ** laufen sie noch:

| Main-Pushprüfung | Tatsächlicher Stand |
|---|---|
| [Backend](https://github.com/burckhju/trading-workspace/actions/runs/47211748583) | Läuft; noch kein abgeschlossenes Ergebnis. |
| [Frontend](https://github.com/burckhju/trading-workspace/actions/runs/47211748883) | Läuft; noch kein abgeschlossenes Ergebnis. |
| [End-to-End](https://github.com/burckhju/trading-workspace/actions/runs/47211748671) | Läuft; noch kein abgeschlossenes Ergebnis aller vier Jobs. |

**Noch offene Veröffentlichung:** Die drei vollständigen Main-Ergebnisse
und der anschließend vom vorhandenen Publisher erzeugte Tag v1.5.59 sind
noch nicht erfolgreich zurückgelesen. Die neuen PR-Ergebnisse ersetzen
keinen dieser separaten Nachweise. Ein gepinnter Updatebefehl wird erst
nach vollständigem Main-/Tagnachweis ergänzt; kein bestehender Tag wird
verschoben. Genau nächster Schnitt ist diese laufende Main-Qualifikation
mit anschließender Tagbereitstellung, noch keine Nutzer-PC-Handlung.

**PC- und Fachgrenze:** Der letzte tatsächliche PC-Read bleibt der
[Ursachenread um 21:44 Uhr](#p01-ursachenread-20261203) auf v1.5.58 /
64b56b64…; die Integration belegt keine Installation. Nach tatsächlicher
Lieferung folgt genau das Update über den vorhandenen Launcher, ohne
Originalimport, Mappingapply, Cache-Reset oder manuellen Providerabruf.
Der bisher auf 64b56b64… gebundene private Diagnosehelfer ist kein
Update-/Prüfauftrag für einen späteren Release.

Die Diagnoseverbesserung ist keine bewiesene Reparatur der regelmäßigen
P01-Versorgung. Erst der aktualisierte PC kann bei einem späteren regulären
Scan neue Dateievidenz speichern. Wiederanlauf-/Einzelbewertungsabnahmen
bleiben geschlossen; ursprüngliche strenge Bid-/OPEN-/Historien-/Frist- und
B06-Anforderungen sowie die volle B04-/B57-/B58-Abnahme bleiben getrennt.

<a id="p01-ursachenread-20261203"></a>
## Fortschreibung — P01-Quellenausfälle konkretisiert, Dateievidenzschnitt vorbereitet, 03.12.2026

**Nachfolgender Stand:** Der hier begründete Dateievidenzschnitt ist
[inzwischen auf eigenem PR-Head vollständig qualifiziert und integriert](#p01-auslieferung-20261203).
Der folgende Ursachen- und Vorbereitungsstand bleibt als datierter Beleg
erhalten; Veröffentlichung und PC-Anwendung werden gesondert nachgewiesen.

**Tatsächlich ausgeführt:** Der angeforderte gebündelte passive Ursachenread
lief am **03.12.2026, 21:44:43,760744–21:44:43,871791 Uhr MEZ** mit
`PASSIVE_STORED_READS`, ohne erfasste Lesefehler, Ergebnis
`READ_ONLY_CAPTURED`. Vor/nach sind Backendinstanz, Start
**02.12., 21:02:35,465893075 Uhr MEZ**, Image auf
`64b56b64d16bf68064b49db6b343ca06b8bdc879` und `healthy` unverändert.
Der belegt installierte Stand bleibt **v1.5.58**; es gibt keinen neuen
Vier-Dienste-/Readiness-/Schemaread und keine abgeleitete Host-Uptime.
Der vorbereitete v1.5.59-Schnitt ist davon getrennt.

**Erreichte Quellenabdeckung:** Alle **50 gelieferten Einzelsamples** passen
zum P01-Produkt, Provider `GETTEX_DELAYED` und exakt gebundenem privaten
`identity_key`; alle darin enthaltenen positiven Quotes passen zum Listing,
MUND und EUR. Kein Sample wurde wegen fremder Route übernommen. Die
Capturezeiten reichen von **13:26:21,612447 bis 21:40:41,883869 Uhr MEZ**.
Das ist eine gekappte Stichprobe mit dem ersten Capture je Route und
5-Minuten-Bucket in UTC, keine Liste sämtlicher Abrufversuche.

| Befund in den 50 Einzelsamples | Anzahl |
|---|---:|
| TWO_SIDED_WITHIN_AGE_LIMIT mit positivem EUR-Bid | 25 |
| WARRANT_NO_QUOTE_RETURNED | 14 |
| GETTEX_ROW_ASK_NOT_POSITIVE | 3 |
| GETTEX_DELAYED_TIMEOUT | 4 |
| GETTEX_DELAYED_REQUEST_THROTTLED | 3 |
| GETTEX_DELAYED_NETWORK_ERROR | 1 |

Cacheangaben: **37 HIT**, **2 BYPASS**, bei **11 Fehlern keine Cacheangabe**.
Von den 14 NO_QUOTE-Samples sind 13 HIT und einer BYPASS. Die 25 positiven
Samples haben bei Capture tatsächlich **308,258807 bis 1.517,469003 Sekunden**
Quellenalter. Die allgemeine 3.600-s-History-/Runtimequalifikation wird nicht
mit V2 gleichgesetzt; in diesen positiven Samples ist keine Überschreitung
der strengeren V2-Grenze von 1.800 Sekunden belegt. Kein Gzip-Fehler steht
in den 50 Einzelsamples. Das ist keine Gzip-Freiheit des ganzen Tages.

Das getrennte Segmentaggregat umfasst **177 gespeicherte Slots** im
rollierenden 24-Stunden-Fenster: **36 positive**, **53 REQUEST_FAILED** und
**88 NO_QUOTE**, dazu **22 verschiedene Quote-Evidenzen**. Die zusätzlichen
127 Einzelzeilen und ihre Gründe wurden nicht geliefert. Das Aggregat
wird weder als 177 erfolgreiche Abrufe noch als vollständige Ereignisfolge
oder Versuchszähler ausgegeben. Die große Lücke **10:38–14:23 Uhr MEZ** ist
weiterhin nur in ihrem späteren Abschnitt ab 13:26 Uhr durch diese Samples
abgedeckt; frühere historische Ursachen werden ihr nicht zugeschrieben.

**Drei gezielte Episoden, alle Zeiten MEZ:** Die Episoden 19, 20 und 21 sind
gegenüber dem [Mehrstundenread](#p01-mehrstunden-20261203) unverändert.

| Episode / gespeichertes Fenster am 03.12. | Konkreter öffnungsnaher Quellenbefund | Wiederkehr in der Stichprobe |
|---|---|---|
| 19: 19:10:24,927168–19:25:25,795468 | REQUEST_THROTTLED um 19:10:24,917784, 9,384 ms vor Öffnung; erneut um 19:19:23,305397 | Positiver Capture um 19:25:25,792252, 3,216 ms vor Schließung; Quelle 19:13:59,749825, bei Schließung 686,045643 s alt |
| 20: 19:40:27,124424–20:10:29,190912 | NO_QUOTE/HIT um 19:40:27,098619, 25,805 ms vor Öffnung; Batchempfang 19:35:10,095872. Weiterer NO_QUOTE/HIT um 19:55:28,313022 | Positiver Capture um 20:09:00,476469; Quelle 19:58:10,478523, bei Schließung 738,712389 s alt |
| 21: 20:40:31,068357–20:55:31,981298 | NO_QUOTE/HIT um 20:40:31,053442, 14,915 ms vor Öffnung; Batchempfang 20:36:50,441965 | Positiver Capture um 20:55:05,074255; Quelle 20:44:54,935862, Empfang 20:50:48,134214, bei Schließung 637,045436 s alt |

Die letzte zuvor beobachtete positive Quelle ist beim Öffnen von Episode 19
**1.742,481675 s**, bei Episode 20 **1.587,374599 s** alt. Diese beiden
Öffnungen werden deshalb nicht pauschal als 30-Minuten-Alterssperre erklärt.
Bei Episode 21 stammt die zuvor beobachtete Quelle dagegen von
**20:05:44,696693 Uhr MEZ** und ist beim Öffnen bereits **2.086,371664 s** alt;
ihre V2-Frist war um **20:35:44,696693 Uhr** erreicht. Das sind Alterswerte
der jeweils vorher in der Stichprobe beobachteten Quote, keine nachträglich
rekonstruierten vollständigen Inputs des gesperrten Assessments.

Der prozesslokale Runtimebefund nennt für die gebundene Quelle den letzten
NO_QUOTE-Fehler um **20:43:04,150085 Uhr** und Recovery um
**20:55:05,089587 Uhr**, vor dem Episodenschluss um **20:55:31,981298 Uhr**.
Die Runtime ist aktiv und führend; die tatsächlich gelesenen Einstellungen
sind **300 s Optionsscheinintervall** und **15 s Requestabstand**. Ein aktueller
Jobstatus ist keine lückenlose Betriebsabnahme. Die allgemeine Runtime-
Frischegrenze von 3.600 s ersetzt die V2-Grenze von 1.800 s nicht.

Die Millisekundenbezüge sind starke zeitliche Zuordnung von Quellenbefund
und Episodenübergang. Die gespeicherten einzelnen Gap-Assessments und ihre
Eingangsreferenzen fehlen im API-Ergebnis; eine vollständige direkte
Kausalkette wird nicht behauptet. `samples_inside_interval` zählt auch die
positive Wiederkehr: bei Episode 21 liegt nur diese im Intervall, während
der NO_QUOTE-Capture 14,915 ms vor Öffnung liegt. Die Samplezahlen innerhalb
eines Fensters sind deshalb keine Zahl gescheiterter Versuche.

**Neue gespeicherte Verbraucherwirkung:** Der reduzierte Consumer ist
`READ_ONLY`, die Route stimmt mit dem Ziel überein. Ergebnis
`BELOW_ENTRY / INDICATIVE_BID_BELOW_GROSS_ENTRY`, Regel
`indicative-entry-review-v2`; Bewertung **21:40:42,390661**, Speicherung
**21:40:42,722817**, Quelle **21:29:44,236174**, Empfang **21:40:36,751087**.
**55 abgeschlossene Sitzungen** sind exakt an diese Quellenzeit gebunden.
Quellenalter: **658,154487 s bei Bewertung**, **899,616977 s beim Read um
21:44:43,853151 Uhr MEZ**. Der reduzierte Consumer enthält keinen Bidbetrag;
ein positives EUR-Sample mit identischer Quellen-/Empfangs-/Listingbindung
liegt **0,506792 s vor der Bewertung**. Der bereits vollständig qualifizierte
Erfolgsread bleibt zusätzlich erhalten. Kein heutiger Dauerpreis wird aus
diesen datierten Beobachtungen abgeleitet.

**Konkrete verbleibende Lücke und erster Umsetzungsschritt:** Der bisherige
NO_QUOTE-/Cachebeleg enthält weder den exakt verwendeten Dateinamen und sein
Quellenfenster noch Hash/Byteumfang des gzip-Originals, Scanabschluss und
gezählte erkannte ISIN-Kandidatenzeilen im gebundenen Zielbereich. Aus
NO_QUOTE allein folgt keine nachgewiesene P01-Abwesenheit in einer konkreten
vollständig geprüften Datei. Genau diese bereits belegte Provenienzlücke
wird beim vorhandenen gettex-Parser/Adapter und Market-Data-Owner geschlossen:
**optionale reine Dateidiagnose im ohnehin bestehenden gemeinsamen Scan
gewinnen und über Cache, Quotehistory-Persistenz und bestehende API erhalten**.
Die Metadaten qualifizieren Dateibezug und beobachteten Scanumfang, keine
zusätzliche positive Quote oder instrumentbezogene Handelbarkeit.

Der [v1.5.59-Lieferschnitt](../releases/V1.5.59-GETTEX-FILE-PROVENANCE.md)
bereitet diese Diagnoseverbesserung auf Main **64b56b64… / v1.5.58** vor.
Keine zusätzliche Abfrage, kein zweiter Dateiscan, keine Migration und keine
Änderung von Quoteauswahl, Ask-/Bidvalidierung, Cache-/Throttlefristen,
Scheduler oder V2-Frische gehören dazu. Alte Samples behalten ihre
unbekannte Dateievidenz; historische Dateien werden nicht geraten oder
nachträglich zugeordnet. Die tatsächliche neue Headqualifikation,
Veröffentlichung und spätere PC-Anwendung sind gesondert nachzuweisen.
Die regelmäßige Versorgung ist noch nicht repariert oder abgenommen.
Ein weiterer pauschaler PC-Export ist jetzt kein offener Schritt.

**Privater Prüfbeleg:** Originaldatei mit **63.441 Bytes**, SHA256
`440b21716ededc3d340533f4430e30afad04560c63d6c69c691b7308d95b1ff1`.
Private UUIDs, Identitätswerte, Depotwerte und Originaldateien bleiben
außerhalb des Repositorys. Original-BID-Zeit, instrumentbezogener OPEN-Status
samt Geltung, historische Maßstabskontinuität, Produktfristen, B06 und die
volle B04-/B57-/B58-Abnahme bleiben getrennte Anforderungen.

<a id="p01-mehrstunden-20261203"></a>
## Fortschreibung — P01-V2 erneut auswertbar, mehrstündige Tageslücken konkret belegt, 03.12.2026

**Nachfolgender Stand:** Der hier angeforderte enge Ursachenread ist
[um 21:44 Uhr tatsächlich ausgeführt und ausgewertet](#p01-ursachenread-20261203).
Die konkrete Dateievidenzlücke führt jetzt zum ergänzenden Implementierungs-/
Qualifikationsschnitt im [einzigen aktuellen Auftrag](#naechster-schnitt).
Der folgende datierte Beobachtungs- und Planungsstand bleibt erhalten.

**Tatsächlich ausgeführter Mehrstundenread:** Der neue private `READ_ONLY`-GET
lief am **03.12.2026, 21:23:10,102277 Uhr MEZ**. Die Nutzerabfragen nennen
vor/nach denselben Backendstart **02.12.2026, 21:02:35,465893075 Uhr MEZ**,
dasselbe erwartete Image
`trading-workspace-backend:migration-64b56b64d16bf68064b49db6b343ca06b8bdc879`
und jeweils **healthy**. Main und Tag v1.5.58 sind am 03.12. erneut unverändert
auf diesem Releasecommit gelesen. Es gibt keinen neuen vollständigen
Vier-Dienste-, Readiness- oder Schemabeleg. **Unveränderter Docker-Start und
healthy beweisen keine ununterbrochene Hostaktivität**; insbesondere wird
Host-Suspend dadurch nicht ausgeschlossen. Zwischen dem Erfolgsread vom
02.12. und dem neuen GET liegen **23 Stunden 18 Minuten 48,667003 Sekunden**.
Das ist der Abstand zweier Reads, keine gemessene Betriebsdauer.

**Neue gespeicherte Verbraucherwirkung:** Die jüngste Assessment-ID ist neu.
Die archivgebundene Trade-/Positionszuordnung, Owner-Basis und verwendete
Listing-/Quellenidentität sind gegenüber dem Erfolgsread vom 02.12. identisch.
Private Kennungen und wirtschaftliche Einzelwerte bleiben im privaten Beleg.

| Tatsächlicher Eingang / Ereignis am 03.12., MEZ | Nachweis |
|---|---|
| Quellenereignis | 20:59:57,776483 |
| Separater Empfang | 21:06:31,959053 |
| Bewertung | 21:10:35,944457 |
| Speicherung | 21:10:36,255076 |
| Ergebnis / Regel | BELOW_ENTRY / indicative-entry-review-v2 |
| Modus / gespeicherte Frische | DELAYED_SOURCE_BID / WITHIN_1800_SECONDS |
| Bid / Quellenalter bei Bewertung | positiver EUR-Bid / 638,167974 Sekunden |
| Quellenalter beim tatsächlichen GET | 1.392,325794 Sekunden |
| Sitzungen | 55 abgeschlossene Sitzungen; session_count_at exakt gleich source_quote_at |

Die Route bleibt `GETTEX_DELAYED / MUND / OFFICIAL_DELAYED_PRETRADE`.
`document_readiness=AVAILABLE` enthält keine Probleme und nennt den neuen
Versuch um **21:10:35,156048 Uhr MEZ**. Der DTO enthält keine vollständige
neue Product-/Terms-/KID-/Einheitenrevisionsextraktion und keine erneute
Enumeration aller aktiven Listings. Die abgeschlossene historische
Original-, Product-, Mapping- und Revisionsqualifikation wird erhalten.

**Vollständige Episodendifferenz:** Der Bewertungszähler steigt gegenüber
dem Erfolgsread vom 02.12. von **140 auf 177**, der Episodenzähler von
**14 auf 23**. Die neue Liste enthält **23 eindeutige Episoden**, entspricht
also dem vollständigen gezählten Bestand; alle bisherigen 14 sind unverändert
enthalten. Die **37 zusätzlichen Speicherungen** sind Reviewdatensätze der
bestehenden V1-/V2-Familie, keine 37 einzeln vollqualifizierten erfolgreichen
V2-Eingänge. Alle neun hinzugekommenen DATA_UNAVAILABLE-Episoden sind beim
Read mit `INDICATIVE_PRICE_AVAILABLE` geschlossen. Dieser Schließgrund belegt
Wiederverfügbarkeit, aber nicht für sich den Ausgang BELOW_ENTRY jeder
schließenden Bewertung. Aktiv bleiben nur ENTRY_LOSS und REVIEW_DUE; deren
Fortbestand beweist keine durchgehende aktuelle Quote.

| Neue DATA_UNAVAILABLE-Episode | Eröffnet, MEZ | Geschlossen, MEZ | Gespeicherte Episodendauer |
|---|---|---|---|
| 13 | 02.12. 22:22:26,085432 | 03.12. 08:23:10,088197 | 10:00:44,002765 |
| 14 | 03.12. 08:38:11,123571 | 03.12. 09:08:12,836547 | 00:30:01,712976 |
| 15 | 03.12. 09:38:14,807743 | 03.12. 10:08:16,907324 | 00:30:02,099581 |
| 16 | 03.12. 10:38:18,850254 | 03.12. 14:23:32,822411 | 03:45:13,972157 |
| 17 | 03.12. 14:53:34,584426 | 03.12. 15:38:37,237140 | 00:45:02,652714 |
| 18 | 03.12. 15:53:38,548414 | 03.12. 17:55:20,304566 | 02:01:41,756152 |
| 19 | 03.12. 19:10:24,927168 | 03.12. 19:25:25,795468 | 00:15:00,868300 |
| 20 | 03.12. 19:40:27,124424 | 03.12. 20:10:29,190912 | 00:30:02,066488 |
| 21 | 03.12. 20:40:31,068357 | 03.12. 20:55:31,981298 | 00:15:00,912941 |

**Nacht und Tagesfenster getrennt:** Die überwiegende Nacht-/Morgenphase von
Episode 13 wird separat betrachtet. Sie erklärt die acht weiteren Episoden
nicht; sieben beginnen nach 09:00 Uhr, Episode 14 reicht über 09:00 Uhr
hinaus. Allgemeine Börsenzeiten ersetzen weiterhin keinen instrumentbezogen
gültigen OPEN-Beleg. Im zuvor gewählten Beobachtungsfenster **03.12.,
09:00–12:00 Uhr MEZ** liegen die Episodenanteile 09:00–09:08:12,836547,
09:38:14,807743–10:08:16,907324 und 10:38:18,850254–12:00 Uhr. Ihre Summe
beträgt **1 Stunde 59 Minuten 56,085874 Sekunden**. Das ist die Dauer
persistierter Episodenzustände im Fenster, keine kontinuierliche Messung aller
Quotes, Abrufe oder der Host-Uptime. Die längsten neuen Tagesepisoden dauern
**3 Stunden 45 Minuten 13,972157 Sekunden** und **2 Stunden 1 Minute
41,756152 Sekunden**. Eine fehlende neue Speicherung allein wäre wegen der
vorhandenen Deduplikation kein Beweis eines ausgebliebenen Runnerzyklus;
hier sind jedoch konkrete neue Datenlückenzustände gespeichert.

**Abnahme und unveränderte Grenzen:** Die erste auswertbare P01-V2-Bewertung
und der [Wiederanlauf-/Preiserholungsnachweis vom 02.12.](#p01-wiederanlauf-erfolg-20261202)
bleiben geschlossen. Die regelmäßige Versorgung ist mit diesen belegten
Tageslücken noch nicht abgenommen. Die neue Quote erfüllt die
0-bis-einschließlich-1.800-s-Grenze bei Bewertung und Read; für genau diese
Quellenzeit wird sie um **21:29:57,776483 Uhr MEZ** erreicht. Daraus wird kein
später weiterhin aktueller Verbraucherpreis abgeleitet.
`CURRENT_UNIT_HISTORY_ASSUMED`, `SHARED_QUOTE_TIME`,
`original_bid_at=null`, `status_validity=NOT_ESTABLISHED` und die begrenzten
Kalenderqualitäten bleiben erhalten. `qualified_b04=false` und
`full_baseline_activated=false`. Original-BID-Zeit, instrumentbezogener
OPEN-Status samt Fortgeltung, historische Maßstabskontinuität,
Produktfristen, B06 und die volle B04-/B57-/B58-Abnahme bleiben getrennt.
Die neuen Episoden enthalten noch keinen konkreten Fehlergrund; frühere
NO_QUOTE-, Ask- oder Gzip-Ursachen werden ihnen nicht zugeschrieben.

**Genau nächste Ausführung beim bestehenden Owner:** Ein gebündelter
passiver P01-Ursachenread untersucht die jüngste konkrete Lücke
**03.12., 20:40:31–20:55:31 Uhr MEZ**. Er verwendet die bestehende private
Positionsbindung, den gespeicherten V2-Verbraucherstand, die vorhandene
produktbezogene `quote-history?days=1` und den lokal auf P01 gefilterten
Runtimezustand. Quellenfilter sind `GETTEX_DELAYED` und der exakt gebundene
private `identity_key`; die Listingbindung wird zusätzlich geprüft.
Market Data bleibt Quellen-/Refreshowner, Position Monitoring bleibt
Verbraucherowner, Product bleibt Bindungsowner. Kein neuer Warte-GET,
pauschaler Gesamtexport, Product-/Originalapply, Providerabruf oder Neustart
gehört zu dieser passiven Diagnose.

**Grenzen dieses Ursachenreads:** Die Quotehistory liefert höchstens
**50 produktweite Samples** im **rollierenden 24-Stunden-Fenster**; gespeichert
wird der erste Capture je Route und **5-Minuten-Bucket in UTC**. Die
anschließende exakte Quellenfilterung vergrößert diese begrenzte Abdeckung
nicht. Der Reader ist kein vollständiges GAP-/Abrufjournal und liefert nicht
automatisch sämtliche früheren gesperrten Bewertungsinputs. Der Runtimezustand
ist prozesslokal, kein dauerhaftes historisches Ereignisprotokoll; seine
3.600-s-Qualitätsgrenze ist nicht die V2-Grenze von 1.800 Sekunden.
Quellen-/Empfangs-/Capturezeiten, vorhandene Fehler-/Cacheinformationen und
die **tatsächlich erreichte Fensterabdeckung** werden ausgewiesen. Fehlen
passende Samples oder historische Gründe, bleibt genau diese Ursache
unbestimmt; präzise Kausalität ist durch den vorbereiteten Read nicht
garantiert. Kein unbelegter Adapterfix und kein neuer Release oder CI-Lauf.

**Privater Prüfbeleg:** Originaldatei mit 12.762 Bytes;
SHA256 `e63271bec471a8b176e0f2f72587567052270769770ac76333411fcc7814d78e`.
Auswertung des tatsächlich übergebenen Readbacks und Nutzerstatus; keine
eigene PC-Ausführung. Private Kennungen, Bidbetrag, Depotwerte und Originale
bleiben außerhalb des öffentlichen Repositorys.

<a id="p01-wiederanlauf-erfolg-20261202"></a>
## Fortschreibung — gespeicherte P01-V2-Preiserholung nach Neustart belegt, 02.12.2026

**Nachfolgender Stand:** Der hier vorgesehene Mehrstundenread ist
[am 03.12. ausgeführt und ausgewertet](#p01-mehrstunden-20261203). Die
Wiederanlauf-/Preiserholungsabnahme bleibt geschlossen; die später belegten
Tageslücken führen zum eng gebundenen Ursachenread im
[einzigen aktuellen Auftrag](#naechster-schnitt). Der folgende damalige
Beobachtungs- und Planungsstand bleibt als historischer Beleg erhalten.

**Tatsächlich gelesener Erfolg:** Der zweite private `READ_ONLY`-GET lief am
**02.12.2026, 22:04:21,435274 Uhr MEZ**. Die beiden Nutzerabfragen nennen
vor/nach denselben Backendstart **21:02:35,465893075 Uhr MEZ**, dasselbe
erwartete Image
`trading-workspace-backend:migration-64b56b64d16bf68064b49db6b343ca06b8bdc879`
und nun jeweils **healthy**. Ein neuer vollständiger Vier-Dienste-,
Readiness- oder Schemabeleg ist im übergebenen Auszug nicht enthalten.
Main und v1.5.58-Tag sind erneut unverändert auf diesem Releasecommit gelesen.
Keine neue Installation oder Anwendungscodeänderung ist erforderlich.

| Tatsächlicher Eingang / Ereignis am 02.12., MEZ | Nachweis |
|---|---|
| Quellenereignis | 21:35:20,181664 |
| Separater Empfang | 21:50:54,891256 |
| Bewertung | 21:52:08,699772 |
| Speicherung | 21:52:08,939684 |
| Ergebnis / Regel | BELOW_ENTRY / indicative-entry-review-v2 |
| Modus / Frische | DELAYED_SOURCE_BID / WITHIN_1800_SECONDS |
| Bid / Quellenalter bei Bewertung | positiver EUR-Bid / 1.008,518108 Sekunden |
| Sitzungen | 54 abgeschlossene Sitzungen; session_count_at exakt gleich source_quote_at |

Quellenereignis, Empfang, Bewertung und Speicherung liegen sämtlich nach
dem tatsächlichen Backendstart. Die Assessment-ID ist neu; private
Trade-/Positionsbindung, Listing-ID, Identity-Key, Provider, MIC, Quellenmodus
und Owner-Basis sind gegenüber dem frühen Read identisch. Die gespeicherte
Route bleibt `GETTEX_DELAYED / MUND / OFFICIAL_DELAYED_PRETRADE`.
`document_readiness=AVAILABLE` enthält keine Probleme und nennt den neuen
Versuch um **21:02:48,783693 Uhr MEZ**. Vollständige Product-/Terms-/KID-/
Einheitenrevisionen sind in diesem DTO nicht erneut enthalten; deren
bereits geschlossene historische Qualifikation wird nicht wiederholt
oder als neue Revisionsextraktion ausgegeben.

**Teilabnahme geschlossen:** Der neue gespeicherte, fachlich auswertbare
P01-V2-Verbraucher und die erfolgreiche Preiserholung nach dem heutigen
Backend-Neustart sind direkt belegt. Die bisherige Datenlücke schließt
um **21:06:53,756102 Uhr MEZ**, also **4 Minuten 18,290209 Sekunden** nach
Start, mit `INDICATIVE_PRICE_AVAILABLE`. Die spätere direkt geprüfte
Erfolgsbewertung liegt nochmals **45 Minuten 14,943670 Sekunden** danach.
Eine weitere unveränderte Sofortprobe ist für diese Teilabnahme nicht nötig.

**Fortgesetzter Betrieb, begrenzter Nachweisumfang:** Zwischen frühem und
späterem GET liegen **61 Minuten 34,282347 Sekunden**. Der Bewertungszähler
steigt **136 auf 140**, der Episodenzähler bleibt **14**. Beide Reads enthalten
sämtliche 14 Episoden mit identischem ID-Satz; genau die bisherige
DATA_UNAVAILABLE-Episode wurde geschlossen. Keine neue persistierte
Datenlücke ist hinzugekommen, im späteren Read ist keine aktiv.
Der Counter zählt gespeicherte Reviews der V1-/V2-Reviewfamilie. Die drei
anderen neuen Bewertungszeilen und ihre Inputs sind im GET nicht direkt
enthalten. Deshalb werden nicht vier einzeln vollständig qualifizierte
BELOW_ENTRY-Bewertungen, vollständige Providerfehlerfreiheit oder lückenloser
Mehrstundenbetrieb behauptet. Der verwendete passive GET löst selbst
keinen Refresh aus. Die konkrete Ursache früherer Gzip-Ereignisse wird
durch die neue Erholung ebenfalls nicht nachträglich bewiesen.

**Zeitliche Grenze der Frische:** Beim tatsächlichen GET betrug das rechnerische
Quellenalter noch **1.741,253610 Sekunden**. Die im Assessment gespeicherte
Frische bezieht sich auf dessen Bewertungszeitpunkt. Für genau diese Quote
war die 1.800-s-Grenze um **22:05:20,181664 Uhr MEZ** erreicht; sie wird nicht
als später weiterhin aktueller Verbraucherpreis ausgegeben.
`CURRENT_UNIT_HISTORY_ASSUMED`, `SHARED_QUOTE_TIME`,
`original_bid_at=null`, `status_validity=NOT_ESTABLISHED` und die begrenzten
Kalenderqualitäten bleiben erhalten. `qualified_b04=false` und
`full_baseline_activated=false`. Original-BID-Zeit, instrumentbezogener
OPEN-Status samt Fortgeltung, historische Maßstabskontinuität,
Produktfristen, B06 und die vollständige B04-/B57-/B58-Abnahme bleiben
getrennte Anforderungen.

**Genau ein verbleibender Betriebsauftrag:** Anwendung im nächsten
Handelsfenster mehrere Stunden regulär laufen lassen und am
**Donnerstag, 03.12.2026, gegen 12:00 Uhr MEZ**, bei Betrieb seit spätestens
9 Uhr, einmal denselben privaten passiven P01-GET mit Betriebsstatus und
Backend-Startbindung lesen. Neue Speicherung, verwendete Quote und
Empfangszeit, Zählerfortschritt sowie Episoden werden auf das tatsächliche
Beobachtungsfenster bezogen. Nacht-/Anlaufepisoden werden zeitlich getrennt:
Eine außerhalb des gewählten Vormittagsfensters eröffnete und geschlossene
Datenlücke belegt keine Störung innerhalb dieses späteren Fensters.
Das ist eine einmalige längere Betriebsqualifikation, keine täglich
notwendige technische Handarbeit. Ein neuer Collector, unveränderter
Product-/Mapping-/Originalexport oder sofortiger weiterer GET ist nicht
erforderlich. Die vorhandenen strengen Frische-/Sitzungs- und Quellenregeln
bleiben bestehen; auch dieser Read ist keine lückenlose Messung aller Abrufe.

<a id="p01-anlaufread-20261202"></a>
## Fortschreibung — enger P01-Read unmittelbar nach Neustart, 02.12.2026

**Nachfolgend abgeschlossen:** Der spätere
[22:04-Read](#p01-wiederanlauf-erfolg-20261202) belegt einen neuen gespeicherten
Erfolgsverbraucher nach demselben Start. Die folgenden Aussagen beschreiben
ausschließlich den frühen Anlaufread; dessen nächster Schritt ist ausgeführt.

**Tatsächlich übergebener neuer Beleg:** Der private `READ_ONLY`-GET lief
am **02.12.2026, 21:02:47,152927 Uhr MEZ**. Die beiden vom Nutzer
übermittelten Docker-Reads nennen identisch den Backendstart
**21:02:35,465893075 Uhr MEZ**, das Image
`trading-workspace-backend:migration-64b56b64d16bf68064b49db6b343ca06b8bdc879`
und Gesundheit **starting**. Der API-Read liegt damit nur
**11,687034 Sekunden nach dem Start**. Die private Trade-/Positionsbindung
stimmt mit der archivgebundenen P01-Referenz überein. Das Image entspricht
dem am 30.11. qualifizierten und installierten v1.5.58-Release; ein erneuter
Vier-Dienste-/Readiness- oder Schemaread ist in diesem neuen Beleg nicht enthalten.
Main und v1.5.58-Tag sind erneut unverändert auf `64b56b64…` gelesen.
Kein eigener interaktiver PC-Zugriff und kein Providerabruf durch den Reader.

**Neueste gespeicherte Bewertung ist historisch:** `evaluated_at`
**30.11.2026, 22:44:38,671909 Uhr MEZ**, `recorded_at`
**22:44:39,004210 Uhr MEZ**; Ergebnis `UNAVAILABLE` mit
`REVIEW_DELAYED_BID_TOO_OLD` und `REVIEW_QUOTE_REFRESH_FAILED`.
Die enthaltene positive EUR-Quote hat Quellenzeit
**21:59:46,358471 Uhr MEZ**, separaten Empfang **22:05:32,301290 Uhr MEZ**
und bei der damaligen Bewertung bereits **2.692,313438 s** Quellenalter.
Route und Regel bleiben `GETTEX_DELAYED / MUND / OFFICIAL_DELAYED_PRETRADE`
und `indicative-entry-review-v2`. `evaluation_mode` und
`source_freshness` sind null. `SHARED_QUOTE_TIME`,
`original_bid_at=null`, `CURRENT_UNIT_HISTORY_ASSUMED` und fehlende
Statusfortgeltung bleiben unverändert abgegrenzt.

Die gelesenen **53 Sitzungen** sind auf das damalige `evaluated_at`
gebunden, nicht auf die Quellenzeit; sie ersetzen keinen neuen erfolgreichen
Sitzungsbeleg am Quellenereignis. `document_readiness=AVAILABLE` verweist
auf den Versuch vom **30.11., 15:44:11 Uhr MEZ**. `SCOPE_ENABLED` und
`runner_enabled=true` belegen gelesene Konfiguration, keinen abgeschlossenen
neuen Zyklus. Alte Bewertung und alte Refreshgründe werden dem aktuellen
Neustart nicht als neuer Fehler zugeschrieben. Ebenso beweisen sie keinen
durchgehenden Runnerausfall seit dem 30.11.: Der vorhandene Persistenzpfad
[dedupliziert gleiche Inputfingerprints](../../backend/app/features/position_monitoring/service/indicative_entry.py).

**Zusätzlicher datierter Fortschritt:** Der GET nennt 136 Bewertungen als
Zähler und alle 14 Episoden. Gegenüber dem früheren 14:19-Read sind acht
weitere Schließungen von Datenlücken am **30.11.** sichtbar, um
**15:44, 16:14, 16:59, 17:59, 19:14, 19:59, 20:44 und 21:44 Uhr MEZ**,
jeweils `INDICATIVE_PRICE_AVAILABLE`. Dies sind gespeicherte historische
Wiederverfügbarkeitssignale. Sie sind keine acht zusätzlich direkt gelesenen
BELOW_ENTRY-Inputs; auch NOT_REACHED kann eine Datenlücke schließen.
Die bestehende ENTRY_LOSS-Episode bleibt bei Datenlücken erhalten.
Eine Zuordnung dieser Ereignisse zum v1.5.58-Update wird aus dem neuen
GET allein nicht abgeleitet. Die drei bereits vollständig gelesenen
P01-BELOW_ENTRY-Bewertungen behalten ihre eigene abgeschlossene Teilabnahme.

**Genau nächste Ausführung:** PC und Anwendung regulär weiterlaufen lassen
und **heute, 02.12.2026, gegen 21:35 Uhr MEZ**, nach mindestens 30 Minuten
Betrieb denselben einzelnen passiven P01-GET erneut lesen. Hinzu kommen
nur der vorhandene Betriebsstatus sowie Image/Backendstart/Gesundheit
vor/nach dem GET. Der aktuelle
[gettex-Zeitrahmen](https://www.gettex.de/ueber-gettex/faqs/) nennt für
Zertifikate Handel bis 22 Uhr; 21:35 Uhr ist ein gewähltes Beobachtungsfenster,
keine instrumentbezogene OPEN- oder Quotegarantie. Die Wiederholung prüft
eine neue Betriebsphase, keinen unveränderten historischen Product-/Mappingexport.
Kein Neustart, Import, Mappingapply, Cache-Reset oder erzwungener Refresh
gehört dazu. Ein neuer Code- oder Installationsschritt ist aus diesem
unmittelbaren Anlaufread nicht begründet.

Die Abnahme verlangt weiterhin einen neuen gespeicherten V2-Verbraucher
nach dem tatsächlichen Backendstart und für neue Preiserholung zusätzlich
eine Empfangszeit danach, positiven EUR-Bid, Quellenalter 0 bis einschließlich
1.800 Sekunden bei Bewertung und mindestens 20 abgeschlossene Sitzungen am
Quellenereignis. Ein alter gespeicherter Entscheid allein beweist weder
einen aktuellen erfolgreichen noch einen fehlgeschlagenen Zyklus.
Regelmäßige frische Versorgung, B04/B57/B58, Original-BID-Zeit,
instrumentbezogener OPEN-Status und Fortgeltung, historische
Maßstabskontinuität, Produktfristen und B06 bleiben gesonderte Anforderungen.

<a id="p01-pc-installation-20261130"></a>
## Fortschreibung — v1.5.58 auf dem PC installiert, Verbraucherwirkung noch offen, 30.11.2026

**Nachfolgender Stand:** Der angekündigte enge GET wurde am
[02.12. unmittelbar nach einem neuen Backendstart](#p01-anlaufread-20261202)
übergeben. Die folgenden Terminangaben beschreiben die damalige Planung;
aktuell folgt der Read nach regulärer Anlaufzeit am 02.12.

**Tatsächlich übermittelter Installationsnachweis:** Der Nutzerstatus bestätigt
**1.5.58 / 64b56b64d16bf68064b49db6b343ca06b8bdc879**, Backend, Frontend,
Datenbank und Issuer-Renderer jeweils **healthy** sowie **Bereitschaft ready**.
Die drei Anwendungsimages tragen denselben Migration-Commit wie der
[qualifizierte Release-Tag](#p01-auslieferung-20261130). Der Softwareupdateauftrag
ist damit abgeschlossen. Der neue Beleg ist eine vom Nutzer übermittelte
PC-Ausgabe; ein eigener interaktiver PC-Zugriff besteht weiterhin nicht.

Der Auszug nennt nur relative Containerlaufzeiten. Ein absoluter
Backend-Neustartzeitpunkt wird daraus nicht berechnet. Schema `20261124_0061`
ist im früheren 14:19-Read belegt und für den unverändert migrationsfreien
Versionsschnitt erwartet; der neue Statusauszug enthält keinen erneuten
Alembic-/Schemaread. Ebenso fehlen darin ein neuer Monitoringentscheid,
eine neue Quote und konkrete neue Fehlerdetails. `healthy` und `ready`
werden nicht zu fachlicher Verbraucherabnahme umgedeutet.

**Beobachtungsfenster eng geprüft:** Beim Anschluss dieser Installation ist
es am 30.11. nach 23 Uhr MEZ. Die aktuelle
[gettex-FAQ](https://www.gettex.de/ueber-gettex/faqs/) nennt für Zertifikate
8–22 Uhr; die verlängerte Zeit bis 23 Uhr betrifft andere Instrumentgruppen.
Das bereits qualifizierte
[Ausführungsoriginal, § 1 Absatz 3](https://www.gettex.de/fileadmin/user_upload/www.gettex.de/Downloads/Regelwerk/250117_Ausfuehrungsbestimmungen.pdf)
nennt für Aktien-Derivate grundsätzlich 9 Uhr, mit einer optionalen früheren
Quotierung einzelner Gattungen ab 8 Uhr. Daraus wird keine individuelle
P01-Öffnung oder ein instrumentbezogener OPEN-Status abgeleitet. Im
[offiziellen Handelskalender](https://www.gettex.de/handel/handelskalender/)
ist der 1.12.2026 nicht als handelsfrei aufgeführt. Eine zu alte Quote am
späten Abend allein wäre deshalb kein neuer Nachweis eines Versorgungsfehlers;
konkrete Gzip-/Ask-/HTTP-Fehler bleiben gesondert auswertbar.

**Genau nächste Ausführung:** Einen privaten, passiven P01-Verbraucherread
am **Dienstag, 1.12.2026, gegen 10:00 Uhr MEZ** ausführen; PC und Anwendung
sollen am Vormittag mindestens 30 Minuten regulär laufen, mit Start spätestens
9 Uhr als Reserve. Der Zeitpunkt ist ein Beobachtungsfenster, keine Zusage
einer frischen Quote. Der vorhandene, am installierten Commit geprüfte
[GET-Endpunkt](../../backend/app/features/position_monitoring/api/indicative_entry.py)
liest ausschließlich die bereits archivgebundene P01-Trade-/Positionskombination.
Die konkreten Kennungen bleiben privat; die aktuelle Zuordnung wird vom
Reader geprüft. Ein privater Terminalblock erfasst zusätzlich nur Image,
Backend-Startzeit und Gesundheit vor/nach diesem einen lokalen GET.
Kein Providerabruf oder Refresh-Wakeup wird dadurch ausgelöst. Das Ergebnis
wird in einer neuen privaten Datei gespeichert. Der alte Anwendungshandoff
wird nicht erneut ausgeführt; ein unveränderter Product-/Mapping-/Historien-
oder Gesamtexport ist nicht erforderlich.

**Abnahme dieses nächsten Reads:** `read_at` ist nur die Lesezeit. Benötigt
wird eine neue gespeicherte Assessment-ID mit `evaluated_at` und
`recorded_at` nach dem tatsächlichen Backendstart, Regelversion
`indicative-entry-review-v2` und passender P01-/GETTEX_DELAYED-/MUND-Bindung.
Für erfolgreiche neue Preiserholung muss auch die Quote nach dem Neustart
empfangen worden sein. Ihre Quellenzeit darf wegen des verzögerten Feeds
vor dem Neustart liegen; maßgeblich bleiben positiver EUR-Bid,
`0 <= evaluated_at - source_quote_at <= 1800 s`, separate Empfangszeit und
mindestens 20 abgeschlossene Basiswertsitzungen am Quellenereignis.
Die früher gelesenen 52 Sitzungen werden nicht pauschal auf den neuen
Quellenzeitpunkt übertragen. Ein einzelner neuer Verbraucherbeleg zeigt
diese Bewertung und gegebenenfalls Preiserholung; er ersetzt keinen
Nachweis mehrstündiger stabiler Versorgung. Die bereits geschlossenen
historischen Product-/KID-/Einheitenbelege bleiben erhalten. B04/B57/B58,
Original-BID-Zeit, OPEN-Fortgeltung, historische Maßstabskontinuität,
Produktfristen und B06 behalten ihren getrennten Umfang.

<a id="p01-auslieferung-20261130"></a>
## Fortschreibung — gettex-Fehlerpfadkorrektur als v1.5.58 veröffentlicht, 30.11.2026

**Nachfolgend abgeschlossen:** Das hier übergebene PC-Update ist durch den
[späteren Nutzerstatus](#p01-pc-installation-20261130) bestätigt. Die folgenden
Lieferangaben beschreiben den damaligen Stand; aktuell folgt der Verbraucherread.

**Eigene vollständige PR-Qualifikation abgeschlossen:**
[PR #383](https://github.com/burckhju/trading-workspace/pull/383) wurde nach
allen vier erfolgreichen Prüfungen am **30.11.2026, 15:24:36 Uhr MEZ**
autorisiert gemergt. Geprüfter Head
`4858b14c0c793c2229ff95b09a53a032ea344fac`, Base
`1f90b3515b8ffe028e2c71a074095a11e877655c`, tatsächlich ausgecheckter
Testmerge `4ff3ec7500b3f341fab74c68811385088a890bd1`. Alle Ergebnisse stammen
aus dem ersten Versuch und sind an diesen unveränderten Head gebunden.

| PR-Prüfung | Tatsächliches Ergebnis |
|---|---|
| [Backend](https://github.com/burckhju/trading-workspace/actions/runs/46430492293) | 6.611 Tests bestanden, 90,20 % Coverage, eine bekannte Starlette-/AnyIO-DeprecationWarning; Ruff, Black, mypy und beide Nebenjobs erfolgreich. Workflow-Abschluss 15:19:08 Uhr MEZ. |
| [Frontend](https://github.com/burckhju/trading-workspace/actions/runs/46430492269) | 2.860 Tests in 212 Dateien, TypeScript, ESLint, Prettier und Build erfolgreich. |
| [End-to-End](https://github.com/burckhju/trading-workspace/actions/runs/46430492333) | Alle vier Jobs erfolgreich: Smoke 208 bestanden / fünf vorgesehene Skips; die entsprechenden fünf Journeys in separaten Owner-Jobs tatsächlich bestanden. |
| [Versionsprüfung](https://github.com/burckhju/trading-workspace/actions/runs/46430492340) | Erfolgreiche Versions-/Publikationsguards. |

Die drei erweiterten Testdateien enthalten 107 tatsächlich bestandene Fälle,
einschließlich aller elf neu parametrisierten Fehler-/Retentions-/Erholungsfälle.
Die vier ursprünglichen PostgreSQL-Kernfälle für Listing-Einheitenrevisionen
wurden ebenfalls ausgeführt und bestanden. Die separaten vorgeschalteten
90 Installations-/Update-Recovery- und 88 Original-/Datumsprüfungen werden
nicht zur vollständigen Testanzahl addiert.

**Main-Integration direkt geprüft:** Mergecommit
`64b56b64d16bf68064b49db6b343ca06b8bdc879` ist der tatsächliche Main-Head;
Tree `de1d5dd6252c609dead07c22b3f8f4e697ebf65f` ist identisch zum geprüften
PR-Head. Die drei natürlichen Main-Pushprüfungen sind direkt an diesen
Commit gebunden; die Checkout-Logs des Backend-Qualityjobs, des Frontends
und aller vier E2E-Jobs bestätigen denselben Main-Commit. Kein zusätzlicher
Dispatch oder Rerun.

| Main-Prüfung | Tatsächliches Ergebnis |
|---|---|
| [Backend](https://github.com/burckhju/trading-workspace/actions/runs/46438630889) | 6.611 Tests bestanden, 90,20 % Coverage, eine bekannte Starlette-/AnyIO-DeprecationWarning; Ruff, Black, mypy und beide Nebenjobs erfolgreich. Testabschluss 16:13:37 Uhr MEZ, Workflow-Abschluss 16:13:46 Uhr MEZ. Vier Listing-Einheiten-PostgreSQL-Kernfälle erneut tatsächlich bestanden. |
| [Frontend](https://github.com/burckhju/trading-workspace/actions/runs/46438630844) | 2.860 Tests in 212 Dateien, TypeScript, ESLint, Prettier und Build erfolgreich; Workflow-Abschluss 15:27:42 Uhr MEZ. |
| [End-to-End](https://github.com/burckhju/trading-workspace/actions/runs/46438630836) | Alle vier Jobs erfolgreich: Smoke 208 bestanden / fünf vorgesehene Skips; Realized Gross / Closed Trades 1+1, Journal / Evidence 2 und Candidate Governance 1 separat bestanden. Workflow-Abschluss 15:30:23 Uhr MEZ. |

**Automatische Veröffentlichung tatsächlich belegt:** Der bestehende
[Publisherlauf 46447880422](https://github.com/burckhju/trading-workspace/actions/runs/46447880422)
ist erfolgreich abgeschlossen. Sein Tagjob protokolliert die Veröffentlichung
am **30.11.2026, 16:14:07,732639 Uhr MEZ**. Der anschließende direkte Ref-Read
um **16:14:32 Uhr MEZ** bestätigt
[`v1.5.58`](https://github.com/burckhju/trading-workspace/tree/v1.5.58) als
Commitref auf **64b56b64d16bf68064b49db6b343ca06b8bdc879**; die Versionsdatei
an genau diesem Commit liefert `1.5.58`. Der vorherige Tag wurde nicht
verschoben, kein manueller Tag oder zusätzlicher Workflowdispatch verwendet.
Die vorherigen Publisherläufe nach Frontend/E2E hatten noch auf das Backend
gewartet und sind keine vorgezogene Veröffentlichung.

**Genau nächste Ausführung am PC:** Als bisheriger Installationsbenutzer den
vorhandenen, gegenüber v1.5.57 unveränderten Launcher verwenden:

```bash
~/.local/bin/trading-workspace status
~/.local/bin/trading-workspace update v1.5.58 64b56b64d16bf68064b49db6b343ca06b8bdc879
~/.local/bin/trading-workspace status
```

Ohne sudo, aus einem beliebigen Arbeitsverzeichnis. Launcher, Migrationshelfer
und dessen gebundene Validierung sind gegenüber dem belegten PC-Release
bytegleich; keine neue Launcherinstallation ist erforderlich. Der bestehende
Updatevertrag erhält Programmordner, privaten Zustand und Sicherungen.
Erwartet bleibt Schema `20261124_0061`. Der Statusauszug nach dem Update
muss die tatsächliche Version/Commitbindung, vier gesunde Dienste und
Bereitschaft belegen. Erst danach wird die reale Verbraucherwirkung des
regulären Betriebs geprüft; kein historischer Product-/Mappingread oder
Originalimport wird wiederholt. Ein eigener PC-Zugang ist weiterhin nicht
vorhanden.

**Abnahmegrenze:** Die Softwarekorrektur und die drei bereits gespeicherten
P01-V2-Erfolgsbewertungen sind eigene, belegte Fortschritte. Eine Installation
von v1.5.58 auf dem PC und anschließende regelmäßige frische Verbraucherpreise
sind noch nicht belegt. Der jüngste tatsächliche PC-Read bleibt der
[14:19-Beleg](#p01-erfolgs-fehlerread-20261130) auf v1.5.57 mit später
unterbrochener Versorgung. Es wird keine konkrete Unterursache seiner
Gzip-Ereignisse erfunden. B04/B57/B58, Original-BID-Zeit, gültiger OPEN-Status,
historische Maßstabskontinuität, Produktfristen und B06 bleiben getrennt.

<a id="p01-erfolgs-fehlerread-20261130"></a>
## Fortschreibung — drei P01-V2-Erfolge direkt belegt, Fehlerpfadkorrektur vorbereitet, 30.11.2026

**Tatsächlich ausgeführter enger Read:** Der neue private Ergebnisbeleg lief
am **30.11.2026, 14:19:12,696927–14:19:15,123872 Uhr MEZ** erfolgreich durch.
DB-Snapshot **14:19:14,568497 Uhr MEZ**, `REPEATABLE READ READ ONLY`,
`autoflush=false`, kein Providerabruf. Der einzelne lokale Runtime-GET ist
zeitlich getrennt. Vor/nach identisch bestätigt sind **v1.5.57 auf
1f90b3515b8ffe028e2c71a074095a11e877655c**, Schema `20261124_0061` und vier
gesunde Dienste. Private IDs, Depotwerte und Originaldokumente bleiben privat.

**Historischer Verbraucher-/Eingangsnachweis geschlossen:** Alle drei zuvor
nur über Episoden referenzierten Bewertungen sind direkt als gespeicherte
V2-`BELOW_ENTRY` gelesen, mit `DELAYED_SOURCE_BID` und
`WITHIN_1800_SECONDS`:

| Bewertung am 30.11., MEZ | Gespeichert, MEZ | Quellenzeit, MEZ | Quellenalter bei Bewertung |
|---|---|---|---:|
| 08:30:55,505323 | 08:30:55,822929 | 08:10:21,562805 | 1.233,942518 s |
| 09:15:59,848697 | 09:16:00,139119 | 08:59:54,802787 | 965,045910 s |
| 10:16:06,417445 | 10:16:06,656587 | 09:56:49,314660 | 1.157,102785 s |

Jede Bewertung enthält einen positiven EUR-Bid, eine separate Empfangszeit
und **52 abgeschlossene Basiswertsitzungen mit AVAILABLE und erreichtem
Schwellenwert exakt zum jeweiligen Quellenereignis**. Product liefert
`AVAILABLE`, `CURRENCY_PER_WARRANT` und `LISTING_ORIGINAL`; Produkt-, Terms-,
Basiswert-, EUR- und MUND-Listingbindung stimmen überein. Alle drei verwenden
die ergänzende Einheitenrevision 1. Die importgebundene KID-Revision und die
inzwischen aktuelle KID-Revision sind separat nachvollziehbar; der neue
KID-Stand vom 28.11. wird nicht mit der Einheitenrevision gleichgesetzt.
Die Einheit wird dem KID-Original nicht zugeschrieben. Historische
Maßstabsevidenz bleibt `MISSING`, Qualität `CURRENT_UNIT_HISTORY_ASSUMED`.
Aktuell ist genau eine Route `SELECTED / UNIQUE_VERIFIED_ROUTE`, Mappingversion 1,
mit aktivem Produkt, Listing und Handelsplatz vorhanden; dieselbe Auswahl und
Identity sind in den historischen Bewertungseingängen gespeichert.

**Mehrere spätere Fehlerbefunde, keine pauschale Tagesursache:** Das begrenzte
Journal enthält vollständig 63 GAP-Einträge. Davon betreffen **56 ausschließlich
ORIGINAL_MARKET_STATUS_NOT_DELIVERED**; sie sind keine 56 Preisabrufausfälle.
Die übrigen sieben Einträge sind:

- `GETTEX_GZIP_INVALID` um **10:03:06,549181** und **14:16:26,438696 Uhr MEZ**;
- `GETTEX_ROW_ASK_NOT_POSITIVE` um **13:37:51,092587**, **13:43:06,996360** und
  **13:43:08,456796 Uhr MEZ**;
- lokale `GETTEX_DELAYED_REQUEST_THROTTLED` um **14:17:15,314135** und
  **14:17:22,876204 Uhr MEZ**.

Die 48 gespeicherten Samples enthalten 36 NO_QUOTE, neun zweiseitige Quotes
innerhalb ihrer eigenen Altersgrenze, zwei Ask- und einen Gzip-Fehler.
Samples bleiben erste Ergebnisse je Fünf-Minuten-Slot, keine Abrufzählung.
Die vielen fehlenden P01-Quotes werden nicht durch die zwei Gzip-Fehler erklärt.

**Aktueller Verbraucher weiterhin gesperrt:** Neueste Bewertung
**13:58:59,966602 Uhr MEZ**, gespeichert **13:59:00,189826 Uhr MEZ**,
`UNAVAILABLE` mit Quotealter und Refreshfehler. Die erhaltene Quote hat
weiter Quellenzeit **10:06:34,382390**, Empfang **10:21:05,225155 Uhr MEZ**;
Quellenalter bei Bewertung **13.945,584212 s**. Runtime um 14:16:26 meldet
`retained=true`, `quote_usable=false`, `qualified_success=false`.
Der übergreifende Jobstatus AVAILABLE bedeutet hier keine neue frische Quote.
Der Backendstart um **13:39:14,214785561 Uhr MEZ** liegt zwischen Ask-Fehlern;
neue Refreshjobs und eine neue Bewertung nach Start belegen technischen
Wiederanlauf, noch keine erfolgreiche frische Versorgung nach diesem Neustart.

**Konkrete verbleibende Verarbeitungslücken umgesetzt:** Bei der gezielten
synthetischen Nachstellung wurden zwei unabhängige Fehler im vorhandenen
gettex-Pfad reproduziert. `zlib.error` umging bisher die typisierte
Parserübersetzung und dadurch die gemeinsame Dateiabruffrist. Eine vollständig
empfangene HTTP-200-Antwort mit null Bytes wurde als erfolgreicher leerer Batch
gecacht. Der enge Fix übersetzt nun auch `zlib.error` in den bestehenden
`GETTEX_GZIP_INVALID`-Pfad und weist einen Null-Byte-Body vor dem Scan ab.
Eine tatsächlich komprimierte gültige Leerdatei bleibt unterscheidbar.
Elf zusätzliche parametrisierte Fälle in bestehenden Tests prüfen Fehler,
Cache-/Quotenretention, Backoff und Erholung. Black, Ruff, Syntax, sieben
isolierte Offline-Ausführungsproben und unabhängiger Code-/Testreview sind
abgeschlossen; tatsächliche Pytest- und Releasequalifikation erfolgen über
die reguläre neue CI. Keine frühere CI wird auf den neuen Head übertragen.

Diese beiden Codegrenzen sind nachgewiesen, **nicht ihre Verursachung der
konkreten PC-Ereignisse**. Dateinamen, ursprüngliche Header und Rohbytes der
damaligen Fehlversuche fehlen im gespeicherten Journal. Eine pauschale Änderung
der HTTP-Dekodierung oder Lockerung der Ask-Validierung ist nicht begründet.
Preiseinheit, Bid-/Ask-Regeln, 1.800-s-Grenze, gemeinsame Dateiscans, Cache,
Downloadlimits, 404-Fallback und Scheduler bleiben erhalten.

**Genau nächster Schritt:** Den begrenzten
[Versionsschnitt v1.5.58](../releases/V1.5.58-GETTEX-ARCHIVE-RECOVERY.md) mit
eigener grüner PR-/Main-CI über den vorhandenen Publisher und PC-Updateweg
liefern; die bestehende Nutzerfreigabe zum Merge bei grünen Prüfungen gilt.
Danach folgt die tatsächliche Verbraucherwirkung im regulären Betrieb.
Historischer Product-/Mapping-/Revisionsread und die ursprüngliche
P01-Einzelbewertung sind abgenommen; keine Wiederholung dieses Exports.
Regelmäßige ausreichend frische Versorgung, erfolgreiche Preiserholung nach
Neustart und konkrete Originalursachen verbleibender Dateiprobleme bleiben
offen. B04/B57/B58, eigene Original-BID-Zeit, OPEN-Fortgeltung, historische
Maßstabskontinuität, Produktfristen und B06 behalten ihren getrennten Umfang.

<a id="p01-verbraucher-20261130"></a>
## Fortschreibung — P01 erstmals V2-auswertbar, spätere Versorgung unterbrochen, 30.11.2026

**Tatsächliche neue Quelle:** Der Nutzer hat den vorbereiteten einzelnen
`indicative-entry`-GET ausgeführt und dessen privaten JSON-Auszug übergeben.
`read_at` ist **30.11.2026, 13:50:47,297141 Uhr MEZ**; `read_status=READ_ONLY`,
`definition_version=indicative-entry-review-v2`, `SCOPE_ENABLED` und
`runner_enabled=true`. Der Auszug enthält 110 gespeicherte P01-Bewertungen
als Zähler, sechs Episoden und die jüngste Bewertung. Er ist weder eine
neue Gesamtinventur noch ein Installations-/Schema-/Containerread. Private
Kennungen, konkrete Depotwerte und Originaldaten bleiben außerhalb des Repositorys.

**Erstmals gespeicherte Auswertbarkeit belegt:** Um
**08:30:55,505323 Uhr MEZ** ist eine `ENTRY_LOSS`-Episode mit Regelversion V2
eröffnet worden. Ihre gespeicherte Eröffnungsbewertung ist zugleich die
schließende Bewertung der ersten `DATA_UNAVAILABLE`-Episode. Nach
[`_desired` und `_persist`](../../backend/app/features/position_monitoring/service/indicative_entry.py)
wird `ENTRY_LOSS` ausschließlich für `BELOW_ENTRY` eröffnet; Bewertung und
Episodenänderung werden gemeinsam gespeichert. Der
[Entscheidungskern](../../backend/app/features/position_monitoring/domain/indicative_entry.py)
verlangt dazu verwendbare Preiseingänge und mindestens 20 abgeschlossene
Sitzungen. Damit ist die frühere tatsächlich gespeicherte, fachlich auswertbare
V2-Bewertung belegt. Die spätere Datenlücke hebt diesen datierten Erfolg nicht auf.
Die genauen Quellen-/Einheiten-/Sitzungseingänge dieser Bewertung stehen jedoch
nicht im Episoden-DTO und sind noch aus derselben gespeicherten Zeile zu lesen.

Weitere Datenlücken schließen um **09:15:59,848697** und
**10:16:06,417445 Uhr MEZ** mit `INDICATIVE_PRICE_AVAILABLE`.
Das belegt Wiederverfügbarkeit, allein aber nicht bei jeder Schließung einen
Preisvergleich: `DATA_UNAVAILABLE` schließt auch bei `NOT_REACHED`.
Die aktuelle Datenlücke öffnet um **10:46:09,276631 Uhr MEZ**. Eine aktive
Verlustepisode wird bei Datenlücken erhalten und ist deshalb kein Beleg für
einen neuen aktuellen Verlustentscheid mit frischer Quote.

**Jüngste Bewertung bleibt gesperrt:** Bewertet um
**13:37:51,105096 Uhr MEZ**, gespeichert um **13:37:51,439966 Uhr MEZ**,
`UNAVAILABLE` mit `REVIEW_DELAYED_BID_TOO_OLD`,
`REVIEW_PRICE_SUPPLY_INTERRUPTED` und `REVIEW_QUOTE_REFRESH_FAILED`.
Ein positiver EUR-Bid ist nun tatsächlich im gespeicherten Consumer vorhanden,
gebunden an die bekannte `GETTEX_DELAYED`-/`MUND`-Route im Modus
`OFFICIAL_DELAYED_PRETRADE`. Der Quellenzeitpunkt ist
**10:06:34,382390 Uhr MEZ**, der getrennte Empfangszeitpunkt
**10:21:05,225155 Uhr MEZ**. Beim Empfang war die Quote **870,842765 s** alt;
bei der jüngsten Bewertung **12.676,722706 s**. Die unveränderte 1.800-s-Grenze
ist eindeutig überschritten. `evaluation_mode` und `source_freshness` sind null.

`CURRENT_UNIT_HISTORY_ASSUMED` und die getrennte Originalzeitgrenze bleiben
erhalten. Die angezeigten **52 Sitzungen** sind in dieser gesperrten Bewertung
ausdrücklich auf `session_count_at=evaluated_at` gebunden, nicht auf die
Quellenzeit. Weder dieser Zähler noch der jüngste Bid dürfen der früheren
Erfolgsbewertung zugeschrieben werden. Dokumentbereitschaft `AVAILABLE`
ersetzt keinen gespeicherten Revisionsverwendungsnachweis.

**Genau nächster Schritt:** Ein privater, gebündelter passiver P01-Ownerread
liest die drei durch Episoden referenzierten Bewertungen, die übergebene
jüngste Bewertung und den aktuellen letzten Bewertungsstand mit ihren
gespeicherten Inputs. Hinzu kommen ausschließlich derselben Route zugeordnete
gespeicherte Abruf-/GAP-Gründe und begrenzte Samples des neuen 30.11.-Fensters.
`REVIEW_QUOTE_REFRESH_FAILED` nennt noch keinen konkreten HTTP-, Timeout-,
Dateigrößen- oder Cachegrund; eine fortgeschriebene frühere Fehlerlage ist möglich.
Das Market-Data-Statusjournal und vorhandene Bewertungsmodelle erlauben die
Prüfung der gespeicherten Details ohne neuen Providerabruf. Nicht gespeicherte
Fehlerdetails bleiben ausdrücklich als Lücke benannt. Der alte quoteleere Befund vom
27.11. wird nicht unverändert wiederholt. Eine 16-Uhr-Wartezeit ist für diesen
historischen Speicher-/Fehlerread nicht erforderlich.

Der private Lesehelfer ist außerhalb des verwalteten Checkouts bereitgestellt;
er verwendet die vorhandenen installierten Owner-/Persistenzpfade in einer
begrenzt laufenden `REPEATABLE READ READ ONLY`-Transaktion mit abschließendem
Rollback. Offline sind Referenzbindung, Abweisung fremder Routen, sichere
Fehlerdarstellung, private Ausgabe ohne Überschreiben und die Abweisung
falscher Transaktionseigenschaften vor dem ersten Ownerread geprüft.
Der unabhängige Quellcode-/Kompatibilitätsreview ist abgeschlossen;
ein tatsächlicher PC-/PostgreSQL-Lauf dieses Helfers steht noch aus.
Runtime-Einträge ohne Identity sind ausdrücklich nur listinggebunden;
der gesamte P01-Exchange-Jobstatus wird nicht als gettex-Erfolg ausgegeben.
Keine neue Installation, kein Originalimport, Mappingapply,
Refresh-Wakeup, Cache-Reset oder kürzerer Scheduler-Takt gehört dazu.
Regelmäßige ausreichend frische Versorgung und Wiederanlauf sind noch nicht
abgenommen. B04/B57/B58, Original-BID-Zeit und OPEN-Fortgeltung,
historische Maßstabskontinuität, Produktfristen und B06 bleiben getrennt.

<a id="p01-verbraucherabruf-vorbereitet-20261128"></a>
## Fortschreibung — nächster P01-Verbraucherabruf konkret vorbereitet, 28.11.2026

**Ausführungsvorbereitung abgeschlossen:** Main `b8616b…` und Arbeitsbranch
`cb60965…` sind erneut unverändert gelesen; kein neuer PC-/Verbraucherbeleg
liegt vor. Der vorhandene
[GET-Reader](../../backend/app/features/position_monitoring/api/indicative_entry.py)
ist auf dem belegten v1.5.55-Stand verfügbar. Er benötigt ausschließlich die
bereits privat gebundenen Trade-/Positionskennungen. Seine
[Implementierung](../../backend/app/features/position_monitoring/service/indicative_entry_read.py)
liest in `REPEATABLE READ READ ONLY`, mit 10-s-Statementgrenze und abschließendem
Rollback; kein Providerabruf, Refresh-Wakeup, Import oder Bewertungscommand.
Ein zusätzlicher Produktionsendpunkt oder Diagnosecollector ist nicht nötig.
Der frühere private Anwendungshelfer besitzt keinen lesenden CLI-Modus und
wird nicht erneut gestartet.

Ein privater Einmalabruf ist mit `curl`, deaktivierter Proxyweitergabe für
localhost, 30-s-Gesamtgrenze, ohne Redirects/Retry und privater `mktemp`-Datei
vorbereitet. Die IDs bleiben außerhalb des Repositorys. Für den bestehenden
Beobachtungszeitpunkt **30.11.2026, 16:00 Uhr MEZ / Europe/Berlin**, ist eine
**einmalige Chat-Erinnerung tatsächlich eingerichtet**. Sie fordert diesen
lokalen Abruf an; sie greift nicht auf den PC zu und ändert dessen Scheduler
nicht. Der PC soll davor mindestens 30 Minuten regulär laufen. Ein eigener
PC-Zugang ist weiterhin nicht vorhanden; die Abnahme ist erst mit dem
tatsächlichen privaten Ergebnis möglich.

**Präzisierte Abnahme:** `read_at` ist nur die Lesezeit. Verlangt wird ein neuer
gespeicherter Entscheid mit Assessment-ID, `evaluated_at` und `recorded_at`
im neuen Beobachtungsfenster, der tatsächlichen Assessment-Regelversion V2,
passender P01-/gettex-/MUND-Bindung und auswertbarem Ergebnis. Das Quellenalter
wird als **`evaluated_at - source_quote_at`**, einschließlich beider Grenzen
0 und 1.800 s, geprüft. Empfangszeit bleibt separat; mindestens 20 abgeschlossene
Sitzungen müssen zur Quellenzeit passen. Die gespeicherte Route im DTO ist
keine erneute heutige Mappingvalidierung.

Der GET enthält Einheitenqualität, aber nicht die vollständigen getrennten
KID-/Einheitenrevisionsdaten. Falls der neue Entscheid positiv auswertbar ist
und der genaue verwendete Revisionsbeleg noch benötigt wird, liefert der
vorhandene passive Ownerread
[`latest_indicative_assessment`](../../backend/app/features/position_monitoring/service/indicative_entry.py)
die gespeicherten `product_scale.current_unit_evidence`-Daten dieser Bewertung.
Ein aktueller Product-Read ersetzt diesen Verwendungsnachweis nicht. Dies ist
ein bedarfsabhängiger enger Read derselben Abnahme, kein neuer Gesamtexport.

**Keine neue Abdeckung behauptet:** Der letzte tatsächlich gelesene P01-Entscheid
bleibt UNAVAILABLE. Regelmäßige erfolgreiche Versorgung, Wiederanlauf, B04/B57/B58,
Originalstatus/-zeit, Historienkontinuität, Produktfristen und B06 bleiben getrennt.
Genau nächste Nutzer-/PC-Handlung ist der [einzelne passive Abruf](#naechster-schnitt)
im vorgesehenen Quotenfenster.

<a id="emittenten-abrufproben-20261128"></a>
## Fortschreibung — konkrete Abrufwege für neun Emittenten, 28.11.2026

**Beauftragte Erweiterung der Quellenanalyse:** Die neun Emittentengruppen
aus dem Nutzerfoto sind mit den vorhandenen Quellen-/Codebefunden abgeglichen.
Der [ergänzende Prüfbericht](../reviews/ISSUER_AUTOMATED_SUPPLY_PROBES_2026-11-28.md)
enthält acht neue öffentliche Standard-Optionsscheinproben und übernimmt für
BNP/P01 die bereits abgeschlossenen tatsächlichen Belege. Es gibt keine neue
private Depotinventur, wiederholte gettex-Großdateiprüfung oder PC-Ausführung.
Main `b8616b…` und die gemergte Beschreibung von PR #370 wurden gelesen;
die relevanten Product-/Quellen-/V2-Pfade sind im Main-Delta unverändert.

**Tatsächlicher Fortschritt:** Öffentlicher HSBC-Einzelproduktexport über
Suche → Produkt → CSV erfolgreich, 982 Byte mit Geld/Brief und Datum/Uhrzeit.
HSBC-KID/Terms und Morgan-Stanley-KID sind vollständig geladen und
hashgebunden; die KIDs enthalten ausdrücklich Stücknotiz. DZ/UBS zeigen
konkrete CSV-/Excel-Controls, Vontobel einen deutschen Produkt-CSV-Link.
Der Vontobel-Dateiabruf und UniCredit-Dokumentabrufe lieferten hier HTTP403;
andere weiterführende Portalaktionen und der neue Stuttgart-Browserzugriff
enden an ausdrücklichen Bedingungen. Diese Beobachtungen sind keine
pauschalen Anbieterverbote und ändern vorhandene gesonderte Berechtigungen nicht.

**Konkrete Restarbeit bei bestehenden Zuständigkeiten:** Market Data verwendet
den gemeinsamen gettex-Pfad für BNP/HSBC/UniCredit und die vorhandenen
JPM/MS-Discovery-/Streamwege; XSTU bleibt ein gemeinsamer Kandidat mit noch
fehlender exakter Dateiabdeckung und regelmäßigem Zugang für weitere Produkte.
Product hat trotz vorhandener geeigneter Originale noch keinen automatischen
HSBC-/MS-KID-Anschluss. Vontobel hat einen Quoteadapter, aber keinen passenden
zugelassenen V2-Indikations-/Delayed-Vertrag und keinen KID-Katalogeintrag.
Der konkrete JPM-Beispielfall benötigt eigene Host-/Fristenfeldqualifikation.
Listing-, Quellenzeit-, Status-, Historien- und Fristgrenzen bleiben erhalten.
Die unten bestehenden Teilfähigkeitsfelder sind entsprechend ergänzt;
**Arbeitsstatus für neue Anschlussumfänge: Analysis**. Kein zusätzlicher
Scheduler, keine neue Provideraktivierung, Bestellung oder Nachricht.

**Genau nächste Ausführung bleibt [P01-Verbraucherabnahme](#naechster-schnitt):**
Der Product-/Mapping-/Auswahlstand vom 27.11. ist angewendet. Der abgeschlossene
Quotehistory-Read und die ältere positive Tagesquote begründen weder erneuten
Import noch unveränderten Export oder Cache-Reset. Im vorgesehenen neuen
Quotenfenster am **30.11.2026 ab 16:00 Uhr MEZ** den vorhandenen regulären
Refresh/Zyklus arbeiten lassen und einmal den gespeicherten V2-Reader lesen.
Inzwischen ist die [einmalige Chat-Erinnerung](#p01-verbraucherabruf-vorbereitet-20261128)
eingerichtet; sie ist kein automatischer PC-Abruf und garantiert keine Quote.
Diese Emittentenrecherche ersetzt keine frische Verbraucherquote und schließt
keine B04/B57/B58-, Produktfrist- oder B06-Abnahme.

<a id="p01-quotehistory-20261127"></a>
## Fortschreibung — PC-Cachebezug geklärt, frühere Tagesquote belegt, 27.11.2026

**Observed — enger PC-Read abgeschlossen:** Der tatsächliche Quotehistory-Report
mit Fensterende **27.11., 23:02:56,212812 Uhr MEZ** gehört eindeutig zur
angewendeten P01-/gettex-Identität. Er enthält **11 Samples** von
21:46:09,718296 bis 23:02:45,390770 Uhr MEZ: jeweils `NO_QUOTE`,
`WARRANT_NO_QUOTE_RETURNED`, `quote=null` und **`cache_status=HIT`**.
Es gibt keinen Quotefingerprint, keine Erfolgsquote und kein STALE-Sample.
Die Policy `FIRST_CAPTURE_PER_ROUTE_5_MIN_UTC_V1` erfasst nur den ersten
Capture je Route und UTC-Fünfminutenslot; **11 Slots sind keine 11 Providerabrufe**.
Auch die sieben unterschiedlichen gemeldeten Batch-Empfangszeiten erlauben
keine genaue HTTP-Abrufzählung. Der Adapter setzt `retrieved_at` nach
vollständigem Download und Scanabschluss; dies ist keine Original-Quellenzeit:

| Batch-Empfang am 27.11. (MEZ) | Samples im Report |
|---|---:|
| 21:45:20,860418 | 1 |
| 21:49:16,633468 | 2 |
| 22:04:25,662144 | 1 |
| 22:16:26,880673 | 2 |
| 22:31:04,236145 | 2 |
| 22:47:04,154868 | 2 |
| 23:01:24,651368 | 1 |

Die Captures um 21:46:09,718296 und 21:57:10,614040 Uhr MEZ passen innerhalb
der beiden zuvor belegten Refreshversuche. Der Capture um 21:53:38,389716 Uhr
liegt unmittelbar vor der neuen V2-Evaluation und verwendet ebenfalls den
Batch-Empfang 21:49:16,633468 Uhr. Ein einziger unverändert festhängender Batch
erklärt diesen Verlauf nicht; mehrere neue Scanabschlüsse sind belegt.
Die **Cache-/Empfangslücke ist geschlossen**;
die genauen vom PC verwendeten Dateinamen bleiben im Report unbekannt.

**Observed — begrenzte frühere Quellenprobe:** Die über einen sichtbaren
offiziellen Link im Cloud-Browser geladene
`pretrade.20261127.18.00.mund.csv.gz` umfasst **646.115.149 Bytes** und
**35.355.073 vollständig gelesene siebenfeldrige CSV-Zeilen** ohne CSV-Parsefehler.
Das beobachtete Fenster reicht von 17:45:00,001161 bis 17:59:59,999805 Uhr **UTC**.
Zwei P01-Roh-/CSV-Treffer liefern passende positive EUR-Quoten; der native
Parser bestätigt den letzten Treffer ohne Fehler. Prüfabschluss ist
**23:09:51,285416 Uhr MEZ**. Private Kennungen, Kurswerte und Rohzeilen werden
nicht veröffentlicht; keine PC-/DB-Ausführung oder neue Bewertung erfolgte.

Die letzte Quellenzeit dieser Probe ist **17:59:07,298133 Uhr UTC /
18:59:07,298133 Uhr MEZ**. Zur ersten PC-Anfrage ist sie bereits
**10.022,392151 s**, zur neuen V2-Evaluation **10.471,100025 s** alt.
Sie ist deshalb kein zulässiger aktueller Verbraucherpreis. Ein positiver
P01-Quellenbeleg liegt damit im früheren geprüften Dateifenster vor; aus den
späteren negativen Proben folgen weder Parserfehler noch ein bestimmter Handelsschluss.
Die acht bestehenden Fallbackfenster und die Frischegrenze von 1.800 s
bleiben unverändert; ein Codefix oder Cache-Reset ist nicht begründet.
Ein privater Issuervergleich bei der Ablesung um 23:10 Uhr MEZ zeigt eine
ältere angezeigte Kurszeit nahe 19 Uhr und „Markt geschlossen“, jedoch ohne
explizite Zeitzone der Kursanzeige oder Statusereignis/Gültigkeit; daraus wird
kein P01-MUND-Status und kein Ersatz für den Verbraucherpreis abgeleitet.

**Genau nächste Abhängigkeit im selben Auftrag:** Den vorhandenen regulären
Refresh und V2-Zyklus in einem **neuen tatsächlichen P01-Quotenfenster** passiv
abnehmen. Geplanter Beobachtungstermin ist **30.11.2026, 16:00 Uhr MEZ**;
der Termin garantiert keine P01-Quote oder Handelsbereitschaft. Einmal den
bestehenden passiven `indicative-entry`-GET lesen und die neue gespeicherte
Bewertung anhand von Bid, Quellen-/Empfangszeit, `session_count_at`,
abgeschlossenen Sitzungen und Einheitenqualität prüfen. Kein weiterer
Quotehistory-Export, erneuter Import, Mappingapply, Cache-Reset oder
Gesamtexport gehört zu diesem nächsten Schritt. Originalbidzeit,
instrumentbezogenes OPEN, historische Strenge, Fristen, B06 und die übrigen
B04/B57/B58-Abnahmegrenzen bleiben erhalten.

<a id="p01-handabruf-20261127"></a>
## Fortschreibung — manueller Abruf zweier Originaldateien ohne P01-Treffer, 27.11.2026

**Inzwischen fortgesetzt:** Der nachfolgende [PC-Quotehistory-Read und die
frühere positive Tagesprobe](#p01-quotehistory-20261127) sind abgeschlossen.
Die folgenden beiden negativen Dateiproben bleiben als datierte Belege erhalten.

**Observed — Cloud-Browser:** Zwei sichtbare offizielle MUND-Dateilinks wurden
tatsächlich geöffnet und die Originaldateien vollständig geladen. Die vollständigen
gzip-/CSV-Prüfungen ergeben ausschließlich siebenfeldrige Zeilen und keinen
P01-Datensatz; der bestehende native Parser liefert jeweils keine P01-Quote
und keine P01-Fehlermeldung. Dies war keine Ausführung auf dem Nutzer-PC.

| Tatsächliche Originaldatei | Bytes | Vollständig gelesene CSV-Zeilen | Beobachtete Inhaltszeiten (UTC) | Prüfabschluss am 27.11. (MEZ) |
|---|---:|---:|---|---|
| `pretrade.20261127.21.30.mund.csv.gz` | 1.543.604 | 70.404 | 21:15:00,022284–21:29:59,985424 | 22:47:47,569772 |
| `pretrade.20261127.20.45.mund.csv.gz` | 227.039.082 | 14.453.120 | 20:30:00,002027–20:44:59,999314 | 22:50:41,149031 |

Dateinamen und Inhaltszeiten verwenden **UTC**. Die beiden Dateien bestätigen
die bereits [dokumentierten 15-Minuten-Fenster](../quote-source-decision.md);
die Abweichung zum Website-Satz „letzte 24 Stunden“ ist kein neuer Befund.
Für diese Originale ist kein vorhandener P01-Treffer durch den Parser
unterdrückt; ein Parser- oder Adapterfix ist damit nicht begründet.

Die bestehende [Kandidatberechnung](../../backend/app/providers/gettex_delayed/adapter.py)
ergibt für beide belegten PC-Requestzeiten, 21:46:09 und 21:57:10 Uhr MEZ,
jeweils die **20:45-UTC-Datei als ersten Kandidaten**. Der spätere Cloud-Abruf
belegt weder ihre damalige Verfügbarkeit noch, welche Datei der PC tatsächlich
geladen oder aus dem Cache verwendet hat. Die privaten Originale und
Einzelnachweise bleiben außerhalb des Repositorys.

**Damals nächster Read, inzwischen abgeschlossen:** Der vorhandene passive
P01-Quotehistory-Read hat den Cache-/Empfangsbezug geliefert. Aktuell gilt die
[passive Verbraucherabnahme im neuen Quotenfenster](#p01-quotehistory-20261127).

<a id="p01-anwendung-20261127"></a>
## Fortschreibung — Product und Route gespeichert, V2 mangels Quote gesperrt, 27.11.2026

**Fortgeschrieben:** Die anschließende [Quotehistory-Auswertung](#p01-quotehistory-20261127)
bestätigt Cacheverwendung und Empfangszeiten. Die unten noch nicht belegte
Cachefrage und der damalige nächste Read sind damit abgeschlossen;
die datierten Anwendungs- und Verbraucherbefunde bleiben unverändert.

**Observed — Anwendung bestätigt:** Der privat übermittelte PC-Lauf vom
**27.11., 21:42:08,461468–22:02:41,974161 Uhr MEZ** verwendet den zuvor
geprüften Originalrequest mit unveränderten Previewargumenten und erwartetem
Fingerprint. Die bestehende CLI bestätigt `IMPORTED_OR_REUSED` /
`PRODUCT_EVIDENCE_IMPORT_ONLY`; **Einheitenrevision 1** ist um
**21:42:34,349282 Uhr MEZ** tatsächlich gespeichert und dem Request zugeordnet.
Der folgende Mappingcommand liefert `CREATE_MAPPING`, `applied=true`;
genau ein passendes gettex-Mapping ist **ACTIVE, validiert, Version 1**.
`PositionQuoteSourceSelector` bestätigt die eindeutige MUND/EUR-Route als
**SELECTED / UNIQUE_VERIFIED_ROUTE**; Auswahlcommit um 21:42:37,688132 Uhr MEZ
bestätigt. Die vollständige bestehende Providerpolicy bleibt erhalten.
Das reguläre Refresh-Wecksignal ist anschließend mit HTTP202/QUEUED bestätigt.
Alle Commitgrenzen sind getrennt aufgezeichnet; kein unbekannter
Anwendungsausgang ist für diese Schritte ausgewiesen.

**Product-Ergebnis:** In allen **40 passiven Beobachtungen** liefern der
listinggebundene Product-GET und der zusammengesetzte Product-Reader
`AVAILABLE`, `CURRENCY_PER_WARRANT`, EUR und `CURRENT_UNIT_HISTORY_ASSUMED`;
der zusammengesetzte Reader weist `LISTING_ORIGINAL` aus. Produkt, Terms,
Basiswert, Listing und Venue passen. KID-Revision 7 und ihr Originalhash
bleiben unverändert; die ergänzende Einheitenrevision bleibt separat gebunden.
Die aktive Auswahl ist in allen 40 Snapshots bestätigt. v1.5.55/0061,
vier gesunde Dienste und Betriebseinstellungen sind vor/nach unverändert.
Damit sind Einheitenimport, Mappinganwendung und P01-Quellenauswahl geschlossen.

**Tatsächlicher Verbraucher:** Genau **eine neue Bewertung**, bewertet um
**21:53:38,398158 Uhr MEZ**, gespeichert um **21:53:38,461959 Uhr MEZ**,
ist durch den passiven V2-Reader und den gespeicherten Ownerdatensatz identisch
belegt. Sie liegt im regulären Zyklus **21:52:57,666782–21:53:38,783035 Uhr MEZ**.
Ergebnis weiterhin `UNAVAILABLE` mit `NO_SAVED_QUOTE_FOR_CURRENT_ROUTE`,
`PRODUCT_REVIEW_UNIT_UNPROVEN` und `REVIEW_CURRENT_PRODUCT_UNIT_CURRENCY_MISMATCH`.
Die 40 Reads sind keine 40 Bewertungen oder 40 Providerabrufe.

Im gespeicherten Verbraucherinput ist die ausgewählte MUND/EUR-Route bereits
vorhanden, aber `saved_quote.provider=null`, `quote=null` und keine gespeicherte
Erfolgsquote. Der bestehende
[Inputcomposer](../../backend/app/features/position_monitoring/service/indicative_entry_inputs.py)
übergibt ergänzende Listing-Evidenz
nur zusammen mit der passenden tatsächlichen `saved.provider`-Provenienz.
Ohne Quote bleibt der damalige Input deshalb KID-only mit `unit=null`.
Die beiden Einheitencodes sind hier eine Folge dieses fehlenden Quoteinputs,
kein fehlgeschlagener Product-Import und kein belegter eigenständiger EUR-Konflikt.
**52 abgeschlossene Sitzungen** sind zum Bewertungszeitpunkt gezählt; ohne
Quellenereignis sind sie noch kein entsprechender Ereignisnachweis.

**Enger Refreshbefund:** Zwei abgeschlossene P01-Versuche nach der Anwendung,
**21:46:09,690284–21:46:09,740671** und
**21:57:10,608431–21:57:10,617113 Uhr MEZ**, verwenden GETTEX_DELAYED mit
bestätigter unveränderter Identität und erhaltener ausgewählter Route.
Beide liefern `MISSING / NO_QUOTE_RETURNED`, keine Quote und keine
`provider_reason`/`refresh_error`; ein aktueller HTTP403, Timeout oder
Parserfehler ist damit nicht belegt. Der unveränderte
[Adapterpfad](../../backend/app/providers/gettex_delayed/adapter.py) erklärt
dieses Resultat als **fehlenden erkannten P01-Quoteeintrag im gelieferten Batch**.
Das ist ein Code-/Verarbeitungsbefund; konkrete Rohdatei, Dateifenster und
externe Ursache sind damit nicht geprüft. Ein Cache-Hit ist angesichts der
kurzen Rückgaben plausibel, aber durch Laufzeiten allein nicht nachgewiesen.
Die bestehende Scanmengenprüfung verhindert, dass ein alter Cache ohne P01
allein wegen der neuen Mappinganlage als vollständig verwendet wird.

Refresh und Monitoring laufen; die Katalogprüfung schreitet fort. Das
konfigurierte Refreshintervall von 300 s ist kein belegter tatsächlicher
P01-Takt: zwischen den beiden neuen P01-Jobstarts liegen rund 661 s.
Gemeinsamer Cache, Limits und Backoff bleiben erhalten. Erfolgreiche
regelmäßige P01-Preisversorgung und automatischer Wiederanlauf sind offen.

**Damals nächster enger Schritt, inzwischen ausgeführt:** Den vorhandenen passiven
`GET /api/v1/market-data/warrants/{tatsächliche_P01_warrant_id}/quote-history?days=1`
einmal lesen. Dieser bestehende
[Reader](../../backend/app/features/market_data/service/quote_history.py) liefert höchstens 50 gespeicherte
P01-Samples mit `captured_at`, `reason`, `retrieved_at`, `cache_status` und
`quote`, auch bei leerem Kursergebnis. Damit den bislang fehlenden
Cache-/Empfangsbezug der tatsächlichen Versuche klären. Dieser GET löst
keinen Providerabruf aus; keine erneute Anwendung, kein Gesamtexport und
kein ungeprüfter großer Download sind dafür erforderlich. Originalbidzeit,
instrumentbezogenes OPEN, historische Strenge, Fristen, B06 und die übrigen
B04/B57/B58-Abnahmegrenzen bleiben erhalten.

<a id="p01-originalpreview-20261127"></a>
## Fortschreibung — echter datenbankgebundener Originalpreview erfolgreich, 27.11.2026

**Anschließend ausgeführt:** Die [Product-/Mappinganwendung und ausgewählte Route](#p01-anwendung-20261127)
sind inzwischen tatsächlich belegt. Die folgenden Anwendungsreste beschreiben
den Preview-Zwischenstand um 21:06 Uhr, nicht den aktuellen nächsten Schritt.

**Observed:** Der privat übermittelte PC-Handoff endet mit
`REAL_DB_ORIGINAL_PREVIEW_READY`. Alle **vier tatsächlichen Regeloriginale**
entsprechen den freigegebenen Produktionspins und Dateigrößen. Alle fünf
Dateien wurden als reguläre, für den unprivilegierten Backendnutzer lesbare
Dateien übertragen; Host- und Backendhash stimmen jeweils überein.
Die vollständige lokale **`pretrade.20260909.20.00.mund.csv.gz`,
586.249.635 Bytes**, wurde einschließlich Integrität und passender
P01-/MUND-/EUR-Mitgliedschaft qualifiziert. Damit sind die zuvor fehlenden
PDF-Kopien und der bislang fehlende tatsächliche Originalpreview geschlossen.

Der frische Ownerread am **27.11., 21:06:13,163031 Uhr MEZ** ist
`REPEATABLE READ`, `read_only=on`. Produkt, Terms, Basiswert, aktive Venue,
genau ein passendes aktives MUND/EUR-Listing und aktuelle **KID-Revision 7**
sind erneut konsistent gebunden; `unit_revision=null`.
Der Preview endet um **21:06:36,073649 Uhr MEZ**, nach Rückgabe und Ergebnisprüfung
der bestehenden `app.tools.import_listing_unit_originals`: **Exitcode 0**, `READY_TO_IMPORT`,
`READ_ONLY_PREVIEW`, `CURRENCY_PER_WARRANT`, GETTEX_DELAYED/MUND/EUR und
vorgesehener Einheitenrevision 1. Der tatsächliche Request, Reviewzeitpunkt,
Quellen- und Previewfingerprint sind im privaten Nachweis vorhanden und
untereinander konsistent; sie werden nicht öffentlich übernommen.
`product_import_applied=false` ist auf beiden Ergebnisebenen bestätigt.

Installation und Schema bleiben vor/nach identisch auf v1.5.55/0061 mit vier
gesunden Diensten. Das belegte Schema-/Originalprüffenster ist
**21:04:06,724593–21:06:37,175362 Uhr MEZ**. Die spätere erfolgreiche
CLI-Qualifikation ersetzt das frühere Zwischenflag einer noch ungeprüften
Dateimitgliedschaft. Die unabhängige Konsistenzprüfung des privaten Ergebnisses
bestätigt Originalpins, Übertragung, aktuelle Bindungen und Previewargumente.
Die bereits abgeschlossene fachliche Originalqualifikation wurde nicht neu eröffnet.

**Genau nächste Ausführung im selben Auftrag:** Den bestehenden Product-Import
mit **unveränderten Previewargumenten einschließlich Request und Reviewzeit**,
`--apply` und dem tatsächlichen `--expected-preview-fingerprint` anwenden.
Danach Product-Evidenz zurücklesen, das bereits konkret vorgeschlagene Mapping
über den vorhandenen Command anwenden und die P01-Route über
`PositionQuoteSourceSelector` unter der vollständigen bestehenden Providerpolicy
abgleichen. Product, Mapping und Auswahl haben getrennte Commitgrenzen;
spätere Fehler heben bereits bestätigte Teilerfolge nicht auf. Der ursprüngliche
Auftrag autorisiert diese geprüfte Anwendung; keine erneute pauschale Freigabe.
Regulären Refresh und passiven V2-Reader verwenden, Taktung, Cache, Limits,
Backoff und Benachrichtigungseinstellungen erhalten.

**Weiterhin offen:** gespeicherte Product-Einheitenrevision mit `AVAILABLE`,
validiertes angewendetes Mapping, ausgewählte Route, frischer positiver Bid,
mindestens 20 zum Quellenereignis passende abgeschlossene Sitzungen und neuer
gespeicherter auswertbarer V2-Entscheid. Regelmäßige Versorgung und Wiederanlauf
benötigen tatsächliche Betriebsbelege. Die Septemberdatei wird nicht als
aktueller Preis verwendet. `REVIEWED_ORIGINALS_NOT_HISTORICAL_OR_LIVE_MARKET_VERIFICATION`
und `CURRENT_UNIT_HISTORY_ASSUMED` bleiben erhalten; B04/B57/B58,
Originalbidzeit, instrumentbezogenes OPEN, historische Kontinuität,
Produktfristen und B06 werden dadurch nicht abgenommen.

<a id="p01-originalzugang-20261127"></a>
## Fortschreibung — Originalbereitstellung am PC durch drei HTTP403 begrenzt, 27.11.2026

**Historischer Zwischenstand, inzwischen fortgesetzt:** Der spätere
[erfolgreiche Originalpreview](#p01-originalpreview-20261127) belegt alle vier
lokalen Regelkopien und die vollständige gettex-Dateiprüfung. Die folgenden
Zugriffsfehler und damaligen nächsten Schritte gelten für den Lauf um 20:44 Uhr.

**Observed:** Der privat übermittelte Handoff endet mit
`ORIGINAL_PREVIEW_NOT_COMPLETE` / `ACTUAL_RULE_ORIGINALS_MISSING_OR_INVALID`.
Die drei festen Börsen-PDF-Adressen liefern am **27.11., 20:44:18,943025 bis
20:44:19,388792 Uhr MEZ** jeweils `ORIGINAL_HTTP_ERROR`, HTTP403.
Die Ursache hinter der HTTP-Ablehnung ist nicht belegt. BSW wird anschließend
mit HTTP-200 und **`PIN_MATCH`, 2.835.859 Bytes**, vollständig geladen;
Abschluss 20:44:21,166909 Uhr MEZ. Der beobachtete Hash entspricht dem festen
Produktionspin. Diese Dateikopie ist nun auch auf dem PC vorhanden.

Die Installation bleibt vor/nach identisch und gesund auf v1.5.55;
beide Schemaabfragen ergeben `20261124_0061`. Das ausgegebene
`matches_reviewed_reference=false` vergleicht ausschließlich mit der alten
Collector-Referenz `20261118_0060`; die erwartete Schemaversion ist bestätigt.
Der lokale gettex-Kandidat vom 09.09. ist als reguläre Datei mit
**586.249.635 Bytes** innerhalb des vorhandenen Limits von 1 GiB bestätigt.
Hash, vollständige gzip-/CRC-Gültigkeit und P01-Mitgliedschaft sind ungeprüft.
Ein privates Backendverzeichnis wurde angelegt; **`staged_files` ist leer**.
Der frische P01-/KID-Bindungsread und die eigentliche Originalimport-CLI sind
noch nicht erreicht. Kein Fingerprint, Product-Import, Mappingapply, Refresh
oder neuer V2-Verbraucherbefund wird aus diesem Lauf abgeleitet; gleichzeitig
laufender regulärer Betrieb ist nicht Gegenstand dieses Nachweises.

**Genau nächste Voraussetzung im selben Auftrag:** Die drei bereits
qualifizierten Börsen-PDFs als tatsächliche lokale Originalkopien im vorhandenen
privaten PC-Ordner bereitstellen. Die passende BSW-Kopie liegt dort bereits.
Den vorhandenen privaten Handoff anschließend mit **`--originals-dir`** auf
diesen Ordner ausführen: ausschließlich lokale Originale, erneute Pinprüfung,
erhaltener vollständiger gettex-Dateiname, frische Ownerbindungen und danach
die bestehende CLI ohne `--apply`. Der konkrete Ordner ist privat übergeben.
Keine unveränderten HTTP-Retries, neue Quellenqualifikation, neue Freigabe,
Codeänderung oder Gesamtdiagnose ist dafür erforderlich. Private Pfade,
Kennungen und Originaldaten bleiben außerhalb des Repositorys.

**Ergänzende Dateibeschaffung nach bestätigtem Fehlen am PC:** Die offizielle
[Regelwerksübersicht der Börse München](https://www.boerse-muenchen.de/handel-support/regelwerk)
verlinkt dieselben drei Dateinamen unter ihrer eigenen Veröffentlichung:
[Börsenordnung](https://www.boerse-muenchen.de/fileadmin/user_upload/Regelwerk_und_Handelsteilnehmer_werden/261102_Boersenordnung.pdf),
[Handelsordnung](https://www.boerse-muenchen.de/fileadmin/user_upload/Regelwerk_und_Handelsteilnehmer_werden/180103_Handelsordnung_Freiverkehr.pdf)
und [Ausführungsbestimmungen](https://www.boerse-muenchen.de/fileadmin/user_upload/Regelwerk_und_Handelsteilnehmer_werden/250117_Ausfuehrungsbestimmungen.pdf).
Diese öffentlich verlinkten PDFs sind im Webleser lesbar. Die drei einmaligen,
begrenzten direkten Dateiabrufe von dieser anderen offiziellen Veröffentlichung
liefern hier am 27.11., 20:56:34–20:56:49 Uhr MEZ jedoch ebenfalls HTTP403.
Es ist keine neue vollständige Dateikopie und keine Bytegleichheit nachgewiesen.
Die Nutzerbestätigung, dass die PDFs am PC fehlen, ersetzt keine Dateibereitstellung.
Die konkreten offiziellen Links sind deshalb für einen normalen Browserdownload
auf dem PC bereitgestellt; dessen Erfolg bleibt offen. Der anschließende lokale
Handoff akzeptiert weiterhin ausschließlich die vorhandenen Produktionspins.
Katalog, Quellenqualifikation und ursprüngliche Abnahmegrenzen bleiben unverändert.

<a id="p01-listing-mapping-20261127"></a>
## Fortschreibung — MUND-Listing gespeichert und Mapping vorgeschaut, 27.11.2026

**Späterer Fortschritt:** Der anschließende
[Originalpreview](#p01-originalpreview-20261127) ist erfolgreich ausgeführt.
Die unten genannten offenen Dateikopien und Previewarbeiten beschreiben
den damaligen Zwischenstand, nicht den aktuellen nächsten Schritt.

**Observed — konkrete Anwendung und echte Vorschau:** Das privat übermittelte
Ergebnis endet am **27.11., 16:18:35,747273 Uhr MEZ** mit
`LISTING_READY_MAPPING_PREVIEW_ONLY`. Die bestehende Installation v1.5.55
ist vor/nach unverändert und gesund, Schema0061 wurde vor der Aktion gelesen.
Der bestehende Product-Owner hat genau das fehlende aktive **MUND/EUR-Listing,
Version 1**, gespeichert. `listing_created=true`, `listing_reused=false` und
`listing_application_outcome_unknown=false` belegen einen bestätigten
Anlageerfolg. Die tatsächlich zurückgelesene Listing-ID stimmt mit der
anschließenden echten `configure_gettex_warrant`-Vorschau überein.
Diese liefert **`CREATE_MAPPING`, `applied=false`, MUND, EUR**. Produkt,
Terms, Basiswert, Workspace, aktive MUND-Venue und aktuelle KID-Revision 7
sind zum Lauf erneut gebunden. Provideraktivierung und vorhandene technische
Privatnutzungsbestätigung sind erneut passend gelesen.

**Damit geschlossen:** fehlende MUND-Listingreferenz und bislang fehlende
tatsächlich ausgeführte Mappingvorschau. Das ist keine bloße Ablaufbeschreibung.
**Weiterhin offen:** Mappinganwendung, ergänzende Einheitenrevision
(`unit_revision=null`), Originalimportpreview (`false`), Product-Einheitenimport,
ausgewählte Verbraucherroute, frischer Bid und auswertbarer V2-Entscheid.
Der neue Auszug enthält keine Verbraucherbewertung nach der Listinganlage;
der letzte gelesene Entscheid vom selben Tag bleibt der unten dokumentierte
`UNAVAILABLE`-Befund.

**Genau nächste Ausführung:** Die vorhandene
`app.tools.import_listing_unit_originals`-Vorschau ohne `--apply` mit der
tatsächlich erzeugten Listing-ID, unmittelbar neu gelesener KID-Revision und
allen fünf vollständigen Originaldateien ausführen. Keine weitere Code- oder
Schemalücke ist hierfür erkennbar. Die drei bereits qualifizierten Börsen-PDFs
beziehungsweise ihre PC-Pfade fehlen in diesem Arbeitsraum; BSW ist bytegleich
vorhanden. Die anschließende lesende Nutzerpfadsuche am 27.11. findet auf dem PC
**`pretrade.20260909.20.00.mund.csv.gz`**. Ihr tatsächlicher Pfad ist privat
übergeben. Der [anschließende Handoff](#p01-originalzugang-20261127) bestätigt
586.249.635 Bytes; vollständige gzip-Integrität und P01-Mitgliedschaft sind noch
nicht geprüft. Der bestehende Originalpreview soll zuerst diese vorhandene
Datei vollständig prüfen. Ihr älteres Datum ist für die Mitgliedschaft zulässig;
die Regelbeobachtungsgrenze betrifft das spätere Verbraucherereignis. Ein neuer
großer gettex-Download ist vor diesem konkreten Scan nicht erforderlich.
Die drei Börsen-PDFs wurden unter ihren Originalnamen bei der Pfadsuche nicht
gefunden. Der anschließende tatsächliche PC-Abruf der fest hinterlegten
offiziellen Adressen liefert dreimal HTTP403. Deshalb sind jetzt die lokalen
Originalkopien erforderlich; die bekannten Originalhashes bleiben maßgeblich.
Die im Adapter verwendete
`SpooledTemporaryFile` wird nach dem Scan geschlossen; der gemeinsame Cache
enthält ausgewertete Kursdaten und **kein dauerhaftes gzip-Originalarchiv**.
Ein solches Cacheverzeichnis wird daher nicht vorausgesetzt oder angefordert.

Die Dateikopien sind eine konkrete Zugangsvoraussetzung, keine erneut offene
Quellenqualifikation. Eine ältere vollständige gettex-Datei darf die
Listingmitgliedschaft belegen, aber keinen aktuellen Verbraucherpreis ersetzen.
Bei Ausführung im Backend müssen die tatsächlichen Dateien dort als reguläre
lesbare Dateien vorliegen; bloße Hostpfade oder ein Zeilenauszug genügen nicht.
Der vollständige gettex-Dateiname bleibt beim Übertragen erhalten. Ohne echte
Ausführung wird kein Importfingerprint behauptet. Die konkrete Mappingvorschau
ist für den folgenden Anwendungsschritt geprüft; eine neue pauschale
Providerzustimmung ist nicht erforderlich. Private Kennungen und Originaldaten
bleiben außerhalb des öffentlichen Repositorys.

<a id="p01-ownerread-20261127"></a>
## Fortschreibung — P01-Ownerbindung gelesen, MUND-Listing fehlt, 27.11.2026

**Observed — vollständiger enger Read:** Der Nutzer hat das private Ergebnis
des [P01-Lesehelfers](../technical/P01_GETTEX_OWNER_READ.md) übermittelt.
Der Snapshot vom **27.11., 15:56:01,482754 Uhr MEZ** ist vollständig,
`REPEATABLE READ`, `read_only=on`; Installation vorher/nachher ist identisch,
v1.5.55 auf dem veröffentlichten Commit, Schema0061 und vier gesunde Dienste.
Genau die ursprüngliche P01 aus dem privaten 22.11.-Archiv ist gebunden.
Aktuelle Position und Produkt stimmen überein; die Position ist weiterhin
offen mit positiver Restmenge. Produkt- und Terms-Version sind jeweils 1,
der aktuelle KID ist Revision 7 mit konsistenter Produkt-/Terms-/Basiswertbindung.
Die aktuelle KID-Revision ist ein datierter Readbefund und wird vor dem späteren
Originalpreview erneut vom Owner gelesen, nicht unverändert vorausgesetzt.

**Konkrete Product-Lücke:** Genau ein Listing ist vorhanden: aktiv, XETR, EUR.
**Kein MUND-Listing** ist angelegt. Der vorhandene Referenzhandelsplatz MUND
ist aktiv; es muss kein Handelsplatz neu erfunden oder angelegt werden.
Das KID nennt EUR, seine extrahierte Einheit bleibt `null`, ohne Parserissues.
Eine ergänzende anwendbare Listing-Einheitenrevision und eine ausgewählte
gespeicherte Quotequelle fehlen. Die bereits abgeschlossene KID-/Regeloriginal-
Ursachenprüfung wird dadurch nicht erneut geöffnet.

**Tatsächlicher Verbraucherbefund:** Eine neue gespeicherte V2-Bewertung vom
**27.11., 15:14:47,605032 Uhr MEZ** liegt vor, weiterhin `UNAVAILABLE` mit
`NO_CONFIRMED_SAVED_QUOTE_SOURCE`, `PRODUCT_REVIEW_UNIT_UNPROVEN` und
`REVIEW_CURRENT_PRODUCT_UNIT_CURRENCY_MISMATCH`. Der letzte Code wird im
vorliegenden Fall auch durch die fehlende Einheit ausgelöst; die gelesenen
EUR-Bindungen belegen keinen neuen Fremdwährungskonflikt. Bid, Quellenzeit,
Empfangszeit und Route fehlen. **51 abgeschlossene Sitzungen** sind zur
Bewertungszeit gezählt; ohne Quote ist das keine Abnahme der Sitzungszahl
zu einem tatsächlichen Quellenereignis. Keine zusätzliche harte historische
Gegenbelegung ist im engen Auszug sichtbar; historische Anforderungen bleiben
getrennt offen.

**Jetzt tatsächlich gelesene Betriebseinstellungen:** gettex aktiviert,
technische Privatnutzung bestätigt, 180 s Timeout, 1 GiB Downloadgrenze,
acht Fallbackfenster, 60 s Wiederholsperre, 900 s Feedverzögerung. Refresh
aktiv alle 300 s, automatische Quellenauswahl aktiv, `auto_configure=false`;
V2 aktiv alle 900 s, Reviewbenachrichtigungen aus. Workspacebindungen passen.
Diese Einstellungen belegen noch keinen erfolgreichen P01-Dateiscan,
Cachebetrieb oder automatischen Wiederanlauf der Kursversorgung. Eine erneute
pauschale Providerfreigabe ist nicht erforderlich.

**Anschließend ausgeführt:** Der [Listing-/Mappinglauf](#p01-listing-mapping-20261127)
schließt den hier beschriebenen damaligen nächsten Schritt.
Das fehlende MUND/EUR-
Listing mit den tatsächlich gelesenen Kennungen über `WarrantService.add_listing`
anlegen und anschließend `configure_gettex_warrant` ohne `--apply` ausführen.
Die private Übergabe revalidiert Position, Produkt, Terms und aktiven MUND-
Handelsplatz unmittelbar vor der Anlage; ein bereits eindeutig passendes
Listing wird bei Wiederholung verwendet, Konflikte werden abgewiesen.
Der Product-Owner committet die Listinganlage selbst; ein anschließender
Mappingpreviewfehler darf diesen Teilerfolg nicht als Rollback darstellen.
Die tatsächlich erzeugte Listing-ID und die aktuelle KID-Revision müssen in
die folgende Originalimportvorschau eingehen. Zum Zeitpunkt dieses ersten
Ownerreads waren Listinganlage und Mappingvorschau noch nicht ausgeführt;
die Originalimportvorschau bleibt auch nach dem nachfolgenden Lauf offen.
Die drei Börsen-Dateikopien beziehungsweise ihre PC-Pfade und eine vollständige
lokale gettex-Datei fehlen in diesem Arbeitsraum weiterhin; das BSW-Original
ist bytegleich vorhanden. Private Kennungen, KID-Hashes, Depotwerte und
Originaldateien bleiben außerhalb des öffentlichen Repositorys.

<a id="p01-pc-installation-20261125"></a>
## Fortschreibung — P01-Anschluss auf dem PC installiert, 25.11.2026

**Observed — Installation:** Der Nutzer hat den tatsächlichen Launcher-,
Compose- und Alembic-Auszug nach dem Update übermittelt. Er zeigt **v1.5.55**
auf `eb7f89a30a1772f2c140c5a11cdfb0284d80fc3c`,
**`20261124_0061 (head)`**, Backend, Datenbank, Frontend und Issuer-Renderer
jeweils **healthy**, **Readiness 200** und **Bereitschaft ready**.
Die drei Anwendungsimages tragen den passenden Commit im Migrationstag.
Main, Tag und Arbeitsbranch wurden erneut zurückgelesen; der veröffentlichte
Softwarestand ist unverändert. Die frühere offene PC-Installation ist damit
geschlossen. Der Beleg stammt vom Nutzer, nicht aus einem eigenen Fernzugriff;
eine genaue Abschlusszeit wird aus keinem Sicherungsverzeichnis abgeleitet.
Private Rechner- und Verzeichnispfade werden hier nicht übernommen.

**Am 27.11. ausgeführt:** Der [übermittelte P01-Ownerread](#p01-ownerread-20261127)
schließt den nachfolgend beschriebenen damaligen Leseschritt.
Aktuelle P01-Position, Produkt-, Terms-, KID-,
Listing- und ergänzende Einheitenrevision aus dem ursprünglichen privaten
Archiv binden und am installierten PC lesen. Die alten Gesamt-, P02- und
Quellenkandidatendiagnosen bleiben abgeschlossen. Der vorhandene Collector
besitzt für diese noch ungebundene Einzelposition keinen passenden engen
CLI-Modus; sein Gesamtkandidatenmodus würde weitere Positionen neu lesen.
Der [enge P01-Ownerread](../technical/P01_GETTEX_OWNER_READ.md) verwendet deshalb
dessen vorhandene Archivprüfung, Installationsbindung und einzige
`REPEATABLE READ READ ONLY`-Transaktion für ausschließlich P01. Er ergänzt
vorhandene Product-Reader und eine begrenzte Projektion der Betriebsparameter.
Es entsteht ein privates JSON außerhalb des Programmordners. Der vorbereitete
Hostaufruf benötigt kein weiteres Anwendungsupdate. Am 25.11. war er noch
nicht ausgeführt; der tatsächliche Read vom 27.11. ersetzt weiterhin keinen
Mappingpreview oder Originalimportpreview.

**Lokale Helferprüfung:** Sieben gezielte synthetische Tests sind erfolgreich;
Ruff 0.15.1, Black 26.1.0, CLI-Hilfe und Diffprüfung ebenfalls. Der unabhängige
Review fand nach Korrektur der begrenzten Fehlercodeausgabe keine blockierenden
Befunde. Geprüft sind Archivisolation, Bindungswechsel, gezielte Owner-Aufrufe,
ausgewählte Settings, Dateischutz sowie Release-/Schema-/Installationsguards.
Der installierte Collector bleibt bytegleich; Anwendung, Schema und
veröffentlichter Tag werden nicht verändert. Dies ist eine gesonderte
Hosthelferqualifikation und keine Übertragung der Release-CI auf neuen Code.

**Verbraucherabnahme bleibt offen:** Der Installationsauszug enthält keine
aktuellen P01-Bindungen, keine angewendete Product-Evidenz, keine ausgewählte
Route und keine neue gespeicherte V2-Bewertung. Ein Bid samt Quellenalter,
zugehörige Sitzungen sowie regelmäßiger Refresh, Cache und Wiederanlauf sind
weiterhin am tatsächlichen Verbraucher nachzuweisen. Bestehende Owner und
sämtliche Kriterien des [einen Auftrags](#naechster-schnitt) bleiben erhalten.

<a id="p01-auslieferung-20261125"></a>
## Fortschreibung — P01-Softwarelieferung veröffentlicht, 25.11.2026

**Released — abgegrenzter Softwareumfang:** Der Nutzer hat ausdrücklich
„Wenn grün mergen und für den pc bereitstellen“ beauftragt. Nach allen vier
erfolgreichen PR-Workflows am unveränderten Head
`2701efa08c84c603c356e0312c0aefd409f4a4b0` wurde [PR #370](https://github.com/burckhju/trading-workspace/pull/370)
regulär mit erwarteter Head-SHA gemergt. Der tatsächliche Main-Merge
`eb7f89a30a1772f2c140c5a11cdfb0284d80fc3c` hat denselben Tree
`e96fd709a6525a9e7092a542570f94ff1614c7a3` wie der qualifizierte PR-Testmerge.
Keine Schutzregel wurde umgangen oder Repository-Auto-Merge aktiviert.

Die drei eigenen Main-Push-Läufe sind an genau diesen Commit gebunden:
[Backend](https://github.com/burckhju/trading-workspace/actions/runs/45569606837)
mit **6.445 bestandenen Tests, einer Starlette-/AnyIO-Warnung und 90,07 % Coverage**,
[Frontend](https://github.com/burckhju/trading-workspace/actions/runs/45569606801)
mit **2.838 Tests** und [E2E](https://github.com/burckhju/trading-workspace/actions/runs/45569606742)
mit **allen vier Jobs erfolgreich**. Die fünf vorgesehenen Smoke-Skips sind
durch die separaten Owner-Journeys abgedeckt. Die vier neuen PostgreSQL-
Listingfälle liefen tatsächlich; Migration0061, Recovery und Renderer-Sandbox
sind erfolgreich. Die PR-Coverage von 90,08 % wird nicht auf Main übertragen.

Der [Publisher](https://github.com/burckhju/trading-workspace/actions/runs/45573534512)
bestätigt am **25.11., 09:07:32 Uhr MEZ** die Veröffentlichung von
[v1.5.55](https://github.com/burckhju/trading-workspace/tree/v1.5.55).
Der Tagref wurde anschließend als Commit
`eb7f89a30a1772f2c140c5a11cdfb0284d80fc3c` zurückgelesen; Main ist unverändert.
Die [Liefernotiz](../releases/V1.5.55-P01-GETTEX-PC-DELIVERY.md) beschreibt den
unveränderten Launcher-/Sicherungsweg. Diese spätere reine Nachweisfortschreibung
im bestehenden Arbeitsbranch verändert den veröffentlichten Release nicht.

**Inzwischen ausgeführte PC-Lieferung:** Der anschließende
[Nutzerbeleg vom 25.11.](#p01-pc-installation-20261125) schließt die hier
ursprünglich noch offene Installation; der [Ownerread vom 27.11.](#p01-ownerread-20261127)
schließt die aktuelle archivgebundene P01-Bindungsprüfung. Die konkrete
Listinganlage und echte Mapping-/Originalvorschau gehören zum
[unveränderten Auftrag](#naechster-schnitt). Kein weiterer unveränderter
Gesamt-, P02- oder Kandidatenexport ist nötig.

**Noch nicht Observed für P01-V2:** Importfingerprint, produktive Anwendung
und eine auswertbare gespeicherte P01-Bewertung sind nicht belegt.
Fehlende private Archiv-/Dateikopien im Arbeitsraum und der eigene PC-/DB-Zugang
bleiben wie unten beschrieben offen.
Die abgeschlossene Regeloriginalqualifikation wird nicht erneut geöffnet.
Product, Market Data und Position Monitoring bleiben zuständig; sämtliche
V2-Kriterien sowie die getrennten B04-/B57-/B58-/Frist-/B06-Anforderungen gelten.

<a id="p01-lieferung-20261125"></a>
## Fortschreibung — P01-Lieferung konkret vorbereitet, 25.11.2026

**Aktueller Standabgleich:** Main und veröffentlichter Tag v1.5.54 stehen
weiterhin auf `9a5e59dac3bb219cbc40641e62e75871eb2ed131`. PR #370 war zu
Beginn dieser Fortsetzung offen, unverändert auf dem vollständig geprüften
Head `305293395b767d963ec6ec3c4834da169ef34feb`; neue PR-Kommentare,
Reviews, Releases oder PC-Betriebsnachweise wurden nicht gefunden. Die
6.445 Backendtests, 2.838 Frontendtests und erfolgreichen E2E-/Versionsgates
bleiben an diesen Head gebunden und wurden nicht erneut angestoßen.

**Umgesetzt im bestehenden Lieferweg:** Ein Merge mit unverändertem
`VERSION=1.5.54` könnte keinen neuen PC-Tag veröffentlichen, weil der Publisher
bestehende Tags nie verschiebt. Die [Releasevorbereitung v1.5.55](../releases/V1.5.55-P01-GETTEX-PC-DELIVERY.md)
schließt diese konkrete Lieferlücke mit fünf Versionswerten in vier Dateien.
Anwendungscode, Abhängigkeiten, Regelkatalog, Migration0061 und Updatehelfer
bleiben gegenüber dem geprüften PR-Head unverändert. Der vorhandene
Versions-/Publicationtest ist mit neun bestandenen Fällen ausgeführt.
Die erforderliche CI des neuen Release-Heads wird im [bestehenden PR #370](https://github.com/burckhju/trading-workspace/pull/370)
eigenständig nachgewiesen; anschließend gelten normale Integration,
Main-Gates und automatischer Tagpublisher. Vorbereitung ist noch keine
Veröffentlichung oder PC-Installation. Ein Updateaufruf wird erst mit dem
tatsächlich veröffentlichten Tagcommit ausgefüllt; die neue Import-CLI wird
nicht für den zuletzt belegten alten PC-Stand vorausgesetzt.

**Tatsächliche Zugangs- und Dateigrenze:** Im neuen Arbeitsraum sind weder
der private archivgebundene P01-Bezug noch eine vollständige gettex-Datei
vorhanden. Die verfügbaren Zugänge liefern keinen identifizierten Zugriff
auf den Nutzer-PC oder seine Datenbank. Die BSW-Kopie wurde am 25.11.,
07:54:37–07:54:56 Uhr MEZ, im selben begrenzten Abruflauf erneut vollständig
und bytegleich zum qualifizierten Pin beschafft. Je ein normaler Abruf der
drei Börsen-PDFs ergab HTTP403; diese Dateikopien fehlen hier weiterhin.
Das öffnet keine bereits abgeschlossene fachliche Quellenqualifikation und
belegt keine generelle Unerreichbarkeit auf dem Nutzer-PC.

**Fortsetzung desselben P01-Auftrags:** Nach nachgewiesener Lieferung und
Installation genügt ein gebündelter enger PC-Schritt: aus dem vorhandenen
privaten Archiv ausschließlich P01 binden, aktuelle Position, Produkt,
Terms, KID und MUND/EUR-Listings samt Revisionen sowie die vorhandenen
gettex-/Refresh-/V2-Einstellungen lesen; vier tatsächliche Regeldateien und
eine vollständige lokale Pretrade-Datei für die konkrete Vorschau bereitstellen.
Der alte Gesamt-, P02- oder Quellenkandidatenexport wird nicht wiederholt.
Product-/Mappingvorschau, Anwendung und gespeicherte Verbraucherabnahme
verwenden die vorhandenen Owner; heute sind weder aktuelle IDs noch ein
DB-Previewfingerprint oder ein neuer P01-Entscheid belegt. Product, Market Data
und Position Monitoring bleiben zuständig. Der [einzige Auftrag](#naechster-schnitt)
und sämtliche ursprünglichen Abnahmekriterien bleiben offen.

<a id="p01-originalpaket-20261125"></a>
## Fortschreibung — Regeloriginale qualifiziert, 25.11.2026

**Observed / Implemented:** Die drei gelieferten Börsen-PDFs und die vollständig
bezogene BSW-Klassifikation sind [geprüft und fest hinterlegt](../reviews/GETTEX_LISTING_UNIT_ORIGINALS_2026-11-25.md).
Alle vier tatsächlichen Originalrollen passieren den bestehenden Qualifier;
sieben Negativproben werden korrekt abgewiesen. Der enge feste Katalog trägt
`gettex-mund-eur-equity-call-unit-20261125-v1`, Beobachtungsstand
**25.11., 06:07:22 Uhr MEZ**, ohne erfundenes historisches Inkrafttreten.
61 gezielte Tests sind erfolgreich. Die aktuelle Head-/CI-Zuordnung steht im
[PR #370](https://github.com/burckhju/trading-workspace/pull/370); der frühere
erfolgreiche Head f971d234 ist kein Ersatz für die neue Katalogqualifikation.

**Geschlossene Lücke:** Die drei Regeldateien müssen nicht erneut beschafft
werden. Ein Stückmaßstab ist für den eng gebundenen gettex-MUND/EUR-Call-Fall
belegt; historische Kontinuität bleibt im V2-Modus ausdrücklich angenommen.
Die Grenze des beobachteten Regelstands gilt für das aktuelle Verbraucher-
Kursereignis. Eine ältere vollständige Originaldatei darf separat die
Listing-Mitgliedschaft belegen, aber keinen frischen Verbraucherpreis ersetzen.

**Verbleibend im selben Auftrag:** geprüfte Lieferung und aktuelle P01-Owner-
Bindungen für die echte Listing-/Mapping-/Importvorschau sowie danach der
gespeicherte V2-Entscheid. Hier gibt es keinen interaktiven PC-Zugang und
keinen behaupteten DB-Previewfingerprint. Alte Paketkennungen ersetzen keine
aktuelle Listing-/KID-Revision. Der bestehende gettex-Pfad wurde schon im
22.11-Archiv vom Scheduler angesprochen und hatte zuvor Quotes gespeichert;
eine pauschale neue Providerfreigabe wird nicht erfunden. Aktuelle Konfiguration,
gemeinsamer Dateicache und ausreichende Frische sind eng am PC zu prüfen.
Kein neuer unveränderter Gesamt-, P02- oder Kandidatenexport ist nötig.

<a id="p01-listingeinheit-20261124"></a>
## Fortschreibung — Product-Anschluss für die aktuelle Listingeinheit, 24.11.2026

**Implemented:** Der [ergänzende Einheitenpfad](../reviews/P01_LISTING_UNIT_IMPLEMENTATION_2026-11-24.md)
ist in PR #370 als additive Product-Revision je Listing umgesetzt: vollständiger
lokaler Originaldateiscan, gebundene Regeloriginale, passive Vorschau, expliziter
Import mit Wiederholungs-/Konfliktschutz, Read-only-Diagnose und Weitergabe der
tatsächlichen gettex-Route an V2. KID und ergänzender Beleg bleiben getrennt
nachvollziehbar. Bekannte historische Sperren und B58 werden nicht verändert.
Die eigene Tabelle ersetzt die frühere Implementierungsskizze einer zusätzlichen
KID-Dokumentart; der fachliche Owner und Regelumfang bleiben gleich.
Lokal sind 216 betroffene Tests, Backend-Ruff/Black und mypy erfolgreich.
Die vier lokal übersprungenen PostgreSQL-Fälle wurden anschließend auf
Head f971d234 tatsächlich erfolgreich in der regulären CI ausgeführt:
6.444 Tests bestanden, 90,07% Coverage, Abschluss 24.11., 22:55:58 Uhr MEZ.
Die [Prüfnachweise](../reviews/P01_LISTING_UNIT_IMPLEMENTATION_2026-11-24.md#5-technische-qualifikation)
trennen lokale Läufe, diesen tatsächlichen CI-Stand und späteren neuen Code.
Der zusätzliche Review korrigiert den Vorrang dokumentierter Historie:
Ein bloß ungeeigneter ergänzender Listingbeleg bleibt als fehlende aktuelle
Einheit sichtbar und verdrängt keinen vollständig belegten Maßstab; echte
Produkt-/Währungskonflikte bleiben hart.
Die vorhandenen expliziten Persistenz-/End-to-End-Schemaguards erwarten nun 0061;
der Vorgänger 0060 bleibt ausdrücklich unzulässig. Die neue Tabelle wird ohne
Schutzausnahme in ihren dynamischen Bestandsprüfungen berücksichtigt.

**Damals fehlende Beschaffung, am 25.11. erledigt:** Die drei offiziellen
Börsen-PDFs wurden nach den dokumentierten HTTP403-Antworten vom Nutzer
bereitgestellt. Zusammen mit BSW sind sie nun als echtes Originalpaket
[qualifiziert](#p01-originalpaket-20261125); das feste Register ist gefüllt.
Keine erneute KID-Abfrage oder Depotinventur ist für diese Ursachenklärung nötig.

**Noch kein Observed für P01-V2:** Die am 24.11. belegte PC-Installation enthielt
diesen Anschluss noch nicht; die [Installation vom 25.11.](#p01-pc-installation-20261125)
schließt diese Lieferlücke. Konkrete Listing-/Mapping-/Importvorschau
und frischer gespeicherter Verbraucherentscheid bleiben Bestandteile desselben
[einzigen Auftrags](#naechster-schnitt). Technische Tests ersetzen diese
Betriebsabnahme nicht.

<a id="depotquellen-20261124"></a>
## Fortschreibung — Quellenkandidaten und konkreter P01-Datensatz, 24.11.2026

**Der einmalige Kandidatenexport ist ausgeführt und ausgewertet.** Der
[Readback von 20:33:55–20:33:58 Uhr MEZ](../reviews/DEPOT_SOURCE_COVERAGE_READBACK_2026-11-24.md)
belegt P01/P03/P04 als weiterhin offen und archivgebunden, dieselbe
Installation v1.5.54/9a5e59d… und vollständigen passiven Transport.
Alle drei haben keine ausgewählte Quotequelle, keine Mappingrouten und
leere gespeicherte Auswahlkandidaten; die V2-Heads bleiben `UNAVAILABLE`.
Die KID-Beschaffung ist jeweils erfolgreich. P01/P03 fehlt die ausdrücklich
belegte Preiseinheit; P04 benötigt zusätzlich Basiswert- und Kalenderklärung.

**Neue konkrete Quellenevidenz:** Eine vollständig gelesene offizielle
gettex-MUND-Datei enthält einen passenden positiven Bid und Ask für P01,
EUR, gemeinsame Quellenzeit 24.11., 18:57:23.707737 Uhr MEZ. Die Gesamtdatei
wurde ohne Übermittlung privater Produktkennungen abgerufen und mit dem
vorhandenen Parser einschließlich CRC geprüft. P03/P04 fehlen ausschließlich
in diesem Dateifenster. Der ältere P01-Treffer ist keine aktuelle V2-Abnahme
und noch nicht im PC-Datenbestand gespeichert. Der Dateiumfang von rund
657 MB macht Bandbreite und Taktung zu einer konkreten Betriebsbedingung.

**Genau ein nächster Auftrag:** [P01 über die vorhandenen Quellen- und
Produktowner für V2 versorgen](#naechster-schnitt). Für diese Ursachenklärung
ist kein erneuter Gesamt-, P02- oder Kandidatenexport erforderlich.

**Originalfrage abgeschlossen, 21:07 Uhr MEZ:** Nach ausdrücklicher Freigabe
wurde das offizielle P01-KID abgerufen und bytegleich zur PC-Revision
verifiziert. Alle drei Seiten enthalten keine ausdrückliche Stückpreisnotiz;
`unit=null` ist korrekt, kein Parserfix. Die
[ergänzende Quellenprüfung](../reviews/DEPOT_SOURCE_COVERAGE_READBACK_2026-11-24.md#gettex-listingeinheit)
belegt eine explizite gettex-Quote-Konvention auch für den Freiverkehr.
Zusammen mit Produktklasse und exaktem MUND/EUR-Datensatz ist damit ein
gesonderter aktueller Listing-Einheitenbeleg vorbereitet. Der
[anschließende Product-Anschluss](#p01-listingeinheit-20261124) ist inzwischen
implementiert. Die [Regeloriginalqualifikation vom 25.11.](#p01-originalpaket-20261125)
schließt die anschließende Dokumentbeschaffungslücke. Offen bleibt die
tatsächliche P01-Listing-/Mapping-/Verbraucherabnahme. Eine KID-Wiederholung
ist für die bereits geklärte Parserursache unnötig.

<a id="depotdiagnose-20261124"></a>
## Fortschreibung — P02-Ursache und gespeicherte V2-Teilabdeckung, 24.11.2026

**Der enge P02-Auftrag ist ausgewertet.** Das neue private Paket bindet
die archivierte Position, ihre ursprünglichen Bewertungsinputs und den
heutigen gespeicherten Quellenbestand eindeutig. Der
[Einzelnachweis](../reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md) belegt
die tatsächliche PC-Installation **v1.5.54/9a5e59d…**, Schema0060 und vier
gesunde laufende Dienste. Sammlung: **24.11., 18:23:08–18:23:10 Uhr MEZ**.

**Konkreter Fortschritt:** Der historische Unterbrechungsgrund lautet
`JPMORGAN_SNAPSHOT_TIMEOUT`. Der zuvor empfangene gespeicherte Quote war
bidlos; dessen ursprüngliche Rohpreis-/Normalisierungsursache bleibt
unbekannt. Die Gap-Erfassung kann einen gecachten Fehler wiedergeben und
ist kein sicherer ursprünglicher Netzwerkfehlerzeitpunkt. Auf derselben
gebundenen Route liegt inzwischen eine tatsächlich gespeicherte
V2-Bewertung vom **24.11., 18:21:41 Uhr MEZ** vor: `BELOW_ENTRY` /
`INDICATIVE_BID_BELOW_GROSS_ENTRY`, Bid vorhanden, Empfangsalter **10,456 s**.

**Verbleibende fachliche Grenze:** `ORIGINAL_MARKET_STATUS_NOT_DELIVERED`
belegt den fehlenden Originalstatus, aber keine neue V2-Preisunterbrechung.
Original-Bidzeit mit Datum/Zeitzone, passender Original-OPEN-Status und
seine zeitliche Geltung bleiben für B58 unbelegt. Der Einzelread enthält
keine neue Gesamtinventur, keine vollständige Verlaufshistorie und keine
neuen Produktfrist-/B06-/Zustellbelege. Aus der alten Vierer-Matrix wird
keine heutige „1/4“-Abdeckungsquote abgeleitet.

**Technische Qualifikation getrennt:** Die vier regulären PR-Prüfungen für
`41a0cf80b1f0702d3322bcf268ed83da8cf84de2` sind erfolgreich abgeschlossen
([CI-Belege](../reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md#6-codequalifikation-und-weiterführung)).
Das betrifft den noch offenen Diagnose-/Resolverfix, der auf diesem PC
nicht installiert ist. Die neue Preisbeobachtung wird ihm nicht
zugeschrieben. Der heutige Dokumentationsnachtrag ändert keinen Anwendungscode.

**Genau ein nächster Auftrag:** [Eine weitere tatsächlich offene Position
über die bestehenden Quellen- und Produktowner versorgen](#naechster-schnitt).
Die damals noch offenen Kandidatenfragen für P01/P03/P04 sind durch den
[späteren Read von 20:33 Uhr](#depotquellen-20261124) beantwortet; P01 ist
nach der zusätzlichen gettex-Probe der konkrete nächste Versorgungsfall.
Eine erneute P02-Sammlung ist für den abgeschlossenen engen Befund unnötig.

**Fortsetzung desselben Auftrags am 24.11.:** Der
[gezielte Quellenkandidatenread](../technical/ISSUER_MONITORING_OPERATIONS.md#gezielter-quellenkandidatenread)
mit `--source-coverage-from` ist implementiert, erfolgreich auf dem PC
ausgeführt und ausgewertet. Der
[Umsetzungsnachweis](../reviews/DEPOT_SOURCE_COVERAGE_COLLECTOR_2026-11-24.md)
bewahrt technische Qualifikation und den korrigierten CI-Importsortierfehler;
der [Betriebsread](../reviews/DEPOT_SOURCE_COVERAGE_READBACK_2026-11-24.md)
belegt die tatsächlichen Routen-/Produktlücken. Der eine Versorgungsauftrag
wird auf P01 konkretisiert, statt denselben Export erneut anzufordern.

<details>
<summary>Readback und P02-Vorbereitung vom 20.–23.11.2026 — damalige Arbeitsstände</summary>

Die folgenden datierten Texte bleiben als Historie erhalten. Die damals
noch fehlende enge P02-Ergänzung liegt seit dem 24.11. vor; maßgeblich sind
die Fortschreibung oben und der eine aktuelle Auftrag unten.

<a id="depotdiagnose-20261122"></a>
## Fortschreibung — tatsächliche Depotversorgung, 22.11.2026

**Diagnoseschnitt abgeschlossen:** Der Nutzer hat den vorbereiteten Collector
auf dem bestehenden PC ausgeführt und das vollständige private Archiv
bereitgestellt. Der [belegte Readback](../reviews/DEPOT_DATA_READBACK_2026-11-22.md)
umfasst alle vier offenen Positionen, sämtliche sechs Pflichtreader je
Position, Runtime/Inventar/Refresh vor und nach sowie den tatsächlichen
Installations- und Schemastand. Die frühere Zugangslücke für diesen
Verbraucherbefund ist geschlossen. Privater Direktzugriff bleibt weiterhin
nicht vorhanden; Rohdateien bleiben außerhalb des Repositories.

**Jetzt beobachtet:** v1.5.52 / `c7db441…`, Schema `20261118_0060`, vier
laufende gesunde Dienste. Readback **22.11.2026, 20:50:41–20:50:45 Uhr MEZ**;
letzter regulärer V2-Zyklus **20:44:54–20:45:35 Uhr MEZ**. V2-Einstand und
Produktfrist jeweils vier ausgewertete Positionen, vier Datenprobleme,
null technische Positionsfehler. Alle 30 Diagnose-GETs erfolgreich;
kein global atomarer Snapshot. Ältere gespeicherte Assessmentzeiten sind
mit der belegten Deduplizierung unveränderter Eingänge vereinbar.

**Fortschritt am Datenbestand:** Käufe, historische Kaufwährungen und
Restmengenbasis sind vierfach vorhanden. Produktende und Zahlung sind bei
allen vier Fristassessments getrennt; der frühere falsche Datumswiderspruch
fehlt. Das belegt Verbraucherwirkung, nicht die vollständige private
Parser-/Originalupgrade-Idempotenz. Die Datenversorgung bleibt unvollständig:
drei unbestätigte Kursrouten, eine bestätigte JPMorgan-Route ohne verwendbaren
Bid, zusätzliche Einheits-/Basiswert-/Kalenderlücken sowie vier fehlende
Exitlisting-/Letzthandelstagsbelege. B04/B57 bleibt deaktiviert; strenge
B58-Inputs und B06-Grundevidenz/Verarbeitung sind gesondert offen.

**Abgeschlossen ist die vollständige Verbraucher-Ursachenmatrix, keine
fachliche Depotabnahme.** Die konkrete Ursache des fehlenden Bids und der gemeldeten Unterbrechung
ist in den vorhandenen Antwortprojektionen noch nicht vollständig sichtbar.
Der bereits gespeicherte Journal-/Assessmentkontext ist genau als
fehlender Teilbeleg benannt. Der [einzige nächste Ownerauftrag](#naechster-schnitt)
löst diese eng abgegrenzte P02-Ursache auf und qualifiziert die entsprechende
Korrektur; ein weiterer unveränderter Gesamtcollector wird nicht verlangt.

**Fortsetzung desselben Auftrags, 22.11.2026:** Die Fehlerweitergabe im
Resolver ist im Arbeitsbranch korrigiert: Bei gültiger Qualität ohne Bid
und ohne Referenzpreis bleibt `BID_MISSING` sichtbar; Abruffehler, Retention,
Providerhinweis und Zeitqualität werden getrennt bis zur API weitergegeben.
Ungültige Qualität bleibt ein Fehler. Der bestehende Collector besitzt
einen gezielten Modus `--source-gap-from … --position-label P02`, der die
Bindung aus dem gelieferten Archiv übernimmt und ausschließlich vorhandene
Journal-/Assessmentdaten liest. Die [Umsetzungs- und Prüfbelege](../reviews/DEPOT_DATA_READBACK_2026-11-22.md#p02-fortsetzung-20261122)
trennen Codequalifikation, den noch benötigten PC-Read und eine mögliche
spätere Preisversorgung. Ein App-Update ist für diesen Export nicht nötig;
der Fix ist damit noch nicht auf dem PC installiert. Der Gesamtauftrag
bleibt bis zum gebundenen Originalgrund und seiner Auswertung offen.

**Auslieferungsabgleich, 23.11.2026:** Der erste enge Nutzeraufruf lief gegen
eine alte lokale Datei mit ausschließlich `--base` und endete vor jeder
Datensammlung. Die geprüfte neue Fassung wird bytegleich unter einem
eindeutigen Downloadnamen bereitgestellt; kein App-Update erforderlich.
Die CI des veröffentlichten Fixes hat außerdem genau ein veraltetes
synthetisches Browserfixture nachgewiesen: sechs Attempts benötigen die
drei additiven Diagnosefelder. Diese 18 erwarteten Werte wurden anhand
des vollständigen CI-Diffs ergänzt und gegen das gesamte tatsächliche
CI-Ergebnis geprüft, ohne die Prüfung abzuschwächen.
[Nachweis und genaue CI-Grenzen](../reviews/DEPOT_DATA_READBACK_2026-11-22.md#p02-auslieferungsabgleich-20261123).
Der eine aktuelle Auftrag bleibt der gebundene P02-Journalread und seine
Auswertung; eine tatsächliche neue Bidversorgung ist weiterhin unbelegt.

<details>
<summary>Vorbereitung und Quellenanalyse vom 20./21.11.2026 — damaliger Stand</summary>

Die folgenden datierten Texte erhalten die damalige Diagnosevorbereitung
und Anbieterrecherche. Aussagen über noch fehlenden PC-Readback und den
seinerzeit nächsten Auftrag sind durch den Nachtrag vom 22.11. überholt.

<a id="depotdiagnose-20261121"></a>
## Fortsetzung des nächsten Auftrags — passive PC-Diagnose, 21.11.2026

Der Nutzerauftrag „Nächster Schritt“ setzt die bereits priorisierte
[vollständige lesende Verbraucherdiagnose](#naechster-schnitt) fort.
Die bestehende PC-Installation und ihre Datenbank sind in der bereitgestellten
Arbeitsumgebung nicht zugänglich; ein neuer PC-Readback liegt nicht vor.
Main wurde auf `febeb922…` / `VERSION=1.5.53` fortgeschrieben. Die
benötigten Backendreader und ihre Responseverträge sind gegenüber dem
geprüften Produktstand unverändert. [#371](https://github.com/burckhju/trading-workspace/pull/371)
belegt die Bereitstellung von v1.5.53, [#372](https://github.com/burckhju/trading-workspace/pull/372)
die Oberflächenintegration; beide Beschreibungen und Diskussionen enthalten
keinen neueren privaten Installations-, Zyklus- oder Abdeckungsbeleg.

**Konkreter Fortschritt:** Der vorbereitete Abruf wird als einzelne
[herunterladbare Pythondatei](../../scripts/collect-depot-data-supply.py)
mit privatem Diagnosearchiv bereitgestellt. Der bisherige Aufruf
`trading-workspace status` ist aus diesem Ablauf entfernt: Er kann über den
Deploymentvalidator Lock-/Wartungsdateien schreiben und einen
Validatorcontainer starten. Stattdessen werden nur gezielte Git-/State-/
Container-/Imagebelege vor und nach der Sammlung gelesen. Ein ausdrücklicher
READ-ONLY-SELECT über die konfigurierte Backend-Datenbank ergänzt den
bislang fehlenden tatsächlichen Schemastand. Der fachliche GET-Pythonteil
mit vollständigem Inventar und sechs Readern je Position bleibt bytegleich.
[Ausführung und Nachweisgrenzen](../technical/ISSUER_MONITORING_OPERATIONS.md#lesende-depot-datenversorgungsdiagnose).

**Qualifikation des Helfers:** 19 isolierte Tests, gezieltes Black-/Ruff-Gate
und Syntaxprüfung für den Host ab Python 3.10 erfolgreich. Die Tests prüfen
unter anderem erlaubte Leseoperationen, private Ausgaben, falsche
Installationsbindungen, unvollständige Readerantworten und den
READ-ONLY-Schemaread; sie ersetzen keinen PC-Lauf.
[Prüfbeleg](../reviews/DEPOT_DATA_SUPPLY_2026-11-20.md#8-prüfung-dieser-dokumentation).

**Verbleibend:** einmalige Ausführung auf dem bestehenden PC und Auswertung
des privaten Archivs; erst daraus folgen positionsgenaue Gründe und
beurteilbare Abdeckung. Der Helfer verbessert die Durchführbarkeit und
Integrität der Diagnose, nicht bereits die Datenversorgung einer Position.
Keine neue Quellen-/Regelfreigabe oder Depotabnahme. Der einzige nächste
Auftrag unten bleibt maßgeblich; seine Abnahmekriterien werden durch den
vorbereiteten Collector noch nicht als erfüllt geführt.

<a id="datenversorgung-20261120"></a>
## Aktuelle Fortschreibung — Datenversorgung, 20.11.2026

**Priorität dieses Auftrags ist die geeignete Versorgung der tatsächlichen
Depotpositionen.** Die Softwareprüfung ist an
`c7db441de36297a98d47cdf28c64b4e5d9994692` / `v1.5.52` gebunden.
Der neuere Main `6c0f9160b91bee4c6c45849c9c47d4c4b5a3bf56`
integriert mit #369 ausschließlich die hier erhaltene Dokumentkonsolidierung;
Anwendungscode und Version sind gegenüber dieser Produktbasis unverändert.
Neue Aussagen trennen Softwarestand, Dokumentstand und beobachteten PC-Betrieb. Der [Datenversorgungsnachweis](../reviews/DEPOT_DATA_SUPPLY_2026-11-20.md)
enthält Datenvertrag, vollständige Consumerketten, Fehlerklassen, aktuelle
Primärquellen und fünf Versorgungsszenarien. Er führt keinen Aufgabenstatus.

**Tatsächlicher Fortschritt:** Anforderungen und Beschaffungswege sind
anhand von Quellen, Code und öffentlichen Betriebsbelegen bis zum Verbraucher abgeglichen. Der am
19.11.2026 in #368 veröffentlichte neuere vollständige Readback umfasst vier
damals offene Positionen unter v1.5.51/V2, jeweils vier Einstands-/Fristdatenprobleme.
Sein Rohdiagnosezeitpunkt ist nicht veröffentlicht; technische Fehlerfreiheit
ist gesondert im früheren Zyklus belegt. Er ergänzt den zeitlich
genau belegten früheren Sechserzyklus aus #367. Zahlungstag/Produktende und
Kalender-HTTP-403 sind konkrete Ursachen; die Datumsreparatur und ein enger
Kalenderoriginalimport sind mit v1.5.52 ausgeliefert. Die Wirkung auf dem
PC ist noch nicht belegt.

**Verbleibend:** aktuelle positionsgenaue Zuordnung der Fehler, fehlende
Kursrouten/Stückmaßstäbe, eine falsche Basiswertbindung, historische
Währungs-/Skalen-/Tradebelege, Exitwahl/letzter Handelstag/Kalenderjahre und
Produktschluss; strenge B58-Originalstatusversorgung sowie B06-/F207-2- und
F207-5-Reste. Der tatsächliche Broker und ein berechtigter geeigneter
Feedzugang sind nicht festgestellt. ARIVA-Schema 0.6.26 wurde tatsächlich
gelesen; darin ist keine eigene Statuszeit ausgewiesen. Keine Beschaffung,
Providerfreigabe, Regeländerung oder aktuelle Depotabnahme erfolgte.

Die maßgeblichen Teilfähigkeitsfelder unten sind entsprechend fortgeschrieben.
**Genau nächster Auftrag:** [vollständige lesende Verbraucherdiagnose](#naechster-schnitt)
mit automatischer Inventur über den vorhandenen Coverage-Reader, konkreten
Gründen je Position/Regel und privatem Rohbeleg. Runtimezähler allein erfüllen
die Abnahme nicht. Die historischen Aufträge unten bleiben ausdrücklich
historische Nachweise.

**Ergänzung zur Mehrquellenidee, 20.11.2026:** Die bereitgestellten
Portalbeispiele und aktuelle Primärquellen belegen einen konkreten weiteren
Versorgungsansatz. Öffentliche geeignete Quellen vorrangig prüfen;
ein kostenpflichtiger Feed ist keine Vorbedingung. Vorhandener Refresh
liest bereits mehrere verifizierte Routen, der Positionsowner hat aber
keine Auswahl „aktuellste“ oder „zwei identisch“ und keinen automatischen
Wechsel bei Ausfall. [Befunde und vorgeschlagene Auswahlrichtlinie](../reviews/DEPOT_DATA_SUPPLY_2026-11-20.md#webquellen-mehrfachpruefung)
trennen Preisart/Listing/Zeit/Herkunft, Zugangsrechte und V2-/B58-Grenzen.
Onvista verlangt Zustimmung für automatisierte Abrufe. Neue Adapter,
Rangfolge, Vergleichstoleranzen und Ersatzquellen sind **Analysis**, nicht
implementiert oder freigegeben. Der bestehende nächste Diagnoseschnitt
erfasst diese Möglichkeiten je tatsächlicher Position mit; keine zweite
aktuelle Aufgabenliste und keine neue Provideraktivierung.

**Quellen- und Kostenprüfung der neun Emittenten, 20.11.2026:**
Die [neue Quellenübersicht](../reviews/ISSUER_QUOTE_SOURCE_ACCESS_2026-11-20.md)
prüft DZ, BNP, HSBC, JPM, UniCredit, UBS, Vontobel, SG Effekten und Morgan
Stanley anhand aktueller Primärunterlagen. Kostenloser Sicht-/Exportzugang,
private Kopien, ausdrücklich genehmigungspflichtige Abrufe und offene
Automationskonditionen sind getrennt. gettex liefert einen dokumentierten
kostenlosen Dateiweg für BNP/HSBC/UniCredit; Stuttgart dokumentiert
kostenlose Downloads mit noch zu klärendem Dauerabrufumfang. TAI-PAN nennt
49 EUR/Monat API plus 29 EUR/Monat Global; tatsächliche ISIN-/Listingdeckung,
Gesamtpreis, Speicherung und Instrumentstatus sind nicht bestätigt.
Der Bericht trennt die plausible Annahme einer angezeigten Bid-Zeit von
belegter Originalzeit und weist die übrigen B58-Bedingungen ausdrücklich
aus. **Fortschritt:** Beschaffungsoptionen und Kosten konkreter belegt.
**Verbleibend:** tatsächliche Verbraucher-/Positionsprobe, Rechte-/Feldvertrag
und gezielte Integration. **Arbeitsstatus: Analysis** für neue Quellen und
Auswahlrichtlinie; keine neue Providerfreigabe. Der einzige nächste
lesende Diagnoseschnitt und seine Abnahmekriterien bleiben maßgeblich.

</details>

</details>

<a id="aktueller-stand"></a>
## Aktuelle Einstiegssicht — 24.11.2026

**Der Gesamtbacklog bleibt offen.** Alle ursprünglichen M0–M11-Zusagen
sind weiterhin vollständig [zugeordnet](#originalzuordnung). Erneut gelesener
Main ist `9a5e59dac3bb219cbc40641e62e75871eb2ed131` / `VERSION=1.5.54`.
Die relevanten Backendreader bleiben an die unveränderte Produktbasis
`c7db441de36297a98d47cdf28c64b4e5d9994692` gebunden. Genau diese Basis ist
unverändert im aktuellen Main enthalten. **v1.5.54 ist durch den privaten
Read vom 24.11. auf dem PC installiert belegt.** Release-/Main-/PC-Stand
bleiben getrennt; ältere CI-Nachweise gelten nur für ihre jeweiligen Commits.

**PC-Lieferumfang dieser Planung:** [PR #369](https://github.com/burckhju/trading-workspace/pull/369) wurde am **20.11.2026 um 15:01:46 Uhr MEZ** als `6c0f9160b91bee4c6c45849c9c47d4c4b5a3bf56` gemergt. Der reine [Bereitstellungsrelease v1.5.53](../releases/V1.5.53-PLANNING-PC-DELIVERY.md) macht diesen Dokumentstand zusammen mit dem unveränderten Produktumfang v1.5.52 über den vorhandenen PC-Updateweg lieferbar. Die konkreten PR-/Main-Prüfungen und der endgültige unveränderliche Tag-Commit werden im Release-PR protokolliert. Dieser Lieferverweis ergänzt den datierten Audit; er ändert keine Teilfähigkeitsbewertung und belegt keine PC-Installation oder fachliche Wirkung. Der [eine nächste Fachauftrag](#naechster-schnitt) gilt auch nach einem Update auf den einschließenden Folgerelease.

**Zusätzlich abgeschlossen seit der Erstprüfung:** Die [Trennung von Produktende und Zahlungstag, erneute Auswertung gespeicherter Originale und der enge lokale XSTU-2026-Originalimport](#market-data-evidence) sind implementiert, qualifiziert, integriert und mit v1.5.52 ausgeliefert. Die früheren Lieferreste für #368 sind damit geschlossen. Ein bereitstehender Importweg belegt keinen tatsächlich ausgeführten Import; der neue private Readback belegt die getrennten Datumsrollen am Verbraucher. Die vollständige Originalupgrade-/Importabnahme bleibt davon getrennt.

**Zuletzt belegter Betrieb ist v1.5.54:** Der
[Quellenkandidatenread vom 24.11., 20:33 Uhr](../reviews/DEPOT_SOURCE_COVERAGE_READBACK_2026-11-24.md)
bestätigt Installation, Schema, gesunde Dienste und drei offene, weiterhin
quellen-/produktblockierte Positionen. Der frühere
[P02-Read](../reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md) belegt seinen
gespeicherten V2-Entscheid mit Bid am selben Tag um 18:21 Uhr. Die letzte vollständige Inventur und Zyklusdiagnose stammen vom
[22.11.](../reviews/DEPOT_DATA_READBACK_2026-11-22.md): damals vier offene
Positionen, beide Prüfpfade mit 4/4 Datenproblemen und null technischen
Positionsfehlern. Historische Sechser-/Viererbefunde und der neue Einzelread
bleiben eigene Zeit-/Mengenschnitte ([Betriebsevidenz](#betriebsnachweis)).

**Bisherige Teilabschlüsse bleiben erhalten:** Persistente [feste Chart-Watchlist](#pb-012-watchlist) mit S&P 500 und 30 ETFs; [Journal](#pb-019-journal), [Evidence](#pb-019-materialization), [Lessons](#pb-019-lessons) und [historische Korrekturen](#pb-018-currentness); [Bruttoauswertungen](#pb-019-performance-evaluations), [vier Basisstatistiken](#pb-019-performance-statistics) und [Verkaufsbeitragsgrafik](#pb-019-performance-dashboards); [konkrete Kandidaten-Governance mit gesonderter Aktivierung und Rückkehr](#pb-020-candidate-family). Die zugehörigen Funktionspfade sind gegenüber der Produktbasis `c7db441…` unverändert; die genannten Regressionsergebnisse sind ausschließlich an diese Produktbasis gebunden. Ihre Implementierung wird nicht erneut eingeplant; offene Fachabnahmen und reale Quellenabdeckung bleiben getrennt.

**Wesentliche Reste:** P02 hat einen konkretisierten historischen Gapgrund und einen jüngeren auswertbaren V2-Entscheid. P01/P03/P04 sind inzwischen aktuell gebunden und gelesen: keine Mappingrouten/Kandidaten, erfolgreiche KID-Beschaffung ohne Preiseinheit; P04 zusätzlich Basiswert-/Kalenderlücke. Ein P01-gettex-Bid ist in einer getrennten Originaldateiprobe belegt, noch nicht als aktueller PC-Input. Persönliche Exitwahl, letzter Handelstag, Produktschluss, strenge Originalkurs-/Statusbelege und B06-Grundevidenz bleiben eigenständige Voraussetzungen. Der allgemeine Watchlistumfang, Scanner, Marktbreite, Produktscore, Produktwechsel sowie weitergehende Lern-, Performance- und Modellanforderungen bleiben mit konkreten Entscheidungs-, Implementierungs- oder Abnahmeresten erhalten. Die strenge B58-Versorgung und übrigen B-/F207-Umfänge werden nicht durch die indikative Alternative geschlossen.

**Genau ein nächster Auftrag:** [P01 für V2 versorgen](#naechster-schnitt).
Die Quellenkandidatenfrage ist beantwortet; jetzt die belegte gettex-Route
über Listing/Mapping anbinden und die Preiseinheit am Original qualifizieren.
Anschließend den ausreichend frischen tatsächlichen V2-Verbraucherinput prüfen. Das Ergebnis ist eine zusätzliche
beurteilbare Position oder ein exakt belegter verbleibender Daten-/
Zugangsblocker; neue Provider- und Kostenentscheidungen bleiben gesondert.

## Pflegevertrag und Statusbedeutung

Nur die **Arbeitsstatus-Felder der aktuellen Teilfähigkeitstabellen** sind maßgeblich. PB-001 bis PB-020 bleiben Container ohne pauschalen Gesamtstatus; unnummerierte Fähigkeiten bleiben unnummeriert. Beschreibende HTML-Anker sind Sprungziele und keine neuen Kennungen. Einstiegssicht, Originalzuordnung, Roadmap, Katalog und Traceability leiten sich von diesen Tabellen ab.

Das vorhandene [Lifecycle-Modell](../technical/FEATURE_LIFECYCLE.md) bleibt maßgeblich: `Idea → Analysis → Specified → Approved for Build → In Development → Technical Review → Business Review → Accepted → Released → Observed`. Ein Feld darf ausdrücklich verschiedene **abgegrenzte Teilumfänge** nennen: einen historisch abgenommenen und ausgelieferten Umfang (`Released`), eine noch zu klärende Erweiterung (`Analysis`) oder eine ausstehende fachliche Prüfung (`Business Review`). `Observed` ist auf den tatsächlich beobachteten Betrieb begrenzt. Historische `Done`-/`Accepted`-/RC-Freigaben behalten ihren damals dokumentierten Geltungsumfang.

Die in Phase 9/10 geforderte **datierte, verantwortete Abnahme** wird weder durch CI noch durch einen Tag ersetzt. Für neu geprüfte Teilumfänge ohne diesen Beleg bleibt `Business Review` beziehungsweise die fehlende Abnahme ausdrücklich offen. Ihre nachgewiesene Implementierung, technische Qualifikation und tatsächlich erfolgte Auslieferung werden in den getrennten Feldern abgeschlossen; die fehlende Abnahme ist eine **Lifecycle-Nachweislücke**, kein Anlass zur Neuimplementierung. Historische Freigaben werden nicht zurückgenommen oder auf spätere Erweiterungen ausgedehnt. Dieser Audit ändert keine Statusdefinition oder Abnahmeregel.

Die Tabellen trennen Implementierung, Tests, fachliche Abnahme, Auslieferung, Betrieb und Restarbeit. **Abgeschlossener Teilumfang** bedeutet den dort beschriebenen erledigten Arbeitsumfang, keinen pauschalen Meilensteinabschluss. Die **Befundklasse** unterscheidet fehlende, unvollständige, vorhandene aber unzureichend nachgewiesene, daten-/entscheidungsblockierte und belegbar abgeschlossene Teile. Jeder offene Rest folgt der Kette **Lücke → erwartetes Benutzerergebnis → bestehende zuständige Komponente → Voraussetzung → überprüfbares Abschlusskriterium**. Erledigte Implementierung wird nicht erneut eingeplant.

Die Erstprüfung galt dem Produktcommit 254f0bbd… / v1.5.51. Für diese Fortschreibung wurden das gesamte Main-Delta und seine betroffenen Verarbeitungspfade geprüft; unveränderte Teilbäume behalten ihren ursprünglichen Quellbefund und erhalten den neuen Main-Regressionsbezug. Die fachliche Bestandsprüfung gilt für c7db441… / v1.5.52, soweit ein Beleg ausdrücklich einen anderen Commit nennt. Die anschließende [P02-Fortsetzung](../reviews/DEPOT_DATA_READBACK_2026-11-22.md#p02-fortsetzung-20261122) ergänzt im Arbeitsbranch den engen Resolver-/Diagnosefix samt eigenem Qualifikationsbezug; dies ist kein bereits installierter PC-Stand. Relative Code-/Testlinks zeigen den jeweiligen Branchstand. Historische Nachträge stehen hinter ausdrücklich bezeichneten Aufklappbereichen; dortige Wörter wie „aktuell“, „nächster“ oder „noch offen“ gelten ausschließlich zum damaligen Datum. Die einzige aktuelle Handlungsanweisung steht unter [Nächster Auftrag](#naechster-schnitt).

## Orientierung und Priorisierung

Die [acht dauerhaften Planungssichten und drei Querschnittsthemen](MODULE_AND_FEATURE_CATALOG.md#planungssichten) sind keine neuen Paketgrenzen. Die [Lieferziele A–D](../foundation/ROADMAP.md#lieferziele) sind keine starre Reihenfolge. **Aktuelle Priorität, am 24.11.2026 fortgeschrieben: Datenversorgung für verlässliche Depotüberwachung in A.** Der frühere Fokus **B: Abschluss/Journal/Lernen** und **C: belastbare Performance** bleibt als ursprüngliches Lieferziel erhalten; die dortigen Daten- und Definitionslücken sind im neuen Versorgungsnachweis ausdrücklich ausgewiesen. D verwendet bestehende Kandidaten-Governance statt Neubau. Governance und Betrieb begleiten alle Ziele. Die positionsweise Verbraucherdiagnose ist seit dem 22.11. ausgewertet; getrennte Produktende-/Zahlungsrollen belegen die begrenzte Verbraucherwirkung des #368-Fixes. Offen bleiben die private Originalupgrade-/Kalenderimport-Detailabnahme und konkrete Datenversorgung. Der enge P02-Read ist am 24.11. ausgewertet; ein gespeicherter V2-Entscheid mit Bid ist belegt. Der spätere Quellenkandidatenread bestätigt P01/P03/P04 als offen und konkret quellen-/produktblockiert; ein offizieller gettex-Dateitreffer macht P01 zum belegten nächsten Versorgungsfall beim bestehenden Owner. Erfolgreicher Runnerbetrieb mit Datenwarnungen ist keine fachliche Positionsabdeckung.

P0–P3 bleiben verwendbar. Weder eine fehlende Betriebsabnahme noch eine offene Umfangsentscheidung erzeugt einen pauschalen Rücksprung aller Implementierungen. Ein enger V1-Ausschluss entfernt keine ursprüngliche Anforderung; dafür wäre eine ausdrückliche datierte Produktentscheidung nötig.

<a id="originalzuordnung"></a>
## Originalzuordnung M0–M11

Vergleichsbasis ist die [unveränderte Roadmap vom 2026-07-22](../foundation/archive/ROADMAP_2026-07-22.md). Die folgenden **63 Inhaltsziel-Vorkommen** werden wortgetreu referenziert; dies ist eine Aussage über Rückverfolgbarkeit, nicht über Produktfertigstellung. Gleichartige ursprüngliche Vorkommen (Scanner, Produktscore) verweisen auf denselben Eintrag. Die Meilenstein-Ziel-/Ergebnisformulierungen bleiben zusätzlich in der Baseline erhalten; weder historische Versionsnamen noch heutige Tags erklären sie pauschal für erfüllt.

<a id="original-m0"></a>
### M0

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Repositorystruktur | [Repositorystruktur](#pb-004-repository) |
| Dokumentation | [Dokumentation und Spezifikationsführung](#pb-004-documentation) |
| Spezifikationen | [Projektweite Spezifikationen](#pb-004-specifications) |
| Terminologie | [Terminologie](#pb-004-terminology) |
| Architektur | [Fachliche Domain Map und Architektur](#pb-001-domain) |
| Entwicklungsstandards | [Entwicklungsstandards und Governance-Baselines](#pb-004-standards) |

<a id="original-m1"></a>
### M1

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Basiswerte | [Basiswerte, Listings und Identitäten im Backend](#pb-006-underlying) |
| Börsen | [Börsen und Handelsplätze](#pb-009-venues) |
| Emittenten | [Emittenten](#pb-010-issuers) |
| Instrumente | [Instrumente und Optionsscheine](#pb-011-warrants) |
| Optionsscheine | [Instrumente und Optionsscheine](#pb-011-warrants) |
| Datenprovider | [Datenprovider und benutzerverwaltete Konfiguration](#provider-configuration) |

<a id="original-m2"></a>
### M2

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Marktübersicht | [Marktübersicht](#pb-013-overview) |
| Scanner | [Scanner und Scanner-Modell](#pb-012-scanner) |
| Marktbreite | [Marktbreite](#pb-013-breadth) |
| Sektoren | [Sektoren und Referenzen](#pb-013-sectors) |
| Watchlist | [Watchlist](#pb-012-watchlist) |
| Kandidaten | [Kandidatenqualifikation](#pb-012-candidate) |

<a id="original-m3"></a>
### M3

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Analyse | [Reproduzierbare Analyse und Marktmodell](#pb-013-analysis) |
| Einstieg | [Einstieg planen](#pb-014-entry) |
| Stopstrategie | [Stopstrategie im TradePlan](#pb-014-stop) |
| Kursziele | [Kursziele im TradePlan](#pb-014-targets) |
| Risiko | [Risikoannahmen im TradePlan](#pb-014-risk) |
| Annahmen | [Annahmen, Freigabe und Herkunft des Plans](#pb-014-assumptions) |

<a id="original-m4"></a>
### M4

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Produktsuche | [Produktsuche und Suchuniversum](#pb-015-search) |
| Produktvergleich | [Produktvergleich und bewusste Auswahl](#pb-015-comparison) |
| Produktscore | [Produktscore und fachliche Modellfamilie](#pb-015-score) |
| Produktwechsel | [Produktwechsel](#pb-017-product-change) |

<a id="original-m5"></a>
### M5

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Trade eröffnen | [Trade eröffnen und tatsächliche Käufe erfassen](#pb-016-opening) |
| Depot | [Depot und abgeleitete offene Positionen](#pb-016-positions) |
| Stopmanagement | [Stop- und Zielmanagement](#pb-017-stop) |
| Teilverkauf | [Teilverkäufe](#pb-017-partial) |
| Trade schließen | [Vollverkauf und Abschluss](#pb-017-close) |
| Event-Historie | [Event-Historie und historische Korrekturen](#pb-017-history) |

<a id="original-m6"></a>
### M6

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Nachbeobachtung | [Zulässige Nachbeobachtung](#pb-018-observation) |
| Virtuelle Weiterführung | [Virtuelle Weiterführung](#pb-018-virtual) |
| Exit Review | [Exit Review und Handoff](#pb-018-review) |
| Vergleich tatsächlicher und virtueller Ausstiege | [Vergleich tatsächlicher und virtueller Ausstiege](#pb-018-exit-comparison) |

<a id="original-m7"></a>
### M7

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Journal | [Journalentwurf und Journalabschluss](#pb-019-journal) |
| Regelabweichungen | [Regelabweichungen dokumentieren](#pb-019-deviations) |
| Lessons Learned | [Belegte Lessons Learned](#pb-019-lessons) |
| Entscheidungsbewertung | [Entscheidungsbewertung getrennt vom Ergebnis](#pb-019-decision-quality) |

<a id="original-m8"></a>
### M8

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Performancekennzahlen | [Performancekennzahlen](#pb-019-performance-metrics) |
| Statistiken | [Tradeübergreifende Statistiken](#pb-019-performance-statistics) |
| Dashboards | [Performance-Dashboards](#pb-019-performance-dashboards) |
| Auswertungen | [Perioden- und Tradeauswertungen](#pb-019-performance-evaluations) |

<a id="original-m9"></a>
### M9

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Marktmodell | [Reproduzierbare Analyse und Marktmodell](#pb-013-analysis) |
| Scanner | [Scanner und Scanner-Modell](#pb-012-scanner) |
| Stopmodell | [Stopmodell](#pb-020-stop-model) |
| Zielmodell | [Zielmodell](#pb-020-target-model) |
| Produktscore | [Produktscore und fachliche Modellfamilie](#pb-015-score) |
| Trade Assistant | [Trade Assistant](#pb-020-assistant) |
| Nachbeobachtungsmodell | [Nachbeobachtungsmodell](#pb-020-observation-model) |

<a id="original-m10"></a>
### M10

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Erinnerungen | [Erinnerungen](#reminders) |
| Benachrichtigungen | [Benachrichtigungen und Zustellzustände](#notification-delivery) |
| Regelüberwachung | [Regelüberwachung und fachliche Alerts](#monitoring-rules) |
| Datenaktualisierung | [Datenaktualisierung und Schedulerzustände](#market-data-refresh) |
| Modellüberwachung | [Modellüberwachung](#model-monitoring) |

<a id="original-m11"></a>
### M11

| Ursprüngliches Inhaltsziel | Maßgebliche Teilfähigkeit |
|---|---|
| Performanceoptimierung | [Performanceoptimierung](#operations-optimization) |
| Stabilität | [Stabilität und sichere Betriebsgrenzen](#operations-stability) |
| Regressionstests | [Regressionstests](#operations-regression) |
| Dokumentationsreview | [Dokumentation und Spezifikationsführung](#pb-004-documentation) |
| Releasevorbereitung | [Releasevorbereitung und Softwarestand](#operations-release) |

<a id="nachweisregister"></a>
## Nachweisregister und tatsächlich durchgeführte Prüfung

**Fortschreibung vom 20.11.2026, ab 13:46 Uhr MEZ (12:46 UTC), erhalten aus #369:** Geprüfte Produktbasis war zu diesem Zeitpunkt `main` / `c7db441de36297a98d47cdf28c64b4e5d9994692` / veröffentlichter Softwaretag `v1.5.52`, Tree `e0c62e8ce82aa8bf1d4b9f247ae05f0b12675b22`. Der vollständige Checkout und die GitHub-Nachweise wurden gegenüber dem vorherigen Stand abgeglichen. `VERSION` und Backend-/Frontend-Versionen gehören zu dieser Produktbasis. Die ursprüngliche Prüfung vom 19.11.2026 und ihre damaligen Main-/PR-/Betriebsbelege bleiben historische Nachweise ihres jeweiligen Umfangs.

Repository-Wurzel und Dokumentbereiche enthalten keine zusätzliche `AGENTS.md`; PROJECT, Entwicklungsanleitung, Feature Lifecycle und Dokumentations-Konsistenzcheckliste wurden berücksichtigt. Die ursprüngliche Roadmap bleibt unverändert, Git-Blob `919ed7570580b1d883a409f864ed15747fbfda3e`. Weder die Fortschreibung noch erfolgreiche CI erzeugen eine neue fachliche Abnahme.

| Aktueller Nachweis | Erneut gelesener Befund | Aussagegrenze |
|---|---|---|
| [Produktcommit](https://github.com/burckhju/trading-workspace/commit/c7db441de36297a98d47cdf28c64b4e5d9994692) / [Softwaretag v1.5.52](https://github.com/burckhju/trading-workspace/tree/v1.5.52) | Produktcommit und Tag identisch; damaliger Main vor der Dokumentkonsolidierung #369; Tree `e0c62e8ce82aa8bf1d4b9f247ae05f0b12675b22`; VERSION `1.5.52`. [#368](https://github.com/burckhju/trading-workspace/pull/368) ist integriert und veröffentlicht | Geprüfte Produktbasis; kein Nachweis einer Installation oder fachlichen Wirkung von v1.5.52 auf dem privaten PC |
| [Backend 44596683043](https://github.com/burckhju/trading-workspace/actions/runs/44596683043) / [Qualityjob 135816735443](https://github.com/burckhju/trading-workspace/actions/runs/44596683043/job/135816735443) | Push auf genau diesen Commit, Versuch 1, erfolgreich: Ruff, Black, mypy für 670 Quelldateien, Migration bis `20261118_0060`, **6.287 Tests, 1 Warnung; 90,05 % Coverage bei 85-%-Gate**. Vorher getrennt: 90 Installer-/Recoverytests und 88 Tests für gespeicherte Originale, Datumssemantik, Reparse und Kalender | Run-/Job-/Stepdaten und Abschlusslogs einschließlich tatsächlichem Checkout direkt gelesen. Die 90 und 88 wiederholten Teilfälle nicht zur Gesamttestzahl addieren. Die Starlette-/AnyIO-DeprecationWarning bleibt dokumentiert |
| [Produktionsimage 135816735246](https://github.com/burckhju/trading-workspace/actions/runs/44596683043/job/135816735246), [Docker-/PostgreSQL-Recovery und Renderer 135816734922](https://github.com/burckhju/trading-workspace/actions/runs/44596683043/job/135816734922) | Beide Jobs erfolgreich, Checkout und relevante Logs direkt gelesen: Produktionsbuild aus restriktiven Quelldateien, Nicht-Root-Imports, Frankfurt-Route und Migration bis 0060; tatsächliche synthetische Legacy-Migration, Recovery, Daten-/Schema-/Imageerhalt und Renderer-Sandbox | Synthetischer CI-Betrieb ersetzt weder private Bestandsprüfung noch PC-Wiederherstellungsabnahme |
| [Frontend 44596682863 / Qualityjob 135816732688](https://github.com/burckhju/trading-workspace/actions/runs/44596682863/job/135816732688) | Versuch 1, erfolgreich: **205 Dateien / 2.713 Tests**, TypeScript, ESLint, Prettier und Produktionsbuild; Checkout und Abschlusslog gelesen. Coverage: Statements/Lines 96,81 %, Branches 91,16 %, Functions 92,81 % | Automatisierte Tests ersetzen keine menschliche fachliche/assistive Bedienabnahme; nicht blockierende Build-/Infrastrukturwarnungen bleiben in den Logs sichtbar |
| [End-to-End 44596682853](https://github.com/burckhju/trading-workspace/actions/runs/44596682853) / [Smoke 135816732978](https://github.com/burckhju/trading-workspace/actions/runs/44596682853/job/135816732978) | Alle vier Jobs erfolgreich. Smoke: **211 vorgesehen, 206 bestanden, fünf beabsichtigte Skips**. Die fünf Guardquellen am exakten Main und die separaten Abschlusslogs wurden gelesen | Die fünf Ownerfälle benötigen eigene isolierte Stacks. Die zusätzlich übersprungenen Schritte zur Erfassung/Übertragung von Containerlogs sind fehlerabhängige Diagnoseschritte |
| [Report-Owner 135816732622](https://github.com/burckhju/trading-workspace/actions/runs/44596682853/job/135816732622), [Journal/Evidence-Owner 135816733249](https://github.com/burckhju/trading-workspace/actions/runs/44596682853/job/135816733249), [Candidate-Owner 135816732897](https://github.com/burckhju/trading-workspace/actions/runs/44596682853/job/135816732897) | Die fünf im allgemeinen Smoke ausgesparten Fälle sind separat bestanden: zwei Reportreisen auf jeweils frischem Stack, zwei Journal/Evidence-Reisen und eine Candidate-A–B–A-Reise. Zusätzlich 91 Journal- sowie 153 kombinierte Governance-/Journal-Contracttests | Native Owner-/PostgreSQL-Reisen und Browserfälle mit abgefangenem HTTP bleiben unterschieden. Contracttest-Teilmengen nicht zu einer neuen Gesamttestzahl addieren; kein privater Liveprovider-End-to-End-Nachweis |
| [Publisher 44601501673](https://github.com/burckhju/trading-workspace/actions/runs/44601501673), [Guards 135833826122](https://github.com/burckhju/trading-workspace/actions/runs/44601501673/job/135833826122), [Tagjob 135833895862](https://github.com/burckhju/trading-workspace/actions/runs/44601501673/job/135833895862) | Versuch 1 erfolgreich; neun Guards bestanden. Tagjoblog: `Published v1.5.52 at fully tested main c7db441de36297a98d47cdf28c64b4e5d9994692.` am **19.11.2026, 20:45:01 Uhr MEZ** (19:45:01.225 UTC) | Tag ist veröffentlicht. Der Tagjob prüft Main, VERSION und erfolgreiche Workflows über die GitHub-API. Ein Softwaretag ist kein PC-Installationsnachweis; ein separater GitHub-„Latest Release“-Datensatz ist nicht die maßgebliche aktuelle Tagreferenz |
| [PR #367](https://github.com/burckhju/trading-workspace/pull/367), datierter Betriebsnachtrag vom 19.11.2026 | Nutzer-Rückmeldungen zu Installation von v1.5.51, Aktivierung und abgeschlossenem V2-Zyklus; öffentliche aggregierte Betriebsevidenz | Historischer Installationsstand; aktueller v1.5.52-Readback unten. Keine eigene PC-Ausführung dieser Prüfung; sechs Datenwarnungen sind keine sechs fachlichen Fristauslöser |
| [Integrierter PR #368](https://github.com/burckhju/trading-workspace/pull/368) / [Releasevertrag v1.5.52](../releases/V1.5.52-PRODUCT-DATE-SEMANTICS.md) | Produktdatumsrollen, erneute Auswertung gespeicherter Originale und begrenzter lokaler XSTU-2026-Originalkalenderimport sind jetzt Bestandteil des geprüften Main und veröffentlichten Tags. Der öffentliche Bericht enthält außerdem den neueren privaten Ursachenbefund für vier offene Positionen auf dem damaligen v1.5.51-Stand | Technischer Fix und Auslieferung sind belegt. Neuer v1.5.52-Readback und getrennte Datumsrollen am Verbraucher sind unten nachgewiesen; vollständige Originalupgrade-/Importabnahme bleibt offen. Die vier historischen Positionen werden nicht allein anhand der Anzahl mit dem neuen Viererbestand gleichgesetzt |

**Dokument-Main nach Integration von #369:** `6c0f9160b91bee4c6c45849c9c47d4c4b5a3bf56`, 20.11.2026, 15:01:45 Uhr MEZ. Der lokale Diff zur Produktbasis umfasst ausschließlich README, ROADMAP, TRACEABILITY, Katalog und diesen Backlog; VERSION und Anwendungscode sind unverändert. #369 liefert keinen zusätzlichen PC-Readback. Die folgenden älteren CI-Belege behalten ihre exakten Commitbindungen.

### Historische CI des bisherigen Dokumentations-Heads #369

Der bisherige Docs-Head `84451218e525673de8728e075758b14082329e8d` war in allen vier Workflows erfolgreich. Die Checkoutlogs binden diese Prüfung ausdrücklich an den **Testmerge `483e468a81dfb002ddfee3b13da3c058d5c5d32b` gegen die damalige Base `254f0bbd52ab42e0120d381e915dc96c1118796c`**. Dieser Nachweis wird weder dem fortgeschriebenen Dokumentations-Head noch der neuen Main-Basis zugerechnet.

| Historischer PR-Lauf | Tatsächlicher Abschluss | Geltungsgrenze |
|---|---|---|
| [Backend 44592507712](https://github.com/burckhju/trading-workspace/actions/runs/44592507712) | Drei Jobs erfolgreich; 6.242 Tests, eine Warnung, 89,90 % Coverage; vorher 90 wiederholte Installer-/Recoverytests | Alter Docs-Head und benannter Testmerge |
| [Frontend 44592507853](https://github.com/burckhju/trading-workspace/actions/runs/44592507853) | 205 Dateien / 2.713 Tests; Qualityjob erfolgreich | Alter Docs-Head und benannter Testmerge |
| [End-to-End 44592507732](https://github.com/burckhju/trading-workspace/actions/runs/44592507732) | Alle vier Jobs erfolgreich; 206 Smokefälle, fünf beabsichtigte Skips und dieselben fünf separat bestandenen Ownerreisen | Kein Nachweis für einen späteren Docs-Head oder eine geänderte Base |
| [Versionsprüfung 44592508047](https://github.com/burckhju/trading-workspace/actions/runs/44592508047) | Neun Guards erfolgreich; eigentlicher Tagjob `135802048239` bei diesem PR-Lauf absichtlich übersprungen | Der Dokumentations-PR hat keinen Softwaretag veröffentlicht |

Alle neun tatsächlich ausgeführten Jobs dieses alten PR-Standes waren erfolgreich; ihre Checkout- und Abschlusslogs wurden gelesen. Der erwartungsgemäß übersprungene Veröffentlichungsjob ist kein fehlgeschlagener Test und kein Auslieferungsnachweis.

**In der übernommenen #369-Konsolidierung tatsächlich geprüft:** ursprüngliche 63 Inhaltsziel-Vorkommen gegen alle vorhandenen Teilfähigkeiten; tatsächliche Services/Domainverarbeitung, Persistenz, API-/UI-Consumer und relevante Testassertionen; historische ADR-/Abnahme-/Releaseunterlagen; PR-Diffs und Main-/Tagidentität. Die Fortschreibung vom 20.11.2026 ergänzt den integrierten #368, die oben direkt gelesenen aktuellen Main-CI-Logs sowie den gesondert gebundenen historischen Dokumentations-PR-Nachweis. Der damalige #369-Dokumentdiff wurde erfolgreich geprüft: fünf Dokumente, 76 Teilfähigkeiten, 63 unverändert zugeordnete Inhaltsziele, 142 Markdown-Tabellen und 726 lokale Linkvorkommen einschließlich 374 Ankerverweisen; UTF-8/LF, balancierte Details-Blöcke, `git diff --check`, unverändertes Archiv und historischer Traceabilitybestand. Der neue dritte Main-Betriebsnachtrag ist wortgleich erhalten, beide Dokumentkonflikte sind aufgelöst. Gegenüber dem damaligen Produkt-Main waren ausschließlich die fünf Planungs-/Verweisdokumente geändert. Diese Zählungen gelten für #369 und werden nicht ungeprüft auf den jetzigen Datenversorgungsnachtrag übertragen.

**Im damaligen Dokumentationsabgleich vom 20.11. nicht lokal oder am PC neu ausgeführt:** vollständige Backend-/Frontend-/Browserprüfungen, Datenbankmigration, PC-Installation, Reparse gespeicherter Originale, Kalenderimport, Providerabruf, Modellaktivierung oder Zustellung. Der Dokumentdiff verändert keine Anwendung. Die oben gelesenen Läufe sind bereits ausgeführte CI-Nachweise, keine Behauptung eines eigenen lokalen Neulaufs. Reguläre CI des fortgeschriebenen Dokumentations-Heads wird im bestehenden PR separat an dessen tatsächlichen Head/Testmerge gebunden. CI-Artefaktarchive wurden für diese Fortschreibung nicht heruntergeladen.

**Aktuelle Zugriffsgrenze:** Gesamtread vom 22.11., P02- und
Quellenkandidatenreads vom 24.11. liegen vor und sind ausgewertet. Heutige
Bindungen, Auswahlkandidaten und Produktbelege der drei übrigen archivierten
Positionen sind damit zugänglich. Interaktiver PC-/DB-Zugang, frühere
P02-Rohpreisfelder und vollständige Zwischenbewertungen fehlen weiterhin.
Der ausdrücklich freigegebene P01-KID-Read ist abgeschlossen; das Original
enthält die Preiseinheit nicht. Der zusätzliche offizielle gettex-Regeltext
ist gelesen, sein direkter PDF-Download antwortete hier mit HTTP 403.
Der ergänzende Product-Anschluss ist inzwischen implementiert; drei
Regel-PDFs und ihre Quellenqualifikation fehlen weiterhin. Der
[nächste Auftrag](#naechster-schnitt) schließt
den konkreten P01-Listing-/Einheiten-/Mapping-/Verbraucherrest; kein erneuter
unveränderter Gesamt-, P02- oder Kandidatenexport und keine erneute KID-Freigabe.

<a id="betriebsnachweis"></a>
### Zeitliche Einordnung der Betriebsevidenz

| Zeitpunkt / Quelle | Belegter Umfang | Heutige Bedeutung |
|---|---|---|
| Frühere 1.5.4/1.5.5-/1.5.47-Vorbereitung und 1.5.49-Installationsmeldungen | Historischer Software-/Installationsstand; V1-Lauf mit Datenproblemen | Erhaltene Historie, keine aktuelle Updateanweisung |
| 19.11.2026, frühe v1.5.50-Versuche, [#366](https://github.com/burckhju/trading-workspace/pull/366) / [#367](https://github.com/burckhju/trading-workspace/pull/367) | Prepare scheiterte vor Apply; zuerst Pakettimeout, dann leere SQLAlchemy-Kandidatenliste; alte vier Dienste gesund | Ursache der ursprünglichen Indexantwort bleibt unbelegt; dieser konkrete Installationsblocker wurde durch den später beobachteten Ersatzrelease überwunden |
| 19.11.2026, PC-Rückmeldung in #367 | v1.5.51 auf `254f0bbd…`, vier Dienste healthy, Readiness 200, Alembic 0060; V2 zentral aktiviert, Review-Zustellung deaktiviert | Installation/Aktivierung dieses Stands als abgegrenzte Teilaufgabe abgeschlossen; historischer PC-Stand, inzwischen durch den datierten v1.5.52-Readback ergänzt; kein allgemeiner Fachabnahmebeleg |
| 19.11.2026, Zyklus 18:06:42–18:07:17 Uhr MEZ; Audit 18:13:12 Uhr MEZ, #367 | 35,307 Sekunden, `enabled=true`, `running=true`, `last_error=null`; Entry und Deadline je 6 bewertet / 6 aktive Datenprobleme / 0 technische Positionsfehler | Tatsächlicher V2-Runnerbetrieb auf v1.5.51 belegt. Die Frist-Hinweise sind Datenwarnungen `POSITION_DATA_UNAVAILABLE`; fachliche Abdeckung bleibt offen |
| Neuere Ursachenbeschreibung in #368, erstmals veröffentlicht am 19.11.2026 ab 19:31:56 Uhr MEZ | Vollständiger lesender Readback für 4 damals offene Positionen auf v1.5.51; jeweils Einstands-/Fristdatenprobleme. Produktende/Zahlungstag falsch verglichen, Kalenderfehler HTTP 403; weitere Beleg-/Zuordnungslücken benannt | Historischer privater Referenzbestand und Ursachenbefund. Dessen exakte Einzelzeilen und Rohdiagnosezeitpunkt fehlen hier. Vier offene Positionen und frühere sechs Laufpositionen sind verschiedene Zeit-/Mengenschnitte; daraus folgt keine heutige Bestandszahl |
| 19.11.2026, Integration von #368 und Veröffentlichung um 20:45:01 Uhr MEZ | Fix in Main `c7db441de36297a98d47cdf28c64b4e5d9994692`, aktuelle CI erfolgreich, Tag v1.5.52 veröffentlicht | Softwareintegration/-auslieferung abgeschlossen. **Inzwischen durch den PC-Readback vom 22.11. ergänzt:** Installation und regulärer V2-Zyklus belegt, am 22.11. damals 0/4 vollständig auswertbar; vollständiger Original-Reparse/Kalenderimport bleibt offen. Kein Betriebsnachweis aus Main-CI abgeleitet |
| 22.11.2026, Readback 20:50:41–20:50:45 Uhr MEZ, letzter Zyklus 20:44:54–20:45:35 Uhr MEZ | [PC-Readback vom 22.11.2026](../reviews/DEPOT_DATA_READBACK_2026-11-22.md): v1.5.52/c7db441…, Schema0060, vier gesunde laufende Dienste, 30/30 GETs, vier offene Positionen; beide V2-Pfade je vier Datenprobleme und null technische Positionsfehler | Tatsächliche Installation und vollständige Verbraucherdiagnose belegt. 4/4 Ausführungswährungen vorhanden; drei Routen fehlen, eine ohne Bid; historische/Produkt-/Fristlücken bleiben. Keine Gesamtfachabnahme. |
| 24.11.2026, enger Read 18:23:08–18:23:10 Uhr MEZ; gespeicherte P02-Bewertung 18:21:41 Uhr MEZ | [P02-Nachweis](../reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md): tatsächliches v1.5.54/9a5e59d…, Schema0060, vier gesunde Dienste; archivierter `JPMORGAN_SNAPSHOT_TIMEOUT`; neuer Bid und `BELOW_ENTRY`, Empfangsalter 10,456 s | Enger Diagnoseauftrag erfüllt; Statusgap ohne neue V2-Preisunterbrechung. Originalzeit/-status weiter unqualifiziert. Keine aktuelle Gesamtinventur, Frist-, B06- oder Verlaufsabnahme. Kein Zusammenhang mit noch nicht installiertem PR-370-Fix behauptet. |
| 24.11.2026, Quellenkandidatenread 20:33:55–20:33:58 Uhr MEZ | [Gebundener Readback](../reviews/DEPOT_SOURCE_COVERAGE_READBACK_2026-11-24.md): dieselbe v1.5.54-Installation, drei offene Archivkandidaten, keine Mappingrouten/Auswahlkandidaten; erfolgreiche KID-Beschaffung mit fehlenden Einheiten und zusätzlichem P04-Konflikt | Einmalige Diagnosefrage beantwortet; keine aktuelle Gesamtinventur und keine neue fachliche V2-Abdeckung. |
| 24.11.2026, externe Gesamtdatei 20:40:50–20:41:25 Uhr MEZ; Offlineparser 20:43:22–20:43:35 Uhr | [Gettex-Probe](../reviews/DEPOT_SOURCE_COVERAGE_READBACK_2026-11-24.md#4-offizieller-gettex-dateidienst-neue-praktische-probe): vollständige Originaldatei/CRC; positiver P01-EUR/MUND-Bid, gemeinsame Quellenzeit 18:57:23.707737 Uhr | Historische konkrete Quellendeckung, noch kein PC-Listing/Mapping oder aktueller Verbraucherpreis; P03/P04 fehlen nur im untersuchten Fenster. |
| 24.11.2026, P01-Original gespeichert 21:07:13 Uhr MEZ | [Freigegebene KID-Prüfung](../reviews/DEPOT_SOURCE_COVERAGE_READBACK_2026-11-24.md#p01-originaleinheit): HTTP 200, drei Seiten, bytegleich zur PC-Revision, Einheit fehlt im Original; offizielle gettex-Konvention als ergänzender Belegweg gelesen | Eindeutige Ursachenklärung; kein Parserfix, kein neuer PC-Entscheid. Zusätzlicher aktueller Listing-Einheitenbeleg ist noch nicht integriert. |

<a id="pr-abgleich"></a>
### Alt-PR-Abgleich — Bereinigungsentscheidung vom 27.12.2026

Beim aktuellen GitHub-Abruf waren genau #384, #342, #220, #207, #205, #197
und #187 offen. Main und der separat gelesene Tag `v1.5.76` zeigen auf
`e97b0b12825c98d44fd566e070205df55ea8cf24`; die PC-Installation dieses Stands
ist die Betreiberangabe des aktuellen Auftrags, kein neuer PC-Readback.
Tatsächliche Diffs, vollständige Kommentare/Reviews, ursprüngliche Aufträge,
Abhängigkeiten und heutiger Code wurden erneut verglichen. Der
[datierte technische Nachtrag](../reviews/LEGACY_PR_CONSOLIDATION_2026-11-27.md#fortschreibung-20261227)
bindet die exakten Heads und Belege. Die bereits integrierte Sicherung aus
#378 bleibt Grundlage, wurde aber nicht ungeprüft als heutiger Ist-Stand übernommen.

| Alt-PR | Einordnung des ursprünglichen Umfangs | Abschlussentscheidung und weiterhin offener Fachumfang |
|---|---|---|
| [#384](https://github.com/burckhju/trading-workspace/pull/384) | Spätere P01-Nachweise ersetzen den alten Backlogsnapshot; ein Erklärungsrest bleibt sinnvoll. | Nach Sicherung der unten erläuterten Folgefelder ohne Originalmerge schließen. Keine neue Versorgungs- oder Regelabnahme. |
| [#342](https://github.com/burckhju/trading-workspace/pull/342) | Technisch überholter Koordinationsstand. | Ohne Originalmerge schließen. Fachstruktur #372, M06/#374, TP06/#376, D2/#380 und M11-A/#381 ersetzen konkrete Teile; historische Quellenwege, M02, restliche Write-/Readbackgrenzen, Coverage-Host und menschliche Abnahmen bleiben erhalten. |
| [#220](https://github.com/burckhju/trading-workspace/pull/220) | Adapterauftrag überholt, datierte Quellenforschung noch wertvoll. | Nach [gezielter Archivsicherung](../issuer-quote-coverage.md#legacy-pr-220-research) ohne Originalmerge schließen. Aktuelle Abdeckung, Quellenrechte, Zeit-/Statusqualifikation und dauerhafter Dateicheckpoint bleiben beim Providerowner. |
| [#207](https://github.com/burckhju/trading-workspace/pull/207) | Veröffentlichter Diff ist nur ein überholter 40-Zeilen-Exporthelper. | Ohne Merge schließen. Der behauptete lokale 62-Dateien-Baum ist kein veröffentlichter Regelcode; [Regelüberwachung](#monitoring-rules) und [Restabnahme](#monitoring-restabnahme) bleiben eigenständig offen. |
| [#205](https://github.com/burckhju/trading-workspace/pull/205) | Architekturvorschlag durch #302/#306/#322 weitgehend ersetzt; zwei zusätzliche Hilfsworkflows sind überholt. | Ohne Originalmerge schließen. [Historie](#pb-017-history), „Seit Kauf“-/Basiswertumschalter als Vorschläge, Quellen-/Backfillrechte und historische Preismaßstäbe bleiben erhalten. |
| [#187](https://github.com/burckhju/trading-workspace/pull/187) | Tatsächlich veröffentlichter Regel-/UI-Code, dessen Parallelarchitektur überholt ist. | Nach Sicherung des [begrenzten Quellen-/CRV-Vertrags](../features/FT-007_TRADEPLAN.md#historical-hebeltrader-source-preview) ohne Originalmerge schließen. Diese lesende Vorschau ist noch nicht implementiert; aktuelle Einstiegsvorschau, B07, Planerzeugung, FX-Szenarien und Management bleiben getrennt offen. |
| [#197](https://github.com/burckhju/trading-workspace/pull/197) | Eigenständige veröffentlichte Collector-/Repair-Forschung; extern und fachlich blockiert. | **Offen und Draft lassen.** Sieben Dateien sind nicht durch #375 ersetzt. Privater Collectorvertrag, aktuelle Quellenrechte, Originalpakete, Daten-/Sitzungs-/Kapitalmaßnahmenqualifikation und versionierter Studienvertrag fehlen. |

Die sechs Schließungsentscheidungen beenden alte Integrationsformen und
Koordinationssnapshots; sie erklären die gesicherten Fachreste nicht für erledigt.
Die noch fehlenden Sicherungen werden in diesem kleinen Dokumentationsschnitt
integriert, bevor die jeweiligen PRs geschlossen werden. Der tatsächlich
ausgeführte GitHub-Status und sein Abschlusskommentar bleiben am verlinkten PR
nachlesbar. Branches und Commit-Historien werden nicht gelöscht.

Für #197 sind der historische erfolgreiche Research-Run und die heute erneut
bestandenen 23 isolierten Offline-Tests am unveränderten Head getrennte Belege.
Die ursprünglichen Rohdatenartefakte sind heute nicht mehr abrufbar; ihre
Vollständigkeit wurde nicht erneut geprüft. Der [aktuelle Statuskommentar](https://github.com/burckhju/trading-workspace/pull/197#issuecomment-8117146980)
benennt den nächsten begrenzten Schnitt und die konkreten Blocker. Der bestehende
[Forschungsowner](#pb-019-performance-evaluations) bleibt zuständig; der alte
Auto-Akquisitionsworkflow wird weder übernommen noch erneut gestartet.

Der Vorschauvertrag aus #187 erhält ausschließlich die historische
Quellenansicht, Originalmarken und Rechenbedeutung. Er ersetzt keine aktuelle
Einstiegsfreigabe. Für #207 bleiben insbesondere B06/Schutz, vollständiges
B05/B20, die weiterhin leere qualifizierte B58-Quellenregistry und F207-5
offen. Die bestehenden PB-/FT-/M-Kennungen und Fachowner gelten weiter.

### Erhaltene Einordnung aus #384

Der Dokumentationsdiff aus [#384](https://github.com/burckhju/trading-workspace/pull/384)
ist durch die späteren datierten P01-Nachweise weitgehend überholt. Die damalige
Abendbewertung steht bereits unter [Anlaufread vom 02.12.](#p01-anlaufread-20261202),
die anschließend erfolgreiche Wiederaufnahme hat ihren [eigenen Nachweis](#p01-wiederanlauf-erfolg-20261202).
Die früheren [drei direkt belegten Erfolge](#p01-erfolgs-fehlerread-20261130)
bleiben erhalten.

Als allgemeine Erklärung des bestehenden Ablehnungspfads bleibt festgehalten:
Der [Quote-Qualifier](../../backend/app/features/position_monitoring/domain/indicative_entry.py)
beginnt mit leerem Bewertungsmodus und Evaluationszeit als Sitzungsstichtag.
Erst eine qualifizierte verzögerte Quote setzt `DELAYED_SOURCE_BID` und ihren
Quellenstichtag. Der [Input-Reader](../../backend/app/features/position_monitoring/service/indicative_entry_inputs.py)
zählt die preisbezogenen Sitzungen nur bei qualifiziertem Quellenmodus zusätzlich
am Quellenereignis. Altersablehnung, leerer Modus und auf Evaluation bezogene
Sitzungszählung sind daher zusammenhängende Folgen dieses Pfads. Sie belegen
keinen qualifizierten Preisentscheid oder eine Sitzungszahl zur älteren Quellenzeit.

Die [Fortgeltung eines tatsächlichen Beschaffungsfehlers](../../backend/app/features/position_monitoring/service/indicative_entry.py)
ist davon getrennt: Bei gleicher Provider-/Identitäts-/Empfangsgrundlage bleibt
`REVIEW_QUOTE_REFRESH_FAILED` erhalten. Eine Änderung der Altersgrenze allein
beseitigte diese zusätzliche Sperre nicht. Der historische passive Read beweist
weder einen konkreten Transport-/Parserauslöser noch einen instrumentbezogenen
CLOSED-Status. Frischegrenze, Quellenqualifikation und historische Assessments
werden hierdurch nicht geändert; ein Nachbörsenmodus wird nicht freigegeben.

### Fortschreibung der gesicherten #342-Reste

Der alte Fünf-Dokumente-Snapshot wird durch die aktuelle Fachstruktur und den
[Alt-PR-Abgleich](#pr-abgleich) ersetzt. Zusätzlich zu M06/[#374](https://github.com/burckhju/trading-workspace/pull/374)
und TP06/[#376](https://github.com/burckhju/trading-workspace/pull/376) ist inzwischen
der konkrete D2/F8-Schnitt in `ClosedTradeStatistics` durch
[#380](https://github.com/burckhju/trading-workspace/pull/380) integriert:
eine gemeinsame belegte Ursache pro Reportbasis, weiterhin unbekannte Werte
und separat erhaltener Profit-Faktor-Grund. Dieser Schnitt ist keine offene
Neuimplementierung mehr. [#381](https://github.com/burckhju/trading-workspace/pull/381)
schließt im `PositionRiskPanel` nur die C3/M11-A-Read-/History-/Previewdarstellung.
Unklarer Configure-/Evaluate-Ausgang, geeigneter Receipt und bestätigter Write
mit fehlgeschlagenem Readback bleiben offen. Beide Teilschnitte sind über
[#382](https://github.com/burckhju/trading-workspace/pull/382) in Main integriert.
M02, genaue historische Hin-/Rückwege, Selection→Run-Source-Readvertrag,
Coverage-Host und menschliche Abnahmen bleiben beim bestehenden Backlogowner.

### Historischer Alt-PR-Abgleich — Fortschreibung vom 29.11.2026

**Integrationsstand am 30.11.2026:** Der unten noch als nächster Schritt
beschriebene Dokumentations-PR [#378](https://github.com/burckhju/trading-workspace/pull/378)
ist inzwischen durch `8522bbe…` in Main integriert und im hier verwendeten
Main `1f90b35…` / v1.5.57 enthalten. Die damaligen Draft-/Mergeaussagen und
CI-Angaben bleiben historische Aussagen des 29.11.-Abgleichs, kein neuer
Mergeauftrag. Sämtliche gesicherten Restanforderungen, insbesondere die
Kaufwährungs-/Recovery-Betriebsgrenzen, gelten bei den bestehenden Ownern
unverändert weiter. Aus der Dokumentintegration folgt keine Alt-PR-Schließung,
keine Bestandskorrektur und keine neue P01-Fachabnahme.

Die neun beim erneuten Abruf offenen Alt-PRs wurden gegen Main
`f0cf1b3e2ad0f024eb14f67e53c959ac6218cfff` geprüft, einschließlich Drafts,
historischer Basis, tatsächlichem Diff, späteren Integrationen, Code und
Testverträgen. Die vollständige technische Matrix mit Commit-, Pfad-, Test-
und CI-Belegen steht im [Prüfbericht mit datierter Fortschreibung](../reviews/LEGACY_PR_CONSOLIDATION_2026-11-27.md#fortschreibung-20261129).
Der Bericht ist ein datierter Nachweis; **dieser Backlog bleibt der einzige
Aufgabenstatusowner**. Bestehende PB-/FT-/M-Kennungen, Fachverträge und
Abnahmegrenzen gelten weiter.

Offen sind genau diese neun Alt-PRs und der Dokumentationsdraft
[#378](https://github.com/burckhju/trading-workspace/pull/378). #374, #375, #376,
#377 und #379 sind inzwischen gemergt. Die Originalheads der neun Alt-PRs
sind gegenüber dem 27.11. unverändert; ihr heutiger Ersatz wird am aktuellen
Main geprüft. Der ursprüngliche Bericht bleibt als historischer Snapshot erhalten.

Die Hauptkategorie bezieht sich auf den tatsächlichen Umfang des jeweiligen
Alt-PRs: **A** vollständig durch Main ersetzt, **B** teilweise ersetzt,
**C** eigenständig relevant, **D** technisch überholt, **E** fachlich oder
extern blockiert. Ein fehlender Originalmerge belegt keine fehlende Funktion;
eine ähnliche neue Funktion belegt keinen vollständigen Ersatz.

| Alt-PR | Hauptkategorie | Bereits vorhandener Umfang | Gesicherter Rest und bestehender Statusowner | Integrationsentscheidung |
|---|---|---|---|---|
| [#205](https://github.com/burckhju/trading-workspace/pull/205) | **B — teilweise ersetzt** | Persistierte Kursbeobachtungen, lesende Historie für offene und geschlossene Positionen, getrennte Originalzeiten/Handelsplätze/Währungen, Quellenbelege, Diagramm- und Browserregressionen über #302/#306/#322. | [Positionshistorie](#pb-017-history) und [Kursbelege](#market-data-evidence): erlaubter rückwirkender Produkthistorienbezug, reale historische Abdeckung und Preismaßstabs-/Einheitenwechsel bleiben zu qualifizieren. Der alte „Seit Kauf“-Selektor und Basiswertumschalter bleiben als ursprüngliche Vorschläge erhalten; heutige Zeitfenster und separater Basiswertchart belegen keine wörtliche Umsetzung dieser Vorschläge. | Kein zweiter Historienreader und keine Übernahme der zwei alten Entwicklungsworkflows. Nach dieser Anforderungssicherung ist der Original-PR Schließungskandidat; Datenversorgung und fachliche Historienabnahme bleiben offen. |
| [#315](https://github.com/burckhju/trading-workspace/pull/315) | **A — vollständig ersetzt** | Der tatsächliche Dokumentationsumfang ist über #314 im einzigen [UX3-Hinweisvertrag](../ui/ux-3/notice-contract.md), Inventuren, Abnahmezuordnungen und Folgeplan kanonisiert: alle 79 Herkunftszeilen und A01–A24 bleiben erhalten. M06/#374 und TP06/#376 sind zusätzlich als begrenzte Produktschnitte integriert. | [Operational Workspace](#operational-workspace): M02, weitere UX3-Folgeschnitte und menschliche Abnahmen bleiben offen. Kategorie A beendet nur den alten Dokumentationsdiff, nicht Gesamt-UX3. | Technisch ohne Verlust des Vertragsinhalts schließbar. Die bisherige Verwendung als historische Draft-Quelle bleibt nachvollziehbar; kein zweiter Hinweisvertrag und kein erneuter Merge. |
| [#342](https://github.com/burckhju/trading-workspace/pull/342) | **D — technisch überholt** | Aktuelle Masterkoordination, UX3-K und Fachstruktur A aus #372 ersetzen den alten Fünf-Dokumente-Koordinationssnapshot. Sein damaliger nächster Schnitt M06 ist über #374 integriert; TP06 über #376 ebenfalls. | [Operational Workspace](#operational-workspace), [PB-019-Regelabweichungen](#pb-019-deviations) und [Entscheidungsqualität](#pb-019-decision-quality): genaue historische Analyse-/Kandidatenrücklinks, qualifizierter Selection→Run-Readvertrag, M02, C3/M11-Operationsgrenzen, D2/F8-Statistikhinweise, Coverage-Host und menschliche Abnahmen bleiben erhalten; Einzelgrenzen unten. | Alten Koordinationssnapshot nicht einspielen. Nach Sicherung der Restanforderungen Schließungskandidat, ohne eine zweite Prioritäten- oder Abnahmestatusquelle einzuführen. |
| [#335](https://github.com/burckhju/trading-workspace/pull/335) | **A — vollständig ersetzt** | Der vollständige ursprüngliche Vier-Dateien-Umfang ist über [#377](https://github.com/burckhju/trading-workspace/pull/377) (`28108423…`) einschließlich zusätzlicher Schutz- und Commitgrenzentests in Main und unverändert in v1.5.56. Aktuelle Main-CI belegt 38 Recovery-Unit- und 25 native PostgreSQLfälle. | [Ausführungs-/Eröffnungsbelege](#pb-016-opening) und [Bruttoergebnis](#pb-017-gross-pnl): private Betriebsintegration, tatsächliche Inventar-/Backup-/Runtimeprüfung, Update-/Pending-Sperren, vollständiges Wartungs-/Abbruchfenster, P01-Koordination, planbezogene Betreiberfreigabe und realer Vorher-/Nachhernachweis bleiben offen. Der private PC-Wrapper lag bereits außerhalb des ursprünglichen Repositoryumfangs; Einzelgrenzen unten. | Technischer Originaldiff ohne Funktionsverlust schließbar; nicht erneut mergen. Schließung benötigt gesonderte Freigabe. Installation und grüne synthetische Tests sind weder Freigabe noch Durchführung einer Bestandskorrektur. |
| [#341](https://github.com/burckhju/trading-workspace/pull/341) | **A — vollständig ersetzt** | Die E2E-Runnerkorrektur ist über #343 integriert; sämtliche ursprünglichen Offline-Quellenprüf-/Exportfunktionen sind über [#375](https://github.com/burckhju/trading-workspace/pull/375) (`b8616b87…`) einschließlich zusätzlichem Privatschutz in Main. Alle 21 ursprünglichen Unit- und vier CLI-Testfunktionen bleiben erhalten. | [Learning-/Forschungsauswertung](#pb-019-performance-evaluations): XLSX-/PDF-Collector, historische Produkt-BID/ASK-Abdeckung, Listing-/Einheiten-/Termsqualifikation, versionierter Ausführungs-/Regelvertrag und vollständige Forschung bleiben getrennt offen. Der begrenzte Original-PR enthielt weder Collector noch Backtest; `historical_result_status=NOT_COMPUTED` bleibt maßgeblich. | Begrenzter technischer Originalumfang ohne Funktionsverlust schließbar; keinen zweiten Runner-, Quellenprüf- oder Exportpfad integrieren. Schließung benötigt gesonderte Freigabe. Die Softwareinstallation ist keine Durchführung oder Abnahme der Forschung. |
| [#187](https://github.com/burckhju/trading-workspace/pull/187) | **D — technisch überholt** | Bestätigter Learning-Quellenreader, historische Positions-/Zielbelege, aktuelle Plan-/Preisachsen und vorhandenes Vanilla-IV-/BSM-Modell ersetzen wesentliche alte Infrastruktur. | [Planannahmen](#pb-014-assumptions), [Ziele](#pb-014-targets) und [IV-Labor](#iv-risk-lab): quellengebundene lesende Einstiegsvorschau, historisches Quellen-CRV, Banddiagnose, gesonderte B07-Prüfung und eigenständige Szenarien sind nicht durch Positionsmonitoring erledigt. Die ursprünglichen Vorschauanforderungen bleiben erhalten; Abgrenzung unten. | Originaldiff mit direkten fremden ORM-Zugriffen, eigenem Kalender und parallelem Modell nicht mergen. Erst einen kleinen Quellen-/CRV-Readvertrag beim vorhandenen Learning-Owner festlegen; Planerzeugung und aktuelle Einstiegssignale bleiben eigene Umfänge. |
| [#197](https://github.com/burckhju/trading-workspace/pull/197) | **E — fachlich/extern blockiert** | Import-/Quellenversionen und Governance sowie die private Offlinevorbereitung aus #375 bestehen; keiner der sieben alten Collectorpfade ist dadurch als Main-Forschungslösung ersetzt. Historische Abruf-/Testbelege bleiben historische Nachweise. | [Forschungsauswertung](#pb-019-performance-evaluations) und [Kursbelege](#market-data-evidence): privater lokaler Collector/Repair, unveränderte Rohbelege, dauerhaftes Manifest und Offline-Qualitätsprüfung bleiben erhalten. Private Originalpakete, aktuelle Quellenrechte, vollständige Sitzungs-/Kapitalmaßnahmen-/Datenabdeckung und reproduzierbarer Studienvertrag fehlen. | Als Forschung erhalten. Keinen öffentlichen Auto-Akquisitionsworkflow oder Rohdatenexport unverändert übernehmen; kein neuer Abruf ohne Rechtequalifikation. Integrierte Offline-Vorbereitung aus #375 ersetzt diese Collector- und Forschungsanforderungen nicht. |
| [#207](https://github.com/burckhju/trading-workspace/pull/207) | **B — teilweise ersetzt** | Wesentliche F207-Teilpfade für historische Ausführungen/Ziele, Produktmaßstab, Original-BID, Sitzungen/Status, B04/B57, Indikation, Produktfristen und getrennte Aktivierung/Zustellung sind über spätere Integrationen vorhanden. Der Originaldiff enthält nur einen Entwicklungs-Exportworkflow. | [Regelüberwachung](#monitoring-rules) und [verbindliche Restabnahme](#monitoring-restabnahme): vollständiger B06-/Schutz-/Stop-Pfad, B05/B20, qualifizierte B58-Quelle und vollständiges F207-5 bleiben offen. Synthetische Tests ersetzen weder Quellenqualifikation noch produktive Aktivierung, reale Bestandsprüfung oder Fachabnahme. | Alten Hilfsworkflow nicht übernehmen. Nach gesicherter F207-Zuordnung ist der Original-PR Schließungskandidat; keine vollständige Baseline behaupten und keine neue Parallelengine aufbauen. |
| [#220](https://github.com/burckhju/trading-workspace/pull/220) | **B — teilweise ersetzt** | Morgan-Stanley-, JPMorgan- und gettex-MUND/MUNC-Adapter, gebundener Resolver und Retention sowie spätere datierte Quellenqualifikation sind bereits vorhanden. Der Alt-PR enthält Recherche, keinen Adaptercode. | [Providerkonfiguration](#provider-configuration), [Datenqualität](#market-data-quality) und [Kursbelege](#market-data-evidence): zusätzliche historische Anbieterbeobachtungen als Forschung erhalten; aktuelle Schnittstellen-/ISIN-Abdeckung, BID/ASK, Originalzeiten/-status sowie Zugangs-, Speicher- und Weitergaberechte bleiben einzeln zu qualifizieren. | Keinen vorhandenen Provider erneut implementieren oder unqualifizierte Quellen aktivieren. Nach Sicherung der Forschungsreste Schließungskandidat des alten Dokumentationsdiffs; historische Quellenproben bleiben datiert. |

Die neun ausschließlichen Hauptkategorien sind **A: 3, B: 3, C: 0, D: 2,
E: 1**. Geändert wurden #335 von C nach A und #341 von B nach A; dies folgt
aus den nachgewiesenen Ersatzintegrationen, nicht allein aus der neuen Version.

**Präzisierte Restgrenzen bei den vorhandenen Ownern:** Die #187-Vorschau
muss veröffentlichte Marken, Währung und Dateiprovenienz unverändert bewahren.
Das historische Quellen-CRV und die Diagnose `2*T1-T2` gegen GD200 sind kein
aktuelles Einstiegssignal und keine bestätigte Verlagsformel. Die ursprüngliche
rekonstruktive Vorschau mit 50/50-CRV am Ask und mindestens 2 % Abstand auf der
Basiswertachse braucht eigene aktuelle Daten-, Zielhistorien- und
Reviewnachweise; fehlende Zielhistorie bleibt unbekannt. Neue Planentwürfe
benötigen eine ausdrückliche Nutzeraktion und bestehende Versions-/Approvalgrenzen.
Theoretisches BSM bleibt vom ausführbaren Preis getrennt; ein FX-Szenario wird
nicht durch das gleichwährungsgebundene bestehende Modell als unterstützt
ausgegeben. B07 bleibt separat, B08 außerhalb der bestätigten Positionsbaseline.
Auch die #197-Studienannahmen zu Z1-Realisierung, Peak-Protection und
ATR-/SMA-/Swing-Varianten sind keine Freigabe der B01–B58-Baseline.

Die F207-Reste gelten unverändert nach dem
[bestehenden Integrationsvertrag](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md)
und der [Restabnahmematrix](#monitoring-restabnahme). Insbesondere bleibt
`QUALIFIED_B58_PATHS = ()`: Empfangsfrische oder der vorhandene verzögerte
gettex-/V2-Pfad qualifizieren keine strenge B58-Quelle. Ein belegter Z1-Treffer,
dauerhafter Schutzboden, 20 abgeschlossene Basiswertsitzungen ab Z1-Tag 0,
Bekanntgabe, anschließende Überwachung und nachvollziehbare Korrektur gehören
weiter zum fehlenden B06-/Schutzumfang; `DYNAMIC_STOP_V1` ersetzt ihn nicht.
Datum ohne Uhrzeit, Produktende und Zahlungstag bleiben getrennt; persönliches
Exitlisting und individueller Handelsschluss werden nicht angenommen.

Für #342 bleiben exakte historische Analyse-/Kandidatenrückwege an ID, Typ
und Version gebunden. Der Selection→Run-Bezug benötigt einen additiven
öffentlichen Source-Readvertrag; intern vorhandene `selection.run_id` ist
noch kein verfügbarer UI-DTO-Vertrag. Kein Latest-Alias und keine neue
Persistenzrelation werden daraus abgeleitet. M02 benötigt einen geklärten
Host-/Positionsread für Fehler-, Leer-, 404- und inzwischen geschlossene
Zustände; ein fehlgeschlagener Healthread darf nicht als leere Erfolgslage
erscheinen. Der vorhandene `/market-data/positions/quote-coverage`-Owner
braucht vor einem UI-Schnitt einen öffentlichen Readtyp, Hostslot,
Populationen- und Invalidierungsvertrag. Keine neue Prozentkennzahl oder
Providerabfrage allein durch Navigation. PB-019-Regelabweichungen und
Entscheidungsqualität sowie echte Screenreader-, Touch- und Bestandsabnahme
bleiben fachliche Nachweise außerhalb synthetischer UI-Tests.

Die im Original-#342 konkret benannten C3/M11- und D2/F8-Hosts bleiben
ebenfalls beim vorhandenen UX3-Owner: In
[`PositionRiskPanel`](../../frontend/src/features/alert/components/PositionRiskPanel.tsx)
müssen Read und Preview, Configure-/Evaluate-Write sowie bestätigter Write
mit fehlgeschlagenem Readback nach dem Operationsvertrag getrennt werden.
Ein generischer Command-Retry ist daraus nicht erlaubt. In
[`ClosedTradeStatistics`](../../frontend/src/features/performance/components/ClosedTradeStatistics.tsx)
soll derselbe belegte Unverfügbarkeitsgrund innerhalb derselben Reportbasis
einmal erklärt werden; sämtliche betroffenen Werte bleiben unbekannt. Der
Sondergrund des Profit-Faktors ohne Verlusttrades bleibt getrennt. Diese
konkreten Anforderungen ergänzen die bestehenden
[UX3-Folgeaufträge](../ui/ux-3/integration-and-rollout.md), ohne sie zu ersetzen.

Für #335 gilt nach der vollständigen technischen Ersatzintegration weiterhin
der [bestehende Betriebsvertrag](../technical/PURCHASE_CURRENCY_RECOVERY.md).
Vor einem realen Vorgang müssen privates Inventar und tatsächlicher Hash,
validiertes Backup, Runtime-/Container-/Deploymentbindung, `update.lock`,
`pending`-Ausschluss und Betreiberfreigabe zum exakten Planfingerprint und
Inventarhash nachgewiesen werden. Der im Plan erklärte Inventarhash allein
prüft kein privates Archiv. Gesamt-Batchdauer, vollständiges Sperrfenster und
kontrollierter Abbruch sind separat zu qualifizieren; einzelne SQL-Zeitlimits
sind keine Batchfrist. Die bestehenden gemeinsamen Tabellenlocks erfordern
P01-Abstimmung. Reguläre Performance, Livebewertung und indikative V2-Eingänge
benötigen private Vorher-/Nachhernachweise, einschließlich des tatsächlichen
Bestätigungszeitpunkts. Bei bestätigtem oder unklarem Commit wird der Zustand
erhalten und lesend geprüft; ein automatischer Rollback wird nicht angenommen.
Weder ein `READY`-Preview noch die neue Softwareinstallation erfüllen diese
Betriebsbedingungen oder belegen eine ausgeführte Bestandskorrektur.

Für #220 sind Dateicache und Abrufsperren prozesslokal. Der alte Vorschlag
eines dauerhaften zentralen Dateicheckpoints ist damit nicht umgesetzt und
bleibt beim vorhandenen Providerowner erhalten. Eine Umsetzung benötigt
einen konkreten Bedarfs-, Speicher- und Rechtevertrag; sie wird nicht als
Voraussetzung eines neuen parallelen Provideradapters behandelt.

**Inzwischen integrierte und ausgelieferte Folgearbeiten:** Die vier
technischen Schnitte besitzen eigene PR-Prüfungen und nachgewiesene Merges
im aktuellen Main. Die genauen Heads und datierten Laufnachweise stehen im
[Prüfnachtrag](../reviews/LEGACY_PR_CONSOLIDATION_2026-11-27.md#fortschreibung-20261129)
und den jeweiligen PR-Beschreibungen.

| Schnitt | Nachgewiesener Main-Merge | Erhaltener Funktions- und Abnahmeumfang |
|---|---|---|
| [#374 M06](https://github.com/burckhju/trading-workspace/pull/374) | `0cfb53b841ec8ddac3a152eaabf116f7e35221ab` | Gespeicherter Invalidierungsgrund wird korrekt erklärt; fehlende/unbekannte Gründe bleiben neutral. Originalbelege und Zustellung bleiben getrennt. Keine fachliche Gesamtabnahme der Meldungen. |
| [#376 TP06](https://github.com/burckhju/trading-workspace/pull/376) | `91842e34daeaa080731bcf14dd4043ca457deddb` | Fehlende optionale Kaufstatusdaten bleiben unbekannt; vorhandene Ausführungsdaten bleiben erhalten. Keine unbelegte Backendupdate-Pflicht. |
| [#375 Offlinevorbereitung](https://github.com/burckhju/trading-workspace/pull/375) | `b8616b875706aabe10c476dda8d4ea5350a4ccf1` | Privater Offline-Quellenprüf-/Exportpfad mit eigener vollständiger CI. Die anfänglichen lokalen Filesystemblockierungen sind historisch. Kein Collector, Netzabruf, Quellenrechtnachweis oder historisches Forschungsergebnis. |
| [#377 Kaufwährungshelfer](https://github.com/burckhju/trading-workspace/pull/377) | `28108423be039cb8cf20787bab44c897d4bee1e2` | Strikter bestandsgebundener Helper über den bestehenden Confirmation-Owner; isolierte Unit-/PostgreSQLqualifikation einschließlich Commitgrenzen. Privater PC-Wrapper und echter Apply bleiben separat offen. |

[#379](https://github.com/burckhju/trading-workspace/pull/379) hat diese
Software als v1.5.56 bereitgestellt. Der Main-Merge `f0cf1b3e…` wurde durch
eigene natürliche Pushläufe geprüft: [Backend](https://github.com/burckhju/trading-workspace/actions/runs/46252968555)
mit 6.600 bestandenen Fällen und 90,20 % Coverage, darunter 38 Recovery-Unit-
und 25 native PostgreSQLfälle auf PostgreSQL 17.12;
[Frontend](https://github.com/burckhju/trading-workspace/actions/runs/46252968551)
mit 2.852 bestandenen Tests in 212 Dateien;
[E2E](https://github.com/burckhju/trading-workspace/actions/runs/46252968609)
mit 208 bestandenen Smoke-Fällen, fünf bestehenden Skips und erfolgreichen
Owner-/Browserjobs. Der [natürliche Versionspublisher](https://github.com/burckhju/trading-workspace/actions/runs/46256105894)
veröffentlichte nach neun erfolgreichen Guardtests `v1.5.56` auf genau diesem
Main. Diese Ergebnisse qualifizieren f0cf1b3e…, nicht den neuen #378-Head.

Der am 29.11. übermittelte Betreiberstatus belegt die Softwareinstallation
dieses Commits, vier gesunde Dienste und `ready`. Der [Liefervertrag](../releases/V1.5.56-CONSOLIDATED-MAIN-PC-DELIVERY.md)
verlangt außerdem die explizite Schemarevision `20261124_0061`; dieser einzelne
Nachweis fehlt im übermittelten Auszug. Aus der Installation werden weder
eine reale Forschungsausführung noch Recovery, P01-Verbraucherqualifikation
oder fachliche Bestandsabnahme abgeleitet.

Für jeden Folgeschnitt werden **konzipiert → implementiert → lokal getestet →
PR-geprüft → Main-integriert → veröffentlicht → PC-installiert → fachlich
abgenommen** getrennt nachgewiesen. Weder alte grüne CI noch ein Draft oder
synthetischer Test erhöhen den nachgelagerten Status. Für die vier technischen
Schnitte ist die Softwarelieferung bis PC-installiert belegt; die fachliche
Abnahme bleibt separat. Der fortgeschriebene Dokumentationsdraft #378 braucht
eigene aktuelle Head-/Testmerge-Prüfungen und ist noch nicht Main-integriert.

**Schließungskandidaten:** #315, #335 und #341 sind in ihrem tatsächlichen
Umfang vollständig ersetzt. #205, #207, #220 und #342 sind nach dauerhafter
Integration dieser Anforderungssicherung schließbar. #187 bleibt bis zur
Bestätigung des begrenzten Ersatzvertrags als überholte Implementierungsform
referenziert; #197 bleibt Forschung mit externen Hindernissen. Jede Schließung
benötigt eine eigene Freigabe und wird hier nicht ausgeführt.

**Genau ein nächster Integrationsschritt der Alt-PR-Konsolidierung:** Den
fortgeschriebenen [Dokumentations-PR #378](https://github.com/burckhju/trading-workspace/pull/378)
nach erfolgreicher eigener Head-/Testmerge-CI zur gesonderten Mergeentscheidung
vorlegen. Die aktuelle Fortschreibung führt keinen Merge, keine Schließung,
keinen Kommentar, Workflowneustart oder Release aus.

Der laufende [P01-Auftrag](#naechster-schnitt), seine
Mappings, Originalbelege, Import-/Einheitenowner und V2-Verbraucher bleiben
unverändert; Überschneidungen bei historischen Preiseinheiten und
Kursqualifikation benötigen denselben bestehenden Ownervertrag.

### Historischer PR-Abgleich vom 20.11.2026

Der damalige direkte Abruf der offenen Pull Requests am **20.11.2026** zeigte zehn offene PRs: #369 und die neun damals unveränderten älteren Heads unten. Diese Liste bleibt ausschließlich als historischer Snapshot erhalten; maßgeblich ist der [aktuelle Alt-PR-Abgleich](#pr-abgleich) oben. **#368 war gemergt und in v1.5.52 veröffentlicht**; er gehörte zum integrierten Nachweis und nicht mehr in diese offene Liste. Die damals offenen Änderungen waren nicht als integrierter Umfang des damaligen Main zu zählen. Historische PR-CI bleibt an den jeweiligen Head und tatsächlichen Testmerge gebunden.

| PR / Head | Tatsächlicher Scope gegenüber Main | Konsequenz für diesen Backlog |
|---|---|---|
| [#369](https://github.com/burckhju/trading-workspace/pull/369), bisheriger Docs-Head `84451218e525673de8728e075758b14082329e8d` | Nachweis- und Statuskonsolidierung in fünf Planungsdokumenten, ursprünglich gegen `254f0bbd…`; frühere CI vollständig erfolgreich auf Testmerge `483e468a81dfb002ddfee3b13da3c058d5c5d32b` | Der vorliegende Dokumentationsauftrag wird gegenüber v1.5.52 fortgeschrieben. Alte grüne CI ist ausdrücklich kein Nachweis des danach entstehenden Heads oder seines neuen Testmerges; keine Produktänderung und kein Softwaretag aus diesem PR |
| [#342](https://github.com/burckhju/trading-workspace/pull/342), Draft; `5d3f017d8f65a51b26ad8aeab3ca1364eff1796c` | Fünf UX-Koordinationsdokumente auf älterer Main-Basis; eigene grüne Neuqualifikation vom 13.11.2026 | Historischer UX-Priorisierungsvorschlag, keine aktuelle gesamtproduktweite Handlungsanweisung und keine menschliche UX-Abnahme |
| [#341](https://github.com/burckhju/trading-workspace/pull/341), Draft; `52640616ed7ef0e8c91f945905ad3857ff263fed` | Lokale Forschungsquellenprüfung im Learning-Owner; eigener Backlognachtrag. Runneränderung separat über #343 integriert | Forschungscode nicht als produktive Learningfähigkeit zählen; integrierten Runner nicht nochmals als fehlend führen |
| [#335](https://github.com/burckhju/trading-workspace/pull/335), Draft; `be746bfeb1b89846a127eaa3274662c8bab0ff05` | Atomare EUR-Bestandskorrektur mit vier neuen Dateien | Kein durchgeführter privater Währungsbackfill und kein Mainbestand; vorhandene Währungs-/Performanceowner bleiben maßgeblich |
| [#315](https://github.com/burckhju/trading-workspace/pull/315), Draft; `d9d85f1af3159c4356c8773d076decbf1dc604e4` | Früher Hinweisvertragsentwurf; auf Main bereits kanonische Zusammenführung unter `docs/ui/ux-3/` | Historische Quelle des Vertrags, kein zweiter Integrationsauftrag für bereits kanonisierte Inhalte |
| [#220](https://github.com/burckhju/trading-workspace/pull/220), offen, kein Draft; `40da0f23dea50cf6c70f1232f61ffd83f825dd19` | Drei Quellenrecherchedokumente | Recherche-/Providerbefunde nicht als neue Main-Adapter-/B58- oder Betriebsabdeckung ausgeben |
| [#207](https://github.com/burckhju/trading-workspace/pull/207), Draft; `85921b9a6db30028a25b9c69a3e9a97a50482c10` | Tatsächlicher PR-Diff enthält nur einen Hilfsworkflow, nicht den im Body beschriebenen integrierten Regelcode | Spätere eigenständige Main-Implementierungen über ihre heutigen Quellen nachweisen; #207 schließt keine vollständige Baseline |
| [#205](https://github.com/burckhju/trading-workspace/pull/205), Draft; `ba7f442a027c55fd3bb15ed6f77271690c8a9055` | Historienvorschlag und zwei Entwicklungsworkflows | Vorhandene spätere Main-Preis-/Chartpfade separat prüfen; alter Entwurf ist kein heutiger Abwesenheitsbeweis und keine historische Quellenabdeckung |
| [#197](https://github.com/burckhju/trading-workspace/pull/197), Draft; `08d2a5c9abe91ef518eb2c940eff9bbeceb073f8` | Forschungscollector mit begrenztem historischen Datenstichtag | Kein produktiver Feed und kein vollständiger Backtestnachweis |
| [#187](https://github.com/burckhju/trading-workspace/pull/187), Draft; `bad00a420f56994216ad1def6a580b00b0f5772f` | Rekonstruierte Hebeltrader-Regeln/Preview aus Importquellen | Keine Main-Regelfreigabe, laufende vollständige Überwachung oder Modellaktivierung daraus ableiten |

Die früher als offen genannten #204, #249, #259–#261, #263, #271, #278, #284/#285 und #297/#298 sowie nun #368 sind integriert. #90, #225 und #235 sind geschlossen, **nicht gemergt**; vorhandene spätere Lösungen werden über ihre eigenen Mainpfade belegt. Die Zuordnung wurde über PR-Metadaten und Git-Historie geprüft, nicht aus dem Wort „closed“ abgeleitet.

<a id="konfliktaufloesung"></a>
## Statusdrift und Auflösung

| Überholte Aussage | Aktuelle Einordnung |
|---|---|
| Kein vollständiger Checkout, Software 1.5.5 / PC 1.5.4 | Vollständiger Checkout und geprüfter Main/Tag v1.5.52. Letzter belegter PC-Stand weiterhin v1.5.51 aus #367; neuere historische Ursachenbeschreibung in #368. Frühere Zugriffsgrenzen bleiben historisch |
| Watchlist vollständig ungeprüft/offen | Fester persistenter 31er-Katalog ist implementiert, getestet und ausgeliefert; fachliche Abnahme und generischer Mitgliedschaftsumfang bleiben getrennt offen |
| Journal-/Materialisierungs-/Lesson-Korrekturwege noch zu implementieren oder zu integrieren | Echte persistierte Verarbeitung und native PostgreSQL-Browser-Korrekturen vorhanden. Offene Fach-/Bedienabnahme und weitere Umfänge getrennt |
| Trefferquote, Durchschnitt, Median, Profit-Faktor und Diagramme sämtlich geplant | Vier Kennzahlen und SELL-Beitragsgrafik ausgeliefert; noch fehlende weitere Anforderungen benötigen eigenen Vertrag/Nachweis |
| B07-/GOOD-Referenz und Kandidaten-Aktivierung/Rückkehr offen | Konkrete GOOD-Kandidatenreise technisch belegt; andere Modellfamilien bleiben eigenständig |
| Marktmodell/Relative Strength nur Modellinfrastruktur | Feste versionierte Berechnungen und echte Candidate-Consumer vorhanden; separate Governance-Entscheidung offen |
| #204/#249/#271 sowie v1.5.30/31 noch als aktueller Merge-/Releaseauftrag | Integriert bzw. veröffentlicht und im geprüften Produktstand enthalten; Vorbereitungstexte historisch |
| V2 noch nicht installiert / noch kein Zyklus | Durch spätere #367-Rückmeldung für v1.5.51 überholt. Technischer Betrieb dieses Stands belegt, Datenabdeckung nicht; kein Nachweis einer späteren Installation allein aus v1.5.52 abgeleitet |
| Sechs Produktfrist-Hinweise bedeuten sechs erkannte Fristen; vier offene Positionen sind der heutige Bestand | Der datierte v1.5.51-Lauf meldet sechs Datenwarnungen, null technische Fehler; der spätere damalige Readback betrifft vier offene Positionen. Fehlende Belege sind keine fachlichen Fristauslöser; heutiger Bestand und aktuelle Reasons unbekannt |
| #368 ist noch offen; Integration und Veröffentlichung von v1.5.52 fehlen | #368 ist gemergt, durch Main-CI qualifiziert und als v1.5.52 veröffentlicht. Diese technischen Arbeitsschritte sind abgeschlossen; PC-Anwendung und reale Wirkung bleiben gesondert nachzuweisen |
| Software v1.5.52 schließt die vier privaten Datenprobleme automatisch | Fix, Reparse-/Importfähigkeit und Veröffentlichung sind vorhanden. Erst datierter Readback des tatsächlich installierten Stands und der ausgeführten Ownerhandlungen belegt veränderte Datenabdeckung |
| Grüne CI des Docs-Heads `84451218…` gilt für dessen spätere Fortschreibung | Historischer Nachweis ausschließlich für Testmerge `483e468…` gegen `254f0bbd…`; ein neuer Docs-Head benötigt seine eigenen Prüfungen |
| V1-Nicht-Scope, technische Auslieferung oder Softwaretag beendet ursprünglichen Gesamtanspruch | Originalumfang bleibt offen, bis vollständig erfüllt oder ausdrücklich mit datierter Produktentscheidung geändert. Fehlende fachliche Abnahme bleibt bei abgeschlossener Implementierung/Qualifikation/Auslieferung sichtbar |

<a id="abnahmematrix"></a>
## Abnahmematrix – maßgebliche Teilfähigkeiten

Die Felder „Soll“ und „Nicht-Soll“ sind die vor einer Umsetzung zu prüfenden Abnahmegrenzen. Fachliche Entscheidungen fehlen nur für die jeweils betroffenen Reste; unabhängige freigegebene Arbeit bleibt möglich. „Abnahme nicht verifiziert“ entwertet keinen früheren Beleg, sondern begrenzt diese Prüfung. Bereichsziffern beziehen sich auf den Katalog. Lieferzielbuchstaben beziehen sich auf die Roadmap.

### PB-001

[Fachliche Domain Map und Architektur](#pb-001-domain)

<a id="pb-001-domain"></a>
<details>
<summary>PB-001 — Fachliche Domain Map und Architektur</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M0: Architektur. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: kein eigener FT-Bezug. Lieferziel: A–D. |
| Arbeitsstatus | Accepted (historische Dokumentbaseline; Zuständigkeitsnachweis bestätigt) |
| Abgeschlossener Teilumfang | Domain-/Ownergrundlage und konkrete getrennte Handoffs sind vorhanden; kein Architektur-Neubau. |
| Soll / Nicht-Soll | **Soll:** Kernobjekte, Schichten, Beziehungen und ein schreibender Owner je Objekt sind nachvollziehbar. **Nicht-Soll:** Keine Neuaufteilung der Pakete durch die acht Planungssichten. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung (begrenzter Dokumentabgleich). |
| Implementierung / Consumer | [docs/domain/DOMAIN_MAP.md](../../docs/domain/DOMAIN_MAP.md), [docs/foundation/ARCHITECTURE.md](../../docs/foundation/ARCHITECTURE.md) und tatsächliche Owner in `market`, `analysis`, `candidate`, `trade_plan`, `product_selection`, `trade_position` trennen Referenzfakten, Plan, Evaluation und tatsächliche Ausführung. Spätere ETF-/PriceBinding-/Währungsnachträge präzisieren die alte STOCK-Baseline. |
| Test / Commit | [tests/integration/backend/test_candidate_trade_plan_handoff.py](../../tests/integration/backend/test_candidate_trade_plan_handoff.py), [test_trade_plan_product_selection_handoff.py](../../tests/integration/backend/test_trade_plan_product_selection_handoff.py), [test_product_selection_trade_position_handoff.py](../../tests/integration/backend/test_product_selection_trade_position_handoff.py) prüfen Ownerübergaben mit konkreten Identitäten. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. |
| Fachliche Abnahme | DOMAIN_MAP v1.0 Approved/03.08.2026 und ARCHITECTURE v1.1 Approved bleiben historische Fachbaseline, kein neuer Gesamtentscheid. |
| Software-Auslieferung | Dokumentbaseline im aktuellen Repository; keine eigene Softwarefunktion. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Alte STOCK-only-/Ablaufformulierungen gegenüber ETF- und expliziten Handoffs noch nicht dokumentweit abgeglichen → Leser erkennt den jeweils geltenden Vertragsumfang → bestehende Foundation-/Domain-Dokumentation → spätere freigegebene Feature-/ADR-Nachträge → jede kollidierende Formulierung hat Versions-/Datumsbezug und verweist auf den maßgeblichen Vertrag; keine Änderung der Owner. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-002

[Durchgängiger Prozess und Übergaben](#pb-002-process)

<a id="pb-002-process"></a>
<details>
<summary>PB-002 — Durchgängiger Prozess und Übergaben</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M0: Spezifikationen; übergreifend M2–M9. Bereich/Querschnitt: Querschnitt: durchgängiger Arbeitsablauf/Bedienbarkeit. Bestehender Bezug: FT-005–FT-013. Lieferziel: B, D. |
| Arbeitsstatus | Accepted (historische Prozessbaseline); Business Review (gesamte aktuelle Nutzerreise) |
| Abgeschlossener Teilumfang | Technische Handoffs Candidate→Plan→Selection→Kauf und realer Vollverkauf→FT-011-Eignung sind implementiert; nicht erneut planen. |
| Soll / Nicht-Soll | **Soll:** Explizite Übergaben, konkrete historische Versionen und Korrekturen verbinden den Gesamtprozess. **Nicht-Soll:** Kein automatischer Handels- oder Interpretations-Orchestrator; kein Journalentwurf-Gate durch Performance. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme. |
| Implementierung / Consumer | [docs/domain/TRADING_PROCESS_MODEL.md](../../docs/domain/TRADING_PROCESS_MODEL.md); tatsächliche Services erzeugen getrennte CandidateEvaluation, immutable TradePlanVersion, ProductSelection, ExecutionRecord, Position und FT-011-Eignung. Die Journal-/Evidence-/Lesson-Strecke ist in PB-018/019 mit eigenen Verarbeitungs-, Consumer- und Testnachweisen belegt; die menschliche Gesamtprozessabnahme bleibt offen. |
| Test / Commit | [tests/integration/backend/test_candidate_trade_plan_handoff.py](../../tests/integration/backend/test_candidate_trade_plan_handoff.py), [test_trade_plan_product_selection_handoff.py](../../tests/integration/backend/test_trade_plan_product_selection_handoff.py), [test_product_selection_trade_position_handoff.py](../../tests/integration/backend/test_product_selection_trade_position_handoff.py); [tests/e2e/ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts), [ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. |
| Fachliche Abnahme | TRADING_PROCESS_MODEL v1.0 Approved/03.08.2026 bleibt erhalten; keine aktuelle menschliche Gesamtabnahme. |
| Software-Auslieferung | Bestehende Übergaben sind in v1.5.52 enthalten; spezifische Erweiterungen mit ihren Releasebelegen. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Eine datierte menschliche Gesamtabnahme der heutigen Abschluss-/Lernreise fehlt → Benutzer kann Abschluss, Korrektur, Journal und Lesson ohne Herkunftsverlust nachvollziehen → vorhandene FT-009/010/011/012-Consumer → synthetischer Referenztrade und fachliche Prüferrolle → dokumentierte Abnahme der vollständigen Nutzerreise einschließlich historischer Korrektur; Fehler bleiben präzise beim jeweiligen PB-018/019-Teilscope. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-003

[Benutzer- und Workspace-Grenze](#pb-003-workspace)

<a id="pb-003-workspace"></a>
<details>
<summary>PB-003 — Benutzer- und Workspace-Grenze</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M0: Architektur. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: FT-001; alle workspacegebundenen Consumer. Lieferziel: A–D. |
| Arbeitsstatus | Accepted (historischer PB-003-Beleg; technische Identitätsgrenzen vorhanden) |
| Abgeschlossener Teilumfang | Unsichtbarer Workspace und Owner-Isolation implementiert; keine neue Workspacearchitektur erforderlich. |
| Soll / Nicht-Soll | **Soll:** Bestehender unsichtbarer Workspace und Identitätsgrenzen bleiben erhalten. **Nicht-Soll:** Keine Multiuser-Erweiterung; Audit-Actor ist kein Authentifizierungsbeleg. |
| Befundklasse / Lückenart | Belegbar abgeschlossener enger Teilumfang; kein pauschaler Meilensteinabschluss. **Art der Restarbeit:** Kein eigenständiger offener Implementierungsrest im bestätigten Scope. |
| Implementierung / Consumer | [backend/app/core/identity/context.py](../../backend/app/core/identity/context.py), [backend/app/features/market/persistence/models.py](../../backend/app/features/market/persistence/models.py) und explizite `workspace_id`-Abfragen in den Fachservices erhalten unsichtbaren Workspace; er ist kein Multiuser-Authentifizierungsnachweis. |
| Test / Commit | [tests/integration/backend/database/test_chart_watchlist_postgres.py](../../tests/integration/backend/database/test_chart_watchlist_postgres.py) prüft fremde Workspace-/Ownerbindungen; Handoff- und REST-Tests der Fachfeatures. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. |
| Fachliche Abnahme | Historischer Accepted-Vermerk bleibt; kein Multiuser-/Auth-Umfang nachträglich angenommen. |
| Software-Auslieferung | Bestehender gemeinsamer Identitätsvertrag im veröffentlichten v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Kein eigenständiger nächster Auftrag für die historische Workspacebaseline. Neue Consumer müssen die vorhandenen Workspace-/Owner-Negativtests erhalten; Abschluss jeder solchen Erweiterung ist ein versionsgebundener Negativtest gegen fremde Identität. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-004

[Repositorystruktur](#pb-004-repository) · [Dokumentation und Spezifikationsführung](#pb-004-documentation) · [Terminologie](#pb-004-terminology) · [Entwicklungsstandards und Governance-Baselines](#pb-004-standards) · [Projektweite Spezifikationen](#pb-004-specifications)

<a id="pb-004-repository"></a>
<details>
<summary>PB-004 — Repositorystruktur</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M0: Repositorystruktur. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: kein eigener FT-Bezug. Lieferziel: A–D. |
| Arbeitsstatus | Technical Review — vollständiger Checkout und Struktur-/Diffprüfung abgeschlossen; keine neue Produktänderung. |
| Abgeschlossener Teilumfang | Der alte Zugriffsblocker ist geschlossen: vollständiger Git-Checkout, identischer Main-/Tagbezug und unveränderte Archivbaseline. Der aktuelle Diff beschränkt sich auf die fünf Planungs-/Verweisdokumente. |
| Soll / Nicht-Soll | **Soll:** Quell- und Dokumentstruktur sind nachvollziehbar, Aufgabenänderungen isoliert. **Nicht-Soll:** Keine Fachlogik- oder Laufzeitänderung. |
| Befundklasse / Lückenart | Belegbar abgeschlossener enger Teilumfang; kein pauschaler Meilensteinabschluss. **Art der Restarbeit:** Kein offener Rest im geprüften Struktur-/Checkoutumfang. |
| Implementierung / Consumer | Vollständiger Git-Checkout mit backend/frontend/docs/tests/scripts/docker/.github; geprüfter Produkt-Main und Tag v1.5.52 identisch auf c7db441de36297a98d47cdf28c64b4e5d9994692. Der frühere Main-/Tagbezug v1.5.51/254f0bbd… bleibt als datierter Erstprüfungsstand erhalten. Keine anwendbare AGENTS.md in der geprüften Repositorystruktur gefunden. |
| Test / Commit | Git-Objekt-/Statusprüfung; Originalarchivblob `919ed7570580b1d883a409f864ed15747fbfda3e`; vorhandene CI-Workflows und Lockdatei. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. |
| Fachliche Abnahme | Repositorystruktur ist technisch nachgewiesen; keine neue menschliche Foundation-Gesamtabnahme behauptet. |
| Software-Auslieferung | Vollständiger Quellbaum des veröffentlichten Tags liegt vor. |
| Betriebsnachweis | Nicht anwendbar: Prüf-/Repositorygrundlage, keine PC-Nutzerfunktion. |
| Restarbeit / nächste Abhängigkeit | Kein offener Struktur-/Checkoutrest dieses Auftrags. Künftige Änderungen verwenden denselben dokumentierten Repositoryaufbau; ihr Abschluss ist durch begrenzten Diff und vorhandene Qualitätsgates zu belegen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-004-documentation"></a>
<details>
<summary>PB-004 — Dokumentation und Spezifikationsführung</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M0: Dokumentation; M11: Dokumentationsreview. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: kein eigener FT-Bezug. Lieferziel: A–D. |
| Arbeitsstatus | Technical Review — dieser Nachweis-/Statusabgleich abgeschlossen; Business Review — weitergehende fachliche Gesamtabnahmen. |
| Abgeschlossener Teilumfang | Alle 63 ursprünglichen Inhaltsziel-Vorkommen und 76 bestehenden Teilfähigkeiten konsolidiert; am 20.11.2026 mit dem Main-Delta auf v1.5.52 fortgeschrieben. README-/Backlogkonflikte inhaltlich aufgelöst, neuer Main-Betriebsnachtrag erhalten, aktuelle Statusquelle und genau ein Folgeauftrag verbunden. Archiv und historische Freigaben erhalten; Format-/Link-/Konsistenzprüfung im Nachweisregister. |
| Soll / Nicht-Soll | **Soll:** Eine aktuelle Statusquelle; Baseline, Entscheidungen und Nachweise sind verknüpft. **Nicht-Soll:** Keine Fachlogik- oder Laufzeitänderung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Fachliche Prüfung der verbleibenden Produktanforderungen; Dokumentationsauftrag abgeschlossen. |
| Implementierung / Consumer | README, ROADMAP, PRODUCT_BACKLOG, Katalog und TRACEABILITY verwenden die bestehende Single-Status-Source-Struktur. Durch spätere Nachweise überholte Next-Step-/Release-/Checkoutaussagen sind korrigiert oder ausdrücklich historisiert. Die Fortschreibung trennt veröffentlichtes v1.5.52 von zuletzt belegtem v1.5.51-PC-Betrieb. |
| Test / Commit | Originalzuordnung, bestehende PB-/FT-/M-Kennungen, 76 eindeutige Teilfähigkeiten, lokale Pfade/Anker, Tabellen, UTF-8/LF, unverändertes Archiv und historischer Traceabilityblock sowie git diff --check geprüft. Keine Produktdatei geändert. |
| Fachliche Abnahme | Historische Freigaben bleiben historisch; kein automatisches neues Approved für das Gesamtziel. |
| Software-Auslieferung | Planungsdokumente im Repository; dieser Dokumentationsdiff separat nachweisbar. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Fachliche Gesamtakzeptanz der weitergehenden ursprünglichen Ziele ist nicht durch Dokumentkonsolidierung erteilt → fachlich angenommener Zielumfang → bestehende Product-/Domain-Owner → die je Teilfähigkeit präzisierten Entscheidungen und Nachweise → datierte Annahme oder ausdrücklich dokumentierte Umfangsänderung je betroffenem Rest. Dieser Statusabgleich selbst ist abgeschlossen; keine zweite aktuelle Aufgabenliste. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-004-terminology"></a>
<details>
<summary>PB-004 — Terminologie</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M0: Terminologie. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: kein eigener FT-Bezug. Lieferziel: A–D. |
| Arbeitsstatus | Business Review (vorhandene Terminologie; Freigabe offen) |
| Abgeschlossener Teilumfang | Das Glossar fehlt nicht; bisheriger Rest „GLOSSARY-Inhalt nicht eigenständig verifiziert“ ist durch Lesen abgearbeitet. |
| Soll / Nicht-Soll | **Soll:** Begriffe trennen Fakten, Plan, Bewertung und Beobachtung. **Nicht-Soll:** Keine Fachlogik- oder Laufzeitänderung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Fachliche Entscheidung/Prüfung. |
| Implementierung / Consumer | [docs/foundation/GLOSSARY.md](../../docs/foundation/GLOSSARY.md) v1.0 ist vorhanden und trägt Review. Sie trennt TradePlan/Trade/Position/Execution/Observation/Review/ModelVersion; fachliche Ownerverträge konkretisieren diese Begriffe. |
| Test / Commit | GLOSSARY-Volltext/Metadaten und verwendete Domainmodelle geprüft; keine ausführbare Fachfreigabe. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. |
| Fachliche Abnahme | GLOSSARY bleibt explizit Review; keine dokumentierte Freigabe nachgetragen. |
| Software-Auslieferung | Terminologiedokument vorhanden im Main; keine eigene Softwareauslieferung. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Glossar bleibt Review und später ergänzte Begriffe sind nicht vollständig abgestimmt → gleiche Begriffe für Ausführungsfakt, Plan, indikative Bewertung und Beobachtung → bestehendes GLOSSARY/Domainverträge → fachlicher Ownerreview der relevanten neuen Begriffe → datierter dokumentierter Begriffs-/Freigabeentscheid mit Verweisen; keine stillen fachlichen Umdeutungen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-004-standards"></a>
<details>
<summary>PB-004 — Entwicklungsstandards und Governance-Baselines</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M0: Entwicklungsstandards. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: kein eigener FT-Bezug. Lieferziel: A–D. |
| Arbeitsstatus | Business Review (Standards vorhanden und Gates umgesetzt; formale Freigaben offen) |
| Abgeschlossener Teilumfang | Entwicklungs-/Prüfprozess ist dokumentiert und tatsächlich durch CI unterstützt; kein Neuaufbau erforderlich. |
| Soll / Nicht-Soll | **Soll:** Definition of Ready, getrennte Prüf-/Abnahmeschritte und Modellfreigaben sind verbindlich. **Nicht-Soll:** Keine Fachlogik- oder Laufzeitänderung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Fachliche Entscheidung. |
| Implementierung / Consumer | [docs/technical/FEATURE_LIFECYCLE.md](../../docs/technical/FEATURE_LIFECYCLE.md) v1.1 definiert Rollen, DoR, DoD, technische/fachliche Prüfung, Abnahme, Auslieferung, Beobachtung; Status Review und Freigegeben durch/Freigabedatum „noch offen“. CODING_STANDARDS/DEVELOPMENT_GUIDE und vorhandene Workflows operationalisieren technische Gates. |
| Test / Commit | Workflow-/Dokumentquellen und Reviewmetadaten geprüft; erfolgreiche Main-CI belegt angewandte technische Gates, nicht Fachfreigabe der Standards. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. |
| Fachliche Abnahme | REQUIREMENTS v0.2, MODEL_BOOK v0.2 und FEATURE_LIFECYCLE v1.1 tragen weiterhin Review; keine Freigabe behaupten. |
| Software-Auslieferung | Dokumente/Gates in v1.5.52 enthalten. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Formale Freigaben der drei Review-Baselines fehlen → klare Verantwortung und akzeptierte DoR/DoD/Modellgrenzen → bestehende Foundation-/Technical-Dokumente → Product Owner/Modellverantwortlicher bewertet vorhandene Inhalte → je Dokument datierter Freigabeentscheid oder konkret benannte Änderungsanforderungen; grüne CI ersetzt ihn nicht. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-004-specifications"></a>
<details>
<summary>PB-004 — Projektweite Spezifikationen</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M0: Spezifikationen. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: bestehende FT-001–FT-013 und spätere belegte Erweiterungen. Lieferziel: A–D. |
| Arbeitsstatus | Analysis (vorhandene Featureverträge; ursprüngliche Restumfänge noch zu spezifizieren) |
| Abgeschlossener Teilumfang | Implementierte FT-Verträge werden nicht erneut zur Spezifikation eingeplant. |
| Soll / Nicht-Soll | **Soll:** Originalziele haben testbare Verträge mit Soll, Nicht-Soll und Entscheidungskette. **Nicht-Soll:** Ein enger V1-Vertrag entfernt nicht automatisch den weiteren Roadmapanspruch. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Fachliche Entscheidung/Spezifikation. |
| Implementierung / Consumer | FT-001–013 und spätere FT-019/020-Verträge/ADRs bestehen; FT-007-Versionierung, FT-008-Eligibility und FT-010-Ausführungen sind tatsächlich implementiert. Generischer Scanner, Marktbreite, Produktscore und Produktwechsel haben keine vollständige freigegebene Gesamtbeschreibung. |
| Test / Commit | Gelesene Feature-/ADR-/Service-/Testketten; reine Verzeichnisexistenz nicht als vollständige Spezifikation gewertet. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. |
| Fachliche Abnahme | Featurebezogene historische Freigaben bleiben erhalten; REQUIREMENTS als projektweite Baseline Review. |
| Software-Auslieferung | Bestehende Spezifikationen im Main; verbleibende Funktionen nicht durch v1.5.52 abgenommen. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Ursprüngliche offene Umfänge ohne testbare Gesamtgrenze → bearbeitbarer Fachauftrag → bestehende zugehörige FT-Owner → jeweilige Umfangs-/Datenentscheidung → jeder betroffene Einzelanker besitzt Soll/Nicht-Soll, Benutzerpfad, Fehlerfälle und prüfbare Abnahmekriterien; maßgeblich sind die dort beschriebenen Reste, keine neue parallele Aufgabenliste. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-005

[FT-001 Feature Book](#pb-005-spec)

<a id="pb-005-spec"></a>
<details>
<summary>PB-005 — FT-001 Feature Book</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M0: Spezifikationen; M1: Basiswerte. Bereich/Querschnitt: 1; Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: FT-001. Lieferziel: A. |
| Arbeitsstatus | Approved for Build (historische FT-001-Baseline; umgesetzt) |
| Abgeschlossener Teilumfang | FT-001-Spezifikation und deren bestehende Umsetzung sind vorhanden; keine Neuimplementierung. |
| Soll / Nicht-Soll | **Soll:** Basiswert-/Listing-Vertrag und Regeln sind referenzierbar. **Nicht-Soll:** Keine Ableitung aktueller ETF-Grenzen allein aus der alten Aktienbaseline. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachliche Dokumentfreigabe. |
| Implementierung / Consumer | [docs/features/underlying/REQUIREMENTS.md](../../docs/features/underlying/REQUIREMENTS.md) und [FEATURE.md](../../docs/features/underlying/FEATURE.md) spezifizieren Underlying/Listing; [docs/implementation/MARKET_CHARTS.md](../../docs/implementation/MARKET_CHARTS.md) präzisiert ETF-Zulassung. Aktueller `UnderlyingService` und Chart-Setup verwenden dieselben Marketowner. |
| Test / Commit | [tests/unit/backend/features/market/test_service_layer.py](../../tests/unit/backend/features/market/test_service_layer.py); [tests/integration/backend/database/test_chart_watchlist_postgres.py](../../tests/integration/backend/database/test_chart_watchlist_postgres.py) inkl. ETF-/Indexgrenzen. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. |
| Fachliche Abnahme | Historische Approved-for-Build-Baseline bleibt; ETF-Erweiterung nicht als rückwirkende STOCK-Freigabe ausgeben. |
| Software-Auslieferung | Implementierungsfolge im heutigen v1.5.52; ursprünglicher Spezifikationsstatus bleibt historisch. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Historische STOCK-Angaben und ETF-Ergänzung müssen eindeutig versioniert gelesen werden → Benutzer/Entwickler kennt zulässige Instrumentarten → FT-001-Featurebook plus FT-006-Chart-Nachtrag → bestehende ETF-Entscheidung → dokumentierter Review ordnet ETF zum späteren Scope und erhält direkte Indizes außerhalb Wertpapierlistings. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-006

[Basiswerte, Listings und Identitäten im Backend](#pb-006-underlying)

<a id="pb-006-underlying"></a>
<details>
<summary>PB-006 — Basiswerte, Listings und Identitäten im Backend</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M1: Basiswerte. Bereich/Querschnitt: 1. Bestehender Bezug: FT-001. Lieferziel: A. |
| Arbeitsstatus | Released (historischer FT-001-Kern); Business Review (Abnahmenachweis späterer Eingabe-/ETF-Erweiterungen); Implementierung und Auslieferung abgeschlossen. |
| Abgeschlossener Teilumfang | Stammdatenservice inklusive Schutzregeln und integrierter Formularidentitätskorrektur abgeschlossen. |
| Soll / Nicht-Soll | **Soll:** Stabile Basiswert-/Listing-Identität, Änderungs- und Löschschutz; aktuelle Instrumentgrenzen beachten. **Nicht-Soll:** Indexreferenzen nicht als synthetische Wertpapierlistings anlegen; keine stille SHORT-Erweiterung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme (spätere Erweiterungen). |
| Implementierung / Consumer | [backend/app/features/market/service/service.py](../../backend/app/features/market/service/service.py): create/update/deactivate/reactivate/verify/delete/search mit atomarem Audit, Uniqueness, referenziertem Löschschutz und Optimistic Locking. [listing_service.py](../../backend/app/features/market/service/listing_service.py) separiert Listings. STOCK/ETF über bestehende Domainenum; keine synthetischen Indexlistings. |
| Test / Commit | [tests/unit/backend/features/market/test_service_layer.py](../../tests/unit/backend/features/market/test_service_layer.py), [tests/e2e/ft001-underlyings.spec.ts](../../tests/e2e/ft001-underlyings.spec.ts), [tests/e2e/underlying-form-isolation.spec.ts](../../tests/e2e/underlying-form-isolation.spec.ts), Watchlist-PostgreSQL-Tests. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer PB-006 Done/FT-001-Kern erhalten. Neuere Eingabe-/ETF-UX keine neu erfundene Fachabnahme. |
| Software-Auslieferung | [#249](https://github.com/burckhju/trading-workspace/pull/249) wurde als `79c5e0f4` integriert; heutiger v1.5.52 enthält es und ETF-Setup. Der alte offene-PR-Rest ist überholt. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Aktuelle menschliche Abnahme der STOCK-/ETF-Nutzerpfade fehlt → stabile Anlage/Bearbeitung ohne Identitätswechsel → vorhandener FT-001-Marketowner → synthetische STOCK-/ETF-Referenzfälle und fachlicher Prüfer → dokumentierte erfolgreiche Anlage/Änderung/Deaktivierung, Konflikt-/Löschschutz sowie Rückkehrnavigation mit unveränderter ID; kein erneuter [#249](https://github.com/burckhju/trading-workspace/pull/249)-Implementierungsauftrag. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-007

[Basiswertverwaltung in der Oberfläche](#pb-007-underlying-ui)

<a id="pb-007-underlying-ui"></a>
<details>
<summary>PB-007 — Basiswertverwaltung in der Oberfläche</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M1: Basiswerte. Bereich/Querschnitt: 1; Querschnitt: durchgängiger Arbeitsablauf/Bedienbarkeit. Bestehender Bezug: FT-001. Lieferziel: A. |
| Arbeitsstatus | Released (historischer PB-007-Umfang); Business Review (aktuelle Nutzerabnahme der Folgekorrekturen); technische Qualifikation und Auslieferung abgeschlossen. |
| Abgeschlossener Teilumfang | Die früher offenen Formular-/Navigationseinträge sind integriert und technisch qualifiziert. |
| Soll / Nicht-Soll | **Soll:** Suchen, anlegen, ändern und deaktivieren über denselben fachlichen Owner. **Nicht-Soll:** Kein konkurrierender Stammdatenbestand in UI oder Workspace. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme. |
| Implementierung / Consumer | [frontend/src/features/market/pages/UnderlyingFormPage.tsx](../../frontend/src/features/market/pages/UnderlyingFormPage.tsx) ruft bestehenden create/update-Client mit Actor-/Identitätsschutz auf; UnderlyingDetailPage führt verify/deactivate/reactivate/delete über Marketowner aus. Listenrückkehr und Pending-/Aktivitätsguards sind vorhanden. |
| Test / Commit | [frontend/src/features/market/pages/UnderlyingFormIsolation.test.tsx](../../frontend/src/features/market/pages/UnderlyingFormIsolation.test.tsx), [UnderlyingNavigation.test.tsx](../../frontend/src/features/market/pages/UnderlyingNavigation.test.tsx); [tests/e2e/underlying-form-isolation.spec.ts](../../tests/e2e/underlying-form-isolation.spec.ts), [underlying-list-return.spec.ts](../../tests/e2e/underlying-list-return.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer PB-007 Done erhalten; keine menschliche Neuabnahme behauptet. |
| Software-Auslieferung | [#249](https://github.com/burckhju/trading-workspace/pull/249) `79c5e0f4` und [#204](https://github.com/burckhju/trading-workspace/pull/204) `5a18716f` auf Main; beide in v1.5.52 enthalten. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Menschlicher Bediennachweis der zusammengeführten Formular-/Rückkehrstrecke fehlt → Nutzer kehrt ohne verlorenen Listen-/Datensatzkontext zurück → vorhandene Market-Seiten/Navigation → konkrete geprüfte Version und fachlicher Prüfer → datierte Bedienabnahme von Anlegen/Bearbeiten/Abbrechen/Rückkehr und Wechsel bei ausstehender Antwort; [#204](https://github.com/burckhju/trading-workspace/pull/204)/#249 nicht erneut implementieren. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**A: Navigation — Nachweisfortschreibung 2026-10-25:** Der bestehende
[PR #204](https://github.com/burckhju/trading-workspace/pull/204) integriert Main
`fbd77fb94947a1fdbfc0aeb90811353fae655a59` / v1.5.14 konfliktfrei und erhält seine
veröffentlichte Historie. Die vorhandene URL-Navigation und der Formularschutz
bleiben unverändert; ergänzt werden gezielte Testverträge und aktuelle
Nachweise. Die [Navigationsqualifikation](../implementation/UNDERLYING_NAVIGATION_QUALIFICATION.md)
bindet A01–A14, die ausführbaren Quelltrees, 122 fokussierte Tests,
780 vollständige Frontendtests sowie 24 synthetische Browserfälle ohne Retry.
Die vollständigen aktuellen CI-Ergebnisse einschließlich beider Finanz- und
beider Lern-Ownerfälle werden im PR an den tatsächlichen Checkout/Tree gebunden.
Historische v1.5.11-Erfolge sind kein neuer Integrationsnachweis. Main-Merge,
Veröffentlichung, menschliche Abnahme und PC-Betrieb werden nicht vorweggenommen;
der neue Candidate-Governance-Auftrag B bleibt unberührt.

**Nachweisfortschreibung 2026-10-20:** Der ursprüngliche Formularschutz aus
[PR #249](https://github.com/burckhju/trading-workspace/pull/249) wurde am
18.10.2026 gemergt. Die Folgekorrektur auf Basis von
`254fe35b76027b72cd989715e17bd0ae55af55eb` behandelt zwei verbliebene Randfälle:
gleichwertige Querykodierungen dürfen bewusst bearbeitete Eingaben derselben
Formularinstanz nicht durch erneutes Laden überschreiben; alte Speicherantworten
dürfen bereits nach dem Commit der Zielansicht nicht mehr navigieren. Dazu gehören
ein stabiler Querysnapshot je Formularinstanz und eine Aktivitätsbereinigung in
der Layout-Phase, getrennt vom weiterhin passiven Ladeeffekt.

</details>

</details>

### PB-008

[FT-001 Integration und Abnahme](#pb-008-underlying-acceptance)

<a id="pb-008-underlying-acceptance"></a>
<details>
<summary>PB-008 — FT-001 Integration und Abnahme</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M1: Basiswerte. Bereich/Querschnitt: 1; Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: FT-001. Lieferziel: A. |
| Arbeitsstatus | Accepted (historischer Abnahmekern); Business Review (neuere Erweiterungen) |
| Abgeschlossener Teilumfang | Historische Implementierungs-/Dokumentationsfertigstellung und heutige technische Suite belegt; alter fehlender Checkout/grundsätzlich unausführbare Tests kein aktueller Blocker. |
| Soll / Nicht-Soll | **Soll:** Integration und Abnahme haben einen datierten, versionsgenauen Beleg. **Nicht-Soll:** Ein grüner Lauf ersetzt keine menschliche Fachabnahme. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Fachabnahme neuer Umfänge. |
| Implementierung / Consumer | [docs/planning/SPRINT_2_CLOSEOUT.md](../../docs/planning/SPRINT_2_CLOSEOUT.md) belegt vertikale FT-001-Implementierung; [docs/planning/reviews/sprint-2/STEP15_REVIEW.md](../../docs/planning/reviews/sprint-2/STEP15_REVIEW.md) dokumentiert technischen/dokumentarischen Abschluss. Damals offener finaler Foundation-Compose/Playwrightlauf ist historisch; aktuelle Suite existiert und ist grün. |
| Test / Commit | [tests/e2e/foundation.spec.ts](../../tests/e2e/foundation.spec.ts), [tests/e2e/ft001-underlyings.spec.ts](../../tests/e2e/ft001-underlyings.spec.ts) plus Main-CI; keine historische Testzahl als neuer eigener Lauf. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer Accepted-Kern bleibt; Abschlussdokument selbst nennt produktiven finalen Lauf damals offen. Neuere ETF/Formular-UX nicht automatisch mitabgenommen. |
| Software-Auslieferung | Aktueller v1.5.52 enthält die Implementierung und erfolgreiche reguläre Suite. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Gesonderte Abnahme nachfolgender ETF-/UI-Erweiterungen fehlt → klarer akzeptierter Benutzerumfang → FT-001-Owner → PB-006/007-Prüffälle → datierter Abnahmebeleg nennt genaue Version, Fälle und Restpunkte; ursprüngliche Accepted-Aussage bleibt unverändert. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-009

[Börsen und Handelsplätze](#pb-009-venues)

<a id="pb-009-venues"></a>
<details>
<summary>PB-009 — Börsen und Handelsplätze</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M1: Börsen und Handelsplätze. Bereich/Querschnitt: 1. Bestehender Bezug: FT-002. Lieferziel: A. |
| Arbeitsstatus | Released (bestehende FT-002-Verwaltung) |
| Abgeschlossener Teilumfang | Kontrollierte Börsen-/Handelsplatzverwaltung und Listingverwendung abgeschlossen; kein fehlender Verwaltungsservice. |
| Soll / Nicht-Soll | **Soll:** Providerneutrale, stabile Identität und Lifecycle; historische Referenzen bleiben gültig. **Nicht-Soll:** Stammdaten sind weder Kursquelle noch Produktscore oder Benutzerwahl. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Daten (konkrete aktive Zuordnungen). |
| Implementierung / Consumer | [backend/app/features/market/service/trading_venue_administration.py](../../backend/app/features/market/service/trading_venue_administration.py): eindeutiger MIC, create/update/deactivate/reactivate, Versionguard, Audit in gemeinsamer UoW. [frontend/src/features/market/pages/TradingVenueAdminPage.tsx](../../frontend/src/features/market/pages/TradingVenueAdminPage.tsx) nutzt diesen Owner; Listings referenzieren stabile Venue-ID. |
| Test / Commit | [tests/e2e/ft002-trading-venues.spec.ts](../../tests/e2e/ft002-trading-venues.spec.ts), [tests/e2e/reference-data-consolidation.spec.ts](../../tests/e2e/reference-data-consolidation.spec.ts), Market-Admin-/Referenztests. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historische Sprint-7A-Release-Evidence PR [#8](https://github.com/burckhju/trading-workspace/pull/8) / `7f39bc0` bleibt; neue menschliche Gesamtfreigabe nicht abgeleitet. |
| Software-Auslieferung | Historisch Released; enthalten und regressionsgeprüft in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Die tatsächliche Handelsplatz-/Kalenderzuordnung produktiver Instrumente ist separat zu prüfen → Benutzer erkennt richtige Identität/Handelssitzung → vorhandene Market-/TC-001-Owner → zugängliche Quelldokumente und lokale Readbacks → je betroffenem Instrument belegte Venue-/Währungs-/Kalenderbindung oder präzise Datenlücke. Allgemeine Verwaltung nicht neu bauen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-010

[Emittenten](#pb-010-issuers)

<a id="pb-010-issuers"></a>
<details>
<summary>PB-010 — Emittenten</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M1: Emittenten. Bereich/Querschnitt: 1. Bestehender Bezug: FT-003. Lieferziel: A. |
| Arbeitsstatus | Released (bestehende FT-003-Verwaltung) |
| Abgeschlossener Teilumfang | Emittentenverwaltung und Verwendung in Optionsscheinstammdaten implementiert. |
| Soll / Nicht-Soll | **Soll:** Providerneutrale, stabile Identität und Lifecycle; historische Referenzen bleiben gültig. **Nicht-Soll:** Stammdaten sind weder Kursquelle noch Produktscore oder Benutzerwahl. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Daten (reale Instrumentzuordnung). |
| Implementierung / Consumer | [backend/app/features/market/service/issuer_administration.py](../../backend/app/features/market/service/issuer_administration.py): globale Issuer-ID, LEI-Eindeutigkeit, create/update/deactivate/reactivate, optimistic Versionguard und atomarer Audit. IssuerAdminPage konsumiert denselben Owner; WarrantService prüft Issuerreferenz. |
| Test / Commit | [frontend/src/features/market/pages/IssuerAdminPage.test.tsx](../../frontend/src/features/market/pages/IssuerAdminPage.test.tsx); FT-004-/Reference-Data-Regressionen. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer Released-Stand bleibt, ursprüngliche RC-Notiz historisch. Keine aktuelle menschliche Liveabnahme. |
| Software-Auslieferung | Bestehende Verwaltung im veröffentlichten v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Reale Issuer-/Dokumentquellenzuordnung des betroffenen Bestands nicht vollständig belegt → nachvollziehbarer Emittent und Originalbedingungen → vorhandene Market-/Product-Owner → passende Originalproduktdokumente → bestätigte exakte Issuer-/Produktidentität oder ein konkret ausgewiesener Zuordnungskonflikt je Fall. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-011

[Instrumente und Optionsscheine](#pb-011-warrants)

<a id="pb-011-warrants"></a>
<details>
<summary>PB-011 — Instrumente und Optionsscheine</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M1: Instrumente; Optionsscheine. Bereich/Querschnitt: 1. Bestehender Bezug: FT-004. Lieferziel: A. |
| Arbeitsstatus | Released (historischer FT-004-Kern); Business Review (neuere UI-/Datenabnahme); Implementierung und Auslieferung einschließlich [#285](https://github.com/burckhju/trading-workspace/pull/285) abgeschlossen. |
| Abgeschlossener Teilumfang | Instrument-/Terms-/Listingverwaltung und [#285](https://github.com/burckhju/trading-workspace/pull/285)-UI-Konsolidierung technisch abgeschlossen und ausgeliefert. |
| Soll / Nicht-Soll | **Soll:** Providerneutrale, stabile Identität und Lifecycle; historische Referenzen bleiben gültig. **Nicht-Soll:** Stammdaten sind weder Kursquelle noch Produktscore oder Benutzerwahl. |
| Befundklasse / Lückenart | Vorhandene Funktion; reale Daten-/Entscheidungsblockade oder fehlender Betriebswirkungsnachweis einer ausgelieferten Korrektur; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Daten/Prüfung. |
| Implementierung / Consumer | [backend/app/features/product/service/application.py](../../backend/app/features/product/service/application.py): WarrantService erstellt/liest Instrument, historische TermsVersion und Listing getrennt, prüft Referenzen und eindeutige Kennungen. `frontend/src/features/product/` enthält den konsolidierten Verwaltungsweg; konkrete Produktbelege und Providerdaten bleiben eigene Owner. |
| Test / Commit | [tests/integration/backend/database/test_warrant_creation_listing_postgres.py](../../tests/integration/backend/database/test_warrant_creation_listing_postgres.py); [tests/e2e/warrant-admin-consolidation.spec.ts](../../tests/e2e/warrant-admin-consolidation.spec.ts), [warrant-listing-without-symbol.spec.ts](../../tests/e2e/warrant-listing-without-symbol.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. Zusätzliche v1.5.52-Nachweise: [Parserfälle](../../tests/unit/backend/providers/test_product_review_documents.py), [Originalupgrade](../../tests/unit/backend/features/product/test_product_document_reparse.py), [sequenzielle und konkurrierende PostgreSQL-Upgrades](../../tests/integration/backend/database/test_product_document_reparse_postgres.py), [Kalender-/Importfälle](../../tests/unit/backend/features/market_data/test_review_calendars.py); tatsächlich in der neuen [Main-CI](#nachweisregister) ausgeführt. |
| Fachliche Abnahme | Historischer FT-004-Scope und explizite Mergefolge [#284](https://github.com/burckhju/trading-workspace/pull/284)→[#285](https://github.com/burckhju/trading-workspace/pull/285) bleiben; keine neue gesamte Stammdaten-/Providerabnahme. |
| Software-Auslieferung | Historisch v0.9.0-warrants/#13; [#285](https://github.com/burckhju/trading-workspace/pull/285) als `f8f61a11` integriert und in v1.5.52 enthalten. Früher ausstehender Mergeauftrag ist historisch. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Produktive Originalbedingungen/Termine und deren exakte Zuordnung fehlen teils → Nutzer erhält gültige Produkt-/Terminbelege → bestehender Product-/Market-Data-Owner → lesende Positionsdiagnose und Originalquellen → je betroffenem Produkt Versions-/Identitäts-/Zeitnachweis oder konkrete Beschaffungs-/Konfliktbegründung; siehe einzigen nächsten Auftrag. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

#### Lokale Qualifikation der UI-Konsolidierung am 25.10.2026

Der Implementierungsstand `2a743463b381276baa291c27829709d74ae0b1e4` wurde
anschließend konfliktfrei mit dem zwischenzeitlich integrierten Main
`17d5891e0ff6e89ced73d587addb28589f5a292f` (#282) zusammengeführt. Produktcode
und zugehörige Browserfälle blieben dabei bytegleich. Die bereits auf Main
vorhandene Version 1.5.20 wurde unverändert übernommen; gegenüber Main gibt es
keine Änderung an Versionsdateien, Produkt-API oder Datenbankverträgen.

Die fokussierten und nativen lokalen Produktprüfungen unten wurden auf dem
unveränderten Implementierungsstand durchgeführt; der vollständige Frontend-Check
wurde nach der Main-Integration nochmals erfolgreich ausgeführt. Die abschließende
Diffprüfung war sauber. CI gehört zum tatsächlichen PR-Head und wird mit dessen
Workflow- und Artefaktlinks im PR ausgewiesen.

| Ebene | Ausgeführter Befehl / Umgebung | Ergebnis |
|---|---|---|
| Vollständiges Frontend | `bash scripts/check-frontend.sh`, Node 22.16.0 / npm 10.9.2 | Exit 0: Typecheck, ESLint, Prettier, 863 Tests in 126 Dateien, Coverage-Gates und Produktionsbuild erfolgreich. Statements/Lines 93,89 %, Branches 86,58 %, Functions 86,73 %. |
| Fokussierte simulierte UI | `npm run test -- src/features/product/pages --maxWorkers=1 --minWorkers=1`; zusätzlich Identifier-, Evidence- und NavigationGuard-Tests | 59 Seitentests und 26 Komponenten-/Guard-Tests erfolgreich; im vollständigen Frontendlauf enthalten, keine zusätzlichen nativen Persistenznachweise. |
| Backend-Verträge | `PYTHONPATH=backend:. python -m pytest -c backend/pyproject.toml tests/unit/backend/features/product -q`, Python 3.12.14 | 105 Tests erfolgreich; umfasst atomare Anlage, Bedingungen, Kennungskorrektur, Strike-Währung und geschützte Löschung. |
| Native PostgreSQL-Transaktion | Mit ausschließlich lokalem `TRADING_WORKSPACE_TEST_DATABASE_URL`: `PYTHONPATH=backend:. python -m pytest -c backend/pyproject.toml tests/integration/backend/database/test_warrant_creation_listing_postgres.py -q` | 2 Tests erfolgreich: gemeinsamer Commit und vollständiger Rollback nach Parent-Insert. Zufälliges isoliertes Testschema, anschließend entfernt. |
| Tatsächlicher Browser | Aus `frontend`: `npm run e2e -- warrant-admin-consolidation.spec.ts warrant-listing-without-symbol.spec.ts iv-data-evidence.spec.ts ft008-product-selection.spec.ts trade-plan-warrant-identity.spec.ts --workers=1 --reporter=list,html` | 10/10 Chromium-Tests, kein Skip/Retry/Flaky: sechs mit synthetischen API-Antworten, vier über echtes Backend und PostgreSQL. Desktop 1440 und schmal 390 Pixel; bestehender Belegtest zusätzlich 320/768. 18 Bildanhänge; repräsentative Ansichten visuell geprüft. |

Die native Browserprüfung verwendete eine eigens erzeugte lokale Datenbank mit
PostgreSQL 17.6 und den vorhandenen Alembic-Migrationen bis `20261017_0047`,
Playwright 1.55.0 / Chromium 140 unter Node 24.22.1 / npm 11.9.0 und
`TRADE_E2E_WRITES_ALLOWED=1`. Der vollständige Frontend-Check lief getrennt
unter der projektgepinnten Node-Version 22.16.0. Externe
Marktdaten-, Monitoring- und Benachrichtigungsjobs waren ausgeschaltet. Die
Datenbank und Dienste wurden ausschließlich für diese synthetische Prüfung
verwendet. Das ist kein Nachweis einer Installation auf dem Benutzer-PC.

Der erste vollständige Frontendlauf zeigte zwei Tests, die auf noch gesperrte
Ladebuttons klickten; die Tests warten jetzt ausdrücklich auf Bedienbereitschaft.
Der Browserlauf belegte zusätzlich eine Lücke im Tab-Umlauf des nativen
Verwerfungsdialogs; ein expliziter Fokusumlauf schließt sie. Die vollständigen
Prüfungen wurden anschließend erfolgreich wiederholt. Keine Fachassertion wurde
hierfür entfernt. Vorherige in der Prozess-Sandbox hängende Teststarts und der
Node-24/jsdom-Kompatibilitätsfehler werden nicht als bestandene Läufe gewertet.

#### Gemeinsame Vorabprüfung und Mergefreigabe

Die gemeinsame lokale Vorabprüfung von #284
(`a3e6e4450d0003c05eb181c65d377c48ec600ed6`) und #285
(`e58ac0e4d1448bbba9f296d77e98965e508d1366`), Tree
`ff8137ffaac87e2c7adf665f93707497ca5bb5ea`, bestand den vollständigen
Frontend-Check mit 952 Tests in 128 Dateien sowie elf Browserfälle ohne Skip,
Retry oder Flaky-Ergebnis: acht mit API-Fixtures, drei über echtes Backend und
PostgreSQL. Der gemeinsame Reparatur-/Rückkehr-/Neubewertungs-/Auswahl-/BUY-Ablauf
und der unabhängige Code-/Dokumentationsabgleich waren erfolgreich. Die genauen
Heads, Befehle und Nachweise stehen in
[PR #285](https://github.com/burckhju/trading-workspace/pull/285).

Der Nutzer hat am 26.10.2026 die Reihenfolge #284 mergen, #285 auf den neuen
Main bringen und nach erfolgreicher finaler CI ebenfalls mergen ausdrücklich
freigegeben. Der lokale Vorabnachweis ersetzt die CI auf diesem tatsächlichen
Integrationsstand nicht. Die übernommene Main-Version bleibt unverändert;
eine PC-Installation oder fachliche Gesamtfreigabe wird damit nicht behauptet.

</details>

</details>

### PB-012

[Watchlist](#pb-012-watchlist) · [Kandidatenqualifikation](#pb-012-candidate) · [Scanner und Scanner-Modell](#pb-012-scanner)

<a id="pb-012-watchlist"></a>
<details>
<summary>PB-012 — Watchlist</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M2: Watchlist. Bereich/Querschnitt: 3. Bestehender Bezug: FT-005. Lieferziel: A. |
| Arbeitsstatus | Business Review (fachliche Nutzer-/Datenabnahme der festen Chart-Watchlist); Implementierung, technische Qualifikation und Auslieferung abgeschlossen. Analysis (generischer Watchlistumfang). |
| Abgeschlossener Teilumfang | Persistente feste 31er-Watchlist samt einmaliger Einrichtung, Schedulerintegration und Chartconsumer ist technisch abgeschlossen und ausgeliefert. Die frühere pauschale Aussage „Watchlist nicht verifiziert“ ist durch die getrennten Implementierungs-, Test- und Auslieferungsnachweise ersetzt. |
| Soll / Nicht-Soll | **Soll:** Benutzerverwaltete Beobachtungsliste mit nachvollziehbarer Zugehörigkeit, unabhängig vom Qualifikationsergebnis. **Nicht-Soll:** Kandidatenliste ist kein Nachweis eines generischen Watchlist-Aggregats. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Vorhanden, unvollständig: Entscheidung/Implementierung für generische Mitgliedschaft; Prüfung/Daten für feste Liste. |
| Implementierung / Consumer | [backend/app/features/market/service/chart_watchlist.py](../../backend/app/features/market/service/chart_watchlist.py) aktiviert genau versionierten Katalog nach confirmed=true, persistiert 31 Mitglieder samt Prüfsumme/Actor/Reihenfolge, wiederholt idempotent. [chart_watchlist_setup.py](../../backend/app/features/market/service/chart_watchlist_setup.py) nutzt bestehende Market-/Mappingowner; [market_data/service/refresh.py](../../backend/app/features/market_data/service/refresh.py) führt Setup/Import über bestehende Lane aus. [frontend/src/features/analysis/components/ChartWatchlistOverview.tsx](../../frontend/src/features/analysis/components/ChartWatchlistOverview.tsx) und MarketChartsPage zeigen direkte S&P-500-Referenz + 30 ETFs. GET ist passiv; kein Add/Remove/Reorder frei gewählter Watchlistmitglieder im API-/UI-Vertrag. |
| Test / Commit | [tests/unit/backend/features/market/test_chart_watchlist.py](../../tests/unit/backend/features/market/test_chart_watchlist.py); [tests/integration/backend/database/test_chart_watchlist_postgres.py](../../tests/integration/backend/database/test_chart_watchlist_postgres.py) (persistente Aktivierung, Wiederaufnahme, Eigentümerrevisionen, Workspacegrenzen); [tests/e2e/market-watchlist.spec.ts](../../tests/e2e/market-watchlist.spec.ts) (31 Karten, Aktivierung/Reload, lokale Interaktion, Reflow/Zoom); Watchlist-Frontendtests. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Prüfgrenze: [market-watchlist.spec.ts](../../tests/e2e/market-watchlist.spec.ts) stubbt Browser-HTTP vollständig; die echte dauerhafte PostgreSQL-/Ownerprüfung liegt separat in [test_chart_watchlist_postgres.py](../../tests/integration/backend/database/test_chart_watchlist_postgres.py) (synthetische Providerantworten). Browser-Reload beweist alleine keine DB-Persistenz. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Konkreter Nutzerauftrag 09.11.2026 im Implementierungs-/Releasebericht; menschliche UX-/Domain-, Screenreader-/Touchabnahme und reale 31-Reihen-Abdeckung ausdrücklich offen. |
| Software-Auslieferung | [docs/releases/V1.5.46-SP500-ETF-OVERVIEW.md](../../docs/releases/V1.5.46-SP500-ETF-OVERVIEW.md); [#340](https://github.com/burckhju/trading-workspace/pull/340) und Tag v1.5.46 auf `d01c259f4b79fdfbdcec8743ececda035b69f9d1`, Bestandteil v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Freie benutzerverwaltete Beobachtungsmitgliedschaft außerhalb des festen Katalogs fehlt → Benutzer kann gewünschte Instrumente unabhängig vom Candidate-Ergebnis beobachten → bestehender Market-/Chart-Watchlistowner und FT-005-Consumer → fachliche Entscheidung zu Instrumentarten, Add/Remove/Reorder, Katalogbindung und Datenrechten → freigegebener Mitgliedschaftsvertrag und persistente Bedienfälle über Reload/Neustart, ohne zweite Stammdaten-/Statuswahrheit. Separat: feste 31 Reihen auf PC je Instrument mit Quellen-/Historienstatus und datierter UX-Abnahme belegen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-012-candidate"></a>
<details>
<summary>PB-012 — Kandidatenqualifikation</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M2: Kandidaten. Bereich/Querschnitt: 3; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-005; FT-019/FT-020 als vorhandene Kandidaten-Erweiterungen. Lieferziel: A, D. |
| Arbeitsstatus | Released (historisch abgenommener Kandidatenkern); Business Review (Abnahmenachweis der späteren Nutzer-/Governanceerweiterungen); technische Strecke und Auslieferung abgeschlossen. |
| Abgeschlossener Teilumfang | Versionierte Kandidatenevaluation, konkrete Planübergabe und technische Governancejourney vorhanden; keine neue Kandidatenstrecke bauen. |
| Soll / Nicht-Soll | **Soll:** Nachvollziehbare Top-down-Evaluation mit konkreter Analyse-/Modellversion und explizitem Handoff. **Nicht-Soll:** Kein aggregierter Candidate-Score und keine automatische Planfreigabe. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme/Daten. |
| Implementierung / Consumer | [backend/app/features/candidate/service/application.py](../../backend/app/features/candidate/service/application.py) create/evaluate_auto/evaluate_from_analyses/evaluate speichert immutable Evaluation, Kriterien und exakte MARKET/SECTOR/UNDERLYING-Referenzen. Runtime wird über TOP_DOWN_CANDIDATE/RuntimeActivationService aufgelöst. Frontend Candidate-Consumer und TradePlanService.create_from_candidate verwenden konkrete Evaluation; kein Score/Autotrade. |
| Test / Commit | [tests/e2e/candidate-governance-journey-postgres.spec.ts](../../tests/e2e/candidate-governance-journey-postgres.spec.ts); [tests/integration/backend/test_candidate_trade_plan_handoff.py](../../tests/integration/backend/test_candidate_trade_plan_handoff.py); Candidate-Orchestration-/Domain-/Runtime-Tests. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historische Sprint-5-Reviews plus spätere konkrete Governanceentscheidungen erhalten; keine globale FT-005-Endabnahme. |
| Software-Auslieferung | [docs/releases/V1.5.16-CANDIDATE-GOVERNANCE-JOURNEY.md](../../docs/releases/V1.5.16-CANDIDATE-GOVERNANCE-JOURNEY.md); [#278](https://github.com/burckhju/trading-workspace/pull/278)-Analysefix als `b49e87e8` auf Main; gesamte Strecke in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Menschliche Endabnahme und reale Datenvollständigkeit der Kandidatenstrecke fehlen → nachvollziehbare Candidate-Begründung mit ursprünglicher Analyse-/Modellversion → bestehende FT-005/006/013-Consumer → qualifizierte Marktreferenzen und datierter Testfall → dokumentierte Nutzerabnahme inklusive qualifiziert/nicht auswertbar, Übergabe in Plan sowie historischer Reproduktion; allgemeiner Scanner bleibt separater Rest. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-012-scanner"></a>
<details>
<summary>PB-012 — Scanner und Scanner-Modell</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M2: Scanner; M9: Scanner. Bereich/Querschnitt: 3; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-005 / FT-006; FT-013 für Governance. Lieferziel: A, D. |
| Arbeitsstatus | US-Pilot implementiert. Veröffentlichung und Installation der neuen Version sind durch Tag bzw. PC-Rückmeldung getrennt nachzuweisen. |
| Umfang | Reproduzierbare Läufe über das deklarierte historische US-Universum, tägliche Nettoflüsse elf fest zugeordneter Sektor-ETFs, nachvollziehbare Aktienprüfung und bewusste Übernahme in Handelsideen. |
| Implementierung | Marktanalyse → Sektor- und Aktienscanner. Unveränderliche Datenimporte und Ergebnisstände; FT-006 und die wirksame FT-005-Modellversion werden für die Technik wiederverwendet. Stammdaten, Handelsidee und Tradeplan behalten ihre bestehenden Zuständigkeiten. |
| Prüfung | Scanner-Unit- und API-Tests, Frontend-Bedienprüfung, Schema-Upgrade und dateibasierter Vergleich mit/ohne Zufluss. Die Nachweise der Qualifikationsläufe gehören zum jeweiligen Commit. |
| Offene Evidenz | Reale lizenzierte Lieferstände, Vollabdeckung, Nutzerabnahme am aktualisierten PC und wirtschaftlicher Zusatznutzen im historischen Vergleich. Der Pilot verlangt keine neue automatische Provider- oder Modellaktivierung. |
| Bedienung und Daten | [US-Pilot und Vergleich](../features/US_SECTOR_FLOW_SCANNER.md) |

</details>

### PB-013

[Marktübersicht](#pb-013-overview) · [Marktbreite](#pb-013-breadth) · [Sektoren und Referenzen](#pb-013-sectors) · [Reproduzierbare Analyse und Marktmodell](#pb-013-analysis)

<a id="pb-013-overview"></a>
<details>
<summary>PB-013 — Marktübersicht</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M2: Marktübersicht. Bereich/Querschnitt: 3; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-006; FT-013 als Governance-Querschnitt. Lieferziel: A, D. |
| Arbeitsstatus | Released (historischer Sprint-4-Umfang); Business Review (spätere Chart-/UX-/Watchlisterweiterung und gesamter M2-Nutzen); Implementierung und Auslieferung abgeschlossen. |
| Abgeschlossener Teilumfang | Bestehende Chart-/Datenübersicht technisch implementiert und ausgeliefert. |
| Soll / Nicht-Soll | **Soll:** Markt- und Datenzustände nachvollziehbar lesen. **Nicht-Soll:** Chartvergleich ist keine Depot-Performance. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Daten. |
| Implementierung / Consumer | [backend/app/features/analysis/service/charts.py](../../backend/app/features/analysis/service/charts.py) liest gespeicherte Daily-/Referenzdaten, erzeugt begrenzten Vergleich ohne FT-006-Runs. MarketChartsPage enthält 31er-Standardübersicht, Detailvergleich maximal vier Reihen, getrennte Preisachsen/Quellen/Lücken. Betriebs-/Datenzustände kommen vom vorhandenen Owner. |
| Test / Commit | [tests/unit/backend/features/analysis/test_chart_service.py](../../tests/unit/backend/features/analysis/test_chart_service.py), [tests/integration/backend/database/test_market_charts_postgres.py](../../tests/integration/backend/database/test_market_charts_postgres.py); [tests/e2e/market-charts.spec.ts](../../tests/e2e/market-charts.spec.ts), [market-watchlist.spec.ts](../../tests/e2e/market-watchlist.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Prüfgrenze: [market-watchlist.spec.ts](../../tests/e2e/market-watchlist.spec.ts) stubbt Browser-HTTP vollständig; die echte dauerhafte PostgreSQL-/Ownerprüfung liegt separat in [test_chart_watchlist_postgres.py](../../tests/integration/backend/database/test_chart_watchlist_postgres.py) (synthetische Providerantworten). Browser-Reload beweist alleine keine DB-Persistenz. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer Sprint-4-Abnahmekern erhalten; spätere Chart-/UX4-/31er-Erweiterung hat keine belegte menschliche Gesamtabnahme. |
| Software-Auslieferung | Charts v1.5.0; feste Übersicht v1.5.46, enthalten in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Menschliche Abnahme und tatsächliche Historien-/Quellenabdeckung fehlen → Nutzer erkennt Markt- und Datenlage ohne scheinbare Live-/Performanceaussage → vorhandene Analysis-/Market-Charts-Consumer → freigegebene Quellen und lokale Readbacks → datierte Abnahme der 31 Karten/Detailvergleiche einschließlich fehlender, veralteter und unterschiedlicher Einheiten; weitergehender Übersichtsbedarf nur durch Produktentscheidung. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-013-breadth"></a>
<details>
<summary>PB-013 — Marktbreite</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M2: Marktbreite. Bereich/Querschnitt: 3; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-006; FT-013 als Governance-Querschnitt. Lieferziel: A, D. |
| Arbeitsstatus | Analysis (ursprüngliche Marktbreite offen) |
| Abgeschlossener Teilumfang | Markt-/Sektoranalysen und Chartdarstellung sind Vorleistungen. |
| Soll / Nicht-Soll | **Soll:** Marktbreite besitzt eine definierte Grundgesamtheit, Berechnung und Datenqualität. **Nicht-Soll:** Marktbenchmark, Sektormatrix oder Relative Strength allein belegt keine Marktbreite. |
| Befundklasse / Lückenart | Eigenständige ursprüngliche Funktion im geprüften Pfad nachweislich fehlend; vorhandene Bausteine unten erhalten. **Art der Restarbeit:** Fehlende Funktion plus fachliche Entscheidung/Daten. |
| Implementierung / Consumer | FT-006 berechnet SMA/Momentum/Volatilität/Handelsspanne und Top-down-Relative-Strength; [analysis/service/charts.py](../../backend/app/features/analysis/service/charts.py) zeigt Preisreihen. Diese verarbeiteten Größen bilden keine explizite Marktbreite einer definierten Grundgesamtheit ab. Kein passender Marktbreite-Service-/UI-Ergebnisvertrag im geprüften Pfad. |
| Test / Commit | Analyse-/Charttests sind keine Marktbreite-Tests; spezifische Referenzfälle fehlen. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Sprint-4-Freigabe betrifft dessen engeren Analyseumfang, nicht ursprüngliche vollständige Marktbreite. Umfangsentscheidung fehlt. |
| Software-Auslieferung | Kein eigenständiger Marktbreite-Liefernachweis. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Grundgesamtheit, Berechnung und Abdeckung für Marktbreite fehlen → Benutzer versteht Breite einer definierten Marktbewegung → vorhandener FT-006-Analyseowner/TC-001 → Entscheidung über Universum, Kennzahl, Zeit-/Ausfallsemantik und verfügbare Historien → versionierter Vertrag, synthetische Referenzfälle und API/UI mit transparentem Nenner, Ausfällen und Quellen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-013-sectors"></a>
<details>
<summary>PB-013 — Sektoren und Referenzen</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M2: Sektoren. Bereich/Querschnitt: 3; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-006; FT-013 als Governance-Querschnitt. Lieferziel: A, D. |
| Arbeitsstatus | Released (Referenz-/Sektorstruktur und Darstellung); Business Review (reale Abdeckung) |
| Abgeschlossener Teilumfang | Administrierte Referenzzuordnungen, echte Analyseconsumer und dynamische Darstellung vorhanden. |
| Soll / Nicht-Soll | **Soll:** Administrierte Sektor-/Marktreferenzen und ihre Datenabdeckung bleiben erkennbar. **Nicht-Soll:** Keine erfundenen Index-Listings; ETF-Vorschläge sind keine zweite Stammdatenwahrheit. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Daten/Prüfung. |
| Implementierung / Consumer | [backend/app/features/market/service/top_down_administration.py](../../backend/app/features/market/service/top_down_administration.py) besitzt Referenzen/Zuordnungen, [analysis/service/reference_application.py](../../backend/app/features/analysis/service/reference_application.py) analysiert echte Referenzinstrumente, [analysis/service/charts.py](../../backend/app/features/analysis/service/charts.py) stellt Sektor-/Marktreihen dar; keine erfundenen Indexlistings. |
| Test / Commit | [tests/unit/backend/features/market/test_top_down_administration_service.py](../../tests/unit/backend/features/market/test_top_down_administration_service.py), [test_top_down_readiness_instrument_chain.py](../../tests/unit/backend/features/market/test_top_down_readiness_instrument_chain.py); [tests/integration/backend/database/test_candidate_native_reference_sources_postgres.py](../../tests/integration/backend/database/test_candidate_native_reference_sources_postgres.py); Market-Charts-E2E. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer Sprint-4-/5-Scope; aktuelle menschliche Abnahme produktiver Referenzzuordnungen nicht belegt. |
| Software-Auslieferung | Referenz-/Sektorerweiterungen und [#278](https://github.com/burckhju/trading-workspace/pull/278)-Qualitätsfix in v1.5.52; Charts seit v1.5.0. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Aktive Zuordnungen und tatsächliche Historie je Sektor/Markt noch nicht im Zielbetrieb nachgewiesen → Benutzer sieht belastbare Top-down-Referenzen → vorhandener Market-/TC-001-/FT-006-Owner → reale Provider-/Mapping-/Kalenderbelege → je verwendeter Referenz exakte Identität, Quellenzeit und nutzbare Historie oder konkret benannte Lücke; keine erneute technische Sektormatriximplementierung. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-013-analysis"></a>
<details>
<summary>PB-013 — Reproduzierbare Analyse und Marktmodell</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M3: Analyse; M9: Marktmodell. Bereich/Querschnitt: 3; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-006; FT-013 als Governance-Querschnitt. Lieferziel: A, D. |
| Arbeitsstatus | Released (historisch abgenommene Sprint-4-Analyse); Business Review (Abnahmenachweis der späteren Quellen-/Analyseerweiterung); EOD_TREND_MOMENTUM 1.0.1 und historische Reproduktion technisch abgeschlossen und ausgeliefert. |
| Abgeschlossener Teilumfang | Reproduzierbarer konkreter Analysemodellpfad einschließlich 1.0.1-Quellenqualität technisch abgeschlossen und ausgeliefert. |
| Soll / Nicht-Soll | **Soll:** Beschreibende Analyse speichert Eingaben, Parameter, Quellen und konkrete Modellversion. **Nicht-Soll:** Keine Handelsentscheidung; Charts erzeugen keine FT-006-Runs. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Daten; fachliche Entscheidung nur für weitergehende Modellansprüche. |
| Implementierung / Consumer | [backend/app/features/analysis/service/application.py](../../backend/app/features/analysis/service/application.py) speichert Snapshots, Parameter und Modellversion, führt run/retry/verify mit versioniertem Dispatch aus. [reference_application.py](../../backend/app/features/analysis/service/reference_application.py) verwendet denselben Qualitätsvertrag; CandidateService speichert die genauen Referenzen. 1.0.0 bleibt historisch reproduzierbar; neue Runs 1.0.1. Kein generischer Nachweis jeder Modellfamilie. |
| Test / Commit | [tests/integration/backend/database/test_ft006_versioned_quality_postgres.py](../../tests/integration/backend/database/test_ft006_versioned_quality_postgres.py), [test_candidate_native_reference_sources_postgres.py](../../tests/integration/backend/database/test_candidate_native_reference_sources_postgres.py); [tests/e2e/candidate-governance-journey-postgres.spec.ts](../../tests/e2e/candidate-governance-journey-postgres.spec.ts); [docs/implementation/FT006_SOURCE_QUALITY_QUALIFICATION.md](../../docs/implementation/FT006_SOURCE_QUALITY_QUALIFICATION.md). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Sprint-4-Analyse fachlich abgenommen mit damaliger RC-Grenze; spätere Version 1.0.1 technisch nachgewiesen, keine globale M9-Abnahme. |
| Software-Auslieferung | [#278](https://github.com/burckhju/trading-workspace/pull/278) als `b49e87e8` integriert; aktueller Tag v1.5.52 enthält den Fix. Alter Rest „Mergefreigabe/Integration [#278](https://github.com/burckhju/trading-workspace/pull/278) fehlt“ ist überholt. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Reale vollständige Quellenabdeckung und fachlicher Akzeptanzbeleg der neuen Analyseversion fehlen → Nutzer kann neue und historische Ergebnisse richtig interpretieren → vorhandene FT-006-/Candidate-Consumer → versionsgebundene Referenzfälle/Marktdaten → dokumentierte Abnahme von GOOD/LIMITED/NOT_EVALUABLE und 1.0.0-Reproduktion; weitere Marktmodellanforderungen ausdrücklich definieren, nicht aus Governance ableiten. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-014

[Einstieg planen](#pb-014-entry) · [Stopstrategie im TradePlan](#pb-014-stop) · [Kursziele im TradePlan](#pb-014-targets) · [Risikoannahmen im TradePlan](#pb-014-risk) · [Annahmen, Freigabe und Herkunft des Plans](#pb-014-assumptions)

**Begrenzter UI-Nachtrag 25.10.2026:** Der Nutzerauftrag konsolidiert einmalige
Basiswert-/CandidateEvaluation-Auswahl, zentrale versionsgenaue Planansicht und
den vorbefüllten Approved-Amendment-Weg bis zum prüfbaren Draft-PR.
[Vertrag, vollständiger TRIGGER-Referenzfall und Qualifikationsgrenzen](../implementation/TRADE_PLAN_SELECTION_CONTEXT.md).
Die historische Auslieferung unten bleibt historisch; neue Ergebnisse sind an
den aktuellen UI-Commit zu binden. **Offener Folgepunkt:** eigener fachlicher/API-
Vertrag für die Inhaltsrevision bereits gespeicherter DRAFT-Versionen; Rückkehr
von READY_FOR_REVIEW nach DRAFT ist nur eine Statusaktion. Keine Versions-, Merge-,
Release- oder PC-Freigabe aus diesem UI-Auftrag.

<a id="pb-014-entry"></a>
<details>
<summary>PB-014 — Einstieg planen</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M3: Einstieg. Bereich/Querschnitt: 4. Bestehender Bezug: FT-007. Lieferziel: A, B. |
| Arbeitsstatus | Released (belegter FT-007-Teilscope und integriertes [#284](https://github.com/burckhju/trading-workspace/pull/284)) |
| Abgeschlossener Teilumfang | Einstieg als produktneutraler immutable Planinhalt samt TRIGGER-Fällen und APPROVED-Amendment implementiert. |
| Soll / Nicht-Soll | **Soll:** Produktneutralen Einstieg in einer konkreten TradePlanVersion dokumentieren. **Nicht-Soll:** Keine Order, keine automatische Einstiegsempfehlung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme; DRAFT-Inhaltsrevision bei Einstieg zusätzlich Entscheidung/Implementierung. |
| Implementierung / Consumer | [backend/app/features/trade_plan/service/application.py](../../backend/app/features/trade_plan/service/application.py) erzeugt manuelle oder konkrete Candidate-Ursprünge, immutable Inhalte, explizite submit/return/approve-Transitions und Amendments ausschließlich von APPROVED; [frontend/src/features/trade_plan/pages/TradePlanPage.tsx](../../frontend/src/features/trade_plan/pages/TradePlanPage.tsx), [ExistingTradePlanPage.tsx](../../frontend/src/features/trade_plan/pages/ExistingTradePlanPage.tsx) und TradePlanVersionContent stellen exakte Versionen dar. ProductSelectionService verlangt genau APPROVED. |
| Test / Commit | [tests/unit/backend/features/trade_plan/test_application_service.py](../../tests/unit/backend/features/trade_plan/test_application_service.py), `test_domain.py`; [tests/integration/backend/test_trade_plan_product_selection_handoff.py](../../tests/integration/backend/test_trade_plan_product_selection_handoff.py); [tests/e2e/ft007-trade-plan.spec.ts](../../tests/e2e/ft007-trade-plan.spec.ts), [ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Der native [ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts) nutzt keine route mocks; er legt Stammdaten/Plan/Selection/BUY über echte Owner-APIs an und prüft TRIGGER-Amendment samt getrenntem Approval. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer FT-007-Abnahmekern/S6 Architecture Review Accepted bleibt; neuer UI-Auftrag [#284](https://github.com/burckhju/trading-workspace/pull/284) kein zusätzlicher menschlicher Gesamtbeleg. |
| Software-Auslieferung | Historisch v0.6.0-trade-plan; [#284](https://github.com/burckhju/trading-workspace/pull/284) auf `059860ea` / v1.5.21 integriert; sämtliche Funktion in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Fachlicher/API-Vertrag zur Inhaltsrevision bereits gespeicherter DRAFTs fehlt → Benutzer kann einen gespeicherten Entwurf kontrolliert ändern → bestehender FT-007-Owner → Entscheidung über Versionierung/Lineage/Validierungen → definierter und getesteter DRAFT-Änderungsweg; Statusrückkehr READY_FOR_REVIEW→DRAFT bleibt kein Inhaltsedit. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-014-stop"></a>
<details>
<summary>PB-014 — Stopstrategie im TradePlan</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M3: Stopstrategie. Bereich/Querschnitt: 4. Bestehender Bezug: FT-007. Lieferziel: A, B. |
| Arbeitsstatus | Released (belegter FT-007-Teilscope und integriertes [#284](https://github.com/burckhju/trading-workspace/pull/284)) |
| Abgeschlossener Teilumfang | Invalidation-/Stopannahme wird in konkreter Planversion historisiert; Managementstop ist getrennt. |
| Soll / Nicht-Soll | **Soll:** Geplante Invalidation/Stopannahme bleibt unveränderlich referenzierbar. **Nicht-Soll:** Planparameter sind kein Nachweis eines eigenständigen Stopmodells. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme; DRAFT-Inhaltsrevision bei Einstieg zusätzlich Entscheidung/Implementierung. |
| Implementierung / Consumer | [backend/app/features/trade_plan/service/application.py](../../backend/app/features/trade_plan/service/application.py) erzeugt manuelle oder konkrete Candidate-Ursprünge, immutable Inhalte, explizite submit/return/approve-Transitions und Amendments ausschließlich von APPROVED; [frontend/src/features/trade_plan/pages/TradePlanPage.tsx](../../frontend/src/features/trade_plan/pages/TradePlanPage.tsx), [ExistingTradePlanPage.tsx](../../frontend/src/features/trade_plan/pages/ExistingTradePlanPage.tsx) und TradePlanVersionContent stellen exakte Versionen dar. ProductSelectionService verlangt genau APPROVED. |
| Test / Commit | [tests/unit/backend/features/trade_plan/test_application_service.py](../../tests/unit/backend/features/trade_plan/test_application_service.py), `test_domain.py`; [tests/integration/backend/test_trade_plan_product_selection_handoff.py](../../tests/integration/backend/test_trade_plan_product_selection_handoff.py); [tests/e2e/ft007-trade-plan.spec.ts](../../tests/e2e/ft007-trade-plan.spec.ts), [ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Der native [ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts) nutzt keine route mocks; er legt Stammdaten/Plan/Selection/BUY über echte Owner-APIs an und prüft TRIGGER-Amendment samt getrenntem Approval. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer FT-007-Abnahmekern/S6 Architecture Review Accepted bleibt; neuer UI-Auftrag [#284](https://github.com/burckhju/trading-workspace/pull/284) kein zusätzlicher menschlicher Gesamtbeleg. |
| Software-Auslieferung | Historisch v0.6.0-trade-plan; [#284](https://github.com/burckhju/trading-workspace/pull/284) auf `059860ea` / v1.5.21 integriert; sämtliche Funktion in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Eigenständiges Stopmodell ist kein Teil des manuell erfassten Plans → nachvollziehbare berechnete Stopregel nur nach eigenem Modellentscheid → bestehender FT-007-Consumer/FT-013 → PB-020-Stopmodellvertrag → dessen separate Abnahmekriterien erfüllt; keine erneute Implementierung der vorhandenen Planeingabe. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-014-targets"></a>
<details>
<summary>PB-014 — Kursziele im TradePlan</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M3: Kursziele. Bereich/Querschnitt: 4. Bestehender Bezug: FT-007. Lieferziel: A, B. |
| Arbeitsstatus | Released (belegter FT-007-Teilscope und integriertes [#284](https://github.com/burckhju/trading-workspace/pull/284)) |
| Abgeschlossener Teilumfang | Kursziele sind immutable Planinhalt; Approved-Amendment erhält frühere Version und historische Selection. |
| Soll / Nicht-Soll | **Soll:** Ursprüngliche Ziele in der konkreten Planversion erhalten. **Nicht-Soll:** Keine automatische Zielwahl; Managementänderungen überschreiben nicht den Plan. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme; DRAFT-Inhaltsrevision bei Einstieg zusätzlich Entscheidung/Implementierung. |
| Implementierung / Consumer | [backend/app/features/trade_plan/service/application.py](../../backend/app/features/trade_plan/service/application.py) erzeugt manuelle oder konkrete Candidate-Ursprünge, immutable Inhalte, explizite submit/return/approve-Transitions und Amendments ausschließlich von APPROVED; [frontend/src/features/trade_plan/pages/TradePlanPage.tsx](../../frontend/src/features/trade_plan/pages/TradePlanPage.tsx), [ExistingTradePlanPage.tsx](../../frontend/src/features/trade_plan/pages/ExistingTradePlanPage.tsx) und TradePlanVersionContent stellen exakte Versionen dar. ProductSelectionService verlangt genau APPROVED. |
| Test / Commit | [tests/unit/backend/features/trade_plan/test_application_service.py](../../tests/unit/backend/features/trade_plan/test_application_service.py), `test_domain.py`; [tests/integration/backend/test_trade_plan_product_selection_handoff.py](../../tests/integration/backend/test_trade_plan_product_selection_handoff.py); [tests/e2e/ft007-trade-plan.spec.ts](../../tests/e2e/ft007-trade-plan.spec.ts), [ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Der native [ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts) nutzt keine route mocks; er legt Stammdaten/Plan/Selection/BUY über echte Owner-APIs an und prüft TRIGGER-Amendment samt getrenntem Approval. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer FT-007-Abnahmekern/S6 Architecture Review Accepted bleibt; neuer UI-Auftrag [#284](https://github.com/burckhju/trading-workspace/pull/284) kein zusätzlicher menschlicher Gesamtbeleg. |
| Software-Auslieferung | Historisch v0.6.0-trade-plan; [#284](https://github.com/burckhju/trading-workspace/pull/284) auf `059860ea` / v1.5.21 integriert; sämtliche Funktion in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Menschlicher Abnahmebeleg der Ziel-/Versionsdarstellung fehlt → Benutzer erkennt ursprüngliche und später geänderte Ziele → bestehender FT-007-/FT-011-Consumer → konkreter Referenzplan mit Amendment → datierter UI-Abnahmefall bindet ursprüngliche und neue Version/Handoff; eigenständiges Zielmodell bleibt PB-020. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-014-risk"></a>
<details>
<summary>PB-014 — Risikoannahmen im TradePlan</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M3: Risiko. Bereich/Querschnitt: 4. Bestehender Bezug: FT-007. Lieferziel: A, B. |
| Arbeitsstatus | Released (belegter FT-007-Teilscope und integriertes [#284](https://github.com/burckhju/trading-workspace/pull/284)) |
| Abgeschlossener Teilumfang | Risikoannahmen und produktneutrale Validierungen sind im TradePlan gespeichert; keine Positionsgrößenautonomie. |
| Soll / Nicht-Soll | **Soll:** Risikoannahmen und Grenzen transparent dokumentieren. **Nicht-Soll:** Keine Positionsgrößenentscheidung; fehlende Eingaben sind nicht Nullrisiko. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme; DRAFT-Inhaltsrevision bei Einstieg zusätzlich Entscheidung/Implementierung. |
| Implementierung / Consumer | [backend/app/features/trade_plan/service/application.py](../../backend/app/features/trade_plan/service/application.py) erzeugt manuelle oder konkrete Candidate-Ursprünge, immutable Inhalte, explizite submit/return/approve-Transitions und Amendments ausschließlich von APPROVED; [frontend/src/features/trade_plan/pages/TradePlanPage.tsx](../../frontend/src/features/trade_plan/pages/TradePlanPage.tsx), [ExistingTradePlanPage.tsx](../../frontend/src/features/trade_plan/pages/ExistingTradePlanPage.tsx) und TradePlanVersionContent stellen exakte Versionen dar. ProductSelectionService verlangt genau APPROVED. |
| Test / Commit | [tests/unit/backend/features/trade_plan/test_application_service.py](../../tests/unit/backend/features/trade_plan/test_application_service.py), `test_domain.py`; [tests/integration/backend/test_trade_plan_product_selection_handoff.py](../../tests/integration/backend/test_trade_plan_product_selection_handoff.py); [tests/e2e/ft007-trade-plan.spec.ts](../../tests/e2e/ft007-trade-plan.spec.ts), [ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Der native [ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts) nutzt keine route mocks; er legt Stammdaten/Plan/Selection/BUY über echte Owner-APIs an und prüft TRIGGER-Amendment samt getrenntem Approval. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer FT-007-Abnahmekern/S6 Architecture Review Accepted bleibt; neuer UI-Auftrag [#284](https://github.com/burckhju/trading-workspace/pull/284) kein zusätzlicher menschlicher Gesamtbeleg. |
| Software-Auslieferung | Historisch v0.6.0-trade-plan; [#284](https://github.com/burckhju/trading-workspace/pull/284) auf `059860ea` / v1.5.21 integriert; sämtliche Funktion in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Menschliche Prüfung der dargestellten Risikogrenzen fehlt → Nutzer verwechselt Planannahme nicht mit ausgeführter Positionsbewertung → bestehende FT-007-/FT-009-Consumer → repräsentativer Plan-/Kauffall → dokumentierter Abnahmefall weist Annahme, Ausführungsfakt und fehlende Daten getrennt aus. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-014-assumptions"></a>
<details>
<summary>PB-014 — Annahmen, Freigabe und Herkunft des Plans</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M3: Annahmen. Bereich/Querschnitt: 4. Bestehender Bezug: FT-007. Lieferziel: A, B. |
| Arbeitsstatus | Released (belegter FT-007-Teilscope und integriertes [#284](https://github.com/burckhju/trading-workspace/pull/284)) |
| Abgeschlossener Teilumfang | Thesis/Annahmen, exakter optionaler Candidate-Ursprung, Approval-Actor/-Zeit und Amendment-Lineage sind implementiert. |
| Soll / Nicht-Soll | **Soll:** Versionierte Annahmen, explizite Freigabe und gegebenenfalls genaue CandidateEvaluation referenzieren. **Nicht-Soll:** Keine Verwendung von latest statt des historischen Ursprungs. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme; DRAFT-Inhaltsrevision bei Einstieg zusätzlich Entscheidung/Implementierung. |
| Implementierung / Consumer | [backend/app/features/trade_plan/service/application.py](../../backend/app/features/trade_plan/service/application.py) erzeugt manuelle oder konkrete Candidate-Ursprünge, immutable Inhalte, explizite submit/return/approve-Transitions und Amendments ausschließlich von APPROVED; [frontend/src/features/trade_plan/pages/TradePlanPage.tsx](../../frontend/src/features/trade_plan/pages/TradePlanPage.tsx), [ExistingTradePlanPage.tsx](../../frontend/src/features/trade_plan/pages/ExistingTradePlanPage.tsx) und TradePlanVersionContent stellen exakte Versionen dar. ProductSelectionService verlangt genau APPROVED. |
| Test / Commit | [tests/unit/backend/features/trade_plan/test_application_service.py](../../tests/unit/backend/features/trade_plan/test_application_service.py), `test_domain.py`; [tests/integration/backend/test_trade_plan_product_selection_handoff.py](../../tests/integration/backend/test_trade_plan_product_selection_handoff.py); [tests/e2e/ft007-trade-plan.spec.ts](../../tests/e2e/ft007-trade-plan.spec.ts), [ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Der native [ft007-plan-context-postgres.spec.ts](../../tests/e2e/ft007-plan-context-postgres.spec.ts) nutzt keine route mocks; er legt Stammdaten/Plan/Selection/BUY über echte Owner-APIs an und prüft TRIGGER-Amendment samt getrenntem Approval. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer FT-007-Abnahmekern/S6 Architecture Review Accepted bleibt; neuer UI-Auftrag [#284](https://github.com/burckhju/trading-workspace/pull/284) kein zusätzlicher menschlicher Gesamtbeleg. |
| Software-Auslieferung | Historisch v0.6.0-trade-plan; [#284](https://github.com/burckhju/trading-workspace/pull/284) auf `059860ea` / v1.5.21 integriert; sämtliche Funktion in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Aktuelle menschliche Abnahme des versionsgenauen Gesamtwegs fehlt → Nutzer kann ursprüngliche Planfreigabe und Änderung nachvollziehen → bestehender FT-007-/FT-008-Consumer → fachlicher Prüfer und Referenzfall → datierte Abnahme von Create→Review→Approve→Amend mit unveränderter alter Selection/BUY; Draft-Inhaltsrevision nur nach Vertrag bei PB-014 Einstieg. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### PB-015

[Produktsuche und Suchuniversum](#pb-015-search) · [Produktvergleich und bewusste Auswahl](#pb-015-comparison) · [Produktscore und fachliche Modellfamilie](#pb-015-score)

**Kontextnachtrag 25.10.2026:** Der begrenzte [FT-007-/FT-008-UI-Schnitt](../implementation/TRADE_PLAN_SELECTION_CONTEXT.md)
bindet eine ausdrücklich ausgewählte APPROVED-Version gemeinsam mit ihrem Plan.
Eine weiterhin freigegebene frühere Version bleibt auch bei neuestem DRAFT
wählbar. Gespeicherte Runs werden über ihre ursprünglichen Referenzen geöffnet;
Lesen und Reparaturrückkehr starten keine neue Bewertung oder Ausführung.
Produkteditor und Produkt-API bleiben beim parallelen Produktverwaltungsauftrag.
Die bestehenden Reparatur-/Rückkehrrouten sowie NOT_EVALUABLE-Bestätigung und
Erstkaufstrecke sind beim Zusammenführen beider Branches erneut zu prüfen.

<a id="pb-015-search"></a>
<details>
<summary>PB-015 — Produktsuche und Suchuniversum</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M4: Produktsuche. Bereich/Querschnitt: 4. Bestehender Bezug: FT-008; FT-004 Stammdaten; TC-001. Lieferziel: A. |
| Arbeitsstatus | Released (persistiertes internes Produktuniversum); Analysis (weitergehende Beschaffungsabdeckung) |
| Abgeschlossener Teilumfang | Internes Such-/Bewertungsuniversum aus gespeicherten Produkten und aktuellen Terms/Listings implementiert. |
| Soll / Nicht-Soll | **Soll:** Produkte und gültige Terms/Listings für die konkrete freigegebene Planversion nachvollziehbar ermitteln. **Nicht-Soll:** Provider-Discovery ist keine stabile Produktidentität und keine Eignungsbestätigung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Daten/Entscheidung für weitergehende Suche, Prüfung. |
| Implementierung / Consumer | [backend/app/features/product_selection/service/application.py](../../backend/app/features/product_selection/service/application.py) start_run liest konkrete APPROVED-Version; `_load_universe` bindet FT-004-Warrants, effektive TermsVersion und WarrantListing; [service/universe.py](../../backend/app/features/product_selection/service/universe.py) erzeugt explizite Omission-Gründe. Es wird keine vollständige externe Emittenten-Produktsuche behauptet. |
| Test / Commit | [tests/unit/backend/features/product_selection/test_universe.py](../../tests/unit/backend/features/product_selection/test_universe.py), `test_application.py`; [tests/integration/backend/test_trade_plan_product_selection_handoff.py](../../tests/integration/backend/test_trade_plan_product_selection_handoff.py); [tests/e2e/ft008-product-selection.spec.ts](../../tests/e2e/ft008-product-selection.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Prüfgrenze: [ft008-product-selection.spec.ts](../../tests/e2e/ft008-product-selection.spec.ts) ist Browser-UI mit abgefangenem HTTP; [product-selection-confirmation-capture.spec.ts](../../tests/e2e/product-selection-confirmation-capture.spec.ts) verwendet echte Owner-APIs auf dem Wegwerfstack und prüft persistierte Ausnahmeauswahl plus BUY. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer FT-008-Teilscope/Release bleibt; keine neue fachliche Liveuniversum-Abnahme. |
| Software-Auslieferung | v1.0.0-product-selection als historische Lieferung, fortgeschrieben in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Vollständige gewünschte externe Produktabdeckung ist nicht belegt → Benutzer findet die zulässigen Produkte für seinen konkreten Plan → vorhandene FT-004-/FT-008-/TC-001-Owner → Entscheidung zum Suchuniversum und verifizierte Quellen-/Mappingrechte → definierte Instrumentmenge wird mit exakten Terms/Listings gefunden, fehlende Produkte/Quellen explizit ausgewiesen; bestehendes internes Universum nicht neu bauen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-015-comparison"></a>
<details>
<summary>PB-015 — Produktvergleich und bewusste Auswahl</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M4: Produktvergleich. Bereich/Querschnitt: 4. Bestehender Bezug: FT-008. Lieferziel: A. |
| Arbeitsstatus | Released (historischer FT-008-V1-Umfang); Business Review (menschlicher Abnahmenachweis der begründeten Ausnahmeauswahl); Implementierung, technische Qualifikation und Auslieferung abgeschlossen. |
| Abgeschlossener Teilumfang | Der alte technische Rest „Ausnahmeweg durch API/UI und Tests prüfen“ ist erledigt. Vergleich/Auswahl ist tatsächlich durchgängig implementiert. |
| Soll / Nicht-Soll | **Soll:** Inputs, Kriterien, Datenzustände und exakte Produktversionen erklären; Auswahl bleibt Benutzerentscheidung. **Nicht-Soll:** Vergleich ist kein numerischer Produktscore. Eine begründete Ausnahme bestätigt keine Eignung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Fachabnahme/Daten. |
| Implementierung / Consumer | `ProductSelectionService` berechnet Referenz-/Kurskriterien, Inputs/Metrics und Eligibility; `ProductSelectionCommandService.select_product` persistiert eine Nutzerwahl je gespeicherten Run. `ProductSelection.from_user_decision` verbietet INELIGIBLE, fordert für NOT_EVALUABLE Begründung. ProductSelectionPage.confirmSelection fordert bewussten Dialog und rationale, erhält konkrete historische Run-/Planversion. |
| Test / Commit | [tests/unit/backend/features/product_selection/test_commands.py](../../tests/unit/backend/features/product_selection/test_commands.py), `test_domain.py`; [tests/e2e/ft008-product-selection.spec.ts](../../tests/e2e/ft008-product-selection.spec.ts) prüft fehlende Quotes+Ausnahme, eligible Quote+Bestätigung und historische Planversion; [tests/e2e/product-selection-confirmation-capture.spec.ts](../../tests/e2e/product-selection-confirmation-capture.spec.ts) verbindet bestätigte Auswahl mit genau einem BUY. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Prüfgrenze: [ft008-product-selection.spec.ts](../../tests/e2e/ft008-product-selection.spec.ts) ist Browser-UI mit abgefangenem HTTP; [product-selection-confirmation-capture.spec.ts](../../tests/e2e/product-selection-confirmation-capture.spec.ts) verwendet echte Owner-APIs auf dem Wegwerfstack und prüft persistierte Ausnahmeauswahl plus BUY. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historische V1-ELIGIBLE-only-Aussage bleibt historisch; heutige begründete Ausnahme technisch nachgewiesen, keine nachträgliche Eignungsbestätigung durch Auswahl. Menschlicher Ausnahme-Abnahmebeleg nicht verifiziert. |
| Software-Auslieferung | Historisch v1.0.0-product-selection; spätere Ausnahme-/Bestätigungstrecke in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Menschliche Abnahme der Ausnahmeinterpretation und reale Kursabdeckung fehlen → Benutzer versteht ausdrücklich nicht auswertbare Auswahl ohne behauptete Eignung → vorhandener FT-008-/TC-001-Owner → repräsentative Belegfälle/qualifizierte Quotes → datierter Abnahmebeleg für ELIGIBLE, NOT_EVALUABLE mit Begründung und verbotene INELIGIBLE-Auswahl, Quellenlücken unverändert sichtbar. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-015-score"></a>
<details>
<summary>PB-015 — Produktscore und fachliche Modellfamilie</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M4: Produktscore; M9: Produktscore. Bereich/Querschnitt: 4; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-008; FT-013 Governance. Lieferziel: D. |
| Arbeitsstatus | Analysis (ursprünglicher Produktscore offen) |
| Abgeschlossener Teilumfang | Kriterienbasierte Eligibility/Comparison ist implementierte Vorleistung. |
| Soll / Nicht-Soll | **Soll:** Ein Produktscore benötigt definierte Bedeutung, Eingaben, Parameter, Modellversion und nachvollziehbare Validierung. **Nicht-Soll:** Allgemeine EvaluationMetric-Felder, Eligibility oder Sortierung sind kein fertiger Score. |
| Befundklasse / Lückenart | Eigenständige ursprüngliche Funktion im geprüften Pfad nachweislich fehlend; vorhandene Bausteine unten erhalten. **Art der Restarbeit:** Fehlende Funktion plus fachliche Entscheidung/Daten. |
| Implementierung / Consumer | Der tatsächliche FT-008-Applicationpfad erzeugt CriterionResult/EvaluationMetric und EligibilityStatus; ProductEvaluation besitzt keinen numerischen Gesamtscore und kein Rankingmodell. ProductSelection ist eine Nutzerentscheidung; allgemeine Modellreferenzen sind kein implementierter Score. |
| Test / Commit | Eligibility-/Comparison-Tests vorhanden; kein Score-Referenzdatensatz oder getesteter fachlicher Scoreconsumer. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Keine belegte Produktscoredefinition/Freigabe und keine dauerhafte Entfernung des ursprünglichen M4/M9-Ziels. |
| Software-Auslieferung | Kein gesonderter Produktscore-Liefernachweis in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Bedeutung/Formel/Gewichte/Fehldatensemantik des Produktscores fehlen → Benutzer erhält nachvollziehbare vergleichbare Produktauswertung → bestehender FT-008-Owner, FT-013 als Governance → Modellverantwortlicher legt Inputs, Versionierung und Validierungsdaten fest → freigegebener Vertrag und reproduzierbare Referenzfälle inklusive fehlender Quotes, erklärbarer Ergebnisconsumer und separate Nutzerwahl. |
| Umfangsentscheidung | Im engeren S8-V1 nicht freigegeben; das ist keine belegte Entfernung aus dem ursprünglichen Zielbild. Originalanspruch bleibt offen. |

</details>

### PB-016

[Trade eröffnen und tatsächliche Käufe erfassen](#pb-016-opening) · [Depot und abgeleitete offene Positionen](#pb-016-positions)

<a id="pb-016-opening"></a>
<details>
<summary>PB-016 — Trade eröffnen und tatsächliche Käufe erfassen</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M5: Trade eröffnen. Bereich/Querschnitt: 5. Bestehender Bezug: FT-009. Lieferziel: A, B. |
| Arbeitsstatus | Released (Kauf-/Währungs-/UX1-A-Implementierung); Business Review (Nutzerabnahme) |
| Abgeschlossener Teilumfang | Bestätigte Erst-/Nachkäufe, exakte Herkunft, atomare Währungsbelege und UX1-A-Wiederverwendung technisch vorhanden. |
| Soll / Nicht-Soll | **Soll:** Bestätigte Erst-/Nachkäufe als immutable Ausführungsfakten erfassen, Herkunft exakt behalten. **Nicht-Soll:** Keine Brokerorder, autonome Produktauswahl oder Mengenempfehlung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme; begrenzter Nebenläufigkeitsbefund offen. |
| Implementierung / Consumer | [backend/app/features/trade_position/service/application.py](../../backend/app/features/trade_position/service/application.py) steuert record_initial_purchase/record_external_purchase/record_additional_purchase/record_sale, Korrekturen und Managementevents über UoW. [domain/projector.py](../../backend/app/features/trade_position/domain/projector.py) prüft effektive BUY/SELL-Reihenfolge, gleiche Produkt-ID, Mengen und Average Cost; [backend/app/features/trade_position/persistence/repositories.py](../../backend/app/features/trade_position/persistence/repositories.py) liefert effektive Historie. TradeManagementPage/ExecutionDatesPanel konsumieren bestehende API. |
| Test / Commit | [tests/unit/backend/features/trade_position/test_application.py](../../tests/unit/backend/features/trade_position/test_application.py), [test_projector.py](../../tests/unit/backend/features/trade_position/test_projector.py), [test_corrections_timeline.py](../../tests/unit/backend/features/trade_position/test_corrections_timeline.py); [tests/e2e/ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts), [trade-execution-corrections.spec.ts](../../tests/e2e/trade-execution-corrections.spec.ts), [trade-timeline.spec.ts](../../tests/e2e/trade-timeline.spec.ts). [tests/integration/backend/test_product_selection_trade_position_handoff.py](../../tests/integration/backend/test_product_selection_trade_position_handoff.py), [tests/e2e/product-selection-confirmation-capture.spec.ts](../../tests/e2e/product-selection-confirmation-capture.spec.ts), [trade-capture-safety.spec.ts](../../tests/e2e/trade-capture-safety.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Prüfgrenze: [ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts) ist Browser-UI mit abgefangenem HTTP; Domain-/Service- und native PostTrade-/Reportowner-Journeys sind getrennte Belege für echte Verarbeitung/Persistenz. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historische FT-009-Freigaben und enger UX1-A-Auftrag erhalten; neue menschliche Abnahme nicht dokumentiert. |
| Software-Auslieferung | v1.1.0-trade-position; UX1-A [#318](https://github.com/burckhju/trading-workspace/pull/318)/v1.5.37 auf `bb49ffe781933270746b9f86f4aee99b6f8144c2`; enthalten in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Menschliche Währungs-/Captureabnahme fehlt und paralleler erstmaliger Learning-execute-as-trade-Aufruf mit identischem Key ist nur statisch als möglicher generischer 422 statt Replay beschrieben → verlässliche einmalige Erfassung mit richtiger Währung → vorhandener FT-009-/Learning-Handoffowner → isolierter synthetischer Parallelfall sowie bestätigte Währungsquelle → datierte Abnahme und reproduzierter Paralleltest weist genau eine Anlage, atomare Währung und vertragliche Replay-/Fehlerantwort nach; keine Wiederimplementierung des sequentiellen Replay. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**Abgegrenzter UX-1-Nachtrag 31.10.2026:** Der aktuelle Auftrag autorisiert Umsetzung,
isolierte Qualifikation und einen Draft-Integrations-PR, keinen Merge, Release oder
PC-Update. Die [Feldinventur und Prüfnachweise](../implementation/UX1_INPUT_REUSE_QUALIFICATION.md)
trennen vorhandene Wiederverwendung von der neuen lesenden Währungsvorschau vor
Erstkauf/Nachkauf/Verkauf. Automatische Herkunft wird niemals als manuelle Bestätigung
gespeichert. Unabhängige Folgechangesets betreffen den einzigen gespeicherten
Bewertungslauf einer Planversion und den Browserzonen-Vorschlag für Performance.
Journal-/Lessonquellen werden bereits übernommen; keine erfundenen Bewertungen.

**Technischer UX-1-Nachtrag 01.11.2026:** Der damalige Implementierungsauftrag oben
bleibt historisch. Der abgegrenzte UX1-A-Schnitt wurde inzwischen gemeinsam mit
UX2-A in [#318](https://github.com/burckhju/trading-workspace/pull/318) integriert
und als `v1.5.37` auf `bb49ffe781933270746b9f86f4aee99b6f8144c2` veröffentlicht.
Der [Auslieferungsnachweis](../implementation/UX1_INPUT_REUSE_QUALIFICATION.md#ux1-delivery-1-5-37)
belegt den behobenen Previewbefund sowie getrennte PR-, Main- und Publisherprüfungen.
Er erzeugt keine neue menschliche Abnahme und keinen PC-Betriebsnachweis.

</details>

</details>

<a id="pb-016-positions"></a>
<details>
<summary>PB-016 — Depot und abgeleitete offene Positionen</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M5: Depot. Bereich/Querschnitt: 5. Bestehender Bezug: FT-009, durch FT-010 weiterentwickelter gemeinsamer Execution-/Position-Vertrag. Lieferziel: A, C. |
| Arbeitsstatus | Released (Positionsprojektion und Währungsqualifikation); Business Review (reale Bestandsabnahme) |
| Abgeschlossener Teilumfang | Reproduzierbare offene Mengen/Kostenbasis und ausgelieferte Währungsqualifikation abgeschlossen; alter ausstehender Releaseauftrag v1.5.30 erledigt. |
| Soll / Nicht-Soll | **Soll:** Offene Mengen und Einstand aus effektiven Ausführungsfakten reproduzierbar darstellen. **Nicht-Soll:** Positionsübersicht ist weder Brokerdepot-Synchronisation noch vollständige Depot-Equity. |
| Befundklasse / Lückenart | Vorhandene Funktion; reale Daten-/Entscheidungsblockade oder fehlender Betriebswirkungsnachweis einer ausgelieferten Korrektur; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Daten/Prüfung. |
| Implementierung / Consumer | [backend/app/features/trade_position/service/application.py](../../backend/app/features/trade_position/service/application.py) steuert record_initial_purchase/record_external_purchase/record_additional_purchase/record_sale, Korrekturen und Managementevents über UoW. [domain/projector.py](../../backend/app/features/trade_position/domain/projector.py) prüft effektive BUY/SELL-Reihenfolge, gleiche Produkt-ID, Mengen und Average Cost; [backend/app/features/trade_position/persistence/repositories.py](../../backend/app/features/trade_position/persistence/repositories.py) liefert effektive Historie. TradeManagementPage/ExecutionDatesPanel konsumieren bestehende API. [service/valuation_basis.py](../../backend/app/features/trade_position/service/valuation_basis.py) qualifiziert beitragende Kaufwährungen; fehlend/gemischt/quoteabweichend ist nicht Null-PnL. |
| Test / Commit | [tests/unit/backend/features/trade_position/test_application.py](../../tests/unit/backend/features/trade_position/test_application.py), [test_projector.py](../../tests/unit/backend/features/trade_position/test_projector.py), [test_corrections_timeline.py](../../tests/unit/backend/features/trade_position/test_corrections_timeline.py); [tests/e2e/ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts), [trade-execution-corrections.spec.ts](../../tests/e2e/trade-execution-corrections.spec.ts), [trade-timeline.spec.ts](../../tests/e2e/trade-timeline.spec.ts). [tests/unit/backend/features/trade_position/test_historical_position_valuation_basis.py](../../tests/unit/backend/features/trade_position/test_historical_position_valuation_basis.py), [tests/e2e/position-currency-qualification.spec.ts](../../tests/e2e/position-currency-qualification.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Prüfgrenze: [ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts) ist Browser-UI mit abgefangenem HTTP; Domain-/Service- und native PostTrade-/Reportowner-Journeys sind getrennte Belege für echte Verarbeitung/Persistenz. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Enger Gleichwährungsvertrag 28.10. freigegeben; menschliche reale Bestandsabnahme weiterhin nicht belegt. |
| Software-Auslieferung | [#297](https://github.com/burckhju/trading-workspace/pull/297) `1f6ca802df25b2d508338ac837fdfb39ac79eca2`; Tag v1.5.30 tatsächlich `7a3a583d236be128957999a34ae0854911bc6a40`; enthalten in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Historische Kaufwährungs-/Preisquellen im realen Bestand teils unbelegt → nachvollziehbare bewertbare Position oder konkreter Nichtberechenbarkeitsgrund → vorhandener Execution-/Position-/TC-001-Owner → lesende Diagnose und unveränderte Originalbelege → je betroffener Position Kostenbasisbeiträge/Quotewährung/Quellenbindung nachvollziehbar, keine erfundene EUR- oder FX-Ergänzung; Bestandsänderung nur als gesonderter Auftrag. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**UI4-Fortschreibung vom 26.10.2026:** Die
[Konsolidierung von Tradeübersicht und Buchungen](../implementation/UI_TRADE_BOOKINGS_CONSOLIDATION.md)
führt Produktbezug, Trade-Status, offene Menge, Datumsangaben und bestehende
Backendpositionsergebnisse in einer Übersicht zusammen. Status und offene Menge
erscheinen im Überblick jeweils einmal; unbekannte Werte werden nicht zu Null.
Die Änderung arbeitet auf `f8f61a11f65e9b36735704a2fabc3e4e953d4a77` / 1.5.21
und erhält die Positionsrechnung des Owners. Der Draft-PR bindet den finalen
Implementierungscommit und die tatsächlich abgeschlossenen Prüfungen. Kein neuer
Depot-/Performanceumfang, keine Statushochsetzung oder Auslieferung durch UI4.

**Nachfolgende Freigabe vom 26.10.2026:** Der gemeinsame Stand nach UI3 soll bei
grünen Prüfungen integriert und als **1.5.22** für den PC bereitgestellt werden.
Der [Integrationsnachtrag](../implementation/UI_TRADE_BOOKINGS_CONSOLIDATION.md#nachtrag-26102026-freigegebene-integration-und-pc-bereitstellung)
bindet diesen Folgeauftrag getrennt von der ursprünglichen Draft-Übergabe.
Fachlicher Arbeitsstatus und ausstehender Zielbetriebsnachweis bleiben erhalten.

**Liefernachtrag 28.10.2026:** Die ursprüngliche Beschränkung auf einen überprüfbaren
PR bleibt historisch erhalten. Die neue ausdrückliche Nutzerfreigabe erlaubt
Integration bei grünen Prüfungen und versionierte PC-Bereitstellung.
Implementierungsmerge `1f6ca802df25b2d508338ac837fdfb39ac79eca2` und geprüfter
#297-Head haben denselben Tree `93de00ad0e5bd8e66c666e5cd4efcb3f23c59781`.
Bei Anlage dieses Nachtrags war v1.5.30 noch nicht veröffentlicht. Der
[Releasevertrag](../releases/V1.5.30-POSITION-PNL-CURRENCY.md) trennt neue
Releaseprüfungen, tatsächlichen Tag und spätere PC-Installation.

</details>

</details>

### PB-017

[Stop- und Zielmanagement](#pb-017-stop) · [Teilverkäufe](#pb-017-partial) · [Vollverkauf und Abschluss](#pb-017-close) · [Event-Historie und historische Korrekturen](#pb-017-history) · [Produktwechsel](#pb-017-product-change) · [Positionsbezogenes realisiertes Brutto-PnL](#pb-017-gross-pnl)

<a id="pb-017-stop"></a>
<details>
<summary>PB-017 — Stop- und Zielmanagement</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M5: Stopmanagement. Bereich/Querschnitt: 5. Bestehender Bezug: FT-010; FT-009 gemeinsamer Execution-/Position-Owner. Lieferziel: A, B. |
| Arbeitsstatus | Released (technisch ausgelieferter FT-010-Teilscope); Business Review (aktuelle Nutzerabnahme) |
| Abgeschlossener Teilumfang | Stop-/Ziel-/Thesis-/Notizevents mit unveränderlicher Historie, expliziter PriceBinding und getrenntem aktuellen Readmodel implementiert. |
| Soll / Nicht-Soll | **Soll:** Bestätigte Managemententscheidungen historisieren; für automatische Prüfung Instrument und Währung explizit binden. **Nicht-Soll:** Managementereignis ist kein SELL und überschreibt keine Planversion. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme. |
| Implementierung / Consumer | [backend/app/features/trade_position/service/application.py](../../backend/app/features/trade_position/service/application.py) steuert record_initial_purchase/record_external_purchase/record_additional_purchase/record_sale, Korrekturen und Managementevents über UoW. [domain/projector.py](../../backend/app/features/trade_position/domain/projector.py) prüft effektive BUY/SELL-Reihenfolge, gleiche Produkt-ID, Mengen und Average Cost; [backend/app/features/trade_position/persistence/repositories.py](../../backend/app/features/trade_position/persistence/repositories.py) liefert effektive Historie. TradeManagementPage/ExecutionDatesPanel konsumieren bestehende API. [domain/management.py](../../backend/app/features/trade_position/domain/management.py) projiziert Stop/Target mit eigener PriceBinding. |
| Test / Commit | [tests/unit/backend/features/trade_position/test_application.py](../../tests/unit/backend/features/trade_position/test_application.py), [test_projector.py](../../tests/unit/backend/features/trade_position/test_projector.py), [test_corrections_timeline.py](../../tests/unit/backend/features/trade_position/test_corrections_timeline.py); [tests/e2e/ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts), [trade-execution-corrections.spec.ts](../../tests/e2e/trade-execution-corrections.spec.ts), [trade-timeline.spec.ts](../../tests/e2e/trade-timeline.spec.ts). [tests/integration/backend/database/test_monitoring_price_binding_postgres.py](../../tests/integration/backend/database/test_monitoring_price_binding_postgres.py). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Prüfgrenze: [ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts) ist Browser-UI mit abgefangenem HTTP; Domain-/Service- und native PostTrade-/Reportowner-Journeys sind getrennte Belege für echte Verarbeitung/Persistenz. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Technischer Sprint-10-Closeout und historische Releasebelege erhalten; keine eigenständige neue menschliche Fachabnahme aus den technischen Gates. |
| Software-Auslieferung | Tag `v1.2.0-trade-management` zeigt auf `9be01b334e3a1134b412b157c7fd2f17e981f9d6`; aktuelle Implementierung in v1.5.52. Der historische Text READY FOR RELEASE TAG ist kein aktueller Lieferblocker. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Menschliche Abnahme der Preisachsendarstellung fehlt → Nutzer erkennt gültigen Stop/Ziel einschließlich Instrument und Währung → vorhandener FT-010-Managementowner/Monitoringconsumer → gebundene und Legacy-ungebundene Referenzregeln → dokumentierter Abnahmefall zeigt bindende Achse und weist ungebundene Altregel als unprüfbar aus; keine Deutung durch Währungsgleichheit. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-017-partial"></a>
<details>
<summary>PB-017 — Teilverkäufe</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M5: Teilverkauf. Bereich/Querschnitt: 5. Bestehender Bezug: FT-010; FT-009 gemeinsamer Execution-/Position-Owner. Lieferziel: A, B. |
| Arbeitsstatus | Released (technisch ausgelieferter FT-010-Teilscope); Business Review (aktuelle Nutzerabnahme) |
| Abgeschlossener Teilumfang | SELL kleiner als offene Menge reduziert Position und Kostenbasis deterministisch; unveränderte BUY/SELL-Fakten bleiben erhalten. |
| Soll / Nicht-Soll | **Soll:** SELL kleiner als offene Menge erzeugt einen Teilverkauf und reproduzierbare Restposition. **Nicht-Soll:** Keine negative Position und kein impliziter SHORT. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme. |
| Implementierung / Consumer | [backend/app/features/trade_position/service/application.py](../../backend/app/features/trade_position/service/application.py) steuert record_initial_purchase/record_external_purchase/record_additional_purchase/record_sale, Korrekturen und Managementevents über UoW. [domain/projector.py](../../backend/app/features/trade_position/domain/projector.py) prüft effektive BUY/SELL-Reihenfolge, gleiche Produkt-ID, Mengen und Average Cost; [backend/app/features/trade_position/persistence/repositories.py](../../backend/app/features/trade_position/persistence/repositories.py) liefert effektive Historie. TradeManagementPage/ExecutionDatesPanel konsumieren bestehende API. |
| Test / Commit | [tests/unit/backend/features/trade_position/test_application.py](../../tests/unit/backend/features/trade_position/test_application.py), [test_projector.py](../../tests/unit/backend/features/trade_position/test_projector.py), [test_corrections_timeline.py](../../tests/unit/backend/features/trade_position/test_corrections_timeline.py); [tests/e2e/ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts), [trade-execution-corrections.spec.ts](../../tests/e2e/trade-execution-corrections.spec.ts), [trade-timeline.spec.ts](../../tests/e2e/trade-timeline.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Prüfgrenze: [ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts) ist Browser-UI mit abgefangenem HTTP; Domain-/Service- und native PostTrade-/Reportowner-Journeys sind getrennte Belege für echte Verarbeitung/Persistenz. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Technischer Sprint-10-Closeout und historische Releasebelege erhalten; keine eigenständige neue menschliche Fachabnahme aus den technischen Gates. |
| Software-Auslieferung | Tag `v1.2.0-trade-management` zeigt auf `9be01b334e3a1134b412b157c7fd2f17e981f9d6`; aktuelle Implementierung in v1.5.52. Der historische Text READY FOR RELEASE TAG ist kein aktueller Lieferblocker. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Menschliche Bedienabnahme des aktuellen Teilverkaufs-/Korrekturwegs fehlt → korrekter Restbestand und verständliche Realisation → vorhandener Execution-/Positionowner → synthetischer Teilverkauf mit Preis-/Währungsbeleg → datierter Abnahmefall bestätigt Restmenge, Average Cost, Realisation und erhaltene Historie; technische Mengen-/Replay-/Korrekturtests sind vorhanden. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-017-close"></a>
<details>
<summary>PB-017 — Vollverkauf und Abschluss</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M5: Trade schließen. Bereich/Querschnitt: 5. Bestehender Bezug: FT-010; FT-009 gemeinsamer Execution-/Position-Owner. Lieferziel: A, B. |
| Arbeitsstatus | Released (technisch ausgelieferter FT-010-Teilscope); Business Review (aktuelle Nutzerabnahme) |
| Abgeschlossener Teilumfang | Vollverkauf führt aus effektiver Historie zu Menge null/CLOSED und FT-011-Eignung; kein separat editierbarer CLOSED-Status. |
| Soll / Nicht-Soll | **Soll:** Realer voller SELL schließt wirtschaftlich durch effektive Historie; FT-011 erst danach. **Nicht-Soll:** Kein unabhängig editierbarer CLOSED-Status und keine virtuelle Ausführung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme. |
| Implementierung / Consumer | [backend/app/features/trade_position/service/application.py](../../backend/app/features/trade_position/service/application.py) steuert record_initial_purchase/record_external_purchase/record_additional_purchase/record_sale, Korrekturen und Managementevents über UoW. [domain/projector.py](../../backend/app/features/trade_position/domain/projector.py) prüft effektive BUY/SELL-Reihenfolge, gleiche Produkt-ID, Mengen und Average Cost; [backend/app/features/trade_position/persistence/repositories.py](../../backend/app/features/trade_position/persistence/repositories.py) liefert effektive Historie. TradeManagementPage/ExecutionDatesPanel konsumieren bestehende API. |
| Test / Commit | [tests/unit/backend/features/trade_position/test_application.py](../../tests/unit/backend/features/trade_position/test_application.py), [test_projector.py](../../tests/unit/backend/features/trade_position/test_projector.py), [test_corrections_timeline.py](../../tests/unit/backend/features/trade_position/test_corrections_timeline.py); [tests/e2e/ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts), [trade-execution-corrections.spec.ts](../../tests/e2e/trade-execution-corrections.spec.ts), [trade-timeline.spec.ts](../../tests/e2e/trade-timeline.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Prüfgrenze: [ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts) ist Browser-UI mit abgefangenem HTTP; Domain-/Service- und native PostTrade-/Reportowner-Journeys sind getrennte Belege für echte Verarbeitung/Persistenz. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Technischer Sprint-10-Closeout und historische Releasebelege erhalten; keine eigenständige neue menschliche Fachabnahme aus den technischen Gates. |
| Software-Auslieferung | Tag `v1.2.0-trade-management` zeigt auf `9be01b334e3a1134b412b157c7fd2f17e981f9d6`; aktuelle Implementierung in v1.5.52. Der historische Text READY FOR RELEASE TAG ist kein aktueller Lieferblocker. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Menschliche Abnahme des Abschluss→Nachbeobachtung-Wechsels fehlt → Benutzer beginnt Lernen erst nach wirtschaftlich geschlossenem Trade → FT-009/010→FT-011-Consumer → synthetischer Vollverkauf plus Korrekturfall → dokumentierte Reise zeigt passenden geschlossenen Trade und verhindert FT-011 nach einer wieder offenen effektiven Historie; keine Neuimplementierung des Handoffs. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-017-history"></a>
<details>
<summary>PB-017 — Event-Historie und historische Korrekturen</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M5: Event-Historie. Bereich/Querschnitt: 5. Bestehender Bezug: FT-010; FT-009 gemeinsamer Execution-/Position-Owner. Lieferziel: A, B. |
| Arbeitsstatus | Released (technisch ausgelieferter FT-010-Teilscope); Business Review (aktuelle Nutzerabnahme) |
| Abgeschlossener Teilumfang | Unveränderliche Execution-/Managementereignisse, Supersession und zusammengesetzte Timeline ohne doppelte SELL-Wahrheit implementiert. |
| Soll / Nicht-Soll | **Soll:** Ausführungen und Managementevents unveränderlich erhalten; Korrektur/Supersession leitet aktuellen Zustand neu ab. **Nicht-Soll:** Keine zweite Verkaufstatsache in der Timeline, kein Überschreiben historischer Fakten. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Fachabnahme. |
| Implementierung / Consumer | [backend/app/features/trade_position/service/application.py](../../backend/app/features/trade_position/service/application.py) steuert record_initial_purchase/record_external_purchase/record_additional_purchase/record_sale, Korrekturen und Managementevents über UoW. [domain/projector.py](../../backend/app/features/trade_position/domain/projector.py) prüft effektive BUY/SELL-Reihenfolge, gleiche Produkt-ID, Mengen und Average Cost; [backend/app/features/trade_position/persistence/repositories.py](../../backend/app/features/trade_position/persistence/repositories.py) liefert effektive Historie. TradeManagementPage/ExecutionDatesPanel konsumieren bestehende API. |
| Test / Commit | [tests/unit/backend/features/trade_position/test_application.py](../../tests/unit/backend/features/trade_position/test_application.py), [test_projector.py](../../tests/unit/backend/features/trade_position/test_projector.py), [test_corrections_timeline.py](../../tests/unit/backend/features/trade_position/test_corrections_timeline.py); [tests/e2e/ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts), [trade-execution-corrections.spec.ts](../../tests/e2e/trade-execution-corrections.spec.ts), [trade-timeline.spec.ts](../../tests/e2e/trade-timeline.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Prüfgrenze: [ft010-trade-management.spec.ts](../../tests/e2e/ft010-trade-management.spec.ts) ist Browser-UI mit abgefangenem HTTP; Domain-/Service- und native PostTrade-/Reportowner-Journeys sind getrennte Belege für echte Verarbeitung/Persistenz. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Technischer Sprint-10-Closeout und historische Releasebelege erhalten; keine eigenständige neue menschliche Fachabnahme aus den technischen Gates. |
| Software-Auslieferung | Tag `v1.2.0-trade-management` zeigt auf `9be01b334e3a1134b412b157c7fd2f17e981f9d6`; aktuelle Implementierung in v1.5.52. Der historische Text READY FOR RELEASE TAG ist kein aktueller Lieferblocker. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Fachliche Abnahme der Auswirkungen historischer Korrekturen auf Review/Learning fehlt → Nutzer erkennt alte Fakten und heutigen wirksamen Stand → FT-010-Historienowner plus FT-011/012-Currentnessconsumer → geschlossener Referenztrade mit Review/Evidence und nachträglicher Korrektur → datierter Fall weist Original-/Folgeversionen und veraltete Ableitungen nach; Currentnessrest beim bestehenden PB-018-Anker führen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**UI4-Fortschreibung vom 26.10.2026:** Ein gemeinsamer Timeline-Read versorgt
„Aktuelle Buchungen“, die ersetzende schreibgeschützte Historie und genau einen
an die ausgewählte wirksame Execution gebundenen Datum-/Währungseditor.
Die bisherige zweite Timeline unter Alerts und der zusätzliche Stornierungszweig
entfallen. Originale, Korrekturverknüpfungen, Erfassungszeiten und Währungsquellen
bleiben erhalten. Der gemeinsame Navigationsschutz, die gesonderten Retry-/Replay-
Verträge und der Erhalt paralleler Managemententwürfe sind im
[UI4-Implementierungs- und Qualifikationsnachweis](../implementation/UI_TRADE_BOOKINGS_CONSOLIDATION.md)
mit Akzeptanzfällen und konkreten Tests dokumentiert. Abschließender Prüfstand im
Draft-PR mit Commit-/Treebezug; native PostgreSQL- und geroutete UI-Mockbelege werden
getrennt ausgewiesen. Die historischen Nachweise oben behalten ihren Codebezug.
Keine allgemeine Mengen-/Preis-/Seiten- oder historische Managementkorrektur-UI,
keine automatische Review-/Journal-/Lesson-Neubindung und kein Merge/Release
werden mit diesem begrenzten Schnitt behauptet.

**Nachfolgende Freigabe vom 26.10.2026:** Die Nutzeranweisung zur Integration bei
grünen Prüfungen und zur PC-Bereitstellung erweitert die ursprüngliche
Übergabegrenze. **1.5.22** erhält einen neuen Nachweis des gemeinsamen Stands mit
UI3, anschließend die regulären Main-Gates und den bestehenden Tag-Publisher.
Commit-, Tree- und Workflowbezüge werden in
[PR #287](https://github.com/burckhju/trading-workspace/pull/287) festgehalten;
Softwarebereitstellung, fachliche Abnahme und tatsächlich installierter PC-Stand
bleiben getrennt. Die ursprünglichen historischen Nachweise oben bleiben erhalten.

</details>

</details>

<a id="pb-017-product-change"></a>
<details>
<summary>PB-017 — Produktwechsel</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M4: Produktwechsel. Bereich/Querschnitt: 4, 5. Bestehender Bezug: FT-008/FT-010; Umsetzungseigentum erst nach Entscheidung, keine neue Paketgrenze. Lieferziel: B. |
| Arbeitsstatus | Analysis (ursprünglicher Produktwechsel offen) |
| Abgeschlossener Teilumfang | Erfassung realer SELLs und BUYs ist vorhandene Vorleistung. |
| Soll / Nicht-Soll | **Soll:** Wechsel zwischen konkreten Produkten erhält wirtschaftliche SELL-/BUY-Fakten, Planherkunft und verständliche Trade-Identität. **Nicht-Soll:** Kein PRODUCT_CHANGED-Ereignis, das Ausführungen verdeckt; keine Mutation von Trade.product_id. |
| Befundklasse / Lückenart | Eigenständige ursprüngliche Funktion im geprüften Pfad nachweislich fehlend; vorhandene Bausteine unten erhalten. **Art der Restarbeit:** Fehlende Funktion plus fachliche Entscheidung. |
| Implementierung / Consumer | [docs/features/FT-010_TRADE_MANAGEMENT.md](../../docs/features/FT-010_TRADE_MANAGEMENT.md), Abschnitt Product change boundary, schließt Produktwechsel im V1-Scope ausdrücklich aus. PositionProjector verlangt jede Execution.product_id == Trade.product_id; es gibt keine Wechselbeziehung und keinen PRODUCT_CHANGED-Managementtyp. Unabhängiger SELL/BUY ist keine vollständige Produktwechselreise. |
| Test / Commit | FT-010-Tests prüfen gleiche Produktidentität und wirtschaftliche Fakten; kein Test einer expliziten Wechselbeziehung. Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Gesonderter Trade-Identitäts-/Korrekturentscheid und ADR laut FT-010 erforderlich; keine dokumentierte Entfernung von M4. |
| Software-Auslieferung | Kein eigenständiger Produktwechselrelease. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Trade-Identität/Verknüpfung bei Produktwechsel fehlen → Benutzer kann Wechsel nachvollziehen, ohne Ausführungsfakten oder Planherkunft zu verlieren → vorhandener FT-009/010-Owner und FT-008-Consumer → Product Owner entscheidet getrennte Trades versus explizite Wechselbeziehung, Korrektur-/Lernsemantik → ADR, Akzeptanzfälle und implementierter Pfad erhalten beide realen SELL-/BUY-Fakten, exakte Produkt-/Planversionen und historische Korrekturen; keine Mutation von Trade.product_id. |
| Umfangsentscheidung | Belegt: nicht Teil von FT-010 V1. Nicht belegt: dauerhafte Verschiebung/Entfernung aus M4. Dieser Eintrag verantwortet die Restklärung; PB-015 verweist nur hierher. |

</details>

<a id="pb-017-gross-pnl"></a>
<details>
<summary>PB-017 — Positionsbezogenes realisiertes Brutto-PnL</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M5: abgeleitetes Positionsergebnis; Vorleistung für M8. Bereich/Querschnitt: 5, 8. Bestehender Bezug: FT-010 auf FT-009 Execution-/Position-Vertrag. Lieferziel: C. |
| Arbeitsstatus | Released (realisierte Brutto-/Währungsqualifikation); Business Review (reale Datenabnahme) |
| Abgeschlossener Teilumfang | Positions-Bruttorechnung, historische Währungsqualifikation und bereits veröffentlichte v1.5.30/31-Teile abgeschlossen. Alte Releasebereitstellungsreste nicht fortführen. |
| Soll / Nicht-Soll | **Soll:** Realisiertes Brutto-PnL und Einstand aus effektiven BUY-/SELL-Fakten nach bestehender Average-Cost-Semantik ableiten. **Nicht-Soll:** Keine Gebühren, Steuern, Nettoerträge, Depot-Equity oder tradeübergreifende Performance erfinden. |
| Befundklasse / Lückenart | Vorhandene Funktion; reale Daten-/Entscheidungsblockade oder fehlender Betriebswirkungsnachweis einer ausgelieferten Korrektur; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Daten/Prüfung. |
| Implementierung / Consumer | [backend/app/features/trade_position/domain/projector.py](../../backend/app/features/trade_position/domain/projector.py) verwendet Average Cost und SELL-Beiträge; [service/currency_evidence.py](../../backend/app/features/trade_position/service/currency_evidence.py), `currency_confirmations.py`, [valuation_basis.py](../../backend/app/features/trade_position/service/valuation_basis.py) und Domain-Währungsresolver qualifizieren historische Kaufwährungen statt sie aus heutiger Quote zu erfinden. Bereits bestätigte Quellen werden wiederverwendet; keine Netto-/FX-/Equityrechnung. |
| Test / Commit | [tests/unit/backend/features/trade_position/test_projector_trace.py](../../tests/unit/backend/features/trade_position/test_projector_trace.py), [test_currency_evidence_owner.py](../../tests/unit/backend/features/trade_position/test_currency_evidence_owner.py), [test_historical_position_valuation_basis.py](../../tests/unit/backend/features/trade_position/test_historical_position_valuation_basis.py), [test_historical_currency_resolution.py](../../tests/unit/backend/features/trade_position/test_historical_currency_resolution.py); [tests/e2e/realized-gross-report-postgres.spec.ts](../../tests/e2e/realized-gross-report-postgres.spec.ts), [execution-currency-reuse.spec.ts](../../tests/e2e/execution-currency-reuse.spec.ts). Wesentliche Assertion-/Guardpfade in der Erstprüfung gelesen; unveränderte Pfade durch den Main-Deltaabgleich bestätigt. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | V1-Währungs-/Periodenvertrag 17.10. und Wiederverwendung 20.10. sowie [#297](https://github.com/burckhju/trading-workspace/pull/297)/#298/Releasefreigaben erhalten; reale Quellen-/Fachabnahme separat. |
| Software-Auslieferung | v1.5.9 `254fe35b76027b72cd989715e17bd0ae55af55eb`; v1.5.30 `7a3a583d236be128957999a34ae0854911bc6a40`; v1.5.31 tatsächlich `5f1b675e09bd993da8e0576067e3e466c5b5bbdb`; sämtliche Teile in v1.5.52. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 auf dem PC am 19.11.2026; eine gesonderte Bedien-/Fachabnahme dieser Teilfähigkeit ist daraus nicht ableitbar. |
| Restarbeit / nächste Abhängigkeit | Historische Währungs-/Kostenbasisquellen des realen Bestands fehlen teils → Benutzer sieht belastbare Bruttowerte oder konkreten Nichtberechenbarkeitsgrund → vorhandener Execution-/Positionowner, FT-012-Performance als Leser → Originalausführungsbelege und lesender Bestandsnachweis → jede betroffene Kostenbasis ist quellengenau qualifiziert oder explizit unbekannt; Fachabnahme bestätigt Brutto-/Währungsgrenzen. Weitere Performanceanforderungen bei PB-019, keine erneute Bruttoimplementierung. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**Fortschreibung 28.10.2026:** Der [enge laufende Bewertungsvertrag samt tatsächlicher Qualifikation](../implementation/POSITION_VALUATION_CURRENCY_QUALIFICATION.md)
verwendet denselben Ownerprojektor und Resolver auf Basis Main `dc89dfa65758dfc1258a8fab657257f6598b0179`
/ 1.5.29. Marktwert und PnL sind getrennt qualifiziert; unbekannte, gemischte
oder abweichende Kaufkostenwährungen liefern fehlendes PnL mit Grund.
Der Vertrag wurde vor der Implementierung festgelegt; Rot-/Grünnachweise und
die lokalen regulären Gates sind inzwischen erbracht. Die Nachweisdokumentation
bindet die tatsächlich geprüften lokalen Commits und die identischen
veröffentlichten Trees. Aktuelle headgebundene CI-Ergebnisse und Reviewbereitschaft:
[PR #297](https://github.com/burckhju/trading-workspace/pull/297).
Historische Nachweise und Freigaben oben beziehen sich auf ihre früheren Schnitte;
der ursprüngliche PR-Auftrag erlaubte keine Integration, Veröffentlichung oder
Installation. Fachabnahme und reale Quellenabdeckung bleiben offen; Consumerstatus
in [PB-016](#pb-016-positions).

**Liefernachtrag 28.10.2026:** Mit **„wenn grün mergen und für den PC bereitstellen“**
liegt nun eine eigene Freigabe für diesen Währungsfix vor. [PR #297](https://github.com/burckhju/trading-workspace/pull/297)
ist auf `1f6ca802df25b2d508338ac837fdfb39ac79eca2` integriert.
[v1.5.30](../releases/V1.5.30-POSITION-PNL-CURRENCY.md) hält die neue
Veröffentlichungsqualifikation getrennt von den historischen Lieferbelegen oben.
Bei Anlage des Nachtrags noch kein veröffentlichter v1.5.30-Tag und kein
PC-Installationsnachweis; unveränderter Finanz-/Währungsvertrag.

**Liefernachtrag 28.10.2026 zu v1.5.31:** [PR #298](https://github.com/burckhju/trading-workspace/pull/298)
ist nach grüner CI auf `271d2abbad076c867352297b96e29b6aa4b19092` integriert.
Der [historische Quellenvertrag mit Integrations- und Prüfbelegen](../implementation/HISTORICAL_EXECUTION_CURRENCY.md)
ergänzt die automatische Wiederverwendung einmal geprüfter Quellen in
Performanceberichten und laufender Positionsbewertung. Heutige EUR-Listings
allein reichen weiterhin nicht. Der Auftrag **„Update für pc bereitstellen“**
autorisiert den [engen Release v1.5.31](../releases/V1.5.31-HISTORICAL-EXECUTION-CURRENCY.md).
Bei Anlage dieses Nachtrags steht dessen Veröffentlichung noch aus; Release-PR,
Main, Publisher und tatsächlicher Tag-/Commitbezug erhalten eigene Belege.
Keine PC-Installation, produktive Datenkorrektur oder vollständige M8-Abnahme.

</details>

</details>

### PB-018

[Zulässige Nachbeobachtung](#pb-018-observation) · [Virtuelle Weiterführung](#pb-018-virtual) · [Exit Review und Handoff](#pb-018-review) · [Vergleich tatsächlicher und virtueller Ausstiege](#pb-018-exit-comparison) · [Korrekturen, Review-Currentness und historische Herkunft](#pb-018-currentness)

<a id="pb-018-observation"></a>
<details>
<summary>PB-018 — Zulässige Nachbeobachtung</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M6: Nachbeobachtung. Bereich/Querschnitt: 7. Bestehender Bezug: FT-011. Lieferziel: B. |
| Arbeitsstatus | Released — implementierter FT-011-V1-Start technisch abgeschlossen; Business Review der fachlichen Nutzung offen. |
| Abgeschlossener Teilumfang | Wirtschaftliches Exitgate, Listingauflösung und persistierter Start; die alte allgemeine Aufforderung, echte Persistenz erst nachzuweisen, ist durch vorhandene PostgreSQL-/Owner-Browserfälle erledigt. |
| Soll / Nicht-Soll | **Soll:** Nachbeobachtung startet nur nach tatsächlichem vollständigem wirtschaftlichem Exit und mit historischem Produkt-/Listingkontext. **Nicht-Soll:** Kein Beobachtungsstart allein durch manuell gesetzten Abschlussstatus; keine neue reale Position. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung; reale Datenversorgung. |
| Implementierung / Consumer | PostTradeObservationService.start in [backend/app/features/post_trade/application/observation_service.py](../../backend/app/features/post_trade/application/observation_service.py) prüft realen Vollabschluss und historischen Produktkontext, löst das Basiswertlisting und persistiert genau eine Observation pro Trade über bestehende UOW. [frontend/src/features/post_trade/pages/PostTradeLearningPage.tsx](../../frontend/src/features/post_trade/pages/PostTradeLearningPage.tsx) bindet diesen Command an; externe Trades ohne Plan sind zulässig. |
| Test / Commit | [tests/integration/backend/post_trade/test_post_trade_application_lifecycle_postgres.py](../../tests/integration/backend/post_trade/test_post_trade_application_lifecycle_postgres.py); [test_post_trade_repositories_postgres.py](../../tests/integration/backend/post_trade/test_post_trade_repositories_postgres.py) (Unique-Observation, Persistenz, Rollback); [tests/e2e/post-trade-journal-postgres.spec.ts](../../tests/e2e/post-trade-journal-postgres.spec.ts) und [post-trade-evidence-history-postgres.spec.ts](../../tests/e2e/post-trade-evidence-history-postgres.spec.ts) (echte BUY/SELL, verweigerter Frühstart). Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Dokumentierter FT-011-V1-Vertrag und historische Acceptance-Matrizen gelten für ihren Umfang. Keine neue menschliche fachliche Nutzungsabnahme gefunden. Historische Baseline [docs/implementation/SPRINT_11_FT011_SPECIFICATION_BASELINE.md](../../docs/implementation/SPRINT_11_FT011_SPECIFICATION_BASELINE.md): Accepted after repository-first S11 review; [docs/implementation/SPRINT_11_FT011_BACKEND_ACCEPTANCE_MATRIX.md](../../docs/implementation/SPRINT_11_FT011_BACKEND_ACCEPTANCE_MATRIX.md): damalige 35/35 AT-S11, 107 Unit-/11 PostgreSQL-Fälle und vollständiges Backendgate PASS. Dieser damalige V1-Umfang bleibt anerkannt. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende fachliche Betriebsabnahme für reale geschlossene Trades → Benutzer kann zulässige Beobachtung samt historischem Listing nachvollziehen → FT-011 post_trade, lesend FT-009/010 und FT-004 → freigegebener realer Vollabschluss und belegte Listingbindung → protokollierter Start-/Wiederholungs-/Nicht-zulässig-Fall mit unveränderten wirtschaftlichen Fakten; fehlende Kursversorgung ausdrücklich als Datenrest dokumentieren. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-018-virtual"></a>
<details>
<summary>PB-018 — Virtuelle Weiterführung</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M6: Virtuelle Weiterführung. Bereich/Querschnitt: 7. Bestehender Bezug: FT-011. Lieferziel: B. |
| Arbeitsstatus | Released — 20-EOD-Evidenzberechnung abgeschlossen; Business Review des breiteren ursprünglichen Vergleichsanspruchs offen. |
| Abgeschlossener Teilumfang | 20-EOD-Auswahl, Extremwerte, Schluss und Levelkreuzung mit ehrlicher Unvollständigkeit. |
| Soll / Nicht-Soll | **Soll:** Der definierte Nachbeobachtungshorizont verwendet nachvollziehbare gespeicherte Beobachtungsdaten. **Nicht-Soll:** Keine virtuellen Daten als reale Ausführung, keine erfundene historische Warrant-Equity. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Fachliche Entscheidung/Abnahme; Datenversorgung. |
| Implementierung / Consumer | [backend/app/features/post_trade/domain/observation_metrics.py](../../backend/app/features/post_trade/domain/observation_metrics.py) wählt 20 reale EOD-Beobachtungen streng nach dem Exitdatum, sortiert, weist doppelte Handelstage mit Fehler zurück und synthetisiert keine fehlenden Tage. Höchst-/Tiefstwert, letzter Schluss und erste Ziel-/Stopkreuzungen werden berechnet. observation_service.refresh liest gespeicherte DailyPrices und schließt erst bei vollständigem Horizont. PostTradeReviewPage zeigt Underlying-Nachbeobachtung neben tatsächlichem Exit. Kein hypothetisches Warrant-PnL. |
| Test / Commit | [tests/unit/backend/features/post_trade/test_observation_metrics.py](../../tests/unit/backend/features/post_trade/test_observation_metrics.py); [test_acceptance_contracts.py](../../tests/unit/backend/features/post_trade/test_acceptance_contracts.py) (Laufzeitende kürzt Underlying-Horizont nicht); [tests/integration/backend/post_trade/test_post_trade_application_lifecycle_postgres.py](../../tests/integration/backend/post_trade/test_post_trade_application_lifecycle_postgres.py); Owner-E2E 19→20. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Fester FT011_V1_OBSERVATION_COUNT=20 ist implementierter dokumentierter V1-Vertrag. Gesamtumfang von „virtueller Weiterführung“ bleibt gegen ursprüngliches M6 fachlich zu bestätigen; keine Warrant-Rendite aus Basiswertdaten ableiten. Historische Baseline [docs/implementation/SPRINT_11_FT011_SPECIFICATION_BASELINE.md](../../docs/implementation/SPRINT_11_FT011_SPECIFICATION_BASELINE.md): Accepted after repository-first S11 review; [docs/implementation/SPRINT_11_FT011_BACKEND_ACCEPTANCE_MATRIX.md](../../docs/implementation/SPRINT_11_FT011_BACKEND_ACCEPTANCE_MATRIX.md): damalige 35/35 AT-S11, 107 Unit-/11 PostgreSQL-Fälle und vollständiges Backendgate PASS. Dieser damalige V1-Umfang bleibt anerkannt. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Ungeklärte Vollständigkeit des M6-Vergleichs über den bestehenden 20-EOD-Umfang hinaus → Benutzer versteht, welche hypothetische Aussage der Vergleich zulässt → FT-011 post_trade und TC-001 market_data → fachlich bestätigter Preis-/Horizontvertrag und tatsächliche Datenabdeckung → dokumentierte Annahme des vorhandenen Umfangs oder präziser Erweiterungsauftrag mit Referenzfällen; keine erneute Implementierung der bestehenden EOD-Logik. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-018-review"></a>
<details>
<summary>PB-018 — Exit Review und Handoff</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M6: Exit Review. Bereich/Querschnitt: 7. Bestehender Bezug: FT-011. Lieferziel: B. |
| Arbeitsstatus | Released — Review-/Finalisierungs-/Handoffpfad technisch abgeschlossen; Business Review offen. |
| Abgeschlossener Teilumfang | Persistierter Draft→Final, nichtleere Begründung, zulässiges NOT_ASSESSABLE und genaue Handoffversion; vollständiger Browser-/DB-Bedienweg vorhanden. |
| Soll / Nicht-Soll | **Soll:** Abgeschlossene Beobachtung und finalisierte aktuelle Reviewversion erlauben einen versionsgenauen Handoff. **Nicht-Soll:** Finalisierung erzeugt keine automatische Lesson oder Modellfreigabe. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung. |
| Implementierung / Consumer | [backend/app/features/post_trade/application/exit_review_service.py](../../backend/app/features/post_trade/application/exit_review_service.py) erstellt/ändert DRAFT, finalisiert nur nach COMPLETED und erneut vollständigen Eingängen und speichert vier explizite Bewertungen, Begründung und Input-Fingerprint. [handoff_service.py](../../backend/app/features/post_trade/application/handoff_service.py) verlangt COMPLETED/FINALIZED/CURRENT und genaue Version. PostTradeReviewPage bietet Folgeversion und getrennte Currentnessprüfung; PostTradeLearningPage den bewussten Übergang. |
| Test / Commit | [tests/unit/backend/features/post_trade/test_exit_review_service.py](../../tests/unit/backend/features/post_trade/test_exit_review_service.py), [test_acceptance_contracts.py](../../tests/unit/backend/features/post_trade/test_acceptance_contracts.py), [test_handoff_service.py](../../tests/unit/backend/features/post_trade/test_handoff_service.py); [tests/integration/backend/post_trade/test_post_trade_application_lifecycle_postgres.py](../../tests/integration/backend/post_trade/test_post_trade_application_lifecycle_postgres.py); [tests/e2e/post-trade-journal-postgres.spec.ts](../../tests/e2e/post-trade-journal-postgres.spec.ts) (Reviewfinal, Folgeversion, Journalhandoff). Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historische Review-/Handoffverträge erhalten; technische Validierung ersetzt keine menschliche Angemessenheitsabnahme der Bewertungen. Historische Baseline [docs/implementation/SPRINT_11_FT011_SPECIFICATION_BASELINE.md](../../docs/implementation/SPRINT_11_FT011_SPECIFICATION_BASELINE.md): Accepted after repository-first S11 review; [docs/implementation/SPRINT_11_FT011_BACKEND_ACCEPTANCE_MATRIX.md](../../docs/implementation/SPRINT_11_FT011_BACKEND_ACCEPTANCE_MATRIX.md): damalige 35/35 AT-S11, 107 Unit-/11 PostgreSQL-Fälle und vollständiges Backendgate PASS. Dieser damalige V1-Umfang bleibt anerkannt. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende menschliche Abnahme der Reviewbedienung → Benutzer kann Exit nachvollziehbar bewerten, unbewertbare Aspekte markieren und spätere Korrekturen erklären → FT-011 post_trade → vorhandene 20-EOD-Evidence und genaue Plan-/Exitquelle → dokumentierte Fachabnahme von finalem Review, NOT_ASSESSABLE und Folgeversion; automatische Lesson/Modellfreigabe bleibt ausgeschlossen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-018-exit-comparison"></a>
<details>
<summary>PB-018 — Vergleich tatsächlicher und virtueller Ausstiege</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M6: Vergleich tatsächlicher und virtueller Ausstiege. Bereich/Querschnitt: 7. Bestehender Bezug: FT-011. Lieferziel: B. |
| Arbeitsstatus | Released — Gegenüberstellung tatsächlicher Exitfakten und Basiswert-Evidenz abgeschlossen; Analysis des weitergehenden Vergleichsumfangs. |
| Abgeschlossener Teilumfang | Vorhandene Gegenüberstellung und deren echte Datenpfade, nicht nur Router. |
| Soll / Nicht-Soll | **Soll:** Tatsächliche Exitfakten und hypothetische Nachbeobachtung mit offengelegter Preis-/Datenbasis unterscheiden. **Nicht-Soll:** Underlying-Bewegung ist nicht automatisch hypothetische Warrant-Rendite oder Gebühren-/Netto-PnL. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Fachliche Entscheidung; gegebenenfalls Implementierung/Daten nach Entscheidung. |
| Implementierung / Consumer | [query_service.py](../../backend/app/features/post_trade/application/query_service.py) / `read_adapters.py` liefern tatsächliche SELLs, Vollabschluss und Brutto-PnL getrennt von Basiswert-EOD. [PostTradeReviewPage.tsx](../../frontend/src/features/post_trade/pages/PostTradeReviewPage.tsx) zeigt Actual (Full Exit, PnL, Executionliste) neben Counterfactual (Highest High, Lowest Low, Final Close), Originalplan und späteren Managementlevels. [observation_metrics.py](../../backend/app/features/post_trade/domain/observation_metrics.py) liefert zusätzlich Ziel-/Stopkreuzungen. Keine bewiesene hypothetische Optionsscheinertragsrechnung. |
| Test / Commit | [tests/unit/backend/features/post_trade/test_query_service.py](../../tests/unit/backend/features/post_trade/test_query_service.py), [test_observation_metrics.py](../../tests/unit/backend/features/post_trade/test_observation_metrics.py); [PostTradeReviewPage.test.tsx](../../frontend/src/features/post_trade/pages/PostTradeReviewPage.test.tsx); PostgreSQL-Lifecycle und Journal-Ownerstrecke. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Der begrenzte V1-Vergleich ist konkret. Ob er die ursprüngliche M6-Formulierung vollständig erfüllt, benötigt eine dokumentierte Produktabnahme; keine stillschweigende Erweiterung auf Netto-/Warrant-Renditen. Historische Baseline [docs/implementation/SPRINT_11_FT011_SPECIFICATION_BASELINE.md](../../docs/implementation/SPRINT_11_FT011_SPECIFICATION_BASELINE.md): Accepted after repository-first S11 review; [docs/implementation/SPRINT_11_FT011_BACKEND_ACCEPTANCE_MATRIX.md](../../docs/implementation/SPRINT_11_FT011_BACKEND_ACCEPTANCE_MATRIX.md): damalige 35/35 AT-S11, 107 Unit-/11 PostgreSQL-Fälle und vollständiges Backendgate PASS. Dieser damalige V1-Umfang bleibt anerkannt. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende Entscheidung zur ausreichenden Vergleichsaussage → Benutzer erhält einen fachlich erklärten Vergleich ohne falsche Gleichsetzung von Underlying und Produkt → FT-011 post_trade → Produktentscheidung zu Messgröße, Preisachse, Horizont und Datenlücken → angenommene vorhandene V1-Grenze oder eigener präziser Restauftrag mit unabhängigen Referenzwerten und benötigter Originalhistorie. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-018-currentness"></a>
<details>
<summary>PB-018 — Korrekturen, Review-Currentness und historische Herkunft</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M5/M6/M7: historische Korrekturen als durchgängiger Vertrag. Bereich/Querschnitt: 7; Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: FT-010 → FT-011 → FT-012. Lieferziel: B, D. |
| Arbeitsstatus | Released — technische Korrektur-/Currentness-/Historienkette abgeschlossen; Business Review offen. |
| Abgeschlossener Teilumfang | Die im alten Rest geforderte echte Korrektur→Review→Evidence→Lesson-Nachweiskette ist technisch vorhanden und auf aktuellen Owner-Journeys qualifizierbar. |
| Soll / Nicht-Soll | **Soll:** Korrekturen erhalten alte Fakten und Versionen; veraltete Review-/Evidence-Kontexte bleiben erkennbar. **Nicht-Soll:** Keine nachträgliche Umschreibung bereits materialisierter Evidence auf latest. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung; Skalierungs-/Bediennachweis. |
| Implementierung / Consumer | exit_review_service.refresh_currentness vergleicht Fingerprint und markiert bisherigen Finalstand STALE; inspect_version_currentness prüft lesend konkrete Versionen. JournalService trennt unveränderlichen Inhalt von heutigem Quellenstatus, fordert explizites Rebind bei Drafts. FT011EvidenceHistory und JournalEvidenceOrigin zeigen exakte alte Review-/Journal-/Lessonversionen ohne latest-Ersatz. |
| Test / Commit | [tests/integration/backend/post_trade/test_post_trade_application_lifecycle_postgres.py](../../tests/integration/backend/post_trade/test_post_trade_application_lifecycle_postgres.py)::test_changed_inputs_turn_finalized_review_stale_and_block_handoff; [test_ft011_materialization_command_postgres.py](../../tests/integration/backend/post_trade/test_ft011_materialization_command_postgres.py); [tests/e2e/post-trade-journal-postgres.spec.ts](../../tests/e2e/post-trade-journal-postgres.spec.ts) und [post-trade-evidence-history-postgres.spec.ts](../../tests/e2e/post-trade-evidence-history-postgres.spec.ts) (reale Executionkorrektur, alte Evidence/Versionen unverändert, neue Review/Journal/Lessonversion). Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historische Quellen-/Supersessionverträge erhalten; keine behauptete neue menschliche Abnahme. Historische Baseline [docs/implementation/SPRINT_11_FT011_SPECIFICATION_BASELINE.md](../../docs/implementation/SPRINT_11_FT011_SPECIFICATION_BASELINE.md): Accepted after repository-first S11 review; [docs/implementation/SPRINT_11_FT011_BACKEND_ACCEPTANCE_MATRIX.md](../../docs/implementation/SPRINT_11_FT011_BACKEND_ACCEPTANCE_MATRIX.md): damalige 35/35 AT-S11, 107 Unit-/11 PostgreSQL-Fälle und vollständiges Backendgate PASS. Dieser damalige V1-Umfang bleibt anerkannt. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende Fachabnahme der Currentnesserklärung und großvolumiger Historien → Benutzer versteht alte Inhalte und heutige Quellenprüfung getrennt → FT-011/FT-012 mit bestehenden Quellenreads → repräsentative Historie, Review/Journalkorrekturfall und explizite Testdaten → protokollierte Fach-/Bedienabnahme ohne automatische Retargetierung; Lastkriterien erst konkret festlegen statt Funktionsneubau. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

> Fortschreibung 21.10.2026: Die unabhängige [lesende Einzeltrade-Quellenansicht](../implementation/TRADE_SOURCE_VIEW_QUALIFICATION.md) verbindet konkrete Review-/Journalversionen mit getrennt ausgewiesener heutiger Quellenprüfung. Veröffentlicht in Draft-PR #272; echte Quellenreise über Browser/API/PostgreSQL auf 8cc68f6 bestanden, einschließlich unveränderter historischer Inhalte bei separat berechnetem STALE. Vollständige finale CI-/Mobilnachweise sind checkoutgebunden im PR zu prüfen; die damalige Abschlussstatistik-Integration blieb offen. Der getrennt beauftragte [Integrationsschnitt](../implementation/CLOSED_TRADE_SOURCE_INTEGRATION_QUALIFICATION.md) verbindet jetzt Liste, qualifiziertes Ergebnis und genaue Quellen im Entwicklungsbranch; neue Vollgate-/Browsernachweise bleiben an seinen PR gebunden. Keine automatische Revalidierung, kein main-Merge und kein neuer Release.

</details>

</details>

### PB-019

[Exit-Review-Evidence bewusst materialisieren](#pb-019-materialization) · [Journalentwurf und Journalabschluss](#pb-019-journal) · [Regelabweichungen dokumentieren](#pb-019-deviations) · [Belegte Lessons Learned](#pb-019-lessons) · [Entscheidungsbewertung getrennt vom Ergebnis](#pb-019-decision-quality) · [Performancekennzahlen](#pb-019-performance-metrics) · [Tradeübergreifende Statistiken](#pb-019-performance-statistics) · [Performance-Dashboards](#pb-019-performance-dashboards) · [Perioden- und Tradeauswertungen](#pb-019-performance-evaluations)

<a id="pb-019-materialization"></a>
<details>
<summary>PB-019 — Exit-Review-Evidence bewusst materialisieren</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M6→M7: Übergang zum Lernen. Bereich/Querschnitt: 7. Bestehender Bezug: FT-012; FT-011 bleibt Quellowner. Lieferziel: B, D. |
| Arbeitsstatus | Business Review — fachlicher Abnahmenachweis offen; FT-011-Evidence-Materialisierung und Historieninventar technisch qualifiziert und ausgeliefert. |
| Abgeschlossener Teilumfang | Beide damaligen V1-Race-/Inventarlücken; Integration/Auslieferung sind am heutigen Main bereits erfolgt. Alte „PR-Prüfung/normaler Merge/Release als nächstes“ sind historisch. |
| Soll / Nicht-Soll | **Soll:** Ein expliziter idempotenter FT-012-Befehl materialisiert unveränderliche Evidence mit exakter Reviewversion. **Nicht-Soll:** Keine automatische Interpretation, keine zweite Readinesslogik in FT-012. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung. |
| Implementierung / Consumer | [backend/app/features/post_trade/application/materialization_handoff.py](../../backend/app/features/post_trade/application/materialization_handoff.py) schützt exakte Quelle im Owner; [learning/application/ft011_evidence_history_service.py](../../backend/app/features/learning/application/ft011_evidence_history_service.py) und [ft011_materialization_status_service.py](../../backend/app/features/learning/application/ft011_materialization_status_service.py) lesen unabhängiges historisches Inventar. Bestehender FT-012-Materialisierungscommand bindet unveränderliche Evidence an konkrete ExitReviewVersion. [Ft011EvidenceHistory.tsx](../../frontend/src/features/learning/components/Ft011EvidenceHistory.tsx) zeigt alte LessonVersion-Relationen und neue getrennte Evidence. |
| Test / Commit | [tests/integration/backend/post_trade/test_ft011_materialization_command_postgres.py](../../tests/integration/backend/post_trade/test_ft011_materialization_command_postgres.py) (Parallelität, gleicher/anderer Idempotenzschlüssel, STALE, falsche Version, Nachfolger); [tests/e2e/post-trade-evidence-history-postgres.spec.ts](../../tests/e2e/post-trade-evidence-history-postgres.spec.ts); [docs/implementation/FT011_MATERIALIZATION_CONSISTENCY_QUALIFICATION.md](../../docs/implementation/FT011_MATERIALIZATION_CONSISTENCY_QUALIFICATION.md) (historischer eigener Commit 0863248b0c44e7c36d41b29acbef56b451d2592f). Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | ADR-POST-FT012-007 definiert technischen Konsistenzumfang. Menschliche Fachabnahme und große Historien nicht belegt. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende Fach-/Lastabnahme des vorhandenen Inventars → Benutzer materialisiert bewusst und findet exakt die damalige Evidence/Lesson wieder → FT-012 learning mit FT-011 materialization_handoff → repräsentative historische und konkurrierende Fälle → Fachabnahme von SOURCE_BUSY, alter STALE-Evidence und neuer idempotenter Materialisierung, definierte Antwortzeit bei vereinbarter Historiengröße. |
| Umfangsentscheidung | Kein paralleler Owner, keine geänderte 20-EOD- oder Journal-Schreibregel. Ältere offene Race-/Inventarhinweise gelten für deren damalige Baselines; der neue Nachweis ist kein pauschaler Abschluss von M6/M7 oder aller PB-019-Fähigkeiten. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

> Fortschreibung 2026-10-16: neuer abgegrenzter Konsistenz-/Inventarschnitt aus v1.5.7 (`3faf0f76…`). Bestehende Journal-/Lesson-Owner und 20-EOD-Semantik unverändert. Historische Prüfbezüge unten sind keine Qualifikation der neuen Änderungen.
> Qualifikationsfortschreibung: [eigener Nachweis auf gemeinsamem Commit](../implementation/FT011_MATERIALIZATION_CONSISTENCY_QUALIFICATION.md). Die folgende Tabelle beschreibt diesen technischen Schnitt; ältere Notizen bleiben als historische Belege erhalten.

> Nachweisfortschreibung 2026-10-14: [vollständige Repository-Integration und abgegrenzte Qualifikation](../implementation/POST_TRADE_LEARNING_HANDOFF_REVIEW.md) in Draft-PR #259 auf v1.5.6. b40: 2600 Backendtests einschließlich drei unabhängiger PostgreSQL-Fälle; dort bezeichneter 8f-Testmerge: 456 Frontendtests und 51 Browserfälle. Drei neue Browserfälle verwenden abgefangenes HTTP, keine vollständige Journal-/DB-Nutzerreise.
> First-party-Review-Pin und UI-Readback sind ein technischer Teilschnitt, keine Abnahme des Journals oder des gesamten Lernprozesses. Arbeitsstatus und Betriebsfreigabe werden durch diese Notiz nicht hochgestuft.

</details>

</details>

<a id="pb-019-journal"></a>
<details>
<summary>PB-019 — Journalentwurf und Journalabschluss</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M7: Journal. Bereich/Querschnitt: 7. Bestehender Bezug: FT-012; bestehende Evaluation-Ownership. Lieferziel: B. |
| Arbeitsstatus | Business Review — fachliche Abnahme offen; Journal-V1 einschließlich Folgeversion, Quellenbindung und Evidence technisch abgeschlossen und ausgeliefert. |
| Abgeschlossener Teilumfang | Journalentwurf, Abschluss, Versionierung, exakte Herkunft, historischer Lesemodus, Evidence-Übergabe und UI6-Navigation; frühere Draft-/Release-/Installationsfreigabereste überholt. |
| Soll / Nicht-Soll | **Soll:** Ein eigenständiger Journalentwurf dokumentiert Reflexion und genaue Trade-/Review-Herkunft; Abschlussregeln sind testbar festgelegt. **Nicht-Soll:** Performance ist keine Voraussetzung für einen Entwurf. Exit Review, LearningEvidence und Lesson sind kein stiller Ersatz für Journal. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung; Entscheidung/Implementierung für externe Journale. |
| Implementierung / Consumer | [learning/application/journal_service.py](../../backend/app/features/learning/application/journal_service.py) implementiert CREATE_DRAFT, SAVE_DRAFT, FINALIZE, REBIND_SOURCE, MATERIALIZE mit Idempotenz, tradebezogener Sperre und edit_revision. [journal_repository.py](../../backend/app/features/learning/persistence/journal_repository.py) persistiert echte TradeJournalVersionen. [journal_router.py](../../backend/app/features/learning/api/journal_router.py) / [journalClient.ts](../../frontend/src/features/learning/services/journalClient.ts) / [TradeJournalPanel.tsx](../../frontend/src/features/learning/components/TradeJournalPanel.tsx) / [useTradeJournal.ts](../../frontend/src/features/learning/components/useTradeJournal.ts) bilden den Benutzerweg. Finale Inhalte bleiben unverändert; bewusste neue Version kopiert Inhalt und pinnt genaue Reviewquelle. Leeres Final bleibt zulässig und sichtbar. |
| Test / Commit | [tests/integration/backend/learning/test_journal_write_postgres.py](../../tests/integration/backend/learning/test_journal_write_postgres.py); [tests/unit/backend/features/learning/test_journal_commands.py](../../tests/unit/backend/features/learning/test_journal_commands.py) und [test_journal_api.py](../../tests/unit/backend/features/learning/test_journal_api.py); [tests/e2e/post-trade-journal-postgres.spec.ts](../../tests/e2e/post-trade-journal-postgres.spec.ts) (BUY/SELL→19/20 EOD→Review→Journal→Evidence→Lesson→Korrektur→Folgeversion mit alten Pins); UI-Lokalsuiten TradeJournalPanel/journalViewState. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | ADR-POST-FT012-005 ist Implementierungsentscheidung für autorisierten V1-Schnitt, ausdrücklich keine menschliche Domainabnahme. Optionale drei Textfelder und leerer Final sind bereits entschieden, nicht als neu fehlende Implementierung planen. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende menschliche V1-Abnahme sowie nicht gelieferter ExternalObservationJournal-Editor → Benutzer kann eigene Reflexion samt leerem Final und alter Quelle bewusst nachvollziehen; externer Journalbedarf wird gesondert entschieden → FT-012 learning, FT-011 als Quellenowner → dokumentierte Fach-/Bedienfälle und Entscheidung zum externen Journalumfang → V1-Fachabnahme plus expliziter abgegrenzter Folgeauftrag oder dokumentierte Scopeentscheidung für externe Journale; bestehende Tradejournal-Funktion nicht neu bauen. |
| Umfangsentscheidung | M7 bleibt ursprüngliche Referenz. Journal-V1 ist kein pauschaler Abschluss von M7 oder des ganzen Lernbereichs; keine neuen Scores, Pflichtbewertungen, Importquellen oder Modellaktivierungen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

> Umsetzungsschnitt 2026-10-14: [Journal-Schreibvertrag und Abnahmekriterien](../implementation/FT012_JOURNAL_WRITE_DOR.md), [ADR zur Versionierung/Quellenbindung](../decisions/ADR-POST-FT012-005-JOURNAL-WRITE-LIFECYCLE.md). Auf getrenntem Entwicklungsbranch aus PR #259: vorhandenes Modell → Commands/UOW → API → Entwurf/Finalisierung/Folgeversion → explizite Journal-Evidence. Historienanzeige bleibt bei veralteter Quelle verfügbar; TradePlan-Hard-Delete erhält eine Final-Historien-Sperre.
> Fortschreibung 2026-10-15: [eigene Journal-Qualifikation](../implementation/FT012_JOURNAL_WRITE_QUALIFICATION.md) auf gemeinsamem Prüfcommit abgeschlossen. Die Tabelle führt den aktuellen begrenzten Arbeitsstand. Keine menschliche Fachabnahme, Veröffentlichungsversion oder Zielinstallation wird behauptet. Die folgenden Bestandsnotizen bleiben als Stand **vor** diesem Journal-Schnitt erhalten.


> Bestandsnotiz 2026-10-14: [vollständiger Checkout und Journal-Vertragsvorschlag](../implementation/POST_TRADE_LEARNING_HANDOFF_REVIEW.md) bestätigen Journalmodelle und Evidence-Lesetypen, aber keinen Journal-Schreibservice, entsprechende UOW-Repositories, registrierte Schreibroute oder Editor im FT-012-Consumer. Die Domain erlaubt leere Finals und enthält dort keinen konkreten Review-Pin.
> Journal-Commands, API, UI, Finalisierung, Folgeversion und Datenbanknachweise sind durch den Handoff-Patch nicht geliefert. Keine automatische Verschärfung durch Performance und keine neue Freigabe für zusätzliche Pflichtbewertungen.

**UI6-Fortschreibung vom 27.10.2026:** Die
[Konsolidierung der Journalansicht und exakten Quellenaufrufe](../implementation/UI_JOURNAL_CONSOLIDATION.md)
baut auf Main `eff24912ebfc1499fcea2cbf32dc1dbf8b0975e4` / `v1.5.23` mit den
integrierten UI1–UI5 auf. Unter `/post-trade?trade_id=…&journal_version_id=…`
bleibt die verlangte Journalversion exakt gebunden; fehlerhafte Quellenaufrufe
erhalten keinen neuesten Ersatzstand. Lesemodus, vollständig vorbefüllte
Bearbeitung und Bestätigung teilen sich einen Journaltextbereich. Gespeicherte
Revision und lokale Eingaben bleiben getrennt, ebenso Journalstatus und heutige
Quellenprüfung. Ein zentraler Navigationsschutz koordiniert Journal, beide
eingebetteten Lessonformulare sowie die begrenzten Review-/Materialisierungsadapter.
Die vorhandenen Journalcommands und ihre Idempotenz bleiben erhalten; der normale
Lesson-POST erhält keine Journal-Replaygarantie. Der eigene Bericht bindet die
tatsächlich ausgeführten Prüfungen, Commit/Tree und verbleibenden Grenzen und
dokumentiert die kleine Dateikollision mit PR #90. Übergabe als separater Draft-PR;
fachlicher Arbeitsstatus, historische Nachweise und offene Zielinstallation
bleiben erhalten. Merge, Versionserhöhung und Veröffentlichung gehören zu einem
eigenständigen Folgeauftrag.

</details>

</details>

<a id="pb-019-deviations"></a>
<details>
<summary>PB-019 — Regelabweichungen dokumentieren</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M7: Regelabweichungen. Bereich/Querschnitt: 7; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-012; Reviewquelle FT-011. Lieferziel: B, D. |
| Arbeitsstatus | Analysis — vorhandene manuelle Review-/Journal-Dokumentation abgeschlossen, vollständiger Regelabweichungsvertrag offen. |
| Abgeschlossener Teilumfang | Freitext-/Prozesstreue-Dokumentation und genaue Review-/Journalherkunft. |
| Soll / Nicht-Soll | **Soll:** Abweichungen beziehen sich auf die tatsächlich verwendete Regel-/Planversion und belegte Fakten. **Nicht-Soll:** Keine nachträgliche Bewertung alter Entscheidungen mit latest-Regeln. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Fachliche Entscheidung; Implementierung nach bestätigtem Delta. |
| Implementierung / Consumer | ExitReviewVersion speichert process_adherence, timing, risk_decision, overall_exit_decision und rationale; JournalVersion speichert what_went_well, would_do_differently und additional_notes mit exakter Reviewversion. Diese Felder erlauben qualitative Reflexion. In den gelesenen aktiven Services/DTOs kein vollständiges strukturiertes regel-ID-/modellversionsbezogenes Abweichungsregister. |
| Test / Commit | [tests/unit/backend/features/post_trade/test_acceptance_contracts.py](../../tests/unit/backend/features/post_trade/test_acceptance_contracts.py) (NOT_ASSESSABLE); Journal-Commandtests und nativer Journal-/Lessonweg prüfen Persistenz, nicht Vollständigkeit einer Regelabweichungstaxonomie. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Keine angenommene Definition eines vollständigen Regelabweichungsumfangs nachgewiesen. Manuelle Qualitätsurteile sind bestehende Funktion. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Ungeklärter Umfang jenseits vorhandener Prozesstreue und Reflexion → Benutzer kann Abweichung auf damals gültige Regel/Planversion und Fakten zurückführen → FT-012 learning, Quellen FT-011/FT-007 → Definition erforderlicher Regelreferenzen, Abweichungstypen und nicht beurteilbarer Fälle → fachlich angenommene Kriterienmatrix samt positivem/negativem Beispiel; danach ausschließlich fehlende Felder/Consumer mit Versions- und Korrekturtests umsetzen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-019-lessons"></a>
<details>
<summary>PB-019 — Belegte Lessons Learned</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M7: Lessons Learned. Bereich/Querschnitt: 7. Bestehender Bezug: FT-012. Lieferziel: B, D. |
| Arbeitsstatus | Business Review — fachliche Abnahme offen; explizite Lesson-Erstellung, Prüfung und Folgeversion technisch abgeschlossen und ausgeliefert. Weitere Umfänge bleiben separat. |
| Abgeschlossener Teilumfang | Explizite Review- und Folgeversionsstrecke, UI3 und integrierte Erfolgsnavigation; kein weiterhin offener UI3-Draft. Die FT011-Konsistenzlücke nicht wieder aufmachen. |
| Soll / Nicht-Soll | **Soll:** Eine bewusste Interpretation referenziert konkrete LearningEvidence und eine unveränderliche LessonVersion. **Nicht-Soll:** Evidence-Transport erzeugt keine Lesson; Lesson erzeugt kein automatisches Modellapproval. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung; Entscheidung/Implementierung für getrennte Komforterweiterungen. |
| Implementierung / Consumer | lesson_service.create_with_tags commitet Lesson, erste Version, Evidence und Tags atomar. [lesson_review_service.py](../../backend/app/features/learning/application/lesson_review_service.py) / [lesson_review_commands.py](../../backend/app/features/learning/application/lesson_review_commands.py) sperren Lesson, pinnen Version/Status/Signal und lösen Review unverändert, mit Folgeversion oder RETIRED. Neue Version braucht explizites SUPPORTS; Relationssnapshot und Supersedes bleiben erhalten. LessonDetailPage/LessonReviewPanel/JournalEvidenceOrigin zeigen genaue Version, vorbefüllten Editor und aktuelle Quellenprüfung. |
| Test / Commit | [tests/integration/backend/learning/test_explicit_lesson_review_postgres.py](../../tests/integration/backend/learning/test_explicit_lesson_review_postgres.py); [tests/unit/backend/features/learning/test_lesson_review_resolutions.py](../../tests/unit/backend/features/learning/test_lesson_review_resolutions.py); [tests/e2e/post-trade-journal-postgres.spec.ts](../../tests/e2e/post-trade-journal-postgres.spec.ts) prüft echte neue Journal-Evidence, SUPPORTS/QUALIFIES, persistierte Lesson V2 und unveränderte V1; [post-trade-evidence-history-postgres.spec.ts](../../tests/e2e/post-trade-evidence-history-postgres.spec.ts) prüft exakte alte Lessonlinks. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | ADR-POST-FT012-006 und historische technische Qualifikation gelten; Menschliche Fachabnahme des Interpretations-/Reviewwegs weiterhin nicht belegt. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende Fach-/Bedienabnahme und bewusst ausgeschlossene RETIRED-Reaktivierung/Titel-Tag-Bearbeitung → Benutzer interpretiert Evidenz nachvollziehbar und korrigiert versioniert → FT-012 learning → bestehende Evidenz-/Versionsverträge und priorisierte Entscheidung zu Erweiterungen → dokumentierte V1-Abnahme von Quellenalterung versus Widerspruch; Erweiterungen jeweils mit eigener Umfangsentscheidung und Tests, ohne bereits vorhandene Reviewstrecke neu zu planen. |
| Umfangsentscheidung | Vorhandene Lesson-/Review-Verträge konsolidiert; kein neuer Backend-Lifecycle oder automatischer Governance-Befehl. Produkt-/Plankonsolidierungen [#284](https://github.com/burckhju/trading-workspace/pull/284)/#285 sind bereits integriert und werden hier nicht erneut bearbeitet. Journal bleibt eigener ursprünglicher Anspruch. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**Aktueller Integrationsabgleich 28.10.2026:** [PR #295](https://github.com/burckhju/trading-workspace/pull/295)
ist am 28.10.2026 mit Merge `13e8d5331abab32d4998118e83aaecbc231dea31`
integriert; dessen Head war `36e846cf9bcdaeb47981328597cb05335fe83d1f`.
Die gemeinsame Lesson-Erfolgsnavigation und der Erhalt bestätigter Ergebnisse
bei Verwerfen im gleichen Evidence-Kontext sind Bestandteil der aktuellen
Basis `dc89dfa65758dfc1258a8fab657257f6598b0179` / 1.5.29.
Der frühere Draft-/Übergabestand oben bleibt historischer Nachweis.
[Reviewbeleg](../reviews/REMAINING_WORK_INTEGRATION_2026-10-28.md) und
[PR #296](https://github.com/burckhju/trading-workspace/pull/296) trennen technische
Qualifikation und anschließende Softwarebereitstellung. Keine neue menschliche
Fachabnahme oder PC-Installation wird daraus abgeleitet. Diese Änderungen werden
im Währungsfix erhalten und nicht erneut implementiert; #90 bleibt als
historischer PR von diesem Auftrag unberührt.

</details>

</details>

<a id="pb-019-decision-quality"></a>
<details>
<summary>PB-019 — Entscheidungsbewertung getrennt vom Ergebnis</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M7: Entscheidungsbewertung. Bereich/Querschnitt: 7. Bestehender Bezug: FT-011 Review / FT-012 Journal und Lessons. Lieferziel: B, D. |
| Arbeitsstatus | Analysis — gespeicherte qualitative Exitbewertung und Quellensicht abgeschlossen; allgemeiner M7-Bewertungsmaßstab offen. |
| Abgeschlossener Teilumfang | Qualitative Exitbewertung und exakte historische Quellensicht. |
| Soll / Nicht-Soll | **Soll:** Prozess-/Entscheidungsqualität und wirtschaftliches Ergebnis werden mit erklärten Kriterien getrennt bewertet. **Nicht-Soll:** Ein positiver Ertrag beweist keine gute Entscheidung; keine erfundenen Scorekriterien. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Fachliche Entscheidung/Abnahme; ggf. Implementierung nach Delta. |
| Implementierung / Consumer | exit_review_service.finalize speichert vom Benutzer bestätigte timing/process_adherence/risk_decision/overall_exit_decision plus rationale und Fingerprint. PostTradeReviewPage rendert/bearbeitet diese getrennt vom tatsächlichen Bruttoergebnis; Tradequellenansicht zeigt exakte Review-/Journal-/Evidence-/Lessonpins. Keine automatische Ableitung guter Entscheidungen aus Gewinn. |
| Test / Commit | [tests/unit/backend/features/post_trade/test_acceptance_contracts.py](../../tests/unit/backend/features/post_trade/test_acceptance_contracts.py); [tests/e2e/post-trade-journal-postgres.spec.ts](../../tests/e2e/post-trade-journal-postgres.spec.ts); [tests/e2e/closed-trades-report-postgres.spec.ts](../../tests/e2e/closed-trades-report-postgres.spec.ts) und [support/trade_source_journey.ts](../../tests/e2e/support/trade_source_journey.ts) für Quellenreise. Tests belegen Speicherung und Trennung, keine fachliche Güte des Urteils. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Vollständige Bewertung von Analyse, Einstieg, Risikomanagement, Ausstieg und Lernen gemäß PROJECT/M7 benötigt einen angenommenen Maßstab; keine neuen Scores erfinden. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende gemeinsame Kriterien für vollständige Entscheidungsqualität → Benutzer kann Prozessqualität und Geldresultat getrennt bewerten → FT-011 Review / FT-012 Journal und Lessons → bestätigte Kriterien für die ursprünglichen Entscheidungsaspekte und Nichtbeurteilbarkeit → angenommene Kriterienmatrix mit Beispielentscheidungen; vorhandene Exitfelder zuordnen, nur belegte fehlende Aspekte anschließend umsetzen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<a id="pb-019-review-context"></a>

**Beauftragter Übersichtsschritt vom 09.12.2026 — integriert, PC-Lieferschnitt v1.5.64:**
Vor den bestehenden Bewertungsfeldern werden die exakt gebundene ursprüngliche
Planversion, getrennte datierte Änderungen, tatsächliche Käufe/Teilverkäufe,
getrennte Optionsschein-/Basiswertdiagramme und das vollständige Bruttoergebnis
zusammengeführt. Der bestehende Abschlussowner berücksichtigt alle früheren
Verkaufsbeiträge; ungeklärte Währung, Gebühren und Kurslücken bleiben sichtbar.
Beschriftungen der Bewertungsansicht sind deutsch, interne Vertragswerte bleiben
erhalten. Die neue Übersicht ist lesend und verändert keine Entwürfe,
Finalisierungen, Quellenfingerprints oder Erkenntnisübergaben.
[Umfang, gespeicherte Quellen, Abnahmefall und Browseranleitung](../implementation/POST_TRADE_REVIEW_CONTEXT.md)
dokumentieren diesen abgegrenzten Auftrag. Genau ein späterer Vergleich
„erste Teilverkaufsmenge bis zum tatsächlichen Vollausstieg halten“ ist dort
vorbereitet; fehlende Preis-/Zeit-/Produktstatusbasis bleibt „Nicht belastbar
berechenbar“. Dieser Schnitt führt noch keine Szenariorechnung ein. Der allgemeine
M7-Bewertungsmaßstab und die menschliche Fachabnahme bleiben offen. Der
Übergabenachweis liegt in [PR #392](https://github.com/burckhju/trading-workspace/pull/392):
Head `8f49eb780d55041e2ea27a39318f3620590a652d` bestand 6.754 Backendtests
mit 90,27 % Coverage, 2.898 Frontendtests und sämtliche regulären CI-Gates.
Der vollständige Smoke enthält einen ausgewiesenen Warrant-Admin-Fall, der erst
im vorgesehenen Wiederholungsversuch bestand; seine Ursache ist nicht festgestellt.
Die neuen Kontextfälle, der Chart-Fallback und die beiden nativen Journal-/Historyfälle
bestanden ohne Wiederholung. Fünf lesende Abschnitte ließen die Datenbank unverändert.
Die Nachweise bleiben an diesen Head gebunden.

Nach der Nutzerfreigabe „wenn grün mergen und für den pc bereitstellen“ wurde
PR #392 mit `0d21146549b913fb3cf126c2e143280f3a18ec7e` in Main integriert.
Der danach integrierte [gemeinsame Versionsschnitt v1.5.64](../releases/V1.5.64-MANAGED-GETTEX-OPT-IN.md)
aus [PR #390](https://github.com/burckhju/trading-workspace/pull/390) enthält den
Nachbereitungsschritt vollständig. Sein Main-Commit ist
`5fda1a7f0f9cda6f3339abeee0d1a8baf074e46c`; seine eigenen drei erfolgreichen
Main-Pushgates sind Voraussetzung für den unveränderten Publisher. Erst der
zurückgelesene Tag mit vollständigem Commit wird mit dem dazu qualifizierten
neuen Linux-Launcher übergeben. Der normale Updateaufruf erhält die Einstellungen;
eine gettex-Aktivierung folgt nicht aus diesem Nachbereitungsauftrag.

Der verbleibende [PR #393](https://github.com/burckhju/trading-workspace/pull/393)
beschränkt sich auf die Reflow-Synchronisierung der bestehenden strikten
Überlaufprüfung im synthetischen Browsertest und diese Statusdokumentation.
Anwendungscode, Paketversionen, Migrationen und Updatevertrag bleiben dabei
unverändert. Seine Qualifikation auf dem gemeinsamen Stand und sein Merge
folgen getrennt; der Merge erfolgt nach Veröffentlichung von v1.5.64.
Integration, Veröffentlichung und tatsächlich bestätigte PC-Installation
bleiben getrennte Nachweise; dieser Auftrag führt keinen Eingriff auf dem PC aus.

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

> Fortschreibung 21.10.2026: [Quellenansicht und A1–A16-Prüfgrenzen](../implementation/TRADE_SOURCE_VIEW_QUALIFICATION.md) ergänzen ausschließlich die Anzeige gespeicherter Exit-Bewertung, genauer Journal-/Evidence-/Lessonbeziehungen und Originalplanung. 598 Frontendtests und 680 betroffene Backend-Unitfälle bestanden; Quellen-Browserreise mit exakten L1-/Journalpins und Nichtmutation jetzt tatsächlich bestanden (Draft-PR #272). Der erste Backend-Volllauf fand zwei korrigierte Fixturefehler; sein Ergebnis wird nicht als grüner Abschluss gewertet. Finale Vollgate-/Mobilnachweise bleiben im PR getrennt gebunden. Gesamtergebnis/Abschlusslisten-Einstieg werden im gesonderten [Integrationsschnitt](../implementation/CLOSED_TRADE_SOURCE_INTEGRATION_QUALIFICATION.md) an den bestehenden Reportowner angebunden; exakte neue Prüfbindung im Integrations-PR. Menschliche Fachabnahme und Zielinstallation bleiben offen. Der allgemeine Bewertungsumfang bleibt **Analysis**, nicht durch reine Quellenanzeige erledigt.

</details>

</details>

<a id="pb-019-performance-metrics"></a>
<details>
<summary>PB-019 — Performancekennzahlen</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M8: Performancekennzahlen. Bereich/Querschnitt: 8. Bestehender Bezug: FT-012; vorhandener Evaluation-Owner. Lieferziel: C. |
| Arbeitsstatus | Business Review (fachliche Abnahme des begrenzten Umfangs); Brutto-SELL-/Abschlusskennzahlen und vier Basisstatistiken technisch abgeschlossen und ausgeliefert. Analysis (weitere Kennzahlen). |
| Abgeschlossener Teilumfang | Brutto-SELL- und vollständige Tradeergebnisse sowie vier benannte Basiskennzahlen; erneute Umsetzung von Trefferquote/Mittel/Median/Profit-Faktor entfällt. |
| Soll / Nicht-Soll | **Soll:** Kennzahlen besitzen explizite Bedeutung, Daten-/Währungsgrenzen, Nenner und Behandlung unbekannter Werte. **Nicht-Soll:** Keine erfundene Equity, Nullgebühren, FX-Historie oder Netto-Performance. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Prüfung/Daten; fachliche Entscheidung für Erweiterungen. |
| Implementierung / Consumer | [performance/domain/report.py](../../backend/app/features/performance/domain/report.py) und [closed_report.py](../../backend/app/features/performance/domain/closed_report.py) verwenden effektive Ausführungen, PositionProjector und historischen Währungsresolver. [closed_statistics.py](../../backend/app/features/performance/domain/closed_statistics.py) berechnet Trefferquote, Durchschnitt, Median und Brutto-Profit-Faktor allein aus vollständiger Abschlusskohorte und ungerundeten Ownerbeträgen; neutrale Trades bleiben im Nenner. PARTIAL/NOT_COMPUTABLE/EMPTY liefern Gründe statt künstlicher Werte. [ClosedTradeStatistics.tsx](../../frontend/src/features/performance/components/ClosedTradeStatistics.tsx) zeigt genaue Definition, Population, Einheit und Rohwert. |
| Test / Commit | [tests/unit/backend/features/performance/test_closed_statistics.py](../../tests/unit/backend/features/performance/test_closed_statistics.py) (unabhängiger Vier-Trade-Golden, kleine Vorzeichen, neutral, gerader/ungerader Median, Rundung, keine Verluste, unvollständige Quellen); [tests/e2e/closed-trades-report-postgres.spec.ts](../../tests/e2e/closed-trades-report-postgres.spec.ts) und [realized-gross-report-postgres.spec.ts](../../tests/e2e/realized-gross-report-postgres.spec.ts); [ux4-c-performance-visualization.spec.ts](../../tests/e2e/ux4-c-performance-visualization.spec.ts). Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | ADR-S10-008/009 plus bestätigter Statistikauftrag 25.10.2026 und UX4-C-Releasefreigabe 07.11.2026 definieren begrenzte Teilumfänge; keine Gesamt-M8-Fachabnahme. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende tatsächliche Währungsquellenabdeckung und fachliche M8-Gesamtabgrenzung → Benutzer sieht belastbare Kennzahlen oder konkrete Datenlücken → FT-012 performance mit FT-009/010-Owner → geprüfte Ausführungs-/Währungsquellen und Entscheidung zu zusätzlichen Kennzahlen → reale Beispielkohorte gegen unabhängige Referenzwerte abgenommen; fehlende Währungen bleiben ungeklärt; weiterer Netto-/FX-/Equityumfang nur mit eigenem entschiedenem Vertrag. |
| Umfangsentscheidung | Der enge erste Brutto-SELL-Schnitt erfüllt keinen vollständigen M8-Umfang. Statistik-/Kohorten-/Diagramm-/Exportanforderungen bleiben erhalten; weitere Kennzahlen behalten ihre eigenen offenen Fachverträge. |

</details>

<a id="pb-019-performance-statistics"></a>
<details>
<summary>PB-019 — Tradeübergreifende Statistiken</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M8: Statistiken. Bereich/Querschnitt: 8. Bestehender Bezug: FT-012; vorhandener Evaluation-Owner. Lieferziel: C. |
| Arbeitsstatus | Business Review — fachliche Gesamtabnahme offen; vollständige Abschlusskohorte und closed-trade-statistics-v1 technisch abgeschlossen und ausgeliefert; historische Vertragsfreigaben erhalten. |
| Abgeschlossener Teilumfang | Abschlusskohorte, Vorzeichenzähler und alle vier Statistikwerte sind im ausgelieferten Stand; historische Texte „neue Head-/Merge-/Releasequalifikation erst offen“ nicht mehr aktuelle Aufgabe. |
| Soll / Nicht-Soll | **Soll:** Aggregation erklärt Population, offene/geschlossene Trades, Korrekturen und Filter. **Nicht-Soll:** Keine undefinierte Grundgesamtheit oder aus Teildaten abgeleitete Erfolgsquote. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Prüfung; Datenversorgung; Entscheidung für breitere Statistik. |
| Implementierung / Consumer | [closed_report.py](../../backend/app/features/performance/domain/closed_report.py) trennt acht disjunkte Gruppen nach realem Vollabschluss/Periodenzuordnung/Währungsqualifikation, summiert gesamte wirksame Lebenszeitverkäufe je Trade. [closed_statistics.py](../../backend/app/features/performance/domain/closed_statistics.py) liest genau diese Antwort/Basis, verwendet COMPLETE und N>0, setzt keine Teildatenquote an. ClosedTradesReportView und ClosedTradeStatistics zeigen Backendzahlen, Populationsgrenzen und exakte Quellen. |
| Test / Commit | [tests/unit/backend/features/performance/test_closed_report.py](../../tests/unit/backend/features/performance/test_closed_report.py), [test_closed_statistics.py](../../tests/unit/backend/features/performance/test_closed_statistics.py); [tests/integration/backend/test_closed_trades_report_postgres.py](../../tests/integration/backend/test_closed_trades_report_postgres.py); [tests/e2e/closed-trades-report-postgres.spec.ts](../../tests/e2e/closed-trades-report-postgres.spec.ts); [tests/e2e/ux4-c-performance-visualization.spec.ts](../../tests/e2e/ux4-c-performance-visualization.spec.ts). Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Kohorten-/Signum-/Abdeckungsentscheidung in ADR-S10-009, vier zusätzliche Kennzahlen im Vertrag [CLOSED_TRADE_STATISTICS_V1.md](../../docs/implementation/CLOSED_TRADE_STATISTICS_V1.md) vom 25.10.2026; menschliche Gesamtabnahme offen. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende fachliche Betriebsabnahme und Definition weiterer Statistikfragen → Benutzer erhält erklärbare vollständige Kohorten mit belastbaren Daten → FT-012 performance → reale Beleggrundlage und angenommene zusätzliche Statistikbedürfnisse → dokumentierter Abgleich COMPLETE/PARTIAL/EMPTY, neutralem Trade und fehlendem Verlustnenner; zusätzlicher Statistikumfang mit konkretem Nutzen und Referenzfällen entschieden. |
| Umfangsentscheidung | Die drei engen Kohortenregeln sind entschieden; ursprüngliches M8 bleibt sichtbar. Kein Netto-/FX-/Equity-Modell, keine Modellaktivierung und keine pauschale Erledigung weiterer Statistikanforderungen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**Begrenzter Statistiknachtrag 25.10.2026:** Der neue Nutzerauftrag gibt
Trefferquote, durchschnittliches Bruttoergebnis, Median und Profit-Faktor brutto
als `closed-trade-statistics-v1` zur Umsetzung und Qualifikation bis zum
Draft-PR frei. Diese vier Kennzahlen waren im ursprünglichen ADR-S10-009 noch
ausgeschlossen. Sie verwenden ausschließlich vollständige Abschlussberichte
mit positiver Population, dieselben ungerundeten Ownerergebnisse und dieselbe
Berichtsbasis; Teilberichte liefern verständlich begründete Nullwerte.
[Neuer Vertrag, vorab bestimmte Referenzfälle und Qualifikation](../implementation/CLOSED_TRADE_STATISTICS_V1.md).
Die bisherigen Kohorten-/Quellennachweise bleiben erhalten. Dieser Auftrag
autorisiert keinen Merge, Release, Tag oder PC-Update; insbesondere wird die
frühere Freigabe für #278 nicht übertragen.

</details>

</details>

<a id="pb-019-performance-dashboards"></a>
<details>
<summary>PB-019 — Performance-Dashboards</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M8: Dashboards. Bereich/Querschnitt: 8. Bestehender Bezug: FT-012; vorhandener Evaluation-Owner. Lieferziel: C. |
| Arbeitsstatus | Business Review — menschliche Fach-/Bedienabnahme offen; gemeinsamer Performancebereich und SELL-Beitragsgrafik technisch abgeschlossen und ausgeliefert. Weiterer Umfang bleibt zu klären. |
| Abgeschlossener Teilumfang | Einzel-SELL-Grafik, Originalwerttabelle, Kennzahlenkacheln und gemeinsamer Filterrahmen. Alte pauschale Aussage „Diagramme noch offen“ ist falsch. |
| Soll / Nicht-Soll | **Soll:** Lesende Auswertung zeigt Kennzahlen, Grenzen, Datenlücken und Herkunft verständlich. **Nicht-Soll:** Operational Workspace und Marktcharts sind kein Performance-Dashboard; keine Frontend-Zweitberechnung. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Prüfung; fachliche Entscheidung/Implementierung für darüber hinausgehende Dashboards. |
| Implementierung / Consumer | [PerformanceWorkspace.tsx](../../frontend/src/features/performance/pages/PerformanceWorkspace.tsx) verbindet bestehende SELL-/Abschlussberichte mit einem Zeitraum-/Zeitzonenfilter bei getrennten Antworten. [RealizedGrossVisualization.tsx](../../frontend/src/features/performance/components/RealizedGrossVisualization.tsx) / [RealizedGrossPlot.tsx](../../frontend/src/features/performance/components/RealizedGrossPlot.tsx) zeigen einzelne wirksame SELL-Beiträge aus derselben Antwort samt semantischer Originalwerttabelle, lokalen Seiten, Quellenaufruf und Diagrammfehler-Fallback. ClosedTradeStatistics zeigt vier Backendkennzahlen. Keine synthetische Zeit-/Equityachse und keine Frontend-Finanzrechnung. |
| Test / Commit | [tests/e2e/ux4-c-performance-visualization.spec.ts](../../tests/e2e/ux4-c-performance-visualization.spec.ts) (9 Fälle: 320/390/1280 px, Tastatur, native 200/400-Prozent-Zooms, Chart-Lade/Renderfehler, unverfügbare Werte); RealizedGrossVisualization*`.test.tsx`; [tests/e2e/performance-workspace-ui.spec.ts](../../tests/e2e/performance-workspace-ui.spec.ts). Historische vollständige Qualifikation in [V1.5.42-UX4-PERFORMANCE-QUALITY-LIFECYCLE.md](../../docs/releases/V1.5.42-UX4-PERFORMANCE-QUALITY-LIFECYCLE.md). Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | UX4-C-Schnitt integriert und mit v1.5.42 bereitgestellt; automatisierte Responsiv-/Tastaturtests sind keine menschliche Screenreader-/Touch-/Domainabnahme. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende menschliche UX-/Fachabnahme und unentschiedener zusätzlicher Dashboardnutzen → Benutzer versteht SELL-Ereignisse, vollständige Trades und Datenlücken auch assistiv → FT-012 performance, vorhandene UI-Owner → vorhandene C/D-Artefakte und reale Nutzungsszenarien → protokollierte Tastatur-/Screenreader-/Touch-/Fachabnahme; nur zusätzliche konkret entschiedene Visualisierungen oder Export als neuer Rest, vorhandene Grafik nicht erneut bauen. |
| Umfangsentscheidung | Der enge erste Brutto-SELL-Schnitt erfüllt keinen vollständigen M8-Umfang. Statistik-/Kohorten-/Diagramm-/Exportanforderungen bleiben erhalten; weitere Kennzahlen behalten ihre eigenen offenen Fachverträge. |

</details>

<a id="pb-019-performance-evaluations"></a>
<details>
<summary>PB-019 — Perioden- und Tradeauswertungen</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M8: Auswertungen. Bereich/Querschnitt: 8. Bestehender Bezug: FT-012; vorhandener Evaluation-Owner. Lieferziel: C. |
| Arbeitsstatus | Business Review — Fach-/Datenabnahme offen; SELL-Zeitraum-/Vollabschlussauswertung, Quellenreise und gemeinsame Filter technisch abgeschlossen und ausgeliefert; historische Vertragsfreigaben erhalten. |
| Abgeschlossener Teilumfang | Bereits integrierte UI8-/historische Währungsquellen-/v1.5.31-Auslieferung nicht mehr als nächster Releaseauftrag führen; heutiger Softwarestand enthält sie. |
| Soll / Nicht-Soll | **Soll:** Explizite Zeit-/Tradeauswahl, Stichtag und nachvollziehbare Berechnungsgrenzen. **Nicht-Soll:** Keine stillen historischen Rekonstruktionen eines damals unbekannten Datenstands. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Datenversorgung; Prüfung; Entscheidung für Export/weitere Auswertungen. |
| Implementierung / Consumer | [performance/service/reader.py](../../backend/app/features/performance/service/reader.py) liest vollständigen begrenzten PostgreSQL-Snapshot in REPEATABLE READ READ ONLY mit Limits und Timeout. `application.py` erzeugt daraus getrennte SELL-/Abschlussberichte; historische Währungsevidence wird konsumiert. PerformanceWorkspace bewahrt getrennte Finanzdefinitionen bei gemeinsamer expliziter Filterauswahl; Quellenlinks und Rückkehr bleiben versions-/kontextgebunden. Kein historischer as-of-Enddatum-Replay. |
| Test / Commit | [tests/integration/backend/test_realized_gross_report_postgres.py](../../tests/integration/backend/test_realized_gross_report_postgres.py), [test_closed_trades_report_postgres.py](../../tests/integration/backend/test_closed_trades_report_postgres.py), [test_realized_gross_learning_independence_postgres.py](../../tests/integration/backend/test_realized_gross_learning_independence_postgres.py); beide nativen Report-E2E plus [PerformanceWorkspace.test.tsx](../../frontend/src/features/performance/pages/PerformanceWorkspace.test.tsx) / [performance-workspace-ui.spec.ts](../../tests/e2e/performance-workspace-ui.spec.ts). Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | ADR-S10-008/009, EUR-UI-Entscheidung vom 25.10.2026 und UI8-Vertrag erhalten. Reale Quellenabdeckung und vollständige M8-Fachabnahme getrennt. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Unbelegte historische Kaufwährungen und fehlende fachliche Abnahme repräsentativer Berichte → Benutzer kann Zeitraum und Vollabschlussquellen korrekt unterscheiden → FT-012 performance mit FT-009/010-Währungsowner → belegte wirtschaftliche Originalquellen und expliziter Auswertungsumfang → reale Referenzfälle samt Korrektur/Datum-ohne-Zeit/Quellenrückkehr abgenommen; unbekannte Werte bleiben sichtbar, Export/weiterer Umfang wird separat konkretisiert. |
| Umfangsentscheidung | Der enge erste Brutto-SELL-Schnitt erfüllt keinen vollständigen M8-Umfang. Statistik-/Kohorten-/Diagramm-/Exportanforderungen bleiben erhalten; weitere Kennzahlen behalten ihre eigenen offenen Fachverträge. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**UI-Nachtrag 27.10.2026 (UI8):** Die vorhandenen Verkaufs- und
Abschlussberichte verwenden einen gemeinsamen Performance-Einstieg, genau einen
Filterbereich und dieselbe ausdrücklich übernommene Zeitraum-/Zeitzonenauswahl.
Ihre Finanzdefinitionen, Quellenstände und Antworten bleiben getrennt; die
Abschlussstatistiken behalten ihre bestehende Bindung an den Abschlussbericht.
[Bedien-, URL-, Quellen- und Prüfnachweis](../implementation/UI_PERFORMANCE_CONSOLIDATION.md)
führt die neue Qualifikation einschließlich der beiden gezielt erweiterten
nativen Journeys mit unveränderten Testidentitäten. UI8 ist die Arbeitsbezeichnung
dieses Bedienumfangs, keine neue FT-/PB-Nummer oder Statusquelle. Übergabe als
geprüfter Draft-PR; Merge, Version, Veröffentlichung, PC-Installation und fachliche
Bedienabnahme bleiben eigenständige nachfolgende Schritte. UI6/Journal und
UI7/Ausführungskorrektur sind getrennte Umfänge.

**UI-Nachtrag 25.10.2026:** Auf ausdrücklichen Nutzerwunsch ist die
Berichtswährung in Verkaufs- und Abschlussübersicht fest EUR. Vorhandene
Nicht-EUR-Listenlinks werden ohne stillen Ersatzread erklärt; Buchungswährungen,
Quellen und Definitionen bleiben unverändert. [Umfang und neue
Qualifikation](../implementation/REPORT_EUR_UI_QUALIFICATION.md). Dies ist kein
Nachweis vollständiger realer Währungsabdeckung oder einer neuen Auslieferung.

</details>

</details>

### PB-020

[Modellinfrastruktur: Evidence bis Freigabe](#pb-020-governance) · [Gesonderte Runtime-Aktivierung und Rückkehr](#pb-020-activation) · [Stopmodell](#pb-020-stop-model) · [Zielmodell](#pb-020-target-model) · [Trade Assistant](#pb-020-assistant) · [Nachbeobachtungsmodell](#pb-020-observation-model) · [TOP_DOWN_CANDIDATE als konkrete Modellfamilie](#pb-020-candidate-family) · [MarketContext als fachliche Modellfamilie](#pb-020-market-context) · [Relative Strength als fachliche Modellfamilie](#pb-020-relative-strength)

<a id="pb-020-governance"></a>
<details>
<summary>PB-020 — Modellinfrastruktur: Evidence bis Freigabe</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M9: gemeinsame Governance der Modellfamilien. Bereich/Querschnitt: Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-013; FT-012 besitzt Evidence. Lieferziel: D. |
| Arbeitsstatus | Released (historischer FT-013-Vertragsumfang); Business Review (Fachabnahme der späteren konkreten Consumerreise); generische Governancekette und Kandidatenconsumer technisch abgeschlossen und ausgeliefert. Familienerweiterungen separat. |
| Abgeschlossener Teilumfang | Versionierte Governanceartefakte und konkrete gespeicherte Kandidatenreise; generische Infrastruktur nicht erneut planen. |
| Soll / Nicht-Soll | **Soll:** Explizite Hypothese, Proposal gegen konkrete genehmigte Basis, cutoffgebundene Validierung und Freigabe erzeugen eine neue immutable ModelVersion. **Nicht-Soll:** Freigabe ist weder Runtime-Aktivierung noch Handelsentscheidung; keine rückwirkende Evidence-Umschreibung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung; Entscheidung/Implementierung je weiterer Modellfamilie. |
| Implementierung / Consumer | [model/service/application.py](../../backend/app/features/model/service/application.py) prüft Evidence/Workspace, erzeugt Hypothese, DRAFT-Proposal aus APPROVED-Basis, retrospektive Validation mit Cutoff, neue immutable APPROVED-Version und Approval-Audit. Aktive Version wird dabei nicht geändert. LessonHypothesisPanel/HypothesisProposalPanel/ProposalValidationPanel/ProposalApprovalPanel bieten explizite Benutzeraktionen; konkrete Runtimeanwendung im CandidateService. |
| Test / Commit | [tests/unit/backend/features/model/test_ft013_service.py](../../tests/unit/backend/features/model/test_ft013_service.py); [tests/unit/backend/features/model/test_governance_source_scope.py](../../tests/unit/backend/features/model/test_governance_source_scope.py); [tests/e2e/candidate-governance-journey-postgres.spec.ts](../../tests/e2e/candidate-governance-journey-postgres.spec.ts) (exakte historische Lesson→Hypothese→Proposal→Validation→Approval, A bleibt bis Aktivierung aktiv); Model-Proposal-/Governance-Unit-/UI-Suiten; [CANDIDATE_GOVERNANCE_JOURNEY_QUALIFICATION.md](../../docs/implementation/CANDIDATE_GOVERNANCE_JOURNEY_QUALIFICATION.md). Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historische FT-013- und FT-019/020-Verträge bleiben gültig. Technisch valide Governance beweist keine wirtschaftliche Überlegenheit oder vollständige Fachabnahme aller Modellfamilien. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende fachliche Modellabnahme und weitere Consumerverträge → Benutzer kann Modelländerungen evidenzgebunden freigeben → FT-013 model, fachlicher Owner je Familie → exakte Evidence, angenommene Validationskriterien und Verbraucherdefinition → dokumentierte Fachabnahme der Kandidatenreise; pro weiterer Familie separat Input/Version/Anwendung/Rückkehr mit eigenen Tests belegt. |
| Umfangsentscheidung | Vorhandene Governance wiederverwenden; der alte PB-020-Status Not Started ist überholt. |

</details>

<a id="pb-020-activation"></a>
<details>
<summary>PB-020 — Gesonderte Runtime-Aktivierung und Rückkehr</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M9: reproduzierbare Anwendung freigegebener Modelle. Bereich/Querschnitt: Querschnitt: Modelle/Regelgovernance; technische Qualität/Betrieb. Bestehender Bezug: FT-013; vorhandener Candidate-Consumer FT-005/FT-019/FT-020. Lieferziel: D. |
| Arbeitsstatus | Business Review — fachlicher und produktiver Abnahmenachweis offen; separate Aktivierung und A→B→A-Rückkehr für Kandidaten technisch abgeschlossen und ausgeliefert; historische Freigaben erhalten. |
| Abgeschlossener Teilumfang | Die alte Aufgabe „genau eine Regel samt Rückkehr belegen“ ist für TOP_DOWN_CANDIDATE erfüllt; Approval allein aktiviert nicht. |
| Soll / Nicht-Soll | **Soll:** Explizite Aktivierung einer kompatiblen freigegebenen Version, konkrete Aktivierungsherkunft und kontrollierte Rückkehr zu früherer Version. **Nicht-Soll:** Keine Aktivierung durch Installation, Migration, Review oder Modellfreigabe. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung/Betriebsnachweis; weitere Familien gesondert. |
| Implementierung / Consumer | RuntimeActivationService.activate verlangt APPROVED-Version, erzeugt append-only Aktivierungsrecord und weist bereits aktive Version ab. resolve_by_key liefert stabile Definition/Version; CandidateService verwendet sie für neue unveränderliche Evaluationen. RuntimeActivationPanel zeigt gespeicherte aktuelle Version, explizite Bestätigung und erneutes Lesen bei unklarem Ausgang. Rückkehr ist neue Aktivierung einer früheren APPROVED-Version. |
| Test / Commit | [tests/unit/backend/features/model/test_runtime_activation_service.py](../../tests/unit/backend/features/model/test_runtime_activation_service.py); [tests/e2e/candidate-governance-journey-postgres.spec.ts](../../tests/e2e/candidate-governance-journey-postgres.spec.ts) belegt GOOD-Quellen und A/A/B/A→QUALIFIED/QUALIFIED/NOT_QUALIFIED/QUALIFIED, unveränderte historische Quellen/Evaluationen; [RuntimeActivationPanel.journey.test.tsx](../../frontend/src/features/model/components/RuntimeActivationPanel.journey.test.tsx); historische B07-Qualifikation an 18e3e1411b98d54812850ce006ce24c5ceab874d / Run 40182968277. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Technischer A-B-A-Nachweis ist abgeschlossen, keine produktive Aktivierung oder bessere Handelsregel daraus folgern. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende menschliche Abnahme der Aktivierungsbedienung und produktiver Nutzungsnachweis → Benutzer versteht freigegeben versus aktiv und kann bewusst zurückkehren → FT-013 model und FT-005 candidate → fachlich freigegebene konkrete Kandidatenversion, bestehender Diagnose-/Readbackweg → protokollierte Bedienabnahme von Approval-ohne-Aktivierung, separater Aktivierung und Rückkehr mit unveränderter Historie; kein neuer Betriebsauftrag aus alten Freigaben. |
| Umfangsentscheidung | Die alte V1- und Golden-Path-Aussage ohne Runtime-Aktivierung ist historisch. Vorhandener Service schließt die Infrastruktur-Lücke, nicht jede Modellfamilien-/Betriebsabnahme. |

</details>

<a id="pb-020-stop-model"></a>
<details>
<summary>PB-020 — Stopmodell</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M9: Stopmodell. Bereich/Querschnitt: Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-013 Governance; FT-007/FT-010 fachliche Consumer. Lieferziel: D. |
| Arbeitsstatus | Analysis — benachbarte Plan-/Management-/Hilfsfunktionen vorhanden; eigenständige Modellfamilie offen. |
| Abgeschlossener Teilumfang | Benachbarte Plan-/Management-/Workspacefunktionen bleiben anerkannt, generische Governance vorhanden. |
| Soll / Nicht-Soll | **Soll:** Eine konkrete fachliche Stopmodellfamilie hat definierte Inputs, Versionen und Consumer. **Nicht-Soll:** Keine erfundenen Handels-/Scoring-/Risikoschwellen; generische Modellinfrastruktur belegt nicht diese Familie. |
| Befundklasse / Lückenart | Eigenständige ursprüngliche Funktion im geprüften Pfad nachweislich fehlend; vorhandene Bausteine unten erhalten. **Art der Restarbeit:** Fachliche Entscheidung; Implementierung/Prüfung des spezifischen Consumers. |
| Implementierung / Consumer | Manuelle Stop-/Zielpläne, Managementevents und Regelprüfung sind vorhanden. Die tatsächlichen Modell- und Runtimeconsumer sind EOD_TREND_MOMENTUM, MARKET_CONTEXT/RELATIVE_STRENGTH und TOP_DOWN_CANDIDATE; die gelesenen aktiven Modell-/Plan-/PostTradeverträge liefern keinen eigenständigen vollständigen Stopmodell-Versions-/Anwendungs-/Aktivierungsvertrag. Kein Abwesenheitsschluss allein aus Suchtreffern. [docs/foundation/MODEL_BOOK.md](../../docs/foundation/MODEL_BOOK.md) grenzt FT-007 ausdrücklich von automatischen Handels-/Scoring-/Positionsgrößenmodellen ab; Entry/Stop/Targets sind manuelle Planparameter. |
| Test / Commit | Keine familienbezogene vollständige Runtime-/Rückkehr-/Abnahmeprüfung für Stopmodell nachgewiesen; Candidate-Journey ist kein Ersatz. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Fachlicher Familienumfang und Eingänge nicht hinreichend entschieden/nachgewiesen; keine Modellparameter oder Regeln erfinden. |
| Software-Auslieferung | Keine Auslieferung dieser vollständigen Modellfamilie belegt. Plan-/Management-/Governance-Nachbarfunktionen sind in v1.5.52 enthalten. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlender eigenständiger Stopmodell-Vertrag → Benutzer erhält erklärbare versionierte Unterstützung mit genauen Inputs und unveränderten alten Ergebnissen → FT-007 trade_plan / FT-010 trade_position und position_monitoring → dokumentierte Modellsemantik, erforderliche Quellen und Consumerentscheidung → angenommener Vertrag mit Referenz-/Negativfällen; anschließend Versionierung, tatsächliche Anwendung und erforderliche Aktivierungs-/Rückkehrstrecke derselben Familie nachgewiesen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-020-target-model"></a>
<details>
<summary>PB-020 — Zielmodell</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M9: Zielmodell. Bereich/Querschnitt: Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-013 Governance; FT-007/FT-010 fachliche Consumer. Lieferziel: D. |
| Arbeitsstatus | Analysis — benachbarte Plan-/Management-/Hilfsfunktionen vorhanden; eigenständige Modellfamilie offen. |
| Abgeschlossener Teilumfang | Benachbarte Plan-/Management-/Workspacefunktionen bleiben anerkannt, generische Governance vorhanden. |
| Soll / Nicht-Soll | **Soll:** Eine konkrete Zielmodellfamilie ist fachlich definiert und reproduzierbar anwendbar. **Nicht-Soll:** Keine erfundenen Handels-/Scoring-/Risikoschwellen; generische Modellinfrastruktur belegt nicht diese Familie. |
| Befundklasse / Lückenart | Eigenständige ursprüngliche Funktion im geprüften Pfad nachweislich fehlend; vorhandene Bausteine unten erhalten. **Art der Restarbeit:** Fachliche Entscheidung; Implementierung/Prüfung des spezifischen Consumers. |
| Implementierung / Consumer | Manuelle Stop-/Zielpläne, Managementevents und Regelprüfung sind vorhanden. Die tatsächlichen Modell- und Runtimeconsumer sind EOD_TREND_MOMENTUM, MARKET_CONTEXT/RELATIVE_STRENGTH und TOP_DOWN_CANDIDATE; die gelesenen aktiven Modell-/Plan-/PostTradeverträge liefern keinen eigenständigen vollständigen Zielmodell-Versions-/Anwendungs-/Aktivierungsvertrag. Kein Abwesenheitsschluss allein aus Suchtreffern. [docs/foundation/MODEL_BOOK.md](../../docs/foundation/MODEL_BOOK.md) grenzt FT-007 ausdrücklich von automatischen Handels-/Scoring-/Positionsgrößenmodellen ab; Entry/Stop/Targets sind manuelle Planparameter. |
| Test / Commit | Keine familienbezogene vollständige Runtime-/Rückkehr-/Abnahmeprüfung für Zielmodell nachgewiesen; Candidate-Journey ist kein Ersatz. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Fachlicher Familienumfang und Eingänge nicht hinreichend entschieden/nachgewiesen; keine Modellparameter oder Regeln erfinden. |
| Software-Auslieferung | Keine Auslieferung dieser vollständigen Modellfamilie belegt. Plan-/Management-/Governance-Nachbarfunktionen sind in v1.5.52 enthalten. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlender eigenständiger Zielmodell-Vertrag → Benutzer erhält erklärbare versionierte Unterstützung mit genauen Inputs und unveränderten alten Ergebnissen → FT-007 trade_plan / FT-010 trade_position und position_monitoring → dokumentierte Modellsemantik, erforderliche Quellen und Consumerentscheidung → angenommener Vertrag mit Referenz-/Negativfällen; anschließend Versionierung, tatsächliche Anwendung und erforderliche Aktivierungs-/Rückkehrstrecke derselben Familie nachgewiesen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-020-assistant"></a>
<details>
<summary>PB-020 — Trade Assistant</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M9: Trade Assistant. Bereich/Querschnitt: Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-013 laut ursprünglichem Modellplan; konkrete fachliche Consumer-/Ownershipentscheidung offen. Lieferziel: D. |
| Arbeitsstatus | Analysis — benachbarte Plan-/Management-/Hilfsfunktionen vorhanden; eigenständige Modellfamilie offen. |
| Abgeschlossener Teilumfang | Benachbarte Plan-/Management-/Workspacefunktionen bleiben anerkannt, generische Governance vorhanden. |
| Soll / Nicht-Soll | **Soll:** Eine begrenzte, nachvollziehbare Entscheidungsunterstützung mit explizitem Versionsbezug. **Nicht-Soll:** Keine erfundenen Handels-/Scoring-/Risikoschwellen; generische Modellinfrastruktur belegt nicht diese Familie. |
| Befundklasse / Lückenart | Eigenständige ursprüngliche Funktion im geprüften Pfad nachweislich fehlend; vorhandene Bausteine unten erhalten. **Art der Restarbeit:** Fachliche Entscheidung; Implementierung/Prüfung des spezifischen Consumers. |
| Implementierung / Consumer | Manuelle Stop-/Zielpläne, Managementevents und Regelprüfung sind vorhanden. Die tatsächlichen Modell- und Runtimeconsumer sind EOD_TREND_MOMENTUM, MARKET_CONTEXT/RELATIVE_STRENGTH und TOP_DOWN_CANDIDATE; die gelesenen aktiven Modell-/Plan-/PostTradeverträge liefern keinen eigenständigen vollständigen Trade Assistant-Versions-/Anwendungs-/Aktivierungsvertrag. Kein Abwesenheitsschluss allein aus Suchtreffern. [docs/foundation/MODEL_BOOK.md](../../docs/foundation/MODEL_BOOK.md) grenzt FT-007 ausdrücklich von automatischen Handels-/Scoring-/Positionsgrößenmodellen ab; Entry/Stop/Targets sind manuelle Planparameter. |
| Test / Commit | Keine familienbezogene vollständige Runtime-/Rückkehr-/Abnahmeprüfung für Trade Assistant nachgewiesen; Candidate-Journey ist kein Ersatz. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Fachlicher Familienumfang und Eingänge nicht hinreichend entschieden/nachgewiesen; keine Modellparameter oder Regeln erfinden. |
| Software-Auslieferung | Keine Auslieferung dieser vollständigen Modellfamilie belegt. Plan-/Management-/Governance-Nachbarfunktionen sind in v1.5.52 enthalten. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlender eigenständiger Trade Assistant-Vertrag → Benutzer erhält erklärbare versionierte Unterstützung mit genauen Inputs und unveränderten alten Ergebnissen → bestehende FT-013-Governance und vom Product Owner zu präzisierender fachlicher Consumer → dokumentierte Modellsemantik, erforderliche Quellen und Consumerentscheidung → angenommener Vertrag mit Referenz-/Negativfällen; anschließend Versionierung, tatsächliche Anwendung und erforderliche Aktivierungs-/Rückkehrstrecke derselben Familie nachgewiesen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-020-observation-model"></a>
<details>
<summary>PB-020 — Nachbeobachtungsmodell</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M9: Nachbeobachtungsmodell. Bereich/Querschnitt: Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-011 fachlicher Consumer; FT-013 Governance. Lieferziel: D. |
| Arbeitsstatus | Analysis — fest definierte FT-011-V1-Logik abgeschlossen; eigenständig governte Nachbeobachtungsfamilie offen. |
| Abgeschlossener Teilumfang | Feste deterministische 20-EOD-Nachbeobachtung und Consumer vorhanden. |
| Soll / Nicht-Soll | **Soll:** Definierte Nachbeobachtungslogik mit konkretem historischen Modellbezug. **Nicht-Soll:** Keine erfundenen Handels-/Scoring-/Risikoschwellen; generische Modellinfrastruktur belegt nicht diese Familie. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Fachliche Entscheidung; Implementierung spezifischer Modellprovenienz/Governance nach Entscheidung. |
| Implementierung / Consumer | [post_trade/domain/models.py](../../backend/app/features/post_trade/domain/models.py) erzwingt FT011_V1_OBSERVATION_COUNT=20; [observation_metrics.py](../../backend/app/features/post_trade/domain/observation_metrics.py) berechnet deterministische EOD-Evidence, [observation_service.py](../../backend/app/features/post_trade/application/observation_service.py) und PostTradeReviewPage konsumieren sie. Die Berechnungslogik ist tatsächlich vorhanden. Keine eigenständige FT-013-ModelVersion-/Aktivierungsverbindung für die Nachbeobachtungsfamilie im gelesenen Runtimepfad. |
| Test / Commit | FT-011-Domain-, PostgreSQL-Lifecycle- und Journal-E2E-Nachweise belegen V1. Kein eigener familienbezogener Aktivierungs-/Versionswechseltest belegt. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Ob der bestehende feste V1-Vertrag die ursprüngliche Versionierungszusage ausreichend erfüllt oder eine separat governte Familie nötig ist, muss dokumentiert entschieden werden. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlender klarer historischer Modellversionsvertrag jenseits fester V1-Logik → Benutzer reproduziert Beobachtungen mit damals gültiger Methode → FT-011 post_trade, FT-013 model → akzeptierter Umfang von Versionierung und Wechsel sowie Datenvertrag → dokumentierter reproduzierbarer Versionsbezug mit Referenzfall; falls Governance gefordert, separater Wechsel-/Rückkehrnachweis ohne alte Evidence umzuschreiben. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-020-candidate-family"></a>
<details>
<summary>PB-020 — TOP_DOWN_CANDIDATE als konkrete Modellfamilie</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M2/M9: spätere Präzisierung, FT-019/FT-020. Bereich/Querschnitt: 3; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-005, FT-013, FT-019, FT-020. Lieferziel: D. |
| Arbeitsstatus | Business Review — fachlicher Abnahmenachweis offen; TOP_DOWN_CANDIDATE/1.0 und /2.0 sowie GOOD-A→B→A technisch abgeschlossen und ausgeliefert; historische LIMITED-Qualifikation erhalten. |
| Abgeschlossener Teilumfang | Konkrete Kandidatenmodellstrecke inklusive exakter Quellen, beider V2-Policies, A→B→A und unveränderter früherer Ergebnisse. Die widersprüchliche alte „B07 bleibt offen“-Passage ist historisch überholt. |
| Soll / Nicht-Soll | **Soll:** Die bestehende konkrete Kandidatenregel über Hypothese, Proposal, Validation, Approval, separate Aktivierung und Anwendung nachvollziehen. **Nicht-Soll:** Keine neue Candidate-Strecke oder automatische Auswahl/Aktivierung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung; Daten/Evaluationsbedarf bei fachlicher Modellverbesserung. |
| Implementierung / Consumer | [candidate/domain/runtime_definition.py](../../backend/app/features/candidate/domain/runtime_definition.py) akzeptiert exakte bekannte V1-/V2-Schemas und Policies, [candidate/domain/qualification.py](../../backend/app/features/candidate/domain/qualification.py) wendet sie an. CandidateService löst aktive Governanceversion auf und speichert Ergebnis/Kriterien plus drei konkrete Analysequellen. TopDownEvaluationOrchestrator liest echte FT-006-Analysen einschließlich nativer Markt-/Sektorreferenzen. Ganze Hypothese→Approval→separate Aktivierung→Anwendung→Rückkehr im gerouteten UI. |
| Test / Commit | [tests/unit/backend/features/candidate/test_candidate_runtime_execution.py](../../tests/unit/backend/features/candidate/test_candidate_runtime_execution.py); [tests/unit/backend/features/candidate/test_runtime_definition.py](../../tests/unit/backend/features/candidate/test_runtime_definition.py); [tests/unit/backend/features/candidate/test_orchestration.py](../../tests/unit/backend/features/candidate/test_orchestration.py); [tests/e2e/candidate-governance-journey-postgres.spec.ts](../../tests/e2e/candidate-governance-journey-postgres.spec.ts); [tests/e2e/support/candidate-governance-setup.ts](../../tests/e2e/support/candidate-governance-setup.ts); Candidate-Unit-/Runtime-Definitionstests; historical GOOD-B07 an 18e3e141 / Run 40182968277, heutiger Ownerjob erneut auf Main. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | GOOD-Referenznachweis B07 ist technisch erledigt. Historische LIMITED-Qualifikation behält ihren Geltungsumfang; kein Backtest- oder wirtschaftlicher Überlegenheitsbeweis. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Fehlende menschliche Fach-/Bedienabnahme und wirtschaftliche Validierung der konkreten Änderung → Benutzer versteht Wirkungsänderung bei gleicher Evidence → FT-005 candidate und FT-013 model → akzeptierte fachliche Policy und ausreichend qualifizierte unveränderte Quellen → protokollierte Fachabnahme des bereits implementierten A-B-A-Wegs; wirtschaftliche Modellverbesserung nur nach gesondertem Daten-/Validationsauftrag. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-020-market-context"></a>
<details>
<summary>PB-020 — MarketContext als fachliche Modellfamilie</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M2/M9: spätere Top-down-Präzisierung. Bereich/Querschnitt: 3; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-006 / FT-005; FT-013 Governance. Lieferziel: D. |
| Arbeitsstatus | Released — fachliche MARKET_CONTEXT/1.0.0-Berechnung und Candidate-Verwendung vorhanden; Analysis eigenständiger Governance. |
| Abgeschlossener Teilumfang | MARKET_CONTEXT-Berechnung mit fester Modell-ID/Version und echtem Consumer. |
| Soll / Nicht-Soll | **Soll:** Fachliche Berechnung, historische Version und tatsächlicher Runtime-Consumer bleiben genau referenzierbar. **Nicht-Soll:** Governance der Kandidatenregel beweist nicht automatisch eine eigenständig governte Aktivierung dieser Familie. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Fachliche Entscheidung; Implementierung/Prüfung nur für zusätzliche Governance. |
| Implementierung / Consumer | [analysis/domain/top_down.py](../../backend/app/features/analysis/domain/top_down.py) definiert MARKET_CONTEXT/1.0.0: Long-/Medium-Trend bestimmen Struktur, Short-Trend kann auf CAUTIOUS abwerten; INSUFFICIENT/NOT_EVALUABLE bleiben explizit. [candidate/service/orchestration.py](../../backend/app/features/candidate/service/orchestration.py) ruft calculate_market_context aus konkreter persistierter Marktanalyse auf. Das ist tatsächliche versionierte fachliche Berechnung; kein eigener FT-013-Runtime-Activation-Consumer. |
| Test / Commit | [tests/unit/backend/features/candidate/test_top_down_domain.py](../../tests/unit/backend/features/candidate/test_top_down_domain.py); [tests/unit/backend/features/candidate/test_orchestration.py](../../tests/unit/backend/features/candidate/test_orchestration.py); [tests/integration/backend/test_top_down_fixture_e2e.py](../../tests/integration/backend/test_top_down_fixture_e2e.py); Top-down-Domain-/Candidate-Orchestrationtests sowie GOOD-Candidate-E2E prüfen tatsächliche Verwendung; kein eigenständiger MARKET_CONTEXT-Aktivierungsnachweis. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Dokumentierte V1-Berechnung nicht mit Kandidatenpolicy verwechseln. Eigener Governance-/Parametrisierungsumfang muss fachlich entschieden sein. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Unentschiedene unabhängige Änderbarkeit/Runtimegovernance → Benutzer kann Herkunft der Marktklassifikation und Änderungen nachvollziehen → FT-006 analysis / FT-005 candidate, Governance FT-013 → Entscheidung, ob feste versionierte Methode genügt oder separat freigebare Familie erforderlich ist → angenommener Provenienz-/Wechselvertrag samt Reproduktionsfall; nur bestätigten zusätzlichen Governanceumfang implementieren. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="pb-020-relative-strength"></a>
<details>
<summary>PB-020 — Relative Strength als fachliche Modellfamilie</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M2/M9: spätere Top-down-Präzisierung. Bereich/Querschnitt: 3; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-006 / FT-005; FT-013 Governance. Lieferziel: D. |
| Arbeitsstatus | Released — RELATIVE_STRENGTH/1.0.0-Berechnung und Candidate-Verwendung vorhanden; Analysis eigenständiger Governance. |
| Abgeschlossener Teilumfang | Deterministische Berechnung, explizite ID/Version und tatsächlicher Candidate-Consumer. |
| Soll / Nicht-Soll | **Soll:** Fachliche Berechnung, historische Version und tatsächlicher Runtime-Consumer bleiben genau referenzierbar. **Nicht-Soll:** Governance der Kandidatenregel beweist nicht automatisch eine eigenständig governte Aktivierung dieser Familie. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Fachliche Entscheidung; Implementierung/Prüfung nur für zusätzliche Governance. |
| Implementierung / Consumer | [analysis/domain/top_down.py](../../backend/app/features/analysis/domain/top_down.py) definiert RELATIVE_STRENGTH/1.0.0 als Renditedifferenz über 60 Intervalle mit ±2-Prozentpunkten Neutralzone und definierter Decimalrundung; mindestens 61 abgestimmte Beobachtungen, sonst INSUFFICIENT. [candidate/service/orchestration.py](../../backend/app/features/candidate/service/orchestration.py) richtet Datenreihen aufeinander aus und konsumiert Ergebnis. Kein eigenständiger FT-013-Runtime-Activation-Consumer. |
| Test / Commit | [tests/unit/backend/features/candidate/test_top_down_domain.py](../../tests/unit/backend/features/candidate/test_top_down_domain.py); [tests/unit/backend/features/candidate/test_orchestration.py](../../tests/unit/backend/features/candidate/test_orchestration.py); [tests/integration/backend/test_top_down_fixture_e2e.py](../../tests/integration/backend/test_top_down_fixture_e2e.py); Top-down-Domain-/Orchestrationtests und GOOD-Candidate-E2E; kein eigenständiger Relative-Strength-Aktivierungs-/Rückkehrbeleg. Quellen und Assertionen am geprüften Main gelesen. Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Bestehende V1-Parameter sind dokumentierte Implementierung, keine neu zu erfindenden Schwellen. Separater Governanceumfang offen. |
| Software-Auslieferung | Im geprüften Main c7db441de36297a98d47cdf28c64b4e5d9994692 und veröffentlichten Tag v1.5.52 enthalten. Der historische Draft-/Bereitstellungsstand ist überholt; Veröffentlichung belegt keine vollständige fachliche Abnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt die Installation des Gesamtstands v1.5.51 am 19.11.2026; keine gesonderte beobachtete Nutzung oder Fachabnahme dieser Fähigkeit in den geprüften Quellen. Historische enger begrenzte Nutzungsbelege bleiben erhalten. |
| Restarbeit / nächste Abhängigkeit | Unentschiedener unabhängiger Änderungs-/Versionsconsumervertrag → Benutzer kann historische relative Stärke korrekt reproduzieren → FT-006 analysis / FT-005 candidate, Governance FT-013 → Entscheidung zum hinreichenden festen Versionsumfang oder eigenständiger Freigabe/Aktivierung → akzeptierter Provenienz-/Reproduktionsvertrag mit Datenlückenfällen; bei Erweiterung eigene Aktivierungs-/Rückkehrprüfung. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

### Bestehende unnummerierte Fähigkeiten und Querschnittsarbeit

[Datenprovider und benutzerverwaltete Konfiguration](#provider-configuration) · [Marktdatenbereitschaft, Qualität und Herkunft](#market-data-quality) · [Datenaktualisierung und Schedulerzustände](#market-data-refresh) · [Kursprotokoll und versionierte Produktbelege](#market-data-evidence) · [IV-Datenbereitschaft und hypothetisches Modelllabor](#iv-risk-lab) · [Regelüberwachung und fachliche Alerts](#monitoring-rules) · [Benachrichtigungen und Zustellzustände](#notification-delivery) · [Erinnerungen](#reminders) · [Modellüberwachung](#model-monitoring) · [Täglicher Operational Workspace](#operational-workspace) · [Performanceoptimierung](#operations-optimization) · [Stabilität und sichere Betriebsgrenzen](#operations-stability) · [Regressionstests](#operations-regression) · [Releasevorbereitung und Softwarestand](#operations-release) · [Betriebsnachweis der identifizierten Zielinstallation](#operations-installation)

<a id="provider-configuration"></a>
<details>
<summary>unnummeriert — Datenprovider und benutzerverwaltete Konfiguration</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M1: Datenprovider. Bereich/Querschnitt: 1, 2. Bestehender Bezug: separates Providerfeature; TC-001 nur technische Dateninfrastruktur. Lieferziel: A. |
| Arbeitsstatus | Released — technische Mapping-/Berechtigungsgrenzen; Analysis — vollständiges benutzerverwaltetes Providerfeature |
| Abgeschlossener Teilumfang | Vorhandene Mapping-/Validierungs-/Status- und Allowed-Provider-Anbindung nicht erneut implementieren. |
| Soll / Nicht-Soll | **Soll:** Provider-/Quellenidentität, Rechte und bewusste Einrichtung haben eindeutige Ownership. **Nicht-Soll:** TC-001 wird nicht zum erfundenen fachlichen Stammdatenowner; keine neue Zustimmung oder kostenpflichtiger Abruf. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Fachliche Entscheidung und Prüfung; danach ggf. Implementierung des abgegrenzten Restes. |
| Implementierung / Consumer | Vorhanden: Provider-Mapping-Administration mit Anlegen/Prüfen/Aktivieren, Providerstatus ohne Secrets und zentrale Providereligibilität. Konfiguration/Consent in core/config, CLI und Provideradaptern; kein generisches eigenständiges Provider-Verwaltungsfeature aus dem Routing ableiten. Quellen: [backend/app/features/market_data/api/router.py](../../backend/app/features/market_data/api/router.py); [service/administration.py](../../backend/app/features/market_data/service/administration.py); [service/provider_eligibility.py](../../backend/app/features/market_data/service/provider_eligibility.py); [backend/app/core/config/settings.py](../../backend/app/core/config/settings.py). |
| Test / Commit | [tests/unit/backend/features/market_data/test_mapping_administration.py](../../tests/unit/backend/features/market_data/test_mapping_administration.py); [tests/unit/backend/features/market_data/test_provider_capabilities.py](../../tests/unit/backend/features/market_data/test_provider_capabilities.py); [tests/unit/backend/test_settings.py](../../tests/unit/backend/test_settings.py) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Bestehende quellspezifische Zustimmungen/Entscheidungen behalten ihren Umfang. Vollständiger M1-Vertrag für benutzerverwaltete Providerkonfiguration nicht belegt. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | Installation des damaligen v1.5.51-Codes durch PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt; Nutzung und fachliche Abnahme genau dieses Teilpfads nicht separat nachgewiesen. |
| Restarbeit / nächste Abhängigkeit | Unbestimmter Restumfang einer benutzerverwalteten Providerverwaltung → Benutzer kann unterstützte Quellen und zulässige Konfiguration bewusst einrichten → bestehende Administration/Market-Data-Providergrenze → Zuständigkeit und unterstützte Einstellungen/Rechte entscheiden → dokumentierter Vertrag mit eindeutigem Owner; jeder vereinbarte Einrichtungs-/Fehler-/Deaktivierungsweg ist durch UI/API/Tests oder klaren Folgeauftrag abgedeckt. |
| Umfangsentscheidung | Original M1 bleibt offen, soweit nicht belegt. Vorhandener Katalog sieht ein separates später zu spezifizierendes Providerfeature vor; keine neue FT-Nummer. |

</details>

<a id="market-data-quality"></a>
<details>
<summary>unnummeriert — Marktdatenbereitschaft, Qualität und Herkunft</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M1: Datenprovider; M2: Datenbasis; spätere TC-001-Fähigkeit. Bereich/Querschnitt: 2. Bestehender Bezug: TC-001; fachliche Consumer bleiben Eigentümer ihrer Ergebnisse. Lieferziel: A. |
| Arbeitsstatus | Observed — erste P01-V2-Eingänge, Product-/Mappingqualifikation, Wiederanlauf sowie Mehrstunden-/Ursachenreads bleiben abgeschlossen. Implemented/Integrated — Dateievidenz über #385 auf b55579fb… integriert und auf eigenem PR-Head qualifiziert. Blocked — [natürliches Main-Backendgate](#p01-main-ci-blocker-20261203) wegen zweier überholter Havana-Fixtures fehlgeschlagen; Dateievidenz-Contract-/History-/PostgreSQL-Fälle dort bestanden. Der minimale Fixture-/Versionsfolgeschnitt v1.5.60 ist vorbereitet, braucht aber eigene neue PR-/Main-/Tagbelege. PC bleibt belegt auf v1.5.58. Regelmäßige Versorgung und neue PC-Dateievidenz bleiben offen; keine behauptete Lieferreparatur. |
| Abgeschlossener Teilumfang | Technische Qualitäts-/Zeittrennung, V2-Verarbeitung und Datenproblemepisoden sind ausgeliefert. Zusätzlich ist der falsche Produktende-/Zahlungstagvergleich beim Product-Owner in v1.5.52 korrigiert, qualifiziert und veröffentlicht; diese technische Ursache ist keine offene Implementierungsaufgabe mehr. Die zusätzliche [Collector-Ergänzung](../reviews/DEPOT_SOURCE_COVERAGE_COLLECTOR_2026-11-24.md) erschließt aktuelle gespeicherte Coverage und bislang nicht exportierte Auswahl-/Produkt-/Bewertungsfakten; dies ist noch keine neue Positionsabnahme. |
| Soll / Nicht-Soll | **Soll:** Fehlende, veraltete, indikative und nicht anwendbare Daten sowie Kurs-, Abruf- und Erfassungszeiten unterscheiden. **Nicht-Soll:** Erfolgreicher Abruf ersetzt keine aktuelle verwertbare Quote; unbekannt ist nicht Null oder geringes Risiko. |
| Befundklasse / Lückenart | Vorhandene Funktion mit offener realer Datenversorgung und Betriebswirkungsprüfung. **Art der Restarbeit:** Quellen-/Einheiten-/Identitätsqualifikation, persönliche Entscheidungen und Nachweis am privaten Bestand; Datumsfix technisch abgeschlossen. |
| Implementierung / Consumer | Backend unterscheidet gespeicherte Originalquote, Empfangszeit, Retention/Refreshfehler, Identitätswechsel und Kursverwendbarkeit. refresh_quality.quote_evidence bewertet tatsächliche Quote separat von Jobstatus. V2 qualifiziert eigene Original-BID-, Emittenten- und verzögerte Quellenmodi; eingehende Zeitpunkte bleiben verschieden. Quellen: [market_data/service/refresh_quality.py](../../backend/app/features/market_data/service/refresh_quality.py), [risk_read.py](../../backend/app/features/market_data/service/risk_read.py); [position_monitoring/domain/indicative_entry.py](../../backend/app/features/position_monitoring/domain/indicative_entry.py) und [service/indicative_entry_inputs.py](../../backend/app/features/position_monitoring/service/indicative_entry_inputs.py). Seit v1.5.52 trennt [current-product-document-v2](../../backend/app/providers/product_review_documents.py) Produktende und Zahlungstag samt Rollen und Qualifiern. [review_evidence](../../backend/app/features/product/service/review_evidence.py) vergleicht das Termsdatum mit einem exakt belegten Originalfeld; echte Widersprüche bleiben Sperren. [ProductReviewReadiness](../../backend/app/features/product/service/review_acquisition.py) führt den lokalen Originalupgrade vor dem Netzwerk-Backoff aus; passive GETs lösen ihn nicht aus. [ReviewCalendar](../../backend/app/features/market_data/service/review_calendars.py) und die [Import-CLI](../../backend/app/tools/import_review_calendar_original.py) erlauben die exakt qualifizierten XSTU-Originale 2026 und 2027 mit lesender Vorschau, lokaler Herkunft und DAY_ONLY-Grenze. Der neue 2027-Originalimport ist getrennt von tatsächlicher Produkt-/Listingbindung und PC-Abnahme. |
| Test / Commit | [tests/unit/backend/features/market_data/test_refresh_quality_diagnostics.py](../../tests/unit/backend/features/market_data/test_refresh_quality_diagnostics.py); [tests/unit/backend/features/market_data/test_saved_quote_evidence.py](../../tests/unit/backend/features/market_data/test_saved_quote_evidence.py); [tests/integration/backend/database/test_indicative_entry_v2_postgres.py](../../tests/integration/backend/database/test_indicative_entry_v2_postgres.py) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. Zusätzliche v1.5.52-Nachweise: [Parserfälle](../../tests/unit/backend/providers/test_product_review_documents.py), [Originalupgrade](../../tests/unit/backend/features/product/test_product_document_reparse.py), [sequenzielle und konkurrierende PostgreSQL-Upgrades](../../tests/integration/backend/database/test_product_document_reparse_postgres.py), [Kalender-/Importfälle](../../tests/unit/backend/features/market_data/test_review_calendars.py); tatsächlich in der neuen [Main-CI](#nachweisregister) ausgeführt. |
| Fachliche Abnahme | Quellenmoduspacing Variante 2 war ausdrücklich entschieden; V2 ist eine ausdrücklich beauftragte indikative Alternative. Das ist keine B58- oder vollständige Depotqualifikation. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367), Nutzerbeleg 19.11.2026: v1.5.51/254f0bbd… installiert, vier Dienste healthy, Readiness 200/ready, Schema 20261118_0060. Audit 18:13:12 MEZ: V2-Zyklus 18:06:42–18:07:17 MEZ, 35,307 s, running=true, last_error=null; Review und Deadline je 6 bewertet/6 Datenprobleme/0 technische Positionsfehler. Kein eigener PC-Zugriff dieser Prüfung. Historische Ursache-/Liefernachweise aus [#368](https://github.com/burckhju/trading-workspace/pull/368) bleiben erhalten. Neuer [PC-Readback vom 22.11.2026](../reviews/DEPOT_DATA_READBACK_2026-11-22.md): v1.5.52/c7db441…, Schema0060, vier offene Positionen, regulärer V2-Zyklus mit 4/4 Einstands- und 4/4 Fristdatenproblemen bei jeweils null technischen Positionsfehlern. Getrennte Produktende-/Zahlungsrollen beobachtet; exakter Parserhead/Originalupgrade und konkreter Kalenderimport dadurch nicht vollständig nachgewiesen. Frühere Sechser-/Viererbefunde werden nicht über Kennungen hinweg gleichgesetzt. Späterer [P02-Read vom 24.11.2026](../reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md): tatsächliches v1.5.54/9a5e59d…, Schema0060 und vier gesunde Dienste; historischer Timeout konkret, jüngeres `BELOW_ENTRY` mit Bid um 18:21:41 Uhr MEZ. Kein neuer Gesamtzyklus-/Inventar-/Fristnachweis. |
| Restarbeit / nächste Abhängigkeit | Die P01-Original-/Product-/Mapping-, Einzelbewertungs- und Wiederanlaufbelege bleiben abgeschlossen. Die Dateievidenzergänzung ist über #385 integriert; das spätere Main-Liefergate scheitert an [zwei belegbar überholten Havana-Testdaten](#p01-main-ci-blocker-20261203). **Einzige nächste Ausführung:** [den minimalen historischen Fixture-/Versionsfolgeschnitt v1.5.60 mit eigenen neuen PR-/Mainprüfungen qualifizieren und veröffentlichen](#naechster-schnitt). Kein unveränderter Retry, kein alter tzdata-Pin, keine Änderung der Produktionslogik und kein neuer PC-Export. Erst nach tatsächlicher Veröffentlichung wird der zurückgelesene Tagcommit für das bestehende PC-Update übergeben. Bisherige erfolgreiche Prüfungen gelten nicht für den neuen Head; PC bleibt v1.5.58 und regelmäßige Versorgung unabgenommen.  Bestehende Owner, Quellenrechte, Limits, gemeinsame Scans und fachliche Schutzregeln erhalten. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |
</details>



<a id="market-data-refresh"></a>
<details>
<summary>unnummeriert — Datenaktualisierung und Schedulerzustände</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M10: Datenaktualisierung. Bereich/Querschnitt: 2, 6; Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: TC-001; bestehender Scheduler, keine neue FT-Nummer. Lieferziel: A. |
| Arbeitsstatus | Observed — erste P01-V2-Eingänge, Product-/Mappingqualifikation, Wiederanlauf sowie Mehrstunden-/Ursachenreads bleiben abgeschlossen. Implemented/Integrated — Dateievidenz über #385 auf b55579fb… integriert und auf eigenem PR-Head qualifiziert. Blocked — [natürliches Main-Backendgate](#p01-main-ci-blocker-20261203) wegen zweier überholter Havana-Fixtures fehlgeschlagen; Dateievidenz-Contract-/History-/PostgreSQL-Fälle dort bestanden. Der minimale Fixture-/Versionsfolgeschnitt v1.5.60 ist vorbereitet, braucht aber eigene neue PR-/Main-/Tagbelege. PC bleibt belegt auf v1.5.58. Regelmäßige Versorgung und neue PC-Dateievidenz bleiben offen; keine behauptete Lieferreparatur. |
| Abgeschlossener Teilumfang | Pacing-/Lane-/Discovery-Korrekturen integriert und in v1.5.51 ausgeliefert; technische Umsetzung/Integration abgeschlossen. |
| Soll / Nicht-Soll | **Soll:** Abrufzustände und Datenbereitschaft nachvollziehbar zeigen; vorhandene Providergrenzen erhalten. **Nicht-Soll:** Kein Diagnoselauf mit unbeabsichtigtem Schreiben/Versand; neue Planung ist keine Providerzustimmung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Betriebsprüfung und Datenversorgung. |
| Implementierung / Consumer | Fünf bestehende Lanes, Same-Cycle-Discovery-Retry, Public-Website-Pacing, Quote-Lane-Guard und passive /refresh/status-Diagnose sind im Main enthalten. refresh_runner bindet Lauf in lifespan ein. Quellen: [market_data/service/refresh.py](../../backend/app/features/market_data/service/refresh.py), [refresh_runner.py](../../backend/app/features/market_data/service/refresh_runner.py), [refresh_catalog.py](../../backend/app/features/market_data/service/refresh_catalog.py); [market_data/api/router.py](../../backend/app/features/market_data/api/router.py); [app/main.py](../../backend/app/main.py). Snapshot-Pacing-[#271](https://github.com/burckhju/trading-workspace/pull/271) und Guard-[#295](https://github.com/burckhju/trading-workspace/pull/295) dürfen nicht erneut als Integrationsauftrag stehen. Der XSTU-Owner kann seit v1.5.52 eine korrekt gespeicherte lokale Originalrevision mit verstärkter Integritätsprüfung wiederverwenden; dies belegt weder einen ausgeführten Import noch die Behebung des HTTP-403-Netzabrufs. |
| Test / Commit | [tests/unit/backend/features/market_data/test_refresh_lanes.py](../../tests/unit/backend/features/market_data/test_refresh_lanes.py); [tests/unit/backend/features/market_data/test_refresh_source_modes.py](../../tests/unit/backend/features/market_data/test_refresh_source_modes.py); [tests/unit/backend/features/market_data/test_refresh_backlog.py](../../tests/unit/backend/features/market_data/test_refresh_backlog.py); [tests/integration/backend/test_refresh_diagnostics_api.py](../../tests/integration/backend/test_refresh_diagnostics_api.py) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Begrenzte Pacing-Entscheidung vom 21.10. erhalten; Vollabdeckung aller Quellen kein Testschluss. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt Monitoring-Hintergrundlauf; Audit besitzt separate Quote-Refresh-Statistik. Diese qualifiziert keine V2-Eingänge; vollständige Scheduler-/Datenabdeckung weiter nicht nachgewiesen. Historische Ursache-/Liefernachweise aus [#368](https://github.com/burckhju/trading-workspace/pull/368) bleiben erhalten. Neuer [PC-Readback vom 22.11.2026](../reviews/DEPOT_DATA_READBACK_2026-11-22.md): v1.5.52/c7db441…, Schema0060, vier offene Positionen, regulärer V2-Zyklus mit 4/4 Einstands- und 4/4 Fristdatenproblemen bei jeweils null technischen Positionsfehlern. Getrennte Produktende-/Zahlungsrollen beobachtet; exakter Parserhead/Originalupgrade und konkreter Kalenderimport dadurch nicht vollständig nachgewiesen. Frühere Sechser-/Viererbefunde werden nicht über Kennungen hinweg gleichgesetzt. Späterer [P02-Read vom 24.11.2026](../reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md): tatsächliches v1.5.54/9a5e59d…, Schema0060 und vier gesunde Dienste; historischer Timeout konkret, jüngeres `BELOW_ENTRY` mit Bid um 18:21:41 Uhr MEZ. Kein neuer Gesamtzyklus-/Inventar-/Fristnachweis. |
| Restarbeit / nächste Abhängigkeit | Die P01-Original-/Product-/Mapping-, Einzelbewertungs- und Wiederanlaufbelege bleiben abgeschlossen. Die Dateievidenzergänzung ist über #385 integriert; das spätere Main-Liefergate scheitert an [zwei belegbar überholten Havana-Testdaten](#p01-main-ci-blocker-20261203). **Einzige nächste Ausführung:** [den minimalen historischen Fixture-/Versionsfolgeschnitt v1.5.60 mit eigenen neuen PR-/Mainprüfungen qualifizieren und veröffentlichen](#naechster-schnitt). Kein unveränderter Retry, kein alter tzdata-Pin, keine Änderung der Produktionslogik und kein neuer PC-Export. Erst nach tatsächlicher Veröffentlichung wird der zurückgelesene Tagcommit für das bestehende PC-Update übergeben. Bisherige erfolgreiche Prüfungen gelten nicht für den neuen Head; PC bleibt v1.5.58 und regelmäßige Versorgung unabgenommen.  Bestehende Owner, Quellenrechte, Limits, gemeinsame Scans und fachliche Schutzregeln erhalten. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**Aktueller Integrationsabgleich 28.10.2026:** [PR #295](https://github.com/burckhju/trading-workspace/pull/295)
ist mit `13e8d5331abab32d4998118e83aaecbc231dea31` in Main integriert.
Der Guard gegen erneuten Quote-Lane-Start während des laufenden Discovery-Retry
ist in der aktuellen Basis `dc89dfa65758dfc1258a8fab657257f6598b0179` / 1.5.29
enthalten. [Reviewnachweis](../reviews/REMAINING_WORK_INTEGRATION_2026-10-28.md)
und [anschließender Release-PR #296](https://github.com/burckhju/trading-workspace/pull/296)
bleiben getrennt von einer beobachteten Scheduler-/PC-Abnahme. Der Währungsfix
übernimmt keine historischen #225/#235-Änderungen erneut und verändert diese
Schedulerkorrektur nicht. Die früheren Übergabegrenzen oben bleiben datierte
historische Nachweise, keine erneute Implementierungsabhängigkeit.
</details>

</details>



<a id="market-data-evidence"></a>
<details>
<summary>unnummeriert — Kursprotokoll und versionierte Produktbelege</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | Nach ursprünglicher Baseline: 1.5.4-Ergänzung zu M1/M10. Bereich/Querschnitt: 1, 2. Bestehender Bezug: bestehende TC-001-/Produktbelegfähigkeit; keine neue FT-Zuordnung. Lieferziel: A, C. |
| Arbeitsstatus | Released — dauerhafte Quote-/Original-/Kalender-/Produktbelegpfade; Observed — P01-Einheitenrevision und getrennte KID-Provenienz am 27.11. gespeichert; Business Review — übrige Daten-/Betriebsabnahme; Analysis — weitere Product-Originalanschlüsse aus den Abrufproben vom 28.11. |
| Abgeschlossener Teilumfang | Persistenz, Versionierung, Ownerbindung und passive Reads sind vorhanden. Zusätzlich sind Parser current-product-document-v2, idempotenter gespeicherter v1→v2-Originalupgrade vor dem Netzwerk-Backoff sowie der enge lokale XSTU-2026-Originalimport implementiert, technisch qualifiziert und in v1.5.52 veröffentlicht. Der sequenzielle und konkurrierende Originalupgrade ist mit echter PostgreSQL-Persistenz nachgewiesen; die neuen Kalenderimportfälle verwenden SQLite und gemockte CLI-Grenzen. |
| Soll / Nicht-Soll | **Soll:** Erlaubte Abrufe nachvollziehbar protokollieren und manuell geprüfte Belege an Produktidentität/TermsVersion binden. **Nicht-Soll:** Kein Backfill erfundener Historie; Empfangszeit ersetzt keine Originalkurszeit. |
| Befundklasse / Lückenart | Beleginfrastruktur einschließlich Datumsfix und Importweg technisch abgeschlossen; tatsächliche Anwendung auf private Originale und weitere Datenversorgung offen. **Art der Restarbeit:** Betriebsnachweis, Original-/Identitäts-/Einheitenqualifikation und gegebenenfalls konkret beauftragte Datenhandlung. |
| Implementierung / Consumer | Vorhanden sind Warrant-Quote-Samples, gespeicherte Quoteprovenienz, ursprüngliche Marktstatusmeldungen auch ohne Preis, Originalkalender, unveränderliche Produktmaßstabsrevisionen, KID-Originalbytes/Hash/Parser sowie Original-Listingtermine und Exitwahl. Quellen: [market_data/service/risk_read.py](../../backend/app/features/market_data/service/risk_read.py), `session_evidence.py`, `status_observations.py`; [product/service/review_evidence.py](../../backend/app/features/product/service/review_evidence.py), `price_scale_evidence.py`, `deadline_listing_terms.py`, `deadline_choice.py`. ProductReviewReadiness beschafft unterstützte KIDs/Kalender außerhalb wirtschaftlicher Transaktion; passive Reader beschaffen nichts. Seit v1.5.52 trennt [current-product-document-v2](../../backend/app/providers/product_review_documents.py) Produktende und Zahlungstag samt Rollen und Qualifiern. [review_evidence](../../backend/app/features/product/service/review_evidence.py) vergleicht das Termsdatum mit einem exakt belegten Originalfeld; echte Widersprüche bleiben Sperren. [ProductReviewReadiness](../../backend/app/features/product/service/review_acquisition.py) führt den lokalen Originalupgrade vor dem Netzwerk-Backoff aus; passive GETs lösen ihn nicht aus. [ReviewCalendar](../../backend/app/features/market_data/service/review_calendars.py) und die [Import-CLI](../../backend/app/tools/import_review_calendar_original.py) erlauben die exakt qualifizierten XSTU-Originale 2026 und 2027 mit lesender Vorschau, lokaler Herkunft und DAY_ONLY-Grenze. Der neue 2027-Originalimport ist getrennt von tatsächlicher Produkt-/Listingbindung und PC-Abnahme. Der neue gezielte Collectormodus nutzt diese vorhandenen passiven Owner für ursprüngliche/aktuelle Auswahl, Assessmentinputs, Product-Evidenz und KID-Metadaten; keine aktive Neubeschaffung im Diagnosepfad. |
| Test / Commit | [tests/integration/backend/database/test_market_status_observations_postgres.py](../../tests/integration/backend/database/test_market_status_observations_postgres.py); [tests/integration/backend/database/test_session_evidence_postgres.py](../../tests/integration/backend/database/test_session_evidence_postgres.py); [tests/integration/backend/database/test_product_price_scale_evidence_postgres.py](../../tests/integration/backend/database/test_product_price_scale_evidence_postgres.py); [tests/integration/backend/database/test_review_readiness_postgres.py](../../tests/integration/backend/database/test_review_readiness_postgres.py); [tests/integration/backend/database/test_product_deadline_choice_postgres.py](../../tests/integration/backend/database/test_product_deadline_choice_postgres.py) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. Zusätzliche v1.5.52-Nachweise: [Parserfälle](../../tests/unit/backend/providers/test_product_review_documents.py), [Originalupgrade](../../tests/unit/backend/features/product/test_product_document_reparse.py), [sequenzielle und konkurrierende PostgreSQL-Upgrades](../../tests/integration/backend/database/test_product_document_reparse_postgres.py), [Kalender-/Importfälle](../../tests/unit/backend/features/market_data/test_review_calendars.py); tatsächlich in der neuen [Main-CI](#nachweisregister) ausgeführt. |
| Fachliche Abnahme | V2-Original-/Referenzmarkt-/Historienannahmen ausdrücklich als begrenzt beauftragt; Annahme historischer Kontinuität und Nutzeroriginal sind keine unabhängige Quellenprüfung. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | Installation des damaligen v1.5.51-Codes durch PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt; Nutzung und fachliche Abnahme genau dieses Teilpfads nicht separat nachgewiesen. Historische Ursache-/Liefernachweise aus [#368](https://github.com/burckhju/trading-workspace/pull/368) bleiben erhalten. Neuer [PC-Readback vom 22.11.2026](../reviews/DEPOT_DATA_READBACK_2026-11-22.md): v1.5.52/c7db441…, Schema0060, vier offene Positionen, regulärer V2-Zyklus mit 4/4 Einstands- und 4/4 Fristdatenproblemen bei jeweils null technischen Positionsfehlern. Getrennte Produktende-/Zahlungsrollen beobachtet; exakter Parserhead/Originalupgrade und konkreter Kalenderimport dadurch nicht vollständig nachgewiesen. Frühere Sechser-/Viererbefunde werden nicht über Kennungen hinweg gleichgesetzt. Späterer [P02-Read vom 24.11.2026](../reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md): tatsächliches v1.5.54/9a5e59d…, Schema0060 und vier gesunde Dienste; historischer Timeout konkret, jüngeres `BELOW_ENTRY` mit Bid um 18:21:41 Uhr MEZ. Kein neuer Gesamtzyklus-/Inventar-/Fristnachweis. |
| Restarbeit / nächste Abhängigkeit | Getrennte Produktende-/Zahlungsrollen und current-product-document-v2 sind datiert beobachtet; P01-Einheitenrevision 1 ist am 27.11. angewendet, KID-Revision bleibt separat. Ursprüngliche Originalupgrade-/Kalenderimport-Detailabnahmen behalten ihren Umfang. Die [neuen Originalproben vom 28.11.](../reviews/ISSUER_AUTOMATED_SUPPLY_PROBES_2026-11-28.md) belegen HSBC-/MS-Stücknotiz in echten KIDs; diese Emittenten/Hosts fehlen im automatischen Product-Katalog. Product qualifiziert eng Host, Identität, Währung, Basiswert, Fristrollen und Revision; UniCredit hat einen konkreten HTTP403-Zugangsgrund, JPM ein konkretes Host-/Fristenfeldthema der öffentlichen Probe. DZ/UBS/Vontobel-Originale sind hier noch nicht vollständig beschafft. Kein pauschaler Parserumbau und keine Ausdehnung des P01-Aktienpakets auf Index-Calls. **Einzige nächste Ausführung:** [P01-Verbraucherabnahme](#naechster-schnitt); Originalstatus/-zeit, historische Maßstäbe und B06-Grundevidenz bleiben getrennt. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |
</details>


<a id="iv-risk-lab"></a>
<details>
<summary>unnummeriert — IV-Datenbereitschaft und hypothetisches Modelllabor</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | Nach ursprünglicher Baseline: 1.5.4-Ergänzung. Bereich/Querschnitt: 4, 6; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: bestehende Risiko-/Modelllaborfähigkeit; genaue Code-Ownership hier nicht neu bestimmt. Lieferziel: A, D. |
| Arbeitsstatus | Released — hypothetisches Vanilla-Labor und ehrliche Readiness; reale IV-Fähigkeit blockiert |
| Abgeschlossener Teilumfang | Hypothetischer Rechner und Datenlückenanzeige implementiert/ausgeliefert. |
| Soll / Nicht-Soll | **Soll:** Reale Positionsdaten von eigenen hypothetischen Modellannahmen und deren Modellgrenzen unterscheiden. **Nicht-Soll:** Modelllabor ist kein Beleg echter Positions-IV, historischer IV-Ranks oder belastbarer realer Sensitivität. |
| Befundklasse / Lückenart | Vorhandene Funktion; reale Daten-/Entscheidungsblockade oder fehlender Betriebswirkungsnachweis einer ausgelieferten Korrektur; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Datenversorgung plus fachlicher Modell-/Nutzungsvertrag. |
| Implementierung / Consumer | POST /risk/iv/model-preview ruft solve_iv/revalue für europäische Vanilla Calls/Puts mit explizitem HYPOTHETICAL_ASSUMPTIONS auf, ohne DB/Provider/Positionsmutation. IvRiskPanel zeigt reale IV/Rank/Vega als nicht verfügbar und getrennt IvModelCalculator. assess_iv_readiness liefert ausdrücklich NOT_EVALUABLE; Provider-IV/Greeks, synchrone Underlyingquote, Zins-/Dividendenannahmen sowie qualifizierte Historie fehlen. Quellen: [position_monitoring/api/iv.py](../../backend/app/features/position_monitoring/api/iv.py), [service/iv_readiness.py](../../backend/app/features/position_monitoring/service/iv_readiness.py); [analysis/domain/vanilla_iv.py](../../backend/app/features/analysis/domain/vanilla_iv.py); [frontend/src/features/alert/components/IvRiskPanel.tsx](../../frontend/src/features/alert/components/IvRiskPanel.tsx), [IvModelCalculator.tsx](../../frontend/src/features/alert/components/IvModelCalculator.tsx). |
| Test / Commit | [tests/unit/backend/features/analysis/test_vanilla_iv.py](../../tests/unit/backend/features/analysis/test_vanilla_iv.py); [tests/unit/backend/features/position_monitoring/test_iv_readiness.py](../../tests/unit/backend/features/position_monitoring/test_iv_readiness.py); [frontend/src/features/alert/components/IvRiskPanel.test.tsx](../../frontend/src/features/alert/components/IvRiskPanel.test.tsx); [frontend/src/features/alert/services/iv.test.ts](../../frontend/src/features/alert/services/iv.test.ts) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historischer 1.5.4-Laborscope erhalten; keine Abnahme realer Positions-IV. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | Installation des damaligen v1.5.51-Codes durch PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt; Nutzung und fachliche Abnahme genau dieses Teilpfads nicht separat nachgewiesen. |
| Restarbeit / nächste Abhängigkeit | Keine qualifizierten realen IV-/Greeks-/synchronen Kurs-/Ereignisdaten → Benutzer erhält belegbare aktuelle Sensitivität mit Modellgrenzen → bestehende Market-Data-/Product-Reader und IV-Readiness/Vanilla-Modell → Quellenrechte, Originalzeit-/Währungs-/Produktqualifikation und Bewertungsvertrag → definierter Realdatensatz erzeugt reproduzierbares Ergebnis; fehlende Eingänge bleiben NOT_EVALUABLE; hypothetisches Labor wird nicht als realer Risikonachweis verwendet. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="monitoring-rules"></a>
<details>
<summary>unnummeriert — Regelüberwachung und fachliche Alerts</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M10: Regelüberwachung. Bereich/Querschnitt: 6. Bestehender Bezug: Position Monitoring & Alert Capability; FT noch offen. Lieferziel: A. |
| Arbeitsstatus | Observed — erste P01-V2-Eingänge, Product-/Mappingqualifikation, Wiederanlauf sowie Mehrstunden-/Ursachenreads bleiben abgeschlossen. Implemented/Integrated — Dateievidenz über #385 auf b55579fb… integriert und auf eigenem PR-Head qualifiziert. Blocked — [natürliches Main-Backendgate](#p01-main-ci-blocker-20261203) wegen zweier überholter Havana-Fixtures fehlgeschlagen; Dateievidenz-Contract-/History-/PostgreSQL-Fälle dort bestanden. Der minimale Fixture-/Versionsfolgeschnitt v1.5.60 ist vorbereitet, braucht aber eigene neue PR-/Main-/Tagbelege. PC bleibt belegt auf v1.5.58. Regelmäßige Versorgung und neue PC-Dateievidenz bleiben offen; keine behauptete Lieferreparatur. |
| Abgeschlossener Teilumfang | Ausgelieferte Reader, B04/B57-Rechenkern, indikative V2 und Produktfristreview bleiben abgeschlossen. Neu: tatsächliche v1.5.52-Installation und regulärer V2-Zyklus, vollständige Vierer-Ursachenmatrix und getrennte Produktende-/Zahlungsrollen am Verbraucher belegt. Vollständige Originalupgrade-/fachliche Depotabnahme ist dadurch nicht erteilt. Am 24.11. zusätzlich: archivgebundener P02-Gapgrund und jüngerer tatsächlicher V2-Entscheid `BELOW_ENTRY` mit Bid auf v1.5.54; keine aktuelle Gesamtquote. Am 30.11. ist erstmals auch für P01 eine gespeicherte V2-BELOW_ENTRY-Bewertung über ihre gebundene Episodeneröffnung belegt; genaue historische Eingänge und regelmäßige Versorgung werden dadurch nicht vollständig abgenommen. |
| Soll / Nicht-Soll | **Soll:** Effektive Positions-/Managementregeln mit richtiger Instrument-/Währungsbasis auswerten; deduplizierte fachliche Alerts erhalten. **Nicht-Soll:** Alert ist keine Notification, kein SELL und keine automatische Stop-/Zieländerung. |
| Befundklasse / Lückenart | Vorhandene Funktion mit konkret belegten Daten-/Zuordnungs-/Entscheidungslücken. Datumsfix wirkt am Verbraucher; P02 ist am 24.11. indikativ beurteilbar gespeichert. P01 erreicht am 30.11. eine gespeicherte auswertbare V2-Bewertung, ist im damaligen späteren Read durch Quotealter und Refreshfehler gesperrt. Wiederanlauf/Preiserholung vom 02.12. bleiben geschlossen; der [Mehrstundenread vom 03.12.](#p01-mehrstunden-20261203) enthält eine neue auswertbare Bewertung und konkrete Tageslücken. P03/P04 werden durch diese Einzelreads nicht neu bewertet. **Art der Restarbeit:** gezielte Versorgung beim bestehenden Owner und Umsetzung der erhaltenen übrigen F207-Reste. |
| Implementierung / Consumer | Runner komponiert getrennt alte Stop-/Ziel-Cycle, Risiko, B04/B57, indikative V1/V2 und kursfreie Produkttermine. V2 hat persistente Bewertungen/Episoden/Alerts, gemeinsame Familie über V1/V2, qualitätsgebundene Erholung und Vollverkaufsbehandlung. ProductDeadline hat eigene Bewertungen/Episoden/Outbox. B04/B57 streng implementiert; QUALIFIED_B58_PATHS=() und Hebeltrader-Scope getrennt. Passive Indicative/Deadline-Reads mit READ ONLY, beide explizit full_baseline_activated=false; Deadline qualified_b05=false und product_cutoff_status=UNVERIFIED. Quellen: [position_monitoring/service/runtime.py](../../backend/app/features/position_monitoring/service/runtime.py), [runner.py](../../backend/app/features/position_monitoring/service/runner.py), indicative_entry*.py, product_deadline_review*.py, [hebeltrader_b58_sources.py](../../backend/app/features/position_monitoring/service/hebeltrader_b58_sources.py); API `__init__.py`; [PositionDetails.tsx](../../frontend/src/features/operational_workspace/components/PositionDetails.tsx) / [IndicativeEntryObservation.tsx](../../frontend/src/features/operational_workspace/components/IndicativeEntryObservation.tsx) / [TradeAlertsPanel.tsx](../../frontend/src/features/alert/components/TradeAlertsPanel.tsx). Seit v1.5.52 liefert der bestehende Product-Owner getrennte Datumsrollen; ProductDeadlineInputs übernimmt sie in das gespeicherte product_evidence. maturity_on bleibt Produktende. Die Monitoringrouter und der Entry-DTO wurden dafür nicht erweitert; Original-/Parserbelege werden zusätzlich beim Product-Owner gelesen. |
| Test / Commit | [tests/integration/backend/database/test_indicative_entry_v2_postgres.py](../../tests/integration/backend/database/test_indicative_entry_v2_postgres.py); [tests/integration/backend/database/test_indicative_entry_postgres.py](../../tests/integration/backend/database/test_indicative_entry_postgres.py); [tests/integration/backend/database/test_product_deadline_review_postgres.py](../../tests/integration/backend/database/test_product_deadline_review_postgres.py); [tests/unit/backend/features/position_monitoring/test_indicative_entry_read_migration.py](../../tests/unit/backend/features/position_monitoring/test_indicative_entry_read_migration.py); [frontend/src/features/operational_workspace/components/IndicativeEntryObservation.test.tsx](../../frontend/src/features/operational_workspace/components/IndicativeEntryObservation.test.tsx) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | V2 als ausdrückliche Alternative beauftragt; volle B01–B58-Baseline bleibt unverändert, B08 ausgeschlossen, B07 eigenständig. Technische Durchläufe ersetzen keine vollständige fachliche Depotabnahme. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367), Nutzerbeleg 19.11.2026: v1.5.51/254f0bbd… installiert, vier Dienste healthy, Readiness 200/ready, Schema 20261118_0060. Audit 18:13:12 MEZ: V2-Zyklus 18:06:42–18:07:17 MEZ, 35,307 s, running=true, last_error=null; Review und Deadline je 6 bewertet/6 Datenprobleme/0 technische Positionsfehler. Kein eigener PC-Zugriff dieser Prüfung. Historische Ursache-/Liefernachweise aus [#368](https://github.com/burckhju/trading-workspace/pull/368) bleiben erhalten. Neuer [PC-Readback vom 22.11.2026](../reviews/DEPOT_DATA_READBACK_2026-11-22.md): v1.5.52/c7db441…, Schema0060, vier offene Positionen, regulärer V2-Zyklus mit 4/4 Einstands- und 4/4 Fristdatenproblemen bei jeweils null technischen Positionsfehlern. Getrennte Produktende-/Zahlungsrollen beobachtet; exakter Parserhead/Originalupgrade und konkreter Kalenderimport dadurch nicht vollständig nachgewiesen. Frühere Sechser-/Viererbefunde werden nicht über Kennungen hinweg gleichgesetzt. Späterer [P02-Read vom 24.11.2026](../reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md): tatsächliches v1.5.54/9a5e59d…, Schema0060 und vier gesunde Dienste; historischer Timeout konkret, jüngeres `BELOW_ENTRY` mit Bid um 18:21:41 Uhr MEZ. Kein neuer Gesamtzyklus-/Inventar-/Fristnachweis. |
| Restarbeit / nächste Abhängigkeit | Die P01-Original-/Product-/Mapping-, Einzelbewertungs- und Wiederanlaufbelege bleiben abgeschlossen. Die Dateievidenzergänzung ist über #385 integriert; das spätere Main-Liefergate scheitert an [zwei belegbar überholten Havana-Testdaten](#p01-main-ci-blocker-20261203). **Einzige nächste Ausführung:** [den minimalen historischen Fixture-/Versionsfolgeschnitt v1.5.60 mit eigenen neuen PR-/Mainprüfungen qualifizieren und veröffentlichen](#naechster-schnitt). Kein unveränderter Retry, kein alter tzdata-Pin, keine Änderung der Produktionslogik und kein neuer PC-Export. Erst nach tatsächlicher Veröffentlichung wird der zurückgelesene Tagcommit für das bestehende PC-Update übergeben. Bisherige erfolgreiche Prüfungen gelten nicht für den neuen Head; PC bleibt v1.5.58 und regelmäßige Versorgung unabgenommen. Historische Kaufwährungen waren am 22.11. bei allen vier vorhanden; Bindung der übrigen Archivpositionen ist am 24.11. bestätigt; konkrete Einheits-/Mapping- sowie weitere Produkt-/Kalender-/Fristlücken bleiben beim zuständigen Owner. **B04/B57/B58:** Produktionsregistry leer; eigener Original-BID und Statuszeit/-geltung samt realer Listinglieferung und Recovery sind nicht qualifiziert belegt. Ein neuer Feed braucht außerdem qualifizierten Adapter-/Zeitsemantikanschluss. **B05/B20:** V2 liefert nur getrennten begrenzten Fristreview; Exitlisting, letzter Handelstag, Folgekalender und individueller Produktschluss bleiben erforderliche Belege. **F207-2/B06:** historische Basiswerttrades zu beitragenden Käufen, ursprüngliche Ziele/Zieltreffer, vergleichbarer höchster Schutzboden, Bekanntgabe, Z1-Zählung, weitere Überwachung und Korrekturklärung bleiben offen. **F207-5:** vollständige gemeinsame Meldungsdarstellung, Zustands-/Versions-/Betriebsabnahme gesondert; Teilpfade ersetzen Gesamtumfang nicht. B07 separat, B08 ausgeschlossen. V1/V2 bleiben ausdrücklich freigegebene Alternativen mit eigener begrenzter Aussage, keine Lockerung der strengen Regeln. [Versorgungsnachweis vom 20.11.2026](../reviews/DEPOT_DATA_SUPPLY_2026-11-20.md) bindet sämtliche Datenanforderungen und Beschaffungsszenarien; keine neue Providerfreigabe oder Produktivänderung. Die weitere [Restabnahme](#monitoring-restabnahme) erhält die Abschlussgrenzen für diese Teilumfänge. |
| Umfangsentscheidung | Bestehende unnummerierte Fähigkeit behalten; keine FT-Nummer erfinden. Frühere reine Underlying-EOD-Aussage nicht auf sämtliche spätere Regeln verallgemeinern. |





<a id="monitoring-restabnahme"></a>
#### Erhaltene Monitoringreste und ihre Abschlussgrenzen

Diese Reste gehören zum selben Arbeitsstatusfeld; sie sind keine zweite Aufgabenliste und keine zusätzlichen aktuell priorisierten Aufträge. Die ursprünglichen B-/F207-Kennungen und Ausschlüsse bleiben im [Integrationsvertrag](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md) erhalten.

| Verbleibender Teilumfang | Lücke → Benutzerergebnis → bestehender Owner → Voraussetzung → Abschluss |
|---|---|
| Restliches F207-2: Ziel-/Schutzhistorie | Historische dokumentierte Stops, höherer vergleichbarer Schutzboden, Bekanntgabe und spätere Überwachung sind nicht vollständig geschlossen → nachvollziehbarer Schutzvorschlag mit unveränderter historischer Herkunft → vorhandenes Position Monitoring, FT-010 und Executionowner → belegte Z1-/Z2-Ereignisse, persönlicher Basiswerteinstieg, dokumentierte Stop-/Preisachsen und geklärte Korrekturfälle → höhere vorhandene Schutzgrenze bleibt erhalten, Rückgang löscht keinen früheren Treffer, Korrektur erzeugt explizite neue Evidenz; Vorschlag verändert weder Brokerstop noch Ausführungen |
| B06 / Z1-Sitzungen | Vollständige 20-Sitzungen-/80%-Z1-Regel und historischer Z1-Startbezug fehlen → zeitlich erklärbarer Folgestopvorschlag → bestehender Monitoring-/Kalenderowner → dauerhaft belegter Z1-Zeitpunkt, damaliger Einstieg, ursprüngliches Z1 und höherer Schutzboden → Grenzfälle vor/bei 20 abgeschlossenen Sitzungen und max(Schutzboden, Einstieg, 0,8 × ursprünglichem Z1) auf belegter Basiswertachse geprüft; bestehende ATR-Policy nicht still umgedeutet |
| Strenger B04/B57/B58-Betrieb | Technischer Verlust-/Episodenkern vorhanden; geeignete reale Originalstatusversorgung und gegebenenfalls historische Anpassungs-/Bindungsevidenz fehlen → belastbare strenge Verlustbeurteilung → bestehender Market-Data-/Product-/Monitoringowner → erlaubte exakte Original-BID-Quelle, Statusfortgeltung, verifizierte Sitzung, Währung/Skala, 20 abgeschlossene Sitzungen bereits zur Kurszeit → reale Quellenqualifikation einschließlich Zukunft/900-Sekunden-Grenze, negativer/preisloser Meldung, Lücke und Erholung; Datenlücke beendet keine Verlustepisode. V2 ist kein Ersatzbeleg |
| Vollständiges B05/B19/B20 | Rechenkern und begrenzte Produktfristerinnerung vorhanden; feste persönliche Exitbindung, vollständige Termin-/Kalenderbelege und individueller Produktschluss teils offen → nachvollziehbare kursunabhängige vollständige Fristbeurteilung → Product, TC-001, bestehendes Monitoring → verifiziertes Produktende/letzter Handelstag, benötigte Originalkalender und konkreter Cutoff → früheres relevantes Datum; der gesamte Produktterminstag zählt nicht mit; die 20. vorherige Produktsitzung ist der Fristtag, die erste Öffnung der davorliegenden Sitzung ist die B19-Vorwarnung. Verkürzte/ausgefallene Sitzung und Cutoff-/Zeitzonengrenze sind belegt; Tagesstatus `B05_PARTIAL_B20_UNVERIFIED`, `qualified_b05=false` und `product_cutoff_status=UNVERIFIED` erst nach passendem Nachweis ändern |
| Historische Daten- und Skalenabdeckung | Tatsächliche Beschaffung, damalige Listingbindung und gegebenenfalls Anpassungsfaktoren nicht für alle benötigten Historien belegt → reproduzierbarer Vergleich ohne erfundene Preise → Market Data/Product mit FT-009/010-Executionfakten → erlaubte Originalhistorie, Buy-Zeit-/Währungsbelege und dokumentierte Anpassungen → jeder beitragende Kauf und Vergleichspunkt ist zeitlich/skalengenau qualifiziert oder gezielt ausgeschlossen; keine rückwirkend erfundene Coverage |
| Vollständiges F207-5 | Gemeinsame Darstellung, gesehen/abgelehnt/ausgeführt, globale Versionierung und Gesamtbetriebsvertrag bleiben über vorhandene Episode/Delivery hinaus offen → nachvollziehbare gemeinsame Meldungsbearbeitung → vorhandene Alert-/Notification-/Monitoring-/Workspaceowner → bestätigter gemeinsamer Status-/Versionsvertrag und Ergebnisse der jeweiligen Regeln → gleichzeitige Ursachen/Priorität, Wiederanlauf/Deduplizierung und historische Zustände in API/UI/E2E sowie anschließendem Zielbetrieb abgenommen; keine zweite Zustands- oder Ausführungswahrheit |

B07 bleibt die separate Einstiegsprüfung aus #187 mit eigenem Grenzfallnachweis; B08 bleibt ausgeschlossen. Der gleich benannte Candidate-Governance-Testfall B07 ist keine Hebeltrader-Regelfreigabe.

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**Quellen-/Implementierungsnachtrag 17.11.2026 nach Installation 1.5.47:**
Main und Tag `v1.5.47` wurden auf
`2d0c7b06476864d68deae67cbb7db41ad1b7376f` zurückgelesen. Der Nutzer meldete
denselben installierten Commit, vier gesunde Container und `Bereitschaft: ready`;
dies ist ein Nutzerbericht zur Installation, kein unabhängig beobachteter
B58-Depotbetrieb. Die fortgesetzte [reale Quellenprüfung](../reviews/B58_ARIVA_ACQUISITION_2026-11-17.md)
bestimmt das tatsächliche Frankfurt-Echtzeitprodukt über ARIVA; frei erreichbare
Last-/Emittenten-/Aussetzungsdaten schließen die Statuszeitlücke weiterhin nicht.
Der eigene, auf diesem Main aufbauende
[Beschaffungsprüfer](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#b58-ariva-acquisition-probe-v1)
übernimmt gespeicherte ISINs automatisch, verwendet dokumentierte
Client-Credentials-/Quellen-/Marketstate-/Listingrequests und erfasst echte
Originalantworten, sobald ein berechtigter Evaluationszugang vorliegt. Keine
zusätzliche UI, Migration, Daten-Neuerfassung oder produktive Providerfreigabe.
Tests bleiben synthetisch mit abgefangenen externen Aufrufen; aktuelle
Head-/Integrationsstand- und reguläre Gatebelege stehen im zugehörigen PR.
Der Schnitt ist mit [#355](https://github.com/burckhju/trading-workspace/pull/355)
am grün geprüften unveränderten Head integriert: Main-Merge
`ae554532269b2ac215ea80e93373fe806b73050e`, Tree
`0badca1f6de01ee6cf24b0a041c377eb84d605d4`, identisch zum tatsächlichen
PR-Testmerge. Der anschließende schmale [Versionsschnitt v1.5.48](../releases/V1.5.48-B58-ACQUISITION.md)
bereitet den bestehenden kontrollierten PC-Updateweg vor. Seine eigenen PR-
und Main-Push-Gates sowie Tag/Commit werden separat nachgewiesen; der gemeldete
PC-Stand bleibt v1.5.47. **Nächste externe Abhängigkeit:** geeigneter erlaubter
ARIVA-Evaluationszugang zu `XSC / REALTIME` **und** belegte Lieferung eigener
Originalstatuszeit/-semantik, negativer/preisloser Ereignisse, Lücken/Recovery
und Nutzungsrecht. Ein konkreter unverbindlicher Anfrageentwurf ist vorbereitet,
aber nicht versendet. API-Zugang allein genügt nicht. `QUALIFIED_B58_PATHS=()`
und `HEBELTRADER_SCOPE=DISABLED` bleiben bestehen; B05, B06 und F207-5 behalten
ihre oben genannten Restarbeiten. Arbeitsstatus des Gesamtumfangs unverändert.

</details>

</details>



<a id="notification-delivery"></a>
<details>
<summary>unnummeriert — Benachrichtigungen und Zustellzustände</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M10: Benachrichtigungen. Bereich/Querschnitt: 6. Bestehender Bezug: Notification Capability / austauschbarer Outbound-Adapter; FT noch offen. Lieferziel: A. |
| Arbeitsstatus | Released — dauerhafte Outbox/Retry/Zustellzustände; reale Zustellabnahme offen |
| Abgeschlossener Teilumfang | Deduplizierung, dauerhafte Versuche, Retry/Recovery/Pause/Suppression implementiert und synthetisch qualifiziert; nicht erneut bauen. |
| Soll / Nicht-Soll | **Soll:** Notification und DeliveryAttempts getrennt vom Alert führen; Fehler, Retry und erfolgreiche Zustellung sichtbar halten. **Nicht-Soll:** Keine echten Testnachrichten; Telegram ist kein Trading-Eingabekanal. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung und ggf. ausdrückliche fachliche Zustellentscheidung. |
| Implementierung / Consumer | AlertNotificationService persistiert getrennte Notification; DurableNotificationDeliveryService speichert Attempt vor Adapteraufruf, setzt beschränkte Retries/Recovery und Keyset-Paginierung um. Neue Review-/Deadline-Notifications prüfen Scope und aktuelle Ereignisgrundlage; Datenlücken pausieren, Vollverkauf unterdrückt alte Zustellungen. Workspace und TradeAlertsPanel zeigen autoritative Zustellzustände. Quellen: [notification/service/creation.py](../../backend/app/features/notification/service/creation.py), `durable_delivery.py`, [persistence/durable_delivery.py](../../backend/app/features/notification/persistence/durable_delivery.py); [position_monitoring/service/runtime.py](../../backend/app/features/position_monitoring/service/runtime.py), [product_deadline_review_delivery.py](../../backend/app/features/position_monitoring/service/product_deadline_review_delivery.py). |
| Test / Commit | [tests/integration/backend/test_position_monitoring_notification_e2e.py](../../tests/integration/backend/test_position_monitoring_notification_e2e.py); [tests/unit/backend/features/notification/test_durable_delivery.py](../../tests/unit/backend/features/notification/test_durable_delivery.py); [tests/unit/backend/features/notification/test_durable_delivery_pagination.py](../../tests/unit/backend/features/notification/test_durable_delivery_pagination.py); [tests/unit/backend/features/notification/test_product_deadline_delivery.py](../../tests/unit/backend/features/notification/test_product_deadline_delivery.py); [tests/integration/backend/database/test_position_review_notification_postgres.py](../../tests/integration/backend/database/test_position_review_notification_postgres.py) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Vorhandene Provider-/Zustellfreigaben behalten ihren Umfang; keine neue Versandfreigabe. Externe V2-Reviewzustellung laut PR [#367](https://github.com/burckhju/trading-workspace/pull/367) ausgeschaltet. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | V2-Zustellung in beobachteter Installation deaktiviert; kein tatsächlicher externer Nachrichtenerfolg daraus. Alte zulässige Telegram-Konfiguration unverändert übernommen. |
| Restarbeit / nächste Abhängigkeit | Kein aktueller realer Zustellnachweis im beauftragten Scope → Benutzer versteht zugestellt/fehlgeschlagen/pausiert → bestehender Notification-/Delivery-Owner → lesende vorhandene Attemptbelege und geklärter gewünschter Scope → Zustände mit Alert/Episode/Attempt und Zeitpunkt konsistent nachgewiesen; Versandtest nur als gesondert beauftragte Folgearbeit. |
| Umfangsentscheidung | Vorhandene Capability, Nummerierungsentscheidung weiterhin separat offen; keine neue Plattform oder neuer Kanal. |

</details>

<a id="reminders"></a>
<details>
<summary>unnummeriert — Erinnerungen</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M10: Erinnerungen. Bereich/Querschnitt: 6. Bestehender Bezug: konkrete Erinnerungen im bestehenden Monitoring; weiterer ursprünglicher M10-Erinnerungsumfang fachlich zu klären. Lieferziel: A. |
| Arbeitsstatus | Business Review (fachliche Abnahme konkreter 20-Sitzungen-/Produkttermin-Erinnerungen); Implementierung und Auslieferung abgeschlossen. Analysis (weitergehender ursprünglicher M10-Umfang). |
| Abgeschlossener Teilumfang | Begrenzter Erinnerungsowner/-vertrag und Consumer sind technisch nachgewiesen und ausgeliefert. Seit v1.5.52 liefert der bestehende Product-Owner getrennte Datumsrollen an die Produktfrist-Eingangsstrecke; der Zahlungstag ersetzt weder Produktende noch letzten Handelstag. |
| Soll / Nicht-Soll | **Soll:** Erinnerungsanlass, Fälligkeit, Benutzeraktion und Herkunft sind ausdrücklich definiert. **Nicht-Soll:** Ein Alert, Schedulerjob oder Workspace-Hinweis ist nicht automatisch ein vollständiger Reminder-Contract. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Datenversorgung/Prüfung; Entscheidung über weiteren ursprünglichen Umfang. |
| Implementierung / Consumer | REVIEW_DUE nach 20 belegten Sitzungen und PRODUCT_DEADLINE_REVIEW besitzen konkrete Anlass-/Fälligkeits-/Episode-/Quellenverträge. Produktterminrechnung ist kursunabhängig, nimmt früheres Produktdatum und dokumentierte vorherige Sitzungen/Tage; DAY-only erzeugt keine erfundenen Öffnungs-/Schlusszeiten. Einmalig später erkannte Stufen erfinden keine frühere Zustellung. Quellen: [domain/indicative_entry.py](../../backend/app/features/position_monitoring/domain/indicative_entry.py), `product_deadline_review.py`, [product_deadline_days.py](../../backend/app/features/position_monitoring/domain/product_deadline_days.py); [service/product_deadline_review.py](../../backend/app/features/position_monitoring/service/product_deadline_review.py); frontend TradeAlertsPanel. Seit v1.5.52 liefert der bestehende Product-Owner getrennte Datumsrollen; ProductDeadlineInputs übernimmt sie in das gespeicherte product_evidence. maturity_on bleibt Produktende. Die Monitoringrouter und der Entry-DTO wurden dafür nicht erweitert; Original-/Parserbelege werden zusätzlich beim Product-Owner gelesen. |
| Test / Commit | [tests/unit/backend/features/position_monitoring/test_product_deadline_review.py](../../tests/unit/backend/features/position_monitoring/test_product_deadline_review.py); [tests/integration/backend/database/test_product_deadline_review_postgres.py](../../tests/integration/backend/database/test_product_deadline_review_postgres.py); [tests/integration/backend/database/test_indicative_entry_postgres.py](../../tests/integration/backend/database/test_indicative_entry_postgres.py); [frontend/src/features/alert/components/TradeAlertsPanel.test.tsx](../../frontend/src/features/alert/components/TradeAlertsPanel.test.tsx) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | V2-Produkttermine ausdrücklich beauftragt; nicht vollständiges B05/B20 und keine Entscheidung, dass sämtliche ursprünglichen Erinnerungsansprüche entfallen. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | Produktterminpfad im echten V2-Lauf ausgewertet, aber 6/6 Datenprobleme. Sechs neue Hinweise sind Datenwarnungen, keine sechs belegten Fristauslöser. Historische Ursache-/Liefernachweise aus [#368](https://github.com/burckhju/trading-workspace/pull/368) bleiben erhalten. Neuer [PC-Readback vom 22.11.2026](../reviews/DEPOT_DATA_READBACK_2026-11-22.md): v1.5.52/c7db441…, Schema0060, vier offene Positionen, regulärer V2-Zyklus mit 4/4 Einstands- und 4/4 Fristdatenproblemen bei jeweils null technischen Positionsfehlern. Getrennte Produktende-/Zahlungsrollen beobachtet; exakter Parserhead/Originalupgrade und konkreter Kalenderimport dadurch nicht vollständig nachgewiesen. Frühere Sechser-/Viererbefunde werden nicht über Kennungen hinweg gleichgesetzt. |
| Restarbeit / nächste Abhängigkeit | Reale Fristbeurteilung nach dem ausgelieferten Datumsfix sowie übrige Terminfakten sind unbelegt → nachvollziehbare fällige Produkttermine → vorhandener Product-/Calendar-/Monitoring-/Notification-Pfad → bestätigter installierter Stand mit Fix, regulärer Zyklus, persönliche Exitwahl, Original des letzten Handelstags und benötigte Kalenderreichweite → je Referenzposition belegtes Produktende getrennt vom Zahlungstag, zulässiger Erinnerungstag und passende Episode oder konkret begründete Sperre. Allgemeine zusätzliche M10-Erinnerungsanlässe fachlich konkretisieren; keine erneute Qualifikation/Integration/Veröffentlichung von [#368](https://github.com/burckhju/trading-workspace/pull/368) einplanen. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="model-monitoring"></a>
<details>
<summary>unnummeriert — Modellüberwachung</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M10: Modellüberwachung. Bereich/Querschnitt: 6; Querschnitt: Modelle/Regelgovernance. Bestehender Bezug: FT-013 und jeweilige fachliche Modellconsumer; keine neue Capability-ID. Lieferziel: A, D. |
| Arbeitsstatus | Business Review (konkrete Candidate-Version/Readiness technisch abgeschlossen und ausgeliefert); Analysis (vollständige Modellüberwachung). |
| Abgeschlossener Teilumfang | Versions-/Kompatibilitäts-/Readiness-Transparenz der vorhandenen Kandidatenfamilie nicht erneut implementieren. |
| Soll / Nicht-Soll | **Soll:** Aktive/angewendete Version, Kompatibilität und Datenbereitschaft bleiben überprüfbar. **Nicht-Soll:** Runtime-Auflösung ist nicht automatisch Modellgüte-/Driftüberwachung oder automatische Modelländerung. |
| Befundklasse / Lückenart | Vorhandene, gegenüber dem ursprünglichen Gesamtanspruch unvollständige Funktion; benannter Teilumfang abgeschlossen. **Art der Restarbeit:** Fachliche Entscheidung, danach abgegrenzte Implementierung/Prüfung. |
| Implementierung / Consumer | RuntimeActivationService und CandidateRuntimeReadiness verbinden aktive Version, Familien-/Consumerkompatibilität und Datenbereitschaft; keine allgemeine Modellgüte-/Driftüberwachung dadurch. Quellen: [model/service/runtime_activation_service.py](../../backend/app/features/model/service/runtime_activation_service.py); [candidate/service/runtime_readiness.py](../../backend/app/features/candidate/service/runtime_readiness.py); [frontend/src/features/model/components/RuntimeActivationPanel.tsx](../../frontend/src/features/model/components/RuntimeActivationPanel.tsx). |
| Test / Commit | [tests/e2e/candidate-governance-journey-postgres.spec.ts](../../tests/e2e/candidate-governance-journey-postgres.spec.ts); [frontend/src/features/model/components/RuntimeActivationPanel.test.tsx](../../frontend/src/features/model/components/RuntimeActivationPanel.test.tsx) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Konkrete Kandidatenfamilie und getrennte Aktivierung dokumentiert; allgemeine Monitoringmetriken/Schwellen nicht entschieden. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | Installation des damaligen v1.5.51-Codes durch PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt; Nutzung und fachliche Abnahme genau dieses Teilpfads nicht separat nachgewiesen. |
| Restarbeit / nächste Abhängigkeit | Unbestimmter M10-Überwachungsumfang jenseits Candidate-Readiness → Benutzer erkennt definierte Modellprobleme → FT-013 und vorhandener fachlicher Modellconsumer → Anlässe/Metriken/Referenzdaten/Schwellen ausdrücklich beschließen → jede beschlossene Überwachungsregel mit genauer Modellversion, positivem/negativem Referenzfall und nachvollziehbarer Reaktion geprüft; keine autonome Modelländerung. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="operational-workspace"></a>
<details>
<summary>unnummeriert — Täglicher Operational Workspace</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | Spätere Querschnittsfähigkeit zu M2–M10. Bereich/Querschnitt: Querschnitt: durchgängiger Arbeitsablauf/Bedienbarkeit. Bestehender Bezug: Operational Workspace; nur lesend. Lieferziel: A. |
| Arbeitsstatus | Fachstruktur A technisch qualifiziert und mit [PR #372](https://github.com/burckhju/trading-workspace/pull/372) am 21.11.2026 integriert; Business Review (menschliche Abnahme der täglichen Nutzerreise); lesende Arbeitsbereich-/Währungs-/V2-Consumer technisch abgeschlossen und ausgeliefert; historische begrenzte Freigaben erhalten. |
| Abgeschlossener Teilumfang | Integrierte Währungsqualifikation und V2-Reader/Anzeige released; historische v1.5.30-Bereitstellung nicht als nächster Auftrag führen. Die ausgewählte Fachstruktur A mit fünf Hauptgruppen, konsolidierten Depotdetails und erhaltener Rückkehrnavigation ist auf Main `febeb922c0f337029baa7f9d792c37f9f72ba02b` integriert. |
| Soll / Nicht-Soll | **Soll:** Nächste Aufgaben, Datenbereitschaft, offene Positionen, Monitoring und Zustellung aus autoritativen Quellen verständlich zusammenführen. **Nicht-Soll:** Keine eigenen Done-/Acknowledge-/Assignment-Zustände und keine konkurrierende fachliche Schreibwahrheit. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Fachliche Nutzerabnahme und reale Datenabdeckung. |
| Implementierung / Consumer | OperationalWorkspaceReadModel bildet Ownerzustände auf Aktionen ab; PositionSnapshotService verbindet Position/Bewertung; kein eigener Done-Owner. Fachstruktur A trennt Aktuelles, Depot, Marktanalyse, Lessons Learned und Basisdaten; kanonische Trade-/Run-/Lernbereiche erhalten ihre bisherigen Owner. Die vollständige Zuordnung steht im [UX-Masterplan](../coordination/UX_MASTER_PLAN.md#gewählte-fachstruktur-a--21112026). PositionMonitoring lädt IndicativeEntryObservation; TradeAlertsPanel zeigt Produkt-/Einstands-/Datenhinweise und Quellen. Währungsqualifikation bleibt Backend-basiert. ACHTUNG: /operational-workspace/positions ist fachlich lesend, ruft aber valuation_reader/QuoteResolver auf; nicht als garantiert refreshfreie Diagnose verwenden. |
| Test / Commit | [tests/unit/backend/features/operational_workspace/test_read_model.py](../../tests/unit/backend/features/operational_workspace/test_read_model.py); [tests/unit/backend/features/operational_workspace/test_position_snapshot.py](../../tests/unit/backend/features/operational_workspace/test_position_snapshot.py); [frontend/src/features/trade/pages/TradeManagementMonitoring.test.tsx](../../frontend/src/features/trade/pages/TradeManagementMonitoring.test.tsx); [frontend/src/features/operational_workspace/components/IndicativeEntryObservation.test.tsx](../../frontend/src/features/operational_workspace/components/IndicativeEntryObservation.test.tsx); [tests/e2e/purchase-workspace-handoff.spec.ts](../../tests/e2e/purchase-workspace-handoff.spec.ts) Historische Auslieferung: [Main-CI im Nachweisregister](#nachweisregister). Fachstruktur A: vollständige grüne PR-CI in [#372](https://github.com/burckhju/trading-workspace/pull/372), anschließend [2.838 Frontend-Tests auf Main](https://github.com/burckhju/trading-workspace/actions/runs/44943371791) und [213 Browserfälle in Smoke-/Owner-Umgebungen](https://github.com/burckhju/trading-workspace/actions/runs/44943371718); Zuordnung und Grenzen im [Integrationsprotokoll](../coordination/UX_INTEGRATION_STATUS.md#fachstruktur-a-20261121). Die neuen v1.5.54-Releasegates werden separat im Release-PR gebunden. |
| Fachliche Abnahme | UX-Hinweisvertrag und begrenzte Währungsschnitte historisch freigegeben; kein vollständiger menschlicher UX-/Tagesablaufnachweis. |
| Software-Auslieferung | Historischer Währungs-/V2-Umfang im veröffentlichten Tag v1.5.52 enthalten. Die in Main integrierte Fachstruktur A wird mit dem beauftragten [PC-Lieferumfang v1.5.54](../releases/V1.5.54-UI-FACHSTRUKTUR-PC-DELIVERY.md) über den vorhandenen Launcher bereitgestellt; Veröffentlichung erst nach grünen PR- und Main-Prüfungen, endgültiger Tag-Commit im Release-PR. Keine dadurch erteilte Gesamtfachabnahme oder nachgewiesene PC-Installation. |
| Betriebsnachweis | Installation des damaligen v1.5.51-Codes durch PR [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt; Nutzung und fachliche Abnahme genau dieses Teilpfads nicht separat nachgewiesen. Historische Ursache-/Liefernachweise aus [#368](https://github.com/burckhju/trading-workspace/pull/368) bleiben erhalten. Neuer [PC-Readback vom 22.11.2026](../reviews/DEPOT_DATA_READBACK_2026-11-22.md): v1.5.52/c7db441…, Schema0060, vier offene Positionen, regulärer V2-Zyklus mit 4/4 Einstands- und 4/4 Fristdatenproblemen bei jeweils null technischen Positionsfehlern. Getrennte Produktende-/Zahlungsrollen beobachtet; exakter Parserhead/Originalupgrade und konkreter Kalenderimport dadurch nicht vollständig nachgewiesen. Frühere Sechser-/Viererbefunde werden nicht über Kennungen hinweg gleichgesetzt. |
| Restarbeit / nächste Abhängigkeit | Vollständige Lesbarkeit täglicher Aufgaben mit echten begrenzten Datenzuständen unbelegt → Benutzer erkennt Priorität, Ursache und zulässigen Folgeschritt → bestehender Workspace/Positions-/Alertconsumer → datierte identifizierte Installation und aktuelle Ownerbelege → repräsentative Handlungs-/Leer-/Fehler-/Datenwarnungsfälle mit Quellenrückkehr fachlich abgenommen, ohne neue Zustandswahrheit. |
| Umfangsentscheidung | Nutzerwahl A am 21.11.2026 autorisiert die dokumentierte UI-Konsolidierung nach Auswahl aus drei Varianten; anschließende ausdrückliche Freigabe des grünen Merges und Auftrag zur PC-Bereitstellung am 22.11.2026. Bestehender fachlicher Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**Abgegrenzter UX3-K-Vertragsnachtrag, 01.11.2026:** Der
[kanonische Hinweisvertrag](../ui/ux-3/README.md) führt die Bestandsinventuren und
fachlichen Ergänzungen aus #314/#315 gemäß der integrierten UX-Koordination zusammen.
[Inventur](../ui/ux-3/inventory.md), [Detailnachweise](../ui/ux-3/detail-inventory.md)
und [Abnahmefälle](../ui/ux-3/test-and-acceptance.md) erhalten die bestehenden
Domainowner, Quellen-, Schreib-, Readback- und Recoverygrenzen. Die
[getrennten Folgeaufträge](../ui/ux-3/integration-and-rollout.md) beginnen später
mit genau einem lesenden Pilot. Der Nutzerauftrag erlaubt Merge bei grünen
erforderlichen Prüfungen und PC-Bereitstellung des konsolidierten Vertrags;
dieser Nachtrag ändert weder den fachlichen Arbeits-/Abnahmestatus noch eine
Produktoberfläche, Finanzberechnung, Handelsregel oder Planfreigabe.

</details>

</details>

<a id="operations-optimization"></a>
<details>
<summary>unnummeriert — Performanceoptimierung</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M11: Performanceoptimierung. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: repositoryweite Qualität/Betrieb, kein neuer FT-Bezug. Lieferziel: A. |
| Arbeitsstatus | Released — einzelne Scheduler-/Build-Verbesserungen; Analysis — messbarer Gesamtleistungsumfang |
| Abgeschlossener Teilumfang | Vorhandene Pacing-/Lane-/Build-Reparaturen abgeschlossen; Performanceoptimierung nicht pauschal ohne Implementierung. |
| Soll / Nicht-Soll | **Soll:** Technische Leistung mit explizitem Szenario und messbarem Ausgangswert verbessern. **Nicht-Soll:** Keine Produktionsmutation, keine Gate-Absenkung und keine Gleichsetzung von Software-Release mit installierter Zielumgebung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung und fachlich/betriebliche Zielentscheidung. |
| Implementierung / Consumer | Public-Pacing statt zusätzlicher Snapshotpause, Lane-/Discovery-Konkurrenzkorrektur und wiederverwendbare Paketschicht in Backend-Dockerfile vorhanden. audit_monitoring_performance liefert Zyklus-/Preisrequest-/Refreshzeiten; keine allgemeine Last-/Ladezeitqualifikation. |
| Test / Commit | [tests/unit/backend/features/market_data/test_refresh_source_modes.py](../../tests/unit/backend/features/market_data/test_refresh_source_modes.py); [tests/unit/backend/features/market_data/test_refresh_lanes.py](../../tests/unit/backend/features/market_data/test_refresh_lanes.py); [tests/unit/backend/tools/test_audit_monitoring_performance.py](../../tests/unit/backend/tools/test_audit_monitoring_performance.py); [tests/unit/backend/test_backend_dependency_install.py](../../tests/unit/backend/test_backend_dependency_install.py) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Begrenzte Pacing-/Recovery-Aufträge entschieden; allgemeine Zielwerte/Lastprofile nicht festgelegt. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | Ein V2-Zyklus von 35,307 s am 19.11.2026 belegt, ohne vorher/nachher Benchmark und ohne allgemeines Leistungs-SLA. |
| Restarbeit / nächste Abhängigkeit | Kein definierter allgemeiner Engpass-/Last-/Zielnachweis → Benutzer erhält messbar ausreichende Reaktions-/Aktualisierungszeit → bestehende Laufzeit-/Frontend-/CI-Owner → repräsentative Last und Ausgangswert festlegen → wiederholbarer Vorher/Nachher-Beleg samt Zielwert und unveränderten Qualitätsgates; Abfragebündelung/Bundleaufteilung nur bei nachgewiesenem Engpass. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**Begrenzung zum Währungsfix vom 28.10.2026:** Abfragebündelung der
Positions-/Quote-Leser und eine mögliche Bundleaufteilung bleiben begründete
Folgearbeiten, weil sie keine Voraussetzung für die fachliche Währungsqualifikation
sind und einen eigenen Last-/Ladezeitnachweis benötigen. Neue Performancefunktionen
und zusätzliche Modellfamilien verbleiben in ihren vorhandenen PB-019-/PB-020-
Einträgen; ihre Fachverträge werden nicht durch diesen Integritätsfix erweitert.

</details>

</details>

<a id="operations-stability"></a>
<details>
<summary>unnummeriert — Stabilität und sichere Betriebsgrenzen</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M11: Stabilität. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: repositoryweite Qualität/Betrieb, kein neuer FT-Bezug. Lieferziel: A. |
| Arbeitsstatus | Observed — kontrollierter Ersatzrelease/gesunde Installation; Released — technische Recovery/Sandbox; Gesamtbetrieb offen |
| Abgeschlossener Teilumfang | Beobachteten Prepare-Abbruch/SQLAlchemy-Buildblocker durch qualifizierten Ersatzrelease und erfolgreichen PC-Übergang geschlossen. Ursprüngliche Indexantwortursache bleibt unbewiesen. |
| Soll / Nicht-Soll | **Soll:** Wiederholbarkeit, Erhalt privater Konfiguration/Daten und nachvollziehbare Fehlerzustände. **Nicht-Soll:** Keine Produktionsmutation, keine Gate-Absenkung und keine Gleichsetzung von Software-Release mit installierter Zielumgebung. |
| Befundklasse / Lückenart | Vorhandene Fähigkeit mit ausdrücklich begrenztem Abschluss und noch fehlender fachlicher/Betriebs-/Umfangsprüfung. **Art der Restarbeit:** Prüfung des weiteren Betriebs-/Wiederherstellungsumfangs. |
| Implementierung / Consumer | Gebundener Python-OCI-Index/SQLAlchemy-Wheel, begrenzte Installerwiederholung, Retry/Replace mit Prüfung von Tag/SHA/Abstammung/Deploymentverträgen, bewahrte Altbelege und unveränderter Launcher. Nichtroot-/Sandbox-/Migration-/Readiness-Gates bleiben. Quellen: backend/Dockerfile, [install_dependencies.py](../../backend/install_dependencies.py); [scripts/retry-linux-update.py](../../scripts/retry-linux-update.py), [trading-workspace.sh](../../scripts/trading-workspace.sh); [.github/workflows/backend.yml](../../.github/workflows/backend.yml). |
| Test / Commit | [tests/unit/backend/test_backend_dependency_install.py](../../tests/unit/backend/test_backend_dependency_install.py); [tests/unit/backend/test_linux_update_recovery.py](../../tests/unit/backend/test_linux_update_recovery.py); [tests/unit/backend/test_linux_launcher.py](../../tests/unit/backend/test_linux_launcher.py); [.github/workflows/backend.yml](../../.github/workflows/backend.yml) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Konkreter Build-/Ersatzauftrag in [#367](https://github.com/burckhju/trading-workspace/pull/367) belegt; keine neu erteilte allgemeine Betriebsfreigabe. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367), Nutzerbeleg 19.11.2026: v1.5.51/254f0bbd… installiert, vier Dienste healthy, Readiness 200/ready, Schema 20261118_0060. Audit 18:13:12 MEZ: V2-Zyklus 18:06:42–18:07:17 MEZ, 35,307 s, running=true, last_error=null; Review und Deadline je 6 bewertet/6 Datenprobleme/0 technische Positionsfehler. Kein eigener PC-Zugriff dieser Prüfung. |
| Restarbeit / nächste Abhängigkeit | Kein umfassender längerer Betriebs-/Restore-Nachweis → Benutzer kann private Konfiguration, Daten und Belege zuverlässig erhalten/wiederherstellen → bestehender Launcher/Recovery/Backup-Owner → identifizierte Sicherung und isoliert beauftragte Restoreumgebung → Restore mit Daten-/Consent-/Belegerhalt und datierten Health-/Schema-/Versionsbelegen qualifiziert; reale Depot-Datenprobleme bleiben separater Datenrest. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="operations-regression"></a>
<details>
<summary>unnummeriert — Regressionstests</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M11: Regressionstests. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: repositoryweite Qualität/Betrieb, kein neuer FT-Bezug. Lieferziel: A. |
| Arbeitsstatus | Released — etablierte Regressionsgates auf geprüftem Main erfüllt |
| Abgeschlossener Teilumfang | Reguläre Main-Gates auf c7db441… / v1.5.52 einschließlich neuer Original-/Datums-/Kalender-/PostgreSQL-Fälle erfolgreich; frühere Produkt- und Docs-CI behalten ihre historischen Commit-/Testmergebindungen. |
| Soll / Nicht-Soll | **Soll:** Etablierte Backend-, Frontend-, PostgreSQL- und Browser-Gates bleiben unverändert. **Nicht-Soll:** Keine Mutation realer Betriebsdaten durch Tests, keine Gate-Absenkung und keine Gleichsetzung von Software-Release mit installierter Zielumgebung. |
| Befundklasse / Lückenart | Belegbar abgeschlossener enger Teilumfang; kein pauschaler Meilensteinabschluss. **Art der Restarbeit:** Laufende Änderungspflege, kein nachweisbarer fehlender Regressionsaufbau. |
| Implementierung / Consumer | Backend-/Frontend-/PostgreSQL-/vier E2E-Jobs, Produktionsimage, Sandbox und echte Docker-PostgreSQL-Recovery sind reguläre Gates. Sources [.github/workflows/backend.yml](../../.github/workflows/backend.yml), [frontend.yml](../../.github/workflows/frontend.yml), [e2e.yml](../../.github/workflows/e2e.yml) und `scripts/check-*.sh` / [run-e2e.sh](../../scripts/run-e2e.sh); kein alter TC-001-Integrationsschritt mehr offen. Der neue frühe Backend-Schritt für gespeicherte Originale, Datumssemantik und Kalender umfasst 88 Fälle inklusive echter PostgreSQL-Upgrades; sie sind Teilmengen der vollständigen Suite. |
| Test / Commit | [.github/workflows/backend.yml](../../.github/workflows/backend.yml); [.github/workflows/frontend.yml](../../.github/workflows/frontend.yml); [.github/workflows/e2e.yml](../../.github/workflows/e2e.yml); .github/tests/version-tag.test.cjs Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Technische qualifizierte Auslieferung, keine fachliche Abnahme des gesamten M0–M11-Zielbilds. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | CI-Wegwerfqualifikation ist echter technischer Nachweis; keine dadurch erzeugte Liveprovider- oder menschliche Abnahme. |
| Restarbeit / nächste Abhängigkeit | Kein offener Regressionsnachweis für den geprüften Produkt-Main c7db441…; dieser Teilumfang und die bisherige #368-Qualifikationsabhängigkeit sind abgeschlossen. Neue Änderungen → weiterhin verlässlich geschützte Integration → bestehende CI-/Ownerjobs → tatsächlicher neuer Head und Testmerge → eigene reguläre Gates genau auf diesem Stand. Die frühere grüne #369-CI auf 84451218…/483e468… gilt nicht für den fortgeschriebenen Dokumentations-Head. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>

<a id="operations-release"></a>
<details>
<summary>unnummeriert — Releasevorbereitung und Softwarestand</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M11: Releasevorbereitung. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: repositoryweite Qualität/Betrieb, kein neuer FT-Bezug. Lieferziel: A. |
| Arbeitsstatus | Released — v1.5.52 am geprüften Main; kein Gesamt-M11-Abschluss. |
| Abgeschlossener Teilumfang | Versionsschnitt, geschützte Integration und automatische Veröffentlichung v1.5.52 abgeschlossen: [#368](https://github.com/burckhju/trading-workspace/pull/368) gemergt am 19.11.2026, 20:16:54 Uhr MEZ; Publisherlog 20:45:01 Uhr MEZ. Die frühere offene Lieferaufgabe dieses Fixes ist erledigt; v1.5.51 und ältere Lieferstände bleiben historisch. |
| Soll / Nicht-Soll | **Soll:** Versionierte Software und nachvollziehbare Release-/CI-Bindung. **Nicht-Soll:** Keine Produktionsmutation, keine Gate-Absenkung und keine Gleichsetzung von Software-Release mit installierter Zielumgebung. |
| Befundklasse / Lückenart | Belegbar abgeschlossener enger Teilumfang; kein pauschaler Meilensteinabschluss. **Art der Restarbeit:** Kein offener Lieferrest des v1.5.52-Schnitts; private Betriebswirkung und spätere Änderungen benötigen eigene Nachweise. |
| Implementierung / Consumer | Fünf Versionswerte synchron 1.5.52; bestehender Publisher bindet den Tag an abgeschlossene reguläre Main-Push-Gates. [.github/workflows/version-tag.yml](../../.github/workflows/version-tag.yml), [VERSION](../../VERSION) und Backend-/Frontendmanifeste; Tag v1.5.52 auf c7db441… im [Nachweisregister](#nachweisregister) erneut geprüft. Der ältere GitHub-Latest-Release-Datensatz bleibt vom Softwaretag getrennt. |
| Test / Commit | .github/tests/version-tag.test.cjs; [.github/workflows/version-tag.yml](../../.github/workflows/version-tag.yml) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Begrenzter Datums-/Originalupgrade-/Kalenderimportumfang und konkrete Lieferfreigabe aus [#368](https://github.com/burckhju/trading-workspace/pull/368) sind belegt; keine neue fachliche Gesamt- oder PC-Betriebsabnahme aus Tag/CI ableiten. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367), Nutzerbeleg 19.11.2026: v1.5.51/254f0bbd… installiert, vier Dienste healthy, Readiness 200/ready, Schema 20261118_0060. Audit 18:13:12 MEZ: V2-Zyklus 18:06:42–18:07:17 MEZ, 35,307 s, running=true, last_error=null; Review und Deadline je 6 bewertet/6 Datenprobleme/0 technische Positionsfehler. Kein eigener PC-Zugriff dieser Prüfung. |
| Restarbeit / nächste Abhängigkeit | Kein offener Integrations- oder Lieferrest für v1.5.52/[#368](https://github.com/burckhju/trading-workspace/pull/368); die Tagveröffentlichung ist abgeschlossen. Separat fehlt die reale Wirkung → nachvollziehbare private Teilabdeckung → bestehender Launcher-/Product-/Monitoringowner → bestätigter PC-Commit und normaler V2-Zyklus → datierter Wirkungsnachweis gemäß [Betriebsabnahme](#operations-installation). Dies ist keine erneute Veröffentlichung desselben Fixes und kein neuer Produktrelease durch den Dokumentationsdiff. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

<details>
<summary>Historische Nachträge – damaliger Umfang, keine aktuelle Handlungsanweisung</summary>

Die nachstehenden Vorbereitungs-, Prüf- und Lieferangaben bleiben als datierte Belege erhalten. Aktuell gelten ausschließlich die Felder oben; zwischenzeitlich erledigte Aufgaben werden nicht erneut beauftragt.

**Liefernachtrag 28.10.2026 — laufende Positionsbewertung:** Die obigen 1.5.5-Angaben
sind historische Basisnachweise. Die neue ausdrückliche Freigabe
**„wenn grün mergen und für den PC bereitstellen“** betrifft den Währungsfix
in [PR #297](https://github.com/burckhju/trading-workspace/pull/297), integriert
als `1f6ca802df25b2d508338ac837fdfb39ac79eca2`. Der unmittelbar vorherige
veröffentlichte Tag `v1.5.29` wurde auf `dc89dfa65758dfc1258a8fab657257f6598b0179`
zurückgelesen. [v1.5.30](../releases/V1.5.30-POSITION-PNL-CURRENCY.md) wird mit
fünf gemeinsam fortgeschriebenen Versionswerten vorbereitet. Bei Anlage dieses
Nachtrags noch kein Veröffentlichungsbeleg für v1.5.30; der zugehörige Release-PR
bindet die neuen PR-/Main-Prüfungen, den Publisher und den tatsächlichen Tag-SHA.
Der bestehende Publisher und gepinnte PC-Updateweg bleiben unverändert.
Reale PC-Installation und menschliche Fachabnahme sind davon getrennt.


**Liefernachtrag 17.11.2026 — Hebeltrader-Teilumfang:** Die ausdrückliche Freigabe
umfasst die Integration der grün geprüften Draftkette und die versionierte
Bereitstellung für den bestehenden kontrollierten PC-Updateweg. #348 bis #353
sind geordnet auf Main `02eb6e1ca87dd8470ff8f17bf59dbfa6f98fc715` integriert.
Der gemeinsame Release-PR bereitet [v1.5.47](../releases/V1.5.47-HEBELTRADER-LOSS-PATH.md)
vor und synchronisiert alle fünf Versionswerte. PR-, Main-, Publisher- und
Tagbelege werden am tatsächlichen Quellstand geführt. Die Softwarebereitstellung
bleibt von der offenen B58-Quellenqualifikation, einer zentralen Regelaktivierung
und dem tatsächlichen Betrieb auf JMBbot getrennt. Bei Anlage dieses Nachtrags
ist noch kein Veröffentlichungs- oder PC-Installationsbeleg behauptet.

</details>

</details>

<a id="operations-installation"></a>
<details>
<summary>unnummeriert — Betriebsnachweis der identifizierten Zielinstallation</summary>

| Nachweisfeld | Einordnung |
|---|---|
| Zuordnung | M11: Betrieb; Ziel A. Bereich/Querschnitt: Querschnitt: technische Qualität/Betrieb. Bestehender Bezug: bestehende Betriebs-/Releaseverantwortung. Lieferziel: A. |
| Arbeitsstatus | Observed — erste P01-V2-Eingänge, Product-/Mappingqualifikation, Wiederanlauf sowie Mehrstunden-/Ursachenreads bleiben abgeschlossen. Implemented/Integrated — Dateievidenz über #385 auf b55579fb… integriert und auf eigenem PR-Head qualifiziert. Blocked — [natürliches Main-Backendgate](#p01-main-ci-blocker-20261203) wegen zweier überholter Havana-Fixtures fehlgeschlagen; Dateievidenz-Contract-/History-/PostgreSQL-Fälle dort bestanden. Der minimale Fixture-/Versionsfolgeschnitt v1.5.60 ist vorbereitet, braucht aber eigene neue PR-/Main-/Tagbelege. PC bleibt belegt auf v1.5.58. Regelmäßige Versorgung und neue PC-Dateievidenz bleiben offen; keine behauptete Lieferreparatur. |
| Abgeschlossener Teilumfang | Vollständiger privater Readback vom 22.11.2026: c7db441…/v1.5.52, Schema0060, vier gesunde Dienste, 30/30 GETs und vollständiges Vierer-Inventar. V2-Ausführung mit 4/4 Datenproblemen in beiden Prüfpfaden belegt. Am 24.11. ist v1.5.54/9a5e59d… separat verifiziert; der enge P02-Collector liefert historischen Gap und aktuellen gespeicherten V2-Entscheid mit Bid. Am 25.11. ist die anschließende v1.5.55-Installation mit Schema0061 und gesunden Diensten im Launcher-/Compose-/Alembic-Auszug belegt. Am 27.11. sind P01-Einheitenimport, Mapping und Auswahl tatsächlich gespeichert; ein regulärer Zyklus erzeugt eine neue, mangels Quote weiterhin gesperrte P01-Bewertung. Kein erneuter P02-Export erforderlich. Der einzelne P01-GET vom 30.11. ist ausgeführt und ausgewertet: gespeicherte V2-BELOW_ENTRY-Eröffnung, danach Wiederverfügbarkeiten und erneute Datenlücke. Der damalige Main 1f90b35…/VERSION1.5.57 wurde getrennt gelesen; keine PC-Installation wurde daraus abgeleitet. Die späteren Wiederanlauf- und Mehrstundenbelege sind im aktuellen Arbeitsstatus und [03.12.-Nachweis](#p01-mehrstunden-20261203) eingeordnet. |
| Soll / Nicht-Soll | **Soll:** JMBbot mit tatsächlich installierter Version/Commit, Schema, Compose-Provenienz, Daten-/Monitoring-/Zustellzuständen und Nachweiszeitpunkt identifizieren. **Nicht-Soll:** Keine Diagnoseanleitung als erfolgreichen Lauf ausgeben; kein Monitoring-Einmallauf, Deployment oder Nachricht. |
| Befundklasse / Lückenart | Installation und datierte Verbraucherbefunde beobachtet; P02-Journalergänzung abgeschlossen. **Art der Restarbeit:** weitere Datenversorgung und gezielte Quellen-/Produktbindung, keine Wiederholung des pauschalen Betriebsnachweises. |
| Implementierung / Consumer | Bestehender Launcher und [activate-indicative-monitoring.py](../../scripts/activate-indicative-monitoring.py) (prepare/apply) liefern zentralen kontrollierten Übergang. Passiver Runtime-Status und die beiden READ ONLY-Statusreader sind vorhanden; Diagnoseanleitung ist kein eigener Lauf. |
| Test / Commit | [tests/unit/backend/test_linux_update_recovery.py](../../tests/unit/backend/test_linux_update_recovery.py); [tests/unit/backend/test_indicative_monitoring_activation.py](../../tests/unit/backend/test_indicative_monitoring_activation.py); [tests/unit/backend/features/position_monitoring/test_indicative_entry_read_migration.py](../../tests/unit/backend/features/position_monitoring/test_indicative_entry_read_migration.py); [tests/integration/backend/database/test_product_deadline_review_postgres.py](../../tests/integration/backend/database/test_product_deadline_review_postgres.py) Aktuelle Ausführung/Commitbindung: [Main-CI im Nachweisregister](#nachweisregister); kein neuer lokaler Anwendungstest. |
| Fachliche Abnahme | Historisch freigegebener PC-Übergang ist laut Nutzerbeleg ausgeführt. Fachliche Depotabdeckung nicht abgenommen. |
| Software-Auslieferung | Im geprüften Main und veröffentlichten Tag v1.5.52 enthalten; konkrete Softwareauslieferung, keine dadurch erteilte Gesamtfachabnahme. |
| Betriebsnachweis | PR [#367](https://github.com/burckhju/trading-workspace/pull/367), Nutzerbeleg 19.11.2026: v1.5.51/254f0bbd… installiert, vier Dienste healthy, Readiness 200/ready, Schema 20261118_0060. Audit 18:13:12 MEZ: V2-Zyklus 18:06:42–18:07:17 MEZ, 35,307 s, running=true, last_error=null; Review und Deadline je 6 bewertet/6 Datenprobleme/0 technische Positionsfehler. Kein eigener PC-Zugriff dieser Prüfung. Historische Ursache-/Liefernachweise aus [#368](https://github.com/burckhju/trading-workspace/pull/368) bleiben erhalten. Neuer [PC-Readback vom 22.11.2026](../reviews/DEPOT_DATA_READBACK_2026-11-22.md): v1.5.52/c7db441…, Schema0060, vier offene Positionen, regulärer V2-Zyklus mit 4/4 Einstands- und 4/4 Fristdatenproblemen bei jeweils null technischen Positionsfehlern. Getrennte Produktende-/Zahlungsrollen beobachtet; exakter Parserhead/Originalupgrade und konkreter Kalenderimport dadurch nicht vollständig nachgewiesen. Frühere Sechser-/Viererbefunde werden nicht über Kennungen hinweg gleichgesetzt. Späterer [P02-Read vom 24.11.2026](../reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md): tatsächliches v1.5.54/9a5e59d…, Schema0060 und vier gesunde Dienste; historischer Timeout konkret, jüngeres `BELOW_ENTRY` mit Bid um 18:21:41 Uhr MEZ. Kein neuer Gesamtzyklus-/Inventar-/Fristnachweis. |
| Restarbeit / nächste Abhängigkeit | Die P01-Original-/Product-/Mapping-, Einzelbewertungs- und Wiederanlaufbelege bleiben abgeschlossen. Die Dateievidenzergänzung ist über #385 integriert; das spätere Main-Liefergate scheitert an [zwei belegbar überholten Havana-Testdaten](#p01-main-ci-blocker-20261203). **Einzige nächste Ausführung:** [den minimalen historischen Fixture-/Versionsfolgeschnitt v1.5.60 mit eigenen neuen PR-/Mainprüfungen qualifizieren und veröffentlichen](#naechster-schnitt). Kein unveränderter Retry, kein alter tzdata-Pin, keine Änderung der Produktionslogik und kein neuer PC-Export. Erst nach tatsächlicher Veröffentlichung wird der zurückgelesene Tagcommit für das bestehende PC-Update übergeben. Bisherige erfolgreiche Prüfungen gelten nicht für den neuen Head; PC bleibt v1.5.58 und regelmäßige Versorgung unabgenommen.  Bestehende Owner, Quellenrechte, Limits, gemeinsame Scans und fachliche Schutzregeln erhalten. |
| Umfangsentscheidung | Bestehender Umfang bleibt erhalten. Offene Nachweise oder Erweiterungen sind keine belegte Verschiebung oder Entfernung ursprünglicher Zusagen. |

</details>





<a id="naechster-schnitt"></a>
## Einziger nächster Arbeitsauftrag — P01 für V2 versorgen

**Ziel und erwartete Verbesserung:** P01 über den bestehenden gettex-Pfad
regelmäßig mit verwendbaren V2-Eingängen versorgen. Die erste Teilabnahme ist
[am 30.11. direkt erreicht](#p01-erfolgs-fehlerread-20261130): drei gespeicherte
BELOW_ENTRY-Bewertungen mit verwendeten Quellen-/Sitzungs-/Einheitenbelegen.
Der [spätere GET vom 02.12.](#p01-wiederanlauf-erfolg-20261202) schließt
zusätzlich die Wiederanlauf-/Preiserholungsabnahme mit neuen gespeicherten
Preis-/Quellen-/Sitzungsbelegen nach Start. Der
[Mehrstundenread vom 03.12.](#p01-mehrstunden-20261203) ist inzwischen
ausgeführt: neue auswertbare BELOW_ENTRY-Bewertung, positiver EUR-Bid mit
638,167974 s Quellenalter bei Bewertung und 55 Sitzungen exakt am
Quellenereignis. Gleichzeitig sind 37 zusätzliche Reviews und neun neue
Datenlückenepisoden belegt. Acht weitere Episoden nach der separat
betrachteten Nacht-/Morgenphase verhindern die Abnahme regelmäßiger
Versorgung. Der Wiederanlauferfolg bleibt geschlossen. Zwei konkret
reproduzierte Fehlerpfadgrenzen sind nach eigener grüner PR-/Main-CI über
#383 integriert und als v1.5.58 veröffentlicht; die
[PC-Installation](#p01-pc-installation-20261130) ist bestätigt.
Der [enge Ursachenread vom 03.12., 21:44 Uhr](#p01-ursachenread-20261203) ist
inzwischen ebenfalls ausgeführt: 50 gebundene Einzelsamples, getrenntes
177-Slot-Aggregat, konkrete Fehler-/Cache-/Erholungsbezüge für drei jüngste
Lücken und neuer gespeicherter BELOW_ENTRY-Verbraucher mit 55 Sitzungen.
Die dadurch belegte Dateievidenzlücke ist inzwischen im vorhandenen
Scan-/Cache-/Historypfad [auf eigenem PR-Head qualifiziert und über #385
integriert](#p01-auslieferung-20261203). Der Scope bleibt zusätzliche
Diagnosemetadaten bei unveränderten Preisen, Fristen, Limits und Abläufen.
Das spätere Main-Backendgate ist wegen [zweier überholter Havana-Fixtures](#p01-main-ci-blocker-20261203)
fehlgeschlagen; Frontend und alle vier E2E-Jobs sind auf dem damaligen Main
abgeschlossen. Der Publisher hat v1.5.59 nicht veröffentlicht.
**Genau nächste Ausführung:** den minimalen Folgeschnitt **v1.5.60** mit
historischem Testdatum **01.11.2020** statt der aufgehobenen 2026-Mehrdeutigkeit
in zwei Testdatensätzen qualifizieren und veröffentlichen. Assertions,
Produktionslogik, Dateievidenz und Fachregeln bleiben unverändert. Neue
PR-/Main-/Tagnachweise sind erforderlich; kein unveränderter Retry oder
veralteter tzdata-Pin. Erst danach folgt die gepinnte PC-Übergabe. Noch kein
neuer PC-Befehl, kein pauschaler Export und keine behauptete Versorgungsreparatur.

**Abgeschlossener Fortschritt:** P01/P03/P04 sind am 24.11. gelesen und
zugeordnet. Damals fehlende Routen und Auswahlkandidaten sind belegt;
KID-Beschaffung ist erfolgreich. P01/P03 haben einen nutzbaren
V2-Referenzkalenderpfad. Die damals fehlende P01-Preiseinheit ist inzwischen
separat ergänzt und angewendet; P03 wird durch diesen P01-Read nicht neu
bewertet. P04 hat zusätzliche
Identitäts-/Kalenderlücken. Die isolierte gettex-Dateiprobe enthält P01,
P03/P04 nicht in diesem Fenster. Das freigegebene P01-KID ist bytegleich zum
PC-Original geprüft: Es enthält die Einheit tatsächlich nicht, deshalb kein
Parserfix. Das aktuelle gettex-Regelwerk liefert einen geeigneten ergänzenden
Belegweg für eine ausdrücklich listinggebundene aktuelle Einheit.
[Belege und exakte Grenzen](../reviews/DEPOT_SOURCE_COVERAGE_READBACK_2026-11-24.md).
Keine erneute unveränderte Sammlung gehört zum nächsten Schritt.

**Betroffene Daten und Regeln:** P01-Produkt-/MUND-Listing-/EUR-Bindung,
validiertes Mapping und Quellenauswahl, positiver Bid mit unveränderter
Originalquellenzeit und Empfangszeit, dokumentierte aktuelle Preiseinheit,
vorhandene Ausführungs-/Restmengenbasis und Sitzungszählung. Verbraucher
ist `indicative-entry-review-v2`, Quellenmodus `DELAYED_SOURCE_BID`.
B04/B57/B58, Produktfristen und B06 bleiben getrennte Anforderungen.

**Vorhandene Komponenten und konkrete Arbeit in diesem einen Schnitt:**

1. **Originalpaket am 25.11. qualifiziert:** Das
   [implementierte aktuelle Listing-Einheitenpaket](../reviews/P01_LISTING_UNIT_IMPLEMENTATION_2026-11-24.md)
   ist mit den drei Nutzer-PDFs und dem BSW-Original vervollständigt.
   Originalbytes, Hashes, Fassungen und Fundstellen sind geprüft; die
   feste Regelpaketversion ist [hinterlegt](../reviews/GETTEX_LISTING_UNIT_ORIGINALS_2026-11-25.md).
   Der bestehende neue lokale
   Import prüft die vollständige gzip-Datei und gewinnt daraus den begrenzten
   Zielnachweis; ein frei behaupteter Hash ist ausgeschlossen. Migration0061
   verwendet eine eigene Product-Tabelle mit Listing-Revisionskette statt
   zusätzlicher KID-Dokumentart. Product-Reader und V2 übergeben getrennte
   KID-/Einheitenprovenienz und die tatsächliche `saved.route` bereits.
   Die [Lieferung v1.5.55 ist veröffentlicht](#p01-auslieferung-20261125):
   vorhandener Launcher, fünf Versionswerte und erfolgreiche eigene Release-Head-/Main-Gates.
   Die anschließende [PC-Installation](#p01-pc-installation-20261125) ist mit
   passendem Commit, Schema0061, vier gesunden Diensten und ready belegt.
   Quellenstand, Datenbankmigration und reguläre CI sind vor Lieferung qualifiziert;
   Parser v2, KID-Fakten, Frischegrenzen und historische Kontinuitätsannahme
   bleiben unverändert.
2. Der [enge archivgebundene P01-Ownerread vom 27.11.](#p01-ownerread-20261127)
   ist ausgeführt: aktuelle Position, Produkt-, Terms-, KID- und Listingrevisionen
   sind gebunden. Die damals fehlende Product-Referenz wurde nach erneuter
   Bindungsprüfung über `WarrantService.add_listing` tatsächlich ergänzt.
   Der anschließende [Listing-/Mappinglauf](#p01-listing-mapping-20261127)
   belegt genau ein passendes aktives MUND/EUR-Listing und die echte
   `configure_gettex_warrant`-Vorschau mit `CREATE_MAPPING`, `applied=false`.
   Seine tatsächliche Listing-ID ist privat übergeben; keine erneute Anlage.
3. **Tatsächlich ausgeführt:** Die vorhandene
   `app.tools.import_listing_unit_originals` liefert am 27.11. nach frischem
   Product-/Terms-/Listing-/KID-Read den echten
   [datenbankgebundenen Preview](#p01-originalpreview-20261127): alle vier
   Regeloriginale PIN_MATCH, vollständige lokale gettex-Datei qualifiziert,
   Exitcode 0, READY_TO_IMPORT und konkreter `preview_fingerprint`.
   Alle fünf Dateien sind im Backend regulär lesbar und bytegleich zum Host.
   Die frühere PDF-Zugriffslücke ist geschlossen; keine erneute Dateisuche.
4. **Tatsächlich angewendet:** Der [PC-Anwendungslauf](#p01-anwendung-20261127)
   bestätigt Product-Einheitenrevision 1 mit genau dem geprüften Request,
   ein aktives validiertes Mapping und die eindeutige MUND/EUR-Auswahl über
   `PositionQuoteSourceSelector`. Der Product-Readback liefert in allen 40
   Beobachtungen AVAILABLE mit getrennter KID-/Einheitenrevision.
   Regulärer Refresh, gemeinsamer Dateicache, Backoff und gespeicherte
   Quoteweitergabe bleiben die vorhandenen Pfade; kein erneuter Apply.
   Die beobachtete Datei umfasst rund 657 MB. Der regelmäßige Abruf muss
   mit Bandbreite, Zeit- und Speichergrenzen des PCs vereinbar sein;
   keine eigene tägliche technische Handarbeit als Dauerlösung.
5. **Historischer Verbraucher-/Fehlerread abgeschlossen; enger Fix als v1.5.58 veröffentlicht und auf dem PC installiert:**
   Der [14:19-Read](#p01-erfolgs-fehlerread-20261130) belegt drei gespeicherte
   V2-BELOW_ENTRY-Bewertungen einschließlich Product-/KID-/Einheitenrevisionen,
   frischer positiver Bids und jeweils 52 zum Quellenereignis passenden Sitzungen.
   Im damaligen 14:19-Read ist wieder eine zu alte Quote mit Refreshfehler gespeichert. Exaktes
   P01-Journal und Samples sind vollständig im begrenzten neuen Fenster gelesen;
   fehlende Quotes, Ask-Fehler und Gzip-Fehler werden nicht vermischt.
   Der [v1.5.58-Fehlerpfadfix](../releases/V1.5.58-GETTEX-ARCHIVE-RECOVERY.md)
   ist nach eigener vollständiger grüner PR-/Main-CI über #383 integriert
   und automatisch veröffentlicht; [Head-/Testmerge-/Main-/Tag-Nachweise
   und konkreter Updatebefehl](#p01-auslieferung-20261130) sind gebunden.
   Die anschließende [PC-Installation](#p01-pc-installation-20261130) ist mit
   passendem Commit, vier gesunden Diensten und ready bestätigt.
   Der frühe [Anlaufread](#p01-anlaufread-20261202) und der spätere
   [Erfolgsread](#p01-wiederanlauf-erfolg-20261202) sind ausgeführt. Letzterer
   bestätigt neue gespeicherte Preiserholung nach demselben Start mit allen
   hierfür erforderlichen Preis-/Quellen-/Sitzungsbelegen.
   Der [Mehrstundenread vom 03.12.](#p01-mehrstunden-20261203) ist ebenfalls
   ausgewertet: neue auswertbare Speicherung, aber konkrete wiederholte
   Tageslücken; Nacht-/Morgenphase und 09–12-Uhr-Fenster sind getrennt.
   Der [gebündelte Ursachenread um 21:44 Uhr](#p01-ursachenread-20261203)
   ist abgeschlossen. Er enthält aktuelle NO_QUOTE-/HIT-, Throttle-, Ask-,
   Timeout- und Netzwerkbefunde sowie passende Wiederkehrquotes. Die
   ursprünglichen Datei-/Scanbelege fehlen; ein NO_QUOTE-Sample beweist
   keine Abwesenheit des Produkts in einer konkret qualifizierten Datei.
   **Integriert und neu PR-qualifiziert:** Der [Dateievidenzschnitt
   v1.5.59](#p01-auslieferung-20261203) erhält die tatsächliche Datei-/Scanbindung
   bis zur vorhandenen Quotehistory, auch bei einem leeren Zielbefund.
   Kandidatenzählung bleibt auf die bestehende Präfixregel beschränkt;
   historische/unvollständige Belege erfinden keinen Vollscan oder Ausschluss.
   Keine zusätzliche Beschaffung, keine Migration oder Änderung der
   Quote-/Frische-/Cache-/Throttle-/Schedulerregeln. Neue PR-Gates und
   tatsächlicher Testmerge sind abgeschlossen; alte CI wurde nicht übertragen.
   Das Main-Backendgate ist später wegen zwei bestehenden Zeitzonenfixtures
   fehlgeschlagen. [Runner-Manifeste, IANA-Regeländerung und isolierte
   Reproduktion](#p01-main-ci-blocker-20261203) belegen die überholte Annahme.
   **Genau nächste Ausführung:** zwei Datensätze auf den historischen
   01.11.2020 umstellen und den [Folgeschnitt v1.5.60](../releases/V1.5.60-HISTORICAL-PERIOD-FIXTURES.md)
   mit eigenen neuen PR-/Maingates qualifizieren und veröffentlichen.
   Assertions, Produktionscode, Dateievidenz und Workflows bleiben unverändert;
   keine zusätzliche Abhängigkeit oder alte Zeitzonenpinning-Regel. Erst nach
   zurückgelesenem neuen Tag folgt der bestehende gepinnte PC-Updateweg.
   Kein alter Diagnosehelfer auf dem neuen Release, kein Gesamtexport oder Apply.
   Der Dateievidenzpfad belegt keine behobenen Quellenausfälle; PC-Anwendung
   und reguläre Versorgung bleiben separat nachzuweisen.

**Benötigter Zugang / konkrete Entscheidung:** Der P01-KID-Lesezugang ist
freigegeben und genutzt. Der erfolgreiche
[PC-Originalpreview](#p01-originalpreview-20261127) belegt jetzt sämtliche
vier lokalen Regeloriginale und die vollständige historische gettex-Datei,
ihre passenden Hashes, Integrität und P01-/MUND-/EUR-Mitgliedschaft.
Die aktuelle KID-Revision und die tatsächliche Listing-ID sind frisch gebunden.
Request, Reviewzeitpunkt, Datei- und Ownerbindungen sowie Previewfingerprint
liegen privat vor. Die folgende [Anwendung](#p01-anwendung-20261127) ist
tatsächlich ausgeführt und zurückgelesen; der Product-Import ist geschlossen.
Ein eigener interaktiver PC-/DB-Zugang fehlt. Der Nutzer hat sowohl den
V2-GET als auch den engen gespeicherten Erfolgs-/Fehlerread am 30.11. tatsächlich
ausgeführt. Diese historischen Nachweise sind abgeschlossen. Vorhandene
Freigabe: bei grüner Prüfung mergen und für den PC bereitstellen. Der jetzt veröffentlichte
Versionsschnitt benötigt weder neue Quellenzustimmung noch kostenpflichtige Beschaffung.
Die tatsächliche Installation ist durch den datierten Nutzerstatus bestätigt;
die frische Verbraucherwirkung nach Backendstart ist durch den 22:04-Read
vom 02.12. bestätigt. Der Mehrstundenread vom 03.12. liegt vor und ist
ausgewertet. Der anschließende enge Ursachenread liegt ebenfalls tatsächlich vom PC
vor. Die vorhandenen GETs liefern seine gebundenen Samples und Runtime;
ein weiterer pauschaler Export ist nicht erforderlich. Der neue
Dateievidenzschnitt ist nach eigener grüner PR-Qualifikation bereits
integriert. Er braucht keine zusätzliche Quellenfreigabe oder Beschaffung;
die vorhandene Autorisierung zur PC-Bereitstellung gilt. Das natürliche Main-Backendgate ist anschließend an zwei überholten
Testdaten gescheitert. Der eng begrenzte historische Fixture-Fix und der
Folgeschnitt v1.5.60 brauchen eigene erfolgreiche PR-/Maingates und einen
zurückgelesenen neuen Tagcommit. Erst dann wird dieser für den bestehenden
Updateweg übergeben; bisher ist kein neuer PC-Schritt auszuführen.
Ein eigener PC-Zugang fehlt weiterhin. Spätere Installation und Wirkung
werden nicht aus der Implementierung oder Versionserhöhung abgeleitet.
Der Nutzerstatus beweist keine ununterbrochene Hostaktivität. Historische
Archive, KIDs und Regel-PDFs werden für diesen Diagnoseanschluss nicht erneut benötigt.
Der [vorhandene Ablauf](../reviews/GETTEX_LISTING_UNIT_ORIGINALS_2026-11-25.md#5-vorbereitete-p01-import--und-mappingvorschau)
verwendet die bestehenden Owner und Commands. Listinganlage, beide konkreten
Vorschauen und die ursprünglich autorisierte Product-/Mappinganwendung samt
Quellenauswahl sind abgeschlossen. Dafür ist keine Wiederholung erforderlich.
Bestehende gettex-Aktivierung und technische Privatnutzungs-
bestätigung sind datiert belegt; aktuelle Einstellungen, Downloadgrenzen,
Cache und Taktung erhalten und eng prüfen. Keine pauschale neue Providerfreigabe,
kein bezahlter Ersatzanbieter und kein unveränderter Gesamtdiagnoseexport
sind aus der jetzt geschlossenen Dokumentlücke abzuleiten.

**Überprüfbare Abnahmekriterien:**

- Product-Evidenz für P01 enthält eine aus den gebundenen Originalen belegte
  Einheit `CURRENCY_PER_WARRANT`, passende EUR-/Produkt-/Basiswert-/Terms-
  und Listingbindung sowie `AVAILABLE`. Ergänzende Einheitenrevision und
  KID-Revision sind getrennt nachvollziehbar und gemeinsam fingerprintgebunden.
  Die Qualität bleibt `CURRENT_UNIT_HISTORY_ASSUMED`; das KID bleibt bytegleich
  und weiterhin ohne extrahierte Einheit. Fremdlisting, Währungs-/Termswechsel,
  beschädigte Originale oder widersprüchliche Belege bleiben gesperrt.
- Genau eine passende aktive P01-MUND-Route ist belegt, validiert und ausgewählt.
  Vorhandene widersprüchliche oder mehrdeutige Listings werden nicht geraten
  beziehungsweise automatisch überschrieben.
- Der tatsächliche V2-Verbraucher erhält einen positiven Bid und
  `source_quote_at` mit **0 bis einschließlich 1800 s** Alter, nicht künftig;
  Empfang bleibt separat. Produktmaßstab und mindestens 20 abgeschlossene
  Basiswertsitzungen passen zum Quellenereignis im freigegebenen V2-Modus.
- Eine neue gespeicherte Bewertung ist fachlich auswertbar, oder jedes noch
  sperrende Pflichtfeld mit konkretem Quellen-/Zugangsgrund dokumentiert.
  Alte Probedaten, technische Transporterfolge oder pauschale Erfolgsflags
  ersetzen diesen Nachweis nicht. Die heutige historische Datei wird nicht
  als aktuelle Quote importiert.
- Automatischer Wiederanlauf und Ausfall-/Alterserkennung bleiben beim
  vorhandenen Owner; keine dauerhafte tägliche manuelle technische Pflege.
  B58-Original-BID-Zeit/Status, historische Strenge, Fristen und B06 werden
  durch diesen begrenzten V2-Schritt nicht als erfüllt ausgegeben.
- Öffentliche Belege enthalten nur erforderliche technische Zusammenfassungen;
  Depotwerte, Kennungen, individuelle Produkt-URLs und Originaldaten bleiben privat.

**Arbeitsstatus:** Observed — Quellenkandidatenread, konkrete historische
P01-gettex-Quellendeckung und abgeschlossene P01-KID-Ursachenprüfung;
Implemented — ergänzender aktueller Listing-Einheitenbeleg mit Product-Import,
passivem Reader, Migration0061 und V2-Routenanschluss; am 25.11. alle vier
echten Regeloriginale qualifiziert und fest hinterlegt. Released — v1.5.55 ist
nach eigener grüner PR-/Main-CI auf dem belegten Tagcommit veröffentlicht.
Observed — anschließende PC-Installation auf demselben Commit, Schema0061,
vier gesunde Dienste und ready im Nutzerbeleg vom 25.11.
Observed — vollständiger archivgebundener P01-Ownerread vom 27.11.; konkrete
damals fehlende MUND-Listingreferenz, aktuelle Einstellungen und neuer gespeicherter,
weiterhin nicht auswertbarer V2-Entscheid belegt. Observed — anschließende
MUND/EUR-Listinganlage über Product und echte Mappingvorschau mit CREATE_MAPPING,
applied=false am selben Tag. Observed — anschließender erfolgreicher
Originalpreview nach Bereitstellung aller vier Regelkopien: vollständiger
gettex-Scan, aktuelle DB-Bindungen, READY_TO_IMPORT und echter Fingerprint.
Observed — anschließend Product-Einheitenrevision 1, validiertes Mapping und
eindeutige P01-Quellenauswahl tatsächlich gespeichert; Product liefert AVAILABLE.
Observed — neue reguläre V2-Bewertung gespeichert, weiterhin UNAVAILABLE wegen
fehlender aktueller Quote. Der nachfolgende Quotehistory-Read belegt 11 leere
HIT-Samples und sieben Batch-Empfangszeiten; diese Diagnoselücke ist geschlossen.
Observed — frühere positive Tagesquote mit fehlerfreiem nativen Parser,
aber für die späteren PC-/Verbraucherzeitpunkte außerhalb der Frischegrenze.
Observed — drei gespeicherte P01-V2-BELOW_ENTRY-Bewertungen am 30.11. mit
vollständigen verwendeten Revisions-, Quellen- und Sitzungsbelegen direkt
bestätigt. Im damaligen anschließenden Read vom 30.11. bleibt der Zustand
UNAVAILABLE durch zu alte Quote und Refreshfehler. Technischer Wiederanlauf
auf v1.5.57 ist damals belegt, erfolgreiche frische Versorgung danach noch
nicht. Released — zwei eng
reproduzierte Fehlerpfadkorrekturen mit eigener grüner PR-/Main-CI über #383
integriert und als v1.5.58 veröffentlicht; Tag direkt zurückgelesen.
Observed — anschließende PC-Installation mit passendem Commit, vier gesunden
Diensten und ready im Nutzerstatus bestätigt. Observed — früher GET vom
02.12. in der Anlaufphase, danach im 22:04-Read Backend healthy und neuer
vollständig geprüfter gespeicherter P01-V2-Erfolgsverbraucher nach Start.
Wiederanlauf und Preiserholung sind geschlossen. Observed — der
Mehrstundenread vom 03.12. enthält eine neue auswertbare Speicherung mit
frischem positivem EUR-Bid und 55 Sitzungen, 37 zusätzliche Reviews und
neun neue, inzwischen geschlossene Datenlückenepisoden. Die Episodenliste
ist vollständig; die acht weiteren Episoden nach der Nacht-/Morgenphase
verhindern die Abnahme regelmäßiger Versorgung. Observed — der anschließende
enge Ursachenread ist ausgeführt, die 50 Einzelsamples und das getrennte
177-Slot-Aggregat sind ausgewertet; die drei jüngsten Lücken sind mit
konkreten Quellenbefunden zeitlich verbunden. Analysis — fehlende genaue
Datei-/Scanprovenienz ist der jetzt belegte Implementierungsanlass beim
bestehenden Owner. Implemented/Integrated — der ergänzende v1.5.59-
Diagnoseschnitt ist auf dem neuen PR-Head vollständig qualifiziert und über
#385 integriert. Blocked — Main-Backendlauf wegen zweier überholter
Havana-Fixtures fehlgeschlagen; Dateievidenzfälle dort bestanden. Minimaler
historischer Fixture-/Versionsfolgeschnitt v1.5.60 vorbereitet, eigene neue
PR-/Mainqualifikation, Tagveröffentlichung und PC-Wirkung weiterhin unbelegt. Der vorhandene Product-/Mapping-/Einzelbewertungsauftrag
wird nicht erneut ausgeführt.
Die reine Collectorfertigstellung ist abgeschlossen. Zuständige Owner bleiben
Product, Market Data und Position Monitoring; kein neuer Regelumfang wird freigegeben.

<details>
<summary>Abgeschlossener enger P02-Auftrag vom 22.–24.11.2026</summary>

<a id="p02-auftrag-20261122"></a>
### Historischer Auftrag — P02-Versorgungsunterbrechung auflösen

**Abschlussstand 24.11.:** Gebundener Journal-/Assessmentread liegt vor;
`JPMORGAN_SNAPSHOT_TIMEOUT` und der davon zu trennende ältere fehlende Bid
sind konkret dokumentiert. Ein jüngerer gespeicherter V2-Entscheid mit Bid
ist auf v1.5.54 beobachtet. Der Resolver-/Diagnosefix ist im offenen PR
implementiert und auf 41a0cf80… durch die vier regulären CI-Läufe qualifiziert,
aber nicht auf dem PC installiert. Die ursprüngliche Rohpreisleere und die
unterliegende Netzwerk-/Streamursache bleiben aus dem Paket nicht weiter
auflösbar; daraus folgt kein belegter zusätzlicher Adapterfix. Die folgende
Auftragsfassung bewahrt den damaligen Stand, keine erneute Exportaufforderung.

**Ziel und erwartete Verbesserung:** Die tatsächliche Ursache hinter
`REVIEW_BID_MISSING` und `REVIEW_PRICE_SUPPLY_INTERRUPTED` für die einzige
bestätigte Kursroute eindeutig feststellen und den spezifischen Fehler
bis zum Verbraucher erhalten. Damit verbessert sich mindestens die
Ursachenklärung für eine der vier Positionen. Eine V2-Abdeckung von 1/4
ist zusätzlich möglich, wenn ein tatsächlich passender neuer Bid ankommt;
sie wird nicht durch eine reine Codeänderung zugesichert.

**Betroffene Daten/Regeln:** die vorhandene bestätigte P02-/JPMorgan-Route,
aktuelle gespeicherte Quote, `latest_gap`/`latest_capture`, die ursprünglichen
`IndicativeEntryAssessmentModel.inputs.status_observations`, spezifischer
Abruffehler, Retention und Zeitqualität. Verbraucher ist die freigegebene
indikative Einstandsprüfung V2; B58-Originalzeit/Instrumentstatus und
B06-/Produktfristlücken bleiben eigenständige Voraussetzungen.

**Bestehende Zuständigkeit:** Market Data / Position Monitoring. Vorhandene
`RiskMarketDataReader.saved_quote`, `MarketStatusReader.read`,
`latest_indicative_assessment`, `RetainedWarrantQuoteProvider`,
`position_monitoring/service/quote_sources.py` und JPMorgan-Adapter nutzen.
Der [Readbacknachweis](../reviews/DEPOT_DATA_READBACK_2026-11-22.md#3-p02-vollständige-vorhandene-kette-und-verbleibende-informationslücke)
belegt die vollständige Kette und die konkrete Informationslücke.

**Konkrete Arbeit in diesem einen Schnitt:**

1. Einmalig nur die bestehende P02-Bindung in einer ausdrücklich
   `REPEATABLE READ READ ONLY`-Transaktion mit `autoflush=False` lesen:
   gespeicherter Quote, aktueller Gap/Capture und damalige Assessmentinputs.
   Grund, Identitätsübereinstimmung, Ereignis-/Empfangs-/Erfassungs- und
   Bewertungszeit privat sichern; Rollback. Es erfolgt kein Provider-I/O
   und kein Regellauf. Ein Wiederholen des unveränderten Gesamtcollectors
   reicht nicht, weil dessen GETs das Journalfeld nicht exponieren.
2. Den Resolverzweig für `INSUFFICIENT` so korrigieren, dass ein fehlender
   Bid und ein spezifischer `refresh_error`/Retentionkontext erhalten bleiben
   und nicht durch `QUOTE_TIMESTAMP_UNKNOWN_INDICATIVE_ANALYSIS_ONLY`
   verdeckt werden. Zeitqualität bleibt ein gesonderter Befund. Keine
   Originalzeit aus Empfang ableiten, keine Qualitätsgrenze lockern.
3. Nur eine durch den Original-/Journalbefund belegte technische Ursache
   auf derselben vorhandenen Route beheben. Ist stattdessen kein Preis
   angeboten oder ein anderer Zugang erforderlich, genau diesen Befund
   und den begrenzten Beschaffungs-/Entscheidungsbedarf ausweisen.
   Eine spätere reguläre Beobachtung am vorhandenen Verbraucher nachlesen;
   keine automatische Provider-/Scope-Aktivierung daraus ableiten.

**Bereitgestellter Fortschritt:** Schritt2 ist als enger Resolver-/API-Fix
implementiert und durch Fail-before-Regression sowie lokale Prüfungen
qualifiziert. Für Schritt1 steht derselbe eigenständige
[Collector](../../scripts/collect-depot-data-supply.py) im
[gezielten Modus](../technical/ISSUER_MONITORING_OPERATIONS.md#gezielter-p02-journalread)
bereit. Das alte vollständige Archiv wird als Identitätsreferenz gelesen;
der neue Export enthält keine erneute Gesamtsammlung. Aktuelle und damals
verwendete Fakten werden getrennt geliefert. Die Einzelbelege und
Prüfgrenzen stehen im [Nachtrag](../reviews/DEPOT_DATA_READBACK_2026-11-22.md#p02-fortsetzung-20261122).

**Benötigter Zugang / Entscheidung:** Für Schritt1 genügt der vorhandene
lokale Backend-/DB-Lesezugang, derselbe Installationsbenutzer und die private
Bindung aus dem gelieferten Paket. Hier besteht kein interaktiver PC-Zugang;
deshalb ist genau dieser enge einmalige Ownerexport noch erforderlich.
Keine neue Quelle und keine kostenpflichtige Beschaffung sind dafür nötig.
Ein zusätzlicher Direktstream oder Ersatzprovider benötigt nur dann eine
konkret vorbereitete Zugangs-/Nutzungsentscheidung, wenn die gespeicherten
Fakten ihn erforderlich machen; bestehende Freigaben bleiben erhalten.

**Überprüfbare Abnahmekriterien:**

- P02 hat einen exakt gebundenen konkreten Fehler-/Quellleerebefund samt
  Zeitbezug; aktueller Journalstand und frühere Assessmentgrundlage werden
  nicht vermischt. Andere Produkte/Jobs dienen nicht als Ersatzbeleg.
- Ein gezielter synthetischer Test für fehlenden Bid plus Retentionfehler
  zeigt die erhaltene spezifische Ursache und separat unbekannte
  Originalzeit; vorhandene Provider-/V2-Verträge bleiben unverändert.
- Die folgende normale Verbraucherbeobachtung belegt entweder einen
  positiven identitäts-/einheits-/währungsgleichen Bid mit tatsächlichem
  Empfangsalter **≤300 s**, ohne wirksame neue Versorgungslücke und mit
  passendem V2-Ergebnis, oder den eindeutigen verbleibenden Quell-/
  Zugangsfehler. Ein Runnerstart, HTTP-200, neue Receiptzeit oder pauschaler
  Timestampcode genügt nicht. Strenge B58-Abdeckung wird separat bewertet.
- Öffentlicher Befund bleibt technisch/pseudonymisiert; private Preise,
  Holdings, Identitäten, Originale und Zugangsdaten bleiben geschützt.

**Arbeitsstatus:** Analysis für die tatsächliche Versorgungsursache —
Gesamtreadback ausgewertet; Resolverkorrektur und enger Lesehelfer
implementiert und lokal qualifiziert. **Jetzt genau erforderlich:** den
gezielten Modus einmal auf dem bestehenden PC gegen das bereits gelieferte
Archiv ausführen und sein privates Ergebnis auswerten. Der konkrete
Journalgrund, eine daraus begründete Quellenkorrektur und die tatsächliche
Verbraucherwirkung sind weiterhin nicht beobachtet. Keine zusätzliche
Regel- oder Providerfreigabe aus dem Codefortschritt ableiten.

</details>

<details>
<summary>Erledigter Gesamtreadback: damaliger Auftrag und Abnahmekriterien</summary>

Die folgende Fassung erhält den am 20./21.11. vorbereiteten Diagnoseschnitt.
Der private Verbraucherexport und seine vierteilige Ursachenmatrix liegen
seit dem 22.11. vor. Originalupgrade-/Kalenderimport-Detailabnahme und der
konkrete P02-Gap sind als verbleibende Teilbelege ausdrücklich abgegrenzt;
daraus entsteht kein zweiter paralleler aktueller Auftrag.

<a id="depotdiagnose-auftrag-20261121"></a>
### Historischer Diagnoseschnitt vom 20./21.11.2026 — am 22.11. ausgewertet

**Ziel:** Einen vollständigen privaten, ausschließlich lesenden
Verbraucherbefund des tatsächlich installierten PC-Stands erstellen.
Die erwartete Verbesserung ist die eindeutige Ursachenklärung für jede
aktuelle offene Position und Regel, einschließlich der noch unbelegten
v1.5.52-Wirkung. Es wird keine erfundene Zahl künftig auswertbarer Positionen
versprochen.

**Betroffene Daten/Regeln:** effektive Ausführungs-/Währungsbasis,
Produkt-/Basiswert-/Listingbindung, gespeicherter Bid mit Zeitqualität,
historischer Maßstab, Kalender, Produktende/letzter Handelstag/Exitwahl,
Ziel-/Basiswerteinstiegsevidenz sowie persistierte Episoden.
V2-Einstand und V2-Frist, B04/B57/B58 und B06-Eingänge getrennt auswerten.

**Vorhandene Komponenten und konkrete Arbeit:** Die
[Betriebsanleitung mit einzelnem Collector](../technical/ISSUER_MONITORING_OPERATIONS.md#lesende-depot-datenversorgungsdiagnose)
verwendet `market-data/positions/quote-coverage` als vollständiges
Inventar und die bestehenden passiven Monitoring-/Trade-Position-Reader.
Runtime und Inventar vor/nach der Sammlung lesen; persönliche Werte im
privaten Diagnoseverzeichnis belassen. Gespeicherte Bewertungen,
`latest_assessment.reasons`, Erwerbsversuche und aktive Episoden
mit der jeweiligen wirtschaftlichen/Quellenbasis verbinden. Für jede
Blockade den zuständigen bestehenden Owner und die konkrete Korrektur
oder fehlende Beschaffung eintragen. Anschließend nur aggregierte
technische Befunde im Versorgungsnachweis und diese Statusfelder
aktualisieren. Kein neuer Runner, API-Endpunkt, Provideradapter oder
Produktivimport ist für diesen Diagnoseschnitt nötig.

**Benötigter Zugang / gebündelte fehlende Information:** einmalige
Ausführung von `collect-depot-data-supply.py` auf der bestehenden Installation
und Bereitstellung seines privaten `.tar.gz`-Pakets beziehungsweise ein
bereits vorhandener gleichwertiger lesender Befund. Kein neues
Providerkonto und keine Geheimnisse erforderlich. Für die nachfolgende
Brokerbewertung genügt ergänzend der tatsächliche Brokername und die
Angabe eines bereits erlaubten Lesezugangs. Fehlende persönliche
Exitentscheidungen und kostenpflichtige Quellen werden anhand der
Matrix konkret vorbereitet, nicht automatisch aktiviert.

### Ausgangsstand und Priorität

Der Produktdatums-Fix aus [PR #368](https://github.com/burckhju/trading-workspace/pull/368) ist qualifiziert, integriert und als [v1.5.52](https://github.com/burckhju/trading-workspace/tree/v1.5.52) auf `c7db441de36297a98d47cdf28c64b4e5d9994692` veröffentlicht. Merge: **19.11.2026, 20:16:54 Uhr MEZ**; Veröffentlichung: **20:45 Uhr MEZ**. Die [Liefernotiz](../releases/V1.5.52-PRODUCT-DATE-SEMANTICS.md) beschreibt die getrennten Datumsrollen, die Wiederverwendung gespeicherter Originale und den engen lokalen Kalenderimport. Implementierung, technische Qualifikation, Integration und Veröffentlichung dieses Schnitts sind abgeschlossen.

Der letzte öffentlich belegte PC-Betrieb bleibt dagegen **v1.5.51 / `254f0bbd52ab42e0120d381e915dc96c1118796c`**. Der Zyklus aus [#367](https://github.com/burckhju/trading-workspace/pull/367), **19.11.2026, 18:06:42–18:07:17 Uhr MEZ**, meldete in beiden Prüfpfaden sechs bewertete Positionen, sechs Datenprobleme und null technische Positionsfehler. Der spätere vollständige private Readback, öffentlich in #368 zusammengefasst, betrifft **vier damals offene Positionen**, jeweils mit Einstands- und Fristdatenproblemen. Sein Rohdiagnosezeitpunkt und die private Einzelmatrix sind hier nicht zugänglich. Diese vier Positionen bilden einen historischen Referenzbestand. Maßgeblich ist die aktuelle vollständige offene Grundgesamtheit; abweichende Bestände werden erklärt und nicht auf vier oder sechs Positionen begrenzt.

Ein PC-Update auf v1.5.52 und ein anschließender regulärer V2-Zyklus sind bislang nicht öffentlich bestätigt. Daraus folgt keine Aussage, dass das Update tatsächlich unterblieben ist. Zunächst ist der installierte Stand lesend festzustellen. Die bekannten Datenprobleme bleiben belegte A-Blockaden und haben gemäß bestehender Prioritätsregel Vorrang vor dem B-/C-Fokus. Der falsche Produktende-/Zahlungstagvergleich ist nun eine **offene Betriebswirkungsprüfung der ausgelieferten Korrektur**; Kalender-HTTP-403 und weitere Beleglücken sind davon getrennt.

### Bestehende Diagnosewege und betroffene Komponenten

| Zweck | Vorhandener Weg / Owner | Grenze |
|---|---|---|
| Vollständige offene Grundgesamtheit im vorbereiteten GET-Ablauf | `GET /api/v1/market-data/positions/quote-coverage`; [kopierbare lesende Betriebsanleitung](../technical/ISSUER_MONITORING_OPERATIONS.md#lesende-depot-datenversorgungsdiagnose) | Alle offenen, nicht stornierten Positionen einschließlich fehlender Quellen. Inventar vor und nach den Detailreads vergleichen; `monitoring_usable` ist keine Regelqualifikation |
| Strenge B04/B57/B58-Eingänge und B06-Belege | Bestehende passive Reads `hebeltrader-original-bid`, `hebeltrader-loss`, `hebeltrader-targets` beim Monitoring sowie `hebeltrader-evidence` beim Trade-Position-Owner; alle sechs Pflichtreads stehen in der Betriebsanleitung | Für B06 beide Zielhistorien- und Trade-Evidenzreads verwenden. Belegabdeckung und wirtschaftliche Beitragsbasis sind kein vollständig ausgeführter Folgestop; Original-Einzeltrades bei konkretem Bedarf über vorhandenen History-Read ergänzen |
| Prozess-/Zyklussnapshot | `GET /api/v1/position-monitoring/runtime/status`; [API-Komposition](../../backend/app/features/position_monitoring/api/__init__.py), bestehender Runner | Passiver Read. `last_rule_checks` stammt aus der alten Stop-/Zielprüfung und ist allein **kein vollständiges V2-Positionsverzeichnis**. Installierte Version und Commit zusätzlich aus dem vorhandenen Betriebsnachweis binden |
| Direkter Ownerread als gezielte lesende Ergänzung | [OpenPositionReader.list_open()](../../backend/app/features/trade_position/service/open_position_reader.py) beim FT-009/010-Owner | In `AsyncSession(autoflush=False)` mit ausdrücklich gesetztem `REPEATABLE READ READ ONLY` und abschließendem Rollback verwenden; Workspacebindung erhalten. Bestehende Owner-SELECTs für aktive Episoden erklären gegebenenfalls historische Laufpositionen |
| Gespeicherter Einstandsbefund | `GET /api/v1/position-monitoring/trades/{trade_id}/indicative-entry?position_id={position_id}` | `IndicativeEntryReader` verwendet eine eigene `REPEATABLE READ READ ONLY`-Transaktion. Er liefert `latest_assessment` einschließlich `rule_version`, `document_readiness`, Episoden und Lesezeit. Der DTO enthält nicht sämtliche neuen Datums-/Parser-/Originalfelder; kein Reparse oder Providerabruf |
| Gespeicherter Produktfristbefund | `GET /api/v1/position-monitoring/trades/{trade_id}/product-deadline-review?position_id={position_id}` | `ProductDeadlineReviewReader` liest in eigener lesender Transaktion. Regelversion: Top-Level `definition_version`. Neue Datumsrollen können nach entsprechender Bewertung in `latest_assessment.product_evidence` stehen; `calculation`, Gründe, Episoden und Lesezeit bleiben getrennt. Ein älteres gespeichertes Assessment wird durch den GET nicht aktualisiert |
| Originalrevision, Datumsrollen und Bindung | [ProductReviewEvidenceReader und latest_document](../../backend/app/features/product/service/review_evidence.py); bestehender Product-Owner | In ausdrücklich lesender Transaktion zum benannten `known_at` verwenden. `latest_document` liefert unter anderem Parserstand, Originalhash, ursprüngliche Abruf- und neue Speicherzeit; `current_for_review` beziehungsweise `deadline_for_review` liefern die qualifizierten Fakten. Den Originalstand zeitlich dem jeweiligen Assessment zuordnen |
| Lokaler Parserupgrade | [ProductReviewReadiness](../../backend/app/features/product/service/review_acquisition.py) mit `reparse_saved_original_kid` | Bereits ausgelieferter **aktiver** Bestandteil des normalen V2-Laufs, kein Diagnose-GET. Intakte bekannte v1-Originale werden vor dem Netzwerk-Backoff neu ausgewertet. Eine neue Revision bleibt von späteren Netzwerkfehlern, unverändertem Beschaffungsstatus und Wiederholungsbudget unterscheidbar |
| Einheit, Listing und persönliche Exitwahl | Bestehende Product-Services `price_scale_evidence`, `deadline_listing_terms`, `deadline_choice` | Product bleibt Beleg-/Identitätsowner. Bestehende Terms, Ausführungen und historische Originale werden durch den Datumsfix nicht umgeschrieben |
| BID, Mapping, Kalender und Provenienz | Bestehende TC-001-/Market-Data-Reader, [risk_read](../../backend/app/features/market_data/service/risk_read.py), [review_calendars](../../backend/app/features/market_data/service/review_calendars.py), Sitzungsevidenz und Provideradapter | Qualifikation beim vorhandenen Owner. Der Workspace-Positions-GET kann Valuation-/Quoteresolver aufrufen und ersetzt keine garantiert passive Enumeration |
| Prüfung eines vorhandenen lokalen Kalenderoriginals | `python -m app.tools.import_review_calendar_original --file DATEI`; [ausgelieferte CLI](../../backend/app/tools/import_review_calendar_original.py) | Ohne `--apply` echte lesende Vorschau; `--file -` liest Originalbytes aus stdin. Nur die fest gebundenen XSTU-Originale 2026 und 2027 sind zulässig. `--apply` ist ein gesonderter Schreibschritt; ein Vorschauergebnis belegt keinen Import |

`monitoring-once`, Refresh-/Readiness-Commands, Update-`prepare/apply` und ein Kalenderimport mit `--apply` sind keine passiven Diagnoseaufrufe. Diese Dokumentationsfortschreibung führt sie nicht aus und erteilt keinen automatischen Update-, Import-, Provider-, Korrektur- oder Versandauftrag. Bereits vorhandene konkrete Freigaben behalten ihren damaligen Umfang.

### Quellen, Originale, Kalender und Entscheidungen gezielt zuordnen

Die folgenden Kriterien konkretisieren die Prüfung vorhandener Belege und den späteren Abschluss gesondert beauftragter Ownermaßnahmen; sie erweitern den aktuellen Auftrag nicht um Schreiboperationen. Die Kategorien stammen aus dem dokumentierten Readback und dem ausgelieferten Reparaturumfang. Ohne private Matrix wird keine Ursache einer erfundenen Position zugewiesen. Die technische Lieferung des Datumsfixes ist abgeschlossen; die erste Zeile betrifft ausschließlich seinen Nachweis am tatsächlichen Bestand.

| Lücke / bekannter Befund | Erwartetes Benutzerergebnis und bestehender Owner | Benötigte Voraussetzung | Überprüfbarer Abschluss |
|---|---|---|---|
| Betriebswirkung der korrigierten Produktende-/Zahlungstagsprüfung noch unbelegt | Product liefert getrennte belegte Datumsrollen; Monitoring verwendet das relevante Produktende | Bestätigter PC-Stand v1.5.52 oder begründet neuerer Stand mit diesem Fix; vorhandene Originalbytes, Hash und unveränderte Termsbindung; regulärer V2-Lauf | Im betroffenen Originalfall ist genau eine passende v2-Folgerevision mit unveränderten Bytes, Hash, Quelle und ursprünglicher Abrufzeit belegt; Wiederholung erzeugt keine zusätzliche identische Upgradeversion. Der falsche Widerspruch entfällt im nachfolgenden Assessment. `EXPECTED_LATEST` bleibt eingeschränkt; echte Datums-/Produkt-/Basiswertkonflikte bleiben Sperren. Ein Zahlungstag ersetzt kein fehlendes Produktende |
| Gespeicherter Kalenderabruf HTTP 403; tatsächlicher lokaler Import ungeklärt | TC-001 liefert eine nachvollziehbar belegte Kalenderrevision | Exaktes vorhandenes privates XSTU-2026-Original, fest gebundene URL, SHA256 und Quellenversion; vorhandener Importnachweis oder konkret beauftragter Import | Lesend bestätigte passende Revision beziehungsweise ausgeführter beauftragter Import mit `USER_SUPPLIED_ORIGINAL_NOT_INDEPENDENT_VERIFICATION` und `FILE_RECEIVED_AT`; keine Umdeutung zu erfolgreichem Netzabruf. Umfang bleibt XSTU, 2026 und `DAY_ONLY`; fehlende Datei oder Importfreigabe präzise benennen |
| Fehlende/ungeeignete BID-Route oder Kurszeit | Market Data liefert einen verwendbaren indikativen BID oder erklärt die konkrete Unverwendbarkeit | Exakte Produkt-/Listing-/Providerbindung, erlaubte Quelle und zeitlich qualifizierter Kurs gemäß bestehendem V2-Quellenmodus | Quote, Quelle, Originalzeit beziehungsweise ausdrücklich unbekannte Originalzeit, Empfang, Währung und Qualitätsgrenze sind belegt; eine zulässige verzögerte Indikation wird nicht als Echtzeit oder strenge B58-Eignung ausgegeben |
| Fehlender Stückmaßstab / echte Anpassung | Product und Execution liefern vergleichbare Einstands-/Kurseinheiten | Originalbedingungen, belegte Einheit, bei Konflikt Anpassungsbeleg und historische Kaufwährung | Vergleich ist nachvollziehbar möglich oder konkret blockiert; V2-Kontinuitätsannahme bleibt sichtbar und überstimmt keine bekannte Anpassung. Vorhandene Ausführungen bleiben die wirtschaftliche Quelle |
| Tatsächlich falsche Basiswertidentität | Product/Market-Owner bindet das richtige Instrument und dessen Referenzmarkt | Produktoriginal, stabile Identitätsbelege und konkret beauftragte Korrektur, falls erforderlich | Exakte Identität stimmt; alter Konflikt und Korrekturhistorie bleiben nachvollziehbar. Eine passende Datumsrolle oder bloße Namensähnlichkeit behebt keinen Identitätskonflikt |
| Fehlende persönliche Exitwahl / letzter Handelstag | Product liefert ausdrücklich gewähltes Ausstiegslisting und ursprünglichen Terminbeleg | Persönliche Listingentscheidung und Originalprodukt-/Listingseite mit letztem Handelstag | Listing, Revision, Produktende und letzter Handelstag bleiben exakt gebunden. Die Frist verwendet das frühere relevante Datum; der Zahlungstag ersetzt keines der erforderlichen Daten |
| Weitere Kalenderreichweite / individueller Produktschluss | TC-001/Product liefern passende Sitzungen und tatsächlich belegte Zeitpräzision | Konkrete benötigte Kalenderjahre, feste Börsenzuordnung und Originalbeleg zum individuellen Cutoff | Erforderlicher Vor-/Rückwärtsbereich ist vollständig belegt oder fehlende Tage/Jahre sind genau benannt. Ein Tageskalender erzeugt keinen Schlusszeitpunkt; B20 bleibt ohne Cutoffnachweis unbestätigt |

### Zugangslücke

Erforderlich sind der vollständige aktuelle lesende Verbraucherbefund und ein datierter Nachweis des tatsächlich installierten PC-Stands. Die vorhandene private Vier-Positionen-Diagnose und ihre Original-/Revisionsbelege werden als historische Vergleichsbasis übernommen, soweit sie zugänglich sind. Sie können als lokaler Readback bereitgestellt oder über einen zulässigen lesenden Zugang zum identifizierten Backend samt bestehenden Datenbankreadern gewonnen werden. Dieser Dokumentationsauftrag hat keinen solchen privaten Zugriff. Dadurch bleiben die aktuelle Installation, die positionsgenaue Ursachenbindung, der Originaldateivergleich und die reale Abdeckung nach v1.5.52 hier unabhängig unbestätigt.

Liegt nur der ältere Betriebsbeleg vor, bleiben ein geeigneter installierter Stand und die nachfolgende normale Auswertung Voraussetzungen des Wirkungsnachweises, keine Voraussetzung für die jetzige Ursachenklärung. Liegt bereits ein neuerer bestätigter Stand vor, wird dessen konkreter Commit und Verbindung zum ausgelieferten Fix verwendet. Ein fehlender Zugang oder ausstehender Betriebsnachweis wird mit dem genau blockierten Schritt dokumentiert; er setzt die abgeschlossene Implementierung und Veröffentlichung nicht zurück. Private Depotkennungen, wirtschaftliche Einzelwerte und Originaldateien bleiben im privaten Arbeitsnachweis. Im öffentlichen Repository genügen aggregierte Ergebnisse, Quellenklassen und technische Nachweisidentitäten.

### Überprüfbare Abnahmekriterien

1. Tatsächlichen Release-/Containerstand, Commit, Schema, Scope und datierte
   letzte reguläre Auswertung festhalten. v1.5.52 weder aus Main noch aus
   einem gestarteten Runner als installiert voraussetzen.
2. Beide Inventarreads erfolgreich; Zahl, eindeutige IDs und alle offenen
   Positionen einschließlich fehlender Quellen erfasst. Jede Position
   erhält sämtliche vorgesehenen Readergebnisse oder einen ausdrücklich
   ausgewiesenen Diagnosefehler. Kein fester Vierer-/Sechsernenner.
3. Je Position und Regel `vollständig / teilweise / nicht auswertbar`
   mit Assessment-ID, Regelversion, Bewertungs-/Aufzeichnungs-/Lesezeiten,
   unveränderten Reason-Codes, Episoden, Quellenbezug und Ursache
   `Quelle / Mapping / Import / Verarbeitung / Konfiguration /
   Fachentscheidung`. Unzugänglicher Read bleibt gesondert
   `Diagnose nicht verfügbar`. `monitoring_usable` ist keine
   Regelqualifikation.
4. Verschiedene Zyklus-, Bestands- oder Basisstände sichtbar halten und
   bei Bedarf gezielt lesend wiederholen. Keine globale Atomarität
   über mehrere GETs behaupten. Bereits vorhandene Rohlogs nur für
   einen konkret ungeklärten Beschaffungsfehler ergänzen.
5. Die Datumsreparatur am betroffenen Verbraucher nachweisen oder
   präzise als fehlenden Installationsnachweis, belegten älteren Stand,
   fehlende nachfolgende Auswertung oder weiterhin wirksamen echten
   Konflikt ausweisen. GETs allein beweisen
   keine aktuelle Parserrevision; nötige Originalrevisionsprüfung
   ausdrücklich als gezielte lesende Ergänzung benennen.
6. Für jede wesentliche Restlücke Beschaffungsweg, Owner, mögliche
   Regelverbesserung und erforderliche Entscheidung festhalten.
   Geeignete öffentliche Webrouten, mehrdeutige Auswahl und fehlende
   Abrufrechte ausdrücklich getrennt prüfen; Mehrquellenvergleich nicht
   als Ersatz für Originalzeit oder Status qualifizieren.
   Öffentlich nur aggregierte technische Ergebnisse; private
   Positionen, Beträge, Originale und Zugangsdaten bleiben geschützt.

Ein abgeschlossener Zyklus oder ein unveränderter Warnungszähler genügt
nicht. Abgenommen wird die lückenlose Ursachenmatrix beziehungsweise
konkret nachgewiesene bessere Regelabdeckung. Damals dokumentierter Arbeitsstatus: **Analysis — PC-Verbraucherbeleg fehlt;
lesender Ablauf ist vorbereitet.** Der tatsächliche Readback und die
Verbraucher-Ursachenmatrix sind seit dem 22.11. abgeschlossen; offene
Teilbelege sind im neuen Nachtrag und Folgeauftrag präzise benannt.

### Ergebnis und danach verfügbare Folgearbeit

Ergebnis ist die vollständige private Ursachen-/Belegmatrix mit öffentlicher aggregierter Nachweisfortschreibung. Bereits nachweisbare Teilabdeckung wird je Regel ausgewiesen; unbelegte Wirkung bleibt offen. Die Matrix bereitet genau abgegrenzte Quellen-, Identitäts-, Import- oder Betriebsmaßnahmen vor. Der bereits veröffentlichte #368-Schnitt wird weder neu gebaut noch nochmals zur Integration oder Veröffentlichung eingeplant.

Sobald kein vorrangiger A-Blocker verbleibt, wird der bestehende B-/C-Fokus anhand der dann offenen Fach-/Nutzungsabnahmen fortgesetzt. Daraus entsteht keine zweite parallele aktuelle Arbeitsanweisung und keine automatische Modell-, Baseline- oder Zustellaktivierung.

</details>

<a id="historische-planungsstaende"></a>
## Historische Planungs-, Freigabe- und Betriebsstände

Die folgenden Texte dokumentieren ihren damaligen Erkenntnisstand und historische Autorisierungen. Sie sind ausdrücklich **keine aktuelle Aufgabenstatusquelle und kein neuer Betriebs-, Merge-, Veröffentlichungs- oder Änderungsauftrag**. Die inzwischen belegten Fortschritte stehen in der aktuellen Abnahmematrix; der einzige aktuelle nächste Auftrag steht [oben](#naechster-schnitt). Frühere Datums-/Commit-/CI-/Scopebezüge bleiben erhalten.


<a id="historischer-audit-20261119"></a>
<details>
<summary>Erstprüfung vom 19.11.2026 auf v1.5.51 – damalige Main- und Liefernachweise</summary>

Der Audit begann am 19.11.2026 um 19:31:38 Uhr MEZ; sein letzter Main-/Tag-/PR-Abgleich erfolgte um 19:50 Uhr MEZ. Geprüft waren `254f0bbd52ab42e0120d381e915dc96c1118796c` und `v1.5.51`. Die folgende damalige Nachweistabelle bleibt erhalten. Insbesondere die Aussage, #368 sei noch offen, galt nur zu diesem Zeitpunkt; seine spätere Integration und Veröffentlichung sowie die aktuelle Betriebsgrenze stehen im heutigen Nachweisregister. Die damaligen CI-Zahlen werden nicht nachträglich dem neuen Produktcommit zugerechnet.

| Aktueller Nachweis | Erneut gelesener Befund | Aussagegrenze |
|---|---|---|
| [Main-Commit](https://github.com/burckhju/trading-workspace/commit/254f0bbd52ab42e0120d381e915dc96c1118796c) / [Softwaretag v1.5.51](https://github.com/burckhju/trading-workspace/tree/v1.5.51) | Main und Tag identisch; Tree `a353b22a025ab507320b648b5dac024eeac6045c`; VERSION `1.5.51` | Geprüfte Produktbasis; der spätere Dokumentationscommit ist kein neuer Produktrelease |
| [Backend 44538810458](https://github.com/burckhju/trading-workspace/actions/runs/44538810458) / [Qualityjob](https://github.com/burckhju/trading-workspace/actions/runs/44538810458/job/135611332370) | Push auf genau diesen Commit, Versuch 1, erfolgreich: Ruff, Black, mypy, Migration, 6.242 Tests, 1 Warnung; 89,90 % Coverage bei 85-%-Gate. Früher separater Schritt: 90 Installer-/Recoverytests erfolgreich | Logs einschließlich tatsächlichem Checkout direkt gelesen. Die 90 Fälle nicht zur Gesamttestzahl addieren; vorhandene Starlette-/AnyIO-Warnung erhalten |
| [Produktionsimage](https://github.com/burckhju/trading-workspace/actions/runs/44538810458/job/135611332059), [Docker-/PostgreSQL-Recovery und Renderer](https://github.com/burckhju/trading-workspace/actions/runs/44538810458/job/135611332638) | Beide Jobs/Schritte erfolgreich, Logs direkt gelesen: tatsächliches Wheel/Hash, Python 3.12.16, Nicht-Root-Rechte, Migration bis 0060; reale synthetische Retry-/Replace-Prüfungen und Sandbox | Synthetischer CI-Betrieb ersetzt weder private Bestandsprüfung noch PC-Wiederherstellungsabnahme |
| [Frontend 44538810455](https://github.com/burckhju/trading-workspace/actions/runs/44538810455/job/135611333257) | Versuch 1, erfolgreich: 205 Dateien / 2.713 Tests, TypeScript, ESLint, Prettier und Produktionsbuild; Abschlusslog/Checkout gelesen | Automatisierte Tests ersetzen keine menschliche fachliche/assistive Bedienabnahme |
| [End-to-End 44538810474](https://github.com/burckhju/trading-workspace/actions/runs/44538810474) | Alle vier Jobs erfolgreich, finale Logs direkt gelesen: 206 allgemeine Browserfälle; fünf vorgesehene Smoke-Skips sind zwei Reports, zwei Journal/Evidence-Journeys und eine Candidate-Governance-Journey in separaten Ownerjobs | Echte Owner-/PostgreSQL-Reisen und Browserfälle mit abgefangenem HTTP sind in den Teilfähigkeiten unterschieden; kein privater Liveprovider-End-to-End-Nachweis |
| [Publisher 44546805171](https://github.com/burckhju/trading-workspace/actions/runs/44546805171) | Neun Guards erfolgreich; Tagjoblog: `Published v1.5.51 at fully tested main 254f0bbd…`, 19.11.2026 15:43:29 Uhr MEZ | Tag ist veröffentlicht. [GitHub Latest Release](https://api.github.com/repos/burckhju/trading-workspace/releases/latest) liefert noch den datierten Release-Datensatz `v1.0.0-product-selection` vom 16.08.2026; kein Widerspruch zur Taglieferung |
| [PR #367](https://github.com/burckhju/trading-workspace/pull/367), Body zuletzt geändert 19.11.2026 18:30:33 Uhr MEZ | Nachträglich ergänzte Nutzer-Rückmeldungen zu Installation, Aktivierung und abgeschlossenem V2-Zyklus; öffentliche aggregierte Betriebsevidenz | Keine eigene PC-Ausführung dieser Prüfung; sechs Datenwarnungen sind keine sechs fachlichen Fristauslöser |
| [PR #368](https://github.com/burckhju/trading-workspace/pull/368), neu angelegt 19.11.2026 19:31:56 Uhr MEZ | Neuere Zusammenfassung des vollständigen privaten Readbacks mit vier offenen Positionen und bereits isolierten Ursachen; Body und relevante Dokument-/Implementierungsdiffs gelesen | Öffentlicher Bericht über privaten Befund; Originalmatrix/Originaldateien hier nicht zugänglich. Code am Auditstand nur im offenen PR, keine nachträgliche Zurechnung zu Main |

</details>

<details>
<summary>Konsolidierungs- und Zugriffsstand vom 13.–18.10.2026</summary>

## Dokumentinformationen

| Feld | Wert |
|---|---|
| Revision | Konsolidierung 2026-10-13; zur fachlichen Prüfung |
| Quellenstand | `main` / `a78288ad38610656480d0363abe657b567c7ba94` / Softwaretag `v1.5.5` |
| Funktion | Einzige maßgebliche Quelle des aktuellen Arbeitsstatus |
| Prüfgrenze | Statische Quellen- und CI-Prüfung; kein vollständiger lokaler Checkout, keine neue Fach- oder Liveabnahme |

> Fortschreibung 17.10.2026 auf `e9aac2bfaadeb9133a6ed07e42d1dec39836b156` / 1.5.8: Vollständiger Checkout für PB-017 Brutto-PnL und PB-019 Performance geprüft; [Quellenvertrag und V1-Entscheidungsvorschlag](../implementation/PERIOD_REALIZED_GROSS_READINESS.md) und [Owner-Trace-Qualifikation](../implementation/PERIOD_REALIZED_GROSS_QUALIFICATION.md). Die darunter erhaltene Konsolidierungsbasis beschreibt ihren damaligen Prüfstand. Die anschließende Nutzeranweisung „Ok, umsetzen“ gibt den konkreten Währungs-/Periodenvertrag zur Umsetzung frei ([ADR-S10-008](../decisions/ADR-S10-008-EXECUTION-CURRENCY-AND-PERIOD-REALIZED-GROSS.md)); die [Berichtsqualifikation](../implementation/PERIOD_REALIZED_GROSS_REPORT_QUALIFICATION.md) dokumentiert die Fortsetzung. Nur ausdrücklich ergänzte Teilfähigkeiten werden fortgeschrieben; keine fertige Fachabnahme, Veröffentlichung oder PC-Abnahme.

> Fortschreibung 18.10.2026: Der Nutzer hat mit „wenn prüfungen grün mergen und für den pc verfügbar machen“ die geschützte Integration und PC-Bereitstellung des konkret gelieferten Schnitts ausdrücklich autorisiert. [Version 1.5.9 und Updateweg](../releases/V1.5.9-REALIZED-GROSS-REPORT.md) verbinden diese Freigabe mit erneuter aktueller PR-/main-CI, dem getrennt vorgezogenen Integritätsfix #249 und dem tatsächlich veröffentlichten Tag. Die Aussagen vom 17.10. über fehlende Veröffentlichungsfreigabe sind damit historisch; eine PC-Installation oder vollständige M8-Abnahme wird weiterhin nicht behauptet.

## Nachweisregister und erreichbare Prüfungen

Alle unten verlinkten Quellbelege sind auf den Basiscommit gepinnt. Historische Dateien können frühere Commitstände beschreiben; deren Zahlen und Freigaben sind keine heutigen Vollnachweise.

| Aktueller Basisnachweis | Erreichbares Ergebnis | Aussagegrenze |
|---|---|---|
| [Backend Run 38433996217](https://github.com/burckhju/trading-workspace/actions/runs/38433996217) | 2026-10-13, success; quality inkl. Ruff, Black, mypy, PostgreSQL-Migration, Tests/Coverage; restrictive-umask image; issuer renderer sandbox/isolierte Migrations- und Compose-Prüfung | Run-/Job-/Step-Ergebnisse gelesen; Rohlogs, Assertions und komplette Testreports nicht vollständig geprüft |
| [Frontend Run 38433996560](https://github.com/burckhju/trading-workspace/actions/runs/38433996560) | 2026-10-13, success; TypeScript, ESLint, Prettier, Unit/Coverage, Build | Kein lokaler neuer Lauf und keine menschliche Benutzerabnahme |
| [End-to-End Run 38433996404](https://github.com/burckhju/trading-workspace/actions/runs/38433996404) | 2026-10-13, success; Stackstart, Migration der Wegwerfdatenbank und Playwright smoke erfolgreich; fehlerabhängige Container-Log-Schritte skipped | Kein Liveprovider-/JMBbot-Nachweis; kein Beleg jedes ursprünglich versprochenen Features |
| [Git-Tag v1.5.5](https://github.com/burckhju/trading-workspace/tree/v1.5.5) | Ref zeigt auf a78288ad38610656480d0363abe657b567c7ba94; VERSION und Backend-/Frontend-Manifeste nennen 1.5.5 | Software-Auslieferung ist nicht Installation; vollständige Lock-/Versionsdateikonsistenz nicht erneut geprüft |

Die dokumentierten 2.567/445/48 Tests der Release-Notiz betreffen deren Nachweisstand und werden hier nicht als eigenständig nachgezählte Ergebnisse ausgegeben. Ebenso bleiben ältere 839-/274-/89-Testzahlen historische Belege.

**Zielinstallation:** JMBbot ist durch die 1.5.5-Release-Notiz identifiziert. Ihr dort genannter früher bestätigter PC-Stand ist v1.5.4 / `ab4730885b91fd954f3494434ff3d1f4734397db`. Aktuell installierte Revision, Schema, Compose-Kette, Providerrechte, Datenhistorie, reale Regeln und Zustellung wurden hier nicht beobachtet. Der in Release-Dokumenten genannte Schema-Head `20261012_0045` ist ein Dokument-/CI-Kontext, kein hier ausgeführtes `alembic heads/current` auf JMBbot.

**Nicht lokal ausgeführt:** `bash scripts/check-backend.sh`, `bash scripts/check-frontend.sh`, `bash scripts/run-e2e.sh`, gezielte Anwendungs-/DB-/Browserprüfungen. Ursache: nur eine hashgeprüfte Dokument-Arbeitskopie, kein vollständiger Checkout bzw. identifizierter lokaler Anwendungs-Teststack. Die drei Skripte wurden gelesen. Insbesondere löscht der E2E-Cleanup seine Testvolumes; er wurde nicht gegen unbekannte Ressourcen gestartet. Keine Provideraufrufe, echten Nachrichten oder Nutzerbestandsänderungen.

**Quellenzugriffsgrenzen:** Git-Klon/Archivzugriff im lokalen Laufzeitraum nicht verfügbar; GitHub-Datei-/Tree-/CI-Lesezugriff verfügbar. Code-Suche lieferte unvollständige Ergebnisse und wurde nicht als Abwesenheitsbeleg genutzt. Root/docs/foundation/docs/planning wurden auf anwendbare Anweisungsdateien geprüft; keine dortige AGENTS.md gefunden. Kein Zugriff auf nicht veröffentlichte Nutzer-Arbeitsbäume. Nicht sämtliche ADR-Volltexte, Feature Books, Backendservices, Migrationen, Lockdateien, Workflowdefinitionen, CI-Rohlogs und historischen Abnahmedokumente wurden vollständig neu geprüft. Diese Grenzen sind kein Grund, belegte Funktionen als Not Started zu führen.

## Statusdrift und Auflösung

| Konflikt am Basisstand | Geltende Einordnung und maßgeblicher Eintrag |
|---|---|
| Alte Sammelstatus PB-017–PB-020: Not Started, obwohl spätere Anbindungen/Nachweise vorhanden | Keine pauschale Freigabe; vorhandene Teilfähigkeiten einzeln unter PB-017–PB-020 mit Code-/Consumerbelegen führen |
| Alter FT-007-Hinweis Architecture Review Pending versus historische Traceability Accepted / PB-014 Released | Alten nächsten Sprintschritt nicht weiterführen; vorhandene Planfähigkeit erhalten, konkrete aktuelle Nachweise getrennt |
| Golden-Path-Closeout: Materialisierung/Runtime-Aktivierung offen | Extension 09, PostTradeLearningPage und RuntimeActivationService schließen spätere Teile; ursprüngliche Aussage bleibt historischer Stand |
| FT-013 V1: kein Aktivierungsendpoint; spätere FT-020-Strecke verlangt getrennte Aktivierung | V1-Nicht-Soll nicht als heutige Infrastruktur-Lücke verallgemeinern; Modellfamilien weiterhin separat prüfen |
| Alter Katalog nennt Produktwechsel; FT-010 V1 schließt ihn ausdrücklich aus | M4-Anspruch bleibt unter Produktwechsel offen; keine dauerhafte Verschiebung/Entfernung ohne Entscheidung |
| STOCK-only in alten Baselines; FT-006-/Chart-Nachtrag vom 2026-10-04 erlaubt ETF-Stammdaten | Historische Regel nur für ihren Umfang; aktuelle ETF-Stammdaten berücksichtigen, Indizes bleiben semantische Referenzen ohne erfundene Listings |
| Alter S8-Selektionshinweis versus begründeter NOT_EVALUABLE-Ausnahmeweg im aktuellen Domainvertrag | Ausnahme nicht als bestätigte Eignung darstellen; tatsächlichen aktuellen API-/UI-Vertrag vor fachlicher Behauptung prüfen |
| Alter Monitoringtext: unbedingte Underlying-Preisbasis | FT-010-Nachtrag 2026-09-14 verlangt explizite Instrument-/Währungsbindung; Legacy-ungebundene Regeln nicht als gültig behaupten |
| Alte README-Version/Checklisten versus aktuelle Manifeste/Tag | README führt zu VERSION, Release-Notiz und diesem Backlog; keine zweite vollständige Statusliste |
| Softwaretag 1.5.5 versus historisch genannter PC-Stand 1.5.4 | Aktueller JMBbot-Betriebsbeleg fehlt; kein erfundener Installationsstatus |

Offene PRs werden nicht dem Basiscommit zugerechnet: #249 Formularintegrität, #235/#225 Scheduler, #90 Learning-Navigation und die bereits gelesenen weiteren offenen Recherche-/Regel-/Historienentwürfe (#220/#207/#205/#204/#197/#187). Sie sind fremde/offene Änderungen; kein Merge, keine Übernahme und keine daraus abgeleitete neue Freigabe in diesem Auftrag.


</details>

<details>
<summary>Frühere nächste Schritte und Betriebsnachträge bis v1.5.52</summary>

Die späteren PC-Nachweise in #367 und die Ursachenfeststellung in #368 überholen die folgenden damaligen Aussagen über fehlende Installation, Aktivierung oder unbekannte Ursachen. Historische Releasevorbereitung ist kein offener aktueller Lieferauftrag. Die am Ende früher geplanten vier Statistiken und Diagramme sind im beschriebenen heutigen Teilumfang bereits geliefert.


<a id="indikative-freigabe-20261117"></a>
### Freigegebene indikative Positionsprüfung — 17.11.2026

Die ausdrücklich freigegebene Alternative ergänzt einen eigenen automatischen
Prüfumfang, ohne B04/B57, B58 oder bestehende Stop-/Zielachsen umzudeuten. Der
[gemeinsame Meldungsvertrag](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#indicative-review-alert-contract-v1)
bereitet drei getrennte Alerttypen, nichtpreisliche Werteform und bestehende
Workspace-/Notification-Consumer vor. Dieser Grundlage folgt die eigene
regelmäßige Einstandsbeobachtung mit Prüferinnerung und Datenproblemepisode.
Der Meldungsgrundlagenschnitt [#357](https://github.com/burckhju/trading-workspace/pull/357)
allein ist keine laufende Überwachung. Der darauf aufbauende
[Regel-PR #358](https://github.com/burckhju/trading-workspace/pull/358) mit dem
[versionierte Regel-/Betriebsschnitt](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#indicative-entry-review-v1)
implementiert die eigene automatische Einstandsbeobachtung, deduplizierte
20-Sitzungen-Erinnerung und Datenproblemepisode auf vorhandenen Ownern.
Eigene Migration 0057, tatsächlicher Runneranschluss, passiver Statusread und
getrennte zentrale Scope-/Zustellfreigabe; B04/B57 und B58 bleiben unverändert.
Die Freigabe des Nutzers umfasst diesen alternativen Umfang sowie Merge nach
grünen Prüfungen und versionierte PC-Bereitstellung. Der kontrollierte
[einmalige Aktivierungsweg](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#indicative-review-linux-operation-v1)
ist als eigener Folgeschnitt vorbereitet. Die Prüfung von v1.5.47/48 auf den
neuen Stand fand eine erforderliche eng begrenzte Erweiterung der bisherigen
Deploymentqualifikation: genau zwei bisher fehlende Konfigurationsfelder dürfen
mit ausgeschalteten Werten ergänzt werden. Ein neu gepinnter Launcher und
Alt-Konfigurationsnachweise gehören deshalb zum PC-Lieferumfang. Integration,
reguläre Gates, Veröffentlichung und tatsächlicher PC-Betrieb bleiben getrennte
Nachweise; die PRs binden ihre Tests an Head und Integrationsstand.

Der [Versionsschnitt v1.5.49](../releases/V1.5.49-INDICATIVE-POSITION-REVIEW.md)
führt Meldungsgrundlage #357, Regelpfad #358 und
[PC-Betriebsübergang #359](https://github.com/burckhju/trading-workspace/pull/359)
in einer kontrolliert bereitstellbaren Version zusammen. Die Mergefolge bleibt
an vollständig grüne reguläre Prüfungen und unveränderte gemeinsame Trees
gebunden. Die Release-PR dokumentiert tatsächliche Heads, Integration und
Veröffentlichung; erst die neuesten erfolgreichen Main-Push-Gates am selben
Commit erlauben den unveränderten Publisher. v1.5.47 und v1.5.48 bleiben
unverändert getaggt. Letzter vom Nutzer gemeldeter PC-Nachweis ist weiterhin
v1.5.47 mit vier gesunden Diensten und Readiness; Installation, zentrale
Aktivierung, reale Positionsabdeckung und tatsächlich abgeschlossene Zyklen
dieser neuen Version sind damit noch nicht belegt.

B05 bleibt von aktuellen Kursen unabhängig. Die dokumentierten Originalkalender
sind verfügbar; eine aktuelle persönliche Produkttermin-/letzter-Handelstag-/
Ausstiegslistingbindung einschließlich produktspezifischem Schluss ist im
zugänglichen Quellenstand nicht belegt. Daraus folgt keine Aussage über unbekannte
lokale Belege auf dem Nutzer-PC. Der vorhandene Rechenkern bleibt erhalten;
produktive Fristmeldungen werden ohne diese erforderlichen Fakten nicht aktiviert.
Die übrigen offenen F207-2/B06-/F207-5-Arbeiten bleiben unverändert.

### Beauftragte Erweiterung der indikativen Überwachung — 18.11.2026

**Ausgangsstand:** Main und Tag v1.5.49 zeigen auf
`ce767a0dbee9254756024346a817baf7cdf77797`; die bisherigen Monitoring-PRs sind
integriert. Der Nutzer meldet v1.5.49 mit vier gesunden Diensten, Readiness und
aktiviertem `INDICATIVE_ENTRY_V1`. Der abgeschlossene PC-Durchlauf bewertet sechs
Positionen, erzeugt sechs Hinweise und meldet sechs Datenprobleme bei null
Positionsfehlern. Das ist ein beobachteter Runnerbetrieb, keine geeignete
Kurs-/Einstandsabdeckung. Externe Zustellung dieses Teilumfangs ist ausgeschaltet.

**V2-Lieferumfang dieses Versionsschnitts (1.5.50):**
Die beauftragte Implementierung ist als zusammenhängende Kette
[Originalbelege #361](https://github.com/burckhju/trading-workspace/pull/361) →
[Regelpfad #362](https://github.com/burckhju/trading-workspace/pull/362) →
[Produktfristen #363](https://github.com/burckhju/trading-workspace/pull/363) →
[Arbeitsbereich/PC #364](https://github.com/burckhju/trading-workspace/pull/364)
reviewfähig bereitgestellt. V2 ergänzt ursprüngliche Produktdokumente,
wiederverwendbare veröffentlichte Kalender, ausdrücklich indikative Verarbeitung
verzögerter Quellen, Qualitätsgrenzen für Erholungen, zusammenhängende Episoden
über den Versionswechsel und kursunabhängige begrenzte Produktfrist-Erinnerungen.
Der [V2-Belegvertrag](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#indicative-review-readiness-v2)
trennt aktuelle dokumentierte Einheit, angenommene historische Kontinuität und
den weiterhin unveränderten strengen B04/B57/B58-Pfad.

**Abnahme und Auslieferung:** Die Integration dieser Kette und des
[Versionsschnitts](../releases/V1.5.50-INDICATIVE-V2-AND-PRODUCT-DEADLINES.md)
ist ausschließlich nach erfolgreichen regulären PR-Gates und Abgleich der
jeweiligen tatsächlichen Integrationstrees freigegeben. Die unveränderte
Commitkette wird durch [Integrations-PR #365](https://github.com/burckhju/trading-workspace/pull/365)
gemeinsam gegen Main übernommen, nachdem alle vier eigenen Implementierungs-Heads
und der abschließende Release-Head grün geprüft sind. Dieser normale PR-Merge
erhält die bestehende Pflicht zu aktuellen Statusprüfungen; keine Schutzregel
wird gelockert und kein grüner Status auf einen neuen Head übertragen.
Der unveränderte Publisher
veröffentlicht `v1.5.50` erst nach erfolgreichen Backend-/Frontend-/E2E-Push-Läufen
am identischen aktuellen Main-Commit. Die konkreten Heads, Testmerge-Trees,
CI-Läufe und der danach zurückgelesene Tag stehen in der zugehörigen
Releaseübergabe; ein vorbereiteter Versionsschnitt allein ist keine bereits
erfolgte Veröffentlichung. Damit bleiben Implementierung, geprüfte Integration
und veröffentlichtes Artefakt getrennte Nachweise.

**Weiterhin offen: neuer beobachteter PC-Betrieb und reale Abdeckung.**
Die kontrollierte Übernahme von DISABLED oder V1 nach V2, Originaldateiimport und
explizite Exitwahl sind vorbereitet. Es gab hier keine PC-Installation,
Produktimport-/Auswahlaktion, neue produktive Providerzustimmung oder echte
externe Nachricht. Der letzte vom Nutzer belegte Betrieb bleibt v1.5.49 mit
sechs Datenproblemen. Ein dortiger neuer V2-Durchlauf muss die tatsächlich
brauchbaren Positionen und verbleibenden Lücken getrennt ausweisen.

**Reale Abdeckungsgrenzen:** Aktuelle KIDs zweier untersuchter Emittentenpfade
belegen EUR und Stücknotiz. Andere untersuchte Dokumente nennen die Währung,
belegen jedoch keinen eindeutig extrahierbaren Preismaßstab. Fünf untersuchte
Produkte nennen NYSE als Basiswertreferenz; die Originalkalender 2025–2027 sind
einschließlich besonderer Schließung und verkürzter Sitzungen verfügbar. Die
neue Referenzmarktannahme ist kein historischer persönlicher Listingnachweis.
Ein geprüftes einzelnes Stuttgarter Verzögerungsarchiv enthielt die untersuchten
Depotinstrumente nicht und keinen nichtleeren Instrumentstatus; daraus folgt
keine Aussage über sämtliche anderen Archivintervalle. Geeignete B58-Versorgung
bleibt unbelegt. Vier zugängliche Original-Produktseiten enthalten einen
expliziten letzten Handelstag; ihr einmaliger kontrollierter Dateiimport ist
vorbereitet, bestätigt aber keine unabhängig verifizierte Herkunft. Persönliche
Ausstiegslistingwahl, die am PC tatsächlich importierten Originale, fehlende
weitere Kalenderabdeckung und individueller Produktschluss bleiben gezielte
Ausnahmen. Der kalenderbasierte Fristteil bleibt B05_PARTIAL/B20_UNVERIFIED. B06, restliches F207-2 und F207-5 bleiben offen; B08 bleibt
ausgeschlossen.

### Betriebsnachtrag 19.11.2026 — Prepare-Abbruch beim PC-Update

Die Kette #361–#365 ist nach erfolgreichen regulären PR-Prüfungen integriert.
Main und veröffentlichter Tag `v1.5.50` wurden auf
`e335a42fd8380d494eb7a0639f57bc6ee2ff476e` zurückgelesen; die erfolgreichen
Main-Push-Prüfungen und automatische Veröffentlichung sind in
[#365](https://github.com/burckhju/trading-workspace/pull/365) nachgewiesen.

Der neue Nutzerbeleg vom PC zeigt einen davon getrennten Installationsabbruch:
Beim Backend-Imagebuild lief der Paketdownload von `files.pythonhosted.org` in
einen `ReadTimeoutError`; der parallele Frontend-Build wurde abgebrochen.
Die vier bisherigen v1.5.49-Container waren danach weiterhin gesund.
`prepared`, `apply-started`, `backups-verified`, `migration-started` und
`deployed` des neuen Versuchs fehlten. Der Checkout stand bereits auf dem
Zielrelease, während der vorherige Installationszustand und `pending` erhalten
blieben. Die anschließende V2-Vorbereitung wurde deshalb gesperrt; ein
erfolgreicher v1.5.50-PC-Betrieb oder eine V2-Depotabdeckung ist weiterhin nicht
belegt.

Der begrenzte [Wiederaufnahmeweg](../technical/LINUX_UPDATE_RECOVERY.md) schließt
diese operative Lücke mit einem separat zu qualifizierenden Supporthelfer:
vollständige Prüfung des unveränderten alten Zustands, reine Rückkehr des
Quellcheckouts, nachvollziehbarer Abschluss des vor Apply gescheiterten Versuchs
und erneuter Aufruf des unveränderten Launchers. Alte Belege bleiben erhalten;
Deploymentverträge, Runtimeversion, Regeln und Providerfreigaben werden dadurch
nicht geändert. Konkrete Tool-/CI-Qualifikation und tatsächliche PC-Ausführung
bleiben getrennte Nachweise. Der Gesamtarbeitsstatus und die fachlichen
Abdeckungsgrenzen oben bleiben bestehen.

### Zweiter Betriebsnachtrag 19.11.2026 — SQLAlchemy-Auflösung und Ersatzrelease

Der in [PR #366](https://github.com/burckhju/trading-workspace/pull/366)
qualifizierte Wiederanlauf wurde auf dem PC ausgeführt: Der ursprüngliche
Fehlversuch wurde kontrolliert abgeschlossen und der reguläre Launcher erneut
aufgerufen. Im neuen Versuch `20261119T115817Z-AJUxxu` scheiterte jedoch der
Backend-Build mit `No matching distribution found for SQLAlchemy==2.0.50`
und `from versions: none`. Die vier bisherigen v1.5.49-Dienste waren erneut
gesund; alle fünf Prepare-/Apply-/Migrationsmarker des neuen Versuchs fehlten.
Eine V2-Aktivierung oder erfolgreiche v1.5.50-Installation ist weiterhin nicht
beobachtet.

Die neun direkten Paketversionen existieren; die Anforderungen sind gegenüber
dem installierten v1.5.49 unverändert. Der erfolgreiche Main-Build von #366
installierte sie tatsächlich. Der PC verwendete einen anderen offiziellen
Python-3.12-Basisindex als CI. Weder diese Abweichung noch die leere
Kandidatenliste belegt einen inkompatiblen SQLAlchemy-Pin; die konkrete Ursache
der verworfenen Indexantwort bleibt unbelegt.

Der [Reparaturschnitt v1.5.51](../releases/V1.5.51-RELIABLE-BACKEND-BUILD.md)
bindet den Backend-Build an die geprüfte CI-Basis und SQLAlchemy 2.0.50 als
exaktes offizielles universelles Wheel mit SHA256. Begrenzte längere Abrufversuche
und eine vor den Anwendungsquellen liegende Abhängigkeitsschicht adressieren
die beiden beobachteten Beschaffungsfehler. Der neue Recovery-Einstieg prüft
den veröffentlichten Ersatzrelease vor dem unveränderten Abschluss des
fehlgeschlagenen alten Zielversuchs. Der normale Launcher bleibt für Build,
Sicherung, Migration und Zustandsabschluss zuständig.

Dieser Nachtrag erweitert keine fachliche Abdeckung. Regeln, gespeicherte
Käufe/Verkäufe, Providerfreigaben und Aktivierungsentscheidungen bleiben beim
bestehenden Owner. Die Liefernotiz bindet Quellen, Prüfgrenzen und den PC-Weg;
konkrete PR-/Main-/Publisherbelege sowie Tag/SHA werden im Release-PR geführt.
Die tatsächliche V2-Depotabdeckung bleibt bis zum beobachteten PC-Lauf offen.

### Dritter Betriebsnachtrag 19.11.2026 — belegte V2-Datumsursache und v1.5.52

Der neue Nutzerbeleg bestätigt eine erfolgreiche v1.5.51-Installation, aktive
V2 und abgeschlossene Prüfläufe ohne Laufzeitfehler. Die jüngste vollständige,
lesende Diagnose umfasst vier offene Positionen; alle vier melden weiterhin
Einstands- und Fristdatenprobleme. Der Readback erfasst alle offenen Positionen
und die unveränderte Zyklus-/Quellenlage vollständig. Eine tatsächliche
fachliche Vollabdeckung ist damit weiterhin nicht belegt.

Der Abgleich der bereits gespeicherten Originalbytes mit aktuellen und daran
gebundenen Produktbedingungen isoliert einen konkreten Implementierungsfehler:
Das vorhandene Fälligkeitsdatum entspricht dem Original-Zahlungstag, wurde aber
mit dem früheren Bewertungs-/Ausübungsende verglichen. Die
[Produkttermin-Reparatur v1.5.52](../releases/V1.5.52-PRODUCT-DATE-SEMANTICS.md)
trennt die belegten Rollen und erhält erwartete beziehungsweise späteste
Zahlungstermine als eingeschränkt qualifizierte Fakten. Der lokale bekannte
Parserwechsel verwendet vorhandene Originale vor dem Netzwerk-Backoff und
bewahrt Quelle, ursprüngliche Abrufzeit und append-only Historie. Echte
Widersprüche bleiben Sperren; B17 verwendet weiterhin ausschließlich das
frühere belegte Produktende beziehungsweise den letzten Handelstag.

Die gespeicherten Kalenderfehler sind als HTTP 403 eingegrenzt. Ein kontrollierter
privater Import des exakten bereits qualifizierten 2026-Originals ergänzt den
vorhandenen Kalenderowner, ohne einen erfolgreichen Netzabruf oder zusätzliche
Kalenderjahre zu behaupten. Fremde Original-PDFs werden nicht veröffentlicht.

Implementierung, gezielte Regression, reguläre PR-Prüfungen, geschützte
Integration und automatische Veröffentlichung sind die eigenständigen
Liefernachweise dieses Schnitts. Deren konkrete Heads, Prüfläufe und Tag/SHA
werden im zugehörigen Release-PR geführt. Die anschließende PC-Ausführung muss
die tatsächlich wieder auswertbaren Positionen zeigen.

**Verbleibender fachlicher Auftrag:** Fehlende Kursrouten und Stückmaßstäbe,
eine tatsächlich falsche Basiswertidentität, persönliche Ausstiegswahl,
Originalbeleg des letzten Handelstags, weitere Kalenderabdeckung und
individueller Produktschluss bleiben gezielte Restarbeiten. Vorhandene
Buchungen werden wiederverwendet; technische Reparaturen dürfen diese offenen
Belege nicht durch Annahmen ersetzen. Geeignete Positionen werden unabhängig
von den übrigen Lücken ausgewertet. B58, restliches F207-2/B06 und vollständiges
F207-5 bleiben offen; B08 bleibt ausgeschlossen.


## Historischer nächster Umsetzungsschritt vom Oktober 2026

**Damals aktueller Liefernachtrag 28.10.2026 zu v1.5.31:** Nach dem freigegebenen und
erfolgten Merge von [PR #298](https://github.com/burckhju/trading-workspace/pull/298)
auf `271d2abbad076c867352297b96e29b6aa4b19092` ist die
[versionierte PC-Bereitstellung der historischen Währungsquellen](../releases/V1.5.31-HISTORICAL-EXECUTION-CURRENCY.md)
der nächste beauftragte Lieferschritt. Der Release ist bei Anlage dieses
Nachtrags noch nicht veröffentlicht; aktuelle Release-PR-, Main- und
Publisherprüfungen sowie der veröffentlichte Tag-/Commitbezug werden im
Release-PR belegt. Schema `20261028_0048` stammt bereits aus dem Feature und
führt keinen historischen Backfill aus. PC-Zugriff, Installation und produktive
Datenänderungen sind nicht beauftragt; reale Quellenabdeckung und vollständige
M8-Abnahme werden nicht aus dem Release abgeleitet.

**Historischer Liefernachtrag 28.10.2026 zu v1.5.30:** Der tatsächliche Abschluss des ausdrücklich
freigegebenen [v1.5.30-Releases des integrierten Währungsfixes](../releases/V1.5.30-POSITION-PNL-CURRENCY.md)
wird am zugehörigen Release-PR mit neuen PR-/Main-/Publisherbelegen und dem
veröffentlichten Tag-/Commitbezug geführt. Eine PC-Installation wird in diesem
Auftrag nicht ausgeführt. Anschließend bleiben reale Kaufbelege und beobachteter
Nutzerbetrieb gesondert zu belegen. Der folgende frühere 1.5.9-Schritt bleibt
als historischer Nachweis erhalten.

### Historischer nächster Schnitt für 1.5.9

**Nach der freigegebenen Bereitstellung Version 1.5.9 über den vorhandenen
PC-Launcher aktualisieren und den installierten Zustand lesend prüfen.**
Die [Release-Notiz](../releases/V1.5.9-REALIZED-GROSS-REPORT.md) beschreibt den
gepinnten Updateweg mit dem tatsächlich veröffentlichten Tag-Commit und Migration
0047. Die [Berichtsqualifikation](../implementation/PERIOD_REALIZED_GROSS_REPORT_QUALIFICATION.md)
verbindet Quellen, Referenz/Korrektur, PostgreSQL-Rennen und den echten Browserweg.

Die Nutzeranweisungen „Ok, umsetzen“ und „wenn prüfungen grün mergen und für den pc
verfügbar machen“ liegen vor. Aktuelle PR-Prüfungen, normale geschützte Integration
und erfolgreiche main-Prüfungen vor der Tag-Erzeugung setzen diese Bedingung um.
PR #249 wird als eigener Integritätsfix vorgezogen; der Performance-Diff ändert
kein Basiswertformular. Die neue obligatorische Owner-Browserqualifikation liegt
zusätzlich im bestehenden End-to-End-Workflow und akzeptiert keinen Skip oder Retry.

Reale Nutzerbestände und ihre Währungsabdeckung wurden dabei nicht geprüft oder
verändert. Deren bewusste Bestätigung und die fachliche Beobachtung des installierten
Ergebnisses bleiben getrennt. Die durch #260/#261/#263 vorhandene Journal-/Lesson-/
Evidence-Strecke und sämtliche ursprünglichen M8-Restanforderungen bleiben in
ihren maßgeblichen Einträgen erhalten.

### Definition of Ready der ausgeführten Fortsetzung

[ADR-S10-008](../decisions/ADR-S10-008-EXECUTION-CURRENCY-AND-PERIOD-REALIZED-GROSS.md)
hält die ausdrückliche Umsetzungsfreigabe des konkreten Währungs-/Periodenvertrags
fest. Der vorhandene Average-Cost-Owner wurde wiederverwendet; der additive
Execution-Währungsowner wurde auf PostgreSQL separat qualifiziert. API und UI
verwenden ausschließlich bestätigte Quellen für monetäre Beiträge. Synthetische
EUR-Fixtures und Berichtswährung belegen weiterhin keine Währung alter Nutzerdaten.

### Definition of Done und erhaltene Restanforderungen

Der enge technische Lieferumfang umfasst vollständige SELL-Beiträge, belegte
Kostenbasis, explizite Berichtswährung, Summe/Teilsumme, Datenabdeckung und dieselbe
Quellenbasis innerhalb einer Antwort. Testbefunde und verbleibende Gate-/
Betriebsgrenzen sind im [Qualifikationsnachweis](../implementation/PERIOD_REALIZED_GROSS_REPORT_QUALIFICATION.md)
konkret bezeichnet. Fertige Fachabnahme, Veröffentlichung und beobachteter Betrieb
bleiben eigenständig. Gewinner-/Verliererkohorten, Trefferquote, Durchschnitt/
Median, Profit-Faktor, Prozessbewertung, Diagramme und Export bleiben geplant;
Netto/FX/Equity/Drawdown und weitere Methoden benötigen eigene Verträge. Der
vorliegende Schnitt erklärt weder ursprüngliches M8 noch Bereich 7/8 als erledigt.

</details>
