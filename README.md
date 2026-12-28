# Trading Workspace

Trading Workspace unterstützt einen benutzergesteuerten Tradingprozess: Referenzdaten und Marktanalysen, Tradevorbereitung und Produktauswahl, Erfassung tatsächlicher Ausführungen, Positionsmanagement sowie Nachbeobachtung und Lernen. Das System trifft und vollzieht keine autonomen Kauf-, Verkaufs-, Halte-, Produktwahl- oder Positionsgrößenentscheidungen. Tatsächliche Ausführungen sind vom Benutzer bestätigte Fakten, keine Brokerorders.

## Softwarestand und Planung

Der [XSTU-2027-Originalkalender](docs/releases/V1.5.87-XSTU-2027-DEADLINE-CALENDAR.md) erweitert den bestehenden kursunabhängigen Produkttermin-Teilumfang nach kontrolliertem lokalem Originalimport. Er ersetzt weder die Produkttermine noch die ausdrückliche Exitwahl oder den instrumentbezogenen Handelsschluss.

**Optionsschein bis zur ersten Kaufbuchung · v1.5.68 vorbereitet:** Die getrennten
Änderungen aus #391 und #396 werden gegen den veröffentlichten Stand geprüft.
Die manuelle Produktanlage findet vorhandene Basiswerte auch hinter der ersten
Suchseite; ein freigegebener, produktgebundener Tradeplan führt direkt zur
Erfassung der tatsächlichen Ausführung. ISIN-Vorschau, Produktidentität und
historische Buchungswährungen bleiben erhalten. Die neue Migration
`20261213_0066` folgt auf das veröffentlichte Onboarding-Schema `20261211_0065`.
[Lieferumfang, Prüfgrenzen und PC-Abnahme](docs/releases/V1.5.68-BOUND-PURCHASE-AND-UNDERLYING.md)

**Fachabnahme und Reviewzustellung für v1.5.67 vorbereitet:** Der vorhandene
Versorgungsbericht nennt jetzt konkrete Abrufaufträge, einzelne gesperrte
Regelprüfungen und den getrennten Produktterminstand. Eine gespeicherte
Zustellvorschau erfasst beide Reviewfamilien über alle Arbeitsbereiche. Der
verwaltete Aktivierungsweg prüft den bestehenden Telegramzugang, bindet die
Vorschau und schaltet nach ausdrücklicher Anwendung ausschließlich die
Reviewzustellung ein. Alte Einstandshinweise werden vor einer ausstehenden
Zustellung erneut fachlich geprüft.
[Lieferumfang, Aktivierung und Abnahme](docs/releases/V1.5.67-REVIEW-NOTIFICATIONS.md)

**PC-Lieferung v1.5.66 vorbereitet:** Einmalige genaue ISIN-Eingabe oder eine
bestehende Importzeile führt zur belegten deutschen Produktvorschau. Die
Bestätigung übernimmt Produkt, Belege und Importzuordnung gemeinsam; die
Produkt-ID geht an Tradeplan und tatsächlichen externen Kauf. Der Nutzer hat
Merge bei grünen Prüfungen und PC-Bereitstellung freigegeben. Der Versionsstand
benötigt eigene PR-/Main-Prüfungen und einen zurückgelesenen Tag. Erwarteter
Schemaabschluss ist `20261211_0065`; bestehende Produkte, Konfiguration und
manuelle Zuordnungen bleiben erhalten.
[Lieferumfang und PC-Abnahme](docs/releases/V1.5.66-WARRANT-ONBOARDING.md)

**PC-Lieferung v1.5.65 vorbereitet:** Gemeinsame zweckgebundene Kursbeschaffung für
manuelle und automatische Prüfungen, weitergereichte Issuer-Wartefristen,
erneute Berücksichtigung fälliger Depotquotes während Katalogdurchläufen und ein
rein lesender Nachweis von Kursversorgung und gespeicherter Depotprüfung.
Merge bei grünen Prüfungen und PC-Bereitstellung sind freigegeben; der neue
Versionsstand benötigt eigene PR-/Main-Prüfungen und einen zurückgelesenen Tag.
Quellenbindungen, Anbieterfreigaben und private Betriebsdaten bleiben erhalten.
[Lieferumfang und Abnahme](docs/releases/V1.5.65-TARGETED-WARRANT-QUOTES.md)

**PC-Lieferung v1.5.64 vorbereitet:** Der verwaltete Linux-Updateweg kann die gettex-Einrichtung einmal ausdrücklich einschalten und bei späteren Updates erhalten. Enthalten ist außerdem die bereits in Main integrierte Nachbereitung mit ursprünglichem Plan, Buchungen, Kursverlauf und gesamtem Bruttoergebnis. Der kombinierte Versionsstand benötigt eigene PR- und Main-Prüfungen sowie den anschließend veröffentlichten Tag, bevor die vollständig gepinnten PC-Befehle übergeben werden. [Lieferumfang und PC-Abnahme](docs/releases/V1.5.64-MANAGED-GETTEX-OPT-IN.md)

**Tradepläne für Optionsscheine in v1.5.63.** Jeder neue Plan speichert den gewählten Schein. Planübersicht und Kauferfassung zeigen seinen Namen und seine ISIN. [Altpläne und PC-Abnahme](docs/releases/V1.5.63-TRADEPLAN-OPTIONSSCHEIN.md)

**gettex-Einrichtung für Optionsscheine in v1.5.62.** Neue Optionsscheine können per ISIN eine geprüfte gettex-Kursroute erhalten. Die Produkt- und Positionsansichten zeigen die Kursversorgung und den Belegstand für den Einstandsvergleich. [Lieferumfang und PC-Abnahme](docs/releases/V1.5.62-GETTEX-WARRANT-SETUP.md)

**US-Sektor- und Aktienscanner v1.5.61:** Unter Marktanalyse führt der Sektor- und Aktienscanner von gemessenen ETF-Zuflüssen über die stichtagsgültigen S&P-500-Mitglieder bis zur begründeten Handelsidee. Bedienung, Quellenimport und historischer Vergleich stehen im [Scanner-Handbuch](docs/features/US_SECTOR_FLOW_SCANNER.md). Der Nutzer hat v1.5.60 auf dem PC am 06.12.2026 mit vier gesunden Diensten, Schema 0061 und erfolgreicher Bereitschaftsprüfung bestätigt. Die nachfolgenden Liefernotizen beschreiben ihre jeweiligen früheren Stände.

**Folgeschnitt v1.5.60 vorbereitet:** Die [Release-Notiz](docs/releases/V1.5.60-HISTORICAL-PERIOD-FIXTURES.md) beschreibt die Korrektur zweier bestehender Zeitzonen-Testdatensätze auf einen historisch mehrdeutigen Zeitpunkt. Der integrierte v1.5.59-Dateievidenzschnitt bestand seine eigene PR-Qualifikation; sein Main-Backendgate scheiterte jedoch an der durch aktuelle IANA-Daten aufgehobenen Havana-Mehrdeutigkeit für November 2026. Produktionscode, Assertions und Dateievidenz bleiben unverändert. Beide neuen Versionstags sind noch nicht veröffentlicht; eigener neuer PR-/Main-/Tagnachweis für v1.5.60 und die spätere PC-Übergabe stehen aus. Der tatsächlich belegte PC bleibt v1.5.58. Aktueller Aufgabenstatus ausschließlich im [Product Backlog](docs/planning/PRODUCT_BACKLOG.md#naechster-schnitt).

**PC-Lieferschnitt v1.5.59 vorbereitet (03.12.2026):** Die [Bereitstellungsnotiz](docs/releases/V1.5.59-GETTEX-FILE-PROVENANCE.md) beschreibt ergänzende Dateievidenz im vorhandenen gettex-Scan und Quotehistory-Read: genaue Datei-/Fensterbindung, gzip-Hash/Byteumfang und beobachteter Zielscan. Das schließt eine konkret belegte Diagnoselücke; eine behobene regelmäßige P01-Versorgung wird damit noch nicht behauptet. Preisregeln, Frische, Cache-/Throttlefristen und Scheduler bleiben erhalten; keine zusätzliche Abfrage oder Migration. Der zuletzt belegte PC bleibt auf v1.5.58 / 64b56b64…; der neue Stand braucht eigene Head-/Main-Prüfungen und einen zurückgelesenen Tag vor PC-Übergabe. Der [Product Backlog](docs/planning/PRODUCT_BACKLOG.md#naechster-schnitt) bleibt die einzige Aufgabenstatusquelle. Die folgenden älteren Liefer- und Betriebsbeschreibungen behalten ihren datierten Umfang.

**PC-Lieferschnitt v1.5.58 (30.11.2026):** Die [Bereitstellungsnotiz](docs/releases/V1.5.58-GETTEX-ARCHIVE-RECOVERY.md) beschreibt zwei eng reproduzierte Korrekturen im vorhandenen gettex-Fehlerpfad: leere HTTP-200-Antworten werden nicht als erfolgreicher leerer Dateifund gecacht; defekte DEFLATE-Daten durchlaufen den bestehenden typisierten Fehler- und Backoffpfad. Die Preiseingänge und Frischegrenzen bleiben erhalten. Der tatsächliche private P01-Read belegt inzwischen drei gespeicherte auswertbare V2-Bewertungen sowie spätere Datenlücken auf PC-v1.5.57; die Korrekturen werden nicht als bewiesene Ursachenbehebung dieser Unterbrechung ausgegeben. Eigene PR-/Main-Prüfungen und der zurückgelesene neue Tag sind vor PC-Übergabe erforderlich. Aktueller Aufgabenstatus und offene Versorgungsabnahme stehen ausschließlich im [Product Backlog](docs/planning/PRODUCT_BACKLOG.md#naechster-schnitt).

**PC-Lieferschnitt v1.5.57 (29.11.2026):** Die [Bereitstellungsnotiz](docs/releases/V1.5.57-UX3-PC-DELIVERY.md) bündelt die getrennt geprüften UI-Änderungen aus [#380](https://github.com/burckhju/trading-workspace/pull/380) und [#381](https://github.com/burckhju/trading-workspace/pull/381) auf Main `8522bbec…`: Abschlussstatistiken erklären einen gemeinsamen belegten Ausfallgrund einmal; das Risikopanel unterscheidet fehlgeschlagene Lesevorgänge und beendet bei einem Ladefehler die Ladeanzeige. Der gemeinsame Versionsstand benötigt eigene PR-Prüfungen und anschließend die drei erfolgreichen Main-Pushläufe, bevor der vorhandene Publisher den Tag veröffentlicht. Der bestehende Linux-Launcher erhält erst danach Tag und vollständig zurückgelesenen Commit. Updateweg und Schema `20261124_0061` bleiben unverändert. Die folgenden älteren Liefernotizen behalten ihren datierten Geltungsbereich; der [Product Backlog](docs/planning/PRODUCT_BACKLOG.md) bleibt die einzige Aufgabenstatusquelle.

**PC-Lieferschnitt v1.5.56 (29.11.2026):** Die [Bereitstellungsnotiz](docs/releases/V1.5.56-CONSOLIDATED-MAIN-PC-DELIVERY.md) beschreibt die Lieferung des Main-Stands `28108423…` mit verständlicheren Meldungsgründen aus #374/#376, privater Offline-Forschungsvorbereitung aus #375 und dem begrenzten Kaufwährungs-Wartungshelfer aus #377. Der Versionsschnitt synchronisiert die Paketversionen; Anwendungscode, Updateweg und Schema `20261124_0061` bleiben gegenüber diesem Main unverändert. Nach eigenen erfolgreichen PR- und Main-Prüfungen veröffentlicht der vorhandene Workflow den neuen Tag. Erst dessen zurückgelesener vollständiger Commit wird über den bestehenden Linux-Launcher übergeben. Die Bereitstellung führt keine PC-Installation, Bestandskorrektur, Forschungsbeschaffung oder P01-Importe aus. Der [Product Backlog](docs/planning/PRODUCT_BACKLOG.md) bleibt die einzige Aufgabenstatusquelle; die folgenden älteren Liefer- und Betriebsnachweise behalten ihren jeweiligen datierten Geltungsbereich.

**PC-Lieferung v1.5.55 vorbereitet:** Die [Bereitstellungsnotiz](docs/releases/V1.5.55-P01-GETTEX-PC-DELIVERY.md) beschreibt die Lieferung des vorhandenen P01-gettex-Anschlusses aus [PR #370](https://github.com/burckhju/trading-workspace/pull/370), einschließlich des qualifizierten Regelkatalogs und der Migration `20261124_0061`. Der neue Versionsschnitt benötigt seine eigenen regulären PR- und Main-Prüfungen; die erfolgreichen Tests des bisherigen Heads `30529339…` bleiben diesem Stand zugeordnet. Erst der anschließend veröffentlichte Tag mit seinem vollständigen Commit ist über den bestehenden Linux-Launcher installierbar. Diese Vorbereitung belegt weder eine Veröffentlichung noch eine PC-Installation, einen produktiven Originalimport oder eine gespeicherte P01-V2-Bewertung. Maßgeblicher Auftrag und tatsächlicher Aufgabenstatus bleiben im [Product Backlog](docs/planning/PRODUCT_BACKLOG.md#naechster-schnitt).

**Zuletzt belegte PC-Lieferung v1.5.54:** Die [Bereitstellungsnotiz](docs/releases/V1.5.54-UI-FACHSTRUKTUR-PC-DELIVERY.md) beschreibt die integrierte Fachstruktur A: Aktuelles, Depot, Marktanalyse, Lessons Learned und Basisdaten, mit konsolidierten Depotdetails und erhaltener Rückkehrnavigation. Dieser Stand bleibt die Basis des zuletzt belegten PC-Betriebs. Veröffentlichung, PC-Installation und reale Datenabdeckung sind getrennte Nachweise.

**Nachweisfortschreibung vom 20.11.2026:** Geprüft ist Main `c7db441de36297a98d47cdf28c64b4e5d9994692`, zugleich veröffentlichter Tag `v1.5.52`. Die [aktuelle Einstiegssicht](docs/planning/PRODUCT_BACKLOG.md#aktueller-stand) trennt implementierte Teilumfänge, Fachabnahme, Auslieferung und datierten PC-Betrieb. Der [eine nächste Arbeitsauftrag](docs/planning/PRODUCT_BACKLOG.md#naechster-schnitt) betrifft die reale V2-Datenbereitschaft nach dem inzwischen integrierten und veröffentlichten [Produktdatums-Fix #368](https://github.com/burckhju/trading-workspace/pull/368).

Die versionierte Software ist in [VERSION](VERSION) festgehalten. Die [Produkttermin-Auswertung v1.5.52](docs/releases/V1.5.52-PRODUCT-DATE-SEMANTICS.md) trennt belegtes Produktende und Zahlungstermin, korrigiert daraus entstandene falsche Widersprüche und wertet vorhandene Originalbelege automatisch neu aus. Ein kontrollierter privater Originalimport ergänzt den gesperrten Stuttgarter Kalenderabruf. Die [Build-Reparatur aus v1.5.51](docs/releases/V1.5.51-RELIABLE-BACKEND-BUILD.md) und der fachliche [V2-Umfang aus v1.5.50](docs/releases/V1.5.50-INDICATIVE-V2-AND-PRODUCT-DEADLINES.md) bleiben die Grundlage. Vorhandene Positionen und wirtschaftliche Belege werden weiterverwendet; echte Datenwidersprüche bleiben sichtbar. Die reale B58-Originalstatusversorgung ist weiterhin unbelegt. Ein Softwaretag bestätigt weder die Installation auf dem Nutzer-PC noch vollständige Hebeltrader-Überwachung.

Der [enge P02-Readback vom 24.11.2026](docs/reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md) belegt **v1.5.54 auf `9a5e59d…`**, Schema `20261118_0060` und vier gesunde laufende Dienste. Für dieselbe gebundene JPMorgan-Route ist um **18:21:41 Uhr MEZ** eine auswertbare V2-Bewertung gespeichert: `BELOW_ENTRY`, mit vorhandenem Bid und 10,456 Sekunden Empfangsalter. Die frühere Unterbrechung ist als `JPMORGAN_SNAPSHOT_TIMEOUT` konkretisiert; der damalige Quote war schon vor dessen Erfassung bidlos. Die aktuelle Originalstatuslücke ist keine neue V2-Preisunterbrechung. Original-Bidzeit und qualifizierter Instrumentstatus fehlen weiterhin für B58. Der [Gesamtreadback vom 22.11.2026](docs/reviews/DEPOT_DATA_READBACK_2026-11-22.md) bleibt die letzte vollständige Vierer-Inventur und Zyklusdiagnose; der neue Einzelread liefert keine heutige Gesamtquote. Der [einzige nächste Auftrag](docs/planning/PRODUCT_BACKLOG.md#naechster-schnitt) richtet sich auf die Versorgung einer weiteren tatsächlich offenen Position.

**Aktueller Arbeitsstatus und Abnahmematrix:** [Product Backlog](docs/planning/PRODUCT_BACKLOG.md). Es ist die einzige maßgebliche Aufgabenstatusquelle. Hier steht bewusst keine zweite vollständige Feature-Statusliste.

Der [Datenversorgungsnachweis vom 20.11.2026](docs/reviews/DEPOT_DATA_SUPPLY_2026-11-20.md)
verbindet die benötigten Regelinputs mit tatsächlichen Datenwegen,
konkreten Fehlerursachen und Beschaffungsoptionen. Die
[vollständige passive Depotdiagnose](docs/technical/ISSUER_MONITORING_OPERATIONS.md#lesende-depot-datenversorgungsdiagnose)
liest vorhandene Positionen und gespeicherte Prüfgründe, ohne einen
Kursabruf oder Regellauf auszulösen. Der [einzelne Diagnosecollector](scripts/collect-depot-data-supply.py)
kann außerhalb des installierten Checkouts laufen und liefert ein privates
Archiv einschließlich tatsächlicher Installations- und DB-Schemabelege.
Der vollständige Readback, die [enge P02-Ergänzung](docs/reviews/P02_SOURCE_GAP_READBACK_2026-11-24.md)
und der [Quellenkandidatenread vom 24.11., 20:33 Uhr MEZ](docs/reviews/DEPOT_SOURCE_COVERAGE_READBACK_2026-11-24.md)
liegen vor. P01/P03/P04 sind weiterhin offen, ohne ausgewählte Quotequelle
und ohne Mappingrouten. KIDs wurden erfolgreich beschafft; Preiseinheiten
fehlen, bei P04 zusätzlich Basiswert-/Kalenderklärung. Eine separate vollständig
gelesene offizielle gettex-Datei enthält einen passenden EUR/MUND-Bid für P01;
dieser historische Quellennachweis ist noch kein aktueller PC-Verbraucherpreis.
Der [eine nächste Auftrag](docs/planning/PRODUCT_BACKLOG.md#naechster-schnitt)
konkretisiert deshalb P01: Listing/Mapping, belegte Einheit und frischer V2-Bid.
Die [freigegebene P01-Originalprüfung von 21:07 Uhr](docs/reviews/DEPOT_SOURCE_COVERAGE_READBACK_2026-11-24.md#p01-originaleinheit)
belegt inzwischen: Die Einheit fehlt im bytegleichen KID; kein Parserfix.
Der ergänzende aktuelle
[Listing-Einheitenbeleg](docs/reviews/P01_LISTING_UNIT_IMPLEMENTATION_2026-11-24.md)
ist mit Product-Import, passivem Reader, Migration0061 und V2-Anschluss in
PR #370 implementiert. Die [Originalprüfung vom 25.11.](docs/reviews/GETTEX_LISTING_UNIT_ORIGINALS_2026-11-25.md)
schließt die drei gelieferten Börsen-PDFs und die BSW-Klassifikation ein;
das feste Regelpaket ist mit echten Bytes qualifiziert und hinterlegt.
Installation, konkrete Listing-/Mappingauswahl und frischer P01-V2-Entscheid
sind weiterhin getrennt nachzuweisen.
Weitere unveränderte Gesamt-, P02- oder Kandidatenexporte sind dafür nicht
erforderlich. Der [Collector-Nachweis](docs/reviews/DEPOT_SOURCE_COVERAGE_COLLECTOR_2026-11-24.md)
erhält die technischen Prüfungen und ihre eigenen CI-Grenzen.

| Orientierung | Maßgebliche Quelle |
|---|---|
| Ursprüngliche Zusagen M0–M11 und Lieferziele A–D | [Roadmap](docs/foundation/ROADMAP.md) |
| Acht dauerhafte Funktionsbereiche, drei Querschnittsthemen, bestehende FT-IDs und Ownership | [Module and Feature Catalog](docs/planning/MODULE_AND_FEATURE_CATALOG.md) |
| Implementierung, Tests, Abnahme und Betrieb mit getrennten Nachweisen | [Traceability](docs/foundation/TRACEABILITY.md) |
| Fachliche Grundlagen und Architektur | [Project](docs/foundation/PROJECT.md), [Architecture](docs/foundation/ARCHITECTURE.md) |

Journal, Lessons, Positions-Brutto-PnL, tradeübergreifende Performance und Modellgovernance sind unterschiedliche Fähigkeiten. Fehlende Nachweise und offene ursprüngliche Anforderungen bleiben im Backlog sichtbar. Marktcharts oder eine vorhandene Kandidatenstrecke erklären keine benachbarten Funktionen für fertig.

Für die Hebeltrader-Positionsdetails beschreibt der [Integrationsvertrag](docs/features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#f207-2-target-history) die vorhandene Belegabdeckung und den begrenzten Zielhistorien-Read mit ausdrücklichem Prüflauf. Der [Vergleichsbeleg-Vertrag](docs/features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#f207-3-history-qualification) macht die erforderliche Kursqualifikation nachvollziehbar bedienbar. Der [Sitzungsevidenz-Vertrag](docs/features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#f207-3-session-evidence) ergänzt versionierte Originalkalenderimporte und zeigt je Position die seit dem tatsächlichen Kauf abgeschlossenen Basiswertsitzungen oder konkrete Beleglücken. Der anschließende [Original-Geldkurs-Read](docs/features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#f207-3-original-bid-evidence) zeigt separate BID-Zeit, Kursalter, historische Kaufwährung und dokumentierte Sitzungen zur tatsächlichen Kurszeit; der anschließende [Produktmaßstabsvertrag](docs/features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#f207-3-product-price-scale) verbindet dokumentierte unveränderte Produkteinheiten mit sämtlichen noch beitragenden Käufen. Der [Originalstatus-Vertrag](docs/features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#f207-3-market-status-evidence) erhält ausdrücklich gelieferte Statuszeitpunkte und erklärt deren Bezug zu Geldkurszeit und Lesestand. Fehlende Teilabdeckung, Anpassungsbedarf und ein nicht verifizierter offener Markt bleiben ausdrücklich sichtbar; ein gespeicherter OPEN-Punkt belegt keine Fortgeltung bis zum Lesen. Dokumentierte menschliche Quellenprüfung, technische Vollständigkeit und aktive Regelüberwachung bleiben getrennte Aussagen; B04/B05/B06/B58 werden damit noch nicht ausgewertet. Der Aufgabenstatus steht weiterhin ausschließlich im Backlog.

Die [preisunabhängige Statusversorgung](docs/features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#f207-3-independent-status-observations) ergänzt beim vorhandenen Market-Data-Owner ein dauerhaftes Journal auch für negative/preislose Meldungen. Der [tatsächliche Quellenbefund](docs/reviews/B58_SOURCE_QUALIFICATION_2026-11-17.md) trennt erreichbare Originaldaten von weiterhin fehlender B58-Eignung.

Der anschließende [B04/B57-Regel- und Betriebsvertrag](docs/features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#b04-b57-loss-monitoring-v1) ergänzt einen ausdrücklich begrenzten Verlustpfad: vorhandener Ausführungsowner, qualifizierte Eingänge, dauerhafte Verlustepisode, Hintergrundrunner und deduplizierter Hinweis im Arbeitsbereich. Dieser neue Commandpfad ändert die bisherigen passiven Evidenzreads nicht. Der zentrale Teilumfang ist standardmäßig ausgeschaltet; der Produktionskatalog geeigneter B58-Quellen ist leer. Synthetisch prüfbare Implementierung, reale Datenversorgung, Integration, Veröffentlichung und PC-Betrieb bleiben getrennt. Die vollständige Hebeltrader-Baseline wird dadurch nicht aktiviert.

Die gesonderte [indikative Positionsprüfung](docs/features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#indicative-entry-review-v1) nutzt vorhandene wirtschaftliche und Quellenbelege für einen ausdrücklich begrenzten alternativen Umfang. Dauerhafte Preis-, Prüf- und Datenproblemepisoden werden im bestehenden Runner ausgewertet; der Arbeitsbereich liest die gespeicherten Hinweise. Der [zentrale PC-Betriebsübergang](docs/technical/LINUX_LAUNCHER.md#einmaliger-übergang-auf-die-indikative-positionsprüfung) erhält die bestehende Installation und benötigt nach dem kontrollierten Update keine tägliche technische Bestätigung. Original-BID-Zeit, reine Empfangszeit und unbekannte Statusfortgeltung bleiben sichtbar getrennt.

## Entwicklung und Betrieb

Die [Entwicklungsanleitung](docs/technical/DEVELOPMENT_GUIDE.md) beschreibt die bestehenden Schichten, Versionen und Prüfeinstiege. Werkzeuge und Abhängigkeiten aus den aktuellen Manifesten/Lockdateien ermitteln; keine Gate-Absenkung. Tests mit Schreibzugriff nur in einer eindeutig identifizierten Wegwerfumgebung mit synthetischen Daten und abgefangenen externen Aufrufen ausführen.

Für vorhandene Installationen gelten die [Linux-Betriebsunterlagen](README_LINUX_DEPLOYMENT.md) und die jeweilige Release-Notiz. Bestehende Konfiguration, Compose-Kette, Consent-/Datenbestände und Sicherungen erhalten. Ein Monitoring-Einmallauf ist keine automatisch lesende Diagnose. Keine Modellaktivierung, echte Nachricht oder Providerzustimmung folgt aus einer Installation oder aus dieser Planung.
