import { describe, expect, it } from 'vitest';

import { quoteSourceReason } from './quoteSourceReasons';

describe('provider transport evidence', () => {
  it.each([
    ['ISSUER_RENDER_TERMS_REQUIRED', 'Speicherung'],
    ['JPMORGAN_DISCOVERY_PERMISSION_REQUIRED', 'Freigabe'],
    ['ISSUER_RENDERER_THROTTLED', 'keinen neuen Abruf'],
    ['ACTIVE_UNAMBIGUOUS_QUOTE_CURRENCY_REQUIRED', 'Handelswährung'],
    ['VONTOBEL_ACTIVE_LISTING_REQUIRED', 'aktive Notierung'],
    ['VONTOBEL_AMBIGUOUS_LISTING', 'Keine automatische Auswahl'],
    ['GETTEX_DELAYED_ACCESS_FORBIDDEN', 'HTTP 403'],
    ['GETTEX_DELAYED_AUTHENTICATION_REQUIRED', 'HTTP 401'],
    ['GETTEX_DELAYED_REQUEST_THROTTLED', 'keinen neuen Abruf'],
    ['GETTEX_DELAYED_RATE_LIMITED', 'HTTP 429'],
    ['GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE', 'nur zur Bewertung'],
  ])('explains %s without guessing missing evidence', (code, message) => {
    expect(quoteSourceReason(code)).toContain(message);
  });

  it.each(['VONTOBEL', 'STUTTGART'])(
    'distinguishes each %s failure from coverage and local waiting',
    (provider) => {
      expect(quoteSourceReason(`${provider}_HTTP_401`)).toContain('Anmeldung');
      expect(quoteSourceReason(`${provider}_HTTP_403`)).toContain('weder eine fehlende Notierung');
      expect(quoteSourceReason(`${provider}_HTTP_403`)).toContain('Datenvertrag');
      expect(quoteSourceReason(`${provider}_HTTP_404`)).toContain('nicht bewiesen');
      expect(quoteSourceReason(`${provider}_HTTP_429`)).toContain('begrenzt die Abrufe');
      expect(quoteSourceReason(`${provider}_HTTP_503`)).toContain('Dienststörung');
      expect(quoteSourceReason(`${provider}_HTTP_502`)).toContain('Dienststörung');
      expect(quoteSourceReason(`${provider}_REQUEST_THROTTLED`)).toContain('kein neuer HTTP-Abruf');
      expect(quoteSourceReason(`${provider}_TRANSPORT_ERROR`)).toContain('nicht erreichbar');
    },
  );

  it('does not interpret unknown evidence as a provider or permission decision', () => {
    for (const reason of [null, undefined, 'NO_QUOTE', 'VONTOBEL_UNKNOWN', 'STUTTGART_HTTP_200']) {
      expect(quoteSourceReason(reason)).toBeNull();
    }
  });
});
