# PB-014/015 · Ein Plan für einen Optionsschein

Stand 28.12.2026 auf [Main 99a35b85](https://github.com/burckhju/trading-workspace/commit/99a35b853eb66d1b36b9d83b896e7e8e78080dd6).
Die Klarstellung im bestehenden Weg ändert nur die Darstellung.
Der folgende Vorschlag für mehrere Produkte ist zur Entscheidung offen.

## Was heute wann feststeht

| Zeitpunkt | Fachliche Bindung und Wirkung |
|---|---|
| Anlage | Seit [09.12.](../releases/V1.5.63-TRADEPLAN-OPTIONSSCHEIN.md) muss der Nutzer für den aktiven manuellen Basiswert oder die konkrete Kandidatenbewertung einen Schein aus demselben Workspace und für denselben Basiswert bestimmen. Die ISIN hilft beim Abgleich mit dem Beleg. Technischer Schlüssel ist die interne `warrant_id`, auch wenn ein Stammdatensatz keine ISIN ausweist. Name, WKN und Basiswert allein reichen für eine Zuordnung nicht aus. |
| Entwurf | [FT-007](../features/FT-007_TRADEPLAN.md) hält Ursprung und Schein über alle Versionen fest. Die Version enthält LONG-These, Einstieg mit Währung und Preis, Spanne oder Auslöser, Stop oder begründete Invalidierungsregel, mindestens ein geordnetes Ziel und Risikoannahme. Ein neuer Entwurf erbt keine Auswahl aus einer anderen Version. |
| Freigabe | Für jeden numerischen Stop und jedes Ziel werden Instrument, Kursbezug und Währung geprüft. Eine Änderung nach Freigabe erzeugt mit Begründung eine neue Version. Der noch offene Änderungsentwurf verdrängt die bestehende Freigabe nicht. Ein anderer Optionsschein benötigt einen eigenen Plan. |
| Optionale Prüfung | [FT-008](../../backend/app/features/product_selection/service/application.py) fragt für eine freigegebene Version [genau den gebundenen Schein](../../backend/app/features/product_selection/service/repositories.py) ab. Fehlende wirksame Bedingungen oder eine fehlende Notierung ergeben ausgewiesene Auslassungen. Zwei Notierungen können zwei Prüfungsergebnisse für dieselbe Produkt-ID erzeugen. Das ist kein Nachweis einer Marktabdeckung. |
| Persönliche Auswahl | Eine Wahl bleibt an Lauf, konkrete Bewertung, Bedingungsversion und Notierung gebunden. Ausgeschlossene Produkte sind gesperrt. Eine nicht beurteilbare Bewertung verlangt für die Ausnahme eine explizite Begründung. Die Wahl ändert ihre Qualifikation nicht. Abweichende historische Belege bleiben lesbar. |
| Tatsächlicher Kauf | Beim [direkten Plankauf](../releases/V1.5.68-BOUND-PURCHASE-AND-UNDERLYING.md) prüft der Dienst unter Sperre Plan, Version, Freigabebeleg und erwartete Produkt-ID. Der Trade erhält `WORKSPACE_PLAN` ohne erfundene Auswahl. Bei bestätigter Auswahl bleibt `WORKSPACE_SELECTION` erhalten. Nur die Ausführung liefert Menge, Preis, Zeitpunkt bzw. Datum und bestätigte Währung. Eine eindeutig belegte Notierungswährung ist ein änderbarer Vorschlag. |
| Überwachung und Rückblick | [Monitoring](../../backend/app/features/position_monitoring/service/subjects.py) gleicht Trade, Position, Produkt, Basiswert und gebundene Planversion ab. Bestätigte Managementwerte und ihre Preisachsen haben Vorrang. Ein Kandidatenscore liefert weder Produkt noch Grenzwert. [FT-011](../../backend/app/features/post_trade/application/read_adapters.py) kann aus einer Auswahl die historische Bedingungsversion lesen. Ohne Bewertung bleiben deren ID und Fälligkeit in diesem Lesepfad unbekannt. |

Für Altpläne hat Migration `20261209_0064` nur eindeutige, über die Historie
konsistente Zuordnungen übernommen. Bei Konflikten bleibt die Kauferfassung
gesperrt. Die Anzeige trennt deshalb fehlende Bindung, fehlenden Auswahlbeleg
und tatsächlich erfassten Kauf. Der Lauf zählt unterschiedliche Produkt- und
Notierungs-IDs aus den gespeicherten Prüfungen, einschließlich der nicht
beurteilbaren. Auslassungen stehen separat. Die Anzahl ist keine Zahl
geeigneter Produkte.

## Welche Alternativen sich tatsächlich finden lassen

Im vorhandenen FT-004-Katalog lassen sich nach Workspace, eindeutiger
Basiswert-ID und Familie weitere gespeicherte Optionsscheine identifizieren.
Die allgemeine [Universumsbildung](../../backend/app/features/product_selection/service/universe.py)
kann sie verarbeiten. Der aktuelle FT-008-Aufruf beschränkt die Eingabe
auf die Planbindung. Für ein weiteres bekanntes Produkt kann die
[Originalprüfung zu einer exakten ISIN](../../backend/app/features/product/service/onboarding_sources.py)
bereits zugelassene Dokumente und Notierungswege prüfen. Ein Dokumenttreffer
belegt weder alle Alternativen eines Emittenten noch deren Handelbarkeit.
Die Entwürfe [#421](https://github.com/burckhju/trading-workspace/pull/421)
zu Eingaben und [#422](https://github.com/burckhju/trading-workspace/pull/422)
zu zusätzlichen Originalpfaden wurden getrennt betrachtet. Ihre Änderungen
und neue Datenzugänge werden hier nicht vorausgesetzt. Ohne belegte Rechte,
Abdeckung und Kursqualität ist keine externe Gesamtsuche qualifiziert.

## Entscheidungsvorschlag für eine spätere Erweiterung

**Empfehlung zur Freigabe** ist ein optionaler neutraler Vorentwurf vor dem
gebundenen Plan mit einem begrenzten, dokumentierten Vergleich eigener
Katalogprodukte. Der heutige direkte Plan bleibt verfügbar. Separate
Einzelpläne je Alternative sind schon möglich, erfordern aber mehrfach
gepflegte Annahmen und dokumentieren keinen gemeinsamen Auswahlzeitpunkt.
Eine nachträglich veränderbare Produkt-ID im bestehenden Plan würde frühere
Freigaben, Käufe und Preisachsen mehrdeutig machen.

1. FT-007 hält je Vorentwurf eine unveränderliche Version mit Basiswert,
   Ursprung, These, Einstiegsannahmen und Risiko fest. Nur eindeutig
   basiswertbezogene Regeln sind vor der Produktwahl möglich. Dieser Zustand
   ist weder freigabefähig für einen Kauf noch als Position überwachbar.
2. FT-008 friert zum Entscheidungszeitpunkt Katalogumfang, Quellrechte,
   Dokumentrevisionen, Produkt-IDs, ISIN, gültige Bedingungen, Notierungen,
   Modellversion, geprüfte und ausgelassene Zeilen samt Gründen ein. Eine
   neue Datenlage verlangt einen neuen Lauf. Bei weniger als zwei fachlich
   vergleichbaren Produkten bleibt es eine Einzelprüfung oder Datenlücke.
3. Der Nutzer wählt ausdrücklich eine konkrete Alternative und begründet
   die Entscheidung. Keine Vorbelegung des ersten Treffers. Ein zweiter
   Handelsplatz erzeugt keine zweite Produktalternative. Ein späterer
   Verkaufsort wird erst bei tatsächlichem Verkauf in der Bank-App gewählt.
4. Eine neue, gebundene Planidentität verweist auf Vorentwurf, Lauf und Wahl.
   Erst nach Prüfung sämtlicher Preisachsen und persönlicher Freigabe kann
   FT-009 die konkrete Version übernehmen. Die Bestätigung verweist auf
   die damals gültigen Bedingungen. Überwachung und Rückblick behalten
   genau diese Herkunft. Eine tatsächliche externe Ausführung bleibt auch
   bei abweichender Wahl über ihren eigenen Buchungsweg dokumentierbar.
5. Die Migration wäre rein ergänzend mit eigenem Vorentwurfsstatus,
   Pflichtreferenzen für neue Übergaben, identischem Ergebnis bei
   Wiederholung und Sperre konkurrierender Bestätigungen. Bestehende
   `warrant_id = null` bleibt ein ungeklärter Altfall. Kein Rückfüllen
   und keine Änderung früherer Versionen. Bei Rücknahme nur neue Entwürfe
   und Übergaben sperren, vorhandene Auswahlen und Käufe lesbar lassen.

### Kriterien und negative Abnahmefälle

| Zu prüfen | Verhalten bei Gegenbeispiel |
|---|---|
| Eindeutige Identität, gleiche Basiswertachse, bestätigte Produktfamilie und passende Richtung | Fremder Workspace, anderer Basiswert oder abweichende Produkt-ID sperren die Übernahme. LONG allein legt keine Optionsrichtung fest. |
| Gültiges Original mit Emittent, Ausübung, Strike samt Währung, Bezugsverhältnis, Preismaßstab, Restlaufzeit und belegten Fristen | Überlappende Bedingungen, fehlende Einheiten oder ungeklärte Fristen bleiben als Konflikt oder Lücke sichtbar. |
| Zeitlich vergleichbare Geld-/Briefkurse je Notierung mit Quelle, Zeit, Qualität und Währung, Spread absolut und relativ zur Mitte | Falsche Währung, fehlende Seite, veralteter Kurs oder ungeklärtes FX verhindern den betroffenen Vergleich. Kein Nullwert und kein Punktabzug. Keine Zusage einer Ausführung. |
| Auswahlbeleg, unveränderte Freigabe und sichere Übernahme | Fremde Version, veralteter Lauf, zwischenzeitliche Änderung oder konkurrierender Bestätigungsversuch erfordern erneute Prüfung. Keine automatische Umbindung. |

Die Kriterien sollen nebeneinander stehen. Ein numerischer Produktscore
würde ein eigenes Ziel, Gewichtungen, Validierung und eine Freigabe
erfordern. Ein Kandidatenscore bleibt davon unabhängig. Die Erweiterung
kostet einen zusätzlichen Entscheidungsschritt und verlangt historische
Belegpflege. Sie lässt die bisherige Pflichtbindung und alle Altbestände
unberührt. Keine neue Struktur oder Bewertung wurde aktiviert.

Die [Backendfälle](../../tests/unit/backend/features/product_selection/test_application.py)
und [Browserfälle](../../tests/e2e/product-selection-confirmation-capture.spec.ts)
prüfen den bestehenden Pfad. Die Tabellenfälle für den Vorentwurf sind erst
nach einer Freigabe auf einer eigenen Implementierung abzunehmen.
