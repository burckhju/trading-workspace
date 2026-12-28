import { MarketApiError } from '../../features/market/services/http';

const fieldLabels: Record<string, string> = {
  thesis: 'Handelsidee und Begründung',
  'entry.currency': 'Einstiegswährung',
  'entry.price': 'Einstiegspreis',
  'entry.price_from': 'Preis von',
  'entry.price_to': 'Preis bis',
  'invalidation.stop_price': 'Technischer Stop',
  'invalidation.invalidation_rule': 'Invalidierungsregel',
  'risk_assumptions.thesis_risk': 'Risikoannahme',
  quantity: 'Menge',
  price_per_unit: 'Preis je Einheit',
  isin: 'ISIN',
  wkn: 'WKN',
  strike: 'Basispreis / Strike',
  ratio: 'Bezugsverhältnis',
  maturity_date: 'Fälligkeit',
  display_name: 'Produktname',
  underlying_id: 'Basiswert',
  warrant_id: 'Optionsschein',
  'initial_listing.quotation_currency_code': 'Handelswährung',
  'initial_listing.trading_venue_id': 'Handelsplatz',
};

const exactMessages: Record<string, string> = {
  'LONG stop price must be below entry validation price':
    'Der Stop muss unter dem vergleichbaren Einstiegspreis liegen.',
  'LONG targets must be above entry validation price':
    'Die Ziele müssen über dem vergleichbaren Einstiegspreis liegen.',
  'LONG targets must be strictly increasing': 'Die Kursziele müssen aufsteigend eingegeben werden.',
  'entry range start must not exceed end': 'Der Einstiegspreis „von“ darf nicht über „bis“ liegen.',
  'SELL quantity exceeds current open quantity':
    'Die verkaufte Stückzahl übersteigt den damaligen Bestand. Bitte Menge und Ausführungsdatum prüfen.',
  'SELL execution requires prior open quantity':
    'Vor diesem Verkauf liegt kein offener Bestand vor. Bitte das Ausführungsdatum prüfen.',
  'The API could not be reached.':
    'Die Antwort fehlt. Bitte zuerst den aktuellen Stand prüfen und den Vorgang nur unverändert wiederholen.',
  'Field required': 'Pflichtfeld fehlt.',
  'Input should be a valid decimal': 'Bitte eine gültige Dezimalzahl eingeben.',
  'Input should be a valid integer': 'Bitte eine ganze Zahl eingeben.',
};

/** Display validated API detail messages, without exposing raw request values or context. */
export function describeFormError(error: Error): string {
  const title = exactMessages[error.message] ?? error.message;
  if (!(error instanceof MarketApiError) || error.status !== 422) return title;
  const details = error.response.details.flatMap((detail) => {
    if (!detail || typeof detail.message !== 'string' || !detail.message.trim()) return [];
    const key = typeof detail.field === 'string' ? detail.field.replace(/^body\./u, '') : '';
    const target = /^targets\.(\d+)\.price$/u.exec(key);
    const label = target ? `Kursziel ${Number(target[1]) + 1}` : (fieldLabels[key] ?? key);
    const message = exactMessages[detail.message] ?? detail.message;
    return [label ? `${label}: ${message}` : message];
  });
  const heading = title === 'The request is invalid.' ? 'Bitte die Eingaben korrigieren.' : title;
  return [...new Set([heading, ...details])].join('\n');
}
