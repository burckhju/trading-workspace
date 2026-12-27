# Optionsscheinquellen: Zugang und Nachweisgrenzen — 27.12.2026

## Ergebnis und Umfang

**0 neue Live-Belege für automatische Produktkurswege.** Diese Prüfung ergänzt
die bestehenden Provider- und Schemanachweise durch aktuelle öffentliche
Anbieterunterlagen. Sie enthält keine privaten Bestandsdaten und keine Aussage
zur heutigen Abdeckungsquote eines Depots. Ein Listing, eine Produktseite, ein
Suchindexkurs oder eine Dateiliste belegt noch keine zulässige, technisch
funktionierende Lieferung an den Kursverbraucher.

Codebasis der Prüfung: Main `82bbf8daed5894e29b483a111efdcae2ca420b89`,
Version `1.5.78`. Vorhandene historische Belege behalten ihren ursprünglichen
Prüfzeitpunkt. Die nachfolgenden Befunde aktivieren keinen Provider, ändern
keine Bindung und erteilen keine Warnfreigabe. Es wurden keine Anbieteranfragen
versendet, neuen Konten eröffnet oder kostenpflichtigen Datenabrufe ausgelöst.

Die Untersuchung verwendet offizielle Webseiten, dokumentierte APIs und eine
lesende Browserbeobachtung des Stuttgart-MiFIR-Dialogs. Es wurde dabei keine
neue Originaldatei mit einem qualifizierten Produktkurs geladen. Die
[frühere Quellenprüfung](ISSUER_QUOTE_SOURCE_ACCESS_2026-11-20.md) und die
[Abrufproben vom 28.11.](ISSUER_AUTOMATED_SUPPLY_PROBES_2026-11-28.md) bleiben
datierte historische Nachweise; sie werden durch diese Recherche nicht zu
aktuellen Live-Belegen.

## 1. Emittentenwege: JPMorgan und DZ BANK

Die [JPMorgan-Nutzungsbedingungen](https://www.jpmorgan-zertifikate.de/nutzungsbedingungen/)
räumen in Abschnitt 6 persönliche, nichtgewerbliche Website-Nutzung ein,
untersagen aber die Datenkopie ausdrücklich einschließlich Caching. Abschnitt 7
weist auf möglicherweise verzögerte Kursinformationen hin. Eine technische
Websitezustimmung oder ein funktionierender bestehender Adapter ist deshalb
kein eigener Beleg für die Erlaubnis einer dauerhaften Kursdatenbank.
Der passende Nutzungsumfang muss durch eine vorhandene Einzelvereinbarung
oder einen entsprechend lizenzierten Feed belegt sein. Aus dieser Prüfung
folgt keine Änderung bestehender Verbindungen.

Die [rechtlichen Hinweise der DZ BANK](https://www.dzbank-wertpapiere.de/rechtliche-hinweise)
gestatten private nichtkommerzielle Nutzung in gesetzlichen Grenzen.
Eine konkrete öffentliche Freigabe mit API, Abrufintervall und Speicherumfang
für den hier betrachteten automatischen Quoteabruf wurde nicht gefunden.
Das ist eine offene Berechtigungs- und Schnittstellenfrage, kein pauschal
behauptetes Automationsverbot. Die Hinweise nennen Daten mehrerer Lieferanten,
teilweise 15–30 Minuten Verzögerung und GMT-Zeitangaben. Deutsches Seitenlayout
belegt daher weder deutsche Ortszeit noch einen unverzögerten Emittentenkurs.

Der [DZ-Ereignismanager](https://www.dzbank-wertpapiere.de/portfolio/limit)
dokumentiert portalinterne Ereignisse und E-Mail-Benachrichtigungen für
angemeldete Nutzer. Diese Funktion wurde nicht eingerichtet oder getestet
und belegt keinen externen Datenfeed. Eine Portalbenachrichtigung kann
ergänzend nützlich sein, ersetzt aber keine geprüfte Produktkurslieferung in
Trading Workspace. Für beide Emittenten gilt: Produktdokumente belegen
Stammdaten und Bedingungen; ein sichtbarer Preisblock allein qualifiziert
keinen regelmäßigen automatischen Kursweg.

## 2. Stuttgart: Website und MiFIR-Dateidienst getrennt bewerten

### Kursinformationen auf Produktseiten

Die [Website-AGB, Abschnitt 1](https://www.boerse-stuttgart.de/de-de/legal/agb-und-disclaimer/)
beschränken die freie Nutzung auf gewöhnliche Browseraufrufe und verbieten
automatisierte Kursabrufe ohne Veranlassung im Einzelfall durch eine natürliche
Person. Weitergehende Speicherung und Übernahme von Inhalten stehen unter
Zustimmungsvorbehalt. Ein öffentlich sichtbarer Geldkurs oder Anlegerclub-Zugang
belegt deshalb keinen erlaubten unbeaufsichtigten Kursfeed.

Ein HTTP 403 beschreibt eine technische Zugangsverweigerung. Ohne zusätzliche
Nachweise folgt daraus weder ein Rate-Limit noch eine fehlende Notierung,
ein Handelsstopp oder ein Produktablauf. Wiederholte Abrufe, andere
Browserkennungen oder Umgehungen des Zugriffsschutzes lösen die Rechtefrage
nicht.

### Gesonderte verzögerte Vorhandelsdaten

Stuttgart dokumentiert einen kostenlosen
[MiFIR-Dateidienst](https://www.boerse-stuttgart.de/de-de/fuer-geschaeftspartner/reports/mifir-ii-delayed-data/).
Die [offizielle Downloadbeschreibung](https://www.boerse-stuttgart.de/media/lfpd4xcs/verffentlichung-und-abruf-von-vor-und-nachhandelsdaten.pdf)
nennt höchstens 15 Minuten Verzögerung, 24 Stunden Verfügbarkeit und JSON in
Gzip-Dateien. Die Segmente umfassen unter anderem VHP für verbriefte
Hebelprodukte. Das ist ein anderes Angebot als der Produktseitenabruf.

Die öffentliche
[VHP-Dateiliste](https://www.boerse-stuttgart.de/de-de/fuer-geschaeftspartner/reports/mifir-ii-delayed-data/xtsu-pre-trade-vhp/)
zeigt Dateinamen mit `XSTU-pretrade-VHP-` und eine UTC-Zeitspalte. Der URL und
Teile der Überschrift verwenden dagegen `XTSU`; daraus wird kein anderer MIC
abgeleitet. Die zuletzt gelesene Webrepräsentation war am 27.12.2026 generiert
und zeigte unter anderem Dateinamen vom 25.12.2026. Sie
belegt weder den Inhalt einer Datei noch deren heutige Verfügbarkeit.

Im Live-Browser erschien ein besonderer MiFIR-Haftungsausschluss: keine
Weitergabe an andere Personen/Dritte und kein kommerzieller Vorteil Dritter;
der Zugang verlangt eine ausdrückliche Zustimmung. Diese wurde bei dieser
Prüfung nicht erteilt. Der Dialog bestätigt nicht ausdrücklich den Umfang von
unbeaufsichtigtem Abruf, dauerhafter Speicherung und privaten Warnmeldungen.
Das Verhältnis zu den allgemeinen Website-AGB ist für den konkreten Betrieb
zu klären. Vorhandene individuelle Berechtigungen bleiben davon unberührt.

### Konkrete Grenze des vorhandenen Adapters

Der vorhandene
[Stuttgart-Adapter](../../backend/app/providers/stuttgart_delayed/adapter.py),
der [lesende Zielscan](../../backend/app/tools/scan_stuttgart_delayed_targets.py)
und das [Sync-Skript](../../scripts/sync-stuttgart-delayed.py) erwarten
`XSTU-pretrade-YYYYMMDDTHHMM.json.gz`. Der lokale Adapter und der Zielscan
prüfen diesen Namen mit einem verankerten regulären Ausdruck. Ein
`XSTU-pretrade-VHP-YYYYMMDDTHHMM.json.gz` passt nicht dazu, obwohl das weitere
Dateiglob `XSTU-pretrade-*.json.gz` den Namen grundsätzlich finden könnte.

Der [bisherige Schemanachweis](../../backend/app/providers/stuttgart_delayed/SCHEMA_VERIFICATION.md)
gilt für historische allgemeine XSTU-Dateien und das Schema
`xstu-pretrade-flat-2026-09-04`: `Isin`, `VenueOfPublication`, `Bid`, `Ask`,
`PriceCurrency` und `TransactionTime` in einem flachen JSON-Array. Er ist
**kein Schemanachweis für den VHP-Dateidienst**.

Das Entfernen von `VHP` aus einem Dateinamen oder die bloße Erweiterung des
regulären Ausdrucks wäre keine fachliche Qualifikation. Vor einer Erweiterung
sind ein zulässig bezogenes Original, Herkunft und Integrität, tatsächliches
Schema, Zeit-/Preissemantik, exakte ISIN/MIC/Währung und das Verhalten bei
leeren oder widersprüchlichen Datensätzen zu belegen. Erst danach kann eine
gezielte Parser- und Teständerung geprüft werden. Der bisherige allgemeine
XSTU-Weg bleibt als eigenständiger, historisch geprüfter Weg erhalten.

## 3. gettex: dokumentierter kostenloser File-Service

Die [offiziellen Delayed-Bedingungen](https://www.gettex.de/handel/delayed-data/)
erlauben die private Nutzung durch natürliche Personen ohne Weitergabe und
ohne kommerziellen Vorteil Dritter. Dokumentiert sind Vor- und Nachhandelsdaten
für MUNC/MUND, 15 Minuten Verzögerung, UTC-Zeitstempel und mindestens
24 Stunden Verfügbarkeit. Der
[Pre-Trade-Dateidienst](https://www.gettex.de/handel/delayed-data/pretrade-data/)
ist deshalb ein geeigneter Kandidat für vorhandene oder neue gettex-Listings.
Im aktuellen Webread wurde keine auswertbare neue Originaldatei geliefert.

Die [FAQ](https://www.gettex.de/ueber-gettex/faqs/) nennt für Zertifikate BNP
Paribas, Goldman Sachs, UniCredit onemarkets und HSBC. Ein Emittentenverzeichnis
belegt nicht jede einzelne ISIN; eine dort nicht genannte Emittentengruppe
wird nicht automatisch als unterstützt behandelt. Eine fehlende ISIN in
einem einzelnen Dateifenster beweist umgekehrt keine dauerhafte Nichtnotierung.

Vorhandene gettex-Parser, Schemaqualifikation und Bindungen bleiben maßgeblich.
Große gemeinsame Dateien sollen anbieterweit wiederverwendet werden. Ein
Abruf je Produkt darf nicht mehrfach dieselbe Gesamtdatei herunterladen.
Publikationsverzögerung und Originalkursalter müssen getrennt dargestellt
werden; eine verzögerte Quelle wird durch einen frischen Empfang nicht aktuell.

## 4. Frankfurt: Post-Trade ist kein Geldkursersatz

Der offizielle
[Deutsche-Börse-Delayed-Dienst](https://mds.deutsche-boerse.com/mds-en/real-time-data/Delayed-data)
beschreibt kostenlose Daten mit 15 Minuten Verzögerung, minütlicher
Bereitstellung und UTC-Zeitstempeln. Die Tabelle weist für Frankfurt
Certificates and Warrants ausdrücklich einen
[Post-Trade-Dateidienst](https://mfs.deutsche-boerse.com/DXSC-posttrade) aus.
Der daneben aufgeführte
[allgemeine Frankfurt-Pre-Trade-Dienst](https://mfs.deutsche-boerse.com/DFRA-pretrade)
ist ohne Segment- und ISIN-Nachweis kein Beleg für Optionsschein-Geldkurse.

Die besonderen Nutzungsbedingungen des Dateidiensts erlauben kostenlose
Nutzung ohne Kommerzialisierung; kostenpflichtige Weiterverteilung oder
entsprechende Mehrwertdienste benötigen eine andere Lizenz. Ein dort
gelieferter letzter Abschluss darf nicht als `bid` umgedeutet werden. Es
wurde hier kein neuer qualifizierter Produktdatensatz geladen.

## 5. Alternative Anbieter und Kosten

| Anbieter | Offiziell dokumentiertes Angebot | Verbleibende Grenze |
| --- | --- | --- |
| [Leeway/gettex](https://leeway.tech/data-api/gettex) | REST-API mit `bid`, `ask` und `quoteTimestamp`; 50 verzögerte Abfragen pro Tag im kostenlosen Konto. Private Preisliste ab 0,10 EUR je Wert und Monat verzögert, ab 0,20 EUR mit Echtzeit; Flats und Derivate-Aufpreise separat. | gettex verweist [offiziell auf Leeway](https://www.gettex.de/marktdaten/real-time-data/rt-privatperson/). Dennoch sind genaue ISIN-Abdeckung, Tarifumfang, Abrechnungszählung sowie Speicherung/Warnungen vor Verwendung zu prüfen. Keine Registrierung oder Datenprobe vorgenommen. |
| [Sparcero/Stuttgart](https://sparcero.com/exchanges/boerse-stuttgart/) | Dokumentierte ISIN-/Venue-API für verzögerte letzte Abschlüsse, Trades und OHLCV; laut Anbieter kostenlos. | Bid/Ask und Orderbuch ausdrücklich nicht enthalten. Daher kein Ersatz für einen geforderten Produktgeldkurs. Kein API-Konto und keine Probe eingerichtet. |
| [EODHD-Suche](https://eodhd.com/financial-apis/search-api-for-stocks-etfs-mutual-funds) | Suche nach ISIN mit Symbol, Börse, Währung und optionaler Primary-Kennung; bestehendes Abo kann für geeignete Basiswerte genutzt werden. | Suchergebnis und Berechtigung des konkreten Endpunkts müssen tatsächlich vorliegen. Namensähnlichkeit oder US-Optionsdaten belegen keine europäische Optionsscheinabdeckung. |

Die [EODHD-Hilfe zur privaten Nutzung](https://eodhd.com/help/personal-use)
erlaubt allein für den Nutzer laufende Software mit privaten Bewertungen,
Screenings und automatisierten Berechnungen. Die
[Speicherbedingungen](https://eodhd.com/help/storage) erlauben lokale
Rohantworten, Datenbanken und Provenienz; privat bezogene Daten dürfen auch
nach Vertragsende aufbewahrt werden. Diese Erlaubnis wird nicht auf
öffentliche Ausgaben oder andere Nutzer übertragen.

Der dokumentierte
[EODHD-Endpunkt mit erweiterten Bid-/Ask-Daten](https://eodhd.com/financial-apis/live-v2-for-us-stocks-extended-quotes-2025)
betrifft US-Aktien. Er ist kein Nachweis für Produktgeldkurse deutscher
Optionsscheine. Der Basiswert soll unabhängig versorgt und eindeutig
zugeordnet werden; ein Basiswertkurs ersetzt keinen Produktkurs.

**Kosten dieser Prüfung: 0 EUR.** Veröffentlichte Tarife sind keine bestätigten
Gesamtangebote für einen bestimmten Bestand. Ein niedrigster geeigneter
kostenpflichtiger Ersatz ist ohne ISIN- und Nutzungsnachweis nicht bestimmt.
Weder die kostenlose Anbieterregistrierung noch eine einzelne kostenlose
Probe berechtigt zur stillen Aktivierung eines kostenpflichtigen Dauerwegs.

## 6. Erforderliche Nachweise vor einer neuen Quellenfreigabe

Eine Freigabe erfordert zusammenpassende Belege für Zugang, Produktidentität
und tatsächlich gelieferte Daten:

- Unterstützter Zugang und anwendbare Nutzungsrechte einschließlich privater
  Speicherung, Warnungen und zulässiger Abrufgrenzen.
- Exakte Produkt-ISIN, Handelsplatz/MIC, Produktwährung, Preiseinheit und
  getrennte Geld-/Briefseite. Basiswertwährung ist nicht Produktwährung.
- Originalkurszeit mit Datum und Zeitzone; Abruf- und Prüfzeit zusätzlich,
  ohne den Originalzeitpunkt zu überschreiben.
- Dokumentierte Unterscheidung zwischen fehlendem Listing/Mapping,
  Berechtigungsfehler, technischer Blockade, Rate-Limit, Handelsunterbrechung,
  Produktablauf und veraltetem Kurs. Eine leere Antwort beantwortet diese
  Fragen nicht automatisch.
- Gesonderte Prüfung, ob eine konkrete Quote nur bewertbar oder für aktuelle
  Warnungen hinreichend frisch ist. Historische Bewertung am Wochenende
  erzeugt keine aktuelle Stop-/Zielwarnung.

Die bloße Existenz eines Adapters, einer Konfiguration oder eines grünen
simulierten Tests ersetzt keinen Live-Nachweis. Neue Quellen dürfen
bestehende Preisbasis und Bindungen nicht stillschweigend austauschen.

## 7. Allgemeines Anbieteranfrage-Template

**Entwurf — nicht versendet.** Für Stuttgart ist
`marketdata@boerse-stuttgart.de` auf der offiziellen
[Marktdatenseite](https://www.boerse-stuttgart.de/de-de/fuer-geschaeftspartner/zugang-zu-boersendaten/marktdaten/)
genannt. Das Template kann an den jeweils zuständigen Emittenten oder
lizenzierten Anbieter angepasst werden. `ISIN_LISTE` wird erst außerhalb
dieses öffentlichen Dokuments ergänzt.

> Ich betreibe ausschließlich für mich selbst eine lokal laufende private
> Depotüberwachung. Für ISIN_LISTE benötige ich einen offiziell unterstützten
> automatischen Bezug von Produktgeld-/briefkursen mit exakter ISIN,
> Handelsplatz, Währung und ursprünglichem Kurszeitpunkt. Ein Abruf im Abstand
> von 15 bis 30 Minuten beziehungsweise ein geeigneter Sammelabruf genügt.
>
> Bitte bestätigen Sie die Abdeckung jeder ISIN und die Zulässigkeit des
> unbeaufsichtigten Abrufs, der dauerhaften lokalen Speicherung samt
> Provenienz sowie privater Warnungen ausschließlich an mich. Es erfolgen
> keine Weitergabe, keine öffentliche Anzeige und keine automatischen Orders.
>
> Welcher dokumentierte Endpunkt, welches Format und welche Abrufgrenzen
> gelten? Wie werden Preisart, Preiseinheit, Originalzeit, Handelsunterbrechung,
> fehlende Taxen und Produktablauf unterschieden? Sind Dateien vollständige
> Snapshots oder Änderungen, und wie werden Daten nach Ausfällen nachgeholt?
>
> Falls besondere Downloadbedingungen gelten: Decken diese den beschriebenen
> Betrieb unabhängig von allgemeinen Website-Beschränkungen ab? Ist der Weg
> einschließlich Speicherung und Warnungen kostenfrei? Andernfalls bitten
> wir um das günstigste vollständige Angebot mit allen Gebühren und einen
> zulässigen Testdatensatz vor jeder Bestellung.
