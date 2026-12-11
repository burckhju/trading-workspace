# Optionsschein aus exakter ISIN vorbereiten und bestätigen

**Arbeitsstand: 11.12.2026 · Branch-Entwurf `feat/warrant-confirmed-onboarding`.**
Die anschließend freigegebene Versionsvorbereitung und PC-Bereitstellung stehen
in der [Liefernotiz v1.5.66](../releases/V1.5.66-WARRANT-ONBOARDING.md).
Die folgenden Abgleichs- und Implementierungsnachweise behalten ihren damaligen
Stand; die endgültige Version benötigt ihre eigenen PR- und Main-Prüfungen.

Dieser Schnitt verbindet die vorhandenen Product-, Import-, Dokument- und
Marktdatenpfade zu einer deutschen Vorschau. Ein bestätigtes Produkt wird über
seine interne Produkt-ID weitergegeben. Die Software trifft keine Kauf- oder
Ausstiegsentscheidung.

## Abgeglichener Repository- und Lieferstand

| Ebene | Am 11.12.2026 geprüfter Stand | Bedeutung für diesen Schnitt |
|---|---|---|
| Aktuelles `main` | [`72c1e85c3b711db9eb1c64438c6c619d5a675274`](https://github.com/burckhju/trading-workspace/commit/72c1e85c3b711db9eb1c64438c6c619d5a675274) | Der Branch wurde nach dem zwischenzeitlichen Merge von #394 auf diesen Stand übertragen. Ursprüngliche Basis war `fb714d11f4c4d69426e5e16ef11079ef5b26337c`; bestehende Dienste bleiben zuständig. |
| Veröffentlichter Softwaretag beim Abgleich | [`v1.5.64`](https://github.com/burckhju/trading-workspace/tree/v1.5.64) auf `5fda1a7f0f9cda6f3339abeee0d1a8baf074e46c` | `main` bereitet bereits 1.5.65 vor; der Tag `v1.5.65` war beim Abgleich noch nicht vorhanden. Dieser Vorschauablauf ist weiterhin kein veröffentlichter Stand. |
| gettex-Einrichtung | [#388](https://github.com/burckhju/trading-workspace/pull/388) und [#390](https://github.com/burckhju/trading-workspace/pull/390), zusammengeführt | Dauerhafter Einrichtungsauftrag, gemeinsame Dateierkennung und vorhandene Einstellungen bleiben zuständig. |
| Kauf aus gebundenem Plan | [#391](https://github.com/burckhju/trading-workspace/pull/391), offener Entwurf auf `aff25023efb02768b52289319ba748e40c8ab669` | Nicht integriert. Der neue Link zur tatsächlichen Kauferfassung verwendet den vorhandenen **externen Kauf** und behauptet keine `WORKSPACE_PLAN`-Provenienz. |
| Zweckgebundene Optionsscheinkurse | [#394](https://github.com/burckhju/trading-workspace/pull/394), am 11.12.2026 um 21:35 Uhr MEZ zusammengeführt | Bestandteil der neuen Basis. Der unveränderte öffentliche Kursversorgungsbericht bleibt für den Produktvorschlag zuständig. Nach dem Kauf nutzen Positionen die dort eingeführte zweckgebundene Prüfung; keine zweite Quote-Engine. |
| Linux-PC | In diesem Auftrag nicht gelesen und nicht verändert | Historische PC-Belege im Backlog gelten nur für ihren jeweiligen Zeitpunkt; kein aktueller Installationsstand wird vorausgesetzt. |

Der Vorschlagsablauf ändert keine Versionsnummer gegenüber seiner aktuellen
`main`-Basis. Für diesen Auftrag wurden kein PR-Merge, Release, keine Installation
und keine Betriebsabnahme ausgeführt.

## Nutzerablauf und verbleibende Entscheidungen

1. In der Produktanlage einmal die genaue, prüfziffergültige ISIN eingeben.
   Alternativ startet eine bestehende Importzeile denselben Produktablauf mit
   ihrer `import_row_id`. Der Importreader verwendet die ausdrücklich enthaltene
   Produkt-ISIN oder eine bereits eindeutig bekannte Produktidentität. Fehlt die
   ISIN dort, wird sie einmal nachgefragt. Produktname oder Basiswertname ersetzen
   diese Identität nicht.
2. „Vorschlag vorbereiten“ liest vorhandene Stammdaten, Originaldokumente,
   bestätigte Notierungen und vorhandene Kursstände. Die deutsche Vorschau zeigt
   je Feld den Wert, die Quelle und den Belegstand. Bei einem bereits vorhandenen
   Schein zeigt sie Änderungen und Konflikte statt erneut alle Stammdaten
   abzufragen. Neue Notierungsvorschläge stehen in einer eigenen Tabelle.
3. Fehlende Pflichtangaben und echte Konfliktentscheidungen werden gemeinsam
   gezeigt. Belegte eindeutige Werte benötigen keine erneute Eingabe. Zu den
   Pflichtangaben des bestehenden Product-Owners gehören Produktname,
   Emittenten- und Basiswertzuordnung, Call/Put, Basispreis, Bezugsverhältnis und
   Laufzeitdatum. Fehlt eine passende Referenz, wird sie über den vorhandenen
   Referenzdatenablauf ergänzt; danach kann derselbe Vorschlag erneut geprüft
   werden. Eine UUID muss der Nutzer dafür nicht eintippen.
4. „Bestätigen“ übernimmt den aktuell geprüften Vorschlag einmalig. Hat sich
   seine Grundlage geändert, erscheint zuerst die aktualisierte Vorschau. Die
   ISIN und weiterhin gültige Entscheidungen bleiben erhalten. Ein erneuter
   Aufruf derselben bestätigten Vorschlags-ID liefert dieselbe Produkt-ID.
5. Die Ergebnisansicht öffnet den Tradeplan mit `warrant_id` oder die tatsächliche
   externe Kauferfassung mit `product_id`. Produkt-ISIN und Stammdaten werden
   dort nicht neu eingegeben. Kaufpreis, Menge, Ausführungszeit und tatsächliche
   Buchungswährung werden aus dem Beleg bzw. der bestätigten Buchung erfasst.

Bei bestehenden Produkten ändern widersprechende Emittenten-, Basiswert- oder
bereits gesetzte WKN-Angaben keine Identität stillschweigend. Dafür bleibt der
jeweilige vorhandene Korrekturablauf zuständig. Eine WKN aus einem Import ist
zusätzlicher Identitätsbeleg: Bei einem Widerspruch ist die Entscheidung offen;
eine geänderte Importkennung wird im ursprünglichen Import korrigiert.

Optionale fehlende oder widersprüchliche Belege bleiben sichtbar offen. Sie
erzwingen keine vollständige manuelle Stammdateneingabe und blockieren nur die
Prüfung, die sie benötigt. Ein fehlender Geldkurs verhindert beispielsweise
keine Anlage eines vollständig belegten Optionsscheins. Der gewählte
Ausstiegshandelsplatz bleibt eine Nutzerentscheidung.

## Quellen und bestehende Verantwortliche

| Verantwortung | Wiederverwendeter Pfad | Beitrag und Grenze |
|---|---|---|
| Produktidentität und Bedingungen | [WarrantService](../../backend/app/features/product/service/application.py), [ProductReferenceReader](../../backend/app/features/market/service/product_references.py) | Suche und Konkurrenzschutz anhand Workspace + exakter ISIN; bestehende UUID, versionierte Terms, aktive Referenzen und vorhandene Notierungen. Gleichnamige Scheine bleiben getrennt. |
| Emittentendokumente | [product_review_documents](../../backend/app/providers/product_review_documents.py), [ProductReviewEvidenceReader](../../backend/app/features/product/service/review_evidence.py) | Bestehende Original-KID-Routen für JPMorgan, BNP Paribas, Société Générale und UniCredit/HVB. Extraktion nur ausdrücklich belegter Felder; Bindung an genaue ISIN und qualifizierten Originalhost. Keine allgemeine Web- oder Namenssuche. |
| Gemeinsame Beschaffung | [WarrantOnboardingSources](../../backend/app/features/product/service/onboarding_sources.py) | Ein Collector für Eingabe und Import. Vorhandene Originale werden wiederverwendet; höchstens vier bereits unterstützte, registrierte Quellen werden bei Bedarf abgefragt. Ein ausgeschalteter JPMorgan-Anbieter wird nicht aktiviert. |
| Importidentität und Rückbindung | [ProductOnboardingImportReader / Service](../../backend/app/features/learning/application/product_onboarding.py), [BulkImport-Service](../../backend/app/features/learning/application/bulk_import_service.py) | Exakte Zeile, Datei, Hash und Job; ausdrückliche Produkt-ISIN bzw. bereits eindeutig zugeordnetes Produkt. Bestätigte Produkt-ID wird atomar zurückgebunden. Die Annahme der historischen Beobachtung bleibt ein eigener Import-Schritt. Empfehlungspreise werden nicht zu Ausführungspreisen. |
| Bestätigte Kurswege und gespeicherte Geldkurse | [QuoteCoverageService](../../backend/app/features/market_data/service/quote_coverage.py) | Passiver öffentlicher Bericht aus `main`; bestätigte Route und vorhandener Geldkurs werden getrennt gelesen. Keine zusätzliche Quote-Engine und kein eigener Kursabrufzyklus. |
| gettex-Entdeckung und Einrichtung | Gemeinsamer gettex-Adapter und bestehender Einrichtungsauftrag aus [#388](https://github.com/burckhju/trading-workspace/pull/388)/[#390](https://github.com/burckhju/trading-workspace/pull/390) | Nur mit bereits aktiviertem Adapter und bestätigter Privatnutzung. Beleg der exakten ISIN, MIC und Notierungswährung einschließlich beider Originaldatei-Hashes. Die Vorschau aktiviert oder überschreibt kein Mapping. Bestehende Einrichtungs- und Hintergrundregeln bleiben maßgeblich. |
| Kalenderbelege | [read_calendar](../../backend/app/features/market_data/service/review_calendars.py) | Ausschließlich gespeicherte, qualifizierte Kalender mit konkreter Marktrolle und begrenztem Zeitraum. XNYS nur bei passendem vertraglichem Referenzmarkt, XSTU nur für eine entsprechende Notierung. Ein Tageskalender belegt keine Uhrzeiten oder aktuelle Marktöffnung. |

Automatisch vorbereitet werden, soweit belegt: Produktname, WKN,
Emittentenname/-zuordnung, Basiswertname und -kennung, Call/Put, Basispreis mit
Währung, Bezugsverhältnis, Terminrollen, Produkt- und Basiswertwährung,
Notierungen, Preiseinheit, vertraglicher Referenzmarkt und Kalenderabdeckung.
Die Basiswert-ID wird aus der ausdrücklich belegten Basiswert-ISIN oder einer
bestehenden exakten Importzuordnung abgeleitet. Eine bloß im Dokument vorkommende
weitere ISIN genügt dafür nicht.

Jeder übernommene Beleg behält Herkunft, Beobachtungs-/Abrufzeit und vorhandenen
SHA-256-Nachweis. Originaldokumente und Konfliktalternativen bleiben im
bestätigten Vorschlagsbeleg nachvollziehbar. Widersprechende optionale Felder
werden dadurch nicht still zu autoritativen Produktfakten. Die bestehenden
Review-Reader behalten die betroffenen Prüfungen offen, bis ein geeigneter
späterer Beleg den Konflikt auflöst.

## Währungen, Termine und Bereitschaft

| Begriff | Behandlung |
|---|---|
| Produktwährung | Vertragsbezogener Dokumentbeleg; keine Ableitung aus einem Börsenlisting. |
| Basiswertwährung | Eigener Beleg für den Basiswert; seine Kennung oder ein beliebiges Listing genügen nicht. |
| Basispreiswährung | Gehört zum Strike und wird zusammen mit ihm angezeigt. |
| Notierungswährung | Gehört zur jeweiligen Notierung/MIC. Mehrere unterschiedliche Notierungen sind kein pauschaler Produktwährungskonflikt. |
| Tatsächliche Buchungswährung | Gehört zur bestätigten Ausführung. Ein EUR-notierter Schein darf deshalb eine tatsächlich belegte USD-Kaufbuchung besitzen. |
| Letzter Handelstag | Eigene Terminrolle, soweit vorhanden mit Platzbezug. |
| Ausübungs-/Bewertungstag | Belegtes Produktende mit ausdrücklich gespeicherter Terminrolle. Ein historisch vorhandenes `maturity_date` erhält keine erfundene neue Rolle. |
| Zahlungstag | Separater Beleg einschließlich vorhandener Qualifizierung; wird nicht als Produktende umgedeutet. |
| Referenzmarkt und Ausstiegsplatz | Vertraglicher Referenzmarkt benötigt einen eigenen Beleg. Eine Notierung benennt keinen vertraglichen Referenzmarkt und keine persönliche Ausstiegsentscheidung. |

Die Vorschau zeigt drei unabhängige Aussagen:

| Anzeige | Aussage |
|---|---|
| Kursweg bestätigt | Ein gespeichertes geprüftes Mapping oder ein qualifizierter gettex-Routenbeleg ist vorhanden. Beim neuen Beleg nennt die Vorschau ausdrücklich die noch folgende Einrichtung. |
| Geeigneter Geldkurs vorhanden | Ein gespeicherter Geldkurs erfüllt das vorhandene Altersbudget für die Anzeige. Das belegt noch keine Eignung für jeden Bewertungszweck. |
| Einstandsvergleich auswertbar | Benötigt die tatsächliche Kaufbuchung und die dafür erforderlichen Kurs-, Währungs-, Einheiten- und weiteren Prüfbelege. Im reinen Produktvorschlag bleibt dieser Status offen. |

Fehlende optionale Evidenz kann durch die bereits erlaubten Hintergrundpfade
später ergänzt werden. Dieser Schnitt verändert weder deren Freigaben noch
Providerkosten, Schedulerintervalle, Frischegrenzen oder manuelle Mappings.

## Persistenz, Bestätigung und Parallelität

[WarrantOnboardingService](../../backend/app/features/product/service/onboarding.py)
speichert zunächst nur einen Entwurf in `warrant_onboarding_proposals`.
Der Entwurf enthält Originale/Quellen, Entscheidungen, Ausgangsbasis, Vorschau
und Fingerprint. Vor der Bestätigung entstehen keine Produktstammdaten,
Notierungen oder manuellen Kurszuordnungen.

Der Fingerprint bindet die Bestätigung an Produkt-/Termsstand, Referenzen,
Importzeile samt Originaldatei, vorhandene Belege und relevante
Quelleneinstellungen einschließlich Anbieterreihenfolge und Freigaben.
Schwankende Kurse sind kein Anlass, bekannte
Produktdaten erneut abzufragen. Vor dem Schreiben werden Vorschlag, genaue
Produktidentität, benötigte Referenzen und gegebenenfalls Importzeile/Datei
gesperrt und erneut geprüft. Ein geänderter Stand führt zu `REFRESHED`.
Unter diesen Datenbanksperren findet keine neue Netzbeschaffung statt.

Bei `CONFIRMED` schreiben die bestehenden Owner die geprüften Produktdaten,
gegebenenfalls neue Terms/Notierungen, geeignete Originalbelege und die
Importzuordnung in einer Transaktion. Erst danach bindet der Beleg die
bestätigte Produkt-ID. Fehler rollen alle diese Änderungen gemeinsam zurück.
Ein Replay desselben bestätigten Vorschlags liefert dieselbe UUID, auch nach
einem späteren Lifecycle-Wechsel. Ein paralleler zweiter Vorschlag derselben
ISIN erhält gegebenenfalls eine aktualisierte Vorschau zum inzwischen
angelegten Produkt; die vorhandene Unique-Constraint bleibt maßgeblich.

Migration:
[`20261211_0065_warrant_onboarding.py`](../../backend/migrations/versions/20261211_0065_warrant_onboarding.py)
folgt auf `20261209_0064` und legt ausschließlich die zusätzliche
Vorschlagstabelle mit Workspace-/Produktbezug und Workspace-/ISIN-Index an.
Bestehende Produkte werden nicht nachträglich umgeschrieben. Der offene
Entwurf #391 besitzt ebenfalls einen Nachfolger mit Suffix `0065`.
Bei einer späteren gemeinsamen Integration müssen Revisionsfolge und
Alembic-Head ausdrücklich konsolidiert und erneut geprüft werden; dieser
Branch integriert die fremde Migration nicht.

## Produkt-ID an Plan und tatsächlichen Kauf übergeben

Der Planlink lautet `/trade-plans?warrant_id=<Produkt-UUID>`. Der vorhandene
Tradeplan-Owner löst damit das bestätigte Produkt auf. Der separate Kauflink
lautet `/executions?product_id=<Produkt-UUID>` und nutzt den bereits bestehenden
Endpunkt `POST /api/v1/trade-position/purchases/external`.

Die Oberfläche bezeichnet diesen Weg als **tatsächlichen externen Kauf**.
Sie erzeugt keine Plan-/Auswahlprovenienz aus einem bloßen Navigationslink.
Ein Kauf aus einer vorhandenen Produktauswahl nutzt weiterhin deren eigenen
Kaufablauf. Die direkte Buchung mit `WORKSPACE_PLAN`-Provenienz aus #391 ist
nicht Teil dieses Branches.

Die Kauferfassung füllt weder Markt- noch Plankurse als tatsächlichen Preis
vor. Menge, Preis, Zeit und Währung bleiben an der Buchungsbestätigung. Ein
Statuswechsel des Produkts setzt bereits erfasste Ausführungsdaten nicht
zurück. Nach einer unklaren Transportantwort wird dieselbe Kaufanfrage mit
derselben Request-ID wiederholt.

## Synthetische Prüfung und Grenzen

| Prüfung | Ergebnis dieses Arbeitsstands |
|---|---|
| Vollständige Product-Unit-Suite | 431 nach dem Abgleich mit `main` bestanden, einschließlich 29 Product-Onboarding-Fällen; unter anderem fehlende Kurse, getrennte Identitäten bei gleichem Namen, Konflikte, manuelle Mappings, Aktualisierung und Replay. Unveränderte bestätigte Belege werden ausgeblendet; eindeutig korrigierte optionale Originalwerte erscheinen als prüfbare Änderung. |
| Onboarding-API-Vertrag | 9 bestanden; typisierte Vorschau/Bestätigung und begrenzte Eingaben. |
| Dokumentparser, Quellen und feldweise Evidenz | 151 bestanden; genaue Produkt-/Basiswertkennungen, Originalbytes, Quellenhashes, fortbestehende Konflikte und gezielte spätere Auflösung. |
| Collector und bestehende Anbieterfreigaben | 33 bestanden, in der Product-Suite enthalten; zusätzlich führen geänderte Frankfurt-, Vontobel-, Stuttgart- und Morgan-Stanley-Freigaben zu einer aktualisierten Vorschau ohne Produktwrite oder aktiven Abruf. |
| Importparser, Importreader/-übergabe und bestehender Bulk-Import-Service | 73 bestanden; ausdrückliche Produkt-ISIN im Produktabschnitt, Abgrenzung von Basiswert-/Vergleichskennungen, Originalidentität, Sperren, unveränderte manuelle Zuordnungen und Übergabe ohne eigenen Commit. |
| Echte PostgreSQL-Workflowtests | 4 bestanden auf lokalem PostgreSQL 16.2 mit migrierten, geschützten Testdatenbanken: Produkt/Plan/USD-Kauf, parallele Bestätigung in zwei Sitzungen, atomare Importzuordnung/Replay sowie vollständiger Rollback bei absichtlichem Fehler nach dem Import-Flush. |
| Vollständiger Frontend-Gate | Maßgeblich sind die [regulären PR-Prüfungen für den jeweiligen Head](https://github.com/burckhju/trading-workspace/pull/395/checks), einschließlich der aus `main` übernommenen Kursversorgungsoberfläche. Ein früherer Vollnachweis auf der ursprünglichen Basis wird nicht dem neuen Stand zugeschrieben. |
| Synthetischer Browserablauf | 2 Playwright-Fälle bestanden, Desktop 1280 und Mobil 390 Pixel; ISIN → Vorschau → aktualisierter Stand → Bestätigung → Produkt-ID → USD-Kauf bei EUR-Notierung einschließlich späterem Statuswechsel. API-Antworten sind synthetisch; dies ersetzt keine Persistenzprüfung. |
| Vollständiger Backend-Gate | Maßgeblich sind die [regulären PR-Prüfungen für den jeweiligen Head](https://github.com/burckhju/trading-workspace/pull/395/checks) mit PostgreSQL 17. Ruff, Black und mypy bestanden auch lokal. Der lokale Komplettversuch wurde wegen der ungeeigneten temporären Ablage in dieser Sandbox abgebrochen; er zählt ausdrücklich nicht als vollständige Backend-Abnahme. Tests und Schutzregeln wurden dafür nicht verändert. |

Nachweise liegen in
[Product-Tests](../../tests/unit/backend/features/product/test_onboarding.py),
[API-Tests](../../tests/unit/backend/features/product/test_onboarding_api.py),
[Quellen-Tests](../../tests/unit/backend/features/product/test_onboarding_sources.py),
[Import-Tests](../../tests/unit/backend/features/learning/test_product_onboarding.py),
[PostgreSQL-Workflow](../../tests/integration/backend/test_warrant_onboarding_workflow.py)
und [Browserablauf](../../tests/e2e/warrant-onboarding.spec.ts).

Die Prüfung verwendet synthetische Produkt-, Dokument-, Import- und
Ausführungsdaten. Es wurden keine privaten Depotdaten oder Zugangsdaten
aufgenommen, keine neuen kostenpflichtigen Quellen ergänzt und keine
abgeschalteten Anbieter aktiviert. Das vollständige Erkennen beliebiger
Emittenten/PDF-Formate und die automatische Neuanlage bisher unbekannter
Referenzobjekte sind nicht zugesagt. Fehlende oder nicht qualifizierte
Quellen bleiben als konkrete Lücke sichtbar.
