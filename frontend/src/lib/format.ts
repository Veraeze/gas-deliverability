// Number formatting for engineering display. Values are never rounded
// before calculation, only when shown.

const grouped = (decimals: number) =>
  new Intl.NumberFormat('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })

/** Fixed decimals with thousands separators: 9387.31 -> "9,387.3" */
export function fixed(value: number, decimals = 0): string {
  return grouped(decimals).format(value)
}

/** Signed fixed decimals: 1.19 -> "+1.19", -3.36 -> "−3.36" (true minus sign). */
export function signed(value: number, decimals = 2): string {
  const text = fixed(Math.abs(value), decimals)
  if (Number(text.replace(/,/g, '')) === 0) return fixed(0, decimals)
  return `${value > 0 ? '+' : '\u2212'}${text}`
}

/**
 * Scientific notation as mantissa and exponent, for values like C that can
 * be very small: 0.0684616 -> { mantissa: "6.846", exponent: -2 }.
 */
export function scientific(value: number, significant = 4): { mantissa: string; exponent: number } {
  if (value === 0) return { mantissa: '0', exponent: 0 }
  const [mantissa, exponent] = value.toExponential(significant - 1).split('e')
  return { mantissa, exponent: Number(exponent) }
}

/** Percent from a fraction: 0.64 -> "64%". */
export function percent(fraction: number, decimals = 0): string {
  return `${fixed(fraction * 100, decimals)}%`
}

/** ISO date to "17 Dec 2026". Parsed as text so no time zone can shift the day. */
export function longDate(iso: string): string {
  const [year, month, day] = iso.split('-').map(Number)
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
  return `${day} ${months[month - 1]} ${year}`
}
