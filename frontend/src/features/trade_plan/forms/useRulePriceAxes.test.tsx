import { useState } from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';

import { readWarrantListings } from '../../product/public/warrantRead';
import type { PriceBinding } from '../../trade/types/api';
import { PriceBindingInput } from '../../trade/components/PriceBindingInput';
import { useRulePriceAxes } from './useRulePriceAxes';

vi.mock('../../product/public/warrantRead', () => ({ readWarrantListings: vi.fn() }));

it('reads warrant listings only on explicit selection and never replaces typed currency', async () => {
  const read = vi.mocked(readWarrantListings);
  let deliver!: (listings: Awaited<ReturnType<typeof readWarrantListings>>) => void;
  read.mockReturnValue(new Promise((resolve) => (deliver = resolve)));

  function Thresholds() {
    const axes = useRulePriceAxes('warrant-exact', null);
    const [stop, setStop] = useState<PriceBinding | null>(null);
    const [target, setTarget] = useState<PriceBinding | null>(null);
    return (
      <>
        <PriceBindingInput label="Stop" {...axes} value={stop} onChange={setStop} />
        <PriceBindingInput label="Ziel" {...axes} value={target} onChange={setTarget} />
      </>
    );
  }

  render(<Thresholds />);
  expect(read).not.toHaveBeenCalled();
  fireEvent.change(screen.getByLabelText('Instrument für Stop'), { target: { value: 'WARRANT' } });
  fireEvent.change(screen.getByLabelText('Instrument für Ziel'), { target: { value: 'WARRANT' } });
  fireEvent.change(screen.getByLabelText('Währung für Stop'), { target: { value: 'CHF' } });
  await vi.waitFor(() =>
    expect(read).toHaveBeenCalledExactlyOnceWith('warrant-exact', expect.any(AbortSignal)),
  );
  deliver([
    {
      warrant_id: 'warrant-exact',
      lifecycle_status: 'ACTIVE',
      quotation_currency_code: 'EUR',
    },
  ] as Awaited<ReturnType<typeof readWarrantListings>>);
  fireEvent.click(await screen.findByRole('button', { name: 'EUR für Ziel übernehmen' }));
  expect(screen.getByLabelText('Währung für Ziel')).toHaveValue('EUR');
  expect(screen.getByLabelText('Währung für Stop')).toHaveValue('CHF');
});
