/** Format owner decimals without converting their significant digits to binary floats.
 * Display only. Never feed these rounded values into totals, filters or rule checks.
 */
export function displayDecimal(value: string | null | undefined, digits: 4 | 10 = 10) {
  if (typeof value !== 'string' || value.length > 120) return null;
  const match = /^([+-]?)(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?$/.exec(value);
  if (!match) return null;
  const exponent = Number(match[4] ?? 0);
  if (Math.abs(exponent) > 120) return null;

  const magnitude = BigInt(match[2] + (match[3] ?? ''));
  const shift = digits + exponent - (match[3]?.length ?? 0);
  const divisor = 10n ** BigInt(Math.max(-shift, 0));
  const scaled = magnitude * 10n ** BigInt(Math.max(shift, 0));
  const rounded = (scaled + divisor / 2n) / divisor;
  const approximate = scaled % divisor !== 0n;
  const sign = match[1] === '-' && magnitude > 0n ? '-' : '';
  if (rounded === 0n && magnitude > 0n) {
    return { text: (sign ? '> -' : '< ') + '0,' + '0'.repeat(digits - 1) + '1', approximate };
  }
  const scale = 10n ** BigInt(digits);
  const whole = new Intl.NumberFormat('de-DE').format(rounded / scale);
  const fraction = String(rounded % scale)
    .padStart(digits, '0')
    .replace(/0+$/, '');
  return { text: sign + whole + (fraction ? ',' + fraction : ''), approximate };
}
