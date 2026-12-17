import { describe, expect, it } from 'vitest'
import { blankForm, buildRequest, exampleForm, nextTestId, parseNumber, todayIso } from '../src/forms/formState'

describe('parseNumber', () => {
  it('turns blank into null so the server reports it as missing', () => {
    expect(parseNumber('  ')).toEqual({ ok: true, value: null })
  })

  it('accepts plain numbers', () => {
    expect(parseNumber('2608.9')).toEqual({ ok: true, value: 2608.9 })
    expect(parseNumber(' 1800 ')).toEqual({ ok: true, value: 1800 })
    expect(parseNumber('1.5e3')).toEqual({ ok: true, value: 1500 })
  })

  it('never guesses at text that is not a plain number', () => {
    for (const text of ['1,800', '1800 psia', 'abc', '0x10', 'Infinity', 'NaN']) {
      expect(parseNumber(text).ok).toBe(false)
    }
  })

  it('rejects numbers too large to be finite instead of sending null', () => {
    expect(parseNumber('1e999').ok).toBe(false)
  })
})

describe('buildRequest', () => {
  it('builds the API request from the example form', () => {
    const { request, issues } = buildRequest(exampleForm())
    expect(issues).toEqual([])
    expect(request.reservoir_pressure_psia).toBe(2000)
    expect(request.observations).toHaveLength(4)
    expect(request.observations[0]).toEqual({ test_id: '1', gas_rate_mscf_d: 2608.9, flowing_bhp_psia: 1800, use_in_fit: true })
    expect(request.well.well_name).toBe('SYN-1')
  })

  it('reports text in number fields against the right row', () => {
    const form = exampleForm()
    form.observations[2].rate = '5,692'
    const { issues } = buildRequest(form)
    expect(issues).toHaveLength(1)
    expect(issues[0]).toMatchObject({ row: 3, test_id: '3', field: 'gas_rate_mscf_d', severity: 'error' })
    expect(issues[0].message).toMatch(/^Test 3: gas rate must be a plain number/)
  })

  it('sends blank optional fields as null and keeps excluded points', () => {
    const form = blankForm()
    form.observations[1].useInFit = false
    const { request } = buildRequest(form)
    expect(request.well.field_name).toBeNull()
    expect(request.observations[1].use_in_fit).toBe(false)
    expect(request.observations[1].gas_rate_mscf_d).toBeNull()
  })
})

describe('helpers', () => {
  it('numbers new tests after the highest existing ID', () => {
    const rows = exampleForm().observations
    expect(nextTestId(rows)).toBe('5')
  })

  it('formats today as a local ISO date', () => {
    expect(todayIso(new Date(2026, 11, 17, 23, 30))).toBe('2026-12-17')
  })
})
