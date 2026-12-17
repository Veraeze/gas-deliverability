// Turns an analysis response into the series the charts draw.
// Kept separate from the chart components so it can be tested directly.

import type { AnalysisResponse } from '../types/api'

export interface XY {
  q: number // gas rate, Mscf/d (horizontal axis on both charts)
  y: number // Pwf in psia, or Δp² in psia², depending on the chart
}

export interface MeasuredPoint extends XY {
  testId: string
  used: boolean
}

export interface CurveSeries {
  tested: XY[] // inside the tested Pwf range: drawn solid
  extrapolatedLow: XY[] // from Pwf = 0 (AOF) up to the lowest tested Pwf: dashed
  extrapolatedHigh: XY[] // from the highest tested Pwf up to Pr: dashed
  measured: MeasuredPoint[]
  aof: XY | null
  reservoirPressure: number
}

/** Deliverability (IPR) curve: rate on x, flowing pressure on y. */
export function deliverabilitySeries(result: AnalysisResponse): CurveSeries {
  const measured = result.observations.map((o) => ({
    q: o.gas_rate_mscf_d,
    y: o.flowing_bhp_psia,
    testId: o.test_id,
    used: o.use_in_fit,
  }))
  const reservoirPressure = result.summary.reservoir_pressure_psia
  if (!result.curve || !result.aof) {
    return { tested: [], extrapolatedLow: [], extrapolatedHigh: [], measured, aof: null, reservoirPressure }
  }

  const [low, high] = result.curve.tested_pwf_range_psia
  const toXY = (p: { gas_rate_mscf_d: number; flowing_bhp_psia: number }) => ({ q: p.gas_rate_mscf_d, y: p.flowing_bhp_psia })
  const points = result.curve.points
  // Each dashed segment shares its end point with the solid one, so the line has no gap.
  return {
    tested: points.filter((p) => p.within_tested_range).map(toXY),
    extrapolatedLow: points.filter((p) => p.flowing_bhp_psia <= low).map(toXY),
    extrapolatedHigh: points.filter((p) => p.flowing_bhp_psia >= high).map(toXY),
    measured,
    aof: { q: result.aof.aof_mscf_d, y: 0 },
    reservoirPressure,
  }
}

export interface BackPressureSeries {
  fitted: XY[] // across the tested rates: solid
  extrapolated: XY[] // from the highest tested rate out to AOF at Δp² = Pr²: dashed
  measured: MeasuredPoint[]
  reservoirPressureSquared: number
  slope: number // 1/n on log-log axes
}

/** Log-log back-pressure plot: Δp² against rate. The model is the straight line Δp² = (q / C)^(1/n). */
export function backPressureSeries(result: AnalysisResponse): BackPressureSeries {
  const { c, n } = result.parameters
  const measured = result.observations.map((o) => ({
    q: o.gas_rate_mscf_d,
    y: o.delta_p_squared_psia2,
    testId: o.test_id,
    used: o.use_in_fit,
  }))
  const reservoirPressureSquared = result.summary.reservoir_pressure_psia ** 2
  const base = { measured, reservoirPressureSquared, slope: 1 / n }
  if (result.status === 'fit_rejected' || !result.aof) return { ...base, fitted: [], extrapolated: [] }

  const used = result.observations.filter((o) => o.use_in_fit).map((o) => o.gas_rate_mscf_d)
  const qLow = Math.min(...used)
  const qHigh = Math.max(...used)
  const at = (q: number) => ({ q, y: (q / c) ** (1 / n) })
  return {
    ...base,
    fitted: [at(qLow), at(qHigh)],
    extrapolated: [at(qHigh), { q: result.aof.aof_mscf_d, y: reservoirPressureSquared }],
  }
}

/** Powers-of-ten bounds that contain every value, for log axes. */
export function logDomain(values: number[]): [number, number] {
  const positive = values.filter((v) => v > 0)
  return [10 ** Math.floor(Math.log10(Math.min(...positive))), 10 ** Math.ceil(Math.log10(Math.max(...positive)))]
}

/** 1, 2 and 5 times each power of ten inside the domain. */
export function logTicks([low, high]: [number, number]): number[] {
  const ticks: number[] = []
  for (let e = Math.floor(Math.log10(low)); e <= Math.ceil(Math.log10(high)); e++) {
    for (const m of [1, 2, 5]) {
      const v = m * 10 ** e
      if (v >= low && v <= high) ticks.push(v)
    }
  }
  return ticks
}

export function compactNumber(value: number): string {
  if (value >= 1e6) return `${+(value / 1e6).toPrecision(3)}M`
  if (value >= 1e4) return `${+(value / 1e3).toPrecision(3)}k`
  return new Intl.NumberFormat('en-US').format(value)
}
