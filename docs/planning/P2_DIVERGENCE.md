# PB-020 · Richtungsunterschied und modellgestützte Prüfung

**Entscheidungsvorlage vom 28.12.2026** auf
[99a35b85](https://github.com/burckhju/trading-workspace/commit/99a35b853eb66d1b36b9d83b896e7e8e78080dd6).
Keine Modellfamilie ist für Divergenzhinweise im Betrieb freigegeben.
Bei fehlenden Eingängen gilt **nicht beurteilbar** (`NOT_EVALUABLE`).
Es gibt keine neue Aktivierung, Warnschwelle, Order oder Änderung von Stop und Ziel.

## Was bereits vorhanden ist

- [SYNCHRONOUS_PRODUCT_COMPARISON_V1](../../backend/app/features/analysis/domain/product_comparison.py)
  verlangt mindestens zwei zeitgleiche Produkt-/Basiswertpaare, aufsteigende
  Originalzeiten, unveränderte Identität, Bedingungen, Bezugsverhältnis und
  Preisbasis. Es beschreibt die Bewegung von Geld zu Geld oder optional die
  indikative Mitte. Bei CALL mit steigendem bzw. PUT mit fallendem Basiswert und
  fallendem Optionsschein setzt es `descriptive_divergence`. Ein Betrag in
  Prozent oder ein Richtungsgegensatz belegt keine Fehlbewertung.
- [PersistedRiskInputReader](../../backend/app/features/position_monitoring/service/risk_inputs.py)
  liefert Basiswert-Tagesdaten und eine gespeicherte Produktquote. Die
  synchronisierte Reihe bleibt leer. Der [Risikodienst](../../backend/app/features/position_monitoring/service/risk.py)
  meldet `PRODUCT_HISTORY_NOT_AVAILABLE` und `EOD_SESSION_CLOSE_INSTANT_UNVERIFIED`.
  [PositionRiskPanel](../../frontend/src/features/alert/components/PositionRiskPanel.tsx)
  trennt den Richtungsvergleich von einer nachgewiesenen Fehlbewertung.
  [Notierungen und EOD-Abdeckung](../releases/V1.5.81-WARRANT-LISTINGS-AND-QUOTE-EVIDENCE.md)
  und die [Quellenprüfung](../reviews/WARRANT_SOURCE_ACCESS_2026-12-27.md)
  belegen keine aktuelle synchrone Versorgung.
- [IV_READINESS_V2](../../backend/app/features/position_monitoring/service/iv_readiness.py)
  hält aktuelle Positions-IV und Greeks mangels qualifizierter Versorgung offen.
  Das [europäische Modelllabor](../../backend/app/features/analysis/domain/vanilla_iv.py)
  arbeitet mit ausdrücklichen Annahmen. Die [Produktbelege](../features/IV_DATA_EVIDENCE.md)
  können einzelne Bedingungen klären. Sie liefern keine fehlenden Kurs- oder
  Volatilitätsverläufe.

## Vorschlag für die fachliche Entscheidung

Zunächst nur die europäische Vanilla-Familie für eine **offline ausgewertete,
rein diagnostische Prüfung** untersuchen. Das nutzt das vorhandene Modell und
macht den Einfluss von Zeit und Volatilität nachvollziehbar. Der Preis ist die
geringe Abdeckung. Ein einfacher prozentualer Vergleich wäre breiter verfügbar,
würde aber normale Hebel-, Spread- und Zeitwerteffekte als Auffälligkeiten
erscheinen lassen. Der bisherige deskriptive Vergleich bleibt eigenständig.

| Familie | Entwurf und belegpflichtige Eingänge | Validierung vor eigener Freigabe |
| --- | --- | --- |
| Europäische klassische CALL/PUT | Modelllabor `BSM_CONTINUOUS_YIELD_ACT365_V1`, gleiche Währung ohne Quanto, Basispreis, exaktes Verfallsdatum samt Uhrzeit, Richtung, Bezugsverhältnis, Zins, kontinuierliche Dividendenrendite und unabhängige IV je Zeitpunkt. | Je Richtung unabhängige Referenzpreise, Kurs-, Laufzeit-, IV- und Spreadänderung sowie Grenz- und Lückenfälle. Kein automatischer Übergang von der Laborversion zur Diagnose. |
| Discount-/Cap-Produkte | Keine Modellversion freigegeben. Erst produktspezifische Auszahlung, Cap, eventuelle weitere Schwellen, Beobachtung, Fälligkeit, Abrechnung und Emittentenbedingungen festlegen. | Eigener Bezugsvertrag pro Auszahlungstyp, Prüfwerte unter, am und über dem Cap und bei abgelaufenen oder geänderten Bedingungen. |
| Knock-out-Produkte | Keine Modellversion freigegeben. Erforderlich sind u. a. Barriere samt Beobachtungszeiten und Referenzmarkt, Finanzierung, laufende Anpassungen, Bezugsverhältnis und Restwertregel. | Eigene Pfadtests vor, bei und nach Berührung, Kurslücke über der Barriere und fehlende Beobachtungsintervalle. Ein Tagesende belegt keinen vollständigen Pfad. |
| Andere Strukturen | Keine bestätigte Anforderung und kein erlaubter Rückgriff auf das Vanilla-Modell. | Erst eigene fachliche Definition, Quellen und unabhängige Prüffälle festlegen. |

### Eingänge je historischem Vergleich

1. Zwei im Voraus bestimmte Zeitpunkte mit belegter Verfügbarkeit am jeweiligen
   Wissensstichtag. Originalzeit von Geld, Brief und Basiswert separat mit
   Zeitzone, Empfangszeit, Quelle, Rechteumfang, Revision und unverändertem
   Beleg referenzieren. Für den ersten Versuch nur exakte Gleichzeitigkeit
   an beiden Punkten. Keine erfundene Zeittoleranz, nachträglich eingetroffene
   Beobachtung oder künstliche Fortschreibung.
2. Exaktes Produkt mit ISIN, Listing, Anbieter und gültiger Bedingungsversion
   gegen den bestätigten Basiswert und dessen Referenznotierung prüfen.
   Instrumente und Sitzungen müssen zum jeweiligen Zeitpunkt nachweislich
   offen sein. Marktpausen, veraltete, zurückbehaltene oder interpolierte Kurse,
   ungesicherte Zeitstempel und unvollständige Quellen sperren die Prüfung.
   Ein aktueller Abrufzeitpunkt ersetzt keine Zeit der Originalseite.
3. Geld und Brief endlich und positiv, Brief mindestens Geld. Belegter
   Bezugsmaßstab, Richtung, Währungen und Kontinuität über das gesamte Intervall.
   Bei Maßstabsänderung bleibt dieser erste Versuch gesperrt. Währungswechsel
   und Quanto benötigen einen eigenen validierten Vertrag für FX-Seite,
   Kursrichtung, Zeitpunkt und Herkunft. Fehlendes FX führt zur Sperre.
4. Modellinput je Zeitpunkt unabhängig belegen. Aus dem geprüften Endkurs
   selbst gewonnene IV wäre ein Zirkelschluss. Ohne IV, Quelle, Modell,
   Preisachse, Spread oder zeitliche Deckung ist keine Aussage zulässig.
   Grund und betroffene Quelle ausgeben. Die vorhandene Datenstruktur des
   rein deskriptiven Vergleichs enthält allein nicht alle diese Nachweise.

### Reproduzierbare Kontrollen im Test

Der [Test](../../tests/unit/backend/features/analysis/test_p2_divergence_contract.py)
fixiert zwei **synthetische** Beobachtungen am 14. und 15.09.2026 jeweils
um 11 Uhr UTC. Basis 100, Strike 100, Bezugsverhältnis 0,1, Restlaufzeit
90 bzw. 89 Tage, Zins 2 %, Dividendenrendite 1 %, IV 40 % bzw. 20 %,
gleiche Währung EUR. Das vorhandene Modell bewertet beide Zustände vollständig.
Dadurch gehen Richtung, effektive Hebelwirkung, Zeitwert und Volatilität
gemeinsam ein. Ein konstanter Hebel oder ein festes Delta wird nicht unterstellt.

| Fall | Basiswert | Geld / Brief zuerst | Geld / Brief später | Erwartete Kontrolle |
| --- | --- | --- | --- | --- |
| CALL | 100 → 101 | 0,80 / 0,81 | 0,45 / 0,46 | Richtungsgegensatz, durch das Modell erklärbar |
| PUT | 100 → 99 | 0,77 / 0,78 | 0,42 / 0,43 | Richtungsgegensatz, durch das Modell erklärbar |
| Kontrollabweichung je Richtung | wie oben | wie oben | 0,60 / 0,61 | Bewegungsintervalle disjunkt, Anlass zur Untersuchung im Test |
| Unsicherheit je Richtung | wie oben | wie oben | 0,40 / 0,61 | Breiter Spread lässt die erwartete Bewegung zu |

Die Bandbreite der beobachteten Preisänderung reicht von Geld Ende minus
Brief Anfang bis Brief Ende minus Geld Anfang. Der Test prüft, ob die
Modelländerung in diesem Intervall liegt. Die Trennung ist eine kontrollierte
Testbedingung. Ein tatsächlicher Hinweis bräuchte zusätzlich belegte
Modellunsicherheit, Tickgrößen, eine je Familie vorab festgelegte Toleranz
sowie unabhängige Kalibrierungs- und Validierungsdaten. Dafür gibt es keinen
freigegebenen Grenzwert. Der Test stoppt auch bei fehlenden Seiten, falscher
Notierung, Zeit-, Sitzungs-, Quellen-, FX- und Maßstabslücken. Er erhält den
bestehenden produktiven Status und liefert keine Live-Diagnose.

## Freigabe, Rückkehr und Datenbestand

Für jede Familie separat in [FT-013](../features/FT-013_CONTROLLED_MODEL_GOVERNANCE.md)
Modellschlüssel, unveränderliche Version mit Parametern, Gültigkeitsbeginn,
Quellversionen, Evidenz-IDs, Stichtag, Vergleichsgruppe, Ausschlüsse und
Prüfplan festhalten. Vor der Bewertung die Fälle und die Toleranz festlegen.
Je Familie getrennt Treffer, Fehlhinweise, nicht beurteilbare Fälle und
Abdeckung mit Nenner protokollieren. Korrekturen führen zu neuem Belegstand
und erneuter Prüfung. Frühere Zuordnungen bleiben bestehen.

Validierung und fachliche Genehmigung begründen noch keine Aktivierung.
Der [Aktivierungsdienst](../../backend/app/features/model/service/runtime_activation_service.py)
erlaubt eine dokumentierte Auswahl einer genehmigten Version und eine
erneute Auswahl einer früheren genehmigten Version für dasselbe Modell.
Für diesen neuen Verbraucher fehlen Einbindung und ein belegter Abschaltweg.
Vor Betrieb muss ein eigener Schalter den Verbraucher ohne vorherige Version
stilllegen können. Bei Ausfall der Evidenz bleibt die Diagnose gesperrt.
Eine Rückkehr darf nur auf eine weiterhin passende genehmigte Version erfolgen.
Akteur, Zeit, Anlass und Versionsbezug bleiben bei jeder Änderung prüfbar.
Bis zu diesen Entscheidungen werden keine Modelle registriert, keine privaten
Daten erhoben und keine Meldungen an die Handels- oder Zustellpfade übergeben.
