# ADR PB-017 · Produktwechsel zwischen zwei Optionsscheinen

**Vorschlag vom 28.12.2026, fachliche Zustimmung ausstehend.**
Bezug [PB-017](../planning/PRODUCT_BACKLOG.md#pb-017-product-change) auf
[Main 99a35b85](https://github.com/burckhju/trading-workspace/commit/99a35b853eb66d1b36b9d83b896e7e8e78080dd6).
Dieser Entwurf aktiviert weder Wechselbuchungen noch eine neue Zuordnung.

## Entscheidung und Alternativen

Empfohlen wird eine **persönlich bestätigte, widerrufbare Verknüpfung
zweier wirksamer Ausführungen in getrennten Trades**. FT-009/010 bleibt für
die Ausführungen zuständig. FT-008 liefert gegebenenfalls die historische
Produktauswahl. Auch ein Vollwechsel behält beide Trade-Identitäten.

| Alternative | Nutzen | Nachteil und Auswirkung auf Bestände |
|---|---|---|
| Zwei unabhängige Trades wie heute | Sofort verwendbar, keine Migration. | Der Zusammenhang und seine Begründung fehlen im Rückblick. |
| Zwei Trades mit eigener bestätigter Beziehung | Beide Produkte, Käufe und wirtschaftlichen Ergebnisse bleiben einzeln prüfbar. Die Beziehung ist separat korrigierbar. | Zusätzlicher Bestätigungsschritt und erneute Prüfung nach Korrekturen. Neue Beziehungsdaten wären nötig. |
| Eine gemeinsame Trade-ID mit Produktabschnitten | Ein durchgehender Verlauf der Handelsidee. | Erfordert ein neues Positions-, Kosten-, Plan- und Beobachtungsmodell. Das Ersetzen der Produkt-ID verletzt den bestehenden Projektionsvertrag. Frühere Auswertungen wären nicht mehr ohne Weiteres vergleichbar. |

**Erforderliche Freigabe** betrifft Identität und Korrektur gemeinsam.
Bei Zustimmung wird nur die zweite Variante weiter spezifiziert. Bis dahin
bleiben die getrennten Buchungen sowie ihre jeweiligen Berichte unverändert.

## Wann die Beziehung gilt

Eine Wechselabsicht ist keine Ausführung. Ein Nutzer ordnet einem tatsächlich
gebuchten SELL von A einen tatsächlich gebuchten BUY von B als Fortsetzung
seiner Idee zu. Beide gehören zum selben Workspace und zu verschiedenen,
eindeutigen Produkten. Für den ersten Umfang wird derselbe belegte Basiswert
vorgeschlagen. Ein anderer Basiswert bleibt eine gesonderte Entscheidung.
Zeitnähe, gleicher Gegenwert, gleiches Datum oder derselbe Basiswert reichen
allein nie. Die Bank-App bestimmt den Verkaufsort beim tatsächlichen Verkauf.

- Falls B noch nicht offen ist, legt der normale erste Kauf den Zieltrade an.
  Ist B bereits offen, bleibt der tatsächliche Nachkauf beim vorhandenen Zieltrade.
  Nur dieser neue BUY darf verknüpft werden. Kein zweiter Bestand desselben
  Scheins und keine Übernahme älterer Käufe von B in den Wechsel.
- Für den ersten Umfang werden ganze Belege paarweise zugeordnet. Mehrere
  eindeutig paarbare Teilausführungen erhalten getrennte Beziehungen.
  Aufteilung eines Sammelbelegs und mehrdeutige Zuordnungen bleiben bis zu
  einem eigenen Mengenvertrag offen. Die Anzahl verkaufter und gekaufter
  Stücke muss nicht übereinstimmen.
- Die Geschäftsvorfälle bleiben unabhängig, auch wenn der Kauf zuerst erfasst
  wurde. Aus tagesgenauen Belegen lässt sich keine Intraday-Reihenfolge ableiten.
  Es gibt keine automatische Gegenbuchung, Mittelreservierung oder Ausführung.
- Fehlt ein Beleg, bleibt der andere vollständig wirksam. Der Nutzer sieht
  eine unvollständige Zuordnung. Ohne beide wirksamen Belege entsteht kein
  bestätigter Wechsel. Eine abgebrochene Kaufabsicht lässt einen abgeschlossenen
  Verkauf unberührt.

## Identität, Korrektur und Rücknahme

Die neue Beziehung würde eine eigene ID, Workspace, beide Trade- und
Ausführungs-IDs, begründende Notiz, Bearbeiter, Erfassungszeit und Vorgänger
tragen. Planversionen, Bedingungen und Auswahl werden über die unveränderten
Ursprünge referenziert. Keine nachträgliche Übernahme von Plan A für B.
`WORKSPACE_PLAN`, `WORKSPACE_SELECTION` und `EXTERNAL` behalten ihren
bestehenden Umfang. Die ursprüngliche Ausführungszeit bleibt getrennt von
der Bestätigung des Zusammenhangs.

1. Bei Bestätigung beide wirksamen Belege und ihre Rollen erneut prüfen.
   Ein Beleg kann nur einer aktuell bestätigten Paarung angehören. Parallel
   bestätigte Verwendungen sind zurückzuweisen. Das Wiederholen derselben
   Anfrage darf keine neue Beziehung anlegen.
2. Bei Ersatz einer Ausführung bleibt das Paar historisch mit dem alten
   Beleg sichtbar. Als aktuelle Zuordnung ist es gesperrt. Die betroffene
   Position wird sofort mit den tatsächlich wirksamen Belegen neu berechnet.
   Erst nach erneuter Prüfung kann eine Folgerevision den Ersatzbeleg verbinden.
   Änderungen der Währungsbelege erfordern eine erneute Prüfung betroffener
   Geldbeträge, erzeugen aber keine neue wirtschaftliche Ausführung.
3. Ein Widerruf ergänzt eine begründete Revision. Die beiden realen
   Ausführungen bleiben erhalten. Ein echtes Storno eines Belegs entzieht
   der Paarung ihre Grundlage. [Der heutige Stornoweg](../../backend/app/features/trade_position/service/cancellation.py)
   betrifft nur dafür zulässige offene reine Kauferfassungen. Er darf weder
   einen SELL stornieren noch eine Rückbuchung des anderen Trades simulieren.
   Einen echten Rückkauf separat als neuen belegten Kauf erfassen.
4. Eine spätere Migration wäre ergänzend, ohne Rückschluss aus Altbeständen.
   Bei Deaktivierung bleibt die Historie lesbar. Keine Änderung an
   Ausführungen, Produkt-IDs, Preisen, ursprünglichen Kosten oder Planständen.

## Bestand, Bewertung und Nachbeobachtung

Ein Teilwechsel lässt nach dem SELL einen positiven Bestand A. Dessen vorherige
Schutzregeln und Restkosten bleiben bei A. B wird mit seinen eigenen Regeln
überwacht. Beim Vollwechsel erreicht A nach dem wirksamen SELL null. Der
[Projektor](../../backend/app/features/trade_position/domain/projector.py)
verwendet je Trade den bestehenden gewichteten Durchschnitt. Für das Ergebnis
des SELL zählt Menge mal Differenz aus tatsächlichem Verkaufspreis und
Einstand unmittelbar vor dem SELL. B behält seine eigenen Kaufkosten.
Die Beziehung fügt der Statistik keinen weiteren Umsatz und kein Ergebnis hinzu.

Die [Währungsevidenz](../../backend/app/features/trade_position/domain/currency_resolution.py)
bleibt je Ausführung im bestehenden Geltungsbereich. Eine Ableitung bleibt von
einer persönlichen Bestätigung unterscheidbar. Keine Übernahme zwischen A und B,
keine Verrechnung von EUR mit USD. Belegte Gebühren bleiben auf dem jeweiligen
Originalbeleg. [FT-010](../features/FT-010_TRADE_MANAGEMENT.md) rechnet bisher
brutto. Keine angenommene Nullgebühr, Nettozahl, Steuer oder FIFO-Zuordnung.
Die gemeinsame Darstellung eines Wechselergebnisses bräuchte eine weitere
fachliche Definition für Kosten, Währungen und Zeitpunkte.

[FT-011](ADR-S11-001-POST-TRADE-OBSERVATION-IDENTITY-AND-LIFECYCLE.md)
erlaubt nach tatsächlichem Vollausstieg höchstens eine persönlich gestartete
Nachbeobachtung pro Ausgangstrade. Sie hängt weder vom Kauf noch von der
Verknüpfung ab. Der wirksame Vollverkauf setzt die Beobachtungsgrenze.
[Erst spätere verfügbare Handelstage](ADR-S11-002-OBSERVATION-START-AND-UNDERLYING-LISTING-RESOLUTION.md)
der festgelegten Basiswertnotierung zählen bis 20 EOD-Beobachtungen.
Bei Korrektur auf Restbestand ist die Fortsetzung zu sperren und A erneut
zu überwachen. Die Historie bleibt vorhanden. Bei erneutem Vollausstieg
die vorhandene Beobachtung fachlich neu prüfen, keine zweite erzeugen.
[Relevante Änderungen](ADR-S11-005-UPSTREAM-CORRECTIONS-STALENESS-AND-FINALIZATION.md)
lassen einen finalisierten Review als veraltet erkennen. FT-012 darf die
persönliche Begründung getrennt reflektieren, aber die Wechselabsicht nicht
als tatsächlichen Verkaufsgrund unterstellen.

## Synthetische Abnahme

| Belegfall | Erwartung |
|---|---|
| A gekauft 10 × 2 EUR, verkauft 4 × 2,50 EUR. B gekauft 7 × 3 USD. | A bleibt mit 6 Stück, 12 EUR Restkosten und 2 EUR realisiertem Brutto offen. B führt 7 Stück und 21 USD. Keine Nachbeobachtung. |
| SELL A nachweislich auf 10 Stück korrigiert | A schließt am Verkaufstag mit 5 EUR Brutto. Nur ein expliziter Start gelingt. B bleibt unverändert offen. Historischer Vier-Stück-Beleg bleibt erhalten. |
| Korrektur des Vollverkaufs auf 8 Stück | 2 Stück A und 4 EUR Restkosten, keine neue Startberechtigung. Der bisherige Wechsel bedürfte erneuter Bestätigung. |
| Auf den Originalbelegen 1,20 EUR und 0,50 USD Gebühr | Getrennt nachweisbar am jeweiligen Beleg. Kein Abzug im Bruttobericht und keine Währungsübertragung. |
| Nur SELL oder nur BUY, Storno des irrtümlichen Kaufs | Keine Paarung. Nur der jeweils wirksame Bestand entscheidet über Überwachung und Nachbeobachtung. |
| Doppelte Zuordnung, aufgeteilter Einzelbeleg, falsches Produkt, widerrufene Beziehung | Keine weitere bestätigte Zuordnung oder Buchung. Fehlende Zuordnung darf eine Korrektur beim Ausführungsdienst nicht verhindern. |

[Sechs synthetische Domänenfälle](../../tests/unit/backend/features/trade_position/test_product_change_contract.py)
und der [PostgreSQL-Test mit zwei gebundenen Plänen](../../tests/integration/backend/test_bound_plan_purchase_postgres.py)
prüfen vorhandene Ausführungs-, Projektions- und Beobachtungsfunktionen.
Beziehungsrevisionen, konkurrierende Bestätigungen und ein eigener
Gebührenspeicher sind hier fachliche Prüffälle für eine mögliche spätere
Umsetzung. Es gibt keinen produktiven Wechselbefehl.
