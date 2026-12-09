# Database Reference

## Dokumentinformationen

| Feld | Wert |
|---|---|
| Dokument | DATABASE.md |
| Dokumenttyp | Reference |
| Version | 0.1 |
| Status | 🔵 Review |
| Letzte Änderung | 2026-08-01 |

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

## FT-009: Herkunft eines direkten Plankaufs

Der zusätzliche Herkunftswert `WORKSPACE_PLAN` verwendet die vorhandenen
Spalten `trades.trade_plan_id` und `trades.trade_plan_version_id`.
`product_selection_id` und `product_evaluation_id` bleiben für diesen Einstieg
leer. Migration `20261209_0065` nach `20261209_0064` erweitert
den unter dem historischen Namen `ck_trades_ck_trades_origin_provenance`
gespeicherten Check; sie
schreibt vorhandene Trades, Ausführungen und ungebundene Pläne nicht um.
Ihr Downgrade verweigert den Rückbau, wenn bereits `WORKSPACE_PLAN`-Trades
existieren, statt ihre Herkunft zu löschen oder umzudeuten.

| Herkunft | Erforderliche Referenzen |
|---|---|
| `WORKSPACE_SELECTION` | Plan, Planversion, konkrete Auswahl und Evaluation. |
| `WORKSPACE_PLAN` | Plan und konkrete gebundene Planversion; keine erfundene Auswahl/Evaluation. |
| `EXTERNAL` | Keine Plan-/Auswahl-/Evaluationsreferenzen. |

Trade, erste Execution, Position und eine ausdrücklich übernommene Währung
werden innerhalb des vorhandenen Capture-Transaktionsvertrags gespeichert.
Währungsvorschläge sind kein persistierter Ausführungsfakt. Eine bewusste
Übernahme verwendet die vorhandene `execution_currency_confirmations`-Tabelle;
deren Append-only-Historie und die Ableitung für Folgeausführungen bleiben
erhalten. Plan-/Marktpreis wird nicht in `execution_records.price_per_unit`
kopiert. Für diesen Schnitt entsteht keine Import- oder Vorschlagstabelle.

Siehe [Erstkaufvertrag und Quelleninventar](../implementation/BOUND_PLAN_INITIAL_PURCHASE.md).

# Änderungshistorie

| Version | Datum | Änderung |
|---|---|---|
| 0.1 | 2026-08-01 | Sprint-0-Baseline angelegt |
