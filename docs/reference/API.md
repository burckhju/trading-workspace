# API Reference

## Dokumentinformationen

| Feld | Wert |
|---|---|
| Dokument | API.md |
| Dokumenttyp | Reference |
| Version | 0.1 |
| Status | 🔵 Review |
| Letzte Änderung | 2026-12-11 |

---

# Zweck

Zentrale Referenz für die versionierte REST-API des Trading Workspace. Konkrete Endpunkte werden ergänzt, sobald die jeweiligen Features spezifiziert werden.

# Verbindliche Regeln

- versionierte Pfade unter `/api/v1/`
- typisierte Ein- und Ausgaben
- stabile maschinenlesbare Fehlercodes
- Authentifizierung und Autorisierung an der Backendgrenze
- keine Geschäftslogik in Controllern
- Breaking Changes benötigen eine Versions- oder Migrationsstrategie

## Produktvorschläge aus exakter ISIN · Branch-Entwurf 11.12.2026

| Methode und Pfad | Eingabe | Wirkung |
|---|---|---|
| `POST /api/v1/warrants/proposals` | `isin` und/oder `import_row_id` | Erstellt eine belegte Vorschau; bei Import-ISIN prüft der Server die genaue Originalidentität. Keine Produkt-/Mappingänderung. |
| `GET /api/v1/warrants/proposals/{proposal_id}` | Vorschlags-ID | Liest die gespeicherte Vorschau passiv. |
| `POST /api/v1/warrants/proposals/{proposal_id}/review` | `expected_fingerprint`, `decisions` | Prüft gesammelte Pflichtangaben/Entscheidungen und liefert die aktualisierte Vorschau. |
| `POST /api/v1/warrants/proposals/{proposal_id}/confirm` | `expected_fingerprint` | Liefert `CONFIRMED` mit `product_id`, `underlying_id`, `replayed` oder `REFRESHED` mit neuer `proposal`. Produkt und gegebenenfalls Importzuordnung werden gemeinsam übernommen. |

Die Vorschau enthält Feldwerte, Quellen, Konflikte, offene Belege, Notierungen
und getrennte Zustände für Kursweg, Geldkurs und Einstandsvergleich.
Clients übergeben keine eigenen Quellenfakten oder Markt-/Ausführungspreise.
Bestätigungs-Replays behalten die Produkt-ID. Details und Grenzen:
[Optionsschein-Onboarding](../implementation/WARRANT_ONBOARDING.md).

# Änderungshistorie

| Version | Datum | Änderung |
|---|---|---|
| 0.1 | 2026-12-11 | Branch-Vertrag für genaue ISIN, Vorschau, Review und Bestätigung ergänzt |
| 0.1 | 2026-08-01 | Sprint-0-Baseline angelegt |
