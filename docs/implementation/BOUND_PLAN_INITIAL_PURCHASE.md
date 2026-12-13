# Gebundener Tradeplan bis zum ersten Kauf

## Integrationsauftrag vom 13.12.2026

Der Nutzer hat #391 und #396 inzwischen zur inhaltlichen Prüfung, zum Merge
bei grünen aktuellen Prüfungen und zur anschließenden PC-Bereitstellung
freigegeben. Der unten dokumentierte ursprüngliche Auftrags- und Prüfstand
bleibt historisch. Die Integration erhält den auf Main veröffentlichten
ISIN-Vorschau-/Bestätigungsweg und die externe Kaufbuchung additiv.
Der aktuelle #396-Head `4cd35f005684827773d0b10ab046407df986048a` wird mit
vollständiger Commitfolge in #391 übernommen. Beide PR-Heads und anschließend
der gemeinsame Mainstand benötigen ihre eigenen regulären Prüfungen.

Die vorher unveröffentlichte Migration aus #391 wird als `20261213_0066`
hinter dem unveränderten Onboarding-Schema `20261211_0065` eingeordnet.
Der echte PostgreSQL-Updatefall muss gespeicherte Buchungen, Altpläne und
bestehende Onboarding-Entwürfe erhalten. Aktuelle Schema-Guards zeigen auf
diesen einen neuen Abschluss. Die gemeinsame [PC-Liefernotiz v1.5.68](../releases/V1.5.68-BOUND-PURCHASE-AND-UNDERLYING.md)
trennt neue Qualifikation, Veröffentlichung und spätere Installation.


## Auftrag und Ausgangsstand

Dieser Schnitt schließt den Weg von einem freigegebenen, an einen konkreten
Optionsschein gebundenen Plan in die Erfassung des tatsächlich erfolgten Kaufs.
Prüfgrundlage ist `main` `4a02824d652d97524eae63e5bc9a46a6bf828040`, Version
`1.5.63`. Die vorhandene [Optionsscheinbindung](../releases/V1.5.63-TRADEPLAN-OPTIONSSCHEIN.md)
und die [Kaufwährungsherkunft](EXECUTION_CURRENCY_REUSE_QUALIFICATION.md)
werden weiterverwendet. Der aktuelle Code enthält zusätzlich qualifizierte
historische Währungsbelege; das frühere Wiederverwendungsdokument beschreibt
nicht allein den heutigen Resolverumfang.

Der Auftrag umfasst einen getrennten Branch mit synthetischer Qualifikation.
Er autorisiert keine echten Buchungen, keinen Merge, keinen Release und keine
Änderung am Linux-PC. Veröffentlichungsstand, Installation und reale
Nutzerbestände werden durch diese Dokumentation nicht bestätigt.

## Begrenztes Quelleninventar

| Benötigte Information | Vorhandene Quelle und Bindung | Verwendung in diesem Schnitt |
|---|---|---|
| Konkreter Optionsschein | `TradePlan.warrant_id` mit exaktem Planversionsbezug; Product-Owner mit stabiler Produkt-ID, Name, ISIN, WKN, Emittent und Basiswert | Den gebundenen Schein anzeigen und seine Identität beim Buchen erneut prüfen. Kein Ersatz durch den ersten Schein desselben Basiswerts. |
| Bekannte Produktmerkmale | Vorhandene Product-Reads für Produkt, Terms-Versionen und Listings | Bekannte Stammdaten anzeigen; keine erneute Stammdateneingabe. Basispreis-/Basiswertwährung ist kein Kaufwährungsbeleg. |
| Bestehende Produktauswahl | `ProductSelection` mit Evaluation, Listing und exakter Planversion; `SqlAlchemyWorkspaceSelectionResolver` | Bestehender Auswahlweg bleibt verwendbar. Der neue direkte Planeinstieg erfindet keine Auswahl oder Evaluation. |
| Tatsächliche Menge, Stückpreis und Ausführungszeit | FT-009-Capture und unveränderliche `ExecutionRecord`-Fakten | Ausschließlich tatsächliche Angaben erfassen; Planpreis und Marktkurs bleiben Kontext. Es gibt keinen Preis-Fallback aus dem Plan oder einer Quote. |
| Explizite Kaufwährung | `execution_currency_confirmations`, an Workspace, Trade und konkrete Ausführung gebunden | Vorhandenen Declaration-/Capture-Vertrag benutzen. Erst der bewusste Buchungsklick speichert die übernommene tatsächliche Angabe; kein zusätzlicher Pflicht-Haken. |
| Qualifizierte Währungsbelege | `CurrencyEvidence`, `resolve_execution_currencies`, `resolve_historical_currency` und der lesende `execution-currency-preview` | Bestehende Herkunft und Konfliktprüfung weiterverwenden. Eindeutige historische Notierungswährung im neuen Erstkaufweg als änderbaren Vorschlag zeigen. |
| Heutige Notierung | Produktgebundene `WarrantListing`-Daten mit `quotation_currency_code` | Nur bei eindeutiger Evidenz als gekennzeichneten Vorschlag anbieten. Sie beweist weder einen historischen Kauf noch dessen Ausführungswährung. |
| Ungebuchter eigener Brokerkauf | Im gelesenen Repository kein qualifizierter Import-/Belegbestand mit Menge, Preis und Datum vorhanden | Fehlende tatsächliche Angaben abfragen. Für diesen Schnitt wird kein neuer Brokerimport oder hypothetischer Importadapter gebaut. |

### Warum vorhandene Importe nicht als eigener Kauf übernommen werden

`CurrencyEvidence` der Art `EXECUTION_DOCUMENT` benötigt bereits eine konkrete
`trade_id` und `execution_id`. Der Owner prüft die vorhandene Buchung und deren
Produkt-/Workspacebindung. Dieser Beleg enthält Währung beziehungsweise
Handelsplatz, aber keinen ungebuchten Kauf mit Menge, Preis und Datum. Ein
Dokument einer anderen Buchung darf deshalb keine neue erste Kaufausführung
begründen. Die bestehende Produktvorschau filtert solche fremden
Ausführungsbelege ausdrücklich aus.

Der Hebeltrader-Dateiimport erfasst externe Beobachtungen. Auch
`ExecuteExternalObservationAsTradeService` verlangt für den eigenen Trade die
tatsächliche Menge, den tatsächlichen Stückpreis und die Ausführungszeit. Eine
Beobachtung, ein empfohlenes Geschäft oder ein Marktkurs ist kein eigener
Ausführungsbeleg. Die Produktauswahl-Evaluation enthält ebenfalls keine
tatsächliche Kaufausführung.

## Öffentlicher Vertrag des direkten Planeinstiegs

`POST /api/v1/trade-position/purchases/from-plan` nimmt die exakten IDs von
Plan, Planversion und angezeigtem Produkt sowie tatsächliche Menge, Stückpreis
und Ausführungszeit entgegen. Der bestehende Zeitvertrag verwendet entweder
`executed_at` mit Zeitzone oder `executed_on` mit `execution_timezone`.
`currency_confirmation` und `request_id` verwenden die bestehenden
Capture-Verträge.

Der Owner akzeptiert ausschließlich die freigegebene gebundene Planversion
des aktuellen Workspace. Er prüft die erwartete Produkt-ID gegen die
gespeicherte Bindung. Ein Produktwechsel oder eine inzwischen aufgehobene
Freigabe muss sichtbar scheitern, statt den Kauf still umzuleiten. Ein
ungebundener Altplan bleibt ungebunden; der neue Endpoint repariert ihn nicht.

Der neue Trade besitzt `origin=WORKSPACE_PLAN` und bewahrt `trade_plan_id`
sowie `trade_plan_version_id`. `product_selection_id` und
`product_evaluation_id` bleiben dabei leer. Ein Trade mit vorhandener echter
Auswahl behält `WORKSPACE_SELECTION`; ein externer Trade behält `EXTERNAL`.
Der neue Herkunftswert bezeichnet den tatsächlichen Einstieg und ersetzt
keine historische Herkunft. Trade, erste Execution, Position und eine
gegebenenfalls übernommene Kaufwährung werden gemeinsam gebucht.

Die Migration `20261213_0066` folgt auf `20261211_0065` und erweitert nur
die historische Provenienzbedingung
`ck_trades_ck_trades_origin_provenance` um diesen Herkunftswert. Der doppelte
Namenspräfix stammt aus Migration `20260817_0014` und bleibt erhalten.
Sie aktualisiert keine
vorhandenen fachlichen Zeilen. Ein Downgrade verweigert den Rückbau, sobald
ein `WORKSPACE_PLAN`-Trade existiert; die neue Herkunft wird nicht gelöscht
oder in eine andere Herkunft umgedeutet.

## Währung und bewusste Übernahme

Der Erstkaufentwurf trennt tatsächliche Eingaben von einem Notierungsvorschlag.
Ein eindeutiger Vorschlag ist sichtbar, änderbar und muss nicht erneut getippt
werden. Er wird beim Öffnen, Laden, Bearbeiten oder Verlassen der Maske nicht
gespeichert. Erst die Buchungsaktion übergibt die bewusst übernommene Währung
als vorhandene `USER_CONFIRMED`-Declaration. Es gibt keinen zusätzlichen
Bestätigungshaken.

Eine tatsächliche abweichende Währung laut Abrechnung hat Vorrang. Ein
qualifizierter Ausführungsbeleg darf nicht durch einen Listingvorschlag
überschrieben werden. Fehlt eindeutige Evidenz oder widersprechen sich
relevante Quellen, bleibt das Währungsfeld offen. Ein unvollständig gelesener
Quellenstand gilt nicht als nachgewiesene Quellenlücke.

Plan-/Basiswert-/Basispreiswährung sowie Plan- und Marktpreise bleiben aus
der Ableitung ausgeschlossen. Ein Vorschlag wird weder nach einem
Produkt-/Planwechsel noch durch eine verspätete Antwort für einen alten
Kontext übernommen. Eine eigene tatsächliche Eingabe wird nicht durch einen
späteren Vorschlag überschrieben.

Die Herkunftslogik für Nachkäufe, Verkäufe und Korrekturen bleibt beim
bestehenden Execution-Owner. Eigene Bestätigung, exakter Ausführungsbeleg,
qualifizierte historische Notierung, zulässige gleichseitige Korrekturherkunft
und vollständig bekannter Kaufpräfix behalten ihre bestehenden Regeln. Der
neue Vorschlag schreibt keine historische Buchung und erzeugt keine
zusätzlichen Bestätigungen für abgeleitete Folgeausführungen.

## Synthetische Abnahme

Alle Schreibtests benötigen eine abgegrenzte Wegwerfumgebung ohne echte
Bestände oder Provideraufrufe. Die folgenden Fälle sind Abnahmeanforderungen;
ihre Auflistung behauptet keinen bestandenen Testlauf.

| Fall | Zu prüfendes Ergebnis |
|---|---|
| Zwei synthetische Scheine A/B desselben Basiswerts, je ein gebundener freigegebener Plan | Name/ISIN und bekannte Merkmale gehören jeweils zum exakten Schein. Gespeicherte Trade-/Execution-Produkt-ID und Planversion stimmen überein. |
| Eindeutige Notierungswährung | Editierbarer, gekennzeichneter Vorschlag; kein Tippen des Codes und kein Pflicht-Haken. Vor Buchen keine Währungsbestätigung; nach Buchen genau die übernommene Erklärung. |
| EUR-Notierung, tatsächliche USD-Abrechnung | Bewusst angegebene tatsächliche USD-Währung wird gespeichert, EUR bleibt ausschließlich Vorschlagsquelle. |
| Exakter vorhandener `EXECUTION_DOCUMENT`-Beleg mit abweichender Währung | Bestehender Owner löst die konkrete Buchung nach dem Beleg auf. Dieser getrennte Regressionstest wird nicht als vorhandener Erstkaufimport ausgegeben. |
| Keine oder widersprüchliche Währungsevidenz | Nur die tatsächliche Währung bleibt zur Klärung offen; bekannte Produktdaten und bereits eingegebene Kaufdaten bleiben erhalten. Keine Ableitung aus Plan/Basiswert. |
| Planpreis, Marktpreis und Kaufpreis absichtlich verschieden | Nur der tatsächliche Kaufpreis steht in `ExecutionRecord.price_per_unit` und der Positionskostenbasis. |
| Produktwechsel, fremder Workspace, ungebundener Altplan oder veralteter Planstand | Keine Buchung für ein still ersetztes Produkt; vorhandene Historie bleibt unverändert. |
| Wiederholung derselben Buchungsanfrage beziehungsweise konkurrierender Erstkauf | Bestehende Replay-/Konfliktgrenzen bleiben erhalten; kein unbeabsichtigter doppelter Trade oder Kauf. |
| Nachkauf, SELL und gleichseitige Korrektur | Bestehende Herkunft und Anzahl ausdrücklicher Währungsbestätigungen bleiben unverändert. |
| Maske schließen, Produkt-/Planwechsel, verspätete Antwort | Keine Buchung; keine Übernahme eines Vorschlags aus einem vorherigen Kontext. |

## Prüfstand und Grenzen

Der getrennte Branch ist `fix/bound-plan-initial-purchase-20261209`. Der
[Entwurfs-PR #391](https://github.com/burckhju/trading-workspace/pull/391)
führt die tatsächlich ausgeführten Ergebnisse mit dem jeweils geprüften
Commit; seine Checks verlinken die vollständigen Laufprotokolle. Ein Ergebnis
gilt nur für seinen geprüften Stand. Eine Testsammlung oder ein gestarteter
Job ist noch kein bestandener Lauf.

| Nachweisstelle | Gegenstand |
|---|---|
| `ProductSelectionPage.purchase.test.tsx`, `ProductSelectionPage.purchase-context.test.tsx`, `useInitialPurchaseCurrency.test.tsx` | Exakte Identität beider Scheine, fehlende/widersprüchliche Evidenz, bewusst übernommener Vorschlag, tatsächliche abweichende Währung, Preis- und Entwurfserhalt sowie verspätete Antworten. |
| `test_purchase_context.py`, `test_plan_purchase.py`, `test_plan_purchase_api.py`, `test_plan_purchase_migration.py` | Planfreigabe, Versions-/Produktprüfung, Request- und Provenienzvertrag sowie der tatsächliche Constraintname aus der Migrationshistorie. |
| `tests/integration/backend/test_bound_plan_purchase_postgres.py` | Wirklich gespeicherter Marktpreis `7.77`, Planpreis `100.11` und Kaufpreise `2.35`/`3.45`; persistierte Identität, Kostenbasis, paralleles Replay, Herkunft der Folgeausführungen und Downgradegrenze. |
| `tests/e2e/bound-plan-initial-purchase-postgres.spec.ts` | Vollständiger Browserweg aus Plan und Übersicht ohne FT-008-Run, beide Scheine, Währungslücke/-konflikt, Vorschlag ohne erneutes Tippen sowie tatsächliche Request-, Response- und Timeline-Persistenz. |
| `tests/e2e/execution-currency-reuse.spec.ts`, `tests/e2e/trade-plan-warrant-binding-postgres.spec.ts` | Erhalt des bisherigen Auswahlwegs, bewusste Erstkaufbestätigung und unveränderte Herkunft für Nachkauf/SELL. |
| Vorhandene Backend-, Frontend- und vier End-to-End-CI-Jobs | Unveränderte Qualitäts- und Coveragegrenzen, Migration in einer frischen PostgreSQL-Datenbank sowie bestehende Berichts-, Governance- und Lernwege. |

Das Quelleninventar ist ein Repositorybefund; es behauptet keinen Zugriff
auf Nutzerbestände oder einen vorhandenen Brokerbeleg. Ein Mock-Test belegt
keine PostgreSQL-Persistenz. Docker-/PostgreSQL- oder Browsergates werden nur
dann als bestanden bezeichnet, wenn sie auf dem angegebenen Stand tatsächlich
gelaufen sind. Der Versionsschutz eines Entwurfs-PRs veröffentlicht keinen
Tag; Merge, Release und Linux-PC bleiben außerhalb dieses Auftrags.
