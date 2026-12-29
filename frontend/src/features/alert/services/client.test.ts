import { afterEach, expect, it, vi } from 'vitest';
import { alertApiClient } from './client';

afterEach(() => vi.unstubAllGlobals());

it.each(['SEEN', 'DECLINED'] as const)('sends just the explicit %s event', async (kind) => {
  const receipt = { kind, recorded_at: '2026-10-18T10:00:00Z' };
  const request = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify(receipt)));
  vi.stubGlobal('fetch', request);
  expect(await alertApiClient.react('trade/1', 'alert/2', kind)).toEqual(receipt);
  expect(request).toHaveBeenCalledOnce();
  const [url, options] = request.mock.calls[0];
  expect(url).toContain('/api/v1/alerts/trades/trade%2F1/alert%2F2/reactions');
  expect(options?.method).toBe('POST');
  expect(options?.body).toBe(JSON.stringify({ kind }));
});

it.each([
  null,
  {},
  { kind: 'SEEN', recorded_at: 'unknown' },
  { kind: 'DECLINED', recorded_at: '2026-10-18T10:00:00Z' },
])('rejects missing or inconsistent confirmation', async (receipt) => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(receipt))));
  await expect(alertApiClient.react('trade', 'alert', 'SEEN')).rejects.toThrow('Bestätigung');
});
