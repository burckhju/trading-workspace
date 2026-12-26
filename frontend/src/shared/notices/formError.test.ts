import { expect, it } from 'vitest';
import { MarketApiError } from '../../features/market/services/http';
import { describeFormError } from './formError';

it('shows field-level details instead of the generic request error, without raw request context', () => {
  const error = new MarketApiError(422, {
    code: 'REQUEST_VALIDATION_ERROR',
    message: 'The request is invalid.',
    timestamp: '2026-01-01',
    details: [
      {
        field: 'body.invalidation.stop_price',
        message: 'Input should be a valid decimal',
        context: { value: 'private' },
      },
      { field: 'body.targets.1.price', message: 'Field required', context: null },
    ],
  });
  expect(describeFormError(error)).toBe(
    'Bitte die Eingaben korrigieren.\nTechnischer Stop: Bitte eine gültige Dezimalzahl eingeben.\nKursziel 2: Pflichtfeld fehlt.',
  );
});

it('preserves non-validation errors and translates an exact domain validation message', () => {
  expect(describeFormError(new Error('Unbekannter Fehler'))).toBe('Unbekannter Fehler');
  expect(describeFormError(new Error('LONG targets must be strictly increasing'))).toBe(
    'Die Kursziele müssen aufsteigend eingegeben werden.',
  );
});
