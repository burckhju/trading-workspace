const explanations = {
  VALID_AT_EXECUTION: 'Die Planversion war bei der Ausführung freigegeben.',
  APPROVAL_MISSING: 'Für diese Planversion fehlt der Freigabebeleg.',
  HISTORY_CONFLICT: 'Die Freigabehistorie ist unvollständig oder widersprüchlich.',
  BEFORE_APPROVAL: 'Der Kauf lag vor der Freigabe.',
  ORDER_UNPROVEN: 'Bei gleicher Zeitangabe ist die Reihenfolge ungeklärt.',
  AFTER_SUPERSESSION: 'Diese Planversion war beim Kauf bereits abgelöst.',
  ENTRY_EXPIRED: 'Das Zeitfenster für den geplanten Einstieg war abgelaufen.',
  DATE_ONLY: 'Zum Kauf ist nur der Tag belegt.',
  TIME_UNKNOWN: 'Die Ausführungszeit ist unbekannt.',
};

export type PurchaseTiming = keyof typeof explanations;

export function purchaseTimingLabel(value?: PurchaseTiming | null): string {
  if (value === 'VALID_AT_EXECUTION') return explanations[value];
  const reason = value ? explanations[value] : null;
  return reason ? `Planbezug ungeklärt. ${reason}` : 'Planbezug zeitlich ungeklärt.';
}
