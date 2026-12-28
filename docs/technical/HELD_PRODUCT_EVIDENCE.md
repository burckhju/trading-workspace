# Produktbelege offener Positionen prüfen

Im Installationsverzeichnis liest dieser Befehl für den konfigurierten
Refresh-Workspace die aktuelle Datenbank in einer schreibgeschützten
Transaktion. Er ruft keine Anbieter auf und löst keine Benachrichtigung aus.

```bash
docker compose --env-file docker/.env -f docker/compose.yml exec -T backend python -B -m app.tools.audit_held_product_evidence --passages
```

Die JSON-Ausgabe enthält private Positions- und Produktkennungen. Lokal prüfen
und nicht ins Repository übernehmen. Ohne `--passages` entfallen die
Textausschnitte. Sie geben kurze Abschnitte des extrahierten PDF-Texts mit
Seite und Zeichenoffset wieder. Bei `truncated` können weitere Stellen fehlen.
Für die Prüfung der Originaldarstellung bleibt die zum SHA-256 gehörende
PDF-Datei maßgeblich.

- `open_positions` zählt offene Positionen. Mehrere Positionen desselben
  Produkts verwenden in diesem Lauf dieselbe Belegprüfung.
- `acquisition` zeigt den letzten gespeicherten Beschaffungsversuch und die
  nächste zulässige Prüfung. Ein leerer Eintrag bedeutet, dass dafür kein
  Versuch im Lesestand vorliegt.
- `kid` trennt Produkt- und Basiswertwährung, Referenzmarkt, Einheit,
  Parserstand, mögliche Alternativen und Konflikte der Produktanlage.
  Basiswert-ISIN und Terms-ID des Originals lassen sich mit denen des
  Bestands vergleichen. Die Notierungswährung steht am jeweiligen Listing.
- `dates` trennt Produktende mit seiner Dokumentrolle und Zahlung samt
  Vorbehalt. Ein Stammdatum allein füllt keine dieser Angaben. Eine
  fehlende Stücknotiz sperrt ein unabhängig belegtes Datum nicht.
- `trading_days` nennt die vom Produktdienst belegten letzten Handelstage
  mit MIC. Der früheste Tag dient nur der Orientierung. Eine persönliche
  Ausstiegswahl, Uhrzeit oder Bankfrist ergibt sich daraus nicht.
- `listings` zeigt Sitzungs- und Tageskalender getrennt. `reference_in_range`
  prüft nur die Datumsreichweite. Ein Tag im Bereich kann unbekannt oder
  geschlossen sein. Die Tagesquelle belegt keine Handelszeit.
- `historical_scale_document` zeigt den Gültigkeitsbereich des historischen
  Maßstabsbelegs. Die Prüfung aller beitragenden Käufe und des tatsächlichen
  Original-BID verbleibt bei der strengen Verlustüberwachung.
