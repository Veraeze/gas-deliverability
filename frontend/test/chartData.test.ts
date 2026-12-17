import { describe, expect, it } from 'vitest'
import { backPressureSeries, compactNumber, deliverabilitySeries, logDomain, logTicks } from '../src/charts/chartData'
import type { AnalysisResponse } from '../src/types/api'
import completedJson from './fixtures/analysis-completed.json'

const completed = completedJson as AnalysisResponse

describe('deliverabilitySeries', () => {
  const series = deliverabilitySeries(completed)

  it('splits the curve into a solid tested part and dashed extrapolations that meet it', () => {
    const [low, high] = completed.curve!.tested_pwf_range_psia
    expect(series.tested.every((p) => p.y >= low && p.y <= high)).toBe(true)
    expect(series.extrapolatedLow.at(-1)).toEqual(series.tested[0] ?? series.extrapolatedLow.at(-1))
    expect(Math.min(...series.extrapolatedLow.map((p) => p.y))).toBe(0)
    expect(Math.max(...series.extrapolatedHigh.map((p) => p.y))).toBe(2000)
  })

  it('places AOF at zero flowing pressure', () => {
    expect(series.aof).toEqual({ q: completed.aof!.aof_mscf_d, y: 0 })
  })

  it('keeps every measured point with its fit flag', () => {
    expect(series.measured.map((p) => p.testId)).toEqual(['1', '2', '3', '4'])
    expect(series.measured.every((p) => p.used)).toBe(true)
  })

  it('draws no curve when the fit is rejected', () => {
    const rejected = { ...completed, status: 'fit_rejected', aof: null, curve: null } as AnalysisResponse
    const empty = deliverabilitySeries(rejected)
    expect(empty.tested).toEqual([])
    expect(empty.aof).toBeNull()
    expect(empty.measured).toHaveLength(4)
  })
})

describe('backPressureSeries', () => {
  const series = backPressureSeries(completed)

  it('uses slope 1/n and ends the extrapolation at AOF and Pr²', () => {
    expect(series.slope).toBeCloseTo(1 / completed.parameters.n, 10)
    expect(series.extrapolated[1]).toEqual({ q: completed.aof!.aof_mscf_d, y: 4_000_000 })
  })

  it('puts the fitted line through the model at the tested rates', () => {
    const { c, n } = completed.parameters
    for (const p of series.fitted) expect(c * p.y ** n).toBeCloseTo(p.q, 6)
  })
})

describe('log axis helpers', () => {
  it('rounds the domain out to powers of ten', () => {
    expect(logDomain([2608.9, 9387])).toEqual([1000, 10000])
    expect(logDomain([0, 640_000, 4_000_000])).toEqual([100_000, 10_000_000])
  })

  it('ticks at 1, 2 and 5 per decade', () => {
    expect(logTicks([1000, 10000])).toEqual([1000, 2000, 5000, 10000])
  })

  it('shortens large numbers', () => {
    expect(compactNumber(2_000_000)).toBe('2M')
    expect(compactNumber(10_000)).toBe('10k')
    expect(compactNumber(2500)).toBe('2,500')
  })
})
