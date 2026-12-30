# Wiederaufnahme eines vor Apply fehlgeschlagenen verwalteten Updates

`scripts/retry-linux-update.py` ist ein separat ausgelieferter Supporthelfer für
einen eng begrenzten Fehlerzustand: Der verwaltete Launcher hat den Zielrelease
bereits ausgecheckt, seine Vorbereitung ist jedoch vor `prepared` und vor jedem
Apply-Schritt abgebrochen. Die vier bisherigen Container und der versiegelte
Installationszustand müssen weiterhin unverändert und gesund sein.

Der konkrete Anlass war ein `ReadTimeoutError` von `files.pythonhosted.org` beim
`pip install` im Backend-Imagebuild für v1.5.50. Der parallele Frontend-Build wurde
daraufhin abgebrochen. Die bisherige v1.5.49 lief weiter; sämtliche neuen
Vorbereitungs-/Apply-/Migrationsmarker fehlten. Das belegt noch nicht die
Voraussetzungen jeder späteren Wiederholung: Der Helfer prüft sie unmittelbar
vor einer Änderung erneut auf dem PC.

## Bereitstellung und Aufruf

Den qualifizierten Helfer aus dem in der Übergabe angegebenen unveränderlichen
Commit beziehen, seine dort angegebene SHA256 prüfen und **außerhalb** des
installierten App-Checkouts speichern, beispielsweise unter
`~/Downloads/retry-linux-update.py`. Der App-Checkout und der installierte
Starter werden durch die Bereitstellung des Helfers nicht geändert. Keine
ungeprüfte Datei von einem beweglichen Branch verwenden.

Als bisheriger Installationsbenutzer, ohne `sudo`:

```bash
python3 ~/Downloads/retry-linux-update.py retry v1.5.50 e335a42fd8380d494eb7a0639f57bc6ee2ff476e
```

Der Tag und vollständige Commit benennen den bereits veröffentlichten
Anwendungsrelease. Der Supporthelfer ist ein gesondertes Werkzeug; er benötigt
keinen neuen Anwendungsrelease und verschiebt keinen vorhandenen Tag. Andere
Basisverzeichnisse werden über `--base` angegeben. Bestehende Einstellungen,
Käufe, Verkäufe und Providerfreigaben werden aus der vorhandenen Installation
übernommen. Es gibt keine neue Zugangsdatenabfrage.

## Kontrollierter Ablauf

1. Unter der gemeinsamen `update.lock` die privaten kanonischen Pfade,
   Eigentümer und Dateirechte sowie den tatsächlich offenen Vorgang prüfen.
   `previous-state`, `previous-root`, `previous-revision`, `target-revision`,
   `current-state`, Git-Origin, sauberer Checkout, Release-Tag und `VERSION`
   müssen konsistent sein. Ein ausstehendes `current-state.new` ist eine Sperre.
2. Die bekannten Support-, Launcher- und Deploymentbytes prüfen. Die für diesen
   Übergang verwendeten Compose-/Sandbox-/Deploymentverträge müssen in alter
   und neuer Revision bytegleich sein. Das Werkzeug ist kein allgemeiner
   Wiederanlauf für geänderte Deploymentverträge.
3. Das vollständige alte Siegel einschließlich vorhandener Aktivierungsmetadaten,
   die vier gesunden alten Container, ihre Images, Datenbankidentität,
   Compose-Herkunft und effektiven Daten-/Konfigurationsbindungen prüfen. Die
   Baseline des **fehlgeschlagenen neuen** Prepare-Versuchs muss weiterhin zur
   aktuellen Runtime passen. Die Baseline des alten abgeschlossenen Deployments
   wird nicht als heutige Containeraufnahme verwendet.
4. Nur den sauberen Git-Quellcheckout mit `git checkout --detach` auf die bereits
   installierte alte Revision zurückstellen. Kein Force-Checkout, kein Reset,
   kein Containerwechsel und kein Datenbankrestore. Die alte Installation und
   ihre unveränderten Container danach nochmals vollständig prüfen.
5. Den nachweislich vor Apply gescheiterten Vorgang nachvollziehbar abschließen:
   den äußeren `pending`-Datensatz atomar als `aborted-before-apply` im bisherigen
   Run aufbewahren. Originalverzeichnis, Konfiguration, Quellenarchiv,
   `operation.log` und sonstige Diagnosebelege bleiben erhalten. Der Helfer
   schreibt **keinen** neuen `current-state` und fälscht kein erfolgreiches
   Deployment.
6. Die Sperre freigeben und den unveränderten installierten Launcher mit genau
   dem angegebenen Tag und Commit starten. Dieser nimmt seine Sperre erneut,
   wiederholt sämtliche normalen Prüfungen und führt einen frischen
   Prepare-/Backup-/Apply-/Migrations-/Verifikationsablauf durch. Nur der
   ursprüngliche Launcher finalisiert den erfolgreichen Installationszustand.

Eine andere Operation im kurzen Übergabefenster führt zur normalen Ablehnung
durch den Launcher. Es wird keine Schutzprüfung abgeschaltet oder umgangen.

## Wechsel auf einen neuen veröffentlichten Ersatzrelease

Wenn derselbe Zielbuild wiederholt scheitert und ein gezielt korrigierter Release
qualifiziert und veröffentlicht wurde, ergänzt `replace` den bisherigen
`retry`-Einstieg. Der Helfer wird weiterhin außerhalb des App-Checkouts aus dem
in der Übergabe gebundenen Commit mit überprüfter SHA256 bezogen.

```text
python3 /PFAD/ZUM/retry-linux-update.py replace FAILED_TAG FAILED_SHA NEW_TAG NEW_SHA --base BASISVERZEICHNIS
```

Die konkrete Übergabe füllt alle Werte aus. Beim vorliegenden Fall bleibt der
fehlgeschlagene Zielbezug v1.5.50/e335a42fd8380d494eb7a0639f57bc6ee2ff476e,
während der Ersatzrelease v1.5.51 mit seinem veröffentlichten Commit benannt wird.
Die weiterhin installierte Revision wird aus dem alten versiegelten Zustand
gelesen; sie wird nicht als Nutzereingabe neu behauptet.

Zusätzlich zu allen bisherigen Prüfungen liest `replace` unter derselben Sperre
den neuen Tag frisch aus dem bekannten Origin und holt nur diesen Tag regulär,
ohne Force. Lokaler Tag, vollständiger neuer SHA, `VERSION`, Abstammung vom
fehlgeschlagenen Ziel sowie bytegleiche qualifizierte Deploymentverträge über
installierte, fehlgeschlagene und neue Revision müssen übereinstimmen. Der
aktuelle Checkout bleibt ausschließlich auf installierte oder fehlgeschlagene
Revision begrenzt. Ein lokaler Tag allein genügt nicht als Veröffentlichungsbeleg.

Erst nach diesen Prüfungen folgt die bestehende Quellrückkehr und Archivierung
des nachweislich vor Apply gescheiterten Vorgangs. Dessen `target-revision` und
Deploymentmetadaten bleiben unverändert auf das fehlgeschlagene Ziel gebunden;
der neue Auditbeleg nennt zusätzlich den Ersatzrelease. Der Original-Launcher
wird anschließend mit dem neuen Tag/SHA ausgeführt. Der Helfer schreibt weiterhin
keinen `current-state`; eine neue fehlgeschlagene Vorbereitung erhält ihren
eigenen normalen Vorgang. `retry` behält seinen bisherigen Ablauf für dasselbe Ziel.

Der [Reparaturrelease v1.5.51](../releases/V1.5.51-RELIABLE-BACKEND-BUILD.md)
beschreibt den konkreten Buildbefund, die begrenzte Korrektur und die zugehörigen
Qualifikationsgrenzen.

## Abbruchgrenzen

`prepared`, `apply-started`, `backups-verified`, `migration-started` oder
`deployed` im fehlgeschlagenen neuen Deployment schließen diese Wiederholung
aus. Auch Symlinks an solchen Markerpfaden zählen als vorhandene Marker.
Beschädigte Siegel, abweichende Container, unbekannte Werkzeugbytes, lokale
Quelländerungen und widersprüchliche Zustandszeiger führen zum Stopp.

Ein Abbruch vor dem Archivieren von `pending` bleibt gesperrt und nachvollziehbar.
Auch ein bereits auf die alte Revision zurückgestellter sauberer Checkout wird
nur nach denselben vollständigen Prüfungen akzeptiert. Nach dem kontrollierten
Abschluss des Fehlversuchs ist die alte Installation wieder konsistent; falls
die Übergabe an den normalen Launcher unterbrochen wird, gilt dessen regulärer
`update TAG SHA`-Einstieg.

Ein erneuter Buildfehler behält einen **neuen** offenen Vorgang. Sobald Apply
begonnen hat, gehört die Reparatur ausdrücklich nicht in diesen Helfer.
Phasenmarker, versiegelte Eingaben und Sicherungen werden nicht manuell gelöscht
oder neu geschrieben. Es gibt keine pauschale Wiederholung einer Migration.

Private Prozessausgaben bleiben in privaten Diagnosedateien. Nur bereinigte
Fehlerauszüge weitergeben; keine vollständigen `.env`-, Inspect-, Konfigurations-
oder Sicherungsdateien veröffentlichen.

## Qualifikation und anschließender Betrieb

Gezielte Tests prüfen Herkunft, Siegel, Pfade, Sperren, Containeridentität,
Unterbrechungen und die Wiederholung durch den unveränderten Launcher. Der
vorhandene Docker-/PostgreSQL-Wegwerftest ergänzt einen absichtlich gescheiterten
ersten Build und die anschließende echte Wiederholung. Datenbank-/Consentdaten,
Konfiguration, alte Fehlerbelege und der funktionierende tägliche Starter werden
dabei nachgewiesen; externe Laufzeitverbindungen bleiben abgefangen.

Konkreter Toolcommit, SHA256 und die regulären CI-Ergebnisse werden in der
zugehörigen qualifizierten Übergabe gebunden. Tests belegen keinen bereits
erfolgten Wiederanlauf auf einem Nutzer-PC.

Nach erfolgreichem Update zunächst `trading-workspace status` prüfen und erst
danach die einmalige V2-Aktivierung aus der
[v1.5.50-Release-Notiz](../releases/V1.5.50-INDICATIVE-V2-AND-PRODUCT-DEADLINES.md)
ausführen. Der nächste beobachtete Hintergrundlauf belegt die tatsächliche
Depotabdeckung; eine erfolgreiche Softwareinstallation allein ersetzt ihn nicht.

## Isolierte Wiederherstellungsprobe unter Linux

Der ASGI-Dienst `app.main:app` prüft beim Start vor den Abruf-, Monitoring-
und Zustellaufgaben die einzelne Alembic-Revision gegen die mitgelieferten
Migrationen. Ein fehlender, älterer oder gemischter Stand stoppt den Start
mit `Database schema mismatch`. Der Dienst führt selbst keine Migration aus.
Nur für die erste Einrichtung darf eine vollständig leere Entwicklungsdatenbank
ohne aktive Automatik vor dem ersten Upgrade starten. Dann bleiben alle
Hintergrundaufgaben bis zum Neustart aus. `/health/ready` allein bestätigt
weiterhin lediglich die Datenbankverbindung.

Die Probe gilt ausschließlich für synthetische Daten. Sie benötigt einen
Git-Checkout, Linux mit Bash, Git und GNU-Werkzeugen, Python 3.12 mit
`backend/requirements-dev.txt` und die PostgreSQL-17-Server- und
Clientprogramme im Suchpfad. Als unprivilegierter Benutzer im Repository
ausführen. Das private temporäre Verzeichnis muss beschreibbar sein,
Programmausführung zulassen und außerhalb jedes Git-Checkouts liegen.

```bash
export PATH="/usr/lib/postgresql/17/bin:$PATH"
export PYTHONPATH="$PWD/backend:$PWD"
python -m pytest -c backend/pyproject.toml -q -s \
  tests/deployment/test_postgres_restore.py
python -m pytest -c backend/pyproject.toml -q \
  tests/unit/backend/test_linux_launcher.py \
  tests/unit/backend/test_legacy_issuer_migration_script.py \
  tests/unit/backend/test_linux_update_recovery.py \
  tests/integration/backend/database/test_readiness.py \
  tests/unit/backend/database/test_database.py \
  tests/integration/backend/test_application.py
```

Die Backend-CI enthält dafür einen eigenen Job mit PostgreSQL 17 auf einem
frischen Ubuntu-Runner. Er verwendet weder die Datenbank des normalen Backend-
Tests noch einen Nutzerbestand. Python und PostgreSQL laufen für die Probe
unprivilegiert. Ein übersprungener Restore-Test gilt nicht als bestanden.
Der Job prüft außerdem nach dem wiederaufgenommenen Zielbetrieb, dass auch
alle Zeilen der Sicherungsquelle weiterhin identisch sind.

Der [PostgreSQL-Test](../../tests/deployment/test_postgres_restore.py)
verwirft geerbte Datenbank- und Anwendungseinstellungen. Er erzeugt einen
eigenen Cluster auf einer freien Loopback-Adresse mit zufälliger Rolle und
SCRAM-Passwort, einer Testquelle und einem leeren Testziel. HTTP-Transporte
sind gesperrt. Docker, Renderer, Kursanbieter und Zustellung sind simuliert.
Die Migrationen, die Sicherungsreihenfolge des Shellskripts, `pg_dump`,
`pg_restore`, der PostgreSQL-Neustart und die fachlichen Schreib- und
Lesewege laufen tatsächlich. Die Quelle bleibt beim Restore unangetastet.

1. Bei der Migration von `20261228_0068` auf `20261228_0069` kollidiert
   absichtlich die zweite Tabelle. Die erste Tabelle und der Revisionswechsel
   müssen gemeinsam zurückrollen. Nach Entfernen ausschließlich des
   Testfehlers läuft das Upgrade auf den aktuellen Alembic-Head durch.
2. Zwei Käufe, zwei Planversionen, KID und Handelsbedingungen, zwei
   Kurszeitpunkte, eine Terminwarnung, ein fehlgeschlagener Zustellversuch
   und aktive Abrufsperren füllen den Testbestand. Eine unterbrochene
   Sicherung hinterlässt 1.024 Bytes und keinen Freigabemarker.
3. Der vollständige Versuch stoppt nach der Sicherung am simulierten
   Migrationsaufruf. Die Probe protokolliert Git-HEAD des Prüfcheckouts,
   `VERSION`, Alembic-Head und SHA-256 für Dump, Consent-Archiv und
   Eingabesiegel. Diese Vergleichswerte bleiben außerhalb des Archivs.
   Sie sind ein zusätzlicher Testnachweis. Das vorhandene `inputs.sha256`
   allein deckt den Datenbankdump nicht ab. Ein fremder gültiger Dump,
   Teildateien und abweichende Kennungen oder Prüfwerte sperren das Testziel.
4. Die Probe prüft das Eingabesiegel, entpackt den synthetischen Consent
   in ein leeres Verzeichnis und lädt das komplette Custom-Archiv mit
   `pg_restore --single-transaction --exit-on-error`. Der Datenbankstand
   muss zur Software passen. Ein Downgrade über die gespeicherten
   Sparcero-Belege hinweg muss scheitern.
5. Nach dem Neustart vergleicht die Probe alle Zeilen aller öffentlichen
   Tabellen vor und nach erneutem Kaufaufruf und Regellauf. Kostenbasis,
   Planbezug, Dokumentbytes, Zeitstempel, nächster Termin und Episode bleiben
   identisch. KID-Wartezeit und belegter Sparcero-Zeitabschnitt verhindern
   weitere Abrufe. Nur der ausstehende zweite Zustellversuch darf den
   Testadapter erreichen. Ein weiterer Anwendungsstart sendet nichts.

Am 28.12.2026 bestand die Probe auf PostgreSQL 17.12 mit Schema
`20261228_0069` und 132 verglichenen Tabellen. Der Dump hatte SHA-256
`9171c9374b4684268c18ab224ae4186f7f2fb932eab84891232b496edaf1f779`.
UUIDs und Zeitstempel ändern sich pro Durchlauf. Deshalb wird jeweils
gegen die eigene Sicherung geprüft. Der lokale kombinierte Prüfstand
enthielt die geplante Version 1.5.87. Daraus folgt keine Tag-, Container-
oder PC-Freigabe. Prozesslokale Anbieterbudgets und Caches werden durch
einen Datenbank-Reset oder Restore nicht rekonstruiert. Für spätere Migrationen
mit neuen Zustell- oder Reaktionsdaten genügt es nicht, leere Tabellen zu
vergleichen: Die Probe muss die neuen Datensätze gezielt anlegen und ihr
Verhalten nach dem Neustart nachweisen.

### Zusätzliche Testfälle für das Telegram-Tagesstatusschema 0071

Im isolierten kombinierten Prüfstand werden drei synthetische Tage mit demselben
Workspace- und Zielschlüssel über den echten Daily-Status-Dienst vorbereitet.
Der Testadapter liefert eine bestätigte Telegram-ID, eine unbestätigte
Transportantwort und einen Abbruch nach dem persistenten Claim. Die vollständige
Tabellengleichheit prüft Identität, Zeitstempel, Nachrichtenteile und Ergebnisse
nach Wiederherstellung und PostgreSQL-Neustart. Der erneut angestoßene Dienst
darf keinen dieser drei Tage erneut lesen oder zustellen. Es werden ausschließlich
synthetische Daten und Testadapter verwendet.

Der bestehende Sperrfall für die Sparcero-Migration wird vor dem Befüllen der
Tagesstatustabelle separat geprüft. Der Downgrade mit drei gespeicherten
Tagesstatusdatensätzen muss gesperrt bleiben. Der gemeinsame Kandidat ergänzt
0072: Zwei explizite Reaktionen auf einen bestehenden Hinweis bleiben mit
Identität und Originalzeit erhalten, Wiederholung erzeugt keine neue Reaktion.
Der Downgrade mit Reaktionshistorie wird separat gesperrt; vollständiger
Tabellenvergleich und Restore-Neustart gelten für genau diesen Kandidaten.
Diese kombinierte Probe ist ein Teststand, keine PC-Wiederherstellung.

### Abbruchgrenzen im verwalteten Update

| Befund | Kontrollierter nächster Schritt |
|---|---|
| Vorbereitung abgebrochen, kein Phasenmarker | Nur bei vollständig nachgeprüfter alter Installation den oben beschriebenen Retry-/Replace-Weg verwenden. |
| Apply oder Sicherung unterbrochen | `pending` erhalten und erneutes Apply unterlassen. Teilarchive als Diagnosebeleg aufbewahren. Nur eine unabhängig bestätigte vollständige Sicherung zur Wiederherstellung verwenden. |
| Migration begonnen oder Dienstwechsel unterbrochen | Schreibzugriffe und ausgehende Dienste gesperrt halten. Tatsächliches Schema, alte und neue Revision, Datenbankcontainer und die drei Anwendungsimages prüfen. Vor einem Rückfall den gesicherten Stand mit der dazugehörigen alten Software isoliert wiederherstellen und vergleichen. |
| Wechsel von `current-state` unterbrochen | Vor und nach dem atomaren Umbenennen sperrt `pending` Start, Status und neues Update. Beide Zeiger, alte und neue Siegel sowie `operation.log` sichern. Ohne geklärten Gesamtzustand keine manuelle Zeigerkorrektur. |

Die Zuordnung der alten Quelle folgt `previous-revision`, `previous-state`
und `source-before.tar`. Die Revision des neuen Deployments bezeichnet
das Ziel. Die Freigabe erfordert einen getrennten Nachweis der tatsächlichen
Container, der privaten Konfiguration und des Zustellstands. Vor einer
Wiederaufnahme sind nach der Sicherung möglicherweise bereits extern
zugestellte Nachrichten und verbrauchte Kontingente separat abzugleichen.
