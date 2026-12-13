import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { UnderlyingReferenceSelect } from './UnderlyingReferenceSelect';

it('sends an unfiltered initial HTTP query and omits q when a search is cleared', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
    Promise.resolve(
      new Response(JSON.stringify({ items: [], total: 0, offset: 0, limit: 100 }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    ),
  );
  render(
    <UnderlyingReferenceSelect
      initialOptions={[]}
      selected={null}
      onSelect={vi.fn()}
      onCreate={vi.fn()}
    />,
  );
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1));
  function requestUrl(index: number) {
    const input = fetch.mock.calls[index][0];
    if (typeof input !== 'string')
      throw new TypeError('Expected the client to send its serialized URL.');
    return new URL(input);
  }
  const initialUrl = requestUrl(0);
  expect(initialUrl.pathname).toBe('/api/v1/underlyings');
  expect(Object.fromEntries(initialUrl.searchParams)).toEqual({ offset: '0', limit: '100' });
  fireEvent.change(screen.getByLabelText('Basiswert suchen'), {
    target: { value: ' DE0000000105 ' },
  });
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
  expect(requestUrl(1).searchParams.get('q')).toBe('DE0000000105');
  fireEvent.change(screen.getByLabelText('Basiswert suchen'), { target: { value: '' } });
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(3));
  expect(Object.fromEntries(requestUrl(2).searchParams)).toEqual({
    offset: '0',
    limit: '100',
  });
});
