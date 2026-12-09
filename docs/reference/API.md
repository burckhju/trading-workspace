# API Reference

## Dokumentinformationen

| Feld | Wert |
|---|---|
| Dokument | API.md |
| Dokumenttyp | Reference |
| Version | 0.1 |
| Status | 🔵 Review |
| Letzte Änderung | 2026-08-01 |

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

## FT-009: erster Kauf aus einem gebundenen Plan

`POST /api/v1/trade-position/purchases/from-plan` erweitert den vorhandenen
Capture-Owner um einen direkten Einstieg aus einem freigegebenen Plan.

| Feld | Vertrag |
|---|---|
| `trade_plan_id` | Exakter Plan des aktuellen Workspace. |
| `trade_plan_version_id` | Freigegebene gebundene Planversion, deren Identität beim Buchen erneut geprüft wird. |
| `product_id` | In der Maske angezeigte erwartete Optionsschein-ID; muss zur gespeicherten Planbindung passen. |
| `quantity` | Tatsächlich gekaufte positive ganze Stückzahl. |
| `price_per_unit` | Tatsächlicher positiver Stückpreis als Decimal; kein Plan-/Marktpreis-Fallback. |
| `executed_at` | Optionaler präziser Zeitpunkt mit Zeitzone; nicht gemeinsam mit `executed_on`. |
| `executed_on`, `execution_timezone` | Alternativ Kalendertag und gültige Zeitzone nach dem bestehenden Capture-Zeitvertrag. |
| `currency_confirmation` | Optional bestehende Erklärung mit `currency_code`, `source=USER_CONFIRMED` und optionaler `note`; erst die bewusste Buchung übernimmt einen gezeigten Vorschlag. |
| `request_id` | Optional bestehende idempotente Vorgangskennung; benötigt ein explizites Ausführungsdatum beziehungsweise einen Zeitpunkt. |

Die Antwort verwendet `InitialPurchaseResponse` mit Trade, Execution und
Position. Der Trade trägt `origin=WORKSPACE_PLAN` sowie die exakten
Plan-/Versions-IDs; Auswahl-/Evaluations-IDs bleiben leer. Workspace,
Freigabe und Produktbindung werden am Owner geprüft. Ungebundene Altpläne
werden nicht implizit repariert. Bestehende Auswahl-, externe Kauf-, Nachkauf-,
Verkaufs- und Korrekturendpunkte behalten ihre Verträge.

Der Währungsvorschlag ist UI-Entwurfszustand. Es entsteht kein neuer
Speicherendpunkt für Vorschläge und kein Brokerimport. Die vorhandenen
lesenden Währungs-/Produktquellen erzeugen keine Buchung oder Bestätigung.
Details und Qualifikationsgrenzen stehen im
[Erstkaufvertrag](../implementation/BOUND_PLAN_INITIAL_PURCHASE.md).

# Änderungshistorie

| Version | Datum | Änderung |
|---|---|---|
| 0.1 | 2026-08-01 | Sprint-0-Baseline angelegt |
