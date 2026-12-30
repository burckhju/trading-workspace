# P0-Abgleich, 30.12.2026 – Entwurf

> Historischer Prüfstand von #432: Die dort unveröffentlichte Migration 0070
> wurde im späteren gemeinsamen Kandidaten auf 0072 hinter 0071 umnummeriert.
> Der gemeinsame Entwurf ist nicht veröffentlicht. Der nachfolgende Text
> beschreibt die ursprüngliche eigenständige Prüfung.

## Basis und fachliche Abgrenzung

- Main `e07d9d050e24843b6af275be12424068303ae84e` (v1.5.92) und Prüfentwurf
  `fa2a4ed1e5c69c27fbbb4d0a6dc40c7c10002c64` (Basis v1.5.88) werden ohne
  Änderung der veröffentlichten Version zusammengeführt. Der Prüfentwurf bleibt
  ein eigenständiger Draft auf Main; kein Release, keine Installation.
- Acht Inhaltskonflikte: gemeinsamer Approval-Window-Reader, Parser v7 und
  zugehörige Dokumentation/Reparse-Tests, zeitbegrenzte Diagrammlinien und
  Schließzeit-Tests bleiben auf Main-Stand. Die zusätzliche P0-Prüfung der
  wirksamen, zeitabhängigen Stop-/Zielbindung sowie der neuen Reaktions-Tabelle
  bleibt im PostgreSQL-Kauftest erhalten. Bereits übernommene Kalender-,
  Produktdokument- und Planzeit-Änderungen werden nicht doppelt eingespielt.
- EODHD-Budget-/Retry-Semantik, die gettex-Schlussdatei, separater Aktienreferenzpfad
  und Diagnoseausgabe bleiben erhalten. Die P0-Änderung für alte/fehlgeschlagene
  Kursabrufe verhindert, dass das bloße Weiteranzeigen des letzten Erfolgs den
  Abrufjob als neue erfolgreiche Beschaffung ausweist. Die Regelprüfung bleibt
  auf geeignete Original-BID-Zeit und bestätigten Handelsstatus angewiesen.
- Migration 0070 (`alert_reactions`) liegt allein auf 0069. Der unabhängige
  Telegram-Entwurf #437 verwendet 0071 auf 0069. Erst nach tatsächlicher
  Freigabe und Übernahme eines Entwurfs ist die noch unveröffentlichte zweite
  Migration auf den veröffentlichten Kopf umzuhängen, einschließlich erneuter
  Prüfung der erwarteten Schemaversionen und Wiederherstellung. Es darf keine
  parallelen Alembic-Heads oder doppelten Release-Tags geben.

## Prüfnachweis und Grenzen

Die synthetische Zweijob-Prüfung ergänzt die bereits vorhandenen echten
Retained-Store-/Regelpreis-Tests: ein späterer gettex-Fund eines neuen Produkts
und dessen eigener Geld-/Briefkurs lassen den fehlgeschlagenen Abruf des anderen
Produkts mit unveränderter Originalzeit und regulärer Retry-Grenze bestehen. Der
synthetische Erfolg ist keine produktive Kursverschaffung oder Bestätigung einer
Regelquelle. Der gebundene Regelpreis wird separat mit echtem SQLite-Roundtrip,
regelmäßigen Versuchen und neuer Originalbeobachtung geprüft; bloßer HTTP-Erfolg
oder erneute Cache-Zeit genügt nicht.

Lokale statische Prüfungen (Ruff, Black, mypy), ein Alembic-Head und die
gezielten synthetischen Testgruppen sind Bestandteil der Reconciliation. Der
vollständige GitHub-Test auf dem neuen Commit ist erneut erforderlich. Der alte
grüne Lauf bezieht sich ausschließlich auf die alte Basis.

Es wird kein privater PC-Bestand, kein Anbieterzugang und kein tatsächlicher
Telegram-Versand behauptet. Insbesondere KID-Identität, richtiger Referenzmarkt,
Originalzeit und Börsenkalender der echten Produkte, zulässige Anbieterrechte,
Geldkursdeckung, gedruckte Datumsrollen und reale Laufzeitdiagnosen bleiben
entsprechend dem jeweiligen Belegstand offen. Eine Auswahl des tatsächlich
verwendeten Verkaufsplatzes vor dem Verkauf wird nicht verlangt; sie wird nicht
fingiert, auch wenn dadurch eine handelsplatzbezogene Frist nicht berechenbar ist.
