# Instrumentbezug der Stop- und Zielprüfung

## Welcher Wert gilt?

Für jede offene Position werden Stop und Ziel getrennt bestimmt. Der Schlüssel besteht aus Position und Regel (`CURRENT_STOP` oder `CURRENT_TARGET`). Der letzte wirksame FT-010-Eintrag der jeweiligen Seite liefert den Wert **und seinen eigenen Bezug**. Fehlt bei diesem Eintrag die Bindung, bleibt diese Seite mit `RULE_PRICE_BASIS_UNCONFIRMED` offen. Eine ältere oder für die andere Seite gespeicherte Bindung ergänzt sie nicht. Die Schwellen bleiben unverändert.

Ohne wirksame Änderung der betreffenden Seite ist die festgehaltene FT-007-Planversion maßgeblich. Deren ausdrückliche Bindung setzt eine belegte Gültigkeit beim wirksamen Eröffnungskauf voraus. Bei einer Korrektur zählt die berichtigte Ausführungszeit. Ein bloßes Datum genügt nur dann, wenn der gesamte mögliche Tag in der belegten Zeitzone eindeutig im Freigabefenster liegt. Bei ungeklärtem Zeitbezug nennt die Prüfung den Grund mit dem Präfix `PLAN_PURCHASE_`. Ein eigenständig belegter Managementwert bleibt prüfbar.

Der letzte reguläre Lauf führt pro Regel die wirksame Schwelle, Basis, Instrument-ID und Währung, Status und Begründung. Soweit vorhanden kommen die ursprüngliche Planversion, deren Bindung mit Präfix `plan_`, die zeitliche Einordnung des Kaufs sowie die ID des wirksamen Managementereignisses hinzu. In der Oberfläche stehen diese Angaben unter **Herkunft und Prüfgrund**. Sie unterscheiden fehlende Erfassung von abweichenden späteren Angaben. Aus einem fehlenden Beleg lässt sich keine frühere Nutzerentscheidung rekonstruieren.

## Welcher Kurs darf die Regel prüfen?

- **Optionsschein**. Der eigene positive BID muss zum Produkt, Trade, zur Position, zum Listing und zur Währung passen. Originalzeit, Kursalter, Quellenentscheidung und Handelsstatus müssen die Prüfung erlauben. Die Geldseitenzeit hat Vorrang. Ein gültiger Abruf allein verjüngt den Kurs nicht. ASK, Umsatz, Schlusskurs, Sparcero-Referenz und beibehaltene Kurse nach einem Fehler reichen nicht. Ein gekaufter PUT und ein gekaufter CALL verwenden beim **eigenen Preis** dieselben Vergleiche. Stop bei kleiner oder gleich, Ziel bei größer oder gleich.
- **Basiswert**. Das bestehende Tagesmodell für einen eindeutig belegten CALL verwendet das Tief für den Stop und das Hoch für das Ziel. Es braucht ein aktives primäres Listing, passendes Mapping, dieselbe Währung und gültige abgeschlossene Tagesdaten innerhalb der Altersgrenze. Ein PUT, unbekannte Richtung oder widersprüchliche Richtungen sind für diesen Tagesvergleich gesperrt. Der bestehende Fachvertrag gibt dafür keinen umgekehrten Vergleich frei. Bei zwei Treffern am selben Handelstag bleibt die Reihenfolge offen (`STOP_AND_TARGET_ORDER_UNKNOWN`).
- **Pausen**. Die gewöhnliche Prüfung eines Produktgeldkurses verlangt `OPEN`. Ein geschlossener Markt oder die nachgewiesene gettex-Pause ergibt bei sonst passenden Belegen `DEFERRED`. Ein unbekannter Status außerhalb dieser Pause, eine Unterbrechung oder ein Widerspruch verhindert die Prüfung. Keine dieser Situationen ist eine Entwarnung. Den gesonderten strengeren Verlustpfad qualifiziert diese Prüfung ebenfalls nicht.
- **Diagnose**. Ein abrufbarer Kurs, eine erfolgreiche Hintergrundaufgabe und eine tatsächlich geprüfte Regel sind getrennte Befunde. Die Quellenmatrix zählt einen BID ohne bestätigtes `OPEN` nicht als geeignet. Ob die Regel mit diesem Kurs tatsächlich geprüft wurde, zeigt allein der nach Position und Trade abgeglichene letzte Zyklus. Es entsteht keine Order.

## Tabellarische Regression

Synthetische Daten aus `test_rule_origin_and_direction.py`, `test_rule_price_binding.py` und `test_read_warrant_quote_supply.py`. Alle Schwellen und Preise sind Testwerte. Die zweite Seite ist in den Mischfällen ein unabhängig gebundenes Produktziel von 2,50 EUR mit BID 0,24 EUR.

| Richtung | Bezug und Regel | Schwelle | Kurs und Status | Erwartet | Im Test beobachtet |
|---|---|---:|---|---|---|
| CALL | Basiswert, Stop | 1,10 | Tagestief 23 900, abgeschlossen | geprüft, kein Treffer | beide Seiten geprüft |
| PUT | Basiswert, Stop | 1,10 | kein zulässiger Vergleich | nur Stop gesperrt | BLOCKED, Ziel AVAILABLE |
| fehlt oder widersprüchlich | Basiswert, Stop | 1,10 | kein zulässiger Vergleich | nur Stop gesperrt | BLOCKED, Ziel AVAILABLE |
| PUT oder unbekannt | Produkt, Stop | 1,10 | BID 0,24, OPEN | Stop erreicht | eine Stopmeldung |
| unabhängig | Produkt, Ziel | 2,50 | BID 0,24, OPEN | unter Ziel | geprüft, keine Zielmeldung |
| CALL | Bindung fehlt, falsche ID oder Währung beim Stop | 1,10 | Produktziel separat versorgt | Stop gesperrt, Ziel prüfbar | BLOCKED, Ziel AVAILABLE |
| unabhängig | Produkt, Ziel | 2,50 | BID 0,24, CLOSED | zurückgestellt | DEFERRED |
| unabhängig | Produkt, Ziel | 2,50 | BID 0,24, UNKNOWN, fehlend, HALTED oder SUSPENDED | kein Vergleich | BLOCKED |
| unabhängig | Produkt, beide | je 2,50 | gettex, letzter Sitzungs-BID, Sonntag | keine Auswertung oder Erholung | zweimal DEFERRED, keine Zustandsänderung |
| steigender Basiswert | Tagesvergleich, beide | 23 900 / 24 200 | Tief 23 900, Hoch 24 200 | zwei Treffer, Reihenfolge offen | zwei Meldungen, bei Wiederholung zwei dedupliziert |

## Bestehenden Lauf passiv prüfen

Im installierten Arbeitsverzeichnis liest `python3 scripts/read-warrant-quote-supply.py --matrix` die lokale API. Die Ausgabe enthält private Bestandsdaten und bleibt lokal. In `monitoring_runtime.last_rule_checks` sind nur Prüfungen des letzten abgeschlossenen Laufs mit passender aktueller Zuordnung enthalten. Ein fehlender Lauf ist kein Nachweis erfolgreicher Prüfungen. Die folgenden älteren Betriebsanleitungen beschreiben gesonderte Eingriffe und gehören **nicht** zur passiven Prüfung.

## Alte Meldungen

Die additive Migration `20260914_0037` verändert keine Preise, Positionen oder Meldungsdaten. Beim ersten neuen Monitoring-Durchlauf werden noch offene Meldungen ohne gespeicherten Kursbezug auf `INVALIDATED` gesetzt, mit `invalidated_at` und `LEGACY_RULE_PRICE_BASIS_UNCONFIRMED`. Ihre ursprünglichen Werte, Gründe und Versandhistorien bleiben erhalten. Bereits versendete Benachrichtigungen können dadurch nicht zurückgerufen werden. Ausstehende Benachrichtigungen ungültiger Meldungen werden vom Versand ausgeschlossen. Diese Quarantäne ist idempotent und behauptet keine erfolgreiche Kursauflösung. Ein Schema-Downgrade verweigert die Rückkehr zu den alten Statuswerten, solange `INVALIDATED`-Historie vorhanden ist; diese wird nicht stillschweigend umgeschrieben.

## Lokales Deployment und Prüfung

```bash
git switch main
git pull --ff-only
bash scripts/start-linux.sh --frankfurt
```

Das Startskript baut Backend/Frontend und führt `alembic upgrade head` aus. Manuell entspricht dies (bestehende Umgebungsdateien beibehalten):

```bash
docker compose --env-file docker/.env -f docker/compose.yml -f docker/compose.frankfurt.yml build backend frontend
docker compose --env-file docker/.env -f docker/compose.yml -f docker/compose.frankfurt.yml up -d --wait database
docker compose --env-file docker/.env -f docker/compose.yml -f docker/compose.frankfurt.yml run --rm backend alembic upgrade head
docker compose --env-file docker/.env -f docker/compose.yml -f docker/compose.frankfurt.yml up -d --wait backend frontend
```

1. In **Trade verwalten → Aktueller Management-Zustand** für Stop und Ziel das Instrument sowie die Währung auswählen, Wert prüfen und speichern. Ein fehlender Bezug wird nicht vorbelegt. Bei Optionsscheinpreisen in EUR: **Optionsschein**, **EUR**. Kein gleichzeitiger Börsen- oder Basiswertwechsel nötig.
2. Einmalige Prüfung ohne Benachrichtigungsversand (der Befehl schreibt Regelzustände/Meldungen und quarantänisiert offene Alt-Meldungen):

```bash
docker compose --env-file docker/.env -f docker/compose.yml -f docker/compose.frankfurt.yml exec -T \
  -e TRADING_WORKSPACE_NOTIFICATION__TELEGRAM__ENABLED=false backend \
  python -m app.features.position_monitoring.cli \
  --backend-url http://127.0.0.1:8000 --include-rule-checks
```

3. Automatik nach Prüfung bei Bedarf wieder aktivieren: `TRADING_WORKSPACE_POSITION_MONITORING__ENABLED=true` in `docker/.env`, anschließend Backend mit denselben Compose-Dateien neu erstellen. Ein beim Start bereits aktivierter Hintergrundlauf kann unabhängig vom obigen Einmalbefehl die konfigurierten Benachrichtigungen versenden.
4. Status und tatsächlichen Kursbezug im letzten Hintergrunddurchlauf kontrollieren:

```bash
curl -fsS http://localhost:8000/api/v1/position-monitoring/runtime/status \
  | jq '{price_basis, last_result, last_rule_checks}'

curl -fsS http://localhost:8000/api/v1/position-monitoring/runtime/status \
  | jq '[.last_rule_checks[] | select(.trade_id == "dd8338bd-a092-42c0-94c0-c068a9094f77")]'
```

`blocked_rules` muss als offene Aufgabe bewertet werden, auch wenn andere Regeln bereits ausgewertet wurden. `positions_checked` zählt Positionen mit mindestens einer erfolgreichen Regelprüfung, nicht zwingend mit allen Regeln. Fehlender Basiswertkurs bleibt im getrennten Datenzustand sichtbar. Für UNH mit bestätigtem Optionsschein-Ziel 2,50 und beobachtetem Produktkurs 0,24 muss das Ziel unausgelöst bleiben; ein Basiswertkurs von 337 ist für diese Regel ausgeschlossen. Die konkreten Live-Werte müssen lokal zum jeweiligen Prüfzeitpunkt kontrolliert werden.

## Sammelbestätigung vorhandener Optionsschein-Regeln

Wenn fachlich bestätigt ist, dass **alle vorhandenen Stop- und Zielwerte der ausgewählten offenen Positionen Optionsscheinpreise in der angegebenen Währung sind**, kann die Zuordnung gesammelt erfolgen. Die folgende Anleitung gilt für die bestätigten 52 Positionen mit EUR-Schwellen. Diese Anzahl und Währung sind Aufrufparameter; der Code enthält keine Benutzer- oder Produkt-IDs.

Zuerst aktualisieren und bauen:

```bash
git switch main
git pull --ff-only
bash scripts/start-linux.sh --frankfurt
```

Vorschau erzeugen. Sie enthält die konkreten Trades, Positionen, Optionsschein-IDs, ISINs, unveränderten Schwellen und bereits passende Zuordnungen. Es wird noch nichts gespeichert und kein Provider abgefragt:

```bash
mkdir -p docker/rule-confirmations
docker compose --env-file docker/.env \
  -f docker/compose.yml -f docker/compose.frankfurt.yml exec -T backend \
  python -m app.tools.confirm_warrant_rules preview \
  --workspace-id 00000000-0000-4000-8000-000000000001 \
  --currency EUR --expect-positions 52 \
  > docker/rule-confirmations/warrant-eur.json

jq '{workspace_id, basis, currency, positions_count,
     rules_count: (.rules | length),
     pending_rules: ([.rules[] | select(.already_confirmed == false)] | length)}' \
  docker/rule-confirmations/warrant-eur.json
```

Bei 52 bisher unbestätigten Positionen werden `positions_count: 52`, `rules_count: 104` und `pending_rules: 104` erwartet. Mit folgendem Befehl genau diese Vorschau anwenden; die lokale Actor-ID entspricht dem vorhandenen lokalen UI-Benutzer:

```bash
docker compose --env-file docker/.env \
  -f docker/compose.yml -f docker/compose.frankfurt.yml exec -T backend \
  python -m app.tools.confirm_warrant_rules apply \
  --workspace-id 00000000-0000-4000-8000-000000000001 \
  --currency EUR --expect-positions 52 \
  --actor-id 00000000-0000-4000-8000-000000000002 \
  < docker/rule-confirmations/warrant-eur.json
```

Erwartet: `status: APPLIED`, `events_created: 104` (abzüglich bereits passend bestätigter Regeln). Eine Wiederholung derselben Vorschau erzeugt keine weiteren Einträge: `ALREADY_CONFIRMED`, `events_created: 0`.

Die Anwendung prüft die gesamte Vorschau gegen den aktuellen Bestand. Geänderte Positionen, Instrumente, Schwellen, widersprechende Zuordnungen oder bereits geplante zukünftige Preisänderungen brechen den Vorgang ab. Eine neue Vorschau muss auf dem korrigierten Bestand erzeugt werden; die JSON-Datei nicht manuell zur Umgehung der Prüfung ändern. Geschlossene/stornierte Positionen und andere Workspaces sind ausgeschlossen. Bei fehlendem Stop oder Ziel wird keine Schwelle erfunden.

Alle Zuordnungen werden als neue FT-010-Management-Ereignisse in **einer Transaktion** geschrieben; bestehende Historie, TradePlan-Versionen, Mengen, Einstand und Kursquellen werden nicht umgeschrieben. Kurze Datenbanksperren verhindern parallele Änderungen während Prüfung und Anwendung. Andere Schreibvorgänge können kurz warten; kann die Sperre innerhalb von fünf Sekunden nicht erworben werden, wird abgebrochen. Die Vorschau ist lesend, die Anwendung ist ein einmaliger Wartungsvorgang.

Der Sammelbefehl erzeugt selbst weder Alerts noch Benachrichtigungen oder Orders. Der bereits aktive Hintergrundlauf prüft die bestätigten Regeln beim nächsten Durchlauf und kann entsprechend der bestehenden Konfiguration Benachrichtigungen erzeugen. Für eine sofortige Prüfung ohne Telegram kann der oben dokumentierte Einmalbefehl verwendet werden; dieser ersetzt nicht den Prozessstatus des Hintergrundlaufs.

Nach dem nächsten Hintergrunddurchlauf:

```bash
curl -fsS http://localhost:8000/api/v1/position-monitoring/runtime/status \
  | jq '{last_cycle_completed_at, last_result,
         unconfirmed: ([.last_rule_checks[]
           | select(.reason == "RULE_PRICE_BASIS_UNCONFIRMED")] | length),
         other_checks: [.last_rule_checks[]
           | select(.status == "BLOCKED" or .status == "MISSING"
                    or .status == "STALE" or .status == "ERROR")]}'
```

Die fehlenden Zuordnungen sollen auf null sinken. Das ist noch kein Beleg für vollständige Kursversorgung: anschließend verbleibende Identitäts-, Währungs-, Kurs- oder Mappingprobleme anhand der jeweiligen `last_rule_checks` prüfen. Das Bestätigen eines Optionsscheinpreises macht keinen fehlenden Kurs verfügbar und erteilt keine Orderfreigabe.

## Aussagekraft des Einmallaufs und Kursdiagnose

`docker compose exec … python -m app.features.position_monitoring.cli` startet einen **separaten Prozess**. Ohne `--backend-url` hat dieser Prozess einen eigenen, zunächst leeren Provider-Cache. Die im API-Backend durch den Refresh-Scheduler gespeicherten letzten Kurse sind dort nicht vorhanden. Frankfurt begrenzt gleichzeitig die zeitlich unmittelbar folgenden Abrufe. Dadurch können viele Regeln `MISSING` melden, obwohl der laufende Backend-Prozess die betreffenden Kurse bereits im Cache besitzt. Ein solcher Lauf belegt keine fehlende Börsenabdeckung. Er startet außerdem keinen dauerhaften Refresh-Scheduler.

Für die Kontrolle eines laufenden lokalen Depots deshalb `--backend-url http://127.0.0.1:8000` verwenden. Der CLI-Lauf liest die bestehende Produktbewertungs-API und teilt dadurch deren Provider-Cache, letzte erfolgreiche Beobachtungen und Abrufbegrenzung mit UI und Hintergrundlauf. Er senkt keine Abrufgrenze und erzeugt keinen neuen Produkt-Provider-Abrufhaushalt. Die Basiswert-Tagesdaten verwenden weiterhin den bestehenden EOD-Zugriff. Quelle, Kursart, Originalzeitstempel, Warnungen und Instrumentidentität werden vom API-Vertrag übernommen und durch dieselbe Regelprüfung validiert. Bei nicht erreichbarem Backend gibt es keinen stillen Rückfall auf einen separaten Produkt-Cache.

**Aktualisierung des Einmalwerkzeugs ohne Verlust des laufenden Kurs-Caches:** Ein Backend-Neustart leert auch dessen Prozess-Cache. Deshalb kann zunächst nur das neue Image gebaut und der neue CLI-Prozess als separater Compose-Container gestartet werden. `--no-deps` lässt das bestehende Backend laufen; dessen Adresse im Compose-Netz ist `http://backend:8000`:

```bash
git switch main
git pull --ff-only
docker compose --env-file docker/.env \
  -f docker/compose.yml -f docker/compose.frankfurt.yml build backend

mkdir -p docker/rule-confirmations
docker compose --env-file docker/.env \
  -f docker/compose.yml -f docker/compose.frankfurt.yml run --rm --no-deps -T \
  -e TRADING_WORKSPACE_NOTIFICATION__TELEGRAM__ENABLED=false backend \
  python -m app.features.position_monitoring.cli \
  --backend-url http://backend:8000 --include-rule-checks \
  > docker/rule-confirmations/monitoring-check.json
```

Das aktualisiert das CLI-Werkzeug für diesen Lauf, nicht den bereits laufenden API-Prozess. Änderungen an dessen Quellen-Fehlercodes werden beim nächsten regulären Backend-Deployment aktiv. Nach einem regulären Neustart muss der Refresh-Scheduler die Kurse erst wieder aufbauen; ein kurz danach noch unvollständiges Ergebnis ist kein Abdeckungsnachweis. Der Modus liest vorhandene Bewertungen und kann fehlende Kurse nicht selbst herstellen.

Die Ausgabe nennt `quote_context: RUNNING_BACKEND` bzw. `ISOLATED_PROCESS_CACHE`. Mit `--include-rule-checks` enthält sie zusätzlich:

- `rule_checks`: Instrument, Währung, Schwelle, Status, tatsächlicher Vergleichskurs und Provenienz je Regel.
- `product_valuations`: Produktbewertungsstatus und tatsächlich versuchte Kursquellen je Trade bei Nutzung des Backends. Begrenzte technische Fehlercodes wie `FRANKFURT_REQUEST_THROTTLED` oder `FRANKFURT_HTTP_404` bleiben in `source_attempts` erhalten; beliebige Exception-Texte oder HTTP-Antworten werden nicht ausgegeben.

Zum Speichern und Auswerten eines aktuellen Prüflaufs (schreibt Regelzustände/Alerts, Telegram für diesen Prozess deaktiviert):

```bash
mkdir -p docker/rule-confirmations
docker compose --env-file docker/.env \
  -f docker/compose.yml -f docker/compose.frankfurt.yml exec -T \
  -e TRADING_WORKSPACE_NOTIFICATION__TELEGRAM__ENABLED=false backend \
  python -m app.features.position_monitoring.cli \
  --backend-url http://127.0.0.1:8000 --include-rule-checks \
  > docker/rule-confirmations/monitoring-check.json

jq '{quote_context, positions_seen, positions_checked, rules_evaluated,
     blocked_rules, subject_errors, missing_market_data, market_data_errors,
     rules_by_status: ([.rule_checks[]] | group_by(.status)
       | map({status: .[0].status, count: length})),
     missing_products: [.product_valuations[]
       | select(.status == "MISSING" or .status == "UNAVAILABLE" or .status == "ERROR")]}' \
  docker/rule-confirmations/monitoring-check.json
```

Fehlende Marktdaten werden **pro Regel** gezählt: 92 fehlgeschlagene Preisprüfungen können bei je zwei Regeln 46 Positionen betreffen. `market_data_errors: 0` allein beweist keinen fehlerfreien Provider, weil eine Produktbewertung mehrere fehlgeschlagene Quellen zu `NO_USABLE_WARRANT_QUOTE` zusammenfassen kann. Die Quelle der Einschränkung steht in den Detaildaten. Der Einmallauf aktualisiert weiterhin nicht `runtime/status`; dort bleibt das letzte Ergebnis des separaten Hintergrund-Schedulers sichtbar. Ein bereits aktiver Hintergrundlauf kann unabhängig vom CLI-Aufruf konfigurierte Benachrichtigungen versenden.
