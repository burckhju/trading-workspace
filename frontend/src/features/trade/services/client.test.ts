import { beforeEach, describe, expect, it, vi } from 'vitest';

import { requestJson } from '../../market/services/http';
import { tradeManagementApiClient } from './client';

vi.mock('../../market/services/http', () => ({ requestJson: vi.fn() }));
const requestJsonMock = vi.mocked(requestJson);

it('previews currency with GET for the exact product or trade time without notifying a write', async () => {
  requestJsonMock.mockReset();
  requestJsonMock.mockResolvedValue({} as never);
  const signal = new AbortController().signal;
  const listener = vi.fn();
  window.addEventListener('trade-timeline-changed', listener);
  try {
    await tradeManagementApiClient.executionCurrencyPreview(
      { productId: 'product-a', side: 'BUY' },
      {
        executed_on: '2026-08-20',
        execution_timezone: 'Europe/Vienna',
      },
      signal,
    );
    await tradeManagementApiClient.executionCurrencyPreview(
      { tradeId: 'trade-a', side: 'SELL' },
      {
        executed_at: '2026-08-20T09:30:00.123Z',
      },
      signal,
    );
    const urls = requestJsonMock.mock.calls.map(([url]) => new URL(url));
    expect(urls[0].pathname).toBe(
      '/api/v1/trade-position/products/product-a/execution-currency-preview',
    );
    expect(Object.fromEntries(urls[0].searchParams)).toEqual({
      side: 'BUY',
      executed_on: '2026-08-20',
      execution_timezone: 'Europe/Vienna',
    });
    expect(urls[1].pathname).toBe(
      '/api/v1/trade-position/trades/trade-a/execution-currency-preview',
    );
    expect(Object.fromEntries(urls[1].searchParams)).toEqual({
      side: 'SELL',
      executed_at: '2026-08-20T09:30:00.123Z',
    });
    expect(
      requestJsonMock.mock.calls.every(
        ([, options]) => options?.signal === signal && !options.body && !options.method,
      ),
    ).toBe(true);
    expect(listener).not.toHaveBeenCalled();
  } finally {
    window.removeEventListener('trade-timeline-changed', listener);
  }
});

describe('tradeManagementApiClient', () => {
  beforeEach(() => {
    requestJsonMock.mockReset();
    requestJsonMock.mockResolvedValue({} as never);
  });

  it('records an initial BUY from a documented product selection and normalizes localized price', async () => {
    await tradeManagementApiClient.purchaseFromSelection({
      product_selection_id: 'selection-1',
      quantity: 10,
      price_per_unit: '2,35',
    });

    expect(requestJsonMock).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/trade-position/purchases/from-selection',
      {
        method: 'POST',
        body: {
          product_selection_id: 'selection-1',
          quantity: 10,
          price_per_unit: '2.35',
        },
      },
    );
  });

  it('records an external purchase with exact product identity and actual confirmed currency', async () => {
    const request = {
      product_id: 'product-1',
      quantity: 11,
      price_per_unit: '2,35',
      executed_on: '2026-01-02',
      execution_timezone: 'Europe/Berlin',
      request_id: 'capture',
      currency_confirmation: { currency_code: 'USD', source: 'USER_CONFIRMED' as const },
    };
    await tradeManagementApiClient.purchaseExternal(request);
    expect(requestJsonMock).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/trade-position/purchases/external',
      { method: 'POST', body: { ...request, price_per_unit: '2.35' } },
    );
  });

  it('records a purchase from the exact bound plan version without replacing the external purchase route', async () => {
    const request = {
      trade_plan_id: 'plan-1',
      trade_plan_version_id: 'plan-version-1',
      product_id: 'product-1',
      quantity: 11,
      price_per_unit: '2,35',
      executed_on: '2026-01-02',
      execution_timezone: 'Europe/Berlin',
      request_id: 'capture',
      currency_confirmation: { currency_code: 'USD', source: 'USER_CONFIRMED' as const },
    };
    await tradeManagementApiClient.purchaseFromPlan(request);
    expect(requestJsonMock).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/trade-position/purchases/from-plan',
      { method: 'POST', body: { ...request, price_per_unit: '2.35' } },
    );
  });

  it('uses the FT-010 read endpoints including persisted trade provenance', async () => {
    const signal = new AbortController().signal;

    await tradeManagementApiClient.trade('trade-1', signal);
    await tradeManagementApiClient.position('trade-1', signal);
    await tradeManagementApiClient.managementState('trade-1', signal);

    expect(requestJsonMock).toHaveBeenNthCalledWith(
      1,
      'http://localhost:8000/api/v1/trade-position/trades/trade-1',
      { signal },
    );
    expect(requestJsonMock).toHaveBeenNthCalledWith(
      2,
      'http://localhost:8000/api/v1/trade-position/trades/trade-1/position',
      { signal },
    );
    expect(requestJsonMock).toHaveBeenNthCalledWith(
      3,
      'http://localhost:8000/api/v1/trade-position/trades/trade-1/management',
      { signal },
    );
  });

  it('maps sale and management commands without duplicating exit events', async () => {
    await tradeManagementApiClient.sell('trade-1', {
      quantity: 5,
      price_per_unit: '2.50',
    });
    await tradeManagementApiClient.changeStop('trade-1', { price: '1.90' });
    await tradeManagementApiClient.changeTarget('trade-1', { price: '3.10' });
    await tradeManagementApiClient.updateThesis('trade-1', { text: 'Trend remains intact' });
    await tradeManagementApiClient.addNote('trade-1', { text: 'Volatility increased' });

    expect(requestJsonMock).toHaveBeenNthCalledWith(
      1,
      expect.stringContaining('/trade-1/sales'),
      expect.objectContaining({ method: 'POST', body: { quantity: 5, price_per_unit: '2.50' } }),
    );
    expect(requestJsonMock).toHaveBeenNthCalledWith(
      2,
      expect.stringContaining('/trade-1/management/stop'),
      expect.objectContaining({ method: 'POST', body: { price: '1.90' } }),
    );
    expect(requestJsonMock).toHaveBeenNthCalledWith(
      5,
      expect.stringContaining('/trade-1/management/notes'),
      expect.objectContaining({ method: 'POST', body: { text: 'Volatility increased' } }),
    );
  });
});

it('corrects an exact execution identity and announces changes only after success', async () => {
  const listener = vi.fn();
  window.addEventListener('trade-timeline-changed', listener);
  const payload = {
    side: 'SELL' as const,
    quantity: 10,
    price_per_unit: '0.550000',
    executed_on: '2026-08-22',
    execution_timezone: 'Europe/Berlin',
  };
  try {
    requestJsonMock.mockResolvedValue({} as never);
    await tradeManagementApiClient.correctExecution('trade-1', 'execution-1', payload);
    expect(requestJsonMock).toHaveBeenLastCalledWith(
      'http://localhost:8000/api/v1/trade-position/trades/trade-1/executions/execution-1/corrections',
      { method: 'POST', body: payload },
    );
    expect(listener).toHaveBeenCalledOnce();
    requestJsonMock.mockRejectedValue(new Error('superseded'));
    await expect(
      tradeManagementApiClient.correctExecution('trade-1', 'execution-1', payload),
    ).rejects.toThrow('superseded');
    expect(listener).toHaveBeenCalledOnce();
  } finally {
    window.removeEventListener('trade-timeline-changed', listener);
  }
});

it('reads currency history without a write and submits an exact pinned owner confirmation', async () => {
  requestJsonMock.mockReset();
  requestJsonMock.mockResolvedValue({} as never);
  const signal = new AbortController().signal;
  const listener = vi.fn();
  window.addEventListener('trade-timeline-changed', listener);
  try {
    await tradeManagementApiClient.executionCurrencyHistory('trade-1', 'execution-1', signal);
    expect(requestJsonMock).toHaveBeenLastCalledWith(
      'http://localhost:8000/api/v1/trade-position/trades/trade-1/executions/execution-1/currency-confirmations',
      { signal },
    );
    expect(listener).not.toHaveBeenCalled();
    const payload = {
      currency_code: 'USD',
      source: 'USER_CONFIRMED' as const,
      note: 'Abrechnung',
      supersedes_confirmation_id: 'prior-confirmation',
      request_id: 'once',
    };
    await tradeManagementApiClient.confirmExecutionCurrency('trade-1', 'execution-1', payload);
    expect(requestJsonMock).toHaveBeenLastCalledWith(
      'http://localhost:8000/api/v1/trade-position/trades/trade-1/executions/execution-1/currency-confirmations',
      { method: 'POST', body: payload },
    );
    expect(listener).toHaveBeenCalledExactlyOnceWith(
      expect.objectContaining({ detail: { tradeId: 'trade-1' } }),
    );
  } finally {
    window.removeEventListener('trade-timeline-changed', listener);
  }
});
