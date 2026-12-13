import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';

import { ExecutionWorkspacePage } from './ExecutionWorkspacePage';

vi.mock('../../trade', () => ({
  ExternalPurchaseForm: ({ productId }: { productId: string }) => <p>Kaufkontext {productId}</p>,
}));
vi.mock('../public/WorkspaceActionLinks', () => ({ WorkspaceActionLinks: () => null }));

describe('ExecutionWorkspacePage product handoff', () => {
  it('passes the confirmed product ID to the existing external capture without another selector', () => {
    render(
      <MemoryRouter initialEntries={['/executions?product_id=product-a']}>
        <ExecutionWorkspacePage />
      </MemoryRouter>,
    );
    expect(screen.getByText('Kaufkontext product-a')).toBeInTheDocument();
    expect(screen.queryByRole('combobox')).not.toBeInTheDocument();
  });

  it.each(['/executions?product_id=', '/executions?product_id=a&product_id=b'])(
    'does not choose a product for an ambiguous or missing ID in %s',
    (route) => {
      render(
        <MemoryRouter initialEntries={[route]}>
          <ExecutionWorkspacePage />
        </MemoryRouter>,
      );
      expect(screen.getByRole('alert')).toHaveTextContent('unvollständig oder mehrdeutig');
      expect(screen.queryByText(/Kaufkontext/)).not.toBeInTheDocument();
    },
  );
});
