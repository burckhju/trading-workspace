const labels: Record<string, string> = {
  NO_CONFIRMED_SAVED_QUOTE_SOURCE: 'Eine bestätigte, gespeicherte Kursquelle fehlt.',
  REVIEW_BID_MISSING: 'Die Quelle liefert keinen verwendbaren Geldkurs.',
  REVIEW_BID_INVALID: 'Der gelieferte Geldkurs ist nicht verwendbar.',
  REVIEW_QUOTE_REFRESH_FAILED: 'Der letzte Kursabruf ist fehlgeschlagen.',
  REVIEW_PRICE_SUPPLY_INTERRUPTED: 'Die Kursversorgung ist unterbrochen.',
  PRODUCT_REVIEW_DOCUMENT_MISSING: 'Das produktgebundene Basisinformationsblatt fehlt.',
  PRODUCT_REVIEW_UNIT_UNPROVEN: 'Die Preiseinheit je Optionsschein ist nicht belegt.',
  LISTING_UNIT_EVIDENCE_MISSING: 'Der ergänzende Preiseinheitenbeleg für diese Notierung fehlt.',
  REVIEW_CURRENT_PRODUCT_UNIT_MISSING: 'Ein verwendbarer Beleg der aktuellen Preiseinheit fehlt.',
  REVIEW_CURRENT_PRODUCT_UNIT_BINDING_MISMATCH:
    'Die Zuordnung des aktuellen Einheitenbelegs zum Optionsschein ist nicht bestätigt.',
  REVIEW_CURRENT_PRODUCT_UNIT_CURRENCY_MISMATCH:
    'Preiseinheit und Währung lassen sich für den Vergleich nicht bestätigen.',
  PRODUCT_SCALE_BUY_CURRENCY_MISMATCH:
    'Für Kauf und Produkteinheit ist keine übereinstimmende Währung belegt.',
  REVIEW_REFERENCE_MARKET_BINDING_MISSING: 'Der Referenzmarkt des Basiswerts ist nicht belegt.',
  REVIEW_REFERENCE_CALENDAR_NOT_COVERED:
    'Für den Referenzmarkt liegt keine passende Kalenderabdeckung vor.',
  REVIEW_REFERENCE_CALENDAR_MISSING: 'Der benötigte Originalkalender ist nicht gespeichert.',
  REVIEW_DELAYED_BID_TOO_OLD:
    'Der verzögerte Geldkurs überschreitet die Altersgrenze des Einstandsvergleichs.',
  PRODUCT_PRICE_SCALE_EVIDENCE_MISSING: 'Ein ausreichender Produktmaßstabsbeleg fehlt.',
  SESSION_EVIDENCE_MISSING: 'Geeignete Kalenderbelege für die Basiswertsitzungen fehlen.',
  SESSION_BINDING_MISSING: 'Die Bindung an den Basiswertkalender fehlt.',
  SESSION_DAYS_MISSING: 'Der Kalender deckt die erforderlichen Sitzungen nicht ab.',
  EXECUTION_CURRENCY_UNQUALIFIED: 'Die historische Ausführungswährung ist nicht belegt.',
  EXECUTION_BID_CURRENCY_MISMATCH:
    'Ausführungswährung und Geldkurswährung widersprechen sich; der Vergleich ist gesperrt.',
  REVIEW_PRODUCT_SCALE_OWNER_MISMATCH:
    'Produktmaßstab und wirtschaftliche Kaufbasis passen nicht zusammen; der Vergleich ist gesperrt.',
  PRODUCT_SCALE_INDICATION_BINDING_MISMATCH:
    'Produktmaßstab und Kursquelle passen nicht zusammen; der Vergleich ist gesperrt.',
  REVIEW_SOURCE_STATUS_CONFLICT:
    'Die Statusbeobachtungen widersprechen sich; der Vergleich ist gesperrt.',
  REVIEW_LATER_NEGATIVE_STATUS_OBSERVED:
    'Nach dem Kurs wurde ein negativer Marktstatus beobachtet; der Vergleich ist gesperrt.',
  REVIEW_NEGATIVE_STATUS_RECEIVED_AFTER_INDICATION:
    'Nach der Indikation wurde ein negativer Marktstatus empfangen; der Vergleich ist gesperrt.',
  REVIEW_RECOVERY_EVIDENCE_WEAKER:
    'Der spätere Kurs hat eine schwächere Belegqualität und beendet den bestehenden Verlusthinweis nicht.',
  REVIEW_RECOVERY_SOURCE_NOT_COMPARABLE:
    'Die spätere Kursquelle ist für eine Entwarnung nicht vergleichbar. Der Verlusthinweis bleibt offen.',
  REVIEW_TWENTIETH_SESSION_NOT_COMPLETED:
    'Die 20. Basiswertsitzung war zum ausgewiesenen Zeitbezug noch nicht abgeschlossen.',
  INDICATIVE_BID_BELOW_GROSS_ENTRY:
    'Der indikative Geldkurs liegt unter dem persönlichen Bruttoeinstand.',
  INDICATIVE_BID_AT_OR_ABOVE_GROSS_ENTRY:
    'Der indikative Geldkurs erreicht oder überschreitet den persönlichen Bruttoeinstand.',
  POSITION_CLOSED_OR_CANCELLED: 'Die Position ist geschlossen oder storniert.',
};

export function indicativeReasonLabel(reason: string): string {
  return Object.hasOwn(labels, reason) ? labels[reason] : `Gemeldete Voraussetzung: ${reason}`;
}
