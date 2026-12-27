import { describe, expect, it } from 'vitest';

import { quoteSourceReason } from './quoteSourceReasons';

describe('provider transport evidence', () => {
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
