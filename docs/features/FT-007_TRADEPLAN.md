# FT-007 – TradePlan V1

## Status

Approved for Build – Sprint 6, 2026-08-11.

**UI-Fortschreibung 25.10.2026:** Der begrenzte Auftrag konsolidiert Ursprung,
zentrale Planansicht und den versionsgenauen FT-008-Einstieg sowie den vorhandenen
Approved-Amendment-Weg. [Umfang, Referenzfälle und Integrationsgrenzen](../implementation/TRADE_PLAN_SELECTION_CONTEXT.md).
Die folgenden historischen Fachregeln gelten weiter. Eine allgemeine
Inhaltsrevision bereits gespeicherter DRAFT-Versionen ist weiterhin ein eigener,
noch nicht implementierter Vertrags- und Backlogpunkt.

**Optionsscheinbindung ab 09.12.2026.** Bei der Anlage ist die interne `warrant_id`
Pflicht. Der gewählte Schein muss zum Workspace und zum Basiswert des manuellen
oder Candidate-Ursprungs gehören. Alle Versionen teilen diese Zuordnung.
Bestehende Pläne erhalten die ID nur bei eindeutigen, übereinstimmenden
gespeicherten Produktentscheidungen und zugehörigen Buchungen. Bei fehlender
oder widersprüchlicher Zuordnung bleibt der Altplan lesbar und die
Kauferfassung aus diesem Plan gesperrt.

## Nutzerproblem und Ziel

Der Benutzer benötigt zwischen Candidate Qualification beziehungsweise manueller Underlying-Auswahl und späterer Product Selection einen reproduzierbaren Planungsstand für den gewählten Optionsschein. FT-007 ermöglicht, einen TradePlan zu erstellen, fachlich zu prüfen, versioniert zu ändern und eine konkrete Version explizit freizugeben.

Trading Workspace trifft keine Handelsentscheidung. Entry, Stop, Invalidation, Targets, Risikoannahmen und Approval bleiben Benutzerentscheidungen; das System validiert ausschließlich Konsistenz und dokumentiert Provenance.

## Scope V1

- langlebige TradePlan-Identität mit Optionsscheinbezug;
- immutable TradePlanVersion-Snapshots;
- Ursprung aus konkreter CandidateEvaluation oder manuell gewähltem Underlying;
- LONG-only;
- Thesis;
- produktneutraler Entry;
- Stop und fachliche Invalidation;
- geordnete Targets;
- Plan-Risiko und transparente, nicht entscheidende Ableitungen;
- Lifecycle und explizites Approval;
- Amendment nach Approval als neue Version;
- Provenance, Audit, Persistence, REST API, Frontend und Tests.

## Non-Scope V1

Nicht Bestandteil sind Warrant-/Issuer-/Produktattribute, Produktauswahl, Warrant Scoring, automatische Position Size, Portfolio Risk, Order Quantity, Execution, Broker API, Position Management, SHORT Candidate Qualification und automatische Trade-Freigabe.

## Aggregate Ownership

FT-007 besitzt `TradePlan` und `TradePlanVersion`.

FT-007 referenziert, aber besitzt nicht:

- Workspace;
- Underlying und Optionsschein;
- Candidate;
- CandidateEvaluation;
- Analysis Runs / Market Context / Relative Strength;
- spätere Product Selection oder Execution Records.

## TradePlan Identity

`TradePlan` ist die langlebige fachliche Identität einer Planung innerhalb eines Workspace für einen konkreten Optionsschein und dessen Underlying.

Identity-Felder:

- `id`;
- `workspace_id`;
- `underlying_id`;
- `warrant_id` (bei ungeklärten Altplänen `null`);
- `origin_type` (`CANDIDATE_EVALUATION`, `MANUAL`);
- bei Candidate-Ursprung `candidate_id` und konkrete `candidate_evaluation_id`;
- `created_at`, `created_by`.

Der Ursprung wird nach Anlage nicht umgebogen. Ein manuell angelegter TradePlan wird nicht nachträglich Candidate-originated; ebenso wird eine konkrete CandidateEvaluation nie durch eine neuere ersetzt.

## TradePlanVersion

Jede fachliche Änderung erzeugt einen neuen immutable Snapshot mit monoton steigender Versionsnummer je TradePlan.

Versionierte Inhalte:

- `version`;
- `direction` (V1 ausschließlich `LONG`);
- `thesis`;
- `entry`;
- `invalidation`;
- `targets`;
- `risk_assumptions`;
- `status`;
- `change_reason` bei Amendment;
- `previous_version_id`;
- `created_at`, `created_by`.

Ein historischer Versions-Snapshot wird nicht fachlich überschrieben. Statusänderungen, die Historie erzeugen müssen, werden als neue Version beziehungsweise explizites Audit-/Approval-Ereignis dokumentiert.

## Origin und CandidateEvaluation-Handoff

### Candidate-originated

```text
Candidate
  → konkrete immutable CandidateEvaluation
  → TradePlan
  → TradePlanVersion
```

Voraussetzungen:

- Candidate und CandidateEvaluation gehören zum selben Workspace;
- Evaluation gehört zum Candidate;
- Candidate und Evaluation beziehen sich auf dasselbe Underlying wie der TradePlan;
- V1 akzeptiert nur LONG-kompatible CandidateEvaluationen;
- `READY_FOR_PLANNING` ist keine Approval-Voraussetzung auf Datenbankebene und kein automatisches Approval; die UI darf es als Prozesshinweis nutzen.

Spätere Re-Evaluationen verändern keine bestehende TradePlan-Referenz.

### Manual-originated

```text
Underlying
  → TradePlan
```

Candidate- und CandidateEvaluation-Referenzen sind leer. Der Benutzer wählt ein aktives, referenzierbares Underlying explizit aus.

## Direction V1

FT-007 V1 ist vollständig LONG-only, auch für manuell angelegte TradePlans. `direction` wird dennoch explizit als versioniertes Domainfeld gespeichert. SHORT wird erst mit eigener fachlicher Spezifikation und Validierungssemantik eingeführt und nicht durch Spiegelung von LONG-Regeln abgeleitet.

## Lifecycle

V1 verwendet folgende Zustände je fachlichem Versionsstand:

- `DRAFT` – noch nicht freigegebener Planungsstand; das Erstellungsformular ist vor
  Speicherung bearbeitbar. Für eine nachträgliche Inhaltsrevision eines bereits
  gespeicherten DRAFT besteht derzeit kein allgemeiner API-Vertrag;
- `READY_FOR_REVIEW` – alle Approval-Pflichtfelder sind vorhanden und der Benutzer hat Review angefordert;
- `APPROVED` – konkrete immutable Version explizit freigegeben;
- `ABANDONED` – Planung wird bewusst nicht weiterverfolgt;
- `SUPERSEDED` – historischer Approved-Stand, für den ein neuerer Approved-Stand desselben TradePlans existiert.

`REJECTED` ist V1 kein eigener TradePlan-Status. Ohne getrennte Reviewer-Rolle beschreibt `ABANDONED` die fachlich relevante negative Benutzerentscheidung eindeutiger.

### Zulässige Benutzeraktionen

```text
DRAFT → READY_FOR_REVIEW
DRAFT → ABANDONED
READY_FOR_REVIEW → DRAFT
READY_FOR_REVIEW → APPROVED
READY_FOR_REVIEW → ABANDONED
APPROVED → amendment → neue DRAFT-Version
neue DRAFT/READY_FOR_REVIEW → ABANDONED
```

Wenn eine Amendment-Version Approved wird, bleibt die vorherige Approval historisch erhalten und wird als `SUPERSEDED` sichtbar.

## Approval

Approval ist eine separate explizite Benutzeraktion für genau eine immutable TradePlanVersion.

Pflichtnachweis:

- `trade_plan_id`;
- `trade_plan_version_id` und Versionsnummer;
- Actor/Benutzer;
- Approval-Zeitpunkt;
- Request-/Correlation-Identität gemäß bestehendem Pattern;
- Audit Event.

Approval darf nicht aus Candidate-Status, Qualification, Analyseergebnis oder einer Berechnung automatisch entstehen.

Approval-Voraussetzungen V1:

- Version ist `READY_FOR_REVIEW`;
- Direction ist `LONG`;
- nichtleere Thesis;
- gültiger Entry;
- Stop oder fachliche Invalidation ist definiert;
- mindestens ein Target;
- Targets sind geordnet und fachlich oberhalb des relevanten Entry-Preisniveaus, soweit preisbasiert;
- Stop liegt bei preisbasierter LONG-Planung unter dem relevanten Entry-Niveau;
- alle Pflicht-Risikoannahmen sind vorhanden;
- Origin-Referenzen sind konsistent.

## Amendment nach Approval

Ein Approved-Snapshot wird nie editiert. Änderungen an Thesis, Entry, Stop/Invalidation, Targets oder Risikoannahmen erzeugen eine neue `DRAFT`-Version mit:

- `previous_version_id` auf den vorherigen Stand;
- verpflichtendem `change_reason` bei Ursprung aus einer Approved-Version;
- neuem Actor-/Zeitnachweis.

Die neue Version benötigt ein eigenes Approval. Ein späteres Product-Selection-Objekt referenziert die konkrete Approved-Version und verändert sie nicht.

### Bedienweg nach UI-Konsolidierung

„Neue Planversion erstellen“ bindet den vorbefüllten Editor an die ausdrücklich
ausgewählte APPROVED-Version. Gespeichert wird ausschließlich über
`POST /api/v1/trade-plans/{planId}/versions/{baseVersionId}/amendments` mit
`thesis`, `entry`, `invalidation`, allen `targets`, `risk_assumptions` und einem
nichtleeren `change_reason`. Hintergrundabfragen wechseln diese Basis nicht.

Anlage und Amendment verwenden dasselbe typisierte Inhaltsformular. Es bildet
PRICE, PRICE_RANGE und TRIGGER einschließlich Referenzpreis, Planwährung,
Gültigkeitszeitpunkt, sämtlichen Begründungen und Risikoangaben ab. Nicht
geänderte Decimalstrings, Nullwerte und optionale Inhalte bleiben erhalten.
Planwährung und tatsächliche Ausführungswährung bleiben getrennte Eingaben.

Nach erfolgreichem Amendment wird die neue DRAFT-Version in derselben zentralen
Ansicht geöffnet. Die frühere Version bleibt APPROVED und kann ausdrücklich für
eine Produktauswahl gewählt werden, solange der bestehende Backendvertrag sie
zulässt. Erst eine separate Freigabe der Folgeversion löst die vorherige Freigabe
ab. Run-, Produktentscheidungs- und Trade-Referenzen bleiben historisch gebunden.

## Entry-Modell V1

`EntryPlan` ist produktneutral und unterstützt:

- `PRICE` – einzelnes Underlying-Preisniveau;
- `PRICE_RANGE` – Unter- und Obergrenze;
- `TRIGGER` – textuell/strukturiert beschriebene fachliche Bedingung mit optionalem Referenzpreis.

Felder:

- `type`;
- `price` oder `price_from`/`price_to`;
- optional `trigger`;
- `currency` aus dem relevanten Underlying-/Listing-Kontext, nicht als Produktwährung;
- optional `valid_until`;
- optional `rationale`.

Keine Orderart, Stückzahl, Warrant-Preis oder Brokersemantik.

### Neuer Vorschlag UX1-B: editierbare Planwährung bei Candidate-Erstanlage

**Vertragsvorschlag vom 06.11.2026 für einen eigenen Draft-PR.** Diese Regel
war im geprüften Main `e4921d6e25b70baddb80d4eaaf61028bb055ad04` noch nicht
implementiert und wird nicht rückwirkend aus der bisherigen Plansemantik
abgeleitet. Quellenprüfung, öffentliche Lesegrenze und technische Qualifikation
stehen im [UX1-B-Nachweis](../implementation/UX1_B_PLAN_CURRENCY_SUGGESTION.md).

Ein neues, vollständig unberührtes Candidate-Planformular darf einmalig die
unveränderte Währung des vollständigen gespeicherten Underlying-Analysis-Snapshots
als sichtbaren, vollständig editierbaren Initialvorschlag erhalten. Dafür muss die
bereits geprüfte konkrete CandidateEvaluation **genau eine** UNDERLYING-Referenz
enthalten; diese muss ANALYSIS mit genauer ID, Run-Version und vorhandenen
Modellreferenzen bezeichnen. Mehrere UNDERLYING-Referenzen bleiben mehrdeutig,
auch wenn nur eine davon ANALYSIS ist. Die tatsächlich gelieferte Run-Antwort muss
an Analyse, Version, Underlying und Modellreferenzen passen. Alle gespeicherten
Snapshotzeilen müssen vollständig gelesen sein und denselben nichtleeren, nach
den bestehenden Verträgen gültigen Währungswert tragen. Kein latest-Ersatz,
aktuelles Primary-Listing, Produkt, Execution, Mehrheitsentscheid, Normalisieren
oder Umrechnen ersetzt diesen Nachweis. Historische Pins benötigen keine neue
Aktualitäts- oder Modellfreigabeprüfung.

Der erste echte Edit **irgendeines** Planinhalts sperrt automatische Übernahmen
für diese Formularinstanz dauerhaft, einschließlich Bearbeiten und anschließendem
Leeren. Ein leeres Währungsfeld allein berechtigt nicht zur Übernahme. Der
Initialvorschlag selbst setzt keinen Dirty-Zustand. Kontextwechsel erhalten die
bestehenden Dirty-/Busy-Guards und verwerfen alte Erfolge und Fehler zusätzlich
über Anfrage-/Formulargeneration und Abort, auch bei A→B→A.

Der Quellenread ist optional und getrennt vom erforderlichen Ursprungsread.
Fehlende, unvollständige, widersprüchliche, falsch gebundene oder nicht lesbare
Quellen ergeben keinen Vorschlag; bei gültigem Ursprung bleibt die manuelle
Anlage möglich. Es entstehen weder Pflichtbestätigung noch automatische
Wiederholung. Solange die Währung unverändert übernommen bleibt, darf ein lokaler
Hinweis die konkrete Analyseversion nennen. Die erste manuelle Währungsänderung
beendet diese Behauptung dauerhaft, auch bei späterer Rückkehr zum selben Code.
Ein gespeicherter Plan zeigt ausschließlich seinen gespeicherten Planwert; dieser
Schnitt speichert keine neue historische Übernahmeprovenienz.

Abweichende Planwährung, sämtliche Preise und Annahmen, bewusstes Speichern als
DRAFT und spätere explizite Freigabe bleiben Benutzerentscheidungen. Manueller
Ursprung, Amendments und gespeicherte Versionen behalten ihre bisherigen Inhalte
und Wege. FT-005/FT-006 besitzen weiterhin Referenz und immutable Quelle;
FT-007 besitzt Plansemantik und Freigabe, UX1 Vorbelegung und Entwurfsschutz.
Die historischen Ausführungswährungsresolver bleiben unverändert.

## Stop und Invalidation V1

`InvalidationPlan` trennt Preis-Stop und fachliche Invalidierung:

- optional `stop_price`;
- optional `invalidation_rule`;
- verpflichtende `rationale`, wenn nur eine fachliche Regel ohne Preis-Stop vorliegt.

Mindestens eine der beiden Varianten muss für Approval definiert sein. Keine automatische Ausführung.

## Targets V1

Ein TradePlan besitzt mindestens ein geordnetes Target.

`Target` enthält:

- `sequence` ab 1 ohne Lücken;
- `price`;
- optional `rationale`.

Teilverkaufsquoten und Ordermengen sind Non-Scope. Mehrere Targets dokumentieren lediglich fachliche Zielstufen.

## Risk Boundary

FT-007 speichert vom Benutzer gesetzte Planannahmen und darf transparente Ableitungen anzeigen, zum Beispiel Distanz zwischen Entry und Stop oder prozentuale Plan-Distanz.

```text
Plan Risk
≠ Position Sizing
≠ Portfolio Allocation
≠ Order Quantity
≠ Execution
```

V1 erzeugt keine Empfehlung, wie viel Kapital oder wie viele Stücke eingesetzt werden sollen.

## Provenance / Snapshot Policy

Für jede Version sind mindestens reproduzierbar:

- TradePlan-ID und Version;
- Origin;
- Underlying;
- Candidate und konkrete CandidateEvaluation, falls vorhanden;
- Versionseingaben;
- Actor;
- Zeitpunkte;
- Lifecycle-/Approval-Nachweis;
- `previous_version_id` und Änderungsgrund;
- Request-/Correlation-Information gemäß bestehender Audit-Infrastruktur.

FT-007 dupliziert keine Market-/Candidate-Berechnungen. Candidate-originated Provenance wird über die konkrete CandidateEvaluation transitiv nachvollziehbar; deren bereits gespeicherte Analyse-IDs und Modellversionen bleiben Source of Truth.

Stammdaten werden nur dort gesnapshottet, wo bestehende Repository-Konventionen dies zur historischen Darstellung verlangen. Fachliche IDs und immutable Bewertungs-/Versionsreferenzen haben Vorrang vor Kopien veränderlicher Objekte.

## Audit

Mindestens folgende Ereignisse sind fachlich relevant:

- `TRADE_PLAN_CREATED`;
- `TRADE_PLAN_VERSION_CREATED`;
- `TRADE_PLAN_READY_FOR_REVIEW`;
- `TRADE_PLAN_RETURNED_TO_DRAFT`;
- `TRADE_PLAN_APPROVED`;
- `TRADE_PLAN_ABANDONED`;
- `TRADE_PLAN_AMENDED`;
- `TRADE_PLAN_SUPERSEDED`.

Audit nutzt die vorhandene append-only Infrastruktur und zentrale Request Identity; keine parallele Audit-Lösung in FT-007.

## REST Contract – Zielbild

Der konkrete DTO-/Router-Schnitt wird in der Implementierungsunit gegen bestehende FastAPI-Patterns finalisiert. Zielbild:

- `POST /api/v1/trade-plans`;
- `GET /api/v1/trade-plans`;
- `GET /api/v1/trade-plans/{trade_plan_id}`;
- `GET /api/v1/trade-plans/{trade_plan_id}/versions`;
- `POST /api/v1/trade-plans/{trade_plan_id}/versions`;
- `POST /api/v1/trade-plans/{trade_plan_id}/versions/{version}/ready-for-review`;
- `POST /api/v1/trade-plans/{trade_plan_id}/versions/{version}/return-to-draft`;
- `POST /api/v1/trade-plans/{trade_plan_id}/versions/{version}/approve`;
- `POST /api/v1/trade-plans/{trade_plan_id}/versions/{version}/abandon`.

Commands müssen erwartete Version/Concurrency berücksichtigen und bestehende REST-Error-Konventionen verwenden.

## Frontend-Zielbild

FT-007 erhält eine eigene Feature-Grenze `frontend/src/features/trade_plan/` und verwendet vorhandene API-/Routing-/State-Patterns.

V1 benötigt mindestens:

- TradePlan-Liste;
- Create Flow: CandidateEvaluation oder Manual Underlying;
- Editor für DRAFT-Version;
- Versionshistorie;
- Review-/Approval-Ansicht;
- sichtbare Provenance bei Candidate-Ursprung;
- Amendment-Aktion von Approved;
- klare Kennzeichnung, dass keine Handelsentscheidung oder Order erfolgt.

### Aktueller begrenzter UI-Vertrag

- Der manuelle Ursprung wird einmal über Name, Ticker, ISIN oder WKN gewählt.
  Candidate-Ursprünge laden genau die übergebene gespeicherte Evaluation und
  prüfen ihre Zugehörigkeit. Technische IDs sind keine konkurrierenden Eingaben.
- `/trade-plans?trade_plan_id=…` bleibt bestehen; `trade_plan_version_id=…`
  öffnet einen genauen Versionsstand. Eine ausdrücklich fehlende Version wird
  als Fehler angezeigt und nicht durch den neuesten Stand ersetzt.
- Nach Plananlage und beim späteren Öffnen gilt dieselbe zentrale Planansicht.
  Ein vollständiges Anlageformular bleibt nicht als zweiter Planblock stehen.
- Die Versionsauswahl steuert Inhalt und zulässige Aktionen gemeinsam.
  Historie, Herkunft und technische Referenzen sind gezielt erreichbar.
- FT-008 bindet `trade_plan_id` und `trade_plan_version_id` gemeinsam. Der
  Auswahlschritt berücksichtigt weiterhin APPROVED-Versionen, wenn die neueste
  Version bereits DRAFT ist. Ein `run_id` öffnet den gespeicherten Run mit
  seinen ursprünglichen Referenzen; reine Navigation erzeugt keinen neuen Run.
- Die vorhandene Aktion READY_FOR_REVIEW → DRAFT ist eine Statusänderung.
  Sie stellt keinen fehlenden Inhaltsrevisionsvertrag bereit.

## Akzeptanzkriterien

1. Ein Benutzer kann einen LONG-TradePlan aus einem Underlying manuell anlegen.
2. Ein Benutzer kann einen LONG-TradePlan aus Candidate + konkreter CandidateEvaluation anlegen; die Referenz bleibt bei späterer Re-Evaluation unverändert.
3. Fachliche Änderungen erzeugen neue immutable Versionen; historische Versionen bleiben lesbar.
4. Eine Version kann nur bei erfüllten Pflichtvalidierungen `READY_FOR_REVIEW` werden.
5. Approval ist eine explizite Benutzeraktion und gilt nur für die konkrete Version.
6. Ein Approved-Snapshot kann nicht in-place geändert werden.
7. Amendment erzeugt eine neue DRAFT-Version mit Referenz auf den Vorgänger und Änderungsgrund.
8. Approval einer Amendment-Version lässt den früheren Approved-Stand historisch nachvollziehbar und als superseded erkennen.
9. FT-007 referenziert den Optionsschein über seine interne ID. Issuer, Leverage, Spread, Ratio, Expiry und Product Score gehören zur Produktdomäne.
10. FT-007 berechnet Candidate Qualification, Market Context oder Relative Strength nicht neu.
11. FT-007 erzeugt keine Position Size, Order Quantity oder Execution.
12. Audit und Provenance weisen Actor, Zeitpunkt, Version und Ursprung nachvollziehbar nach.
13. Concurrent/Stale Writes werden gemäß bestehender Optimistic-Concurrency-/REST-Konvention kontrolliert abgewiesen.
14. Backend-, API-, Persistence-, Frontend- und E2E-Tests decken Lifecycle, Versionierung, Approval, Amendment und Origin ab.

## Verbindliche ADRs

- ADR-S6-001 TradePlan Identity & Versioning;
- ADR-S6-002 TradePlan Origin & CandidateEvaluation Handoff;
- ADR-S6-003 TradePlan Lifecycle & Approval;
- ADR-S6-004 Amendment after Approval;
- ADR-S6-005 Risk / Position-Sizing Boundary;
- ADR-S6-006 Product Neutrality;
- ADR-S6-007 Provenance / Snapshot Policy;
- ADR-S6-008 LONG-only Scope.

<a id="historical-hebeltrader-source-preview"></a>
## Historische Hebeltrader-Quellenansicht — erhaltener Vorschauvertrag aus #187

**Stand 27.12.2026; noch nicht implementierter Restumfang.** Der alte
Implementierungsbranch `feat/hebeltrader-rules-v1` bei
`bad00a420f56994216ad1def6a580b00b0f5772f` bleibt als historische Quelle
erhalten. Seine Quellen-/Kalender-/Modellparallelpfade werden nicht übernommen.
Dieser Vertrag begrenzt die nächste sinnvolle Wiederverwendung des bestehenden
Learning-Owners; er erklärt weder die Vorschau noch eine Handelsregel für fertig.

**Benutzerergebnis und Owner:** Der Nutzer wählt eine bereits bestätigte
Hebeltrader-Ausgabe zum vorhandenen Basiswert. Die Ansicht zeigt die
unveränderten veröffentlichten Marken und deren Herkunft getrennt für
Basiswert und Optionsschein. Learning verantwortet Auswahl, exakte
Quellenversion und strukturierte Projektion; Trade Plan konsumiert einen
öffentlichen Readvertrag. Es gibt keinen direkten Learning-ORM-Zugriff aus
einem Trade-Plan-Router und keine zweite Import- oder Quellenablage.

Der heutige
[`HebeltraderSourceReader`](../../backend/app/features/learning/application/hebeltrader_source_reader.py)
prüft bereits Workspace, genaue Version, Produkt-/Basiswertidentität,
ACCEPTED/VALID-Import, angenommene Version, Datei-/Batch-/Hashbindung und
Übereinstimmung der strukturierten Originalherkunft. Seine bestehenden
Schutzbedingungen bleiben maßgeblich. Eine auswählbare Quellenliste und
eine Darstellung unvollständiger Originalfelder sind zusätzliche
Learning-Projektionen; sie dürfen nicht durch Abschwächen der bestehenden
Monitoring-Eignungsprüfung entstehen.

**Erhaltener Quellenvertrag:**

- Auswahl anhand vorhandener verständlicher Ausgaben-/Instrumentdaten;
  technische IDs, B, Puffer, Tickgröße, IV, Zins, FX, Kalenderlisten und
  erfundene Ersatzwerte werden nicht beim Nutzer abgefragt.
- Der Read bindet exakte Quellenversion, Workspace und Instrumente. Eine
  historisch explizit gewählte Version wird nicht durch `latest` ersetzt;
  ihre inzwischen erfolgte Ablösung bleibt sichtbar. Eine normale
  Auswahlliste darf nur tatsächlich bestätigte, entsprechend bezeichnete
  Quellen anbieten.
- Ausgabedatum und seine Datumspräzision, Versionsbezug, Dateiname,
  Dateiprüfwert und vorhandene Importherkunft bleiben nachvollziehbar.
  `DATE_ONLY` wird nicht zur erfundenen Intraday-Veröffentlichungszeit.
- Einstieg/Referenz, Stopps, Ziele, vorhandene GD50/GD200 und Währungen werden
  als Originalwerte auf getrennten Preisachsen gezeigt. Für GD-Werte braucht
  der Learning-Read eine additive, herkunftsgeprüfte Projektion; der heutige
  `SourcePriceMarks`-Vertrag liefert diese Werte noch nicht.
- Fehlende, nicht endliche oder widersprüchliche Werte erhalten einen
  konkreten Nichtverfügbarkeitsgrund. Eine unvollständige Quellenansicht
  erhält dadurch keine Monitoring-Eignung. Keine Marktpreis-, Tick-,
  Split-, FX- oder Kalenderannahme repariert die Originalquelle.
- Die Antwort enthält ausschließlich benötigte strukturierte Marken und
  Herkunft, keine Artikelvolltexte, PDFs, Brokerbelege oder privaten
  Rohdatenarchive. Ein Quellenfehler, Lesefehler, fehlende Berechtigung und
  eine tatsächlich leere Auswahl bleiben unterscheidbar.

**Erhaltene historische Rechenbedeutung:** Das alte
[`Levels.reward_risk`](https://github.com/burckhju/trading-workspace/blob/bad00a420f56994216ad1def6a580b00b0f5772f/backend/app/features/trade_plan/domain/hebeltrader.py)
definiert je belegter Preisachse das Quellen-CRV als
`(((T1 + T2) / 2) - E) / (E - S)`, mit den Originalwerten
`0 < S < E < T1 < T2`. Das ist ein 50/50-Bruttoszenario vor Kosten und
Slippage. `E` ist der veröffentlichte Referenzwert, kein aktueller
ausführbarer Ask. Es ist weder Erwartungswert noch Erfolgswahrscheinlichkeit
und bestätigt keine tatsächlich erfolgte Teilveräußerung.

Die bereits vorgeschlagene Diagnose `2*T1-T2` gegenüber GD200 bleibt
ausdrücklich eine getrennte Quellen-/Banddiagnose. Die alte relative
Abweichung `abs((2*T1-T2)-GD200)/GD200` und ihre damalige
Mehr-als-2-%-Kennzeichnung sind keine rekonstruierte Verlagsformel,
kein Zielkorrekturauftrag und nicht die B07-Einstiegsprüfung.
Fehlender GD200 sperrt nur diese Diagnose, nicht ein aus vollständig belegten
Originalmarken berechenbares Quellen-CRV. Originaleinheiten und
Umrechnungshinweise bleiben erhalten; eine mathematische Einheitsumrechnung
belegt keine historische Split- oder Produktskalenqualifikation.

**Abnahme des späteren kleinen Implementierungsschnitts:**

1. Zwei Quellen-/Instrumentachsen mit unterschiedlichen Währungen bleiben
   getrennt; die Berechnung verwendet ausschließlich die ausgewählte,
   bestätigte Version und geordnete endliche Originalmarken derselben Achse.
2. Fremder Workspace, falsches Produkt/Basiswert, unbestätigter Import,
   abweichende angenommene Version, veränderte Rohmarken und falsche
   Datei-/Batch-/Hashbindung geben weder fremde Daten noch ein nutzbares
   Quellen-CRV frei. Ein unbekannter Versionsbezug führt zu keinem
   automatischen Wechsel auf eine jüngere Empfehlung.
3. Fehlender GD200 lässt ein ansonsten berechenbares Quellen-CRV erhalten;
   fehlender Stop, ungeklärte Einheit, nicht endliche Zahl oder
   widersprüchliche Marken ergeben keine erfundene Zahl. Artikeltext wird
   auch in Fehlerantworten nicht ausgegeben.
4. Eine inzwischen abgelöste ausdrücklich gewählte historische Version
   bleibt mit ihrer Herkunft und Ablösung erkennbar. Ausgabedatum und
   Importzeit werden nicht als aktuelle Kurszeit ausgegeben.
5. Leere Auswahl, Readfehler, Seitenwechsel, Wechsel des Basiswerts oder der
   Ausgabe sowie verspätete Antworten zeigen keinen fremden oder veralteten
   Auswahlzustand. Die vorhandenen UI-Hinweis-/Readverträge werden verwendet.
6. Der Aufruf löst keine Providerabfrage, Persistenz-/Importänderung,
   Plananlage, Freigabe, Ausführung oder Meldung aus. Er gibt kein aktuelles
   `eligible`-Signal und keine Allokations-/Managementempfehlung aus.
   Der spätere Code benötigt eigene aktuelle Backend-/Frontend-/API- und
   gegebenenfalls Browsernachweise sowie die regulären CI-Gates seines Heads.

**Gesondert erhaltene Restanforderungen:** Aktuelle 50/50-Ask-CRV-/
Einstiegsvorschau, die separate B07-Grenzfallprüfung unter/bei/über 2 %,
belegte Zielhistorie, fundamentaler Review und explizite Planerzeugung
bleiben bei den vorhandenen Plan-/Learning-/Marktdatenownern offen.
Auch theoretische Call-Szenarien einschließlich des früheren FX-Umfangs
sind nicht durch diesen Read oder das vorhandene gleichwährungsgebundene
BSM-Modell erledigt. Die späte 0,5-Allokation des rekonstruierten Entwurfs
wird nicht in die bestätigte Positionsbaseline übernommen; B08 bleibt
ausgeschlossen. Beim Management bleiben Zieltreffer, Meldungsbekanntgabe
und tatsächlicher SELL verschiedene Tatsachen. Kalender, Schutzboden/B06
und vollständiger Meldungslebenszyklus folgen dem bestehenden
[Integrationsvertrag](HEBELTRADER_MONITORING_INTEGRATION_CONTRACT.md).

Der alte PR kann nach dauerhafter Integration dieser Anforderungssicherung
als technisch überholte Implementierungsform geschlossen werden. Der
Aufgabenstatus bleibt im [Product Backlog](../planning/PRODUCT_BACKLOG.md#pr-abgleich); eine Schließung ist kein
Implementierungs-, Quellenqualifikations-, Aktivierungs- oder Betriebsnachweis.
