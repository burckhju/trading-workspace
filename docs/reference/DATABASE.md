# Database Reference

## Dokumentinformationen

| Feld | Wert |
|---|---|
| Dokument | DATABASE.md |
| Dokumenttyp | Reference |
| Version | 0.1 |
| Status | 🔵 Review |
| Letzte Änderung | 2026-12-11 |

---

# Zweck

Zentrale Referenz für Datenverantwortung, Schema, Migrationen, Einheiten, Zeitbezug und historische Stabilität.

# Verbindliche Regeln

- Schemaänderungen ausschließlich über versionierte Alembic-Migrationen
- fachliche IDs als UUID
- Zeitpunkte intern in UTC mit Zeitzoneninformation
- Geldwerte mit Decimal und dokumentierter Währung/Rundung
- historische Modell- und Tradezuordnungen werden nicht überschrieben
- Repositories kapseln Persistenz; Geschäftslogik bleibt in Domain und Services

## Produktvorschläge · Branch-Entwurf 11.12.2026

`warrant_onboarding_proposals` speichert den getrennten Vorschlagsentwurf und
den späteren Bestätigungsbeleg. Die Tabelle enthält Workspace, genaue ISIN,
optionale Importzeilen-ID, Quellen/Originale, Entscheidungen, Ausgangsbasis,
Vorschau, SHA-256-Fingerprint und Zeitpunkte. Erst nach erfolgreicher atomarer
Übernahme werden `product_id` und `confirmed_at` gesetzt.

[`20261211_0065`](../../backend/migrations/versions/20261211_0065_warrant_onboarding.py)
folgt auf `20261209_0064`. Sie ergänzt die Tabelle mit Workspace-/Produkt-FKs
und Workspace-/ISIN-Index; bestehende Produktdaten werden nicht zurückgefüllt.
Vor einer späteren Integration der separaten Migration aus Entwurf #391 ist
die Revisionsfolge ausdrücklich abzugleichen. Transaktions- und Replayvertrag:
[Optionsschein-Onboarding](../implementation/WARRANT_ONBOARDING.md#persistenz-bestätigung-und-parallelität).

# Änderungshistorie

| Version | Datum | Änderung |
|---|---|---|
| 0.1 | 2026-12-11 | Zusätzlichen Vorschlags-/Bestätigungsbeleg und Migration des Branch-Entwurfs dokumentiert |
| 0.1 | 2026-08-01 | Sprint-0-Baseline angelegt |
