import { displayDecimal } from '../services/displayDecimal';
import type { PositionValuationBasis } from '../types/api';

export function AverageEntryPrice({
  value,
  basis,
  details = false,
}: {
  value: string | null | undefined;
  basis?: PositionValuationBasis | null;
  details?: boolean;
}) {
  const price = displayDecimal(value, 4);
  if (!price) return <>—</>;
  const currency = basis?.currency_status === 'KNOWN' && basis.cost_basis_currency;
  return (
    <>
      <span className="tabular-nums [overflow-wrap:anywhere]">
        {price.approximate && !/^[<>]/.test(price.text) && '≈ '}
        {price.text} {currency || '· Währung offen'}
      </span>
      {details && price.approximate && (
        <span className="block text-xs text-slate-400 [overflow-wrap:anywhere]">
          Ungerundeter Anzeigewert {value}
        </span>
      )}
    </>
  );
}
