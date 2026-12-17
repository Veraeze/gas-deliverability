import { chart } from './chartTheme'

interface Props {
  cx?: number
  cy?: number
  payload?: { used?: boolean }
}

/** Filled circle for a point used in the fit, hollow for an excluded point. */
export function MeasuredPointShape({ cx, cy, payload }: Props) {
  if (cx === undefined || cy === undefined) return null
  const used = payload?.used !== false
  return <circle cx={cx} cy={cy} r={4.5} fill={used ? chart.ink : chart.sheet} stroke={chart.ink} strokeWidth={1.5} />
}

export function MarkerShape({ cx, cy }: Props) {
  if (cx === undefined || cy === undefined) return null
  return <circle cx={cx} cy={cy} r={5} fill={chart.sheet} stroke={chart.signal} strokeWidth={2} />
}
