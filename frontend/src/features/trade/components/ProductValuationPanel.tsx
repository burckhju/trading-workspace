import { AverageEntryPrice } from './AverageEntryPrice';
import { displayDecimal } from '../services/displayDecimal';
import type { ProductPositionValuationResponse } from '../types/api';
import {
  useProductValuationRead,
  type ProductValuationReadProps,
} from '../services/productValuationRead';
import { qualifiedUnrealizedPnl, unrealizedPnlReason } from '../services/valuationQualification';
import { PositionValuationBasisDetails } from './PositionValuationBasisDetails';

function formatDecimal(value: string | null): string {
  return displayDecimal(value)?.text ?? '—';
}

function formatQuoteAge(value: ProductPositionValuationResponse): string {
  if (value.quote_age_seconds === null) return 'Alter unbekannt';
  if (value.quote_age_seconds < 60) return `${value.quote_age_seconds} Sek.`;
  if (value.quote_age_seconds >= 86400) {
    const days = Math.floor(value.quote_age_seconds / 86400);
    return `${days} ${days === 1 ? 'Tag' : 'Tage'} ${Math.floor((value.quote_age_seconds % 86400) / 3600)} Std.`;
  }
  if (value.quote_age_seconds >= 3600) {
    return `${Math.floor(value.quote_age_seconds / 3600)} Std. ${Math.floor((value.quote_age_seconds % 3600) / 60)} Min.`;
  }
  return `${Math.floor(value.quote_age_seconds / 60)} Min.`;
}

function formatQuoteTimestamp(value: ProductPositionValuationResponse): string {
  if (value.quote_observed_at) return new Date(value.quote_observed_at).toLocaleString('de-DE');
  if (!value.quote_time_text) return 'Zeitpunkt unbekannt';
  if (value.quote_time_basis === 'LOCAL_DATETIME_TIMEZONE_UNKNOWN') {
    return `Quellzeit ${value.quote_time_text} (Zeitzone unbekannt)`;
  }
  return `Quelluhrzeit ${value.quote_time_text} (Datum und Zeitzone unbekannt)`;
}

function statusText(value: ProductPositionValuationResponse): string {
  switch (value.status) {
    case 'AVAILABLE':
      return 'Produktkurs verfügbar';
    case 'INDICATIVE':
      return 'Indikative Auswertung';
    case 'LAST_AVAILABLE':
      return 'Letzter verfügbarer Produktkurs';
    case 'STALE':
      return 'Produktkurs veraltet';
    case 'MISSING':
      return 'Produktkurs fehlt';
    case 'UNAVAILABLE':
      return 'Produktkurs nicht verfügbar';
    case 'ERROR':
      return 'Produktkurs prüfen';
  }
}

function reasonText(reason: string): string {
  switch (reason) {
    case 'QUOTE_TIMEZONE_UNKNOWN_INDICATIVE_ANALYSIS_ONLY':
      return 'Datum und Uhrzeit des Emittentenkurses sind vorhanden. Die Zeitzone ist nicht bestätigt; deshalb bleiben Kursalter und Aktualität unbekannt. Der Geldkurs dient der indikativen Analyse.';
    case 'QUOTE_TIMESTAMP_UNKNOWN_INDICATIVE_ANALYSIS_ONLY':
      return 'Ein vollständiger, bestätigter Kurszeitpunkt fehlt. Der Geldkurs dient der indikativen Analyse.';
    case 'LAST_SUCCESSFUL_QUOTE_REFRESH_FAILED':
      return 'Der Kurs konnte nicht erneut abgerufen werden. Die Auswertung verwendet die Daten des letzten erfolgreichen Abrufs; Kursstand und Abrufzeitpunkt bleiben unverändert.';
    case 'SPARCERO_POST_TRADE_REFERENCE_ONLY':
      return 'Data by Sparcero. Letzter ausgeführter Handel oder historischer Schlusskurs, nur für die indikative Bewertung. Kein Geldkurs, keine Stop-/Zielprüfung und keine Orderfreigabe.';
    case 'REFERENCE_PRICE_AVAILABLE_FOR_ANALYSIS':
      return 'Auswertung und Überwachung verwenden den verfügbaren Handels- oder Schlusskurs. Dieser Referenzkurs ist kein aktuelles Kauf- oder Verkaufsangebot. Stop und Target werden auf der für die jeweilige Regel festgelegten Instrument- und Währungsbasis geprüft.';
    case 'WARRANT_QUOTE_STALE':
      return 'Der letzte Produktkurs ist zu alt für eine belastbare aktuelle Depotbewertung. Eine indikative Analyse zum letzten verfügbaren Kurs bleibt möglich.';
    case 'GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE':
      return 'Laut gettex-Handelskalender ist heute kein Handel vorgesehen. Angezeigt wird der letzte belegte Geldkurs aus der vorigen Sitzung, nur zur Depotbewertung. Der Instrumentmarktstatus bleibt unbekannt.';
    case 'MARKET_CLOSED_LAST_AVAILABLE_QUOTE':
      return 'Der Handel ist geschlossen. Angezeigt wird der letzte plausible Kurs der vorherigen Handelssitzung; die Bewertung ist indikativ.';
    case 'WARRANT_QUOTE_TIME_INCONSISTENT':
      return 'Der Datenzeitpunkt des Produktkurses liegt nach dem Abrufzeitpunkt. Der Kurs wird nicht für die Depotbewertung verwendet.';
    case 'WARRANT_QUOTE_CAPABILITY_NOT_CONFIGURED':
      return 'Für das gehaltene Produkt ist derzeit keine verifizierte Kursquelle konfiguriert.';
    case 'WARRANT_LISTING_PROVENANCE_UNAVAILABLE':
      return 'Für diesen Trade ist kein eindeutiges historisches WarrantListing dokumentiert; das System rät keinen Börsenplatz.';
    case 'WARRANT_QUOTE_MISSING':
      return 'Der Quote-Provider hat für das konkrete WarrantListing keinen Kurs geliefert.';
    case 'WARRANT_BID_MISSING':
      return 'Es liegt kein Bid vor. Deshalb werden Marktwert und unrealized P&L nicht geschätzt.';
    case 'WARRANT_QUOTE_CURRENCY_MISMATCH':
      return 'Die Quote-Währung passt nicht zur Währung des dokumentierten WarrantListings.';
    case 'WARRANT_QUOTE_LISTING_MISMATCH':
      return 'Der gelieferte Quote gehört nicht zum dokumentierten WarrantListing.';
    case 'NO_USABLE_WARRANT_QUOTE':
      return 'Keine der geprüften Kursquellen hat einen eindeutig zugeordneten Bid, Handels- oder Schlusskurs geliefert.';
    default:
      return reason;
  }
}

function priceTypeText(type: string | null | undefined): string {
  if (type === 'LAST_TRADE') return 'Letzter Handelspreis';
  if (type === 'PREVIOUS_CLOSE') return 'Schlusspreis des letzten Handelstages';
  return 'Bid';
}

function warningText(value: ProductPositionValuationResponse): string {
  const warning = value.analysis_warning;
  if (warning === 'QUOTE_TIMEZONE_UNKNOWN_INDICATIVE_ANALYSIS_ONLY') {
    return 'Zeitzone des Kurszeitpunkts unbekannt – indikative Analyse';
  }
  if (warning === 'QUOTE_REFRESH_FAILED_INDICATIVE_ANALYSIS_ONLY') {
    return 'Kursabruf nicht verfügbar – letzter erfolgreicher Abruf, nur indikative Analyse';
  }
  if (warning === 'QUOTE_TIMESTAMP_UNKNOWN_INDICATIVE_ANALYSIS_ONLY') {
    return 'Kurszeitpunkt unbekannt – indikative Analyse';
  }
  if (warning === 'REFERENCE_PRICE_INDICATIVE_ANALYSIS_ONLY') {
    return 'Handels- oder Schlusskurs – indikative Analyse';
  }
  if (warning === 'OUTDATED_QUOTE_INDICATIVE_ANALYSIS_ONLY') {
    if (value.status === 'STALE') return 'Kursdaten veraltet – nur indikative Analyse';
    if (value.status === 'LAST_AVAILABLE') {
      return 'Letzter verfügbarer Produktkurs – indikative Analyse';
    }
    if (
      value.status === 'INDICATIVE' &&
      (value.reason === 'REFERENCE_PRICE_AVAILABLE_FOR_ANALYSIS' ||
        value.reason === 'SPARCERO_POST_TRADE_REFERENCE_ONLY') &&
      value.quote_age_limit_exceeded === true
    ) {
      return 'Referenzkurs überschreitet die gemeldete Altersgrenze – indikative Analyse';
    }
  }
  return 'Hinweis zur Kursbasis – Ursache nicht näher erläutert';
}

type Props = ProductValuationReadProps & {
  read?: ReturnType<typeof useProductValuationRead>;
  mode?: 'valuation' | 'quote-health';
};

export function ProductValuationPanel({ read, mode = 'valuation', ...props }: Props) {
  const localRead = useProductValuationRead(props, read !== undefined);
  const { matchingPosition, inactive, current } = read ?? localRead;
  const { cancelled, position, positionRead } = props;
  const title = mode === 'quote-health' ? 'Optionsschein · Bewertungskurs' : 'Produktbewertung';

  if (positionRead.status !== 'ready' || !matchingPosition || inactive) {
    return (
      <section aria-label={title} className="rounded-xl border border-slate-800 p-4">
        <h2 className="text-lg font-semibold">{title}</h2>
        <p className="mt-2 text-sm text-slate-400">
          {positionRead.status === 'error'
            ? 'Produktbewertung derzeit nicht verfügbar. Bitte den Positionsstand über „Laden“ erneut prüfen.'
            : positionRead.status !== 'ready'
              ? 'Produktbewertung wartet auf den erfolgreich geprüften Positionsstand.'
              : !matchingPosition
                ? 'Die Position gehört nicht zu diesem Trade und Produkt. Bitte erneut laden.'
                : cancelled || position?.is_cancelled
                  ? 'Für einen stornierten Trade wird keine aktuelle Produktbewertung geladen.'
                  : 'Für eine geschlossene Position wird keine aktuelle Produktbewertung geladen.'}
        </p>
      </section>
    );
  }

  const value = current?.value;
  const error = current?.error;

  if (error) {
    return (
      <section aria-label={title} className="rounded-xl border border-rose-900 bg-rose-950/20 p-4">
        <h2 className="text-lg font-semibold">{title}</h2>
        <p className="mt-2 text-sm text-rose-200">{error}</p>
      </section>
    );
  }

  if (!value) {
    return (
      <section aria-label={title} className="rounded-xl border border-slate-800 p-4">
        <h2 className="text-lg font-semibold">{title}</h2>
        <p className="mt-2 text-sm text-slate-400">Produktkurs wird geprüft …</p>
      </section>
    );
  }

  if (mode === 'quote-health') {
    return (
      <section aria-label={title} className="rounded-lg border border-slate-800 p-4">
        <h3 className="font-semibold">{title}</h3>
        <p className="mt-1 text-sm">{statusText(value)}</p>
        <dl className="mt-3 space-y-2 text-sm text-slate-400">
          <div>
            <dt>Geldkurs</dt>
            <dd>
              {value.bid == null ? '—' : `${formatDecimal(value.bid)} ${value.currency ?? ''}`}
            </dd>
          </div>
          {value.bid == null &&
            value.reference_price != null &&
            value.reference_price_type != null &&
            value.reference_price_type !== 'BID' && (
              <div>
                <dt>Referenzkurs · {priceTypeText(value.reference_price_type)}</dt>
                <dd>
                  {formatDecimal(value.reference_price)} {value.currency}
                </dd>
              </div>
            )}
          <div>
            <dt>Quelle · Kurszeitpunkt · Alter</dt>
            <dd>
              {value.quote_provider ?? value.selected_source ?? 'unbekannt'} ·{' '}
              {formatQuoteTimestamp(value)} · {formatQuoteAge(value)}
            </dd>
          </div>
          <div>
            <dt>Verzögerung laut Quelle</dt>
            <dd>
              {value.quote_delay_seconds == null
                ? 'unbekannt'
                : `${value.quote_delay_seconds} Sek.`}
            </dd>
          </div>
        </dl>
        {(value.analysis_warning || !value.valuation_usable) && (
          <p className="mt-2 text-xs text-amber-300">{reasonText(value.reason)}</p>
        )}
        <p className="mt-2 text-xs text-slate-400">
          Bewertungsdaten sind kein Nachweis einer Stop-/Zielprüfung.
        </p>
      </section>
    );
  }

  const pnl = qualifiedUnrealizedPnl(
    value.analysis_usable ? value.analysis_unrealized_gross_pnl : value.unrealized_gross_pnl,
    value.analysis_usable ? value.analysis_unrealized_pnl_usable : value.unrealized_pnl_usable,
    value.currency,
  );
  const pnlReason = value.analysis_usable
    ? value.analysis_unrealized_pnl_reason
    : value.unrealized_pnl_reason;

  return (
    <section aria-label={title} className="rounded-xl border border-slate-800 p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs uppercase tracking-wide text-slate-500">Gehaltenes Produkt</p>
          <h2 className="mt-1 text-lg font-semibold">{title}</h2>
        </div>
        <span className="rounded-full border border-slate-700 px-3 py-1 text-xs">
          {statusText(value)}
        </span>
      </div>

      <p className="mt-2 text-xs text-slate-400">
        Position und Produktbewertung werden getrennt gelesen. Die Bewertungsbasis kann von dem oben
        gezeigten Positionsstand abweichen; ein gemeinsamer Lesezeitpunkt ist nicht zugesichert.
      </p>

      {value.position_basis && (
        <p className="mt-3 text-sm">
          Ø Einstand je Stück{' '}
          <AverageEntryPrice
            value={value.position_basis.position.average_entry_price}
            basis={value.position_basis}
            details
          />
        </p>
      )}
      {(value.analysis_usable || value.valuation_usable) && value.analysis_warning && (
        <div
          role="status"
          className="mt-3 rounded-lg border border-amber-700 bg-amber-950/30 p-3 text-sm text-amber-200"
        >
          <p className="font-medium">{warningText(value)}</p>
          <p className="mt-1">
            Analyseergebnisse und Empfehlungen auf dieser Kursbasis beziehen sich auf den letzten
            verfügbaren Kurs. Sie entscheiden, wie Sie Quelle und Aktualität für Ihre Auswertung
            gewichten. Dieser Referenzwert garantiert keinen ausführbaren Orderpreis.
          </p>
          <p className="mt-1">
            Kursstand: {formatQuoteTimestamp(value)} · {formatQuoteAge(value)}
          </p>
          {value.quote_refresh_error && (
            <p className="mt-1">Abrufhinweis: {value.quote_refresh_error}</p>
          )}
          {value.quote_retained && (
            <p className="mt-1">
              Gespeicherter Kurs: Seit dem letzten erfolgreichen Abruf liegt keine neue geprüfte
              Kursbeobachtung vor. Kurszeitpunkt und Abrufzeit bleiben unverändert; die Bewertung
              ist indikativ.
            </p>
          )}
          <details className="mt-2 min-w-0 [overflow-wrap:anywhere]">
            <summary className="cursor-pointer rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400">
              Originalhinweis zur Kursbasis
            </summary>
            <dl className="mt-2 space-y-2 text-xs">
              <div>
                <dt>Analysehinweis</dt>
                <dd>{value.analysis_warning}</dd>
              </div>
              <div>
                <dt>Bewertungsgrund</dt>
                <dd>{value.reason}</dd>
              </div>
            </dl>
          </details>
        </div>
      )}

      {value.valuation_usable || value.analysis_usable ? (
        <>
          <p className="mt-3 text-xs text-slate-500">
            {value.status === 'LAST_AVAILABLE' ||
            value.status === 'STALE' ||
            value.status === 'INDICATIVE'
              ? reasonText(value.reason)
              : 'Indikative LONG-Bewertung zum Bid des zugeordneten Optionsscheins. Stop und Target werden auf der für die jeweilige Regel festgelegten Instrument- und Währungsbasis geprüft.'}
          </p>
          {value.reference_price_type && value.reference_price_type !== 'BID' && (
            <p className="mt-3 text-sm">
              {priceTypeText(value.reference_price_type)}:{' '}
              <strong>
                {formatDecimal(value.reference_price ?? null)} {value.currency}
              </strong>{' '}
              · Bid/Ask liegen für diese Beobachtung nicht vor.
            </p>
          )}
          <dl className="mt-5 grid gap-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <dt className="text-slate-500">Bid</dt>
              <dd className="mt-1 font-medium">
                {formatDecimal(value.bid)} {value.currency}
              </dd>
              {value.bid_volume != null && (
                <dd className="mt-1 text-xs text-slate-500">
                  Volumen {value.bid_volume.toLocaleString('de-DE')}
                </dd>
              )}
            </div>
            <div>
              <dt className="text-slate-500">Ask</dt>
              <dd className="mt-1 font-medium">
                {formatDecimal(value.ask)} {value.currency}
              </dd>
              {value.ask_volume != null && (
                <dd className="mt-1 text-xs text-slate-500">
                  Volumen {value.ask_volume.toLocaleString('de-DE')}
                </dd>
              )}
            </div>
            <div>
              <dt className="text-slate-500">
                {value.reference_price_type === 'LAST_TRADE'
                  ? 'Indikativer Wert (letzter Handelspreis)'
                  : value.reference_price_type === 'PREVIOUS_CLOSE'
                    ? 'Indikativer Wert (Schlusskurs)'
                    : value.analysis_warning
                      ? 'Indikativer Wert (letzter Bid)'
                      : 'Marktwert (Bid)'}
              </dt>
              <dd className="mt-1 font-medium">
                {formatDecimal(
                  value.analysis_usable ? value.analysis_market_value : value.market_value,
                )}{' '}
                {value.currency}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">
                {value.analysis_warning
                  ? 'Indikativer unrealized gross P&L'
                  : 'Unrealized gross P&L'}
              </dt>
              <dd className="mt-1 font-medium">
                {pnl === null ? '—' : `${formatDecimal(pnl)} ${value.currency}`}
              </dd>
              {pnl === null && (
                <dd className="mt-2 text-xs text-amber-300">{unrealizedPnlReason(pnlReason)}</dd>
              )}
            </div>
          </dl>
          <PositionValuationBasisDetails basis={value.position_basis} />
          {((value.bid !== null && value.bid_volume === 0) ||
            (value.ask !== null && value.ask_volume === 0)) && (
            <p className="mt-3 text-xs text-amber-700">
              Die Quelle meldet für mindestens eine Kursseite Volumen 0. Daraus ergibt sich keine
              handelbare Stückzahl.
            </p>
          )}
          <p className="mt-4 text-xs text-slate-500">
            Bewertungsquelle: {value.quote_provider ?? value.selected_source ?? '—'} ·{' '}
            {formatQuoteTimestamp(value)} · {formatQuoteAge(value)}
          </p>
          <p className="mt-2 text-xs text-slate-500">
            Kursart: {priceTypeText(value.reference_price_type)} · Feed-Verzögerung:{' '}
            {value.quote_delay_seconds == null ? 'unbekannt' : `${value.quote_delay_seconds} Sek.`}{' '}
            · Handelsstatus: {value.trading_status ?? 'unbekannt'}
          </p>
          <details className="mt-3 text-xs text-slate-500">
            <summary className="cursor-pointer">Kursherkunft und Zeitbezüge anzeigen</summary>
            <p className="mt-2">
              Instrument {value.provider_identity ?? value.symbol ?? '—'} · Handelsplatz:{' '}
              {value.quote_venue_mic ?? value.provider_exchange_code ?? 'unbekannt'} ·
              Provider-Platzcode: {value.provider_exchange_code ?? 'unbekannt'}
            </p>
            <p className="mt-2">
              Letzter erfolgreicher Abruf:{' '}
              {value.quote_retrieved_at
                ? new Date(value.quote_retrieved_at).toLocaleString('de-DE')
                : 'unbekannt'}{' '}
              · Ausgewertet:{' '}
              {value.quote_assessed_at
                ? new Date(value.quote_assessed_at).toLocaleString('de-DE')
                : 'unbekannt'}
            </p>
            {value.spread_absolute != null && (
              <p className="mt-2">
                Spread: {formatDecimal(value.spread_absolute)} {value.currency} /{' '}
                {formatDecimal(value.spread_percent ?? null)} % (bezogen auf Bid)
              </p>
            )}
          </details>
          {!value.execution_usable && (
            <p className="mt-2 text-xs text-amber-300">
              Indikative Empfehlungen sind möglich. Dieser Kurs erteilt keine Freigabe zur
              Orderausführung.
            </p>
          )}
        </>
      ) : (
        <div className="mt-3 space-y-2 text-sm text-slate-400">
          <p>{reasonText(value.reason)}</p>
          {value.quote_observed_at && (
            <p>
              Letzter Produktkurs: {new Date(value.quote_observed_at).toLocaleString('de-DE')} ·{' '}
              {formatQuoteAge(value)}
            </p>
          )}
          <p>
            Fehlende oder unzuverlässige Produktdaten werden weder für kursbasierte Empfehlungen
            noch für eine Orderfreigabe verwendet.
          </p>
        </div>
      )}

      {value.source_attempts.length > 0 && (
        <details className="mt-5 text-xs text-slate-500">
          <summary className="cursor-pointer">Geprüfte Kursquellen anzeigen</summary>
          <ol className="mt-3 space-y-2">
            {value.source_attempts.map((attempt, index) => (
              <li
                key={`${attempt.warrant_listing_id ?? index}:${attempt.source}`}
                className="rounded-lg border border-slate-800 p-3"
              >
                <p className="font-medium text-slate-300">
                  {attempt.source} · {attempt.status}
                  {attempt.delayed ? ' · verzögert' : ''}
                </p>
                <p className="mt-1 break-all">{attempt.reason}</p>
                {attempt.refresh_error && (
                  <p>Letzter erfolgreicher Abruf verwendet · {attempt.refresh_error}</p>
                )}
                {attempt.reference_price != null && (
                  <p>
                    {priceTypeText(attempt.reference_price_type)}:{' '}
                    {formatDecimal(attempt.reference_price)} {attempt.currency} ·{' '}
                    {attempt.observed_at ? '' : 'Kurszeitpunkt unbekannt'}
                  </p>
                )}
                {attempt.observed_at && (
                  <p className="mt-1">
                    Datenzeitpunkt {new Date(attempt.observed_at).toLocaleString('de-DE')}
                  </p>
                )}
              </li>
            ))}
          </ol>
        </details>
      )}
    </section>
  );
}
