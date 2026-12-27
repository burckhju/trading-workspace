# Alt-PR-Konsolidierung — belegter Main-Abgleich vom 27.11.2026

> **Erneut geprüft am 27.12.2026:** Die [aktuelle Fortschreibung](#fortschreibung-20261227)
> vergleicht die sieben verbliebenen Alt-PRs mit v1.5.76 und begründet sechs
> Schließungen nach gezielter Anforderungssicherung. #197 bleibt ausdrücklich
> offene Forschung. Die früheren Prüfstände unten bleiben historische Nachweise;
> Aufgabenstatusowner bleibt der [Product Backlog](../planning/PRODUCT_BACKLOG.md#pr-abgleich).

> **Lesestand 29.11.2026:** Die Abschnitte 1–10 einschließlich ihrer damaligen
> Ergebnisse, Draftstände, CI-Läufe und nächsten Schritte bleiben unverändert
> als historischer Snapshot vom 27.11. erhalten. Die spätere Integration,
> Veröffentlichung, übermittelte PC-Installation und geänderte Einstufung von
> #335/#341 sind in der [Fortschreibung vom 29.11.](#fortschreibung-20261129)
> belegt. Der [Product Backlog](../planning/PRODUCT_BACKLOG.md#pr-abgleich)
> bleibt die einzige Quelle des aktuellen Aufgaben- und Abnahmestatus.

## Auftrag, Nachweisgrenze und Ergebnis

Geprüfte Repositorybasis ist
[`eb7f89a30a1772f2c140c5a11cdfb0284d80fc3c`](https://github.com/burckhju/trading-workspace/commit/eb7f89a30a1772f2c140c5a11cdfb0284d80fc3c),
Tree `e96fd709a6525a9e7092a542570f94ff1614c7a3`. Der Live-Abgleich begann am
27.11.2026 um 23:25 Uhr Europe/Berlin. Ein vollständiger Git-Clone, alle neun
offenen PRs einschließlich Drafts, ihre vollständigen eigenen Diffs, aktuelle
Main-Dateien, Fachverträge, konkrete Testassertionen und GitHub-Run-/Jobdaten
wurden geprüft. Ein alter PR-Text zählt nicht als Implementierungsnachweis.

**Ergebnis:** Ein Alt-PR ist dokumentarisch vollständig ersetzt, vier sind
teilweise ersetzt, einer ist technisch eigenständig relevant, zwei sind in ihrer
ursprünglichen technischen Form überholt und einer ist extern blockiert.
Die genaue, ausschließliche Zuordnung steht in der Matrix unten. Es gibt keinen Grund, einen alten Gesamt-Diff
ungeprüft zu integrieren. Vier voneinander unabhängige Produkt-/Werkzeugschnitte
sind als neue Drafts vorbereitet; sie ändern keine produktiven Daten.

Diese Datei ist ein datierter technischer Prüfbericht. **Einziger Aufgaben- und
Abnahmestatusowner bleibt der [Product Backlog](../planning/PRODUCT_BACKLOG.md#pr-abgleich).**
Der [kanonische UX3-Vertrag](../ui/ux-3/README.md) und der
[Hebeltrader-Integrationsvertrag](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md)
werden nicht durch einen zweiten Regel- oder Aufgabenplan ersetzt.

Keine alten PRs wurden geschlossen, keine PRs gemergt, keine Kommentare
veröffentlicht, keine Workflows manuell gestartet oder wiederholt, keine Tags,
Releases, Deployments oder PC-Updates erzeugt. Die neuen Drafts erhalten ihre
normalen automatischen PR-Prüfungen. Keine Providerzustimmung, Quelle, Order,
P01-Bindung oder echte Buchung wurde verändert.

## 1. Neu verifizierter Ausgangsstand

| Gegenstand | Direkt erhobener Nachweis | Bedeutung |
|---|---|---|
| Main | `eb7f89a30a1772f2c140c5a11cdfb0284d80fc3c`, Merge #370 vom 25.11.2026 | Tatsächliche Codebasis, weiterhin `VERSION=1.5.55` |
| Neuester numerischer Versionstag | `refs/tags/v1.5.55` ist ein direkter Commitref auf denselben Main | Durch Git-Remote und GitHub-Git-Ref separat aufgelöst; kein angenommener `target_commitish` |
| Neuester GitHub-Release-Eintrag | [`v1.0.0-product-selection`](https://github.com/burckhju/trading-workspace/releases/tag/v1.0.0-product-selection), veröffentlicht 16.08.2026 | Releaseobjekt ist älter als der aktuelle Softwaretag. Annotiertes Tagobjekt `4b532974cfc3d2880b28eb249fc379876d9f58a7` zeigt direkt auf Commit `773201bcc0605f89e0817a297ada45b41020ec3e` |
| Offene PRs vor eigener Arbeit | Genau #187, #197, #205, #207, #220, #315, #335, #341, #342 | Vollständige Liste unter 100 Einträgen; acht Drafts, nur #220 kein Draft |
| Main-CI | Backend [45569606837](https://github.com/burckhju/trading-workspace/actions/runs/45569606837), Frontend [45569606801](https://github.com/burckhju/trading-workspace/actions/runs/45569606801), E2E [45569606742](https://github.com/burckhju/trading-workspace/actions/runs/45569606742): `completed/success` | Alle drei Pushläufe gehören genau zu `eb7f89a…`; Backend umfasst PostgreSQL, umask-Image und Renderer, E2E die vier regulären Jobs |
| Versionspublisher | [45573534512](https://github.com/burckhju/trading-workspace/actions/runs/45573534512) erfolgreich; direkter Tagread wie oben | Veröffentlichung des Tags belegt keine PC-Installation |
| PC | Betreiberreferenz vom 27.11. nennt installiertes v1.5.55 und dokumentierte P01-Produkt-/Listingbindung | In dieser Sitzung kein eigener PC-Readback. Letzter im Main öffentlich gebundener enger PC-Beleg ist vom 24.11. auf v1.5.54. Die spätere Betreiberreferenz wird weder als widerlegt noch als unabhängig erneut geprüft ausgegeben |
| P01 | Separat laufender Auftrag; Mapping, anschließende V2-Bewertung und Verbraucherabnahme bleiben getrennt | Keine Import-/Mappingschritte aus diesem Audit |

Der bestehende Tagpublisher erstellt nach erfolgreichen Main-Push-Gates einen
Versionstag. Er erzeugt nicht automatisch ein gleichnamiges GitHub-Releaseobjekt.
Deshalb sind beide oben genannten Versionsangaben miteinander vereinbar.

## 2. Konsolidierte Bereinigungsmatrix

A = vollständig durch Main ersetzt; B = teilweise ersetzt; C = eigenständig
relevant; D = ursprüngliche technische Form überholt; E = vollständiger Auftrag
fachlich oder extern blockiert. Jede Zeile hat genau eine Hauptkategorie.

| PR | Bereits in Main | Fehlende oder erhaltene Restarbeit | Kategorie | Empfohlene Aktion | Nachweis |
|---|---|---|---|---|---|
| [#205](https://github.com/burckhju/trading-workspace/pull/205) | Historienreader/API, offene und geschlossene Positionen, Originalzeit/-währung/-handelsplatz, Lücken, Quellenwahl, Originalbelege und Diagramm-/Browserfälle über #302/#306/#322 | Allgemeine rückwirkende Produktversorgung, echte Bestandsabdeckung und historische Maßstabsqualifikation fehlen; alter Seit-Kauf-/Basiswertumschalter ist nicht wortgleich umgesetzt | **B** | Keine zweite Historienfunktion. Zwei Entwicklungsworkflows verwerfen; relevante Datenversorgungs-/Maßstabsreste beim bestehenden Owner erhalten. Dann Original technisch schließbar | [Abschnitt 4](#4-positionskursverlauf-205), Main-Reader/Tests |
| [#315](https://github.com/burckhju/trading-workspace/pull/315) | Tatsächlicher Dokumentationsumfang vollständig in #314 kanonisiert, spätere B1/Q12-Produktschnitte vorhanden | Gesamtes UX3-Produkt und menschliche Abnahme bleiben offen, waren aber kein Runtime-Diff dieses PRs | **A** | Ohne Verlust seines Inhalts schließbar; keinen zweiten Hinweisvertrag integrieren. Historische Referenz erhalten | [Abschnitt 5](#5-ux3-und-koordination-315342), 10 Dokumentprüfungen und Typcheck |
| [#342](https://github.com/burckhju/trading-workspace/pull/342) | Masterkoordination, spätere UX-Integrationen und Fachstruktur A/#372 | Exakte historische Analyse-/Kandidatenrückwege, Selection→Run-Vertrag, M02, Coveragefläche, Abnahmen; M06/TP06 in neuen Drafts | **D** | Fünf alten Koordinationsdateien nicht unverändert mergen. Restanforderungen im bestehenden Backlog sichern, danach alten Snapshot schließen lassen | [Abschnitt 5](#5-ux3-und-koordination-315342), heutige Hosts und Quellen-DTOs |
| [#335](https://github.com/burckhju/trading-workspace/pull/335) | Historischer Währungsresolver, append-only Confirmation-Owner und regulärer Performancebericht; der Wartungshelfer fehlt | Atomarer Helfer technisch weiter sinnvoll; PC-Wrapper, Runtime-/Backupprüfung und Betreiberfreigabe separat erforderlich | **C** | Auf heutiger Basis als [#377](https://github.com/burckhju/trading-workspace/pull/377) neu qualifiziert. Reale Anwendung bleibt blockiert. Alten PR erst nach Ersatzintegration schließen lassen | [Abschnitt 7](#7-eur-bestandskorrektur-335), 28 Unit-/25 PostgreSQLfälle |
| [#341](https://github.com/burckhju/trading-workspace/pull/341) | E2E-Runneränderung bytegleich über #343 integriert | Offline-Quellenprüfung/Export fehlte; Collector, historische Kursqualifikation und Forschung weiterhin getrennt offen | **B** | Nur lokalen Vorbereitungsschnitt plus Privatschutz als [#375](https://github.com/burckhju/trading-workspace/pull/375) integrieren lassen; Runner-/alten Backlogdiff verwerfen | [Abschnitt 8](#8-provider-und-forschung-220341197), reine Offline-Module und 80 Fälle |
| [#187](https://github.com/burckhju/trading-workspace/pull/187) | Strenger Learning-Quellenowner, aktuelle Plan-/Preisachsen, versionierte Sitzungen, BSM-Grundmodell und F207-Evidenz | Eigenständige quellengebundene Einstiegsvorschau, Quellen-CRV/Banddiagnose/B07 und begrenztes Szenario fehlen weiterhin | **D** | Anforderungen erhalten, alte Quellen-/Kalender-/BSM-Parallelmodelle nicht übernehmen. Größere Folgen zuerst ownerkonform abgrenzen | [Abschnitt 6](#6-hebeltrader-187197207), konkreter alter Diff und heutige Owner |
| [#197](https://github.com/burckhju/trading-workspace/pull/197) | Keine seiner sieben Collector-/Repairdateien; bestehende Quellen-/Importversionierung und Governance | Private Originalquellen, heutige Rohdaten-/Rechtequalifikation, zertifizierte Historien und versionierter Forschungs-/Ausführungsvertrag | **E** | Als Forschung erhalten. Historisch ausgeführten Abruf anerkennen; öffentlichen Auto-Akquisitionsworkflow nicht übernehmen oder neu starten | [Abschnitt 6](#6-hebeltrader-187197207), damaliger Originaljob und heute leere Artefaktliste |
| [#207](https://github.com/burckhju/trading-workspace/pull/207) | Breite F207-Teilschnitte: Belege, Targets, Sessions, Skala, Original-BID/-Status, B04/B57, begrenzte Fristen/V2/Aktivierung/Delivery | B58-Quelle, B06/Schutz, vollständiges B05/B20, F207-5 und Gesamtbetriebs-/Fachabnahme | **B** | Tatsächlichen 40-Zeilen-Exporthelper verwerfen; fachliche Restanforderungen im bestehenden Vertrag/Backlog erhalten. Original danach schließbar, Baseline bleibt unvollständig | [Abschnitt 6](#6-hebeltrader-187197207), integrierte PRs #344–#365 |
| [#220](https://github.com/burckhju/trading-workspace/pull/220) | MS-/JPM-/gettex-Adapter, Resolver, Retention, spätere datierte Quellenqualifikation | Historische Recherche, aktuelle konkrete Instrumentabdeckung und notwendige Zugangs-/Nutzungs-/Originalstatusnachweise | **B** | Keine neuen gleichartigen Adapter. Veraltete Schemaanleitung korrigieren; Forschung und Rechteblocker erhalten. Original nach gesicherter Übernahme schließbar | [Abschnitt 8](#8-provider-und-forschung-220341197), vorhandene Provider und Tests |

Die Matrix umfasst genau neun PRs: **A: 1, B: 4, C: 1, D: 2, E: 1**.
Kategorien sind Entscheidungen, keine Fertigstellungsprozente.

## 3. Exakte Heads, Diffs und Mergefähigkeit

`Base` bezeichnet die lokal gegen heutigen Main berechnete Merge-base. Alle
vollständigen eigenen Dateidiffs wurden auf diesem Bereich gelesen, nicht
als rückwärts gerichteter Vergleich alter Dateibäume mit neuem Main.

| PR | Draft | Veröffentlichter Head | Merge-base gegen heutigen Main | Eigener Diff | Mergefähigkeit gegen Main |
|---|---|---|---|---|---|
| #187 | ja | `bad00a420f56994216ad1def6a580b00b0f5772f` | `eca87f428a86ac03a008183c15b1aecdb748800b` | 16 Dateien, +3237/−0 | `false` / `dirty` |
| #197 | ja | `08d2a5c9abe91ef518eb2c940eff9bbeceb073f8` | `aba5bff449bab980e487282bee155097018a3e25` | 7 Dateien, +682/−0 | `true` / `behind` |
| #205 | ja | `ba7f442a027c55fd3bb15ed6f77271690c8a9055` | `87d464f2d2b79d8ad08ca1f1951949cc62a49d38` | 3 Dateien, +352/−0 | `false` / `dirty` |
| #207 | ja | `85921b9a6db30028a25b9c69a3e9a97a50482c10` | `afdeaad0dcc57fa64e0b7933e144f2655e5f02bc` | 1 Datei, +40/−0 | `true` / `behind` |
| #220 | nein | `40da0f23dea50cf6c70f1232f61ffd83f825dd19` | `e001d7c68dad7e50fa3e42e4e2a50500edc69b9d` | 3 Dateien, +296/−4 | `true` / `behind` |
| #315 | ja | `d9d85f1af3159c4356c8773d076decbf1dc604e4` | `1883f7f330719453958f8be1dd51d48db816662e` | 5 Dateien, +1401/−1 | `false` / `dirty` |
| #335 | ja | `be746bfeb1b89846a127eaa3274662c8bab0ff05` | `fcca5539562a24c1c5e89ee510f3c4d8b509713f` | 4 Dateien, +1612/−0 | `true` / `behind` |
| #341 | ja | `52640616ed7ef0e8c91f945905ad3857ff263fed` | `d01c259f4b79fdfbdcec8743ececda035b69f9d1` | 10 Dateien, +1760/−5 | `true` / `behind` |
| #342 | ja | `5d3f017d8f65a51b26ad8aeab3ca1364eff1796c` | `b84544edabccbe5a9102ee883eb26ebf01f40f9a` | 5 Dateien, +390/−5 | `false` / `dirty` |

Bei #197/#207/#220/#335/#341 existieren aktuelle Testmergeobjekte mit Eltern
`eb7f89a…` und jeweiligem Alt-Head. Für diese fünf Testmerges lieferte der
direkte Check-Runs-Read **jeweils null Checks**. Historische Head-Runs sind
deshalb kein heutiger Main-Integrationsnachweis.

| PR | Aktueller Testmerge gegen `eb7f89a…` |
|---|---|
| #197 | `64bf4458a591871de25a55796a66252c122598a9` |
| #207 | `12c0fa6e520d7378ef80749e9ae68748ca81e6fe` |
| #220 | `322d10f522a9235c089ed47d67a7ddb8b61e8312` |
| #335 | `b6cc5caef4f3e19f4c9bfea11e6a2292143ca52f` |
| #341 | `f17eb44100f33ae277e9e34c2606ac3d804e7b4b` |

Die vier konfliktbehafteten PRs haben noch historische `refs/pull/*/merge`:
#187 `ca6f596f…` hat Basis `fbd77fb9…`, #205 `7871b2b0…` hat Basis
`eb443bdf…`, #315 `5bb4ace0…` hat Basis `1883f7f3…`, #342 `180abea8…`
hat Basis `6c0f9160…`. Ihre direkte Elternprüfung zeigt: Ein vorhandener
Merge-Ref ist allein kein gültiger Testmerge gegen heutigen Main.

### Alte CI, heute erneut gelesen

| PR | Historischer Headlauf vom | Backend | Frontend | E2E | Weitere historische Läufe |
|---|---|---|---|---|---|
| #187 | 2026-09-12 | [34690488439](https://github.com/burckhju/trading-workspace/actions/runs/34690488439) | [34690488560](https://github.com/burckhju/trading-workspace/actions/runs/34690488560) | [34690488455](https://github.com/burckhju/trading-workspace/actions/runs/34690488455) | — |
| #197 | 2026-09-13 | [34752894574](https://github.com/burckhju/trading-workspace/actions/runs/34752894574) | [34752894580](https://github.com/burckhju/trading-workspace/actions/runs/34752894580) | [34752894613](https://github.com/burckhju/trading-workspace/actions/runs/34752894613) | Research public history: [34752894596](https://github.com/burckhju/trading-workspace/actions/runs/34752894596) |
| #205 | 2026-09-13 | [34781508726](https://github.com/burckhju/trading-workspace/actions/runs/34781508726) | [34781508739](https://github.com/burckhju/trading-workspace/actions/runs/34781508739) | [34781508725](https://github.com/burckhju/trading-workspace/actions/runs/34781508725) | Position history development export: [34781506722](https://github.com/burckhju/trading-workspace/actions/runs/34781506722) |
| #207 | 2026-09-15 | [35032404812](https://github.com/burckhju/trading-workspace/actions/runs/35032404812) | [35032404811](https://github.com/burckhju/trading-workspace/actions/runs/35032404811) | [35032404809](https://github.com/burckhju/trading-workspace/actions/runs/35032404809) | Hebeltrader integration source snapshot: [35032404841](https://github.com/burckhju/trading-workspace/actions/runs/35032404841) |
| #220 | 2026-09-14 | [34885796940](https://github.com/burckhju/trading-workspace/actions/runs/34885796940) | [34885796699](https://github.com/burckhju/trading-workspace/actions/runs/34885796699) | [34885796621](https://github.com/burckhju/trading-workspace/actions/runs/34885796621) | — |
| #315 | 2026-10-31 | [41206859666](https://github.com/burckhju/trading-workspace/actions/runs/41206859666) | [41206859799](https://github.com/burckhju/trading-workspace/actions/runs/41206859799) | [41206859719](https://github.com/burckhju/trading-workspace/actions/runs/41206859719) | Version tag: [41206859749](https://github.com/burckhju/trading-workspace/actions/runs/41206859749) |
| #335 | 2026-11-08 | [42474024699](https://github.com/burckhju/trading-workspace/actions/runs/42474024699) | [42474024700](https://github.com/burckhju/trading-workspace/actions/runs/42474024700) | [42474024691](https://github.com/burckhju/trading-workspace/actions/runs/42474024691) | Version tag: [42474024694](https://github.com/burckhju/trading-workspace/actions/runs/42474024694) |
| #341 | 2026-11-11 | [42995060477](https://github.com/burckhju/trading-workspace/actions/runs/42995060477) | [42995060396](https://github.com/burckhju/trading-workspace/actions/runs/42995060396) | [42995060434](https://github.com/burckhju/trading-workspace/actions/runs/42995060434) | Version tag: [42995060466](https://github.com/burckhju/trading-workspace/actions/runs/42995060466) |
| #342 | 2026-11-13 | [43385779882](https://github.com/burckhju/trading-workspace/actions/runs/43385779882) | [43385779885](https://github.com/burckhju/trading-workspace/actions/runs/43385779885) | [43385779904](https://github.com/burckhju/trading-workspace/actions/runs/43385779904) | Version tag: [43385779996](https://github.com/burckhju/trading-workspace/actions/runs/43385779996) |

Alle genannten historischen Läufe sind erfolgreich, aber ausschließlich an
ihren konkreten Head und damaligen Checkout gebunden. Keine davon wurde als
Abschlussbeleg für einen neuen Diff oder heutigen Testmerge übernommen.

## 4. Positionskursverlauf #205

Main enthält #302 (`e8703a65…`), #306 (`2534d7c5…`) und #322 (`3397399e…`).
Das wurde durch PR-Metadaten, Git-Abstammung und tatsächliche Dateien geprüft.

- [Market-Data-Historienreader](../../backend/app/features/market_data/service/warrant_price_history.py)
  liest persistierte Samples und Quote-Beobachtungen. Originalzeit, Empfang,
  historische Identität, Provider, Listing/MIC, Währung und BID/ASK/LAST bleiben
  getrennt. Retention liefert höchstens die tatsächlich erhaltene Beobachtung.
  Keine interpolierte Historie aus einem letzten Cachewert; 10.000er-Samplebudget,
  verworfene Belege, vorhandene/untersuchte Samples und Kürzung sind sichtbar.
- [Positionsservice](../../backend/app/features/trade_position/service/price_history.py)
  verwendet effektive Ausführungen und den bestehenden Währungsresolver.
  Date-only erzeugt keinen erfundenen Mitternachtskurs. Ersetzte Ausführungen
  sind keine aktuellen Marker; fehlende Kaufwährung wird nicht aus Quotes geraten.
- [Registrierter GET](../../backend/app/features/trade_position/api/price_history.py)
  verwendet `REPEATABLE READ READ ONLY`, begrenzte Laufzeit und bestehende
  Kontextowner. Fehlender/fremder/stornierter Kontext, Konflikt, Speicherfehler
  und leere echte Historie haben unterschiedliche Antworten. Kein Providerabruf.
- [PositionPriceHistory](../../frontend/src/features/operational_workspace/components/PositionPriceHistory.tsx),
  `PositionPricePlot`, `PositionPriceHistoryEvidence` und `positionPriceHistory`
  zeigen Scatter ohne interpolierende Linie, Quellenwahl, Originaldezimalwerte,
  Zeit-/Qualitätsangaben und erhaltene Tabellen bei Chartfehlern.
  `TradeManagementPage` bindet die Fläche für offene **und** geschlossene Trades ein.

Konkrete Tests sind
[Market-Data-History](../../tests/unit/backend/features/market_data/test_warrant_price_history.py),
[Positionshistory](../../tests/unit/backend/features/trade_position/test_position_price_history.py),
[native PostgreSQL-History](../../tests/integration/backend/database/test_position_price_history_postgres.py)
und [Browserhistory](../../tests/e2e/position-price-history.spec.ts).
Sie prüfen unter anderem Originalzeiten/MIC, falsche Identitäten, Währungen,
Korrekturen, Teil-/Vollverkauf, Read-only-Verhalten, geschlossene alte Positionen,
Quellenüberlagerungen, Datumspräzision, Chartfehler, Tastatur und Zoom.

**Erhaltene Grenze:** Kein allgemeiner rückwirkender Feed für abgelaufene
Optionsscheine und kein aktueller privater Bestandsnachweis. Der alte Entwurf
`SINCE_ENTRY`/Basiswertumschalter ist nicht wörtlich implementiert; heutiger
Vertrag bietet alle gespeicherten Punkte oder Zeitfenster und einen getrennten
Basiswertchart. Die ursprünglichen Vorschläge bleiben erhalten; ihre weitere
Umsetzung oder Ablösung benötigt eine ausdrückliche Produktentscheidung.
Produktmaßstabswechsel sind keine eigene historische
Seriendimension; weitere Skalenqualifikation gehört zum bestehenden Product-/
Market-Data-Owner und darf P01 nicht parallel verändern.

Die beiden alten Entwicklungsworkflows exportieren Quelltext beziehungsweise
Testwerkzeuge. Sie beschaffen keine Produktgeschichte und werden nicht übernommen.

## 5. UX3 und Koordination #315/#342

### Genau ein verbindlicher Hinweisvertrag

#314, Merge `d80bd45d84d845aa920a7eac5b19a7fe6cd63307`, erhält den gesamten
Dokumentumfang aus #315 unter [docs/ui/ux-3](../ui/ux-3/README.md): 79 Befunde,
vier Typpräzisierungen, 24 Abnahmezuordnungen und den gemeinsamen Folgeplan.
Inhaltsfamilien, Darstellungsart, Ownergrund, Ursache/Wirkung/Aktion,
Herkunft, unbekannter Schreibausgang und bestätigter Write ohne Readback bleiben
getrennt. Ein technischer Reason allein beweist keine Berechnungssperre.

Neu ausgeführt: `node docs/ui/ux-3/verify-docs.mjs`, **10/10 erfolgreich**,
855 lokale Dateilinks, 29 Markdownanker, 58 Tabellen und vollständige
24-Fälle-Zuordnung. Der strikte Dokumenttypcheck ist ebenfalls erfolgreich.
Keine parallelen Runtimeimporte oder konkurrierenden B/C/D-Pläne gefunden.

Main-Produktteile: #320 (`91ebbc0f…`) mit
[NoticeCard](../../frontend/src/shared/notices/NoticeCard.tsx) und dem
lesenden Währungspiloten; #324 (`7399bcca…`) mit Q12-Hinweisen in
`ProductValuationPanel`; #326 (`a68b3a92…`) mit Statusdarstellung in
`PositionDetails`. Das ersetzt nicht alle noch geplanten UX3-Produktfälle.

### Veralteter Koordinationssnapshot, echte Reste

#342 ist ein v1.5.46-Snapshot in fünf bestehenden Koordinationsdateien.
#313/#321 und insbesondere #372 (`febeb922…`, Fachstruktur A) sind inzwischen
integriert. Heutige Hosts `TradeManagementPage`, `OperationalWorkspacePage`,
`TodayPage`, `TradeWorkspaceNavigation`, `WorkspaceEntryPages` und
`Application` verwenden die konsolidierte Struktur; unter anderem
`ui-fachstruktur-navigation.spec.ts` prüft sie. Ein alter Dokumentmerge darf
diese neue Struktur nicht rückwärts überschreiben.

Die folgenden konkreten Anforderungen bleiben beim bestehenden Owner erhalten:

1. `TradeSourcesView::Analysis` zeigt historische Analyse-/Kandidaten-IDs,
   aber keinen qualifizierten exakten Hin-/Rückweg. Keine Latest-Aliasse erfinden.
2. `trade_position/service/resolvers.py::ResolvedWorkspaceSelection` übergibt
   keine `run_id`, obwohl der Resolver die Auswahl intern daran prüft. Ein
   historischer Auswahlrun-Link braucht einen additiven qualifizierten Source-Read.
3. M02: Health-Teilreadfehler werden derzeit zu `health=null`. Eine geschlossene
   Position darf nur aus gültigem Ownerkontext folgen, nicht aus 404/leeren Alerts.
4. Die Positionscoveragefläche benötigt den vorhandenen Quote-Coverage-Owner,
   einen abgegrenzten Readtyp/Hostslot und korrekte Populationen/Invalidierung.
5. Menschliche Bedien-, Screenreader-, Touch- und Fachabnahmen sowie weitere
   Entscheidungsqualitätskriterien sind keine Folge grüner technischer Tests.

Zwei eindeutig geregelte Reste wurden unabhängig vorbereitet:

- **M06 / #374:** `TradeAlertsPanel` erklärt nur bei `INVALIDATED` den tatsächlichen
  gespeicherten Ownergrund. Legacy-Kursbezug und abgelöste Risiko-/Identitätsbindung
  sind getrennt; fehlende/unbekannte Gründe bleiben neutral. Originalcode und
  Belege bleiben aufklappbar, OPEN/RESOLVED und Delivery unabhängig. 70 lokale
  Tests, Lint/Format/Typecheck erfolgreich.
- **TP06 / #376:** `PlanPurchaseStatus` erklärt fehlende Daten als ungeklärten
  Kaufstatus und verweist auf den vorhandenen Aktualisieren-Button. Keine
  unbelegte Backendupdatepflicht, kein neuer Read/Write. 21 lokale Tests und
  die gleichen statischen Frontendprüfungen erfolgreich.

Beide verwenden Repository-Node 22.16.0. Ein früherer Hosttest unter Node 24
scheiterte an einem AbortSignal-Realm-Konflikt; unter der vorgesehenen Nodeversion
bestand die gesamte betreffende Suite. Kein Testschutz wurde dafür geändert.

## 6. Hebeltrader #187/#197/#207

### #187: Anforderungen nicht mit Monitoring gleichsetzen

Der alte Diff ergänzt eigene Plan-/Preis-/Kalendermodelle, API-Leser,
Frontend-Panel und Tests. Der direkte Learning-ORM-Zugriff im alten Trade-Plan-
API würde heute den strengeren
[Learning-Quellenowner](../../backend/app/features/learning/application/hebeltrader_source_reader.py)
umgehen: genaue Version, Workspace/Instrument, ACCEPTED/VALID-Import,
Datei-/Batch-/Hashbindung, Rohherkunft und historische Supersession.
Main besitzt außerdem `analysis/domain/vanilla_iv.py` mit eigenem
`BSM_CONTINUOUS_YIELD_ACT365_V1` sowie versionierte Sitzungsowner.

Erhalten werden: Auswahl vorhandener bestätigter Quellen ohne neue Modellfelder,
unveränderte Marken und getrennte Preisachsen, historisches Quellen-CRV,
`2*T1-T2` gegen GD200 ausdrücklich als Diagnose, gesonderte 50/50-Ask-CRV-/
2%-Einstiegsvorschau, unbekannte Zielhistorie, ausdrückliche Planerzeugung und
getrennte theoretische Szenarien. Das aktuelle gleichwährungsgebundene BSM-Modell
belegt keine FX-/Quanto-Unterstützung. B07 bleibt separat; B08 bleibt aus der
bestätigten Positionsbaseline ausgeschlossen. Ein bestätigter Z1-Treffer darf
nicht auf einen schon ausgeführten SELL reduziert werden.

### #197: historische Akquisition ist belegt, Datenqualifikation nicht

Alle sieben Collector-/Repair-/Workflowdateien fehlen in Main. Der damalige
[Originaljob 103712335946](https://github.com/burckhju/trading-workspace/actions/runs/34752894596/job/103712335946)
wurde neu gelesen: Testmerge `0632c08689b63f6b17a7445bfd6ca9c277455bd3`,
23 Offline-Tests erfolgreich, Zeitraum 01.10.2024–11.09.2026, **113/113
Listinganfragen plus ECB abgerufen**. Daneben stehen **41 Null-Sitzungen,
0 echte Daily-Reparaturen und 41 rekonstruierte Stundenraster**; der Job weist
`certified_daily_close_claim=false` ausdrücklich aus.

Das damalige Artefakt `10315962663` hatte 400 Dateien, 2.688.684 Byte und den
Joblog-Hash `2d1935ca21dc0fea8cdda2bb0923ba29810a6e2ab95536f8596915f271603e37`.
Die heutige Artefaktliste zu diesem Run ist leer. Es wurde kein ZIP erneut
gehasht. Daher weder „nie beschafft“ noch „vollständige qualifizierte Historie“.
Der Repair erkennt vorhandene Nullzeilen, nicht automatisch fehlende Kalendertage.

Private 135 PDFs, Regeloriginal und v0.6-Paket standen hier nicht zur Verfügung.
Aktuelle Zugangs-/Speicherrechte, Instrument/Listing, Währung/Einheit,
Kapitalmaßnahmen und Sitzungsabdeckung bleiben zu qualifizieren. Die eigene
Forschungsvariante mit 25%-Z1, Peak-/ATR-/SMA-/Swing-Annahmen ist nicht die
bestätigte B01–B58-Baseline. Ein lokaler privater Collector und reproduzierbarer
Studienvertrag wären eigenständige Folgeschnitte; der alte öffentliche Autojob
wird nicht unverändert in Main genommen oder erneut gestartet.

### #207: der alte Diff enthält nur einen Helper

Der veröffentlichte eigene Diff besteht ausschließlich aus 40 Zeilen
`.github/workflows/hebeltrader-baseline.yml`. Die im alten Body beschriebenen
62 lokalen Implementierungsdateien sind darin nicht nachgewiesen. Spätere
Main-Implementierung wird deshalb über ihre tatsächlichen Integrationen belegt:

| Bereich | Main-Integration | Code / konkrete Testfamilie |
|---|---|---|
| Historische Positions-/Ausführungsbelege, ursprüngliche Gruppe und Basiswertbeiträge | #344 `e6738c29…` | `trade_position/{domain,service,persistence}/hebeltrader_evidence.py`, `hebeltrader_coverage.py`; Coverage-/Monitoring-Basis-/Source-Reader-Tests |
| Dauerhafte Z1/Z2-Treffer und getrennte Schutzgrundlage | #345 `6efa74d3…`, Migration 0051 | `position_monitoring/domain/hebeltrader_targets.py`, Services/Persistenz; Targets-/API-/PostgreSQLfälle; kein Schutzvorschlag aus bloßer Schutzgrundlage |
| Historische Eingangsqualifikation | #346 `1d63d001…` | `market_data/service/hebeltrader_history.py`, Target-Inputreview; Tageshoch nicht als Intradaybeweis |
| Verifizierte Basiswertsitzungen, Zeitzone, Tag 0 und Lücken | #347 `19a10ad4…`, Migration 0052 | Session-Evidence-Owner, `hebeltrader_sessions.py`; Sitzung 20 erst nach tatsächlichem Schluss |
| Original-BID, Seitenzeit, exakte Altersgrenze | #348 `62d9dc83…` | `hebeltrader_original_bid.py`; Zukunft/900s/Retention/Identitäts-/DST-Fälle |
| Historischer Produktmaßstab | #349 `003f9a4d…`, Migration 0053 | Product-Scale-Evidence, `hebeltrader_product_price_scale.py`; kein Produktmaßstab aus Basiswertsplit allein |
| Originalmarktstatus und unabhängiges Statusjournal | #350 `c914fb2d…`, #351 `fdba5b51…`, Migration 0054 | `hebeltrader_live_market_status.py`; `OBSERVED_AT_INSTANT` ohne erfundene Gültigkeitsdauer |
| Strenger B04/B57-Verlustkern und Episoden | #352 `37294a59…`, Migration 0055 | `hebeltrader_loss.py` und Services; Lücke keine Erholung, neue Episode erst nach echter qualifizierter Entwarnung |
| B05/B17–19-Rechnung | #353 `02eb6e1c…` | `hebeltrader_deadlines.py`; 19/20/21 Sitzungen, Deckung, DST; B20 nicht damit abgenommen |
| V1/V2-Indikation und begrenzte Produktfristreviews | #357 `412f6843…`, #358 `dc68a7b3…`, #365 `e335a42f…` | `indicative_entry.py`, `indicative_policy.py`, `indicative_recovery.py`, Deadline-Reader/Delivery; eigene Qualitätsgrenzen |
| Begrenzte Aktivierung und Zustellung | #359 `7c360b65…`, spätere V2-Anpassung | vorhandener Aktivierungshelfer, Runtime/Runner und Notification-Lifecycle; synthetische Tests senden keine echten Nachrichten |
| Produktende versus Zahlungstag, erneute Auswertung gespeicherter Originale | #368 `c7db441d…` | Product-Dokumentparser/-reparse; Originalbytes/Hash/Abrufzeiten bleiben erhalten |

### Sechs unterschiedliche Nachweisstufen

| Umfang | Implementiert / technisch getestet | Fachlicher Quellenstand | Aktivierung / realer Bestand | Noch nicht vorhanden oder belegt |
|---|---|---|---|---|
| Belege und Z1/Z2 | Ownerpfade und dauerhafte Treffer vorhanden; gezielte Kernfälle lokal erfolgreich, PG/UI-Fälle vorhanden | Synthetische Vertragsnachweise, keine vollständige private historische Belegkette | Keine neue Aktivierung; dokumentierter 22.11-Readback ohne Target-Assessments | Vollständige persönliche Quellen, Schutzboden/Bekanntgabe/Folgeüberwachung |
| B04/B57/B58 | Strenger Kern und Originalreader vorhanden, Grenz-/Episodenfälle lokal grün | **Keine reale positiv qualifizierte B58-Produktionsquelle** | Strenger Umfang im dokumentierten Readback deaktiviert; keine eigene PC-Prüfung | Quellenzeit, Statusgeltung, persönliche Historien und Gesamtfreigabe |
| V2-Indikation | Eigene begrenzte Regel, Episode, Qualitätsboden und Delivery getestet | Bekannte Annahmen bleiben sichtbar, keine strenge B58-Ersatzqualifikation | Repository dokumentiert V2-Betrieb und P02-Befund vom 24.11.; hier nicht neu gemessen | P01 separat, Gesamtdepot-/Fach-/Zustellabnahme |
| Produktfristen | Rechner und begrenzte V2-Erinnerung vorhanden/testbar | `B05_PARTIAL_B20_UNVERIFIED`, keine erfundene Uhrzeit | Teil des dokumentierten V2-Betriebs, keine vollständige B05-Freigabe | Exitlisting, Kalenderdeckung und individueller Schluss |
| F207-5 | Teilpfade für Episode/Outbox/Deduplizierung/Versionsfamilie vorhanden | Kein vollständig abgenommener gemeinsamer Meldungs-/Reaktionsvertrag | Kein Komplettregelwerk aktiviert oder real abgenommen | gesehen/abgelehnt/ausgeführt, Gesamtpriorisierung und Betriebsabnahme |

Der echte Produktionskatalog in
[`hebeltrader_b58_sources.py`](../../backend/app/features/position_monitoring/service/hebeltrader_b58_sources.py)
bleibt **`QUALIFIED_B58_PATHS = ()`**. Synthetische Registryeinträge oder Payloads
ändern das nicht. 900 Sekunden BID-Alter sind keine Status-TTL. V2 hat einen
eigenen begrenzten Zeit-/Empfangsvertrag und öffnet B58 nicht.

**B06 ist nicht vollständig implementiert:** benötigt dauerhaften Z1-Bezug,
20 abgeschlossene Basiswertsitzungen ab Z1/Tag 0 und den höheren gültigen
Schutzboden aus bestehendem Schutz, persönlichem Basiswerteinstieg und
0,8 × ursprünglichem Z1, einschließlich Bekanntgabe, Folgeüberwachung und
Korrektur. `DYNAMIC_STOP_V1` ist eine andere ATR-Policy. Das ist kein sicherer
kleiner Formelpatch; ein abgegrenzter Anschlussvertrag bleibt nötig.

## 7. EUR-Bestandskorrektur #335

Der Zweck ist eine **heutige ausdrückliche Währungsdeklaration** für einen
exakt bekannten historischen UNKNOWN-Kaufbestand, keine rückdatierte
Bestätigung. Der ursprüngliche 606-Zeilen-Helper und die Owner-/Testpfade wurden
vollständig gelesen. Currency-Owner/Resolver, Evidence-Repositories und
RealizedGrossSnapshotReader sind seit #335-Basis `fcca5539…` unverändert;
Main enthält den Helper bislang nicht. v1.5.55 qualifiziert aktuelle
Listingeinheiten und ersetzt keine historische Ausführungswährung.

Der Folge-Draft [#377](https://github.com/burckhju/trading-workspace/pull/377)
behält diese Architektur bei:

- Nur effektive BUYs nicht stornierter Trades, exakte Workspace-/Produkt-/
  Trade-/Executionbindung; Menge muss allen UNKNOWN-BUYs des gebundenen Bestands
  entsprechen. Vorhandene Bestätigung, Geschichte oder widersprechende Quelle
  verhindert die neue Behauptung.
- Vollständiger regulärer Berichtsbasisfingerprint; NOWAIT-Tabellen- und
  deterministische Ownerlocks; einzelne Ownercommits lösen Savepoints innerhalb
  genau einer äußeren Transaktion. Fehler vor deren Commit rollen alles zurück.
- Nur neue append-only `USER_CONFIRMED`-Datensätze; Originalpreise, Mengen,
  Ausführungen, historische Belege und SELLs bleiben erhalten. Keine zweite
  Kostenbasis- oder Performanceformel; Auswirkungen kommen aus dem vorhandenen
  qualifizierten Währungsresolver.
- Deterministische Requests, vollständige Replayprüfung, Rekonstruktion der
  Ausgangsbasis durch Entfernen nur der eigenen neuen Belege und exakte
  Report-Postconditions. Teilwiederholung, spätere Ersetzung und fremde Belege
  werden nicht überschrieben.
- Frische Read-only-Prüfung nach Commit; verlorene Commitbestätigung und
  fehlgeschlagene Nachprüfung werden ausdrücklich als unsicherer Ausgang
  beziehungsweise verifizierungsbedürftiger Commit ausgegeben, nie als
  behauptetes „nichts geschrieben“.

**Zusätzlich gegenüber #335:** acht Unitfälle prüfen den echten `run()`-
Kontrollfluss an diesen Commitgrenzen; die alten Fälle mockten dort `run()`.
Die technische Dokumentation korrigiert die unbelegte Installationsannahme und
benennt den fehlenden PC-Wrapper. Ein Planhash erklärt nicht, dass Originalinventar,
Backup, Runtime, `update.lock`, `pending` oder Betreiberberechtigung geprüft wurden.

Lokal sind **28 Helfer-Unitfälle**, mit bestehenden historischen Currency- und
Performancefällen **104 Fälle insgesamt**, sowie **25/25 native PostgreSQL-
Integrationsfälle** erfolgreich. Die PostgreSQL 16.2-Instanz wurde eigens lokal
erzeugt, echte Migrationen und Owner-APIs liefen auf synthetischen zufälligen
Testdatenbanken, HTTP-Transporte waren gesperrt. Laufzeit 118,67 Sekunden;
Instanz danach beendet. Die reguläre PR-CI prüft PostgreSQL 17 zusätzlich.
Ein anfänglicher Lauf ohne Test-URL übersprang 25 Fälle und zählt nicht als Erfolg.

**Realer Betrieb bleibt blockiert:** qualifizierter privater Wrapper,
validierte Sicherung, wiederherstellbarer Zustand, genaue Runtime-/Planbindung,
separate Betreiberfreigabe und koordiniertes Wartungsfenster. Die breiten
Tabellenlocks würden einen späteren echten P01-Import berühren; hier wurden
sie ausschließlich an synthetischen Daten ausgeführt.

## 8. Provider und Forschung #220/#341/#197

### Vorhandene Adapter, keine doppelte Implementierung

Main enthält [Morgan Stanley](../../backend/app/providers/morganstanley/),
[JPMorgan](../../backend/app/providers/jpmorgan/) und
[gettex delayed](../../backend/app/providers/gettex_delayed/) sowie den
vorhandenen `quote_runtime`-Resolver und `retained_quotes`-Owner.
Relevante Integrationen: #224 `f95f60d6…`, #228 `9a7944ee…`, #237 `022f4953…`,
#242 `16e2feec…`, #247 `baee6f81…`, #305 `7ab6eea2…`.

| Quelle | Tatsächlicher Code-/Datenvertrag | Offene Grenze |
|---|---|---|
| MS | Gebundene Streams, getrennte BID/ASK, Nullseite bleibt fehlend; Originalzeittext erhalten | Volle lokale Zeit ohne qualifizierte Zeitzone; `observed_at=None`, Marktstatus UNKNOWN; keine B58-Quelle |
| JPM | Gebundene/dynamisch geprüfte Produktstreams, eigene geschützte persönliche Zustimmung, getrennte Seiten | Uhrzeittext ohne qualifiziertes Datum/Zeitzone; Rendererempfang ist keine Originalzeit; keine neue Zustimmung durch diesen Audit |
| gettex | Headerlose 7-Feld-CSV, MUND/MUNC, Original-UTC-Fenster, vollständige GZip-Prüfung, ISIN-Isolation, gemeinsamer Cache, Rate-Limits/Retention | Default aus/Privatbestätigung nötig; Marktstatus UNKNOWN; tatsächliche heutige Instrumentquote und B58-Frische nicht aus Dateiliste ableitbar |
| Weitere im Alt-PR genannte Anbieter | Historische Onvista-/ARIVA-/UniCredit-/FactSet-/SIX-/Infront-Recherche | Keine neue lizenzierte Kursversorgung oder aktuelle Instrumentpayload-Qualifikation in dieser Sitzung |

Direkt gelesene Tests: `test_morganstanley_runtime.py`,
`test_jpmorgan_runtime.py`, `providers/gettex_delayed/test_parser.py`,
`test_gettex_delayed_adapter.py`, `test_gettex_retention_regression.py`.
Sie prüfen unter anderem fehlende Zeiten/Seiten, feste Identität, deaktivierte
Quelle ohne Netzwerk, Mitternacht, CRC, falsches Fenster, Cachedeckung,
429-Backoff, unveränderte gebundene Quelle und Erholung nach Sperre.

Dateicache und Abrufsperren sind prozesslokal. Der ursprüngliche Vorschlag
eines dauerhaften zentralen Dateicheckpoints ist damit nicht umgesetzt;
dieser Rest bleibt beim vorhandenen Providerowner und benötigt vor einer
Umsetzung einen konkreten Bedarfs-, Speicher- und Rechtevertrag.

Die inzwischen überholte [GETTEX_SCHEMA_PROBE](../GETTEX_SCHEMA_PROBE.md)
wird in diesem Dokumentationsschnitt als historische Discovery eingeordnet und
auf die vorhandenen Adapter/Tests verwiesen. Die alten Prüfanforderungen bleiben
lesbar, aber der falsche erneute Implementierungsauftrag entfällt.

### Begrenzte aktuelle öffentliche Quellenprüfung

Am 27.11. wurden nur offizielle Informationsseiten gelesen:
[gettex-Bedingungen](https://www.gettex.de/en/trading/delayed-data/),
[gettex-Dateiliste](https://www.gettex.de/en/trading/delayed-data/pretrade-data/),
[Onvista-Bedingungen](https://www.onvista.de/nutzungsbedingungen) und
[MS-Bedingungen](https://zertifikate.morganstanley.com/nutzungsbedingungen/).
Die gettex-Liste zeigt aktuelle MUND-/MUNC-Dateinamen bis 27.11., 22:00 UTC.
Keine Kursdatei wurde heruntergeladen und keine Erklärung abgegeben.
Gettex beschränkt die angegebene Nutzung auf private natürliche Personen ohne
Weitergabe; Onvista verlangt in Abschnitt 6 Einwilligung für automatisierte
Abfragen; MS bezeichnet Preise als indikativ. Das sind Quellenhinweise,
keine neue rechtliche Freigabe oder Provideraktivierung.
Die untersuchte JPM-Produktseite war über den Webreader nicht zugänglich;
dies belegt keinen allgemeinen Ausfall oder fehlenden PC-Zugang.

### #341: Runnerfix vorhanden, Offlinevorbereitung fehlte

Die E2E-Workflowdatei ist zwischen #341-Head und aktuellem Main bytegleich.
#343 (`b84544ed…`, Einzelcommit `f4cbd59c…`) hat die Runnerkorrektur bereits
integriert. Die vier anderen Vorbereitungsmodule und zwei Tests fehlten dagegen
vollständig. Der alte Gesamt-Diff wird nicht übernommen.

Der isolierte [Draft #375](https://github.com/burckhju/trading-workspace/pull/375)
ergänzt einen lokalen Quellenvertrag im bestehenden Learning-Owner:
striktes explizites JSON, getrennte Preisachsen, unveränderte Decimallexeme,
DATE_ONLY, Sollanzahl/Dubletten und deterministische Manifest-/CSV-/Datenbedarfe.
`NOT_COMPUTED`, `UNVERIFIED_LISTING`, `NOT_SELECTED` und
`DECLARED_NOT_REHASHED` verhindern erfundene Markt-/Ergebnisqualifikation.
Kein Netzwerk, keine DB, Settings, Provider, operativen Imports oder Commands.

Private Ausgaben werden außerhalb jedes erkennbaren Git-Checkouts einschließlich
Worktree-/Submodule-/bare-/Symlinkpfad verlangt. Neuer POSIX-Ordner 0700,
Dateien 0600, exklusive Erstellung, Manifest zuletzt, keine Quellwerte/Pfade auf
stdout/stderr, CSV-Formelneutralisierung bei unverändertem JSON-Original.
Die neue Exportversion v2 erklärt diesen Unterschied zum alten Entwurf.

**Lokal:** vollständiges Ruff/Black und strict mypy für 683 Quelldateien erfolgreich.
Von 80 gezielten Fällen bestanden 67; 13 positive Dateiausgaben wurden durch den
vorgesehenen Git-Schutz in der umschließenden Executor-Arbeitskopie abgewiesen.
Das ist kein erfolgreicher Gesamtlauf. Keine Abschwächung oder Testentfernung;
positive Ausgaben müssen in regulärer CI außerhalb Git bestehen. Getestete
Umasks sind 000 und 077; extreme andere Werte begründen keine Erfolgsgarantie.

Der Adapter ist kein XLSX/PDF-Collector, historischer Quote-Backfill, Backtest,
Handels-/Ausführungsmodell oder Rendite-/Trefferquotenbericht. Quellenrechte,
Settlement-/KO-/Finanzierungsevidenz und Datenabdeckung bleiben eigenständig.

## 9. Neue unabhängige Drafts und tatsächliche Prüfungen

| Draft | Veröffentlichter Head | Lokal geprüfter identischer Tree | Begrenzter Stand |
|---|---|---|---|
| [#374 M06](https://github.com/burckhju/trading-workspace/pull/374) | `8f46e87d1fc791b8d48263d8f6f9d5e164935ed0` | `c977f1c3a5022d7dfd101bc04cab98618b51f69c` | 2 Dateien, 70 Tests, Frontendstatik erfolgreich |
| [#375 Offlinequellen](https://github.com/burckhju/trading-workspace/pull/375) | `84d5b030108bba7814332eb68d99d2ff54295183` | `7ba5072efbb49ac0560bf1ee552407448f9d91d8` | 8 Dateien, 67 lokale Tests erfolgreich / 13 echte Umgebungsblockierungen; vollständige Pythonstatik erfolgreich |
| [#376 TP06](https://github.com/burckhju/trading-workspace/pull/376) | `efbcb8052b6a30bddf2e75e950981df25178a6c0` | `6cac9a70efaf9c5a4a3315edb69ffba3ad57e70b` | 2 Dateien, 21 Tests, Frontendstatik erfolgreich |
| [#377 EUR-Recovery](https://github.com/burckhju/trading-workspace/pull/377) | `20266a7c99c259bf3c7f9d4c1c23a6295da3f0f5` | `e204ba34266c415c896fee8c1fd9e6a4c4d949ba` | 4 Dateien, 104 Unit-/Fachfälle sowie 25 PostgreSQLfälle erfolgreich; Pythonstatik erfolgreich |

Alle vier haben ausschließlich `eb7f89a…` als Basis. Keine Abhängigkeit auf
einen anderen neuen Featurebranch. Direkter Gitpush war mangels CLI-Credential
nicht verfügbar; die autorisierte GitHub-Verbindung publizierte jeweils genau
den lokal geprüften Tree. Unterschiedliche lokale/Remote-Commitkennungen werden
deshalb nicht gleichgesetzt. Für Integration zählt der veröffentlichte Head.

Zusätzlich auf unverändertem Main: **648 verschiedene F207-Tests bestanden**,
32 bestehende Managed-PC-Aktivierungsfälle übersprungen wegen des unveränderten
Outside-Git-Fixtureschutzes. Die 453er Kern- und 195er Ergänzungsauswahl werden
nicht mit Wiederholungsläufen doppelt gezählt. **23 #197-Offline-Tests** bestanden
ohne Netzabruf. **9 Version-/Publicationguards** bestanden.

Lokale `verify-release-readiness.sh` scheitert an fehlendem Docker. Es wird weder
eine lokale vollständige Container-/Browserqualifikation noch Releasebereitschaft
behauptet. Die vorgesehenen PR-Gates liefern PostgreSQL 17, Backend-Coverage,
Frontend-Coverage/Build, vier E2E-Jobs und Versionsschutz auf dem eigenen Head.

### Aktuelle PR-CI wird separat an tatsächliche Checkouts gebunden

Snapshot vom 27.11.2026, 23:47 Uhr Europe/Berlin: Frontend, E2E und Versionsgate
sind für alle vier veröffentlichten Heads erfolgreich. Backend läuft jeweils
noch; insbesondere sein abschließendes Test-/Coverageergebnis wird hier nicht
vorweggenommen.

| Draft | Backend | Frontend | E2E | Versionsgate |
|---|---|---|---|---|
| #374 | [46077247671](https://github.com/burckhju/trading-workspace/actions/runs/46077247671), läuft | [46077247676](https://github.com/burckhju/trading-workspace/actions/runs/46077247676), erfolgreich | [46077247680](https://github.com/burckhju/trading-workspace/actions/runs/46077247680), erfolgreich | [46077247681](https://github.com/burckhju/trading-workspace/actions/runs/46077247681), erfolgreich |
| #375 | [46077410945](https://github.com/burckhju/trading-workspace/actions/runs/46077410945), läuft | [46077410916](https://github.com/burckhju/trading-workspace/actions/runs/46077410916), erfolgreich | [46077410973](https://github.com/burckhju/trading-workspace/actions/runs/46077410973), erfolgreich | [46077410977](https://github.com/burckhju/trading-workspace/actions/runs/46077410977), erfolgreich |
| #376 | [46077677205](https://github.com/burckhju/trading-workspace/actions/runs/46077677205), läuft | [46077677161](https://github.com/burckhju/trading-workspace/actions/runs/46077677161), erfolgreich | [46077677188](https://github.com/burckhju/trading-workspace/actions/runs/46077677188), erfolgreich | [46077677132](https://github.com/burckhju/trading-workspace/actions/runs/46077677132), erfolgreich |
| #377 | [46077872951](https://github.com/burckhju/trading-workspace/actions/runs/46077872951), läuft | [46077872891](https://github.com/burckhju/trading-workspace/actions/runs/46077872891), erfolgreich | [46077873001](https://github.com/burckhju/trading-workspace/actions/runs/46077873001), erfolgreich | [46077873007](https://github.com/burckhju/trading-workspace/actions/runs/46077873007), erfolgreich |

Die Frontend-Logs belegen jeweils 212 Testdateien: 2.851 bestandene Tests für
#374, 2.838 für #375, 2.839 für #376 und 2.838 für #377. Je PR enthält der
E2E-Smoke 208 bestandene und fünf übersprungene Fälle; die zusätzlichen
PostgreSQL-Ownerjobs für Realized-Gross, Journal/Evidence und Candidate-Governance
sind erfolgreich. Die Checkoutzeilen dieser Jobs zeigen die untenstehenden
Testmerges; deren direkt gelesene Eltern sind jeweils Main und der PR-Head,
der Tree ist identisch zum jeweiligen Head. Das Versionsgate im PR veröffentlicht
keinen Tag.

Die vollständigen Run-/Job-/Checkoutnachweise werden in den jeweiligen
Draftbeschreibungen fortgeschrieben, ohne Quellcommit oder Tests zu verändern.
Dieser Bericht überträgt keine alten grünen Läufe auf einen neuen Head.
Ein laufender oder ausgelassener Job ist kein erfolgreicher Nachweis.
Die bei Erstellung zurückgelesenen Testmerges sind:

| Draft | Tatsächlicher Testmerge | Erwartete Eltern |
|---|---|---|
| #374 | `27edd9673f9ec7ac414e3d491fa35b106d81b1c7` | `eb7f89a…` und `8f46e87d…` |
| #375 | `7084c4da0b8b61c67936149eb01052154223f058` | `eb7f89a…` und `84d5b030…` |
| #376 | `f69012ee31086382a17b0abc6ee9c17ee4b800f8` | `eb7f89a…` und `efbcb805…` |
| #377 | `fb1103e2159ec38c43f5bda7722ce5d629c34394` | `eb7f89a…` und `20266a7c…` |

## 10. Schließungsentscheidungen, P01 und ein nächster Integrationsschritt

**Ohne Verlust seines tatsächlichen Inhalts schließbar:** #315. Der kanonische
Vertrag erhält alle Dokumentanforderungen; offene Produktarbeit wird dadurch
nicht geschlossen. Die ältere Koordination hält #315 als Quellreferenz, nicht
als zweiten Vertrag. Die Betreiberentscheidung zur Schließung bleibt ausstehend.

**Nach dauerhafter Sicherung der Anforderungen in dieser Konsolidierung
schließbar:** #205, #207, #220 und #342. Originale bleiben über PR-/Commitlinks
historisch erreichbar. #187 sollte als überholte Implementierungsform erst nach
Bestätigung der erhaltenen Einstiegsvorschau-/Szenarioanforderungen abgelöst
werden. #335/#341 erst nach Integration und Qualifikation ihrer begrenzten
Nachfolger; kein grüner Draft allein ersetzt den Mainnachweis. #197 bleibt
offene Forschung mit externen Daten-/Rechtehindernissen.

**P01-Auswirkung:** Kein Mapping, Listing, Import, Originalbeleg, Preismaßstabs-
oder Währungsresolver und kein V2-/Diagnosepfad geändert. Technische
Überschneidungen sind die historische Skalenfrage aus #205 und die breiten
Wartungslocks eines späteren echten #335-Vorgangs. Beide werden separat
koordiniert. P01-gettex schließt B58/B06 nicht. Der bestehende P01-Auftrag
und sein nächster Betreiber-/Verbrauchernachweis bleiben unverändert.

Die Nachweisfolge bleibt ausdrücklich:

**konzipiert → implementiert → lokal getestet → PR-geprüft → Main-integriert
→ veröffentlicht → PC-installiert → fachlich abgenommen.**

Die neuen Drafts befinden sich vor Mainintegration. Keine tatsächliche
Handelsentscheidung, Order, Bestandskorrektur, neue Providerfreigabe oder
Fachabnahme wird aus synthetischen Tests abgeleitet.

**Genau ein nächster Integrationsschritt:** Den kleinsten unabhängigen
M06-Fix [#374](https://github.com/burckhju/trading-workspace/pull/374) nach
vollständig erfolgreicher eigener Head-/Testmerge-CI zur ausdrücklichen
Mergeentscheidung vorlegen. Dieser Auftrag führt den Merge nicht aus.

<a id="fortschreibung-20261129"></a>
## 11. Datierte Fortschreibung vom 29.11.2026

Der erneute Abgleich liest den tatsächlichen Main, alle offenen PRs,
Originaldiffs, direkte Tagauflösung, GitHub-Release-Auswahl und die aktuellen
Main-Prüfungen. Die oben erhaltenen damaligen Aussagen über fehlende Helper,
offene Nachfolger und den nächsten Schnitt #374 beschreiben weiterhin nur
den Stand vom 27.11. Sie sind keine aktuelle Aufgabenliste.

### 11.1 Verifizierte Basis und Installationsgrenze

| Gegenstand | Nachweis am 29.11.2026 | Grenze |
|---|---|---|
| Main | [`f0cf1b3e2ad0f024eb14f67e53c959ac6218cfff`](https://github.com/burckhju/trading-workspace/commit/f0cf1b3e2ad0f024eb14f67e53c959ac6218cfff), Tree `7d8516c1ac4993d1340730a225486f1d36b576ef`, Merge #379 | Tatsächlicher Code- und Versionsstand, `VERSION=1.5.56` |
| Neuester numerischer Versionstag | `refs/tags/v1.5.56` direkt als `commit` auf genau `f0cf1b3e…` aufgelöst | Das ältere `v1.5.55` bleibt unverändert auf `eb7f89a…`; keine Tagverschiebung |
| GitHub-Release-Auswahl `latest` | Weiterhin [`v1.0.0-product-selection`](https://github.com/burckhju/trading-workspace/releases/tag/v1.0.0-product-selection), veröffentlicht am 16.08.2026 | Der veröffentlichte Softwaretag v1.5.56 ist kein damit nachgewiesener neuer GitHub-Release-Datensatz |
| Vollständige offene PR-Liste | #187, #197, #205, #207, #220, #315, #335, #341, #342 und #378 | Genau zehn PRs; alle außer #220 sind Drafts. Keine neuen zusätzlichen PRs seit dem gemergten #379 |
| Betreiberbeleg | Am 29.11. übermittelter Statusauszug nennt `1.5.56`, die vollständige SHA `f0cf1b3e2ad0f024eb14f67e53c959ac6218cfff`, vier Dienste `healthy` und Bereitschaft `ready`; abgegrenzt in [#379](https://github.com/burckhju/trading-workspace/pull/379) | Softwareinstallation belegt. Kein eigener PC-Zugriff dieses Audits und kein absoluter Ausführungszeitpunkt im Auszug |
| Vollständiger technischer PC-Abschluss | Der [Liefervertrag](../releases/V1.5.56-CONSOLIDATED-MAIN-PC-DELIVERY.md) nennt zusätzlich Schema `20261124_0061` | Die explizite Schemarevision fehlt im übermittelten Auszug. Weder Backup, echte Recovery, reale Forschungsdaten, P01-Abnahme noch Handelsaktivierung sind damit belegt |

Die vollständigen Originalheads, lokal gegen aktuellen Main berechneten
Merge-bases und eigenen Diffgrößen der neun Alt-PRs stimmen weiterhin mit
[Abschnitt 3](#3-exakte-heads-diffs-und-mergefähigkeit) überein. Frische
Mergefähigkeitsreads ergeben `false/dirty` für #187, #205, #315, #335, #341
und #342 sowie `true/behind` für #197, #207 und #220. Insbesondere sind
#335/#341 nach Integration ihrer Nachfolger nun konfliktbehaftet. Das ist
keine offene Funktion und kein Grund, deren alte Dateifassungen einzuspielen.

### 11.2 Tatsächlich integrierte Nachfolger

Alle folgenden Mergecommits sind Vorfahren des oben genannten Main; ihre
Funktionen wurden im tatsächlichen Main-Code und den Tests gegengeprüft.

| PR | Endgültiger geprüfter PR-Head | In Main enthaltener Merge | Wirkung und Grenze |
|---|---|---|---|
| [#374](https://github.com/burckhju/trading-workspace/pull/374) | `8f46e87d1fc791b8d48263d8f6f9d5e164935ed0` | `0cfb53b841ec8ddac3a152eaabf116f7e35221ab` | M06 erklärt den gespeicherten Invalidierungsgrund; fehlende/unbekannte Gründe bleiben neutral |
| [#376](https://github.com/burckhju/trading-workspace/pull/376) | `0f4636f8b6cbad846a8a97a26f2e8a463daa3525` | `91842e34daeaa080731bcf14dd4043ca457deddb` | TP06 erklärt fehlende Kaufstatusdaten als unbekannte Datenlage, ohne eine Backendupdate-Ursache zu erfinden |
| [#375](https://github.com/burckhju/trading-workspace/pull/375) | `2512368bf2cd4e7ac6749ca2b0a1ab4cb2935ae2` | `b8616b875706aabe10c476dda8d4ea5350a4ccf1` | Private Offline-Quellenprüfung und Export; keine Quellenbeschaffung oder Forschungsresultate |
| [#377](https://github.com/burckhju/trading-workspace/pull/377) | `7c3713b37fb1c57324cb7b88ad0e4e0e35ad3960` | `28108423be039cb8cf20787bab44c897d4bee1e2` | Eng begrenzter Kaufwährungshelfer über den vorhandenen Owner; kein privater PC-Wrapper oder echter Apply |
| [#379](https://github.com/burckhju/trading-workspace/pull/379) | `d77a0d636e6e2b8f8bc7489f59cf12cc11e4628e` | `f0cf1b3e2ad0f024eb14f67e53c959ac6218cfff` | Versionswerte, README und Liefernotiz für v1.5.56; keine zusätzliche Anwendungscode-, Workflow-, Launcher- oder Schemaänderung |

Die jeweiligen PR-Beschreibungen binden finale Heads, tatsächlich ausgecheckte
Testmerges und ihre eigenen erfolgreichen Läufe. Die frühen Draftheads und
lokalen Umgebungsgrenzen aus Abschnitt 9 bleiben historische Prüfschritte.
Sie werden nicht als abschließender Stand der später qualifizierten Heads
ausgegeben. Der aktuelle Softwareumfang ist veröffentlicht und laut
Betreiberbeleg am PC installiert; eine fachliche Gesamtfreigabe folgt daraus nicht.

### 11.3 Fortschreibung der neun ausschließlichen Kategorien

Diese Tabelle ist ein datierter Entscheidungsnachweis. Die Restanforderungen
und ihre bestehenden Owner werden ausschließlich im
[aktuellen Backlog-Abgleich](../planning/PRODUCT_BACKLOG.md#pr-abgleich) geführt.

| Alt-PR | Kategorie am 29.11. | Erneuter Code-/Vertragsnachweis | Entscheidung für den Originaldiff |
|---|---|---|---|
| #205 | **B** | Reader, offene/geschlossene Positionen, Originalzeiten/-plätze/-währungen, Lücken, Belege und Browserregressionen aus #302/#306/#322 bleiben vorhanden. Kein allgemeiner Rückwärtsfeed und keine qualifizierte historische Maßstabsdimension; „Seit Kauf“ und integrierter Basiswertumschalter bleiben Produktvorschläge. [Abschnitt 4](#4-positionskursverlauf-205) bleibt fachlich gültig | Nach dauerhafter Sicherung der Reste schließbar; keine zweite Historienfunktion oder Übernahme der Entwicklungsworkflows |
| #315 | **A** | Alle 79 ursprünglichen Herkunftszeilen und A01–A24 im kanonischen UX3-Vertrag erhalten; 75 Zeilen nach Linknormalisierung identisch, T04/C03/P03/Q08 fachlich präzisiert. M06 und TP06 sind inzwischen zusätzlich integriert | Tatsächlicher Dokumentationsumfang vollständig ersetzt; technisch schließbar, keine Gesamt-UX3-Abnahme |
| #342 | **D** | Masterkoordination und Fachstruktur A ersetzen den alten Fünf-Dateien-Snapshot. M06/#374 und TP06/#376 sind Mainbestand. M02, Rücklinks, Selection→Run, Coverage sowie konkrete C3/M11- und D2/F8-Hostgrenzen bleiben erhalten | Nach dauerhafter Anforderungssicherung schließbar; keinen konkurrierenden Koordinationsstand integrieren |
| #335 | **A**, zuvor C | Dieselben vier Originaldateien durch #377 integriert und gehärtet, seit dessen Merge bis f0cf1b3e… unverändert. Kein ursprünglicher Repository-Funktionsbaustein fehlt; Details unten | Technischer Originalumfang vollständig ersetzt und schließbar. Private Betriebsintegration und Bestandskorrektur bleiben eigenständig offen |
| #341 | **A**, zuvor B | E2E-Runnerfix durch #343; sämtliche begrenzten Offline-Quellprüf-/Exportfunktionen durch #375. Alle 21 ursprünglichen Unit- und vier CLI-Testfunktionen erhalten; Details unten | Begrenzter Originalumfang vollständig ersetzt und schließbar. Collector, historische Datenversorgung und Forschung bleiben offen |
| #187 | **D** | Bestehender Learning-Quellenreader, Plan-/Positionsowner, Kalender und BSM-Modell ersetzen die alte Parallelarchitektur; keine vollständige quellengestützte Einstiegsvorschau. [Abschnitt 6](#6-hebeltrader-187197207) bleibt gültig | Erst begrenzten Ersatzvertrag bestätigen; kein unmittelbarer Abschluss durch F207-Monitoring oder v1.5.56 |
| #197 | **E** | Keiner der sieben ursprünglichen Collector-/Repairpfade ist als aktuelle Forschungslösung in Main. #375 bereitet nur vorhandene private Quellen offline vor | Forschung mit Daten-/Rechte-/Reproduzierbarkeitsgrenzen erhalten; keinen öffentlichen Auto-Abruf starten |
| #207 | **B** | F207-Teilschnitte sind vorhanden; `QUALIFIED_B58_PATHS = ()`, B06/F207-2, vollständiges B05/B20 und F207-5 bleiben offen. Der veröffentlichte Originaldiff enthält weiterhin nur den Exporthelper | Nach gesicherter fachlicher Zuordnung schließbar; keine volle Baseline, Aktivierung oder Depotabnahme behaupten |
| #220 | **B** | MS-/JPM-/gettex-Adapter und bestehender Resolver vorhanden; historische Anbieterrecherche, konkrete aktuelle Kursversorgung und dauerhafter Dateicheckpoint bleiben getrennte Anforderungen | Nach gesicherter Forschung schließbar; keine neuen unqualifizierten Provider oder Quellenrechte aktivieren |

Die aktuelle Verteilung lautet **A: 3, B: 3, C: 0, D: 2, E: 1**. Die
Änderungen C→A für #335 und B→A für #341 beruhen auf tatsächlichen
Ersatzintegrationen; eine neue Versionsnummer allein hätte sie nicht begründet.

### 11.4 Konkrete Ersatznachweise und erhaltene Betriebsgrenzen

**#335:** Der Originalhead `be746bfeb1b89846a127eaa3274662c8bab0ff05`
enthält genau den [Helper](../../backend/app/tools/recover_purchase_currency.py),
den [Betriebsvertrag](../technical/PURCHASE_CURRENCY_RECOVERY.md),
[Unittests](../../tests/unit/backend/test_purchase_currency_recovery.py) und
[native PostgreSQLtests](../../tests/integration/backend/test_purchase_currency_recovery_postgres.py).
Der direkte Vergleich dieser vier Dateien mit aktuellem Main ergibt +339/−18;
alle Änderungen sind Härtungen, zusätzliche Tests oder präzisierte Grenzen.
Seit dem #377-Merge sind diese Dateien bytegleich. Der Helperblob lautet
`8f2b491a6c1a58a0072c55ddffb0987f46f47c8b`.

Der bestehende `ExecutionCurrencyConfirmationService.confirm` bleibt Owner:
neue `USER_CONFIRMED`-Belege tragen ihren tatsächlichen Bestätigungszeitpunkt;
ursprüngliche Ausführungen werden nicht umgeschrieben. Strikter vollständiger
UNKNOWN-BUY-Scope, Planfingerprint, äußere Transaktion, Savepoints, NOWAIT-Locks,
Baseline-/Postconditionprüfung und Replaygrenzen sind implementiert. Die neuen
Tests prüfen zusätzlich den echten `run()`-Pfad, unklare Commitantwort und
fehlgeschlagene Nachprüfung nach Commit. Die aktuelle Main-CI enthält 38
Recovery-Unit- und 25 native PostgreSQLfälle.

Der individuelle private PC-Wrapper lag bereits außerhalb des ursprünglichen
Repositoryumfangs. Daher ist sein Fehlen kein verbliebener Codebaustein von
#335, bleibt aber ein realer Betriebsblocker: tatsächliches Inventar und
Backup, Runtime-/Containerbindung, Update-/Pending-Sperren, Betreiberfreigabe
zum exakten Plan und Hash, Gesamtfrist und kontrollierter Abbruch sowie
P01-abgestimmte private Vorher-/Nachhernachweise für Performance, Livebewertung
und V2. `READY` ist keine Applyfreigabe. Nach bestätigtem oder unklarem Commit
wird der Bestand erhalten und lesend verifiziert; kein Rollback angenommen.

**#341:** [#343](https://github.com/burckhju/trading-workspace/pull/343)
(`b84544edabccbe5a9102ee883eb26ebf01f40f9a`) liefert bereits die vier
`ubuntu-24.04`-E2E-Jobs. #375 ergänzt die
[Domäne](../../backend/app/features/learning/domain/research_preparation.py),
[Offlinevorbereitung](../../backend/app/features/learning/application/research_preparation.py),
[strikte Parser](../../backend/app/features/learning/application/research_preparation_parsing.py),
[privaten Dateizugriff](../../backend/app/features/learning/application/research_preparation_files.py)
und [CLI](../../backend/app/tools/prepare_hebeltrader_research.py).
Alle ursprünglichen Testfunktionen in den
[Learningtests](../../tests/unit/backend/features/learning/test_research_preparation.py)
und [CLI-Tests](../../tests/unit/backend/tools/test_prepare_hebeltrader_research.py)
bleiben erhalten. Die verstärkte Fassung neutralisiert CSV-Formeln und
private Fehlermeldungen, verlangt exklusive private Ausgaben außerhalb von
Git-Arbeitskopien und schreibt das Abschlussmanifest zuletzt.

Getrennte Preisachsen, Decimallexeme, `DATE_ONLY`, Sollanzahl, Dublettenprüfung,
Quellenfingerprints und deterministische `manifest.json`, `cases.csv` und
`data_requests.json` sind vorhanden. Die tatsächlichen Ergebnisgrenzen bleiben
`historical_result_status=NOT_COMPUTED`,
`source_hash_verification=DECLARED_NOT_REHASHED`,
`source_validation_scope=COMPLETENESS_AND_FORMAT_ONLY_NOT_MARKET_QUALIFICATION`
und `network_requests=0`. Der [Forschungsvertrag](../features/HEBELTRADER_RESEARCH_PREPARATION.md)
erhält Collector, XLSX-/PDF-Verarbeitung, historische Daten-/Rechtequalifikation
und versionierte Studienannahmen als getrennte Umfänge. Die ursprüngliche
Quellenprüfung enthielt selbst keinen Collector oder Backtest.

**#315/#342:** M06 ist in
[`TradeAlertsPanel`](../../frontend/src/features/alert/components/TradeAlertsPanel.tsx)
und dessen [Regressionen](../../frontend/src/features/alert/components/TradeAlertsPanel.test.tsx)
implementiert; TP06 in
[`PlanPurchaseStatus`](../../frontend/src/features/trade_plan/components/PlanPurchaseStatus.tsx)
und dessen [Regressionen](../../frontend/src/features/trade_plan/components/PlanPurchaseStatus.test.tsx).
Der Vergleich beider alten Dokumentationsdiffs erhält zusätzlich ausdrücklich
C3/M11 im [Risikopanel](../../frontend/src/features/alert/components/PositionRiskPanel.tsx)
und D2/F8 in den [Abschlussstatistiken](../../frontend/src/features/performance/components/ClosedTradeStatistics.tsx):
Operationsvertrag vor generischen Fehlermeldungen, kein unqualifizierter
Command-Retry, gemeinsame Erklärung nur bei identischer belegter Ursache
und Reportbasis, unverändert unbekannte Werte und separater Profit-Faktor-Grund.
Es wird weiterhin genau ein [normativer Hinweisvertrag](../ui/ux-3/notice-contract.md)
verwendet. Die vollständigen 79 Herkunftszeilen, 24 Übernahmefälle und
64 kanonischen Testfälle werden vom bestehenden
[`verify-docs.mjs`](../ui/ux-3/verify-docs.mjs) geprüft.

### 11.5 Aktuelle Main-CI und separate Qualifikation dieses Drafts

Alle folgenden Läufe sind natürliche, erfolgreiche Läufe auf dem tatsächlichen
Main `f0cf1b3e2ad0f024eb14f67e53c959ac6218cfff`, jeweils Versuch 1. Run-Metadaten,
Abschlusslogs und tatsächlicher Checkout sind an diesen Commit gebunden.

| Prüfung | Lauf | Ergebnis |
|---|---|---|
| Backend | [46252968555](https://github.com/burckhju/trading-workspace/actions/runs/46252968555), Qualityjob [141315149313](https://github.com/burckhju/trading-workspace/actions/runs/46252968555/job/141315149313) | 6.600 bestanden, 0 Skips, PostgreSQL 17.12, 90,20 % Coverage bei unverändertem 85-%-Gate; Statik und beide Zusatzjobs erfolgreich. Eine vorhandene Starlette/AnyIO-Warnung |
| Frontend | [46252968551](https://github.com/burckhju/trading-workspace/actions/runs/46252968551) | 2.852 Tests in 212 Dateien; Typprüfung, Lint, Format, Coverage und Build erfolgreich |
| End-to-End | [46252968609](https://github.com/burckhju/trading-workspace/actions/runs/46252968609) | Smoke 208 bestanden / fünf bestehende Skips; Journal/Evidence 91 Python- und zwei Browserfälle bestanden; Candidate-Governance 153 Python- und ein Browserfall bestanden; Realized-Gross zwei getrennte Browserläufe mit je einem bestandenen Fall; alle vier Jobs erfolgreich |
| Version/Publikation | [46256105894](https://github.com/burckhju/trading-workspace/actions/runs/46256105894) | Neun Guards bestanden; natürlicher Publisher veröffentlichte v1.5.56 am 29.11.2026 um 12:12:53 Uhr MEZ auf genau f0cf1b3e… |

Die neue #378-Fassung verändert gegenüber diesem Main ausschließlich die drei
Dokumente des ursprünglichen Konsolidierungsdrafts. Der historische Bericht
bleibt unverändert erhalten; alle P01-Blöcke, bisherigen Prioritäten und der
Abschnitt `naechster-schnitt` bleiben bytegleich. Diese Grenzen werden lokal
zusammen mit Dateiverweisen und dem vorhandenen kanonischen UX3-Check geprüft.

Der daraus veröffentlichte #378-Head erhält eigene natürliche PR-Prüfungen.
Seine endgültige SHA, der tatsächlich ausgecheckte Testmerge, dessen Eltern
und Tree sowie die neuen Run-/Jobabschlüsse werden anschließend in der
[#378-Beschreibung](https://github.com/burckhju/trading-workspace/pull/378)
gebunden. Weder die alten #378-Läufe auf `5175b4e…` noch obige Main-Läufe
werden auf den neuen Head übertragen. Diese Dateifassung nimmt keinen
erfolgreichen neuen PR-Lauf vorweg und erfordert keinen Workflowneustart.

### 11.6 Schließungskandidaten, P01 und nächster Integrationsschritt

#315, #335 und #341 sind im tatsächlichen Originalumfang vollständig ersetzt.
#205, #207, #220 und #342 sind nach dauerhafter Integration der erhaltenen
Restanforderungen Schließungskandidaten. Für #187 bleibt zuerst ein begrenzter
Ersatzvertrag zu bestätigen; #197 bleibt Forschung mit externen Hindernissen.
Keiner dieser PRs wird durch diese Fortschreibung geschlossen oder kommentiert.

Die Software aus #374/#375/#376/#377 ist **implementiert, lokal geprüft,
PR-geprüft, Main-integriert, veröffentlicht und laut Betreiberbeleg
PC-installiert**. Die vollständige fachliche Abnahme, reale Forschungs-
und Bestandsprüfung sowie produktive Aktivierung sind damit nicht belegt.
Auch die explizite Schemarevision als einzelner technischer PC-Nachweis bleibt
offen. Der fortgeschriebene Dokumentationsdraft #378 ist vor seiner eigenen
PR-Qualifikation und Mainintegration getrennt zu betrachten.

P01-Mappings, Listingbindungen, Originalbelege, Imports, Preis-/Einheitenowner
und V2-/Diagnosepfade werden nicht geändert. Die historische Skalenfrage aus
#205 sowie Wartungslocks und mögliche Bewertungswirkungen eines späteren
echten #335-Vorgangs bleiben mit P01 zu koordinieren. Gettex-Installation
schließt weder B58 noch B06. Der vorhandene nächste P01-Auftrag behält seine
Priorität; keine zweite Aufgaben- oder Abnahmestatusquelle entsteht.

**Genau ein nächster Integrationsschritt der Alt-PR-Konsolidierung:** Die
fortgeschriebene Dokumentationsfassung von [#378](https://github.com/burckhju/trading-workspace/pull/378)
nach erfolgreicher eigener Head-/Testmerge-CI zur gesonderten Mergeentscheidung
vorlegen. Dieser Fortschreibungsauftrag führt keinen Merge, keine Schließung,
keinen Release und keinen produktiven Datenvorgang aus.

<a id="fortschreibung-20261227"></a>
## 12. Erneuter Abgleich und Bereinigungsentscheidung — 27.12.2026

### 12.1 Ausgangsstand und Prüfung

Der erneute GitHub-Abruf bestätigt Main
[`e97b0b12825c98d44fd566e070205df55ea8cf24`](https://github.com/burckhju/trading-workspace/commit/e97b0b12825c98d44fd566e070205df55ea8cf24),
Tree `d5e157771e17e4cbbad7b73fe2d1cf8e93b6e002`, sowie den separat gelesenen
direkten Tag `v1.5.76` auf demselben Commit. Seine Mainläufe
[Backend](https://github.com/burckhju/trading-workspace/actions/runs/51992498494),
[Frontend](https://github.com/burckhju/trading-workspace/actions/runs/51992498455)
und [End-to-End](https://github.com/burckhju/trading-workspace/actions/runs/51992498668)
sind erfolgreich abgeschlossen. Diese Läufe qualifizieren die Ausgangsbasis,
nicht den anschließend erzeugten Dokumentationshead.
Die installierte PC-Version ist die Betreiberangabe im aktuellen Auftrag;
ein neuer PC-Readback gehört nicht zu diesem Audit.

Offen sind beim Ausgangsabruf genau die sieben PRs unten. Geprüft wurden
jeweils PR-Beschreibung und ursprünglicher Auftrag, sämtliche Kommentare,
Reviews und Reviewthreads, der vollständige eigene Diff ab Merge-base,
abhängige und ersetzende Integrationen sowie der heutige Code und seine
Testverträge. Ein vollständiger Git-Clone erlaubt zusätzlich Inhalts- und
Abstammungsvergleiche. Früher beschriebene lokale Dateien oder private
Forschungsartefakte wurden nicht aus anderen Gesprächen beschafft.

| PR | Unveränderter veröffentlichter Head | Tatsächlicher eigener Diff | Entscheidung |
|---|---|---|---|
| [#384](https://github.com/burckhju/trading-workspace/pull/384) | `561afd6c8d7907f7d6a77c23673367a5b6f623fc` | 1 Backlogdatei, +71/−1 | Durch spätere Nachweise ersetzt; kleine Verhaltenserklärung sichern, dann ohne Originalmerge schließen. |
| [#342](https://github.com/burckhju/trading-workspace/pull/342) | `5d3f017d8f65a51b26ad8aeab3ca1364eff1796c` | 5 Koordinationsdokumente, +390/−5 | Überholten Snapshot ohne Originalmerge schließen; heutige UX-Reste bewahren. |
| [#220](https://github.com/burckhju/trading-workspace/pull/220) | `40da0f23dea50cf6c70f1232f61ffd83f825dd19` | 3 Quellendokumente, +296/−4 | Datierten Forschungsrest sichern; überholten Adapterauftrag ohne Originalmerge schließen. |
| [#207](https://github.com/burckhju/trading-workspace/pull/207) | `85921b9a6db30028a25b9c69a3e9a97a50482c10` | Nur `.github/workflows/hebeltrader-baseline.yml`, +40 | Überholten Hilfsworkflow ohne Merge schließen; vollständige Baseline bleibt offen. |
| [#205](https://github.com/burckhju/trading-workspace/pull/205) | `ba7f442a027c55fd3bb15ed6f77271690c8a9055` | Architekturtext und 2 Hilfsworkflows, +352 | Ersetzten Architekturvorschlag ohne Originalmerge schließen; Daten-/UX-Reste bleiben gesichert. |
| [#197](https://github.com/burckhju/trading-workspace/pull/197) | `08d2a5c9abe91ef518eb2c940eff9bbeceb073f8` | 7 Collector-/Repair-/Test-/Dokumentations-/Workflowdateien, +682 | Tatsächlich offene, extern und fachlich blockierte Forschung; klar beschriebenen Draft offen lassen. |
| [#187](https://github.com/burckhju/trading-workspace/pull/187) | `bad00a420f56994216ad1def6a580b00b0f5772f` | 16 veröffentlichte Regel-/API-/UI-/Test-/Dokumentationsdateien, +3237 | Technisch überholte Implementierungsform nach Sicherung des begrenzten Ersatzvertrags ohne Originalmerge schließen. |

Die Entscheidungen beziehen sich auf die alten Integrationsformen. Keine
Schließung behauptet die Fertigstellung eines weiterhin offenen Fachumfangs.
Die ursprünglichen Branches und Commits bleiben erhalten. Die tatsächlichen
Schließungen erfolgen erst nach Integration der fehlenden Sicherungen und
werden mit Begründung und konkretem Ersatzlink in den jeweiligen PRs bestätigt.

### 12.2 Dokumentation und heutige Implementierungen

**#384:** Die historische Abendbewertung steht bereits unter
[P01-Anlaufread](../planning/PRODUCT_BACKLOG.md#p01-anlaufread-20261202);
die spätere Wiederaufnahme und die drei früheren direkt gelesenen Erfolge
haben eigene datierte Nachweise. Der Domain-Qualifier
[`qualify_review_quote`](../../backend/app/features/position_monitoring/domain/indicative_entry.py)
ist gegenüber dem alten Head bytegleich. Die relevanten Sitzungszweige in
[`indicative_entry_inputs.py`](../../backend/app/features/position_monitoring/service/indicative_entry_inputs.py)
und die Fehlerfortgeltung in
[`indicative_entry.py`](../../backend/app/features/position_monitoring/service/indicative_entry.py)
sind semantisch erhalten. Der neue Backlogabsatz erklärt Altersablehnung,
leeren Modus und Evaluationsstichtag gemeinsam sowie den zusätzlichen
Beschaffungsfehler getrennt. Er ändert weder Frischegrenze noch Nachbörsen-
oder Quellenqualifikation. Vorhandene V2-/Input-/Restartregressionen bleiben
die ausführbaren Verträge; ein historischer passiver Read ist kein Beweis
eines konkreten Parserfehlers oder instrumentbezogenen CLOSED-Status.

**#342:** Fachstruktur A aus [#372](https://github.com/burckhju/trading-workspace/pull/372)
ersetzt den alten Fünf-Dokumente-Snapshot; #378 sichert dessen konkrete Reste.
M06/#374 und TP06/#376 sind implementiert. Inzwischen sind auch
[#380](https://github.com/burckhju/trading-workspace/pull/380) und
[#381](https://github.com/burckhju/trading-workspace/pull/381) über
[#382](https://github.com/burckhju/trading-workspace/pull/382), Mainmerge
`1f90b3515b8ffe028e2c71a074095a11e877655c`, integriert.
`ClosedTradeStatistics.tsx` ist bytegleich zum #380-Head `eb092814…`,
`PositionRiskPanel.tsx` zum #381-Head `7d070965…`.
Der D2/F8-Host ist damit umgesetzt; C3/M11-A betrifft nur Read, History
und Preview. Configure-/Evaluate-Receipts, unklarer Writeausgang und
fehlgeschlagener Readback nach bestätigtem Write bleiben offen. Direkt am
heutigen Code bestätigt sind außerdem M02 (`health=null` nach Healthfehler)
und die nur textuellen historischen Analysequellen in `TradeSourcesView`.
Historische Links, Selection→Run-Vertrag, Coverage-Host und menschliche
Abnahmen bleiben beim bestehenden Owner.

**#205:** #302 (`e8703a65…`), #306 (`2534d7c5…`) und #322 (`3397399e…`)
sind Vorfahren der Prüfbasis. Der heutige
[Market-Data-Reader](../../backend/app/features/market_data/service/warrant_price_history.py),
[Positionsservice](../../backend/app/features/trade_position/service/price_history.py),
[lesende GET](../../backend/app/features/trade_position/api/price_history.py)
und die eingebettete `PositionPriceHistory` erfüllen wesentliche Architekturziele.
Originalzeit, Identität, BID/ASK/LAST/CLOSE, Währungen und Handelsplätze bleiben
getrennt; der GET startet keine Beschaffung. Unit-, native PostgreSQL- und
Browserverträge sind vorhanden. „Seit Kauf“, ein integrierter Basiswertumschalter,
historische Maßstabsdimension und zulässiger Backfill bleiben gesicherte Reste.
Die beiden alten Exportworkflows gehören nicht zur Featureimplementierung.

**#220:** Die vorhandenen
[Morgan-Stanley-](../../backend/app/providers/morganstanley/adapter.py),
[JPMorgan-](../../backend/app/providers/jpmorgan/adapter.py) und
[gettex-Adapter](../../backend/app/providers/gettex_delayed/adapter.py)
sowie der gebundene `quote_runtime` und die Retention ersetzen den alten
Neubauauftrag. Unbekannte Originalzeit/-zeitzone und Status werden weiterhin
nicht aus Empfangszeit oder erreichbarer Website erfunden. Die
[gezielte Archivsicherung](../issuer-quote-coverage.md#legacy-pr-220-research)
erhält die September-Proben und die damaligen Anbieterkandidaten, ohne neue
private Produktlisten oder Rohkurse zu übernehmen. Der prozesslokale gettex-
Cache ist kein dauerhafter Dateicheckpoint; aktuelle Abdeckung und Rechte
bleiben einzeln zu qualifizieren. Es wurde keine neue Anbieterabfrage gestartet.

### 12.3 Forschung, veröffentlichter Code und Regelqualifikation

**#207:** Die PR-Historie bestätigt, dass der im Text beschriebene lokale
62-Dateien-Baum nicht veröffentlicht wurde. Die historischen fünf grünen
Checks gehören ausschließlich zum 40-Zeilen-Helper und seiner damaligen Basis.
Der vollständige Anforderungskatalog ist durch #309 im bestehenden
[Integrationsvertrag](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md)
gesichert; #344–#353 sind als Vorfahren von e97b0b1 geprüft und liefern heute
Quellen-/Positions-/Ziel-/Sitzungs-/BID-/Skalen-/Status-/Verlust-/Fristbausteine.
`QUALIFIED_B58_PATHS = ()` bleibt unverändert. B06/Schutz, vollständiges
B05/B20, eine reale strenge B58-Quelle und vollständiges F207-5 einschließlich
Reaktions-/Versions-/Betriebsabnahme bleiben offen. V2 ersetzt diese Grenzen nicht.

**#187:** Anders als #207 veröffentlicht dieser PR tatsächlich Code.
Sein alter Quellenrouter liest fremde Learning-ORM-Modelle direkt und erfüllt
die heutigen Produkt-/ACCEPTED-/VALID-/Versions-/Datei-/Batch-/Hashgrenzen des
[Learning-Readers](../../backend/app/features/learning/application/hebeltrader_source_reader.py)
nicht. Eigener Kalender und Managementrechner überlagern heutige Owner.
Der alte `target1_completed_on`-Vertrag koppelt nachgelagerte Schutzregeln
an einen extern bestätigten Halbverkauf oder dokumentierten Späteinstieg;
ein bloßer T1-Kurstreffer verlangt ausdrücklich eine Ausführungsbestätigung.
Dies ersetzt nicht den heute getrennten Z1-Treffer-/Bekanntgabe-/SELL-Vertrag.
Der aktuelle BSM-Grundkern ist vorhanden, aber gleichwährungsgebunden; der
frühere FX-Szenariowunsch ist damit nicht erledigt. Die historische
Quellenansicht und das Quellen-CRV fehlen weiterhin auf Main.

Der [erhaltene Vorschauvertrag](../features/FT-007_TRADEPLAN.md#historical-hebeltrader-source-preview)
grenzt deshalb nur eine bestätigte historische Quellenprojektion und ihre
ursprüngliche Rechenbedeutung ab. Er enthält konkrete Negativ-/Abnahmekriterien,
ohne aktuelle Einstiegsfreigabe, Plananlage, Kalender oder Parallelmodell.
Aktuelle Ask-Vorschau/B07, Zielhistorie, fundamentaler Review, Planerzeugung,
FX-Szenarien und Management bleiben eigene Umfänge; B08 bleibt aus der
bestätigten Positionsbaseline ausgeschlossen. Die alte Implementierungsform
kann damit geschlossen werden, ohne diese Funktionen als umgesetzt zu bezeichnen.

**#197:** Keiner der sieben Collectorpfade ist durch #375 ersetzt.
Der [historische Research-Run](https://github.com/burckhju/trading-workspace/actions/runs/34752894596)
am exakten Head `08d2a5c9…` und seine Collector-, Repair-, Test- und
Uploadschritte sind weiterhin als `success` lesbar. Die Artefaktliste ist
heute leer, das Joblog liefert HTTP 410. Die damaligen 113/113 Antworten
plus ECB sowie 41 Stundenraster bleiben Aussagen des
[zeitgenössischen Kommentars](https://github.com/burckhju/trading-workspace/pull/197#issuecomment-5652890853)
und des früheren Prüfberichts; Rohdatenbytes und private Folgeauswertung
wurden heute nicht erneut gelesen oder qualifiziert.

Die 23 vorhandenen Tests aus exakt diesem Head wurden am 27.12.2026 in
einer isolierten lokalen Kopie mit gesperrten Netzwerkverbindungen erneut
ausgeführt: **23 bestanden**. Dies belegt die geprüften Offlinefunktionen,
keine aktuelle Main-Integration oder Studienabdeckung. Der Repair verarbeitet
vorhandene Nullzeilen, erkennt aber nicht automatisch vollständig fehlende
Kalendertage. Stundenraster sind Rekonstruktionsinputs, keine zertifizierten
Tages-Schlusskurse. Quellenrechte, genaue Listing-/Währungs-/Einheitenbindung,
Kapitalmaßnahmen, private Originalpakete und ein versionierter Studien- und
Ausführungsvertrag bleiben erforderlich. Der
[neue Statuskommentar](https://github.com/burckhju/trading-workspace/pull/197#issuecomment-8117146980)
macht diese Restarbeit und die Offenhaltung als Draft eindeutig.

### 12.4 Qualifikation dieses Dokumentationsschnitts

Der neue Diff verändert ausschließlich Backlog, diesen datierten Prüfbericht,
das bestehende Quellenpapier und den FT-007-Vorschauvertrag. Runtime, Tests,
Workflows, Konfiguration, Migrationen und Versionsdateien bleiben unverändert.
Die laufende Wochenend-Kursversorgung und andere Branches werden nicht übernommen.

Die aktive Main-Regel verlangt strikt aktuelle Backend-/Frontend-/Smokechecks
und aufgelöste Reviewthreads. Vor Merge werden darüber hinaus alle neun
regulären PR-Prüfjobs des finalen Heads abgeschlossen: drei Backendjobs,
Frontend, vier E2E-Jobs und Version/Publication-Guards. Der bedingte Tagjob
wird im PR regulär übersprungen. Checkout-SHA, Testmerge-Eltern und Tree
werden gegen den finalen Head und die tatsächliche Main-Basis geprüft;
historische grüne Alt-PR-Läufe zählen dafür nicht.

Nach Merge werden Main-SHA, Eltern und Tree, der reine Dokumentationsdiff,
Dokumentverweise sowie tatsächliche Runs/Checks separat zurückgelesen.
Die unveränderten Main-Pushfilter schließen diese vier Markdownpfade aus;
deshalb ist das Ausbleiben neuer Anwendungs-Pushläufe kein grüner Main-Lauf.
Der Codebaum muss dem geprüften Stand entsprechen. Es wird keine neue
Programmversion erzeugt; der bestehende v1.5.76-Tag bleibt auf e97b0b1.
Finale Run-/Mergebelege werden im neuen Sicherungs-PR festgehalten und nicht
vor ihrem tatsächlichen Abschluss als erfolgreich ausgegeben.
