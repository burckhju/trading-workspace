import { useState } from 'react';

import { environment } from '../../../services/environment';
import { requestJson } from '../../market/services/http';
import { quoteSourceReason } from '../services/quoteSourceReasons';
import { QuoteCoveragePanel } from './QuoteCoveragePanel';
import { LeewayClosePanel } from './LeewayClosePanel';

type RefreshCheck = {
  kind: 'JOB' | 'SOURCE';
  source: string | null;
  listing_id: string | null;
  status: string;
  category: string | null;
  reason: string | null;
  consecutive_failures: number;
  first_failure_at: string | null;
  last_failure_at: string | null;
  last_failure_reason?: string | null;
  last_failure_category?: string | null;
  last_success_at?: string | null;
  qualified_success?: boolean | null;
  retained_quote?: boolean | null;
  quote_status?: string | null;
  quote_observed_at?: string | null;
  quote_retrieved_at?: string | null;
  quote_usable?: boolean | null;
  provider_reachable?: boolean | null;
  response_valid?: boolean | null;
  identity_key?: string | null;
  attempt_started_at?: string | null;
  waiting?: boolean;
  recovered_at: string | null;
  last_checked_at: string | null;
  observed_in_latest_run?: boolean | null;
};

// These are already part of each completed job's quote payload. Keep them
// separate from checks: a current quote must not decorate an older identity.
type RefreshCacheEvidence = {
  provider?: string | null;
  warrant_listing_id?: string | null;
  identity_key?: string | null;
  cache_status?: string | null;
  retrieved_at?: string | null;
  attempt_completed_at?: string | null;
};

type StockReference = {
  isin: string;
  provider: string;
  mic: string;
  exchange: string;
  symbol: string;
  currency: string;
  price_type: string;
  close: string;
  trading_date: string;
  retrieved_at: string;
  execution_usable: boolean;
};

type RefreshStatus = {
  enabled: boolean;
  running: boolean;
  leader: boolean;
  last_error: string | null;
  current_job?: string | null;
  current_jobs?: Record<string, string | null>;
  lanes?: Record<
    string,
    {
      running: boolean;
      current_job: string | null;
      pending_jobs: number;
      due_jobs?: number;
      overdue_jobs?: number;
      max_overdue_seconds?: number;
      last_error: string | null;
    }
  >;
  pending_jobs?: number;
  settings: {
    warrants_interval_seconds: number;
    underlyings_interval_seconds: number;
    discovery_interval_seconds: number;
    gettex_setup_enabled?: boolean;
    auto_configure?: boolean;
    held_eodhd_enabled?: boolean;
    held_references_enabled?: boolean;
    auto_select_position_sources?: boolean;
    auto_discover_issuer_routes?: boolean;
  };
  jobs: Array<{
    job: string;
    name: string;
    isin: string | null;
    status: string;
    reason: string;
    search_reason?: string | null;
    id_mapping_reason?: string | null;
    stock_reference?: StockReference | null;
    listing_mic?: string | null;
    listing_currency?: string | null;
    next_run_at: string | null;
    checked_at?: string | null;
    quotes?: RefreshCacheEvidence[] | null;
    held?: boolean;
    execution?: {
      running: boolean;
      started_at: string | null;
      elapsed_seconds: number | null;
    };
    diagnostics?: {
      scope?: string | null;
      checks: RefreshCheck[];
    };
    source_selection?: {
      positions_checked: number;
      decisions_changed: number;
      statuses: Record<string, number>;
    } | null;
  }>;
};

const laneLabels = {
  ISSUER_DISCOVERY: 'Neue Emittentenprodukte',
  ISSUER_QUOTES: 'Emittentenkurse',
  WARRANTS: 'Optionsscheine',
  WARRANT_DISCOVERY: 'Weitere Kursquellen zuordnen',
  UNDERLYINGS: 'Basiswerte',
};

const categoryLabels: Record<string, string> = {
  JOB_ERROR: 'Auftragsfehler',
  PROVIDER_ERROR: 'Providerfehler',
  NO_QUOTE: 'Kein Kurs verfügbar',
  CONFIGURATION: 'Konfiguration oder Zuordnung prüfen',
  DATA_QUALITY: 'Kursqualität prüfen',
};

const quoteLabels: Record<string, string> = {
  FRESH: 'Kurs innerhalb Altersgrenze',
  LAST_AVAILABLE: 'Letzter verfügbarer Kurs gemäß Sitzungsbewertung',
  STALE: 'Kurs veraltet',
  REFERENCE_ONLY: 'Nur Referenzkurs',
  MISSING: 'Kurs fehlt',
  INVALID: 'Ungültige Kursdaten',
  TIMESTAMP_UNKNOWN: 'Kurszeitpunkt nicht belegt',
  UNASSESSED: 'Kursqualität nicht geprüft',
};

const cacheLabels: Record<string, string> = {
  HIT: 'Cachetreffer',
  MISS: 'Kein Cachetreffer',
  BYPASS: 'Cache nicht verwendet',
  STALE_REJECTED: 'Veralteter Cacheeintrag verworfen',
};

function date(value: string | null): string {
  return value
    ? `${new Date(value).toLocaleString('de-DE', { timeZone: 'UTC' })} UTC`
    : 'Unbekannt';
}

function DiagnosticTime({ value }: { value?: string | null }) {
  if (!value) return <>Unbekannt</>;
  if (!/(?:Z|[+-]\d{2}:\d{2})$/i.test(value) || Number.isNaN(Date.parse(value))) {
    return <>{value} · Zeitbasis nicht belegt</>;
  }
  return <time dateTime={value}>{date(value)}</time>;
}

function evidence(value: boolean | null | undefined): string {
  return value === true ? 'Ja' : value === false ? 'Nein' : 'Nicht belegt';
}

function RefreshCacheDetails({ quotes }: { quotes?: RefreshCacheEvidence[] | null }) {
  return (
    <details className="mt-3 rounded-lg border border-slate-700 p-3">
      <summary className="cursor-pointer rounded font-medium text-slate-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-300">
        Cachebelege des letzten abgeschlossenen Laufs
      </summary>
      <p className="mt-2">
        Cacheangaben gehören zur jeweiligen gelieferten Kursantwort und ihrer Quellenidentität. Ein
        Cachetreffer belegt keinen neuen Providerkontakt und keine Wiederherstellung.
      </p>
      {!quotes ? (
        <p className="mt-2">Cachebelege wurden in dieser Statusantwort nicht mitgeliefert.</p>
      ) : quotes.length === 0 ? (
        <p className="mt-2">Keine Kursantworten für diesen abgeschlossenen Lauf geliefert.</p>
      ) : (
        <ul aria-label="Gelieferte Cachebelege" className="mt-2 space-y-3">
          {quotes.map((quote, index) => (
            <li
              key={`${quote.provider}:${quote.warrant_listing_id}:${quote.identity_key}:${index}`}
              className="min-w-0 border-l border-slate-600 pl-3"
            >
              <dl className="grid min-w-0 gap-2 sm:grid-cols-2">
                <div className="min-w-0">
                  <dt className="font-medium text-slate-200">Cachezustand</dt>
                  <dd>
                    {quote.cache_status
                      ? `${cacheLabels[quote.cache_status] ?? 'Cachezustand derzeit nicht einordenbar'} · ${quote.cache_status}`
                      : 'Nicht belegt'}
                  </dd>
                </div>
                <div className="min-w-0">
                  <dt className="font-medium text-slate-200">Provider</dt>
                  <dd>{quote.provider ?? 'Nicht belegt'}</dd>
                </div>
                <div className="min-w-0">
                  <dt className="font-medium text-slate-200">Notierung</dt>
                  <dd>{quote.warrant_listing_id ?? 'Nicht belegt'}</dd>
                </div>
                <div className="min-w-0">
                  <dt className="font-medium text-slate-200">Quellenidentität</dt>
                  <dd>{quote.identity_key ?? 'Nicht belegt'}</dd>
                </div>
                <div className="min-w-0">
                  <dt className="font-medium text-slate-200">Abrufzeit der Kursantwort</dt>
                  <dd>
                    <DiagnosticTime value={quote.retrieved_at} />
                  </dd>
                </div>
                <div className="min-w-0">
                  <dt className="font-medium text-slate-200">Abschluss dieses Quellenversuchs</dt>
                  <dd>
                    <DiagnosticTime value={quote.attempt_completed_at} />
                  </dd>
                </div>
              </dl>
            </li>
          ))}
        </ul>
      )}
    </details>
  );
}

function RefreshDiagnostics({
  reason,
  jobKey,
  checks,
  scope,
  completedAt,
  quotes,
}: {
  reason: string;
  jobKey: string;
  checks?: RefreshCheck[];
  scope?: string | null;
  completedAt?: string | null;
  quotes?: RefreshCacheEvidence[] | null;
}) {
  return (
    <details className="mt-2 min-w-0 text-sm text-slate-300 [overflow-wrap:anywhere]">
      <summary className="cursor-pointer rounded font-medium text-slate-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-300">
        Diagnose
        {checks &&
          checks.length > 0 &&
          ` · ${checks.length} ${checks.length === 1 ? 'Abrufnachweis' : 'Abrufnachweise'}`}
      </summary>
      <p className="mt-2">{reason}</p>
      <p>Auftragsidentität: {jobKey}</p>
      <p>Geltungsbereich: {scope ?? 'Nicht belegt'}</p>
      <p>
        Letzter abgeschlossener Schedulerlauf: <DiagnosticTime value={completedAt} />
      </p>
      <p className="mt-2">
        Die folgenden Belege beschreiben abgeschlossene Prüfungen. Providerkontakt, Antwort,
        verwendbarer Kurs und qualifizierter Erfolg sind getrennte Aussagen. Ein laufender Abruf hat
        noch kein neues Ergebnis; frühere Belege bleiben an ihre eigenen Zeiten gebunden.
      </p>
      <h3 className="mt-3 font-semibold text-slate-200">Abgeschlossene Diagnosebelege</h3>
      {!checks ? (
        <p className="mt-2">Diagnosebelege wurden in dieser Statusantwort nicht mitgeliefert.</p>
      ) : checks.length === 0 ? (
        <p className="mt-2">Keine abgeschlossenen Diagnosebelege in dieser Statusantwort.</p>
      ) : (
        <ul aria-label="Abgeschlossene Diagnosebelege" className="mt-3 space-y-3">
          {checks.map((check) => (
            <li
              key={`${check.kind}:${check.source}:${check.listing_id}:${check.identity_key ?? ''}`}
              className="min-w-0 rounded-lg border border-slate-700 p-3"
            >
              <h4 className="font-semibold text-slate-100">
                {check.kind === 'JOB' ? 'Auftrag' : (check.source ?? 'Quelle unbekannt')}
              </h4>
              <p className="mt-1">
                {check.observed_in_latest_run === true
                  ? 'Beleg aus dem letzten abgeschlossenen Lauf.'
                  : check.observed_in_latest_run === false
                    ? 'Historischer Beleg · In letzter Prüfung nicht erneut geprüft.'
                    : 'Zuordnung zum letzten abgeschlossenen Lauf nicht belegt.'}
              </p>
              {check.kind === 'SOURCE' && (
                <>
                  <p>Notierung: {check.listing_id ?? 'Nicht belegt'}</p>
                  <p>Quellenidentität: {check.identity_key ?? 'Nicht belegt'}</p>
                  <p>
                    Beginn dieses Quellenversuchs:{' '}
                    <DiagnosticTime value={check.attempt_started_at} />
                  </p>
                </>
              )}
              <p>
                Letzte Quellen- oder Auftragsprüfung:{' '}
                <DiagnosticTime value={check.last_checked_at} /> · Statuscode: {check.status}
              </p>
              <p>Diagnosekategorie: {check.category ?? 'Nicht geliefert'}</p>
              {check.reason && <p>Diagnosecode: {check.reason}</p>}
              {quoteSourceReason(check.reason) && <p>{quoteSourceReason(check.reason)}</p>}
              {check.kind === 'SOURCE' && (
                <>
                  <h5 className="mt-3 font-semibold text-slate-200">Providerantwort und Kurs</h5>
                  <dl className="mt-2 grid min-w-0 gap-3 sm:grid-cols-2">
                    <div className="min-w-0">
                      <dt className="text-slate-400">Providerkontakt</dt>
                      <dd>Provider technisch erreichbar: {evidence(check.provider_reachable)}</dd>
                    </div>
                    <div className="min-w-0">
                      <dt className="text-slate-400">Antwortprüfung</dt>
                      <dd>Antwort gültig: {evidence(check.response_valid)}</dd>
                    </div>
                    <div className="min-w-0">
                      <dt className="text-slate-400">Fachliche Verwendbarkeit</dt>
                      <dd>Kurs verwendbar: {evidence(check.quote_usable)}</dd>
                    </div>
                    <div className="min-w-0">
                      <dt className="text-slate-400">Erfolgsqualifikation des Backends</dt>
                      <dd>
                        Qualifizierter Erfolg dieser Prüfung: {evidence(check.qualified_success)}
                      </dd>
                    </div>
                    <div className="min-w-0">
                      <dt className="text-slate-400">Kursbewertung dieser Prüfung</dt>
                      <dd>
                        <p>
                          {check.quote_status
                            ? (quoteLabels[check.quote_status] ??
                              'Kursstatus derzeit nicht einordenbar')
                            : 'Kursbewertung nicht mitgeliefert'}
                        </p>
                        <p>Kursstatuscode: {check.quote_status ?? 'Nicht geliefert'}</p>
                      </dd>
                    </div>
                    <div className="min-w-0">
                      <dt className="text-slate-400">Retention</dt>
                      <dd>Gespeicherter Ersatzkurs: {evidence(check.retained_quote)}</dd>
                    </div>
                  </dl>
                  {check.retained_quote && (
                    <p className="mt-2 text-amber-200">
                      Gespeicherter Ersatzkurs vorhanden. Kein Nachweis eines aktuellen
                      Providererfolgs.
                    </p>
                  )}
                  <p className="mt-2">
                    Kurszeit: <DiagnosticTime value={check.quote_observed_at} /> · Abrufzeit des
                    Kurses: <DiagnosticTime value={check.quote_retrieved_at} />
                  </p>
                </>
              )}
              <h5 className="mt-3 font-semibold text-slate-200">
                Fehlerfolge und frühere Ergebnisse
              </h5>
              {check.consecutive_failures > 0 ? (
                <>
                  <p className="text-amber-200">
                    {categoryLabels[check.last_failure_category ?? check.category ?? ''] ??
                      check.last_failure_category ??
                      check.category ??
                      'Abruf prüfen'}{' '}
                    · {check.consecutive_failures}{' '}
                    {check.consecutive_failures === 1 ? 'Prüfung' : 'Prüfungen'} in Folge mit Befund
                  </p>
                  <p>
                    Seit: <DiagnosticTime value={check.first_failure_at} /> · Zuletzt festgestellt:{' '}
                    <DiagnosticTime value={check.last_failure_at} />
                  </p>
                </>
              ) : check.recovered_at ? (
                <p>
                  Historischer Wiederherstellungsbeleg ·{' '}
                  {check.kind === 'SOURCE'
                    ? 'Kursversorgung wiederhergestellt'
                    : 'Auftrag wieder abgeschlossen'}
                  : <DiagnosticTime value={check.recovered_at} />
                </p>
              ) : (
                <p>
                  0 Prüfungen in Folge mit Befund. Daraus folgt kein Nachweis der
                  Providererreichbarkeit.
                </p>
              )}
              {check.consecutive_failures > 0 && check.recovered_at && (
                <p>
                  Früherer Wiederherstellungsbeleg: <DiagnosticTime value={check.recovered_at} />.{' '}
                  Die gemeldete Fehlerfolge bleibt bestehen.
                </p>
              )}
              {(check.waiting || check.status === 'DEFERRED') && (
                <p>
                  {check.reason === 'WARRANT_QUOTE_RECOVERY_NOT_OBSERVED'
                    ? 'Kein neuer Erfolgsnachweis'
                    : 'Wiederholung zurückgestellt'}
                  {check.consecutive_failures > 0 && ' · vorheriger Befund bleibt offen'}.
                </p>
              )}
              <p>
                {check.kind === 'SOURCE'
                  ? 'Letzter qualifizierter Kursabruf'
                  : 'Letzter erfolgreich abgeschlossener Auftrag'}
                : <DiagnosticTime value={check.last_success_at} />
              </p>
              {check.last_failure_at && (
                <p>
                  Letzter fehlgeschlagener Abruf: <DiagnosticTime value={check.last_failure_at} />
                </p>
              )}
              {check.last_failure_reason && check.last_failure_reason !== check.reason && (
                <p>Vorheriger Befund: {check.last_failure_reason}</p>
              )}
              {check.last_failure_category && (
                <p>Letzte Fehlerkategorie: {check.last_failure_category}</p>
              )}
            </li>
          ))}
        </ul>
      )}
      <RefreshCacheDetails quotes={quotes} />
    </details>
  );
}

function statusLabel(status: string): string {
  if (status === 'NEEDS_MASTER_DATA') return 'Stammdaten ergänzen oder prüfen';
  if (status === 'PENDING') return 'Erster Abruf steht aus';
  if (status === 'DEFERRED') return 'Abruflimit erreicht · Wiederholung eingeplant';
  if (status === 'AVAILABLE') return 'Schedulerlauf abgeschlossen';
  if (status === 'MISSING') return 'Keine Kursdaten';
  if (status === 'BLOCKED') return 'Zuordnung oder Zugang fehlt';
  return 'Abruf prüfen';
}

function discoveryReason(reason: string): string | null {
  const messages: Record<string, string> = {
    HELD_PRIMARY_STOCK_REQUIRED:
      'Die automatische Zuordnung setzt die Hauptnotierung einer Aktie voraus.',
    HELD_STOCK_VENUE_OR_CURRENCY_UNSUPPORTED:
      'Die Bestandsprüfung unterstützt Aktien in EUR auf Xetra, in Frankfurt oder Stuttgart. Der hinterlegte Handelsplatz bleibt erhalten.',
    HELD_STOCK_IDENTITY_REQUIRED:
      'Keine offene Position mit eindeutigem, vom Produkt verschiedenem Basiswert gefunden.',
    HELD_STOCK_ISIN_INVALID: 'Die ISIN des Basiswerts ist ungültig.',
    EODHD_INCLUDED_QUOTA_UNCONFIRMED:
      'EODHD hat das enthaltene Tageskontingent nicht bestätigt. Die Prüfung pausiert.',
    EODHD_QUOTA_DAY_STALE:
      'EODHD meldet noch den Verbrauch eines früheren Tages. Nach einem regulären Abruf kann die Prüfung wieder gelingen.',
    EODHD_QUOTA_DAY_INVALID:
      'Das Datum des EODHD-Verbrauchs fehlt, ist ungültig oder liegt in der Zukunft.',
    EODHD_QUOTA_USAGE_INVALID:
      'EODHD hat den heutigen Verbrauch nicht eindeutig als ganze Zahl bestätigt.',
    EODHD_QUOTA_LIMIT_INVALID:
      'Das tägliche EODHD-Limit fehlt oder ist ungültig. Die Suche pausiert.',
    EODHD_QUOTA_PLAN_INSUFFICIENT:
      'Das gemeldete Tageslimit liegt unter den für die Bestandssuche erforderlichen 100.000 Einheiten.',
    EODHD_QUOTA_EXTRA_INVALID:
      'EODHD hat den Stand zugekaufter Abrufe nicht eindeutig bestätigt. Die Suche pausiert.',
    EODHD_QUOTA_EXTRA_PRESENT:
      'Ein früherer Lauf meldet Zusatzguthaben. Beim nächsten Lauf zählt nur das enthaltene Tageslimit.',
    EODHD_QUOTA_CHECK_EXPIRED:
      'Der Kontonachweis ist während der Wartezeit abgelaufen. Der nächste Lauf prüft ihn erneut.',
    EODHD_DAILY_LIMIT_REACHED:
      'EODHD meldet ein erschöpftes Tageslimit (HTTP 402). Die Abrufe pausieren mindestens bis Mitternacht UTC.',
    EODHD_INCLUDED_QUOTA_LOW:
      'Das verbleibende EODHD-Kontingent reicht einschließlich Reserve nicht aus. Zusatzguthaben bleibt unberücksichtigt.',
    EODHD_HELD_DISCOVERY_COOLDOWN:
      'Die Suche pausiert nach einem Anbieterfehler. Der Dienst versucht es später erneut.',
    EODHD_REQUEST_THROTTLED: 'EODHD hat eine Abrufpause vorgegeben. Der Dienst wartet.',
    EODHD_HELD_STOCK_IDENTITY_CONFLICT:
      'Die EODHD-Daten widersprechen der ISIN, Währung oder Börse der Hauptnotierung.',
    EODHD_ISIN_NOT_FOUND_ON_VENUE: 'EODHD konnte die ISIN an dieser Börse nicht belegen.',
    EODHD_SEARCH_ISIN_NOT_FOUND: 'Die Suche ergab keinen Treffer für diese ISIN.',
    EODHD_SEARCH_OTHER_VENUES_ONLY: 'Die Suche fand die ISIN nur an anderen Börsen.',
    EODHD_SEARCH_ISIN_MISSING: 'Den Suchergebnissen fehlt ein eindeutiger ISIN-Beleg.',
    EODHD_ID_MAPPING_ISIN_NOT_FOUND: 'Im EODHD-ID-Verzeichnis fehlt diese ISIN.',
    EODHD_ID_MAPPING_OTHER_VENUES_ONLY: 'Das ID-Verzeichnis nennt nur andere Börsen.',
    EODHD_ID_MAPPING_AMBIGUOUS: 'Das ID-Verzeichnis nennt mehrere Symbole für dieselbe Börse.',
    EODHD_ID_MAPPING_INVALID: 'Die Antwort des ID-Verzeichnisses ist ungültig.',
    EODHD_ID_MAPPING_INCOMPLETE: 'Die Antwort des ID-Verzeichnisses ist unvollständig.',
    EODHD_ID_MAPPING_CONFLICT: 'Die ISIN oder das Symbol im ID-Verzeichnis ist widersprüchlich.',
    EODHD_ID_MAPPING_CATALOG_CONFLICT: 'ID-Verzeichnis und Börsenkatalog stimmen nicht überein.',
    EODHD_ID_MAPPING_VERIFIED: 'ID-Verzeichnis und Börsenkatalog bestätigen die Zuordnung.',
    EODHD_REFERENCE_IDENTITY_REQUIRED:
      'Für dieselbe Aktie fehlt ein eindeutiger Nachweis an der Referenzbörse.',
    EODHD_REFERENCE_PRIMARY_PRESERVED: 'Die hinterlegte Aktiennotierung hat Vorrang.',
    EODHD_REFERENCE_DISABLED: 'Die Freigabe für alternative Schlusskurse fehlt.',
    EODHD_REFERENCE_CLOSE_MISSING: 'Kein abgeschlossener Handelstag mit Referenzkurs verfügbar.',
    EODHD_REFERENCE_CLOSE_INVALID: 'Der Referenzschlusskurs ist unvollständig oder ungültig.',
    EODHD_STOCK_IDENTITY_AMBIGUOUS: 'Mehrdeutige Katalogdaten. Die Zuordnung bleibt offen.',
    EXISTING_MAPPING_PRESERVED: 'Die vorhandene Zuordnung bleibt unverändert.',
    VALIDATED_EODHD_MAPPING_REQUIRED:
      'Der Tagesschlusskurs benötigt eine geprüfte EODHD-Zuordnung für diese Notierung.',
    GETTEX_DISCOVERY_NO_MATCH:
      'Beide gettex-Dateien wurden geprüft. In diesem Zeitfenster fehlt ein Treffer für die ISIN.',
    GETTEX_DISCOVERY_MISSING_BID:
      'Für die erstmalige gettex-Zuordnung fehlt ein gültiger Geldkurs.',
    GETTEX_DISCOVERY_MISSING_ASK:
      'Für die erstmalige gettex-Zuordnung fehlt ein gültiger Briefkurs.',
    VONTOBEL_VERIFIED_BID_REQUIRED:
      'Vontobel benötigt einen gültigen Geldkurs mit belegtem Kurszeitpunkt.',
    VONTOBEL_VERIFIED_SPREAD_REQUIRED:
      'Der Vontobel-Briefkurs fehlt, ist ungültig oder liegt unter dem Geldkurs.',
    ISSUER_ISIN_INVALID:
      'Die ISIN ist formal ungültig. Bitte mit den Originalunterlagen abgleichen.',
    ISSUER_LISTING_MISSING:
      'Es ist keine Notierung hinterlegt. In den Optionsscheinstammdaten einen belegten Handelsplatz und die Handelswährung ergänzen.',
    ISSUER_NO_ACTIVE_EUR_LISTING:
      'Es fehlt eine aktive EUR-Notierung mit aktivem Handelsplatz. Bitte die vorhandenen Notierungen prüfen.',
    ISSUER_MULTIPLE_ACTIVE_EUR_LISTINGS:
      'Mehrere aktive EUR-Notierungen passen. Die Emittentenroute benötigt eine eindeutig geprüfte Zuordnung.',
    ISSUER_RENDER_TERMS_REQUIRED:
      'Die Produktseite verlangt eine Bestätigung ihrer Nutzungsbedingungen. Die automatische Prüfung wurde angehalten.',
    ISSUER_RENDER_ACCESS_BLOCKED:
      'Der Anbieter hat den Seitenzugriff eingeschränkt. Die automatische Prüfung wurde angehalten.',
    ISSUER_PAGE_ACCESS_OR_RATE_LIMIT:
      'Der Anbieter hat den Zugriff eingeschränkt oder das Abruflimit erreicht. Eine spätere Prüfung ist eingeplant.',
    ISSUER_PAGE_ACCESS_BLOCKED:
      'Der Anbieter hat den Seitenzugriff eingeschränkt. Die automatische Prüfung wurde angehalten.',
    ISSUER_RENDER_TIMEOUT:
      'Die gerenderte Produktseite wurde nicht rechtzeitig vollständig geladen. Ein neuer Versuch ist eingeplant.',
    ISSUER_RENDER_PRODUCT_INCOMPLETE:
      'Die gerenderte Seite liefert noch keinen vollständigen eindeutigen Produktnachweis.',
    ISSUER_RENDERER_UNAVAILABLE:
      'Der Dienst zum Laden der Produktseiten ist derzeit nicht erreichbar.',
    PRODUCT_EXPIRED_SETTLEMENT_REVIEW_REQUIRED:
      'Für dieses Produkt ist eine Prüfung der Fälligkeit und Abwicklung erforderlich.',
  };
  return quoteSourceReason(reason) ?? messages[reason] ?? null;
}

function taskLabel(job: string): string {
  if (job.startsWith('VONTOBEL_MAPPING:')) return 'Vontobel · Emittentenzuordnung';
  if (job.startsWith('GETTEX_MAPPING:')) return 'gettex · Notierung prüfen';
  if (job.startsWith('EODHD_MAPPING:')) return 'Basiswert · EODHD-Zuordnung';
  if (job.startsWith('HELD_REFERENCE_EOD:')) return 'Basiswert · EODHD-Referenzschlusskurs';
  if (job.startsWith('ISSUER_MAPPING:')) return 'Emittentenquelle prüfen';
  if (job.startsWith('ISSUER_QUOTES:')) return 'Emittentenkurse';
  if (job.startsWith('WARRANT_QUOTES:')) return 'Optionsscheinkurse';
  if (job.startsWith('UNDERLYING_EOD:')) return 'Basiswert · Tagesschlusskurse';
  return 'Kursquelle zuordnen';
}

function isRunning(value: RefreshStatus, job: RefreshStatus['jobs'][number]) {
  const active = Object.values(value.current_jobs ?? {});
  return job.execution?.running ?? (active.includes(job.job) || value.current_job === job.job);
}

function referenceEnabled(settings: RefreshStatus['settings']) {
  return settings.held_eodhd_enabled === true && settings.held_references_enabled === true;
}

function validDay(day: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) return false;
  const parsed = new Date(day);
  return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === day;
}

function StockReferenceClose({ job }: { job: RefreshStatus['jobs'][number] }) {
  if (job.status !== 'AVAILABLE' || job.reason !== 'EODHD_REFERENCE_CLOSE') return null;
  const ref = job.stock_reference;
  const venues = ['US.XNAS.US.USD', 'US.XNYS.US.USD', 'DE.XETR.XETRA.EUR', 'CH.XSWX.SW.CHF'];
  if (
    !ref ||
    ref.provider !== 'EODHD' ||
    ref.price_type !== 'EOD' ||
    ref.execution_usable !== false ||
    typeof job.isin !== 'string' ||
    !/^[A-Z]{2}[A-Z0-9]{9}\d$/.test(job.isin) ||
    ref.isin !== job.isin ||
    ref.mic === job.listing_mic ||
    !venues.includes(`${job.isin.slice(0, 2)}.${ref.mic}.${ref.exchange}.${ref.currency}`) ||
    typeof ref.symbol !== 'string' ||
    !/^[A-Z0-9][A-Z0-9._-]{0,63}$/.test(ref.symbol) ||
    typeof ref.close !== 'string' ||
    !/^\d+(?:\.\d+)?$/.test(ref.close) ||
    !/[1-9]/.test(ref.close) ||
    typeof ref.trading_date !== 'string' ||
    !validDay(ref.trading_date) ||
    typeof ref.retrieved_at !== 'string' ||
    !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)$/.test(ref.retrieved_at) ||
    !Number.isFinite(Date.parse(ref.retrieved_at)) ||
    !validDay(ref.retrieved_at.slice(0, 10)) ||
    ref.trading_date >= ref.retrieved_at.slice(0, 10)
  ) {
    return <p className="text-amber-200">{discoveryReason('EODHD_REFERENCE_CLOSE_INVALID')}</p>;
  }
  return (
    <div className="mt-1 border-l-2 border-sky-600 pl-3">
      <p className="font-medium text-slate-100">
        {ref.close.replace('.', ',')} {ref.currency} · Handelstag{' '}
        <time dateTime={ref.trading_date}>{ref.trading_date}</time>
      </p>
      <p>
        EODHD · {ref.symbol}.{ref.exchange} · {ref.mic} · Abgerufen{' '}
        <DiagnosticTime value={ref.retrieved_at} />
      </p>
      {job.listing_mic && job.listing_currency && (
        <p>{`Hinterlegte Notierung · ${job.listing_mic} · ${job.listing_currency}`}</p>
      )}
      <p>Andere Börse, ggf. andere Währung. Nur Anzeige, keine Regelwarnungen.</p>
    </div>
  );
}

function HeldSetup({ value }: { value: RefreshStatus }) {
  const pending = value.jobs.filter((job) => job.held && job.status === 'PENDING');
  const groups = [
    ['EODHD_MAPPING:', 'EODHD'],
    ['HELD_REFERENCE_EOD:', 'EODHD-Referenzkurse'],
    ['VONTOBEL_MAPPING:', 'Vontobel'],
    ['GETTEX_MAPPING:', 'gettex'],
    ['ISSUER_MAPPING:', 'Weitere Emittenten'],
    ['FRANKFURT_MAPPING:', 'Frankfurt'],
  ] as const;
  const lines = groups.flatMap(([prefix, provider]) => {
    const jobs = pending.filter((job) => job.job.startsWith(prefix));
    if (!jobs.length) return [];
    const running = jobs.filter((job) => isRunning(value, job)).length;
    return [`${provider} · ${jobs.length - running} wartend · ${running} laufend`];
  });
  if (!lines.length) return null;
  return (
    <div className="mt-3 border-l-2 border-sky-600 pl-3">
      <p className="font-medium text-slate-200">Offene Erstprüfungen im Bestand</p>
      <ul className="mt-1 text-slate-300">
        {lines.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      <p className="mt-1 text-xs text-slate-400">
        Für eine Position können mehrere Anbieter gleichzeitig eingeplant sein.
      </p>
    </div>
  );
}

export function MarketDataRefreshPanel() {
  const [value, setValue] = useState<RefreshStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function load() {
    setLoading(true);
    setError(null);
    setValue(null);
    try {
      setValue(
        await requestJson<RefreshStatus>(
          `${environment.apiBaseUrl}/api/v1/market-data/refresh/status`,
        ),
      );
    } catch {
      setError('Abrufstatus konnte nicht geladen werden.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <details className="mb-6 min-w-0 rounded-xl border border-slate-800 bg-slate-900/60 p-4 [overflow-wrap:anywhere]">
      <summary className="cursor-pointer rounded text-sm font-semibold text-slate-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-300">
        Automatischer Kursabruf
      </summary>
      <p className="mt-3 text-sm text-slate-400">
        Aktive Basiswerte und Optionsscheine werden in den konfigurierten Intervallen geprüft.
        Offene Positionen und ihre Basiswerte werden zuerst geprüft. Verfügbare Kurse behalten ihren
        ursprünglichen Kurszeitpunkt.
      </p>
      <button
        type="button"
        onClick={() => void load()}
        disabled={loading}
        className="mt-3 rounded-lg border border-slate-700 px-3 py-2 text-sm text-slate-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-300"
      >
        {loading ? 'Status wird geladen …' : 'Abrufstatus laden'}
      </button>
      {error && (
        <p role="alert" className="mt-3 text-sm text-amber-300">
          {error}
        </p>
      )}
      <QuoteCoveragePanel />
      {value && (
        <div className="mt-3 text-sm text-slate-300">
          <p>
            {!value.enabled
              ? 'Automatischer Kursabruf ist ausgeschaltet.'
              : value.running
                ? 'Kursabruf läuft.'
                : value.leader
                  ? 'Automatischer Kursabruf ist aktiv.'
                  : 'Kursabruf wartet auf den Hintergrunddienst.'}
          </p>
          <p className="mt-2">
            Optionsscheine: alle {value.settings.warrants_interval_seconds / 60} Min. · Basiswerte:
            alle {value.settings.underlyings_interval_seconds / 60} Min. · Neue Zuordnungen: alle{' '}
            {value.settings.discovery_interval_seconds / 60} Min.
          </p>
          <p className="mt-2 text-slate-400">
            Basiswerte: abgeschlossene Tagesschlusskurse. Anbieterlimits können den nächsten Abruf
            verzögern. Ein abgeschlossener Schedulerlauf bestätigt nicht den Erfolg jeder
            Kursquelle.
          </p>
          {value.enabled && <HeldSetup value={value} />}
          {value.settings.held_eodhd_enabled !== undefined && (
            <p className="mt-2 text-slate-400">
              {value.settings.auto_configure
                ? 'Die allgemeine automatische Zuordnung ist eingeschaltet.'
                : value.settings.held_eodhd_enabled
                  ? 'EODHD prüft bei offenen Positionen fehlende Aktienzuordnungen am bisherigen Handelsplatz. Zusatzguthaben erhöht das Abruflimit nicht.'
                  : 'Die automatische EODHD-Zuordnung für offene Positionen ist ausgeschaltet.'}
            </p>
          )}
          {value.settings.held_references_enabled !== undefined && (
            <p className="mt-2 text-slate-400">
              {referenceEnabled(value.settings)
                ? 'EODHD-Referenzkurse anderer Börsen sind bei fehlender Aktienzuordnung zur Anzeige freigegeben.'
                : value.settings.held_references_enabled
                  ? 'EODHD-Referenzkurse pausieren. Die Freigabe für Bestandsaktien fehlt.'
                  : 'EODHD-Referenzkurse anderer Börsen sind ausgeschaltet.'}
            </p>
          )}
          {value.jobs.some((job) => job.diagnostics?.scope === 'PROCESS_LOCAL') && (
            <p className="mt-2 text-xs text-slate-400">
              Abrufdiagnosen gelten nur für diese Backend-Laufzeit und werden bei einem Neustart
              zurückgesetzt. Sie belegen keinen dauerhaften Verfügbarkeitsverlauf. Das Kursalter
              steht separat unter „Kursquellen im Depot“.
            </p>
          )}
          <p className="mt-2 text-slate-400">
            {value.settings.auto_select_position_sources
              ? 'Quellenauswahl aktiv: Fehlende Quellenbindungen werden beim Kursabruf erneut geprüft. Eine eindeutige, verifizierte und aktivierte Quelle wird automatisch zugeordnet. Bestehende Auswahlen bleiben erhalten; mehrere passende Quellen erfordern eine Klärung.'
              : 'Automatische Wiederprüfung fehlender Quellenbindungen ist ausgeschaltet.'}
          </p>
          {value.settings.gettex_setup_enabled !== undefined && (
            <p className="mt-2 text-slate-400">
              {value.settings.gettex_setup_enabled
                ? 'Die automatische Einrichtung belegter gettex-Notierungen ist im Scheduler eingeschaltet.'
                : 'Die automatische Einrichtung belegter gettex-Notierungen ist im Scheduler ausgeschaltet.'}
            </p>
          )}
          <p className="mt-2 text-slate-400">
            {value.settings.auto_discover_issuer_routes
              ? 'Emittentensuche aktiv: Neue Optionsscheine von J.P. Morgan und Morgan Stanley werden auf den offiziellen Produktseiten geprüft. Eine gültige ISIN, ein eindeutiger Produktnachweis und genau eine passende aktive EUR-Notierung sind erforderlich.'
              : 'Automatische Suche nach neuen Emittentenprodukten ist ausgeschaltet.'}
          </p>
          {value.enabled && value.lanes && (
            <ul className="mt-2 text-slate-400">
              {Object.entries(laneLabels).map(([lane, label]) => {
                const progress = value.lanes?.[lane];
                if (!progress) return null;
                return (
                  <li key={lane}>
                    {label}: {progress.running ? 'Abruf läuft' : 'Wartet auf nächste Prüfung'} ·{' '}
                    {progress.pending_jobs} {progress.pending_jobs === 1 ? 'Aufgabe' : 'Aufgaben'}{' '}
                    ohne Erstprüfung
                    {progress.due_jobs !== undefined && (
                      <>
                        {' '}
                        · {progress.due_jobs} fällig
                        {progress.overdue_jobs !== undefined && (
                          <> · davon {progress.overdue_jobs} überfällig</>
                        )}
                        {!!progress.max_overdue_seconds && (
                          <>
                            {' '}
                            · längster Rückstand {Math.ceil(progress.max_overdue_seconds / 60)} Min.
                          </>
                        )}
                      </>
                    )}
                    {progress.last_error && (
                      <p className="text-amber-300">Letzter Fehler: {progress.last_error}</p>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
          {value.pending_jobs !== undefined && value.pending_jobs > 0 && (
            <p className="mt-2">
              Noch {value.pending_jobs} Aufgaben ohne abgeschlossene Erstprüfung.
            </p>
          )}
          {value.last_error && (
            <p className="mt-2 text-amber-300">Letzte Prüfung fehlgeschlagen: {value.last_error}</p>
          )}
          <ul className="mt-3 divide-y divide-slate-800">
            {value.jobs.map((job) => (
              <li key={job.job} className="min-w-0 py-2">
                <p>
                  {job.name} · {job.isin ?? 'ISIN fehlt'} · {taskLabel(job.job)}
                  {job.held && ' · Offene Position'}
                </p>
                <p>
                  {isRunning(value, job) ? 'Abruf läuft' : statusLabel(job.status)}
                  {job.next_run_at && (
                    <>
                      {' '}
                      · Nächste Prüfung frühestens <DiagnosticTime value={job.next_run_at} />
                    </>
                  )}
                </p>
                {job.execution?.running && (
                  <p className="text-xs text-slate-400">
                    Aktueller Abruf · Start: <DiagnosticTime value={job.execution.started_at} />
                    {job.execution.elapsed_seconds !== null && (
                      <> · bisher {Math.floor(job.execution.elapsed_seconds)} Sek.</>
                    )}{' '}
                    · Stand der Statusabfrage
                  </p>
                )}
                {job.diagnostics?.checks.some(
                  (check) => check.kind === 'SOURCE' && check.consecutive_failures > 0,
                ) && (
                  <p className="mt-1 text-amber-200">
                    Offene Quellenbefunde · Einzelne Providerabrufe sind nicht als behoben
                    bestätigt. Details unter „Diagnose“.
                  </p>
                )}
                {discoveryReason(job.reason) && (
                  <p className="mt-1 text-amber-200">{discoveryReason(job.reason)}</p>
                )}
                {job.job.startsWith('EODHD_MAPPING:') && (
                  <>
                    {job.search_reason && <p>{discoveryReason(job.search_reason)}</p>}
                    {job.id_mapping_reason && <p>{discoveryReason(job.id_mapping_reason)}</p>}
                  </>
                )}
                {job.job.startsWith('HELD_REFERENCE_EOD:') && referenceEnabled(value.settings) && (
                  <StockReferenceClose job={job} />
                )}
                {job.source_selection && job.source_selection.positions_checked > 0 && (
                  <p className="text-slate-400">
                    Quellenauswahl: {job.source_selection.positions_checked} Positionen geprüft ·{' '}
                    {job.source_selection.decisions_changed} Entscheidungen aktualisiert ·{' '}
                    {job.source_selection.statuses.SELECTED ?? 0} zugeordnet ·{' '}
                    {job.source_selection.statuses.NO_VERIFIED_QUOTE_SOURCE ?? 0} ohne Quelle ·{' '}
                    {job.source_selection.statuses.AMBIGUOUS_SOURCE ?? 0} mehrdeutig
                  </p>
                )}
                <RefreshDiagnostics
                  reason={job.reason}
                  jobKey={job.job}
                  checks={job.diagnostics?.checks}
                  scope={job.diagnostics?.scope}
                  completedAt={job.checked_at}
                  quotes={job.quotes}
                />
              </li>
            ))}
          </ul>
        </div>
      )}
      <LeewayClosePanel />
    </details>
  );
}
