# Vom Instrument zur Nachbereitung

## Bestandsaufnahme vor den Änderungen · 28.12.2026

Ausgangspunkt ist Main `bfc86329f08d6b4bd85e394e526272c471132dd5`, zugleich Tag
`v1.5.84` nach #418. Der ältere GitHub-Release `v1.0.0-product-selection`
ist für den installierbaren Stand nicht maßgeblich. Offene Arbeiten sind
[#419](https://github.com/burckhju/trading-workspace/pull/419) (Originalkalender 2027),
[#420](https://github.com/burckhju/trading-workspace/pull/420) (erster Kurs und Diagnose)
und der separate Forschungsentwurf #197. Hier werden weder Kalenderdaten noch
Providerjobs oder Releases dieser PRs vorweggenommen.

Der gemeldete Bestand mit 18 Bewertungen, 0 von 36 geprüften Regeln und 73 Hinweisen
ist ein Ausgangsbefund des Nutzers. Er ist kein lokal reproduzierter Live-Test.
Gemäß [Prozessmodell](../domain/TRADING_PROCESS_MODEL.md),
[Buchungsvertrag](../trade-capture-safety.md), [Preisbezug](../monitoring-price-basis.md)
und [Bewertungsregeln](positions-table.md) bleiben Produktauswahl, Schwellen,
Freigaben, tatsächliche Ausführungen und Nachbereitung in der Hand des Nutzers.
Die folgende Matrix beschreibt das Ziel vor dem ersten Produktdiff.

| Ansicht | Ist und entbehrliche Eingabe | Automatisch nutzbar | Soll für den Nutzer | Verbleibender Nachweis |
|---|---|---|---|---|
| Instrument und Stammdaten | ISIN-Vorschau und separate Suche, WKN führt nicht direkt zur Buchung | Exakter Bestand, vorhandene Dokument- und Zuordnungsvorschau | Eine Kennung, Treffer und nächste Aktion | Kein Raten bei mehrdeutiger WKN, fehlendem Original oder Widerspruch |
| Tradeplan | Produktbindung vorhanden, manuelle Währungswahl trotz eindeutiger Notierung möglich | Basiswert, eindeutige Währung, Preisbasis des Scheins | Instrument übernehmen, Planannahmen und Freigabe bewusst festlegen | Abweichender Bezug bleibt auswählbar, Freigabe bleibt ausdrücklich |
| Erst- und Nachkauf | Produktübergabe aus Plan vorhanden, Direkteinstieg und Zusatzfelder verstreut | Gebundenes Produkt, Datums- und Währungsvorschlag | Datum, Stück und Preis prüfen, weitere Angaben aufklappen | Ausführung laut Bank korrigierbar, keine Übernahme eines Plankurses als Kauf |
| Überwachung | Neue Schwellen fragen zweimal Instrument und Währung ab | Eindeutige Produktbindung je Regel | Standardmäßig nur Stop und Ziel eingeben | Unbestätigte Altbindungen nicht umdeuten, keine Änderung bestehender Werte |
| Produkttermine | Wahl des Ausstiegslistings als Voraussetzung für gemeinsame Auswertung, kein Pflichtfeld der Kauf-API | Bestätigtes Produktende, separate letzte Handelstage je Handelsplatz | Nächster Termin und belegter Platz, frühester Vergleich nur zur Orientierung | Kalender und Originale je Aussage, keine allgemeine Verkaufsfrist oder Brokerzeit |
| Depot | Große Tabelle mit Quellen, keine direkte Kurszahl, Regelwerte und Termine verstreut | Gespeicherte Bewertung, Regelprüfung und Terminnachweise | Kompakte Zeile mit Stück, Einstand, Bewertung, G/V, Stop, Ziel, Termin und höchstens einer Handlung | Währungsqualifikation, Zeit und passende Regelidentität, keine Prüfung aus Umsatzkursen |
| Jetzt prüfen | Verwaltung, Alarme, Zustell- und Datenprobleme als einzelne Karten | Trade, Ursache und aktuelle offene Fakten | Handlungen priorisieren und Datenversorgung zusammenfassen | Offene Alarme und Historie erhalten, neue Daten nur nach fachlicher Bestätigung berücksichtigen |
| Details und Diagnose | Diagnosebereich vorhanden, technische Angaben auch im Alltag | Belege, Zeitstempel, Prüfgründe und Abrufstand | Herkunft, technische Ursachen und Lösungswege auf Anfrage | Keine neue Providerabfrage durch Lesen, keine erfundenen Folgeabrufe |
| Verkauf | Restmenge und Währungsvorschlag vorhanden, vorzeitige Platzwahl am Produkt | Position, Buchungsbeleg und historischer Ausführungsnachweis | Tatsächliche Teil- oder Vollausführung erfassen, Platz nur aus Buchung | Keine Ausführung aus einem Kursplatz ableiten, Bestandsdaten erhalten |
| Nachbereitung | Vollabschluss, Bruttoergebnis, Nachbeobachtung und Journal bestehen | Planversion, Buchungen und Kursverlauf | Bestehende Übergänge und Rückwege erhalten | Persönliche Bewertung, keine automatische Handelsentscheidung |
