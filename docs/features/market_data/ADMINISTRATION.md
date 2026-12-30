# Provider-Mapping-Administration und Betriebsstatus

Provider-Mappings sind administrative Zuordnungen zwischen einem bestehenden Listing und einer externen Providerkennung. Sie ändern weder Listing-Stammdaten noch fachliche Identitäten.

## Lebenszyklus

1. Anlegen oder Ändern erzeugt ein deaktiviertes Mapping.
2. Validierung ist ein expliziter administrativer Schritt und aktiviert das Mapping.
3. Deaktivierung löscht keine Historie.
4. Jede Änderung wird als Audit Event am Aggregat `PROVIDER_MAPPING` dokumentiert.

## Betriebsstatus

Der Statusendpunkt zeigt ausschließlich nicht geheime Informationen: Aktivierung, Konfigurationszustand, Tageslimit, Sicherheitsreserve, lokale Nutzung, Restbudget, Minutenlimit und Burst-Kapazität. API-Key, URL-Parameter und Providerantworten werden niemals ausgegeben.

Der Status ist prozesslokal. Sprint 3 bleibt auf eine koordinierte Backendinstanz begrenzt.

## Kostenbewusste, konsolidierte Kursversorgung im Bestand

Ziel ist eine brauchbare Überwachung mit einmaliger ISIN-Eingabe und ohne
Vorabwahl des späteren Verkaufsplatzes. Produkt- und Ausführungswährung,
Basiswertidentität, Fristen und Stop-/Zielachse werden getrennt nachgewiesen.
Eine bestehende Quellenbindung bleibt erhalten. Bei einem neuen Schein sucht die
freigegebene Automatik zuerst nach geeigneten Emittenten- und Börsenwegen,
bevor sie einen verifizierten gleichwährenden Geldkurspfad bindet. Bestehende
Fehler- und Wartezeiten gelten weiter: gespeicherte geeignete Beobachtungen
werden wiederverwendet; kein Abruf für geschlossene Positionen, keine
Mehrfachabrufe durch Benutzeransichten, kein erzwungener Retry bei Sperre.
Weitere Wege (Frankfurt/Stuttgart) benötigen denselben individuellen Identitäts-,
Rechte- und Kursnachweis. Ein vorhandener Produktbeleg allein genügt nicht.

* **Regelüberwachung:** unveränderte bestätigte Achse und Schwellen; nur
  geeigneter Geldkurs der gebundenen Produktquelle oder belegter Tageskurs
  des ausdrücklich zugeordneten Basiswerts. Aktualität, Originalzeit,
  Marktstatus und weitere Regelanforderungen separat prüfen. Ungeeignetes
  Beobachtungsmaterial ergibt eine Datenlücke, keinen fehlenden Grenzübertritt.
* **Aktien:** EODHD für belegte Hauptnotierungen im vorhandenen Kontingent,
  separat aktivierte Referenznotierung nur zur Anzeige. Kein eigenmächtiger
  Börsen-/Währungswechsel.
* **Depot:** qualifizierter Produktkurs; vorhandene Sparcero-Referenz morgens
  und nachmittags als gekennzeichnete Reserve; letzter Umsatz oder Tagesreferenz
  ist weder Geldkurs noch ein Kurs, zu dem sicher verkauft werden kann.
* **Telegram:** fachliche Warnungen bei belegtem neuen Ereignis getrennt von
  einer kompakten täglichen Statusmeldung (Überwachungsabdeckung, fehlende
  Daten und Aktualität); keine Entwarnung bei Datenlücken und keine
  wiederholten technischen Einzelmeldungen. Eine Tagesreferenz erzeugt
  keine Stop-/Zielwarnung. Die tatsächliche Verkaufsentscheidung und
  Handelsplatzwahl erfolgen wie bisher anhand der Bank-App.

### Leeway: separate kostenlose Erststufe (noch nicht freigegeben)

[Der Anbieter](https://leeway.tech/data-api/gettex) nennt 50 kostenlose
verzögerte gettex-Abfragen pro Tag. Er belegt damit nicht ausdrücklich,
dass Derivate im kostenlosen Account enthalten sind. Die
[REST-Dokumentation](https://leeway.tech/data-api/docs/gettex) verwendet
für Optionsscheine `.GETTEXD`; der erweiterte Geld-/Briefzugriff erfordert
bezahlte Echtzeit. Dieser Entwurf nutzt ausschließlich den einfachen
Live-REST-Aufruf (kein `filter=extended`, keine Historie, kein Stream).
Keine Registrierung, Guthabenaufladung oder automatischer Wechsel zu
einem bezahlten Tarif. Eine spätere kostenpflichtige Option bedarf einer
separaten Freigabe und einer nachgewiesenen Verbesserung der Abdeckung.

Vor Aktivierung muss der Nutzer anhand des tatsächlichen Kontos bzw. der
Anbieterbestätigung prüfen: Derivateabruf dauerhaft kostenlos (nicht aus einem Start-/Werbeguthaben),
keine bezahlte Berechtigung und keinerlei Guthaben mit automatischer Belastung, ausschließlich
privat zulässige automatisierte Nutzung und Speicherung (auch Backups).
[Die AGB §8](https://leeway.tech/agb) verlangen unter anderem Datenlöschung
bei Vertrags-/Accountende; die konkret anwendbaren Löschbedingungen müssen
für lokale Aufbewahrung klar sein. Fehlt ein Nachweis, bleibt Leeway inaktiv.
Die Einhaltung der Löschpflicht einschließlich Sicherungen ist vor
produktiver Freigabe organisatorisch festzulegen. Kein Provider-Rohpayload
wird gespeichert. Widerruf blendet Referenzen aus und stoppt Abrufe; er ist
nicht mit der vollständigen Löschung aller Backups gleichzusetzen.

Auf einer verwalteten Linux-Installation ist die private Datei
`/var/lib/trading-workspace/xstu/.leeway-close.json` im Backend der
ausdrückliche Opt-in (vorhandener, schreibgeschützter Datenmount, Besitzer
Backend-Prozess, Modus 0600, reguläre Datei). Nur nach positiver Prüfung
werden darin der lokale Token als `api_key` und die drei booleschen
Bestätigungen `free_derivatives_confirmed`,
`private_automated_use_and_retention_confirmed` und
`dedicated_no_paid_entitlement_or_credit_confirmed` gesetzt. Schlüssel bleiben
lokal. Für die strengste Kostentrennung einen ausschließlich kostenlosen
Account ohne bezahltes Guthaben verwenden; keine parallele Fremdnutzung
des Kontos. Die Software kann den Tarif nicht eigenständig attestieren.

Die Anbietergrenze bezieht sich auf Abfrageeinheiten. Die Erststufe fragt
je HTTP-Anfrage nur einen einzelnen Wert ab und ist auf höchstens 40
Anfragen begrenzt; kein Verbrauchsversprechen bei einer anderen Gewichtung
oder Kontokonfiguration. Ein HTTP 200 allein belegt keinen kostenlosen Tarif.

Der gettex-Zertifikatekalender bestimmt einen täglichen Slot 20 Minuten
nach dem dokumentierten Schluss (gewöhnlich 22:20 Uhr, am bekannten
Frühschluss 30.12.2026 14:20 Uhr Berlin). Keine Wochenend-/Feiertagsabfrage
oder nachgeholte Abfrage am Folgetag. Für unbekannte Kalenderjahre kein
Abruf. Es wird dynamisch je aktiver gehaltener ISIN eine Anfrage
eingeplant, höchstens 40 pro Slot (zehn Einheiten Reserve); auch fehlende
und fehlgeschlagene Versuche zählen. Neustarts wiederholen einen
beanspruchten Slot nicht. Authentifizierungs-, Tarif-, Drosselungs- und
Transportfehler beenden den Slot ohne parallelen oder kostenpflichtigen
Ersatzweg. Ein nicht ausdrücklich verzögertes Ergebnis beendet ihn ebenso.

Nur ein expliziter letzter Anbieterpreis im heutigen Handelsfenster, mit eigener
Originalzeit, eindeutigem Symbol, dokumentiertem MIC, Währung und
Geldeinheit, ist eine verwendbare Referenz. Eine abweichende oder unvollständige
Antwort bleibt offen; einfache kostenlose Antworten können diese Felder
vermissen lassen. Der top-level `close` kann ein Mittelkurs sein; er wird
nicht übernommen. Das Feld `lastTrade` kann auch eine Preisfeststellung
ohne Umsatz sein; deshalb nur Referenz zum Handelsende, kein offizieller
Schlusskurs und kein nachgewiesener Umsatz. Die gespeicherten Werte erscheinen im
separaten Bereich „Automatischer Kursabruf“ und sind über
`GET /api/v1/market-data/leeway/close-status` lesbar. Ein fehlender
Slot oder null Beobachtungen ist kein Beweis für allgemeinen Handelsausfall.
Die Referenzen ersetzen keine vorhandene Sparcero-/Geldkursanzeige,
keine Regelachse und keinen BID. Eine automatische Bewertungsreserve
mit Leeway bleibt spätere Arbeit nach tatsächlichem Abdeckungs- und
Rechtenachweis.

Die additive Migration `20261230_0070` basiert auf `20261228_0069`.
Bei einer Veröffentlichung muss die Reihenfolge mit der unabhängigen
P0-Entwurfsmigration zuerst abgeglichen werden. Diese Änderung aktiviert
weder einen Live-Zugang noch eine Produktionsmigration.
