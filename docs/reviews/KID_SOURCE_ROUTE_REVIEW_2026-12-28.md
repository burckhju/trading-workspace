# Beschaffung dokumentierter Produktbedingungen: vier bekannte Emittenten

## Abgrenzung

Produktdokumente sind keine Marktkurse, keine Handelsentscheidung, kein
Buchungsbeleg und keine Freigabe zur Stop-/Zielprüfung. Die bestehende
ProductReviewReadiness übernimmt das Original ausschließlich für einen
bereits eindeutig identifizierten, gehaltenen Optionsschein und seine
hinterlegte Emittentenzuordnung. Vorhandene Dokumente, ihre originale URL,
Zeit und Bytes bleiben unverändert. Parser v6 nutzt bereits vorhandene Originale
über den bestehenden append-only Reparse-Pfad; die bisherige v5 bleibt historisch
lesbar. Kein neuer Preisprovider, keine
zusätzlichen Kosten, kein spekulativer Emittentensuchlauf, kein neuer
Terminkalender, keine Neuzuordnung der persönlichen Ausstiegsbörse.

Beobachtete, unveränderte öffentlich bereitgestellte deutsche KID-Originale
belegen die Dokumentformate. Die Testdaten sind synthetisch und enthalten
keine Daten eines echten Depots.

| Emittent | Dokumentquelle / Form | Grenzen |
| --- | --- | --- |
| DZ BANK | `https://www.dzbank-wertpapiere.de/product/detail/bib/isin/{ISIN}` | Explizite Produkt- und Basiswert-ID, Ausübungsfrist und dokumentierter Rückzahlungstag; keine Stücknotiz ohne ausdrücklich belegtes Feld. |
| J.P. Morgan | `https://priips.jpmorgan.com/priips/document/{ISIN}/DE/pop` | Die aktuelle vom Emittenten verlinkte Adresse wird nur in der bestehenden Bestandsbereitschaft verwendet. Die historische exakte Adresse bleibt ein gültiger Originalbeleg. Der ausdrücklich bezeichnete Basiswert mit eigener ISIN ist kein Widerspruch zur Produkt-ISIN. |
| Vontobel Financial Products | `https://derinet.vontobel.ch/api/kid?isin={ISIN}&language=de` | Offizieller von einem Handelsplatz im Produktdokument verlinkter Dokumentenhost. Bewertungstag ja, relative Rückzahlungsfrist ist ohne nachgewiesenen Zahlungstag kein konkretes Datum. Kein Kursmaßstab aus Beispielpreisen. |
| Morgan Stanley | `https://api.priiphub.com/hub/kid-portal/kid/identifier/{ISIN}?documentType=pdf&jurisdiction=DE&language=DE` | Ein vom offiziellen Produktdokumentlink gelieferter 302 auf den exakt festgelegten Auslieferungshost und einen gleichlautenden ISIN-Dateipfad. Keine allgemeinen Redirects. Temporäre signierte URLs verbleiben in der Transportebene. Bewertungs- und Zahlungstag getrennt von freiwilliger Ausübung. |

Der Product-Owner bleibt für den Abgleich zu aktuellen Terms zuständig.
Mangelnde Einheit, widersprüchliche Identität, fehlender konkreter
Zahlungstag und nicht belegte Handelsplätze bleiben ausdrücklich sichtbar.
Das Tool kann keine zukünftige Börsenliquidität, verfügbare Geldkurse,
produktbezogene Handelszeit oder tatsächliche Brokerbuchung aus einem KID
ableiten. Der künftige freie Ausstiegshandelsplatz ist eine gesonderte
Nutzungsanforderung und kein KID-Feld.

## Betriebliche Qualifikation

Die Bestandsbereitschaft behält ihren bestehenden Abruf- und Wiederholungs-
zeitplan. Die neuen Quellen werden nicht zu den bisherigen vier
spekulativen Onboarding-Pfaden hinzugefügt. Die lokalen Originale werden
nicht verteilt; Originalprüfung und Tests geschehen getrennt.
Ein erfolgreicher Test belegt weder vollständige aktuelle Quellenabdeckung
noch die Installation auf einem privaten PC. Andere Emittenten und die
Live-Fehler der bestehenden Bestände bleiben bis zur jeweiligen
Quellenqualifikation getrennte Restaufgaben.

## Zwei zusätzliche öffentliche Indexbelege · Parser v7

Am 28.12.2026 um 15:12:41 UTC wurden zwei bereits in der
[öffentlichen Quellenprobe](ISSUER_AUTOMATED_SUPPLY_PROBES_2026-11-28.md)
benannte deutsche KIDs einmalig direkt geladen. Beide Antworten waren
PDFs mit drei Seiten (HTTP 200). Die vollständigen Bytes wurden mit
`extract_kid` lokal gelesen. Es handelt sich um öffentliche Formatproben.
Eine Zugehörigkeit zu einem privaten Depot ist nicht belegt.

| Original und SHA-256 dieses Abrufs | Getrennt ausgelesene Felder | Grenze |
|---|---|---|
| [HSBC HS3LMS](https://kid.hsbc-zertifikate.de/DE/DE000HS3LMS8.pdf) · `0bb096d5c05af8fd2fa821a7bfbac2d44c6d0db5a3552e77a242a9681e204672` | KID vom 18.12.2026, Emittent HSBC Trinkaus & Burkhardt, WKN und Produkt-ISIN im Kopf, Basiswert-ISIN in der S&P-500-Tabelle, EUR pro Stück, USD als Basiswertwährung, 4.800 Punkte, Verhältnis 0,01. Letzter Börsenhandelstag 16.12.2027, Ausübung und dokumentiertes Laufzeitende 17.12.2027. | Mehrere Börsen, keine eindeutige MIC für die Frist. Die relative Zahlung ergibt keinen festen Zahltag. Punkte belegen keine Basispreiswährung. |
| [J.P. Morgan JY0EHM](https://priips.jpmorgan.com/priips/document/DE000JY0EHM2/DE/pop) · `32248439d7e7f301fb65f6628bd7e292fe04ff20b52b6ecae420d3b6565fe678` | Erstellungsangabe 28.12.2026, 15:12 Uhr London. DAX-Performanceindex mit eigener ISIN und Bloomberg-Kennung, EUR pro Stück, Verhältnis 0,001, Ausübung und Bewertung am 18.06.2027. Rückzahlung voraussichtlich 25.06.2027. | Der Bewertungsstichtag trägt die Rolle FINAL_VALUATION_DAY. Der erwartete Rückzahlungstermin belegt keinen Zahlungseingang. EUREX als Referenzstelle liefert keine Aktiennotierung. Kein Basispreis aus dem Auszahlungsbeispiel. |

Die URLs können künftig andere Revisionen liefern. Die Fingerabdrücke
identifizieren die geprüften Antworten. Die synthetischen
[Parserfälle](../../tests/unit/backend/providers/test_index_call_documents.py)
prüfen zusätzlich vertauschte Kennungen, fremde Quelle, falschen Emittenten,
abweichende WKN, doppelte Kennungen und widersprüchliche Daten. Die
[PostgreSQL-Prüfung](../../tests/integration/backend/database/test_product_document_reparse_postgres.py)
liest gespeicherte Originalbytes, Abrufzeit, Hash und Rollenvergleich zurück.
Der Bestandspfad verwendet die lokal vorhandenen Revisionen v1 bis v6 vor dem
Netzwerkzugriff. Die unbekannte Emittentensuche erhält keinen weiteren Host.
Weitere JPMorgan-Formate und ein geeignetes UBS-Original bleiben einzeln zu
belegen. Bei UBS wurde keine Bestätigung von Zugangsbedingungen abgegeben.
