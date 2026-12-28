# TradePlans: Planfreigabe und Kaufstatus

Die Übersicht `/trade-plans/overview` zeigt zwei getrennte Zustände. `APPROVED`
ist eine Planfreigabe, kein Nachweis eines erfassten Kaufs.

Der neue Bereich **Kaufstatus · alle Planversionen** liest die tatsächlich mit dem
Plan verknüpften Trades. Grau bedeutet **Noch kein Kauf erfasst**, Grün **Kauf erfasst ·
Position offen**, Blau **Kauf erfasst · abgeschlossen**, Gelb **Nur stornierte Käufe**
oder **Kaufstatus ungeklärt**. Farbe wird immer durch Text ergänzt. Grün bestätigt hier
nur die Kaufbuchung und den offenen Bestand, nicht die Qualität oder Attraktivität
von Kursdaten und nicht eine Handelsempfehlung.

Käufe früherer Versionen bleiben sichtbar. Der Status der aktuellen Version wird
separat gezeigt, sobald ein Trade zu einer anderen Version gehört. Ein neuer
Planentwurf setzt die Kaufhistorie also nicht zurück. Jeder Trade zeigt den tatsächlich
gekauften Optionsschein (aktuelle Stammdaten), seine Planversion, Kaufdatum und Link.
Ein Teilverkauf bleibt offen; ein vollständiger Verkauf zeigt zusätzlich das
Schließungsdatum. Stornierte Buchungen bleiben Historie und werden nicht als offener
Bestand gezählt. Mehrere Trades werden nicht auf einen beliebig ausgewählten reduziert.

Der Filter **Nach Kaufstatus filtern** wirkt auf den Gesamtstatus des Plans.
**Übersicht aktualisieren** lädt den Zustand neu; ein Ladefehler zeigt keine alten
Statuskarten als aktuell an. **Trade verwalten / Nachkauf** navigiert zum exakten
Trade und bucht nichts. Die Produktauswahl bleibt als eigene Navigation erreichbar;
bestehende Dublettensperren und Bestätigungen bleiben unverändert.

## Datenherkunft und Grenzen

Eine zusätzliche mengenbasierte Abfrage für alle angezeigten Plans nutzt ausschließlich
`trades.trade_plan_id`, `trade_plan_version_id` und `workspace_id`. Kein Matching über
Ticker, Optionsscheinname oder Basiswert. Ein externer Kauf ohne Planbezug startet
keinen Plan automatisch. Es wird keine neue persistierte Statusspalte eingeführt.

Nicht stornierte Trades benötigen einen wirksamen BUY-Eintrag und eine konsistente
Positionsprojektion; supersedierte Ausführungen zählen nicht als zusätzlicher Kauf.
Fehlende Kauf-/Positionsdaten sind **ungeklärt**, nicht **noch nicht gekauft**.
Ein offener Trade bleibt im Gesamtstatus sichtbar, auch wenn daneben geschlossene,
stornierte oder ungeklärte Trades existieren; die einzelnen Zustände werden genannt.

Die Kauf-/Schließungsdaten stammen aus der effektiven Positionsprojektion: bevorzugt
`opened_on` / `closed_on`, bei älteren zeitgenauen Buchungen aus `opened_at` / `closed_at`.
`created_at` oder der Erfassungszeitpunkt werden nicht als Kaufdatum verwendet.
Datumskorrekturen wirken über die bestehende Neuberechnung der Position. Fehlende
Metadaten werden nicht aus einer anderen Produktauswahl ergänzt.

Die Antwort von `GET /api/v1/trade-plans` enthält zusätzlich `execution` mit Gesamtstatus,
Status der aktuellen Version und einzelnen Trades. Ein älteres Backend ohne dieses
Feld erscheint als ungeklärt, nie automatisch ungekauft. API-Fehler werden angezeigt.

Keine Migration über `20260912_0036` hinaus. Installation mit Backend- und Frontend-
Neubau über `scripts/start-linux.sh`; die Anzeige verändert keine vorhandenen Trades.
Regressionen: Status-/Versionslogik, API-Serialisierung, echte PostgreSQL-Kauf-/Teilverkauf-/
Verkauf-/Storno-Abfolge und Isolation; Frontend-Statusfarben, Filter, Aktualisierung,
Fehlerfall, Datum/Identität; Browserdarstellung mit ausdrücklich synthetischen API-Fixtures.

## Optionsschein-Identität in der Übersicht (TP-IDENTITY-001)

Die Übersicht beschriftet den **Basiswert** ausdrücklich und zeigt zusätzlich den
**ausgewählten Optionsschein der aktuellen Planversion** mit Produktname, WKN und
ISIN. Die vorhandene API lieferte `selected_product` bereits; die TradePlan-Karte
hatte dieses Feld bisher nicht dargestellt. Es gibt keine neue API-/Providerabfrage.

Die Anzeige verwendet ausschließlich die letzte ausdrückliche Auswahl dieser
exakten Planversion. `selected_product: null` heißt noch keine Auswahl; ein fehlendes
Feld bei einem älteren Backend heißt Auswahlstatus nicht verfügbar. Fehlende oder
leere Stammdaten bleiben erkennbar unvollständig. Weder Basiswert noch frühere Käufe
oder ein anderes Produkt mit demselben Basiswert dürfen als Ersatz dienen.

**Ausgewählten Optionsschein prüfen** öffnet den bereits vorhandenen, exakt über
`run_id` verknüpften Selection Run. Navigation bucht nichts und startet keine neue
Bewertung. Auswahl ist kein Kaufnachweis: tatsächlich erfasste Optionsscheine und
frühere Planversionen bleiben unverändert im separaten Kaufstatus sichtbar.

Lokale Nachprüfung nach separat freigegebenem Frontend-Neubau: `/trade-plans/overview`
öffnen, einen Plan mit vorhandener Produktauswahl ansehen und Name/WKN/ISIN mit der
verknüpften Auswahl vergleichen. Bei einem Plan ohne Auswahl muss der entsprechende
Hinweis erscheinen; alte Käufe dürfen nicht zur aktuellen Auswahl werden. Übersicht
aktualisieren und den Prüf-Link öffnen. Dieser Prüfweg ist ausschließlich lesend;
keinen Bewertungs-, Auswahl- oder BUY-Button bestätigen. Keine zusätzliche Migration
oder Runtime-Konfiguration. Die Plan-Detailansicht und Buchungsformulare bleiben
unverändert.

Regression: `TradePlanOverviewPage.identity.test.tsx` prüft getrennte Identitäten,
gleiche Basiswerte mit verschiedenen Optionsscheinen, Versionswechsel, fehlende
Stammdaten/Alt-Backend, Fehler und abgebrochene Antworten. Der Playwright-Test
`trade-plan-warrant-identity.spec.ts` prüft Desktop/390px, lange Namen, Tastatur-Link
und den Handoff bis zur Kaufmaske ohne Schreibrequest. Seine API-Antworten sind
synthetische Fixtures, kein neuer Browser-zu-Datenbank-Buchungsnachweis.

## D11 · Zeitlicher Planbezug

Die gespeicherten IDs belegen den Erfassungsweg. Die zusätzliche Prüfung
`opening_plan_timing` bewertet die erste wirksame Kaufbuchung in der Planübersicht.
Die Nachbetrachtung liefert `planning.purchase_timings` getrennt für jede wirksame
BUY-ID, einschließlich Nachkäufen. Ein externer Kauf bleibt ohne Planbezug, auch
wenn ein passender Plan für dasselbe Produkt vorhanden ist.

| Beleglage | Zeitliches Ergebnis |
| --- | --- |
| Freigabe zur exakten Plan-ID, Versions-ID und Versionsnummer fehlt | `APPROVAL_MISSING` |
| Erstellzeit, Status und Ablösung passen nicht zusammen | `HISTORY_CONFLICT` |
| Ausführung vor der Freigabe | `BEFORE_APPROVAL` |
| Gleicher Zeitpunkt wie Freigabe, Ablösung oder Gültigkeitsende ohne Reihenfolgenbeleg | `ORDER_UNPROVEN` |
| Nur ein Teil des Kauftags ist abgedeckt, seine Zeitzone fehlt oder die Zeit ist unbekannt | `DATE_ONLY` bzw. `TIME_UNKNOWN` |
| Ausführung nach der Ablösung bzw. nach dem dokumentierten Einstiegsfenster | `AFTER_SUPERSESSION` bzw. `ENTRY_EXPIRED` |
| Zeitgenaue Ausführung oder vollständiger lokaler Kauftag innerhalb des freigegebenen Fensters | `VALID_AT_EXECUTION` |

Für einen Kauf ohne Uhrzeit muss die Freigabe vor Beginn des gesamten lokalen
Kauftags liegen und bis zum nächsten Tagesbeginn ausreichen. Maßgeblich ist die
Zeitzone der wirksamen Kaufbuchung, auch bei Sommerzeitwechsel. Bei Freigabe am
selben Tag bleibt die Reihenfolge offen. Keine Uhrzeit wird ergänzt.

Die Freigabe stammt aus dem unveränderlichen Freigabebeleg. Das Ende einer
abgelösten Version stammt aus dem genau einmal belegten Statusübergang dieser
Version. Ein späterer Entwurf hat keine Wirkung auf das Zeitfenster. Der Zeitpunkt
der tatsächlichen Kaufentscheidung ist im Altvertrag nicht eigenständig dokumentiert
und wird weder aus der Ausführung noch aus der Belegerfassung abgeleitet.

Ein verspäteter Beleg kann beim Plankauf die ausdrücklich benannte, inzwischen
abgelöste Version verwenden, wenn das Ausführungsfenster eindeutig belegt ist.
Andernfalls bleibt für einen realen Kauf ohne gültige Version die externe
Erfassung verfügbar. Für aktuell freigegebene Versionen bleibt der ursprüngliche
Erfassungsweg erhalten, auch wenn die Zeitprüfung offen ist. Eine Zeitkorrektur
ändert die Bewertung beim nächsten Lesen. Frühere Ausführungsbelege bleiben
in der Historie. Buchungen, Grenzwerte und Journaltexte werden nicht umgeschrieben.

Ein gemeinsames Plandiagramm setzt eine gültige zeitliche Prüfung aller wirksamen
Käufe voraus. Bei einer Lücke bleiben Planinhalt, wirksame Managementereignisse und
das tatsächliche Ergebnis sichtbar. Der technische Planverweis zur Herkunft des
aufgezeichneten Regelwerts wird nicht nachträglich verändert.
