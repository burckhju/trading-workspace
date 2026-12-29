# Stuttgarter Handelskalender 2027 für Produkttermine

## Original und Vorschau

Der lokale Kalenderimport prüft für den Handelsplatz XSTU das jeweilige Original
für 2026 oder 2027. Die [PDF-Datei der Börse Stuttgart vom 08.12.2026](https://www.boerse-stuttgart.de/media/elxjmi3e/2026-12-08_bk_handelskalender_2027_de.pdf)
ist über den SHA-256-Wert
`2c56aef711281052b2cc61d7ef0d20f4cbd377b831191ebec4672df2eb27c453` festgelegt.

Mit `python -m app.tools.import_review_calendar_original --file DATEI` prüft
das Backend die Originaldatei lokal, ohne Daten zu speichern oder den Anbieter
aufzurufen. `--file -` liest die Originalbytes aus der Standardeingabe.
Nur die zusätzliche Option `--apply` speichert eine neue Kalenderrevision.
Ein erneuter Import desselben Originals lässt die bestehende Revision unverändert.

## Abdeckung und Grenzen

- Für 2027 gilt eine eigene Revision. Die Lesesicht für 2026 bleibt unverändert.
  Benötigt die Rückwärtszählung über den Jahreswechsel beide Jahre, müssen beide
  Originale zum Prüfzeitpunkt vorliegen. Die kombinierte Sicht verwendet die
  spätere der beiden gespeicherten Zeiten und bindet beide Revisionen.
- Am 24.12. und 31.12.2027 bleibt der Status für XSTU `UNKNOWN`. Das Original
  weist für diese Tage ein begrenztes TradeRebel-Universum aus, aber keine
  eindeutige Abdeckung des einzelnen Produkts.
- Die Prüfung setzt ein belegtes Produktende und einen belegten letzten
  Handelstag am eindeutig zugeordneten Handelsplatz voraus. Die
  [Terminanzeige](../ui/depot-eingaben-und-pruefstatus.md) erfordert keine
  persönliche Vorauswahl des späteren Verkaufsplatzes.
- `DAY_ONLY` trägt nur die tagesgenaue Erinnerung. Uhrzeit, Bankfrist und
  Handelbarkeit des Produkts bleiben offen. B05 bleibt teilweise abgedeckt
  und B20 ungeprüft.

## Prüfung

Die Unit-Tests kontrollieren beide Jahresstände, die zeitliche Verfügbarkeit der
Originale und die Zählung über den Jahreswechsel. Der PostgreSQL-Test für 2027
prüft die Erinnerung nach einem synthetischen lokalen Import ohne Vorabwahl des
Verkaufsplatzes. Er kontrolliert, dass keine Ausstiegswahl und keine
Kursbeobachtung angelegt werden.
