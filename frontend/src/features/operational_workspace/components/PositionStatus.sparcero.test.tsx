import { render, screen } from '@testing-library/react';
import { position } from '../../../test/positionFixture';
import { PositionQuoteBasis, QuoteStatus } from './PositionStatus';

it('labels older Sparcero closes as indicative and retains source venue and original date', () => {
  const p = position({
    quote_source: 'SPARCERO',
    quote_reference_price_type: 'PREVIOUS_CLOSE',
    quote_venue_mic: 'XSTU',
    quote_observed_at: '2026-12-23T19:16:00Z',
    quote_age_seconds: 432000,
    quote_delay_seconds: 900,
    valuation_status: 'INDICATIVE',
    analysis_warning: 'OUTDATED_QUOTE_INDICATIVE_ANALYSIS_ONLY',
  });
  render(
    <>
      <QuoteStatus position={p} />
      <PositionQuoteBasis position={p} />
    </>,
  );
  expect(screen.getByText('Produktkurs: Schlusskurs (indikativ), veraltet')).toBeInTheDocument();
  expect(screen.getByText(/Data by Sparcero.*XSTU.*Kurszeitpunkt/)).toBeInTheDocument();
  expect(screen.queryByText('Produktkurs: Aktuell')).not.toBeInTheDocument();
});
