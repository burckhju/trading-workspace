# Einfacher Linux-Start im festen Programmordner

Für die bereits installierte, verwaltete Vier-Dienste-Installation gibt es einen
eigenen täglichen Starter. Der Programmordner bleibt
`~/Boerse/trading-workspace-app`; der Installationszustand liegt unter
`~/Boerse/trading-workspace-state/current-state`.

## Einmalig einrichten

Die geprüfte Datei `scripts/trading-workspace.sh` außerhalb des installierten
Git-Checkouts speichern, beispielsweise unter `~/Downloads/trading-workspace.sh`.
So kann der Starter auch für eine vorhandene v1.5.2-Installation eingerichtet
werden, ohne den versiegelten Programmstand zu ändern:

```bash
bash ~/Downloads/trading-workspace.sh install
```

Bei einer späteren Veröffentlichung, die den Starter bereits enthält, ist auch
`bash scripts/trading-workspace.sh install` aus deren Programmordner möglich.
Es werden nur `~/.local/bin/trading-workspace` und der Menüeintrag
`~/.local/share/applications/trading-workspace.desktop` installiert. Wiederholen
aktualisiert diese beiden Dateien. Die Installation benötigt `python3`, Bash und
Coreutils; für den Betrieb kommen Git, Docker/Compose und `flock` hinzu.
Als bisheriger Linux-Benutzer ausführen, ohne `sudo`.

## Täglich verwenden

Im Linux-Anwendungsmenü **Trading Workspace** auswählen. Alternativ:

```bash
~/.local/bin/trading-workspace
```

Der Starter prüft die gespeicherte Installation, startet nur angehaltene Container,
wartet auf deren Gesundheit und prüft die Backend-Bereitschaft. Danach öffnet er
bei vorhandener grafischer Sitzung und `xdg-open` die Oberfläche unter
<http://localhost:8080>. Sonst zeigt er die Adresse an. Bereits gesunde Dienste
bleiben unverändert. Ohne laufenden Docker-Dienst erscheint ein Hinweis.

Falls `~/.local/bin` im `PATH` steht, reicht der kurze Name:

| Befehl | Wirkung |
|---|---|
| `trading-workspace` | Starten und Oberfläche öffnen |
| `trading-workspace status` | Alle vier Dienste und Bereitschaft prüfen |
| `trading-workspace stop` | Anwendung und Renderer, danach Datenbank geordnet anhalten |
| `trading-workspace logs` | Letzte 100 Backend-Logzeilen lokal anzeigen |
| `trading-workspace --help` | Befehle anzeigen |

Status und Stop stehen außerdem als Aktionen des Menüeintrags zur Verfügung,
soweit die Desktopumgebung diese unterstützt. Status und Fehler bleiben im
Terminalfenster sichtbar, bis Enter gedrückt wird. Der Menüeintrag setzt keinen
Autostart bei der Anmeldung auf. Lokale Logs können private Details enthalten.

## Updates bleiben ein eigener Schritt

Nach Prüfung eines veröffentlichten Releases:

```text
trading-workspace update vX.Y.Z GEPRUEFTER_VOLLSTAENDIGER_COMMIT_SHA
```

Kein automatischer Wechsel auf `main` oder einen ungeprüften neuesten Tag.
Der Tag muss genau zum angegebenen Commit und dessen `VERSION` passen. Der
Migrationshelfer und seine qualifizierte Validierung sind über Inhaltsprüfsummen
gebunden. Eine Änderung daran verlangt eine erneute Prüfung des Updatewegs.

Das Update verwendet denselben Programmordner und legt Sicherungen unter
`trading-workspace-state/runs/` ab. Es archiviert den vorherigen Quellstand und
übernimmt die vorhandene private Konfiguration. Der Migrationshelfer baut,
sichert Datenbank und Zustimmungszustand und führt das Deployment aus. Es werden
keine weiteren dauerhaften Programmordner pro Version angelegt.

Ein fehlgeschlagener Versuch behält seinen `pending`-Marker und seine Diagnose.
Dann nicht blind erneut starten und keine Marker löschen. Der vorherige Zustand
bleibt nachvollziehbar; es erfolgt kein automatischer Rollback. Nach erfolgreichem
Update Provider-Kurse und Monitoring gesondert prüfen.

Für einen nachgewiesenen Fehler **vor `prepared` und vor jedem Apply-Schritt**
gibt es einen gesonderten, qualifiziert auszuliefernden
[Supporthelfer zur kontrollierten Wiederholung](LINUX_UPDATE_RECOVERY.md).
Er prüft die unveränderte alte Installation, bewahrt den gescheiterten Vorgang
und verwendet anschließend erneut diesen unveränderten Starter. Andere
Fehlerphasen bleiben außerhalb dieses begrenzten Wiederaufnahmewegs.

## gettex-Einrichtung einmal ausdrücklich aktivieren

Dieser Weg ergänzt die bereits vorhandene ISIN-Einrichtung aus PR #388. Er ist
für eine verwaltete Installation mit laufendem Refresh und bereits für
Privatnutzung aktiviertem gettex-Provider bestimmt. Bereits wartende gültige
Einrichtungsaufträge bleiben erhalten und werden vom normalen Hintergrundlauf
aufgenommen; Produkte und ISINs werden dafür nicht erneut erfasst.

**Vorbereitete Auslieferung v1.5.64:** Der Nutzer hat Merge und PC-Bereitstellung
freigegeben. Der [Versionsschnitt](../releases/V1.5.64-MANAGED-GETTEX-OPT-IN.md)
enthält diesen Aktivierungsweg und benötigt eigene erfolgreiche PR- und
Main-Prüfungen. Der veröffentlichte Tag `v1.5.63` enthält ihn noch nicht. Erst
nach Veröffentlichung von `v1.5.64` durch den vorhandenen Publisher und
Rücklesen seines vollständigen Commits den dazu qualifizierten Launcher aus
diesem exakt geprüften Stand außerhalb des Programmordners speichern und mit
`bash /pfad/zum/geprueften/trading-workspace.sh install` installieren. Die
Release-Übergabe liefert Tag, vollständigen Commit und die passenden Befehle.
Vorbereitung und Veröffentlichung belegen keine Installation oder Aktivierung
auf dem PC. Die folgende Zeile beschreibt ausschließlich die Syntax:

```text
trading-workspace update TAG VOLLSTAENDIGER_GEPRUEFTER_COMMIT_SHA --enable-gettex
```

Das Flag ist die ausdrückliche Zustimmung zu genau
`TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_GETTEX=true`. Es ändert
den allgemeinen Schalter `AUTO_CONFIGURE` nicht; gettex wird auch bei dessen
Wert `false` eingerichtet. Provideraktivierung und Privatnutzungsbestätigung,
andere Automatik- und Benachrichtigungseinstellungen, Depotdaten, Volumes und
manuelle Zuordnungen behalten ihren bisherigen Zustand. Stopps, Ziele,
Ausstiegshandelsplätze und Buchungen sind nicht Teil dieses Schritts.

Der Launcher verwendet seine bestehende Vorbereitung, Sicherung und Anwendung.
Der neue Zustand bindet das Opt-in und die effektiv gerenderte Konfiguration;
der Konfigurationsvergleich erlaubt nur diese ausdrücklich angeforderte
Änderung. Helper-Prüfsummen und die übrigen Vergleiche bleiben verbindlich.
Deshalb gehören weder ein zusätzliches Compose-Overlay außerhalb des Launchers
noch eine nur beim Start gesetzte Shellvariable zu diesem Verfahren.

Ein normales `update TAG COMMIT` erhält einen fehlenden, ausgeschalteten oder
eingeschalteten gettex-Schalter unverändert. Nach dem Opt-in reicht für spätere
Releases wieder dieser normale Updatebefehl. Wiederholtes `--enable-gettex`
ändert keine weitere Einstellung und erzeugt keinen zweiten Produktauftrag;
bei identischem bereits installiertem Release und geladenem `true` entfällt
auch eine weitere Bereitstellung. Wird ein noch ausgeschalteter Schalter bei
gleicher Programmversion aktiviert, verwendet die Vorbereitung die exakt
geprüften vorhandenen Releaseimages, ohne deren Tags neu zu bauen. Sicherung,
Konfigurationsprüfung und reguläre Anwendung bleiben erhalten. Die drei
Anwendungscontainer werden dabei mit diesen Images neu erstellt, damit ihre
Compose-Herkunft auf den neuen Zustand zeigt; der Datenbankcontainer bleibt
erhalten. Abweichende Image-IDs oder Revisionslabels führen zum Abbruch. Der
versiegelte Datensatz `gettex-opt-in` zeichnet die Zustimmung zum jeweiligen
Vorgang auf. Bei einem normalen Folgeupdate steht er auf `false`, während die
wirksame Einstellung in
`preserve.json` weiterhin `true` bleibt.

Ein fehlgeschlagener Opt-in-Vorgang behält `pending` und seine Diagnose und
benötigt eine gezielte Prüfung. Der bisherige begrenzte Recoveryhelfer
verweigert dessen automatische Wiederholung: Er darf die ausdrückliche
Aktivierungsabsicht nicht durch ein Update ohne Flag verlieren. Auch eine
Aktivierung bei gleicher Programmversion und ein Wechsel des Helpervertrags
liegen außerhalb seines bisherigen Wiederaufnahmeumfangs. Keine Marker oder
versiegelten Dateien manuell ändern.

### Die drei vorhandenen Scheine vor und nach dem Opt-in lesen

Die folgenden beiden Befehle verwenden ausschließlich die vorhandenen lokalen
GET-Endpunkte. Sie lösen keinen Kursabruf und keinen Einrichtungsauftrag aus.
Der erste hält die Identität der drei bereits betroffenen Scheine lokal fest;
der zweite liest später genau diese drei erneut. Auch Produkte ohne Position
werden berücksichtigt. Der ungefilterte Depot-Coverage-Endpunkt allein würde
solche Produkte nicht liefern.

**Vor der Aktivierung**, bei laufendem Backend ausführen. Nur bei genau drei
Treffern mit dem bestätigten Befund wird eine neue private Nachweisdatei unter
`~/Boerse/gettex-setup-three.json` angelegt, außerhalb des Programmcheckouts.
Die ausgegebenen Namen müssen die drei bereits erfassten Scheine sein. Eine
abweichende Anzahl wird nicht durch Auswahl der ersten drei verdeckt; eine
vorhandene Nachweisdatei wird nicht überschrieben. Bei abweichendem Backend-Port
in beiden Blöcken nur `api` anpassen.

```bash
umask 077
python3 - <<'PY'
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from uuid import UUID

api = "http://localhost:8000/api/v1"

def get(path):
    with urlopen(api + path, timeout=30) as response:
        return json.load(response)

targets = []
for product in get("/warrants"):
    warrant_id = str(UUID(product["id"]))
    report = get("/market-data/warrants/quote-coverage?warrant_id=" + warrant_id)
    for item in report["items"]:
        if (item["coverage"] == "NO_USABLE_ROUTE"
                and "GETTEX_AUTOMATION_DISABLED" in item["discovery_reasons"]):
            if item["warrant_id"] != warrant_id:
                raise SystemExit("Abbruch: Produktidentitaet stimmt nicht ueberein.")
            targets.append({key: item[key] for key in ("warrant_id", "isin", "name")})
if len(targets) != 3 or len({item["warrant_id"] for item in targets}) != 3:
    raise SystemExit(f"Abbruch: {len(targets)} Treffer statt genau drei; Bestand lokal pruefen.")
path = Path.home() / "Boerse" / "gettex-setup-three.json"
snapshot = {"captured_at": datetime.now(timezone.utc).isoformat(), "targets": targets}
with path.open("x", encoding="utf-8") as output:
    json.dump(snapshot, output, ensure_ascii=False, indent=2)
    output.write("\n")
print(json.dumps(snapshot, ensure_ascii=False, indent=2))
print("Privater Nachweis:", path)
PY
```

Nach dem freigegebenen Update mit Opt-in und anschließend
`trading-workspace status` diesen zweiten Befehl ausführen. Er lässt sich während
der normalen Wartezeit wiederholen; die Nachweisdatei und Produktdaten bleiben
unverändert. Die Ausgabe enthält private Produktidentitäten und bleibt lokal.

```bash
python3 - <<'PY'
import json
from pathlib import Path
from urllib.request import urlopen
from uuid import UUID

api = "http://localhost:8000/api/v1"

def get(path):
    with urlopen(api + path, timeout=30) as response:
        return json.load(response)

snapshot = json.loads((Path.home() / "Boerse" / "gettex-setup-three.json").read_text())
targets = snapshot["targets"]
if len(targets) != 3 or len({item["warrant_id"] for item in targets}) != 3:
    raise SystemExit("Abbruch: Nachweis enthaelt nicht genau drei verschiedene Scheine.")
status = get("/market-data/refresh/status")
settings = status["settings"]
result = {
    "captured_before_activation_at": snapshot["captured_at"],
    "automation": {key: status.get(key) for key in ("enabled", "leader", "last_scan_at", "last_error")},
    "settings": {key: settings.get(key) for key in ("auto_configure", "auto_configure_gettex", "gettex_setup_enabled")},
    "warrants": [],
}
for target in targets:
    warrant_id = str(UUID(target["warrant_id"]))
    report = get("/market-data/warrants/quote-coverage?warrant_id=" + warrant_id)
    items = report["items"]
    if len(items) != 1 or any(items[0][key] != target[key] for key in ("warrant_id", "isin")):
        raise SystemExit("Abbruch: gespeicherte Produktidentitaet hat sich geaendert.")
    item = items[0]
    key = "GETTEX_MAPPING:" + warrant_id + ":" + target["isin"]
    job = next((job for job in status["jobs"] if job["job"] == key), None)
    result["warrants"].append({
        **target,
        "assessed_at": report["assessed_at"],
        "gettex_provider_configured": "GETTEX_DELAYED" in report["configured_sources"],
        "coverage": item["coverage"],
        "discovery_reasons": item["discovery_reasons"],
        "gettex_mapping_job": None if job is None else {
            field: job.get(field) for field in
            ("job", "lane", "status", "reason", "checked_at", "next_run_at", "execution")
        },
        "gettex_routes": [route for route in item["routes"] if route["provider"] == "GETTEX_DELAYED"],
    })
print(json.dumps(result, ensure_ascii=False, indent=2))
PY
```

Die Abnahme besteht aus **drei getrennten Nachweisen**:

| Nachweis | Erwarteter Befund |
|---|---|
| Automatik an | `enabled=true`, `leader=true`, `auto_configure_gettex=true`, `gettex_setup_enabled=true`, laufend erneuerte `last_scan_at` und `gettex_provider_configured=true`. `auto_configure=false` darf dabei unverändert bleiben. |
| Belegte Kursroute eingerichtet | Für jeden der drei Scheine eine gettex-Route mit `configured=true`, `mapping_status=ACTIVE`, `mapping_id`, `validated_at` und `route_reason=ROUTE_IDENTITY_VERIFIED`. `provider_identity` entspricht seiner gespeicherten ISIN; `mic`, `provider_exchange_code` und Währung passen zusammen. Der bestehende Einrichtungsowner speichert den verifizierten Dateibeleg; dieser Coverage-GET zeigt dessen qualifiziertes Routenergebnis, nicht die Rohdatei oder deren Hashes. |
| Frischer Geldkurs gespeichert | Auf genau dieser Route `observation_status=BID_WITHIN_AGE_BUDGET`, ein vorhandener `bid`, originale `observed_at` und `retrieved_at` sowie `age_seconds`, `max_quote_age_seconds` und `feed_delay_seconds`. Der Befund gilt zum ausgegebenen `assessed_at` innerhalb der bestehenden Altersgrenze. |

`running=false` im allgemeinen Refreshstatus bedeutet nur, dass gerade keine
Queue arbeitet. Es beweist keinen gestoppten Dienst. Bei Wartezeit ist der genaue
`GETTEX_MAPPING:<warrant_id>:<isin>`-Job in `WARRANT_DISCOVERY` maßgeblich:
`PENDING`, `execution.running`, `reason`, `checked_at` und `next_run_at` erklären
seinen Stand. Die Terminangabe ist kein garantierter Startzeitpunkt. Ein
`NOT_SCHEDULED` des separaten Kursabrufs sagt nichts über diesen Auftrag aus.

Nach erfolgreicher Einrichtung wird der dauerhafte Auftrag quittiert; sein
prozesslokaler Mappingjob kann beim nächsten Katalogscan verschwinden. Dann sind
die gespeicherte Route und anschließend der gespeicherte Bid die Nachweise. Eine
fehlende Route mit `GETTEX_ROUTE_SETUP_PENDING` kann vor dem ersten Scan normal
sein. Widerspruchs- oder Mehrdeutigkeitsgründe bleiben sichtbar und dürfen nicht
durch eine neue Zuordnung oder Produkterfassung umgangen werden.

Ein erfolgreicher Mappingjob beweist noch keinen Bid. Ein gespeicherter Bid
beweist keine ununterbrochene Versorgung und keinen neuen Netzabruf durch diese
Diagnose. gettex bleibt eine verzögerte Quelle. Die Aktivierung erhält die
Einstellung zur automatischen Positionsquellenwahl; deren bereits freigegebener
Hintergrundpfad arbeitet nach den bisherigen Regeln weiter. Dieser rein lesende
Nachweis ändert keine Quellenwahl. Eine Handelsfreigabe erteilt keiner dieser
Schritte.

## Warum nicht einfach start-linux.sh?

`start-linux.sh` ist der bestehende Compose-Build-/Deployment-Einstieg. Ein nackter
Aufruf kennt die zusätzliche private `preserve.json` dieser verwalteten
Installation nicht. Selbst `--issuer-monitoring` ergänzt nicht deren vollständige
Dateireihenfolge. Die Schutzprüfung darf deshalb nicht entfernt werden.

Der tägliche Starter verwendet `current-state`, kontrolliert die versiegelten
Dateien, den Quellstand, die vorhandenen Images, die Datenbankidentität und die
Compose-Herkunft der drei Anwendungscontainer. Der unverändert beibehaltene
Datenbankcontainer darf seine ursprünglichen Compose-Labels behalten; seine
Identität muss mit dem versiegelten Zustand übereinstimmen. Der Migrationshelfer prüft
zusätzlich die effektive Konfiguration. Ein gemeinsames `update.lock` verhindert
überlappende Start-/Stop-/Update-Vorgänge, auch mit dem bisherigen Update-Skript.

Ein normaler Start baut keine Images, erzeugt keine Container oder Volumes, führt
keine Migration aus und ändert keine Provider-Einstellungen. Fehlende Container
oder abweichende Zustände erfordern eine gezielte Reparatur. Normale Hintergrund-
aufgaben laufen nach dem Start gemäß der bereits gespeicherten Konfiguration.

Für den eng begrenzten Wechsel von ausgeschaltetem EODHD zu einem aktiven Provider
mit bereits vorhandenem Schlüssel gibt es einen separaten
[EODHD-Aktivierungsweg](EODHD_ACTIVATION.md). Er erstellt einen neuen geprüften
Zustand bei gleicher Programmversion und berücksichtigt ausdrücklich die bereits
eingerichtete Kurs-, Positions- und Telegramautomatik.

<a id="einmaliger-übergang-auf-die-indikative-positionsprüfung"></a>
### Ursprünglicher Übergang auf V1 (v1.5.49)

Der für v1.5.49 vorbereitete Updatevertrag ergänzt genau zwei bisher fehlende
Backendfelder mit ihren ausgeschalteten Werten: `REVIEW_SCOPE=DISABLED` und
`REVIEW_NOTIFICATIONS_ENABLED=false` im vorhandenen
`TRADING_WORKSPACE_POSITION_MONITORING__`-Namensraum. Das Softwareupdate aktiviert
keine neue Regel oder Zustellung. Vorhandene Werte müssen weiterhin gleich sein;
aktive Zielwerte, gelöschte Felder und jede andere Konfigurationsabweichung werden
verweigert. Der Migrationsablauf, die Datensicherung und seine Schutzparameter
bleiben wirksam.

Der bisher installierte Starter bindet die frühere Validator-Prüfsumme und lehnt
den neuen Stand deshalb ab. Vor diesem Releaseupdate wird einmalig der neu
qualifizierte Starter aus dem exakt veröffentlichten Tag außerhalb des
Programmordners gespeichert und mit `install` eingerichtet. Die Release-Übergabe
liefert die vollständig ausgefüllten Befehle samt überprüftem Commit. Der
Programmcheckout wird dadurch noch nicht gewechselt; erst anschließend folgt
das normale gepinnte `trading-workspace update`. Keine versiegelte Konfiguration
manuell bearbeiten und keinen Schutzschalter entfernen.

Nach erfolgreichem Update und `trading-workspace status` erfolgt die zentrale
Vorbereitung einmal für die bestehende Installation:

```bash
python3 ~/Boerse/trading-workspace-app/scripts/activate-indicative-monitoring.py prepare
```

Die Vorbereitung prüft den tatsächlich installierten Tag, Images, vollständige
Compose-Kette und den privaten Zustand. Sie erstellt einen konkreten Plan und
gibt den dazu passenden Anwendungsbefehl aus. Diesen Befehl übernehmen; eigene
IDs, Hashes oder Request-IDs sind nicht erforderlich. Er aktiviert den Umfang
`INDICATIVE_ENTRY_V1` und den vorhandenen Runner zentral. Externe Zustellungen
dieses Umfangs bleiben ausgeschaltet. Bereits eingerichtete Provider,
Kursaktualisierung und andere Meldungsarten behalten ihre Konfiguration.

Die Anwendung verwendet die vorhandenen Images, sichert Datenbank und
Zustimmungszustand und übernimmt erst nach erfolgreicher Prüfung den neuen
Zustand. Es gibt keinen Imagebuild, keine Migration und keine neue
Providerzustimmung in diesem Aktivierungsschritt. Ein geänderter Ausgangszustand
verlangt einen neuen konkreten Plan; ein Fehler nach Beginn behält `pending` und
die Diagnose. Die oben beschriebenen Wiederherstellungsregeln gelten weiter.

Der Abschluss trennt geladene Konfiguration, gestarteten Runner und tatsächlich
abgeschlossenen Prüflauf. Eine erfolgreiche Aktivierung belegt keine
B58-Qualifikation oder vollständige Depotabdeckung. Die
[Betriebsgrenzen der indikativen Prüfung](ISSUER_MONITORING_OPERATIONS.md#indicative-entry-operations)
und der versionierte Regelvertrag bleiben maßgeblich.

### Erweiterung der vorhandenen Installation auf V2

Nach Installation des dafür veröffentlichten Releases über den normalen,
Tag und vollständigen Commit bindenden `trading-workspace update` wird derselbe
Aktivierungsbefehl einmal aufgerufen. Der Betriebsvertrag
[indicative-review-linux-operation-v2](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md#indicative-review-linux-operation-v2)
akzeptiert einen bisher ausgeschalteten Umfang oder die bestehende aktive V1.
Er erstellt eine neue private Vorbereitung für `INDICATIVE_ENTRY_V2` mit
Regelversion `indicative-entry-review-v2`. Erst der vollständig ausgegebene
`apply`-Befehl wendet diesen konkreten Zustand an.

Der V2-Wechsel benötigt keine neue Launcher-/Supportqualifikation: deren
bisherige Inhaltsbindung ist unverändert. Datenbank, vorhandene Images,
Providerfreigaben, Refresh und bestehende andere Telegramzustellungen bleiben
an den installierten Zustand gebunden. Die neue Reviewzustellung bleibt aus.
Einstands- und Fristläufe werden mit getrennten Ergebnissen angezeigt.

Vorhandene Originalseiten für letzte Handelstage können einmal übernommen
werden, ohne Depotdaten erneut einzugeben:

```bash
python3 ~/Boerse/trading-workspace-app/scripts/import-original-product-documents.py /pfad/zum/quellenpaket.zip
```

Dieser erste Aufruf ist eine Vorschau. Derselbe Aufruf mit `--apply` übernimmt
die erkannten Originale über die lokale API. Die tatsächliche Dateizuordnung
und sämtliche Importvoraussetzungen werden vor dem ersten Schreiben geprüft.
Es wird keine Internetquelle abgefragt, kein Produkt angelegt und kein
Ausstiegsplatz ausgewählt. Den festen Ausstiegsplatz anschließend einmal im
Positionsbereich unter **Produkttermine · fester Ausstiegshandelsplatz** aus den vorhandenen
Listings wählen.
Nicht abgedeckte Instrumente, Kalenderjahre und individuelle Produktschlusszeiten
bleiben ausdrücklich offen.

### Reviewzustellung für eine laufende V2 vorbereiten

Ab dem dafür veröffentlichten v1.5.67 kann derselbe Aktivierungshelfer die
bereits laufende V2 gezielt um externe Reviewmeldungen erweitern:

```bash
python3 ~/Boerse/trading-workspace-app/scripts/activate-indicative-monitoring.py notifications-prepare
```

Voraussetzungen sind ein qualifizierter installierter Tag, aktiver V2-Runner,
bereits eingeschaltetes und vorkonfiguriertes Telegram sowie noch ausgeschaltete
Reviewzustellung. Der vorhandene `monitoring_resume preflight` prüft Bot und
konfiguriertes Ziel ohne Nachricht. `review-preview` liest anschließend den
gespeicherten Meldungsbestand **aller Arbeitsbereiche** in einem
`REPEATABLE READ READ ONLY`-Snapshot. Er trennt Einstands-/Terminfamilie,
ursprüngliche Feststellung, fehlende Outbox, wartende und schon abgeschlossene
Zustellungen. Zwei Datenprobleme derselben Position können zwei Familien
betreffen. Alte offene Hinweise sind Teil des offengelegten Bestands.

Die Vorbereitung zeigt eine deutsche Zusammenfassung und gibt den vollständig
gebundenen `notifications-apply`-Befehl aus. Seine Ausführung bestätigt genau
diesen Plan. Vor der ersten Anwendungsänderung werden Deployment, Images,
Konfiguration, Telegram-Preflight und Inventarfingerprint erneut geprüft.
Geänderte Inventur führt zu einer neuen sichtbaren Vorschau und keiner
Aktivierung; fortgeschrittene reine Lesezeit verändert den Fingerprint nicht.

Die Anwendung nutzt dieselbe private State-Generation, Sperre, Sicherung und
Wiederstartstrecke wie der bestehende Aktivierungsweg. Nur
`TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_NOTIFICATIONS_ENABLED`
wechselt von `false` auf `true`. Die gültige neue Operation wird ausdrücklich
von der bestehenden Stateprüfung erkannt; Supportbindungen und Recoveryhelper
sind gemeinsam qualifiziert. Der nächste normale Updateweg erhält diesen
Zustand. Ein bereits begonnener Apply wird nicht blind wiederholt.

Der spezielle automatische Update-Recoveryhelper fordert weiterhin
unveränderte Betriebsvertragsdateien. Der Übergang v1.5.66 → v1.5.67 ändert
den Support ausdrücklich um die neue Operation und ist deshalb bei einem
Updatefehler kein qualifizierter Retryfall dieses Spezialhelfers. Die Sperre
wird durch den neuen Supportpin nicht aufgehoben. Sicherungen und private
Fehlerdiagnose bleiben für die gezielte Wiederherstellung erhalten.

Reguläre Zyklen dürfen danach fachlich bestätigte aktuelle und noch offene
ältere Reviewhinweise zustellen. Es gibt keinen zugesicherten Erstversand mit
fester Nachrichtenanzahl und keine zusätzliche technische Testnachricht.
Fehlende Prämissen lassen die jeweilige bestehende Nachricht warten;
aufgelöste Hinweise oder tatsächlich geschlossene Positionen werden vor
Versand unterdrückt. Eine spätere Daten-/Statusänderung braucht keine neue
ISIN- oder Stammdateneingabe. [Liefergrenzen und Abnahmenachweise](../releases/V1.5.67-REVIEW-NOTIFICATIONS.md)

Die drei Entwicklungsskripte `check-backend.sh`, `check-frontend.sh` und
`run-e2e.sh` sind für den täglichen Programmstart nicht erforderlich.

## Prüfung

`tests/unit/backend/test_linux_launcher.py` führt den tatsächlichen Starter mit
temporären Git-Repositories, echten Prüfsummen und simuliertem Docker aus. Es
prüft unter anderem wiederholten Start, Stop/Start-Reihenfolge, Konfigurations-
abweichungen, fehlende Container, Sperren, Installation, gepinnte Updates und
abgebrochene Vorbereitung. Das ist kein Ersatz für einen Docker-Test.

`tests/deployment/legacy-issuer-migration.sh` prüft zusätzlich Stop/Start mit dem
echten Migrationshelfer, vier entbehrlichen CI-Containern, PostgreSQL-Daten und
Renderer-Zustand. Container-IDs, Images, Konfiguration und Prüfdatensätze müssen
erhalten bleiben. Es werden dabei keine externen Provider oder Telegram getestet.

Für einen abweichenden Basisordner kann `TRADING_WORKSPACE_BASE` gesetzt werden;
dieser wird beim Installieren im Menüeintrag festgehalten. `XDG_DATA_HOME` und
`TRADING_WORKSPACE_BIN_DIR` steuern nur die Installationsziele. Der normale
JMBbot-Aufruf benötigt keine dieser Variablen.

## Vontobel-Kurse ausdrücklich freigeben

Nur mit einem veröffentlichten Release und einem dafür qualifizierten, neu
installierten Launcher verwenden. Ein älterer Launcher lehnt den neuen
Deployment-Vertrag absichtlich ab. Die Release-Übergabe muss Tag und vollständigen
Commit für **beide** Schritte belegen. Dies ist nur die Syntax:

```text
trading-workspace update TAG VOLLSTAENDIGER_GEPRUEFTER_COMMIT_SHA --enable-vontobel
```

Der Schalter aktiviert nur den Vontobel-Adapter und dessen automatische
Zuordnung. Die allgemeine Einrichtung, gettex und alle Warnungseinstellungen
bleiben unverändert. Ohne das Flag werden bestehende Werte übernommen.
Vontobel und gettex können nicht im selben Aufruf freigeschaltet werden.
Bei einem abgebrochenen Opt-in den gespeicherten Zustand prüfen, nicht ohne
Flag erneut versuchen. Automatische Wiederaufnahme über verschiedene Versionen
des Deployment-Vertrags hinweg bleibt gesperrt.

Nach der Freigabe den normalen Lauf abwarten und einen eindeutig zugeordneten
Vontobel-Schein prüfen: Kurs innerhalb des zulässigen Alters, EUR-Geldkurs,
Quelle Vontobel und Original-Kurszeit. Ein Vontobel-Emittentenkurs ist kein
Nachweis für einen ausführbaren Börsenkurs oder eine ausgewertete Warnregel.
