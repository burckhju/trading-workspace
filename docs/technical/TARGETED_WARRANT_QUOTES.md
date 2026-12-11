# Gezielter Kursabruf für bestehende Optionsscheine

## Befund am Ausgangsstand

Geprüfter `main` am 11.12.2026:
`fb714d11f4c4d69426e5e16ef11079ef5b26337c`, Paketversion `1.5.64`.
Der veröffentlichte Tag `v1.5.64` verweist auf
`5fda1a7f0f9cda6f3339abeee0d1a8baf074e46c`. Der nachfolgende Main-Unterschied
aus #393 betrifft Dokumentation und einen Nachbereitungs-E2E-Test; der
produktive Kurscode ist gegenüber diesem Tag unverändert. Der installierte
Linux-Stand und die tatsächliche Kursversorgung wurden für diese Änderung
nicht auf dem Benutzer-PC gelesen.

Die vorherigen Änderungen haben verschiedene Aufgaben:

- [#388](https://github.com/burckhju/trading-workspace/pull/388) speichert bei der
  Produktanlage einen dauerhaften gettex-Prüfauftrag. Der bestehende Scan kann
  aus verifizierten ISIN-/Handelsplatz-/Währungsbelegen eine Route einrichten.
- [#390](https://github.com/burckhju/trading-workspace/pull/390) ergänzt das
  ausdrückliche gettex-Opt-in im verwalteten Linux-Updateweg und erhält diese
  Einstellung bei Folgeupdates. Bereits wartende Aufträge benötigen keine
  erneute Produkteingabe. Dieser Schnitt änderte weder Providerabruf noch
  Quellenwahl oder Preisregeln.

`MarketDataRefreshRuntime._warrant()` fragt bereits mehrere aktive, bestätigte
Mappingrouten ab und protokolliert deren Ergebnisse. Ein fehlender Kurs beweist
daher nicht, dass nur eine Quelle versucht wurde. Zu unterscheiden sind:

| Stufe | Vorhandener Nachweis | Grenze |
|---|---|---|
| Route | Produkt-Coverage mit `configured=true` und `ROUTE_IDENTITY_VERIFIED` | Die Route kann vorhanden sein, obwohl der Anbieter keinen brauchbaren Kurs liefert. |
| Abruf | Refreshjob mit `source_attempts`, Grund und nächstem Termin | `AVAILABLE` bedeutet nicht automatisch geeignet für eine bestimmte Regel. |
| Auswahl | Positions-Coverage mit Auswahlgrund, Quelle, Notierung und Mappingidentität | Ein Kurs einer anderen Kandidatenroute ersetzt keine feste Quellenbindung. |
| Zweckprüfung | Qualifikation des gespeicherten Kurses für den angefragten Zweck | Eine indikative Anzeige kann zulässig sein, während eine strengere Prüfung blockiert bleibt. |

Insbesondere ist `monitoring_usable` aus der bisherigen Positions-Coverage kein
strenger Bid-Nachweis: Die allgemeine Anzeige kennt auch alte Kurse,
Referenzpreise und Emittentenindikationen mit unbekannter Originalzeit.
`BID_WITHIN_AGE_BUDGET` bezeichnet das allgemeine Altersbudget der
Produkt-Coverage. Die konkrete Regel kann strengere Anforderungen haben.

## Gemeinsamer begrenzter Abruf

Der gezielte Backendpfad trennt passives Lesen und einen ausdrücklichen
Abrufauftrag. Manueller Auftrag und automatische Versorgung verwenden dieselbe
Eignungsprüfung und Koordination:

1. Einen ausreichend geeigneten gespeicherten Kurs verwenden.
2. Andernfalls die bevorzugte zulässige, bestätigte Route prüfen und danach
   weitere erlaubte Routen in der protokollierten Reihenfolge.
3. Beim ersten für den Zweck geeigneten Ergebnis oder beim festen Abruf-/Zeitbudget
   enden. Anbieterwartezeiten, Limits und bereits laufende Arbeit gelten weiter.
4. Bei fehlendem Fachbeleg den konkreten Grund melden. Ein weiterer Anbieterabruf
   bestätigt keinen Regelkursbezug und keine Preiseinheit.

Eine bereits fixierte Quelle, Notierung oder Handelsplatzbindung bleibt
maßgeblich. Der Abruf richtet keine neue Route ein, aktiviert keinen Anbieter
und ersetzt keine bestehende Freigabe. Kurszeit und Empfangszeit bleiben
getrennt; ein späterer Empfang verjüngt den Originalkurs nicht.

Im bestehenden Auswahlvertrag ist jede persistierte `SELECTED`-Entscheidung eine
solche feste Bindung, auch wenn sie ursprünglich automatisch zustande kam. Ihr
zulässiger Routenkreis bleibt auch bei Ausfall auf diese eine Route beschränkt.
Die Einstands- und Original-Bid-Prüfungen benötigen diese bestätigte
Positionsquelle; insbesondere die heutige gebundene V2-Prüfung weicht bei einem
Fehler nicht auf einen anderen Anbieter aus. Der gezielte Abruf kann die
gebundene Route erneut versorgen. Eine fehlende oder negative Regelbindung ist
eine Fachlücke und lässt sich durch Beschaffung nicht ersetzen.

Weitere bestätigte Wege werden nur geprüft, soweit der konkrete Zweck keine
solche Bindung vorgibt, derzeit insbesondere bei einer noch ungebundenen
indikativen Anzeige. Eine dokumentierte Provenienznotierung oder persönliche
Ausstiegsnotierung schränkt den erlaubten Routenkreis zusätzlich ein. Eine neue
Unterscheidung zwischen bloßer Quellenpräferenz und fester Quellenbindung wäre
ein separater fachlicher Vertrag. Die synthetischen Zweitrouten-Tests belegen
die allgemeine Abruflogik innerhalb des erlaubten Routenkreises; sie erweitern
ihn nicht und sind keine Abnahme der tatsächlichen Kursversorgung am Linux-PC.

### Gemeinsame laufende Anfragen und Wartezeiten

Die gezielte Kursphase hat derzeit ein Gesamtwartebudget von 20 Sekunden,
höchstens drei aktive Routenversuche und höchstens acht Sekunden Wartezeit je
aktivem Versuch. Die gespeicherten Beobachtungen werden zuerst innerhalb des
Gesamtbudgets geprüft. Das Budget erweitert keine fachliche Routenbindung und
keinen Anbietergrenzwert.

Manueller Auftrag, automatischer Monitoringlauf und vorhandener Hintergrundjob
teilen laufende Anfragen für denselben Workspace, Anbieter und dieselbe
vollständige bestätigte Routenidentität. Ein weiterer Aufrufer wartet auf die
bereits laufende Arbeit. Die bisherigen Abrufabstände für Frankfurt und
Vontobel gelten dabei auch für den gezielten Abruf; adaptereigene Limits,
Caches, Scans und Wiederholungsregeln bleiben maßgeblich. Eine gemeinsame
bereits gestartete Anfrage kann nach Ende des Wartebudgets eines einzelnen
Aufrufers weiterlaufen. Geht dagegen während des gemeinsamen Pacings der letzte
aktive Teilnehmer verloren, wird diese Wartearbeit beendet; sie startet nach
dem verbrauchten Aufruferbudget keinen neuen Transport. Andere aktive
Teilnehmer bleiben erhalten.
Ein Auftrag kann deshalb mit `RUNNING` enden; es entsteht dadurch keine zweite
Anfrage an dieselbe Route.

Fehlgeschlagene oder unbrauchbare Transportergebnisse erzeugen eine gemeinsame
Wartefrist mindestens bis zum konfigurierten Optionsschein-Abrufintervall.
Eine längere vom Anbieter gemeldete Wartezeit bleibt erhalten. Zusätzlich
beachtet der gezielte Abruf bekannte Wiederholungstermine fehlgeschlagener
Hintergrundjobs. `WARRANT_QUOTE_RETRY_PENDING` und `next_retry_at` erklären eine
noch aktive Wartezeit. Ein passiver GET startet dabei keinen Versuch; nach
Ablauf bleibt die Wartezeit nicht als dauerhaft aktiver Zustand stehen.

Diese Zusammenfassung laufender Arbeit ist prozesslokal und für die vorhandene
einzelne Backendinstanz vorgesehen. Ein expliziter Monitoringlauf über
`--backend-url` verwendet deshalb deren gemeinsamen POST-/GET-Pfad. Zwei
unabhängig gestartete Backendprozesse teilen dieses Register nicht. Der rein
lesende Linux-Helper ruft keinen Monitoringlauf auf.

### Anbieterwartefrist und fällige Depotpositionen

Der private Issuer-Renderer gibt seine verbleibende gemeinsame Anbieterfrist
als begrenzte ganze Sekunden weiter. `ISSUER_RENDERER_THROTTLED` benennt eine
lokale Pause; `cause_reason` erhält den ursprünglichen sicheren Fehlercode.
`ISSUER_RENDERER_BUSY` bezeichnet die belegte lokale Belegung und verwendet
den bestehenden Mindestabstand von 15 Sekunden. Während einer bekannten
Anbieterpause beginnt der Discovery-Client weder einen weiteren öffentlichen
HTTP-Produktabruf noch einen Rendereraufruf. Ein wartender Aufruf verlängert
die ursprüngliche Rendererfrist nicht.

Die Transportgrenze akzeptiert nur Restfristen von 1 bis 3.600 ganzen Sekunden
und bekannte Ursachencodes. Antworten älterer Renderer ohne Restfrist behalten
den konservativen bisherigen Fehlerpfad. Tatsächliche Zugangs-, Terms- und
Transportfehler bleiben Fehler; ihr reguläres Wiederholungsintervall wird nur
bei einer längeren erforderlichen Anbieterpause verlängert. Bloß wartende
Folgejobs werden `DEFERRED`, behalten den konkreten Grund und erhalten ihren
nächsten Termin anhand der verbleibenden Frist. Warten erhöht keine Fehlerzahl
und behauptet keine Erholung. Der unbeaufsichtigte Renderer akzeptiert keine
Bedingungen und schreibt keinen Zustimmungszustand.

Die beiden Quote-Lanes prüfen nach einer Katalogaufgabe ohne offene Position
einen endlichen Snapshot inzwischen fälliger gehaltener Produkte. Dabei gilt
die neueste Katalogzuordnung; vorhandene Jobfristen und die einzelne laufende
Aufgabe pro Lane bleiben maßgeblich. Anschließend wird die ursprüngliche
Katalogliste fortgesetzt. Dadurch kann ihr langer Rest eine erneut fällige
Depotposition nicht bis zum nächsten vollständigen Durchlauf zurückstellen.
Ein bereits laufender langsamer Anbieterjob oder ein langer Block ausschließlich
gehaltener Produkte wird nicht unterbrochen; dies ist keine allgemeine harte
Laufzeitgarantie.

### API und Zwecke

`GET /api/v1/position-monitoring/trades/{trade_id}/quote-acquisition` liest die
gespeicherte Zweckqualifikation. `POST` auf denselben Pfad fordert den begrenzten
Abruf an. Der optionale Queryparameter `purpose` wählt den Zweck; ohne Parameter
gilt die aktive Monitoring-Policy; ohne aktiven Einstandsvergleich gilt
`INDICATIVE_DISPLAY`.

| Zweck | Aussage |
|---|---|
| `INDICATIVE_DISPLAY` | Aktueller Geldkurs für die indikative Kursversorgung. Ältere Kurse oder Referenzwerte dürfen unabhängig von diesem Abrufurteil weiterhin ausdrücklich als solche angezeigt werden. |
| `INDICATIVE_RULE` | Bestehende indikative Regelprüfung mit bereits bestätigtem Regelkursbezug. Erlaubte Referenzpreise und Emittentenindikationen behalten ihre eigene Kursart; daraus entsteht kein Original-Bidbeleg. |
| `INDICATIVE_ENTRY_V1` | Bestehender indikativer V1-Einstandsvergleich. |
| `INDICATIVE_ENTRY_V2` | Bestehender indikativer V2-Einstandsvergleich; zulässige verzögerte Kurswege bleiben auf diese Policy begrenzt. |
| `ORIGINAL_BID` | Strenger Original-Geldkursbeleg mit eigener BID-Zeit nach bestehendem Quellenvertrag. Keine automatische B58-Qualifikation. |

Die Antwort benennt `status`, `reason`, `purpose`, Quelle, Notierung, Geldkurs,
qualifizierende Quell-/Original-Bidzeit (`observed_at`), Empfangszeit
(`retrieved_at`) und `time_basis`. `stored_bid_suitable` ist die Entscheidung des
Backends; der Helper berechnet diese Eignung nicht selbst. Bei GET stammt ein
brauchbarer Kurs aus dem Store (`from_store=true`). `attempts` trennt
`phase=STORED` und `phase=FETCH`, jeweils mit Quelle, Notierung, Gründen und
Zeitbasis. Ein vorhandener Wiederholungstermin steht in `next_retry_at`.
`INDICATIVE_RULE` führt zusätzlich `reference_price` und `reference_price_type`;
bei einem reinen Referenzpreis ist `stored_bid_suitable=false`, auch wenn dieser
Preis für genau diesen indikativen Zweck `USABLE` ist. Statuswerte:

| Status | Bedeutung |
|---|---|
| `USABLE` | Für den angegebenen Zweck brauchbarer gespeicherter Kurs. |
| `NO_CONFIRMED_ROUTE` | Keine bestätigte und zulässige Route vorhanden. |
| `RUNNING` | Passender Abruf läuft bereits. |
| `UNSUITABLE` | Gespeicherter oder gelieferter Kurs erfüllt den Zweck nicht, beispielsweise wegen Kursart oder Alter. |
| `PROVIDER_ERROR` | Der Anbieterabruf ist fehlgeschlagen; der konkrete sichere Fehlercode bleibt sichtbar. |
| `BLOCKED` | Ein fachlicher Beleg oder eine bindende Voraussetzung fehlt. |

Die gewöhnliche indikative Regelprüfung behält ihre bestehende Alters- und
Referenzpreissemantik. Bei Emittentenindikationen ohne Originalzeit gelten
weiterhin die vorhandene bestätigte Quellenbindung und die maximale
Empfangsaltergrenze von 300 Sekunden. Die Empfangszeit wird dabei nicht zur
Kurszeit erklärt. Die Eignung für `INDICATIVE_RULE` ersetzt keine Eignungsprüfung
für `INDICATIVE_DISPLAY`, die Einstands-Policies oder `ORIGINAL_BID`; deren
eigene Quellen- und Zeitvoraussetzungen bleiben unverändert. Kein Zweck erteilt
eine Ausführungsfreigabe.

Auch der nächste Verbraucher bleibt an die qualifizierte Beobachtung gebunden.
Der Remote-Monitoringpfad übergibt die qualifizierte Quelle und Notierung als
Paar `quote_source`/`quote_listing_id` an den passiven Produkt-GET. Diese
vorübergehende Einschränkung schreibt keine Quellenentscheidung und überschreibt
keine feste Bindung. Anschließend werden Trade, Position, Schein, Quelle,
Notierung, Währung, Preis und qualifizierende Zeit samt Empfang abgeglichen.
Bei Original-Bidbelegen wird dafür `quote_original_bid_at` verwendet, niemals
die gemeinsame Quotezeit. Eine Änderung zwischen POST und GET ergibt
`WARRANT_QUOTE_ACQUISITION_CHANGED` und bleibt nicht auswertbar. Eine fremde
Trade-/Positions-/Produktidentität wird als fehlerhafte Antwort verworfen.

Ein geeigneter Original-Bid allein bedeutet keine vollständig auswertbare
Hebeltrader-Regel. Weitere Produkt-, Kalender- und Statusbelege bleiben
verbindlich. Der Produktionskatalog qualifizierter B58-Quellen wird durch diese
Änderung nicht erweitert. Bei fehlender Qualifikation bleibt die betroffene
Regel nicht auswertbar.

Die indikativen Einstands- und B04/B57-Runner übernehmen einen vom gemeinsamen
Abruf gemeldeten Blocker ausdrücklich in ihre gespeicherten Prüfgründe. Auch
ein ansonsten geeigneter früherer Geldkurs darf dadurch eine inzwischen
unzulässige feste Notierung nicht ersetzen. Der konkrete Grund bleibt als
`quote_acquisition` im Prüfinput erhalten; ein fehlender Fachbeleg wird nicht
als Anbieterfehler bezeichnet. Positionsabschlüsse bleiben unabhängig davon
auswertbar, damit vorhandene Episoden regulär beendet werden können.

### Anzeige im Depot

Auch die Produktbewertung und die Health-/Depotdiagnose verwenden passive
gespeicherte Kursleser. Ein fehlender gespeicherter Basiswert-Tageskurs startet
über diese GETs keinen EODHD-Abruf. Die aktiven Hintergrund- und
Monitoringpfade bleiben dafür zuständig.

Der vorhandene Bereich zur Kursversorgung zeigt je Position einen kurzen
Statusblock für den aktiven Zweck. Seine Aktualisierung alle 15 Sekunden liest
nur den passiven GET. Quelle, qualifizierende Kurszeit und Empfangszeit bleiben
getrennt sichtbar. Der optionale Button **Kurs gezielt prüfen** verwendet den
ausdrücklichen POST mit dem angezeigten Zweck. Die automatische Versorgung
benötigt diesen Button nicht. Bei fehlender Route oder einem fehlenden Fachbeleg
erscheint der konkrete Grund; die Anzeige fordert keine erneute Produkteingabe.

Der bestehende allgemeine Monitoringstatus wird ebenfalls rein lesend erneuert,
15 Sekunden nach Abschluss des vorherigen Reads. Ein einzelner Statusread hat
ein Zeitbudget von zehn Sekunden. Es gibt keine überlappenden Reads; beim
Verlassen der Ansicht werden Request und Timer beendet. Bei einem Lesefehler
verschwinden frühere positive Laufangaben, bis wieder ein erfolgreicher Read
vorliegt. Dieser GET startet weder Kursabruf noch Monitoring oder Zustellung.

## Spätere Linux-Abnahme: ausschließlich lesen

Diese Befehle sind für die spätere freigegebene Installation des neuen Standes
bestimmt. Sie führen kein Update und keine Aktivierung durch. Als bestehender
Linux-Benutzer bei laufendem Backend:

```bash
trading-workspace status
python3 ~/Boerse/trading-workspace-app/scripts/read-warrant-quote-supply.py
```

Der erste Befehl belegt den tatsächlich installierten Stand. Der zweite liest
alle bestehenden offenen Positionen und schreibt ausschließlich eine kompakte
JSON-Ausgabe auf die Konsole. Er legt keine private Bestandsdatei an. Die Ausgabe
mit lokalen Produkt-/Positionskennungen bleibt privat.

Für eine ausdrücklich benannte Prüfung lässt sich der Zweck angeben:

```bash
python3 ~/Boerse/trading-workspace-app/scripts/read-warrant-quote-supply.py \
  --purpose INDICATIVE_ENTRY_V2
python3 ~/Boerse/trading-workspace-app/scripts/read-warrant-quote-supply.py \
  --purpose ORIGINAL_BID
```

Optional sind `--base-url http://localhost:8000`, `--workspace-id UUID` als
Prüfung des erwarteten Runtime-Workspace und `--position-id UUID` für genau eine
bestehende offene Position möglich. Es müssen keine Produktdaten erneut
eingegeben werden. IBM, AMD und Apple/APC sind ausschließlich lokale Abnahmefälle;
der Helper enthält keine Produktnamen, ISINs oder festgelegte Anzahl von Scheinen.

Pro Schein sind diese Felder maßgeblich:

| Feld | Nachweis |
|---|---|
| `confirmed_route_present`, `confirmed_routes` | Bestätigte, konfigurierte Route vorhanden: ja/nein; Quelle, MIC und Währung. |
| `selection.selection_status`, `selection.selection_reason`, `selection.policy_version` | Gespeicherter Auswahlgrund. |
| `selection.selected_provider`, `selection.warrant_listing_id`, `selection.mic` | Bestehende Bindung; Kandidatenrouten ändern sie nicht. |
| `purpose_assessment.stored_bid_suitable` | Für genau `purpose` geeigneter gespeicherter Geldkurs: `true`/`false`. Ein brauchbarer Referenzpreis für `INDICATIVE_RULE` zählt hier nicht als Bid. |
| `purpose_assessment.reason`, `attempts` | Auswahl-/Ablehnungsgrund und nachvollziehbare Abrufspur. |
| `purpose_assessment.selected_source`, `observed_at`, `retrieved_at`, `time_basis` | Verwendete Quelle, qualifizierende Quell-/Original-Bidzeit und separate Empfangszeit. |
| `purpose_assessment.reference_price`, `reference_price_type` | Bei `INDICATIVE_RULE` der getrennt ausgewiesene Referenzwert samt Kursart. |
| `purpose_assessment.next_retry_at` | Bekannter Wiederholungstermin; er belegt keinen geeigneten Kurs und löst keinen Abruf aus. |

Der gleiche Helper liest zusätzlich den eigenständigen Monitoringdienst und
die jüngste gespeicherte indikative Bewertung jeder bestehenden Position:

| Feld | Nachweis und Grenze |
|---|---|
| `monitoring_runtime.enabled`, `running`, `review_scope`, `hebeltrader_scope` | Tatsächliche getrennte Aktivierungen und fachliche Umfänge des Monitoringdienstes. Ein laufender Kursdienst belegt diese nicht. |
| `monitoring_runtime.last_cycle_started_at`, `last_cycle_completed_at`, `last_cycle_duration_seconds`, `next_run_at` | Prozesslokale Laufzeiten. Das Intervall beginnt nach Abschluss eines Zyklus. |
| `monitoring_runtime.last_result`, `last_error`, `last_error_at` | Zähler des letzten abgeschlossenen Zyklus neben einem gegebenenfalls jüngeren Fehler. `LAST_COMPLETED_CYCLE_NOT_CURRENT_POSITION_COVERAGE` schließt eine Einzelpositionsabnahme aus diesen Summen aus. |
| `indicative_review.activation_status`, `runner_enabled`, `scope` | Bestehende Aktivierung der separat gelesenen indikativen Prüfung; kein neuer Einschaltvorgang. |
| `indicative_review.latest_assessment` | Gespeichertes Ergebnis, Gründe und Regelversion; Quelle und Notierung sowie Original-BID-Zeit, Quellzeit, Empfang, Bewertung und Speicherung bleiben getrennt. |
| `indicative_review.active_episodes` | Gespeicherte offene Episoden einschließlich Datenlücken. Eine Kurslücke behauptet keine Erholung einer früheren Verlustepisode. |

`STORED_REVIEW_NOT_CURRENT_QUOTE_QUALIFICATION` kennzeichnet die gespeicherte
Bewertung. Sie ist unabhängig von der aktuell angefragten Zweckqualifikation:
Ein inzwischen brauchbarer Kurs ändert durch den GET keine frühere Bewertung.
Der Runtimeumfang `PROCESS_LOCAL_ALL_WORKSPACES` stammt aus dem vorhandenen
API-Vertrag; seine Summen werden keinem einzelnen Workspace oder Schein
zugeschrieben. Ein Neustart setzt prozesslokale Laufdaten zurück, nicht die
persistierten Bewertungen.

Für die spätere Betriebsabnahme mindestens zwei automatisch abgeschlossene
Monitoringzyklen während einer geeigneten Handelsphase beobachten. Pro Position
die aktuelle Zweckqualifikation mit der tatsächlich gespeicherten Prüfung und
deren Zeiten verbinden. Eine gültig gelesene deaktivierte Prüfung oder noch
fehlende Bewertung ist ein Diagnosebefund, keine erfolgreiche Überwachung.
Fehlende Fachbelege und feste Quellenbindungen bleiben maßgeblich. Der Helper
führt keine Einmalläufe und keinen Benachrichtigungsversand aus.

Auf einem älteren Backend ohne den neuen GET bleibt die Zweckqualifikation
`null` mit `PURPOSE_ENDPOINT_UNAVAILABLE`. Der Helper liest dann weiterhin die
vorhandenen Routen und Auswahlgründe, behauptet aber keine Regeleignung.
Fehlgeschlagene oder widersprüchliche Reads ergeben ebenfalls keinen positiven
Nachweis. Exitcode 0 bedeutet vollständig gelesene Diagnosen; er bedeutet nicht,
dass alle Kurse geeignet sind. Exitcode 2 kennzeichnet einen unvollständigen
oder ungültigen Read einschließlich Runtime- und Reviewnachweis. Ein nicht
vorhandener Review-Endpunkt beziehungsweise eine inzwischen fehlende Position
bleibt `UNKNOWN`; es wird kein aktiver Ersatzaufruf versucht.

Der Helper verwendet ausschließlich:

- `GET /market-data/refresh/status`
- `GET /market-data/positions/quote-coverage`
- `GET /market-data/warrants/quote-coverage`
- `GET /position-monitoring/trades/{trade_id}/quote-acquisition`
- `GET /position-monitoring/runtime/status`
- `GET /position-monitoring/trades/{trade_id}/indicative-entry?position_id={position_id}`

Er ruft weder Provider noch Refresh-/Monitoring-Commands auf, folgt keinen
HTTP-Weiterleitungen und benötigt keine Browseranmeldung. Die verschiedenen
GETs sind keine gemeinsame Datenbanktransaktion; ihre Prüfzeiten werden getrennt
ausgegeben. Die konkrete Zweckentscheidung stammt deshalb direkt aus dem neuen
Backend-GET und wird nicht aus einem früher gelesenen Kandidatenkurs berechnet.
Bei einer parallelen Änderung des Bestands meldet der Helper einen
Identitätswiderspruch; die passiven Reads können anschließend erneut erfolgen.

## Welche Lücke könnte eine zusätzliche unabhängige Quelle schließen?

Erst die obige Bestandsabnahme zeigt, ob überhaupt eine weitere Quelle gebraucht
wird. Ein veröffentlichtes Release oder ein erfolgreicher synthetischer Test
belegt keine Abdeckung der lokal gehaltenen Scheine.

| Tatsächlicher Befund | Möglicher Beitrag einer weiteren Quelle |
|---|---|
| Keine bestätigte Route für den Schein | Belegbare Abdeckung der exakten ISIN, Notierung, Währung und Preiseinheit. |
| Bestätigte Route, wiederholte Ausfälle | Ein unabhängiger zulässiger Abrufweg kann die Ausfallabhängigkeit verringern. |
| Nur alte oder verzögerte Geldkurse | Frischere originale BID-Beobachtungen mit nachgewiesener Zeitsemantik. |
| Fehlende Original-Bidzeit oder qualifizierter Instrumentstatus | Ein nachgewiesener Quellenvertrag mit diesen echten Feldern; gemeinsame Quotezeit oder Empfangszeit genügt nicht. |
| Fehlender bestätigter Regelkursbezug, Produkt-/Einheiten-/Kalenderbeleg | Eine zusätzliche Kursquelle schließt diese Fachlücke nicht. |
| Feste Quellen- oder Handelsplatzbindung | Die Bindung bleibt erhalten; ein weiterer Anbieter darf sie nicht umgehen. |

Neue Anbieter, Verträge und Freigaben sind ein separater, nach diesem Befund zu
entscheidender Schritt. Dieser Abrufschnitt enthält keine Änderung an Buchungen,
Orders, Stopps oder Zielen. Die freigegebene Softwarebereitstellung und ihre
Prüfbedingungen stehen in der [Versionsnotiz](../releases/V1.5.65-TARGETED-WARRANT-QUOTES.md).
Eine Veröffentlichung ist weiterhin kein PC-Installations- oder Versorgungsnachweis.
