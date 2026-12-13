# Vorhandene Aktie als Optionsschein-Basiswert

## Freigegebener Integrationsabgleich vom 13.12.2026

Der Nutzer hat #396 und #391 zur inhaltlichen Prüfung, zum Merge bei grünen
aktuellen Gates und zur anschließenden PC-Bereitstellung freigegeben. Der unten
beschriebene ursprüngliche Auftrags- und Prüfstand bleibt historisch.

#396 ist additiv mit veröffentlichtem Main `caebc2df` / v1.5.67 vereinigt.
Der ISIN-Vorschlagsweg bleibt Standard. Die vier vorhandenen echten
Basiswert-Browserfälle öffnen nun ausdrücklich „Stammdaten manuell eingeben“,
bevor sie dieselbe vollständige Such-/Duplikatabnahme ausführen.

Der erste Integrationslauf auf Head `2d1c6c2e` bestand die vollständige
Frontendsuite mit 2.976 Tests, 217 Smoke-Fälle sowie die getrennten
Performance- und Governancejobs. Der Journaljob hatte einen bestandenen und
einen fehlgeschlagenen Fall. Der Trace aus
[Job 151228448071](https://github.com/burckhju/trading-workspace/actions/runs/49160637264/job/151228448071)
belegt einen browserseitig durch die nächste Generation ersetzten
`review-context`-Read: `net::ERR_ABORTED`, anschließend derselbe Trade-Kontext
vollständig mit HTTP200 und sichtbarem Ergebnis. Beide geforderten
ExitReview-Readbacks waren erfolgreich. Das war kein belegter Serverausfall;
ein blinder Wiederholungslauf wäre kein Ursachenabgleich.

Die Journalprüfung berücksichtigt deshalb ausdrücklich den bestehenden
Abbruchvertrag der passiven Übersicht. Nur ein genau dieser URL zugeordneter
`net::ERR_ABORTED`-Read mit späterem vollständig erfolgreichem Nachfolger darf
als überholt gelten. Alle anderen Ownerantworten und beide
ExitReview-Readbacks bleiben strikt geprüft. Zusätzlich bindet der Test die
sichtbaren Ergebnisbeträge und deren Quellenstand an den zuletzt gestarteten
erfolgreichen Kontextread. Abbruch, Requestreihenfolge und Nachfolger werden
im vorhandenen Artefakt gespeichert. Anwendungscode, Timeouts, Retries,
Skipbedingungen und Qualitätsgrenzen werden dafür nicht geändert.

Dieser ergänzte Head benötigt erneut sämtliche regulären PR-Gates. Frühere
Ergebnisse sind keine Qualifikation für den neuen Tree. #391 erhält danach
einen eigenen aktuellen Integrations- und Migrationsnachweis; die gemeinsame
Version ist erst nach grünen natürlichen Main-Prüfungen veröffentlichbar.


Stand: 11.12.2026. Fehlerkorrektur auf Basis von `main`
`72c1e85c3b711db9eb1c64438c6c619d5a675274`, separater Branch
`fix/existing-warrant-underlying`. Fachlicher Owner bleibt FT-001/Market;
Optionsscheine bleiben beim Product-Owner. Aufgabenstatus steht im
[Product Backlog](../planning/PRODUCT_BACKLOG.md).

## Nachgewiesene Ursache

`WarrantAdminPage` lud einmal `searchUnderlyings({ lifecycleStatus: 'ACTIVE',
limit: 100 })`. `WarrantCreateForm` zeigte nur diese erste Seite; `total` und
weitere Seiten wurden nicht genutzt. Die Duplikatprüfung liest dagegen exakte
normalisierte ISIN/WKN und Handelsplatz/Ticker im gesamten aktuellen Workspace,
ohne Aktivstatus- oder Seitengrenze. Eine vorhandene aktive Aktie konnte daher
in der Auswahl fehlen und zugleich korrekt als Duplikat abgewiesen werden.

Der unveränderte Main wurde in Chromium gegen die tatsächlich migrierte
PostgreSQL-Datenbank reproduziert: 107 aktive lokale Aktien, davon genau 100
in der Auswahl. Die Zielaktie lag außerhalb dieser Seite. Name, ISIN und WKN
fanden sie über die API; POST mit derselben ISIN antwortete HTTP 409. Sie hatte
keine Notierung und keine Kursquelle. Alle Daten waren ausschließlich synthetisch.

Eine weitere belegte Abweichung betraf formatierte Kennungen: Die Anlage
normalisierte Leerzeichen und ISIN-Trennstriche, die Freitextsuche bislang nicht.
Gültig normalisierte Kennungen ergänzen jetzt exakte Suchkriterien. Die bestehende
Name-/Ticker-Teilzeichensuche und sämtliche Filter bleiben erhalten.

## Änderung und Schutzgrenzen

- Der öffentliche Market-Auswahlbaustein sucht serverseitig nach Name, ISIN,
  WKN oder Ticker und bietet Vor-/Folgeseiten. Die Suche setzt keinen impliziten
  Aktivstatus-, Handelsplatz-, Währungs- oder Providerfilter. Abgebrochene alte
  Antworten dürfen eine neuere Suche nicht ersetzen.
- Optionen zeigen unterscheidbare Kennungen oder ersatzweise die interne ID.
  Ein Treffer wird bewusst ausgewählt. Gleichnamigkeit führt nie zu einer
  automatischen Zuordnung. Ein Such-/Seitenwechsel erhält die gewählte ID.
- Market liefert `reference_eligibility`. Inaktive Treffer bleiben sichtbar,
  sind nicht auswählbar und erklären Grund und nächsten Schritt. Die bestehende
  Produktvalidierung prüft beim Speichern erneut Workspace und Aktivstatus.
  `DRAFT`, eine fehlende Notierung oder Kursquelle sperren eine aktive Referenz
  nicht. Die bisherige Zulässigkeit der vorhandenen Instrumenttypen bleibt erhalten.
- „Aktie anlegen“ öffnet das bestehende Market-Formular als öffentlichen
  Inline-Baustein. Das Optionsscheinformular bleibt mit seinen Daten erhalten.
  Bei einem eindeutigen kompatiblen HTTP-409-Treffer wird die genaue vorhandene
  ID neu gelesen und „Vorhandene Aktie verwenden“ angeboten. Widersprüchliche
  Kennungen/Listing-Owner/Typen liefern keine Übernahme-ID. Eine automatische
  Reaktivierung findet nicht statt.
- Die Produktansicht lädt einen fehlenden Basiswertnamen nach Neuladen über
  die gespeicherte ID. Ein fehlgeschlagener optionaler Namensread ersetzt keine
  Identität. Die ursprüngliche 100er-Ladung dient nur noch dem ersten
  Katalog-Beschriftungscache, nicht dem vollständigen Auswahluniversum.

Der [ergänzte REST-Vertrag](../features/underlying/REST_API.md) ist additiv.
Keine Migration, Versionsänderung, neuen Abhängigkeiten oder Providerfreigaben.
Bestehende Duplikat-Constraints, Workspace-Grenzen und historische Referenzen
bleiben erhalten.

## Verhältnis zu offenen Änderungen

PR #395 wurde auf `470fbba109847da0fa4a2309558602ac9665248b` separat geprüft.
Sein manueller Weg reicht dieselben Props über `WarrantCreateEntry` an
`WarrantCreateForm` weiter und profitiert bei späterer Integration von diesem Fix.
Die ISIN-Vorschau nutzt einen anderen Weg: `ProductReferenceReader` liest alle
Referenzen des aktuellen Workspace ohne Limit; die Auflösung verwendet exakte
ISIN und Aktivstatus. Namen werden dort nicht als IDs interpretiert.

Vier zusätzliche echte API-/PostgreSQL-Fälle auf dem unveränderten #395-Head
bestanden: Ziel hinter den ersten 100, gleiche Namen mit anderen ISINs, fehlende
Listings/Provider, Bestätigung und erneuter Sitzungsread mit Original-ID und
unveränderter Aktienanzahl. Name ohne Kennung, inaktive und fremde Referenzen
bleiben gesperrt. Nur externe Dokumentbeschaffung wurde synthetisch ersetzt;
API, Services, Migrationen und Persistenz waren echt. Das ist ein separater
Persistenznachweis, kein Browsernachweis der ISIN-Vorschau. #395 wurde nicht geändert.
Der ebenfalls offene #391 betrifft die Kaufübernahme und ändert diesen Suchweg nicht.

Der vollständige Fix einschließlich neuer Dateien wurde außerdem mit
`git apply --check` gegen diesen #395-Head geprüft. Code und Tests sind mechanisch
anwendbar. Nur `docs/planning/PRODUCT_BACKLOG.md` kollidiert, weil beide Branches
direkt unter dem Titel einen eigenen Statusabschnitt ergänzen; bei der späteren
Integration sind beide Abschnitte zu erhalten. Es wurde nichts auf #395 angewandt.
Dieser Check ersetzt keinen vollständigen Testlauf eines zusammengeführten Stands.

## Regressionen und Ausführung

| Ebene | Nachweis |
|---|---|
| Market-Service/Domain/API | Exakte und formatierte Kennungen, eindeutige Konflikt-ID, widersprüchliche Kennungen, Namen, Workspace, Zulässigkeitsauskunft und konkurrierender Gewinner |
| Echte PostgreSQL-Integration | Zwei Tests mit Seitenlimit, gleichen Namen, fehlenden Listings/Quellen, gesperrten/fremden Referenzen, gespeichertem Optionsschein und erneutem Sitzungsread; zusätzlich zwei konkurrierende Schreibsitzungen gegen den realen Unique-Constraint |
| Frontend | Serverseitige Suche/Folgeseiten, leere Query als HTTP-Vertrag, gleiche Namen, gesperrte Treffer, Duplikatübernahme, Drafterhalt, abgebrochene Suchantworten und Formular-/Navigationsschutz |
| Echter Browser | `tests/e2e/warrant-underlying-selection-postgres.spec.ts`: reale API-Anlagen, Name/ISIN/WKN, Folgeseite, Duplikatübernahme samt Produktbedingungen/Notierung, Sperrgrund und unveränderter Aktivstatus; jeweils Persistenzread nach Neuladen |

Die Browserfälle nutzen den bestehenden `TRADE_E2E_WRITES_ALLOWED=1`-Vertrag
der isolierten regulären E2E-CI. Sie ersetzen keine API-Antworten. Lokal dürfen
diese Schreibtests nur gegen eine eigene Wegwerfdatenbank laufen. Der gesonderte
Vorher-/Nachher-Browserlauf verwendete genau dieselbe zuvor fehlende, listinglose
synthetische Aktie; nach Neuladen war die Original-ID gespeichert und die
Aktienanzahl unverändert. Screenshots, Datenbankdateien und Laufzeitartefakte
sind nicht Bestandteil des Repository-Diffs.

### Tatsächlich abgeschlossene Prüfungen

- Das vollständige Frontend-Gate mit Node 22.16.0/npm 10.9.2 besteht:
  TypeScript, ESLint, Prettier, 2.944 Tests in 221 Dateien und Produktionsbuild.
  Coverage: Statements/Lines 96,40 %, Branches 90,84 %, Functions 92,53 %.
- Alle vier neuen Browserfälle bestehen in Chromium gegen die echte API und
  PostgreSQL 17.12; kein Fall wurde übersprungen.
- Die beiden neuen PostgreSQL-Integrationstests bestehen einschließlich des
  konkurrierenden Anlageversuchs; kein Fall wurde übersprungen.
- Auf dem unveränderten #395-Head bestehen die vier beschriebenen zusätzlichen
  API-/PostgreSQL-Prüfungen.

Der erste vollständige Frontend-Lauf traf in einer unveränderten Chart-Suite auf
einen verzögerten lazy Import. Die Suite bestand anschließend unverändert einzeln
(24 Fälle) und im vollständigen Standardgate. Es wurden weder Assertions noch
Timeouts oder Retryeinstellungen angepasst. Der Produktionsbuild enthält den
bestehenden Hinweis auf große JavaScript-Chunks.

## Kurzer fachlicher Prüfweg

1. Basisdaten → Optionsscheine → Neues Produkt. Einige Produktdaten eingeben.
2. Unter „Basiswert suchen“ eine vorhandene aktive Aktie per Name, ISIN oder WKN
   suchen; bei gleichen Namen die Kennung vergleichen. Alternativ eine Folgeseite
   über „Weitere Basiswerte“ öffnen. Bestehende Aktie bewusst auswählen.
3. Optional „Aktie anlegen“ öffnen und dieselbe eindeutige Kennung eingeben.
   Nach dem Duplikathinweis „Vorhandene Aktie verwenden“ wählen. Produktdaten
   einschließlich Bedingungen und einer schon eingegebenen Notierung bleiben erhalten.
4. Optionsschein speichern und Seite neu laden. Gespeicherte Basiswert-ID mit
   der ursprünglichen Aktie vergleichen; die Kennungssuche liefert weiterhin
   genau einen Stammsatz. Einen inaktiven Treffer separat prüfen: konkreter
   Sperrgrund und Stammdatenprüfung, keine Auswahl oder automatische Reaktivierung.

Merge, Release und Eingriffe am Linux-PC sind für diesen Auftrag nicht freigegeben.
