import { displayDecimal } from './displayDecimal';

it.each([
  ['1.333333333333333333333333333', '1,3333', true],
  ['0', '0', false],
  ['0E-10', '0', false],
  ['1.230000E+2', '123', false],
  ['12345e-5', '0,1235', true],
  ['1E-11', '< 0,0001', true],
  ['-9.99995', '-10', true],
  ['9007199254740993.0000499999999999999999999', '9.007.199.254.740.993', true],
  ['9007199254740993.0000500000000000000000000', '9.007.199.254.740.993,0001', true],
] as const)(
  'presents %s at four decimals without converting the amount to a float',
  (raw, text, approximate) => {
    expect(displayDecimal(raw, 4)).toEqual({ text, approximate });
  },
);

it.each([null, undefined, '', 'not a price', 'NaN', 'Infinity', '1e1000000'])(
  'does not mistake an unavailable or malformed value for zero (%s)',
  (raw) => expect(displayDecimal(raw, 4)).toBeNull(),
);
