# Telegram: kurze Warnung und täglicher Depotstatus

## Drei getrennte Aussagen

1. Ein fachlicher Stop-/Ziel-/B04-Hinweis beruht weiter ausschließlich auf dem
   bestehenden qualifizierten Regelpfad. Die neue Nachricht nennt Optionsschein
   (Name, WKN, ISIN), Regelbezug (BID des Scheins oder Tief/Hoch des Basiswerts),
   beobachteten Preis, persönliche Schwelle, Währung, Quelle und belegte
   Quellzeit. Eine unbekannte Quellzeit bleibt unbekannt; Abruf- oder
   Erkennungszeit werden nicht zum Original-BID-Zeitpunkt erklärt. Quellenverzug
   und indikative Bewertung bleiben sichtbar. Die Aktion ist ausschließlich
   **Kurs in der Bank-App prüfen**, keine automatische Order oder Änderung.
2. Produktfrist, indikative Verlustprüfung und fehlende Daten haben getrennte
   Überschriften. Ein fehlender Kurs, eine planmäßige Börsenpause oder ein
   veralteter Referenzwert ist kein Stop-/Zielsignal. Vorhandene Prüfhistorie,
   Regelereignisse, ausstehende/zugestellte Meldungen und Zustellversuche werden
   weder neu geschrieben noch gelöscht. Ein wiederholter Abruf erzeugt nicht
   schon deshalb ein neues fachliches Ereignis.
3. Der separate Tagesstatus nennt **Anzahl offener Positionen, vorhandene
   Bewertungswerte, vollständig geprüfte Stop- UND Zielregeln, teilweise
   geprüfte und nicht belegte Regeln, belegtes Kursalter, offene Datenhinweise**.
   18/18 mit Wert und 9/18 mit vollständiger Regelprüfung sind verschiedene
   Größen. Eine erfolgreich geprüfte Stop-Regel bei fehlender Zielprüfung ist
   nur teilweise geprüft. Der Status nutzt denselben passiven Lesepfad und
   dieselben aktuellen, identitäts- und zeitvalidierten Regelzusammenfassungen
   wie das Depot, nicht die bloße Zahl der Kursquellen oder zuletzt ausgeführten
   Netzwerkabfragen. Ein bekannter planmäßiger Handelsschluss wird getrennt
   von Datenlücken gruppiert; keine pauschale Entwarnung.
4. Jede offene Depotposition erhält eine Zeile zur Tagesbewegung. Der Preis-
   prozentwert und bei EUR die absolute Preisänderung **je Stück** beruhen auf
   zwei tatsächlich gespeicherten Beobachtungen des identischen Produkts,
   Preisart, Währung, Quellen-/Listingidentität und Quellzeit. Bei gettex BID
   werden ausschließlich die zwei tatsächlich gespeicherten, erfolgreich
   gescannten Schlussdateien der aktuellen und vorigen Sitzung verglichen
   (exakte Dateinamen, MIC, SHA-256, UTC-Fenster, beidseitige Quote, WKN/ISIN
   und Listing-/Mappingidentität). Eine bei Schluss+900 Sekunden folgerichtig
   veraltete Quote (STALE, z.B. 901 Sekunden seit Original-BID) kann in diesem
   isolierten historischen Vergleich indikativ nutzbar sein; Stop/Ziel bleiben
   gesperrt. Fehlt einer Datei der gespeicherte Originalnachweis, ist der
   Tagesvergleich nicht belegbar. Es wird keine Schlussdatei zusätzlich abgerufen. Bei Sparcero/XSTU sind nur dieselbe Preisart (letzter gespeicherter
   Umsatz oder historischer Schluss-Referenzkurs), derselbe MIC und die mit den
   vorhandenen importierten XSTU-Originalkalendern belegten Sitzungstage
   zulässig. Keine Mischung aus BID/Umsatz, neue Währung, Ersatznotierung,
   veralteter Retention-only-Kopie oder Vergleich mit Einstand. Ein früherer
   Umsatz innerhalb der Sitzung bleibt eine Preisindikation, kein offizieller
   Schlusskurs und keine volle Tagesrendite. Bei fehlender Originalzeit, fehlendem
   Vergleichstag, Konflikt, abgeschnittener Historie oder noch nicht unterstützter
   Quelle steht für genau diese Zeile **Tagesänderung nicht belegbar**. Die
   übrigen Positionszeilen gehen nicht verloren. Andere MICs/Emittenten und
   Leeway benötigen gesonderte belegte Historie-/Kalenderanbindung; aus einer
   sichtbaren Depotbewertung wird kein Vergleich erfunden. Keine wirtschaftliche
   G/V-Aussage aus geänderten Stückzahlen; keine Währungsumrechnung oder Summe.

## Tagesstatus: bewusst einmal am Abend

- 22:45 Uhr Europe/Berlin ist der **Status-Stichtag**, nicht ein allgemeiner
  Börsenschluss. Nur innerhalb eines belegten gettex-Zertifikate-Handelstags
  aus dem vorhandenen datierten Kalender; kein Wochenende/Feiertag, keine
  geratenen zukünftigen Kalenderjahre und kein Nachholen am nächsten Tag.
  Frühe gettex-Schlusszeit am 30.12.2026 (14:00) und normaler Schluss (22:00)
  werden separat angegeben. Stuttgart und US-Börsen haben ggf. andere Zeiten.
  Die passive Lesung erzwingt keinen Schlusskurs, keinen EODHD-Import und keine
  Quote. Der Status erklärt ausdrücklich, dass heutige Schlussabrufe und
  Basiswert-Tagesimporte ausstehen können. Der Kalender ist kein Beleg einer
  individuellen Verkaufsfrist oder offenen Handelsphase.
- Opt-in ist **standardmäßig aus**, auch wenn bestehende Warnungen über
  Telegram aktiviert sind. In einer verwalteten Linux-Installation mit dem
  bereits konfigurierten Bot/Chat braucht es weder neuen Token noch Compose-
  Änderung. Nach tatsächlich installiertem Release kann der Eigentümer lokal
  und bewusst aktivieren oder zurückziehen (kein Testversand):

  ```bash
  python3 "$HOME/Boerse/trading-workspace-app/scripts/configure-telegram-status-linux.py" --enable
  # Prüfung ohne Versand oder Änderung:
  python3 "$HOME/Boerse/trading-workspace-app/scripts/configure-telegram-status-linux.py"
  # Freigabe zurückziehen:
  python3 "$HOME/Boerse/trading-workspace-app/scripts/configure-telegram-status-linux.py" --disable
  ```

  Eine private `.telegram-daily-status`-Freigabedatei im vorhandenen lesenden
  Marktdaten-Bind wird vor einem neuen Status und unmittelbar vor der
  Zustellung kontrolliert. Nicht verwaltete Installationen können alternativ
  `TRADING_WORKSPACE_NOTIFICATION__TELEGRAM__DAILY_STATUS_ENABLED=true` explizit
  der Backend-Umgebung geben; das Deaktivieren einer Datei setzt diese
  zusätzliche Umgebungsfreigabe nicht zurück.
- Eigenständige Tabelle `daily_telegram_status` (Workspace, Berliner Datum,
  stabiler Zielschlüssel `telegram_default`) enthält den einmal festgelegten
  Text, Stichtag, tatsächlichen Lesestand, Anspruch vor externem Aufruf und
  Ergebnis. Keine erfundene Alert-ID. Gleichzeitige Worker und Neustarts
  können denselben Tag nicht erneut beanspruchen. Der Status ist nicht
  handelsentscheidend; bei Fehler, Absturz oder unsicherer Telegram-Antwort
  wird **nicht erneut gesendet**, weil der erste Aufruf schon angekommen sein
  könnte. `CLAIMED` heißt nur Versandanspruch gespeichert, Ergebnis offen;
  `ACCEPTED` heißt Telegram hat eine echte Nachrichten-ID bestätigt (nicht
  gelesen oder quittiert); `REJECTED` heißt eindeutig abgelehnt;
  `UNCONFIRMED` heißt unsicher. Lange Texte werden vor dem Anspruch deterministisch
  in vollständig erhaltene Zeilen/Payloads innerhalb 4096 UTF-16-Codeeinheiten
  zerlegt. Jeder Teil erhält einen eigenen persistenten Versandanspruch und
  Ergebnis/Telegram-ID innerhalb desselben Tagesdatensatzes. Nach dem ersten
  nicht bestätigten Teil werden spätere Teile nicht versucht und entsprechend
  markiert; `PARTIAL` benennt bestätigte und fehlende Teile, niemals vollständige
  Zustellung. Ein Opt-out zwischen Anspruch und Versand ist
  `CANCELLED`. Die tatsächlichen Versandzustände sind von fachlichen Episoden
  getrennt. Bestehende kritische Meldungen behalten ihre bisherige Retry-Logik.
- Vorschau und letzter Tagesstatus sind lokal lesend, ohne Bot- oder
  Kursabruf; die Vorschau enthält nur den vom Eigentümer gewünschten Depot-/Preisstatus, keine Einstandskosten, Mengen, Trade-/Positions-IDs, API-Schlüssel oder Chat-ID:

  ```bash
  curl -fsS http://localhost:8000/api/v1/operational-workspace/telegram-status-preview
  curl -fsS http://localhost:8000/api/v1/operational-workspace/telegram-status-delivery
  ```

## Noch offen: Routing von Warnungen und Datenlücken

Diese Stufe macht Meldungen verständlicher und liefert den konsolidierten
Tagesstatus **zusätzlich**. Sie ändert keine fachlichen Warnschwellen oder
bestehende Alert-/Outbox-Episoden. Insbesondere werden vorhandene einzelne
Datenlücken-Hinweise noch nicht automatisch vom Telegram-Versand ausgeschlossen.
Der gewünschte nächste Schritt ist die gemeinsame Abnahme mit P0 #432:

- Kritischer, belegter Stop/Ziel-/Fristhinweis sofort, einmal je fachlicher
  Episode; bei Datenlücken keine erfundene Entwarnung oder Regelauflösung.
- Nur neuer wesentlicher Verlust einer zuvor nachgewiesenen Regelabdeckung
  (nicht planmäßige Handelsunterbrechung) bzw. belegte Wiederherstellung erzeugt
  einen zusammengefassten orangefarbenen Statuswechsel. Zustandsübergang und
  Zielschlüssel atomar persistieren; unbekannter Zustand nach Neustart ist
  keine Wiederherstellung. Unveränderte Datenlücken nur im Tagesstatus.
- Erst nach nachgewiesener Tagesstatus-Verfügbarkeit und bewusster Routing-
  Freigabe Einzel-Datenlücken auf den Status umstellen. Pending/zugestellte
  Alt-Nachrichten, Quittierungen und spätere Transportergebnisse bleiben als
  Historie. Kein Löschen/Umhängen, keine erneute Fachmeldung nur wegen Retry.
- Tests: unbekannte/fehlende Kurszeit, beide Kursachsen, Stop/Ziel gleichzeitig,
  18/18 bewertet aber nur 9/18 vollständig geprüft (weitere nur teilweise),
  positive/negative/Null-Tagesänderung, fehlende oder widersprüchliche historische
  Quelle/Währung/Preisart/Sitzung, alte Retention; vollständige UTF-16-Teilung,
  normaler/verkürzter Schluss, Marktunterbrechung, Tagesimport ausstehend,
  Opt-out, Neustart, Zeitüberschreitung und bestätigte API-ID ohne Nutzerquittung.

Die eigenständige Migration `20261230_0071` hängt am veröffentlichten
Vorgänger `20261228_0069` (v1.5.92). Die separate, noch nicht veröffentlichte
Nummer 0070 anderer Entwürfe gehört nicht zu diesem Release. Der Release hat
genau einen Head; kein zusätzliches Schema und keine Leeway-Abhängigkeit.
P0 und etwaige weitere Provider-Entwürfe sind erst danach auf den tatsächlichen
veröffentlichten Head umzubinden. Vor einer Rückmigration mit bereits
gespeicherten Statusversand-Nachweisen zuerst den Tagesstatus deaktivieren,
die Nachweise erhalten und einen Wiederherstellungspfad separat prüfen: Die
Migration verweigert das Löschen vorhandener Versandhistorie.
