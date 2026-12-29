import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';

import { WarrantProposal } from '../../product';
import { ExternalPurchaseForm } from '../../trade';
import { WorkspaceActionLinks } from '../public/WorkspaceActionLinks';

export function ExecutionWorkspacePage() {
  const [tradeId, setTradeId] = useState('');
  const [params, setParams] = useSearchParams();
  const productIds = params.getAll('product_id');
  const productId = productIds[0];
  const validProduct = productIds.length === 1 && Boolean(productId?.trim());
  return (
    <section className="w-full min-w-0 space-y-6">
      <header>
        <h1 className="text-3xl font-semibold text-white">Ausführungen</h1>
        <p className="mt-2 text-sm text-slate-400">
          Tatsächliche Käufe und Verkäufe erfassen und vorhandene Buchungen prüfen.
        </p>
      </header>
      {productIds.length === 0 && (
        <WarrantProposal
          intent={{
            mode: 'purchase',
            onProduct: (product_id) => {
              void setParams({ product_id });
            },
          }}
        />
      )}
      {validProduct && productId && <ExternalPurchaseForm productId={productId} />}
      {productIds.length > 0 && !validProduct && (
        <p role="alert">
          Die Produktübergabe ist unvollständig oder mehrdeutig. Bitte den Optionsschein erneut
          öffnen.
        </p>
      )}
      <div className="grid gap-4 xl:grid-cols-2">
        <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
          <h2 className="text-xl font-semibold">Ersten Kauf erfassen</h2>
          <p className="mt-2 text-sm leading-6 text-slate-400">
            Bei einem Kauf aus einem Tradeplan die freigegebene Version öffnen. Der ausgewählte
            Optionsschein bleibt mit dem Plan verbunden.
          </p>
          <div className="mt-4 flex flex-wrap gap-4 text-sm">
            <Link to="/trade-plans/overview" className="text-sky-300 underline">
              Tradepläne öffnen
            </Link>
            <Link to="/product-selection" className="text-sky-300 underline">
              Produktauswahl öffnen
            </Link>
            <Link to="/trade-plans" className="text-sky-300 underline">
              Manuellen Tradeplan anlegen
            </Link>
          </div>
        </section>
        <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
          <h2 className="text-xl font-semibold">Bestehenden Trade bearbeiten</h2>
          <p className="mt-2 text-sm leading-6 text-slate-400">
            Öffne eine Position, um einen weiteren Kauf, einen Teil- oder Vollverkauf zu erfassen.
            Im Trade bleiben auch Buchungskorrekturen und die Stornierung erreichbar.
          </p>
          <div className="mt-4 flex flex-wrap gap-4 text-sm">
            <Link to="/workspace" className="text-sky-300 underline">
              Offene Position finden
            </Link>
            <Link to="/performance/closed-trades" className="text-sky-300 underline">
              Vollabschlüsse im Zeitraum
            </Link>
          </div>
        </section>
      </div>
      <WorkspaceActionLinks scope="purchase" />
      <details className="rounded-xl border border-slate-800 p-4">
        <summary className="cursor-pointer text-sm font-medium">
          Trade über bekannte Kennung öffnen
        </summary>
        <div className="mt-3 flex flex-wrap items-end gap-3">
          <label className="min-w-0 flex-1 text-sm text-slate-300">
            Trade-Kennung
            <input
              value={tradeId}
              onChange={(event) => setTradeId(event.target.value)}
              className="mt-1 block w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
            />
          </label>
          {tradeId.trim() && (
            <Link
              to={`/trade-management?trade_id=${encodeURIComponent(tradeId.trim())}#execution-dates`}
              className="rounded-lg bg-sky-950 px-3 py-2 text-sm text-sky-100"
            >
              Buchungen öffnen
            </Link>
          )}
        </div>
      </details>
    </section>
  );
}
