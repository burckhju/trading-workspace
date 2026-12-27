const evidence = new Map<string, string>([
  [
    'JPMORGAN_DISCOVERY_PERMISSION_REQUIRED',
    'Für neue JPMorgan-Kurswege fehlt die Freigabe für automatische Abrufe und Speicherung. Die Website-Zustimmung reicht dafür nicht aus.',
  ],
  [
    'ISSUER_RENDER_TERMS_REQUIRED',
    'Der Emittent verlangt die Annahme von Bedingungen. Eine Freigabe für automatische Abrufe und Speicherung ist damit nicht belegt.',
  ],
  [
    'ISSUER_RENDERER_THROTTLED',
    'Die lokale Emittentensuche pausiert nach einem früheren Versuch. Es gab keinen neuen Abruf.',
  ],
  [
    'ACTIVE_UNAMBIGUOUS_QUOTE_CURRENCY_REQUIRED',
    'Die Handelswährung fehlt oder ist nicht eindeutig. Bitte die aktiven Notierungen prüfen.',
  ],
  [
    'VONTOBEL_ACTIVE_LISTING_REQUIRED',
    'Für Vontobel fehlt eine aktive Notierung mit gültiger Handelswährung.',
  ],
  [
    'VONTOBEL_AMBIGUOUS_LISTING',
    'Mehrere Notierungen in derselben Währung passen zu Vontobel. Keine automatische Auswahl.',
  ],
  [
    'VONTOBEL_IDENTITY_CONFLICT',
    'Die Vontobel-Produktdaten widersprechen der gespeicherten Zuordnung.',
  ],
  [
    'GETTEX_DELAYED_AUTHENTICATION_REQUIRED',
    'gettex verlangt eine Anmeldung (HTTP 401). Weitere Abrufe pausieren.',
  ],
  [
    'GETTEX_DELAYED_ACCESS_FORBIDDEN',
    'gettex verweigert den Zugriff (HTTP 403). Die Notierung bleibt ungeklärt.',
  ],
  [
    'GETTEX_DELAYED_UPSTREAM_UNAVAILABLE',
    'gettex meldet eine Dienststörung. Die Abrufe für beide Handelsplätze pausieren.',
  ],
  ['GETTEX_DELAYED_TIMEOUT', 'Die Antwort von gettex blieb innerhalb der Wartezeit aus.'],
  ['GETTEX_DELAYED_NETWORK_ERROR', 'Die Verbindung zu gettex ist fehlgeschlagen.'],
  ['GETTEX_DELAYED_RATE_LIMITED', 'gettex begrenzt die Abrufe (HTTP 429).'],
  [
    'GETTEX_DELAYED_REQUEST_THROTTLED',
    'Die gettex-Prüfung wartet auf das Ende der Fehlerpause. Es gab keinen neuen Abruf.',
  ],
  [
    'GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE',
    'Der Handel ruht. Der letzte Geldkurs dient nur zur Bewertung.',
  ],
]);

/** Explain transport evidence without inferring a listing or a data licence. */
export function quoteSourceReason(reason: string | null | undefined): string | null {
  if (!reason) return null;
  const known = evidence.get(reason);
  if (known) return known;
  const provider = /^(VONTOBEL|STUTTGART)_(.+)$/.exec(reason);
  if (!provider) return null;
  const name = provider[1] === 'VONTOBEL' ? 'Vontobel' : 'Stuttgart';
  const code = provider[2];
  const explanations: Record<string, string> = {
    HTTP_401: 'verlangt eine Anmeldung. Der Zugang muss geprüft werden.',
    HTTP_403:
      'verweigert den Zugriff. Daraus folgen weder eine fehlende Notierung noch eine Aussage über den Datenvertrag.',
    HTTP_404:
      'liefert die angefragte Ressource nicht. Eine fehlende Notierung ist damit nicht bewiesen.',
    HTTP_429: 'begrenzt die Abrufe. Die anbieterweite Wartefrist wird eingehalten.',
    REQUEST_THROTTLED:
      'pausiert nach einem vorherigen Fehler. Während der Wartefrist erfolgt kein neuer HTTP-Abruf.',
    TRANSPORT_ERROR:
      'ist über den eingerichteten Zugang derzeit nicht erreichbar. Eine spätere Prüfung ist eingeplant.',
  };
  const explanation = explanations[code];
  if (explanation) return `${name} ${explanation}`;
  if (/^HTTP_5\d{2}$/.test(code)) {
    return `${name} meldet eine Dienststörung. Die anbieterweite Fehlerpause wird eingehalten.`;
  }
  return null;
}
