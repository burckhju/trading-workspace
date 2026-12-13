import { onboardingPreview } from '../test/onboardingFixture';
import { warrantOnboardingClient } from './onboarding';
import { warrantReadClient } from './readClient';

describe('warrant onboarding HTTP contract', () => {
  it('prepares exact ISIN or import identity and sends only the reviewed fingerprint to confirmation', async () => {
    const fetch = vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
      Promise.resolve(
        new Response(JSON.stringify(onboardingPreview()), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      ),
    );
    const signal = new AbortController().signal;
    await warrantOnboardingClient.prepare({ isin: 'DE000SYN0013' }, signal);
    await warrantOnboardingClient.prepare({ import_row_id: 'row-1' }, signal);
    await warrantOnboardingClient.review('proposal-1', 'basis-1', { strike: '105' }, signal);
    await warrantOnboardingClient.confirm('proposal-1', 'basis-2');
    await warrantOnboardingClient.get('proposal-1', signal);
    expect(fetch.mock.calls.map(([url]) => url)).toEqual([
      'http://localhost:8000/api/v1/warrants/proposals',
      'http://localhost:8000/api/v1/warrants/proposals',
      'http://localhost:8000/api/v1/warrants/proposals/proposal-1/review',
      'http://localhost:8000/api/v1/warrants/proposals/proposal-1/confirm',
      'http://localhost:8000/api/v1/warrants/proposals/proposal-1',
    ]);
    const bodies = fetch.mock.calls.slice(0, 4).map(([, request]) => {
      if (typeof request?.body !== 'string') throw new TypeError('Expected JSON body');
      return JSON.parse(request.body) as unknown;
    });
    expect(bodies).toEqual([
      { isin: 'DE000SYN0013' },
      { import_row_id: 'row-1' },
      { expected_fingerprint: 'basis-1', decisions: { strike: '105' } },
      { expected_fingerprint: 'basis-2' },
    ]);
    expect(fetch.mock.calls[4][1]?.method).toBe('GET');
    expect(fetch.mock.calls[0][1]?.signal).toBe(signal);
  });

  it('exposes only read operations to product-bound consumers', async () => {
    const fetch = vi
      .spyOn(globalThis, 'fetch')
      .mockImplementation(() =>
        Promise.resolve(
          new Response('[]', { status: 200, headers: { 'Content-Type': 'application/json' } }),
        ),
      );
    await warrantReadClient.get('product-1');
    await warrantReadClient.terms('product-1');
    await warrantReadClient.listings('product-1');
    expect(Object.keys(warrantReadClient)).toEqual(['get', 'terms', 'listings']);
    expect(fetch.mock.calls.every(([, options]) => options?.method === 'GET')).toBe(true);
  });
});
