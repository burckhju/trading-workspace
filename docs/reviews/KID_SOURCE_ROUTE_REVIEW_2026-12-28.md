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
