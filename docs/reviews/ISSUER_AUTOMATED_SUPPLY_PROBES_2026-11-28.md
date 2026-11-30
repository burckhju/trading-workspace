# Optionsscheine: konkrete Abrufproben für neun Emittenten — 28.11.2026

## Ergebnis und Geltungsbereich

Die neun Gruppen aus dem Nutzerfoto sind BNP Paribas, DZ BANK, HSBC,
JPMorgan, Morgan Stanley, Société Générale/SG Effekten, UBS, UniCredit und
Vontobel. Die bestehende [Quellenprüfung vom 20.11.](ISSUER_QUOTE_SOURCE_ACCESS_2026-11-20.md)
wurde durch gezielte Produkt-, Export- und Originaldokumentproben ergänzt.
**Ein tatsächlicher HSBC-Einzelproduktexport und drei vollständig geladene
Produktoriginale sind neu belegt.** Weitere Exportoberflächen, konkrete
Zugangsgrenzen und fehlende Verarbeitungsanschlüsse sind identifiziert.
Eine regelmäßige geeignete Versorgung aller neun Gruppen ist nicht abgenommen.

Die neuen Proben betreffen öffentlich ausgewählte Standard-Call-Optionsscheine,
keine privaten Depotzuordnungen. BNP/P01 verwendet ausschließlich die bereits
abgeschlossenen datierten Belege; keine erneute Großdatei- oder KID-Prüfung.
Die Browseraktionen fanden im Cloud-Browser statt, nicht auf dem Nutzer-PC.
Die acht neuen Produktproben wurden am **28.11.2026 zwischen 16:04 und
16:15 Uhr MEZ** ausgewertet. Bei Seiten ohne Kurswert ist auch kein Kurswert
belegt. Die datierten Kursstände stammen vom 27.11.; bei DZ ist nur eine
Uhrzeit und kein Quotetag belegt. Keiner wird als frischer V2-Eingang
ausgegeben. Ein Suchindexstand, eine Webrepräsentation, eine
Live-Browseranzeige und tatsächlich geladene Dateibytes sind getrennte Belege.

**Repositoryabgleich:** Arbeitsbranch vor dieser Ergänzung `6910018e6d3e66c5552b5ec51efbf7d3904a1dab`;
Main am Prüftag `b8616b875706aabe10c476dda8d4ea5350a4ccf1`.
Das vollständige Main-Delta seit `eb7f89a…` betrifft Kaufstatus-Oberfläche und
private Offline-Research-Vorbereitung. Die hier geprüften Provider-, Product-,
Refresh- und V2-Pfade ändern sich dabei nicht. Der anfänglich gelesene lokale
Checkout `a73afd4…` unterscheidet sich von `6910018…` nur im Backlog und wurde
vor Dokumentänderungen aktualisiert. PR #370 ist bereits gemergt;
v1.5.55/`eb7f89a…`/Schema0061 bleibt der zuletzt belegte PC-Produktstand.
Alte CI-Ergebnisse werden nicht auf Main oder diesen Dokumentnachtrag übertragen.

Aufgabenstatus und nächste Ausführung stehen ausschließlich im
[Product Backlog](../planning/PRODUCT_BACKLOG.md#emittenten-abrufproben-20261128).
Dieser Bericht dokumentiert Quellen und Befunde, keine parallele Aufgabenliste.

## 1. Manuell und automatisch: dieselben Daten, unterschiedliche Verarbeitung

Beim manuellen Weg sucht der Nutzer ein Produkt, liest die Anzeige und löst
gegebenenfalls einen Export aus. JavaScript, Cookies, Formulare und Download
werden vom Browser bedient. Diese Schritte wurden hier tatsächlich soweit
ohne neue Nutzungsvereinbarung möglich durchgeführt.

Ein regelmäßiger Automat muss zusätzlich die richtige Produkt-/Listingrevision
fest binden, Herkunft und Original speichern, fehlende Felder erkennen,
Quellenzeit und Empfang trennen, Abrufgrenzen und Fehlerpausen einhalten und
nach Neustart weiterarbeiten. Ein frischer Seitenaufruf macht einen alten
Preis nicht frisch. Ein CSV-Knopf beweist weder eine dauerhafte HTTP-Adresse
noch einen dokumentierten Dauerfeed. Browserautomatisierung kann einen
erlaubten UI-Ablauf wiederholen; sie ergänzt keine fehlenden Zeit-, Status-
oder Einheitenfelder und ersetzt keine Nutzungsrechte.

Für die Produktion sind vorhandene strukturierte Datei-/Streamanschlüsse
mit gemeinsamem Cache und regulärem Refresh vorrangig. Ein zusätzlicher
Browsercollector ist erst aus einem tatsächlich erprobten, zulässigen und
feldseitig geeigneten Ablauf abzuleiten. Es wurde kein zweiter Scheduler
gebaut und keine neue Zustimmung, Bestellung oder Anbieteranfrage ausgelöst.

## 2. Wege je Emittent

| Gruppe | Konkreter Kursweg | Neue Probe / erhaltene Evidenz | Grenze zur regelmäßigen V2-Versorgung |
|---|---|---|---|
| **BNP Paribas** | Vorhandener gettex-MUND-Dateiadapter; BNP-KID über bestehenden Product-Pfad | Die vollständigen P01-Dateiproben vom 27.11. und der angewendete Product-/Mappingstand werden wiederverwendet. Frühere positive Quote, spätere leere Fenster und separate Einheitenrevision sind belegt. | Frischer positiver Bid und neuer auswertbarer gespeicherter P01-Entscheid fehlen weiterhin. Die im P01-KID fehlende Einheit ist kein Parserfehler. |
| **DZ BANK** | Offizieller [Optionsschein-Finder](https://www.dzbank-wertpapiere.de/product/list/index/category/WarrantClassic) mit CSV-/Excel-Links; gemeinsamer XSTU-Weg als Kandidat | Öffentliche Probe **DQ9M7V / DE000DQ9M7V2**, Starbucks-Call: geladene Liste zeigt 1,00/1,03 EUR und 21:58:12. Ein verfolgter CSV-Link lieferte HTML statt CSV. | Die Zeile war unter einem unbestätigten Disclaimer geladen. Kein Exportpayload, kein Quotetag/keine qualifizierte Zeitzone, kein Original-KID der Probe. Konkreter XSTU-Produktkandidat, aber kein Dateitreffer belegt. |
| **HSBC** | Vorhandener gettex-MUND-Weg; ergänzend tatsächlicher [öffentlicher Einzelproduktexport](https://www.hsbc-zertifikate.de/home/details#!/isin:DE000HS3LMS8) | **HS3LMS / DE000HS3LMS8**, S&P-500-Call: echte CSV mit 24,98/25,02 EUR, Datum/Zeit 27.11.2026 18:58:27; KID und endgültige Bedingungen vollständig geladen. | Keine CSV-Zeitzone oder eigene Bid-Seitenzeit. Dauerhafte HTTP-Exportadresse nicht beobachtet. Product-KID-URL-/Hostanschluss für HSBC fehlt; Index-/Referenzmarktbindung gesondert qualifizieren. |
| **JPMorgan** | Vorhandene Produktdiscovery, begrenzter Renderer und gebündelter Stream; [Produktseite](https://www.jpmorgan-zertifikate.de/zertifikate-detail/DE000JY0EHM2) | **JY0EHM / DE000JY0EHM2**, DAX-Call: Webrepräsentation 0,480/0,490 EUR mit Datum 27.11.; KID/Terms per Webreader gelesen. Browser verlangt sofort Nutzungs-/Wohnsitzbestätigung. | Bestehender Stream bewahrt Uhrzeit ohne qualifiziertes Datum/Zeitzone. Bereits registrierte V2-Indikation; Produktfeld-/Hostlücke dieser neuen Probe beachten. Keine neue native Stream- oder PC-Ausführung. |
| **Morgan Stanley** | Vorhandene Discovery und gebündelter Stream; [Produktseite](https://zertifikate.morganstanley.com/produktdetails/de000mm7dsd4) | **MM7DSD / DE000MM7DSD4**, DAX-Call: Webread und initiale UI zeigen Geld/Brief leer, 27.11.2026 21:57:27. Echtes dreiseitiges KID geladen, Stücknotiz belegt. | Datum und Uhrzeit sind im nativen Vertrag vorhanden, Zeitzone unbekannt. Bereits registrierte V2-Indikation; automatischer MS-KID-Anschluss fehlt. Ältere positive Suchindexkurse werden nicht übernommen. |
| **SG Effekten** | [Offizielle Produktseite](https://www.sg-zertifikate.de/product-details/fe0xzp), bestehender SG-KID-Pfad; XSTU als Kurskandidat | **FE0XZP / DE000FE0XZP5**, Call auf Société Générale: datierte offizielle Webrepräsentation liefert Stammdaten und Dokumentkategorien, keine Bid-/Ask-Werte. Live-UI bleibt am Disclaimer. | Kein Export oder Originaldownload. Konkreter XSTU-Produktkandidat, keine Dateiabdeckung. Unterschiedliche angezeigte Fälligkeits-/Zahltage sind anhand tatsächlicher Terms aufzulösen. |
| **UBS** | [Aktueller Optionsschein-Finder](https://zertifikate.ubs.com/produkt/liste?productType=Optionsschein) mit echten CSV-/Excel-Schaltflächen; XSTU als Kandidat | **UQ27AM / DE000UQ27AM7**, 3M-Call: Produktzeile und Verfall 18.12.2026 sichtbar, Geld/Brief leer. Exportcontrols gehören zur Optionsscheinliste, nicht zu PRIIP-RIY-Historie. | Weitere Bedienung verlangt ausdrückliche Bestätigung. Kein Exportpayload, KID, positiver Bid oder Quellenzeitnachweis. Unterstützter systematischer Abruf muss innerhalb geltender Rechte liegen. |
| **UniCredit** | Vorhandener gettex-MUND-Weg; [onemarkets-Produktseite](https://www.onemarkets.de/de/productpage.html/DE000UR04W96) und bestehender KID-Anschluss | **UR04W9 / DE000UR04W96**, Erste-Group-Call: Live-UI bestätigt 0,1900/0,2400 EUR, 27.11.2026 21:59 **CET**, separate gettex-Listingzeile und Fristrollen. | Zeit nur minutengenau, keine eigene Bid-Seitenzeit. Aktuelle KID-/Terms-Links und bestehender KID-Codepfad liefern hier HTTP403. Mindesthandelseinheit 1 ersetzt keinen ausdrücklichen Preiseinheitenbeleg. |
| **Vontobel** | Vorhandener HTML-Quoteadapter; [Produktseite](https://markets.vontobel.com/de-de/produkte/hebel/optionsscheine/DE000VJ198T7); neu belegter [deutscher Produkt-CSV-Export](https://markets.vontobel.com/de-de/produktdownloads) | **VJ198T / DE000VJ198T7**, DAX-Call: Live-UI 14,58/14,59 EUR, Aktualisierung 27.11.2026 17:34:58, Markt geschlossen. Deutscher CSV-Link tatsächlich vorhanden; einmaliger HTTP-Abruf endet 403. | CSV-Inhalt nicht geprüft. Gemeinsame Adapterquotezeit und `isOpen` sind keine Original-Bid-/Statuszeit. Vontobel ist bislang weder registrierte V2-Emittentenindikation noch zugelassene Delayed-V2-Quelle; KID-Anschluss fehlt ebenfalls. |

### Tatsächlich ausgeführter HSBC-Handabruf

Auf der öffentlichen Produktseite nach **HS3LMS** suchen, den Standard-Call
öffnen, optionale Cookies ablehnen, die Export-/Druckfunktion öffnen und CSV
wählen. Dieser Ablauf lieferte ohne Anmeldung und ohne neue AGB-Akzeptanz
eine **982 Byte** große Datei, CP1252, Semikolon, **27 Zeilen** und die drei
Spalten `Datengruppe`, `Eigenschaft`, `Wert`. Stammdaten, Kursdaten und
Kennzahlen sind getrennt enthalten. Nur der UI-ausgelöste Browserdownload
ist bewiesen; ob er einen Serverdownload oder eine browserseitige Erzeugung
verwendet, wurde nicht beobachtet. Der bestehende Produktionsrenderer ist
damit nicht schon für HSBC erweitert oder freigegeben.

Das frische [HSBC-KID](https://kid.hsbc-zertifikate.de/DE/DE000HS3LMS8.pdf)
trägt Stand **06.11.2026** und nennt auf Seite 3 ausdrücklich Stücknotiz,
gettex/München und den letzten Börsenhandel am 16.12.2027.
Die [endgültigen Bedingungen](https://www.hsbc-zertifikate.de/pdfs/derivatives/HS3LMS.pdf)
vom 08.12.2023 bestätigen auf Seite 4 die Stücknotierung und auf Seite 8
die Ausübungs-/Zahlungsregel. Ausübung ist am 17.12.2027 vorbehaltlich der
dokumentierten Börsentagsregel; Zahlung innerhalb von fünf Bankarbeitstagen
ist kein frei berechneter fixer Zahlungstag. Die frühere Webcache-Fassung
des KIDs vom 27.03.2026 wird nicht mit den tatsächlich geladenen Bytes vermischt.
Das Aktien-Call-Regelpaket von P01 wird nicht auf diesen Index-Call ausgedehnt.

### Weitere konkrete Original- und Feldbefunde

**Nachfolgend geprüfte Produktgrenze:** Die HSBC- und MS-Muster beziehen sich
auf S&P 500 beziehungsweise DAX. Der bestehende
[`UnderlyingType`](../../backend/app/features/market/domain/enums.py) unterstützt
im normalen Product-/Market-Vertrag ausschließlich `STOCK` und `ETF`.
Die separaten Indexreferenzen für Chart/Top-down ersetzen diese Bindung nicht.
Die echten Index-KIDs belegen deshalb Quelle und Feldformen, aber keinen
vollständig vorbereiteten produktiven Anschluss dieser Muster. Für den
bestehenden Umfang sind passende Aktien-/ETF-Originalproben erforderlich;
ein Index-Produktumfang müsste ausdrücklich separat geklärt werden. Keine
Umdeutung eines Index in `STOCK` und keine Ausweitung des P01-Regelpakets.

- **Morgan Stanley:** Das [Original-KID](https://zertifikate.morganstanley.com/download/kiddocument/de000mm7dsd4/basisinformationsblatt%20zu%20de000mm7dsd4.pdf)
  wurde regulär mit HTTP200 geladen. Es belegt EUR und Stücknotiz, Ausübung
  18.12.2026 und erwartete Rückzahlung 28.12.2026. Ein letzter Handelstag
  wird daraus nicht erfunden. Der bestehende Product-Katalog enthält diesen
  Emittenten und Host noch nicht.
- **JPMorgan:** Das öffentlich verlinkte [KID](https://priips.jpmorgan.com/priips/document/DE000JY0EHM2/DE/pop)
  und die [endgültigen Bedingungen](https://www.jpmorgan-zertifikate.de/Download/03f134ca-4bac-483e-8c10-1a6b4669cd06/FinalTerms_DE000JY0EHM2_20260619)
  wurden im Webreader gelesen. Das KID nennt EUR/Stücknotiz, Ausübung/Bewertung
  18.06.2027 und erwartete Zahlung 25.06.2027. Der Code verwendet bisher
  einen anderen offiziellen KID-Host und für JPM einen Ausübungszeitraumparser.
  Für diese europäische Probe sind Host und einzelner Ausübungstag gezielt
  anzuschließen; daraus folgt kein Fehler des bereits versorgten P02.
- **UniCredit:** Produktende 15.12.2027, Rückzahlung 22.12.2027 und letzter
  gettex-Handel 14.12.2027 sind verschiedene Rollen. Die Kennzahlenzeit
  22:11:34 ersetzt die angegebene Quotezeit 21:59 CET nicht. Die regulären
  GETs auf aktuelle UI-KID-/Terms-Adressen und den vorhandenen `de.pdf`-Pfad
  wurden jeweils mit HTTP403 abgewiesen. Ein ausschließlich falscher URL-Pfad
  oder eine allgemeine Nichterreichbarkeit am Nutzer-PC ist damit nicht bewiesen.
- **SG:** Die Webrepräsentation nennt Fälligkeit 30.03.2027; der offizielle
  [Stuttgart-Produktkandidat](https://www.boerse-stuttgart.de/de-de/produkte/hebelprodukte/optionsscheine/stuttgart/fe0xzp/)
  nennt Zahltag 26.03.2027. Ohne tatsächliche Originalbedingungen wird keines
  der Felder überschrieben. Der bekannte mögliche Alias `SG EFF.` ist erst
  gegen den tatsächlichen Product-Stammdatennamen zu prüfen; das Foto allein
  belegt keinen PC-Aliasfehler.

### Bytegebundene neue Originalnachweise

Die vollständigen Originale und Arbeitsprotokolle bleiben außerhalb des
öffentlichen Repositorys. Hashes beziehen sich ausschließlich auf die hier
tatsächlich geladenen Fassungen, nicht auf zukünftige Abrufe derselben URL.

| Original | Bytes | SHA-256 | Beobachtung |
|---|---:|---|---|
| HSBC HS3LMS, Einzelprodukt-CSV | 982 | `31d8810a6c571aae191bf88e162820139e34acf92a0882c7e76bca1ec8eac123` | Browserdownload im Prüffenster 16:04–16:11 Uhr MEZ |
| HSBC HS3LMS, KID | 69.934 | `cb9f71d73811569bada6a3668b783cb1c62e48cd1e48cb3f8ec51fc73a2f5985` | HTTP200, ohne Redirect, Abruf gestartet 16:11:48 Uhr MEZ; 3 Seiten |
| HSBC HS3LMS, endgültige Bedingungen | 427.235 | `bbd72f0dec854ccdcf0251d64c4b7458eedbe1d57c7b19715c0daef682532100` | HTTP200, ohne Redirect, Abruf gestartet 16:11:48 Uhr MEZ; 19 Seiten |
| Morgan Stanley MM7DSD, KID | 262.928 | `c810682edb2b96f5526d8f3a9b1115efe08f3f531ef53e337a6e385b52cf0749` | HTTP200, 16:09:37–16:09:48 Uhr MEZ; 3 Seiten |

## 3. Gemeinsame Börsenwege und Zugang

Die am 28.11. erneut gelesene [gettex-FAQ](https://www.gettex.de/ueber-gettex/faqs/)
führt BNP, HSBC und UniCredit onemarkets; die dortigen Bestandszahlen sind
ausdrücklich mit September 2026 datiert. Das ist Emittentenabdeckung, keine
Zusage für jede ISIN. Der vorhandene
[gettex-Adapter](../../backend/app/providers/gettex_delayed/adapter.py)
liest vollständige Dateien gemeinsam für gebundene Produkte, behält
Quellenzeit/Empfang getrennt und verwendet Cache und Backoff. Die am PC
belegten Einstellungen und die vorhandene technische Privatnutzungsbestätigung
bleiben erhalten. Die 27.11.-Dateiproben werden nicht erneut heruntergeladen.

Der [Stuttgart-MiFIR-Dienst](https://www.boerse-stuttgart.de/de-de/fuer-geschaeftspartner/reports/mifir-ii-delayed-data/)
bietet einen gemeinsamen JSON.gz-Weg. Die
[Emittentenübersicht](https://www.boerse-stuttgart.de/de-de/service/emittenten/)
enthält alle neun Gruppen, ist aber kein exakter ISIN-Abdeckungsbeleg.
Der öffentlich gelesene [XSTU-Dateiindex](https://www.boerse-stuttgart.de/de-de/fuer-geschaeftspartner/reports/mifir-ii-delayed-data/xstu-pre-trade/)
führt Dateien vom 27.11.2026. Im tatsächlich geöffneten Browser verlangt er
vor dem Zugriff eine ausdrückliche Zustimmung zu Nutzungsbedingungen:
keine Weitergabe und kein kommerzieller Vorteil Dritter, Haftungsausschlüsse.
Diese neue Browservereinbarung wurde nicht angenommen; **keine neue
Stuttgart-Datei heruntergeladen**. Bestehende gesonderte Berechtigungen werden
dadurch weder widerrufen noch erneut pauschal angefordert.

Der [vorhandene XSTU-Anschluss](../../backend/app/providers/stuttgart_delayed/SCHEMA_VERIFICATION.md)
hat bereits einen qualifizierten Parser, lokalen Originalscan, Index-/Datei-
und Direkttransport. Er erwartet exakte **XSTU**-Bindung; XSTP oder XSTF sind
kein austauschbarer Ersatz. Der lokale Transport löst den regelmäßigen
Nachschub noch nicht. Für DZ/UBS/SG bleibt die gemeinsame Quelle ein konkreter
Kandidat, dessen tatsächliche ISIN-Treffer und zulässiger regelmäßiger
Dateizugang noch fehlen. Ein einzelnes fehlendes Archivfenster beweist
keine generelle Nichtabdeckung.

**Portale:** DZ, JPM, MS, SG, UBS und Vontobel verlangten bei der weiteren
Bedienung ausdrückliche Bedingungen/Wohnsitzerklärungen. Vorab geladene
DOM-Werte sind als solche bezeichnet; es wird keine freigeschaltete Sitzung
behauptet. Die [UBS-Bedingungen](https://www.ubs.com/global/de/legal/disclaimer.html)
adressieren systematischen Abruf zum Aufbau einer Sammlung/Datenbank;
die aktuell verlinkten [SG-Bedingungen](https://www.sg-zertifikate.de/contentmgmt/media/uxwgc4c1/legal_information_de-de.pdf)
nennen einen Genehmigungsvorbehalt einschließlich Caching.
DZ gestattet private nichtkommerzielle Nutzung im beschriebenen Rahmen;
ein unterstützter Dauerabrufvertrag ist damit noch nicht belegt.
Aus einem fehlenden öffentlichen API-Angebot oder einzelnen HTTP403 folgt
kein pauschales Automationsverbot. Umgekehrt ist ein Exportcontrol keine
automatische Freigabe beliebiger Abrufhäufigkeit und Speicherung.

Der am 28.11. bestätigte [TAI-PAN-API-Katalog](https://www.tai-pan.de/tai-pan-dotnet-api/)
nennt weiterhin **49 EUR/Monat API plus 29 EUR/Monat Global** mit
Optionsscheinen/Zertifikaten. 78 EUR ist nur die Summe dieser Komponenten,
kein bestätigter Projektgesamtpreis. Exakte Produktdeckung, Felduhren,
Statusgeltung, interne Speicherung und Betrieb aus dem Linux-Workspace
bleiben vor einer Beschaffung zu prüfen. Ein Kauf ist aus dieser Recherche
nicht erforderlich; es wurde kein Anbieter kontaktiert.

## 4. Anschluss an vorhandene Owner und Verbraucherverträge

| Datensatz | Bestehender Owner / Anschluss | Tatsächlich verbleibender Umfang |
|---|---|---|
| Produktidentität, Terms, Währung, Einheit, Produktende/Zahlung | Product; [Originalbeschaffung/Parser](../../backend/app/providers/product_review_documents.py), [Review-Acquisition](../../backend/app/features/product/service/review_acquisition.py) | HSBC/MS haben echte geeignete Originale, aber noch keinen unterstützten KID-Host-/Feldanschluss. DZ/UBS/Vontobel fehlen ebenfalls im KID-Katalog; ihre Originale sind hier nicht vollständig beschafft. UniCredit hat einen konkreten Zugangsfehler. Original-/Termsrevisionen nicht erfinden. |
| Geld/Brief, Quellzeit, Empfang | Market Data; bestehende gettex-, XSTU-, JPM-, MS-, Vontobel-Adapter | Nur passende aktive Listings und validierte Mappings verwenden. Neue öffentliche Muster sind keine bereits angelegten DB-Produkte. Dateien gemeinsam scannen; ursprüngliche Quoteuhren erhalten. |
| Routenwahl | Bestehender Positionsquellenowner / `PositionQuoteSourceSelector` | Keine stillschweigende Wahl des frischesten Portals, kein Mehrheitsentscheid gleicher Preise, kein automatisches Überschreiben vorhandener Auswahl. |
| Gespeicherter V2-Entscheid | Monitoring; [Quotequalifikation](../../backend/app/features/position_monitoring/domain/indicative_entry.py) | gettex/XSTU: Quellenalter 0–1.800 s; JPM/MS: registrierte Indikation mit höchstens 300 s Empfangsalter und unbekanntem Quellenalter. Vontobel fällt im heutigen Vertrag zur Original-Bid-Prüfung durch und liefert dafür keine `original_evidence`; eine neue V2-Qualifikation wäre ein eigener begrenzter Vertragsanschluss. |
| Status und Sitzungen | Market-Data-Status-/Sitzungsjournal, Monitoring | Keiner der neuen Portalbefunde liefert instrumentbezogenes OPEN mit eigener Zeit/Geltung. Delayed-V2 zählt mindestens 20 abgeschlossene Basiswertsitzungen zum Quellenereignis; bei registrierter Indikation bleibt der vorhandene Auswertungszeitbezug ausdrücklich anders. |
| Regelmäßigkeit und Wiederanlauf | Bestehender Refresh/Scheduler | Vorhandene Limits, Serialisierung, Cache, Backoff und Startverhalten wiederverwenden; erfolgreiche gespeicherte Verbraucherresultate über mehrere reale Zyklen und nach Wiederanlauf belegen. Kein neuer PC-Betrieb in dieser Probe. |

JPM/MS besitzen bereits [Produktdiscovery](../technical/AUTOMATIC_ISSUER_ROUTE_DISCOVERY_V1.md)
und einen [begrenzten Renderer](../technical/ISSUER_RENDERED_DISCOVERY_V1_1.md).
Die Quellverträge stehen in
[`ISSUER_INDICATIONS`](../../backend/app/features/market_data/domain/issuer_indications.py).
JPM ist eine Uhrzeitquelle ohne verifiziertes Datum/Zeitzone; MS bewahrt
Datum und Uhrzeit, aber keine verifizierte Zeitzone. Unabhängige Anzeigen
werden nicht zu einem erfundenen Originalzeitpunkt kombiniert.

**Betriebsempfehlung aus diesen Befunden:** gettex für die drei belegten
Emittentengruppen, vorhandene JPM/MS-Streams für ausdrücklich indikative
Verarbeitung, Product-Originale als gesonderte langsamer veränderliche
Versorgung und XSTU als gemeinsamen Abdeckungskandidaten weiterverwenden.
Bei vorhandenen KID-Originalen ist eine enge Product-Erweiterung konkreter
als ein zusätzlicher täglicher Portalexport. Vontobel benötigt zusätzlich
eine bewusste V2-Quellqualifikation. Diese Einordnung ist keine neue
Quellenaktivierung oder Implementierungsfreigabe über den Nutzerauftrag hinaus.

Original-Bidzeit, 900-Sekunden-Grenze und echte OPEN-Geltung des strengen B58,
historische Maßstabskontinuität, Produktfristen und B06 behalten den
[unveränderten Integrationsvertrag](../features/HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md).
Die neue Evidenz erweitert die Beschaffungs- und Verarbeitungsgrundlage;
sie schließt keine vollständige B04/B57/B58-Abnahme.

## 5. Prüfung dieses Nachtrags

Geprüft wurden offizielle Quellen, die beschriebenen echten UI-/Downloadwege,
Originalbytes und ihre Hashes sowie die tatsächlichen Codegrenzen.
Der unabhängige Befundreview bestätigt die Quellen-/Verbrauchergrenzen;
seine Korrektur des unbekannten DZ-Quotetags ist übernommen. Dokument-, Link-,
Hash- und Diffprüfung sind erfolgreich. Anwendungscode, Providerkonfiguration, Migration,
Produktionsdaten und Version werden nicht geändert. Die unveränderten
Backend-/Frontend-/E2E-Suiten werden für diese reine Quellenfortschreibung
nicht neu gestartet; frühere Testnachweise bleiben an ihren damaligen Head
gebunden. Die offene P01-Verbraucherabnahme steht weiterhin allein unter
[Nächster Auftrag](../planning/PRODUCT_BACKLOG.md#naechster-schnitt).
