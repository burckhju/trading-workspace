/** Explain transport evidence without inferring a listing or a data licence. */
export function quoteSourceReason(reason: string | null | undefined): string | null {
  if (!reason) return null;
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
