import { describe, expect, it } from 'vitest'
import { fixed, longDate, percent, scientific, signed } from '../src/lib/format'

describe('format', () => {
  it('groups thousands with fixed decimals', () => {
    expect(fixed(9387.310768, 0)).toBe('9,387')
    expect(fixed(2608.9, 1)).toBe('2,608.9')
  })

  it('signs residuals with a true minus sign', () => {
    expect(signed(1.186, 2)).toBe('+1.19')
    expect(signed(-3.3646, 2)).toBe('\u22123.36')
    expect(signed(-0.0001, 2)).toBe('0.00')
  })

  it('splits small coefficients into mantissa and exponent', () => {
    expect(scientific(0.06846160231)).toEqual({ mantissa: '6.846', exponent: -2 })
    expect(scientific(0.05)).toEqual({ mantissa: '5.000', exponent: -2 })
  })

  it('formats fractions as percent', () => {
    expect(percent(0.64)).toBe('64%')
  })

  it('formats ISO dates without time-zone shifts', () => {
    expect(longDate('2026-12-17')).toBe('17 Dec 2026')
    expect(longDate('2026-01-01')).toBe('1 Jan 2026')
  })
})
