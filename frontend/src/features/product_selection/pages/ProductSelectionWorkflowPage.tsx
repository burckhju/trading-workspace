import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { planOverviewReturnUrl, withPlanListContext } from '../../trade_plan';

import { marketApiClient } from '../../market/services/client';
import type { UnderlyingDetailResponse } from '../../market/types/api';
import { tradePlanApiClient } from '../../trade_plan/services/client';
import type { TradePlanVersionResponse } from '../../trade_plan/types/api';
import {
  tradePlanOverviewApiClient,
  type TradePlanOverviewItem,
} from '../../trade_plan/services/overviewClient';
import { ProductSelectionPage } from './ProductSelectionPage';

interface ApprovedPlanOption {
  plan: TradePlanOverviewItem;
  version: Pick<TradePlanVersionResponse, 'id' | 'version' | 'status'>;
}

function tradePlanReference(id: string): string {
  return `TP-${id.slice(0, 8).toUpperCase()}`;
}

export function ProductSelectionWorkflowPage() {
  const [searchParams] = useSearchParams();
  const hasContext = ['run_id', 'trade_plan_id', 'trade_plan_version_id'].some((key) =>
    searchParams.has(key),
  );
  const [plans, setPlans] = useState<ApprovedPlanOption[]>([]);
  const [underlyings, setUnderlyings] = useState<Record<string, UnderlyingDetailResponse>>({});
  const [message, setMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(!hasContext);

  useEffect(() => {
    if (hasContext) return;
    const controller = new AbortController();
    setLoading(true);
    setMessage(null);
    setPlans([]);
    setUnderlyings({});

    async function load() {
      try {
        const items = await tradePlanOverviewApiClient.list(controller.signal);
        // The overview describes only the latest version. An earlier APPROVED
        // version remains eligible while an amendment is still DRAFT.
        const options = await Promise.all(
          items.map(async (item) => {
            const versions = await tradePlanApiClient.versions(item.id, controller.signal);
            if (versions.some((version) => version.trade_plan_id !== item.id)) {
              throw new Error('Die Versionshistorie gehört nicht zum angeforderten Tradeplan.');
            }
            return versions
              .filter((version) => version.status === 'APPROVED')
              .map((version) => ({ plan: item, version }));
          }),
        );
        const approved = options.flat();
        if (controller.signal.aborted) return;
        setPlans(approved);

        // New overview responses already resolve labels in one set-based query.
        // Keep a deduplicated fallback for installations still serving the older API.
        const uniqueUnderlyingIds = [
          ...new Set(
            approved
              .filter((item) => item.plan.underlying_name === undefined)
              .map((item) => item.plan.underlying_id),
          ),
        ];
        const resolved = await Promise.all(
          uniqueUnderlyingIds.map(async (id) => {
            try {
              return [id, await marketApiClient.getUnderlying(id, controller.signal)] as const;
            } catch {
              return null;
            }
          }),
        );
        if (controller.signal.aborted) return;
        setUnderlyings(
          Object.fromEntries(
            resolved.filter(
              (item): item is readonly [string, UnderlyingDetailResponse] => item !== null,
            ),
          ),
        );
      } catch (error: unknown) {
        if (!controller.signal.aborted) {
          setMessage(
            error instanceof Error
              ? error.message
              : 'Freigegebene Tradepläne konnten nicht geladen werden.',
          );
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void load();
    return () => controller.abort();
  }, [hasContext]);

  const sortedPlans = useMemo(
    () => [...plans].sort((a, b) => b.plan.created_at.localeCompare(a.plan.created_at)),
    [plans],
  );

  if (hasContext) return <ProductSelectionPage />;

  return (
    <section className="w-full space-y-6">
      <header>
        <p className="text-xs uppercase tracking-wide text-slate-500">
          Marktanalyse · Handelsvorbereitung
        </p>
        <h1 className="mt-1 text-2xl font-semibold">Produktauswahl starten</h1>
        <p className="mt-2 max-w-3xl text-sm text-slate-400">
          Alle Versionen eines Plans gelten für denselben Optionsschein. Prüfe vor dem Erfassen
          eines Kaufs die ISIN auf deiner Abrechnung und die freigegebene Planversion. Ein neuerer
          Entwurf ersetzt die bisherige Freigabe nicht.
        </p>
      </header>

      {message && (
        <p role="status" className="rounded-lg border border-rose-900 p-3 text-sm text-rose-200">
          {message}
        </p>
      )}
      {loading && (
        <p className="text-sm text-slate-400">Freigegebene Tradepläne werden geladen …</p>
      )}

      {!loading && sortedPlans.length === 0 && !message && (
        <section className="rounded-xl border border-slate-800 p-5">
          <h2 className="font-semibold">Kein freigegebener Tradeplan verfügbar</h2>
          <p className="mt-2 text-sm text-slate-400">
            Für eine Produktauswahl muss zuerst eine Tradeplan-Version ausdrücklich freigegeben
            sein.
          </p>
          <Link
            to={planOverviewReturnUrl(searchParams)}
            className="mt-4 inline-block rounded-lg border border-sky-700 px-4 py-2 text-sm"
          >
            Zu den Tradeplänen
          </Link>
        </section>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        {sortedPlans.map(({ plan, version }) => {
          const underlying = underlyings[plan.underlying_id];
          const identifiers = [
            underlying?.primary_listing?.ticker,
            plan.underlying_isin ?? underlying?.isin,
            plan.underlying_wkn ?? underlying?.wkn,
          ].filter(Boolean);
          // Overview product labels belong to latest, never implicitly to this version.
          const selectedProduct =
            version.id === plan.latest_version_id ? plan.selected_product : undefined;
          const underlyingName = plan.underlying_name ?? underlying?.name;
          const target = new URLSearchParams({
            trade_plan_id: plan.id,
            trade_plan_version_id: version.id,
          });
          return (
            <article key={version.id} className="rounded-xl border border-slate-800 p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="text-xs uppercase tracking-wide text-slate-500">
                    {tradePlanReference(plan.id)}
                  </p>
                  <h2 className="mt-1 break-words text-lg font-semibold">
                    {plan.warrant_id
                      ? plan.warrant_name || 'Produktname nicht verfügbar'
                      : 'Optionsschein nicht eindeutig zugeordnet'}
                  </h2>
                  <p className="mt-1 text-sm text-slate-400">
                    {plan.warrant_id && <>ISIN {plan.warrant_isin ?? 'nicht hinterlegt'} · </>}
                    Basiswert: {underlyingName || 'Name nicht verfügbar'}
                  </p>
                  <p className="mt-1 text-sm text-slate-400">
                    {identifiers.join(' · ') || 'Keine sichtbaren Kennungen'}
                  </p>
                </div>
                <span className="rounded-full border border-emerald-800 px-3 py-1 text-xs text-emerald-300">
                  Freigegeben
                </span>
              </div>

              <div className="mt-3 rounded-lg border border-slate-800 p-3 text-sm">
                {selectedProduct ? (
                  <>
                    <p className="text-slate-300">Zuletzt ausgewähltes Produkt dieser Version</p>
                    <p className="mt-1 break-words text-slate-400">
                      WKN {selectedProduct.wkn ?? 'nicht hinterlegt'} · ISIN{' '}
                      {selectedProduct.isin ?? 'nicht hinterlegt'}
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      Bezeichnung aus aktuellen Stammdaten
                    </p>
                  </>
                ) : (
                  <p className="text-slate-400">
                    {!plan.warrant_id
                      ? 'Die Kauferfassung bleibt gesperrt, bis der Optionsschein eindeutig zugeordnet ist.'
                      : selectedProduct === undefined
                        ? 'Auswahlbeleg für diese Version in der Produktauswahl prüfen.'
                        : 'Kein Auswahlbeleg für diese Version. Einen bereits ausgeführten Kauf kannst du direkt für den gebundenen Optionsschein erfassen.'}
                  </p>
                )}
              </div>

              <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-slate-500">Version</dt>
                  <dd className="mt-1">{version.version}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">Freigabe-Kontext</dt>
                  <dd className="mt-1">Explizit diese freigegebene Version</dd>
                </div>
              </dl>

              <div className="mt-5 flex flex-wrap gap-3">
                {selectedProduct && (
                  <Link
                    to={withPlanListContext(
                      `/product-selection?run_id=${encodeURIComponent(selectedProduct.run_id)}&${target}`,
                      searchParams,
                    )}
                    className="rounded-lg border border-sky-700 px-4 py-2 text-sm"
                  >
                    {selectedProduct.warrant_id === plan.warrant_id
                      ? 'Ausgewähltes Produkt öffnen'
                      : 'Historischen Auswahlbeleg ansehen'}
                  </Link>
                )}
                {plan.warrant_id && (
                  <>
                    <Link
                      to={withPlanListContext(
                        `/product-selection?${target}#purchase`,
                        searchParams,
                      )}
                      className="rounded-lg border border-sky-700 px-4 py-2 text-sm"
                    >
                      Kauf für diesen Optionsschein erfassen
                    </Link>
                    <Link
                      to={withPlanListContext(
                        `/product-selection?${target.toString()}`,
                        searchParams,
                      )}
                      className="rounded-lg border border-emerald-700 px-4 py-2 text-sm"
                    >
                      Produktauswahl für diesen Tradeplan öffnen
                    </Link>
                  </>
                )}
                <Link
                  to={withPlanListContext(`/trade-plans?${target.toString()}`, searchParams)}
                  className="rounded-lg border border-slate-700 px-4 py-2 text-sm"
                >
                  Planversion ansehen
                </Link>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
