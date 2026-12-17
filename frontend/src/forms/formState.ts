// The form keeps exactly what the user typed, as text. Text is turned into
// numbers only when the request is built, and nothing is ever corrected:
// a value that is not a plain number is reported, not guessed at.

import type { AnalysisRequest, Issue } from '../types/api'

export interface ObservationRow {
  key: string // stable React key; never sent to the server
  testId: string
  rate: string
  pwf: string
  useInFit: boolean
}

export interface AnalysisForm {
  wellName: string
  fieldName: string
  reservoirZone: string
  analysisDate: string
  reservoirPressure: string
  observations: ObservationRow[]
}

let nextKey = 1
export const newRowKey = () => `row-${nextKey++}`

export function emptyRow(testId: string): ObservationRow {
  return { key: newRowKey(), testId, rate: '', pwf: '', useInFit: true }
}

export function todayIso(now = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

export function blankForm(): AnalysisForm {
  return {
    wellName: '',
    fieldName: '',
    reservoirZone: '',
    analysisDate: todayIso(),
    reservoirPressure: '',
    observations: ['1', '2', '3', '4'].map(emptyRow),
  }
}

/** Synthetic four-point test (dataset B in the backend tests). Clearly labelled as synthetic. */
export function exampleForm(): AnalysisForm {
  const rows: [string, string][] = [
    ['2608.9', '1800'],
    ['4096.7', '1600'],
    ['5692.1', '1400'],
    ['6625.2', '1200'],
  ]
  return {
    wellName: 'SYN-1',
    fieldName: 'Synthetic field',
    reservoirZone: 'Demo sand',
    analysisDate: todayIso(),
    reservoirPressure: '2000',
    observations: rows.map(([rate, pwf], i) => ({ key: newRowKey(), testId: String(i + 1), rate, pwf, useInFit: true })),
  }
}

/** Next sequence number: one more than the largest numeric test ID, or the row count + 1. */
export function nextTestId(rows: ObservationRow[]): string {
  const numbers = rows.map((r) => Number(r.testId.trim())).filter((n) => Number.isInteger(n) && n > 0)
  return String(numbers.length ? Math.max(...numbers) + 1 : rows.length + 1)
}

const PLAIN_NUMBER = /^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/

type Parsed = { ok: true; value: number | null } | { ok: false; reason: string }

/** "" -> null (the server reports it as missing); "1,800" or "abc" -> rejected. */
export function parseNumber(text: string): Parsed {
  const trimmed = text.trim()
  if (trimmed === '') return { ok: true, value: null }
  if (!PLAIN_NUMBER.test(trimmed)) return { ok: false, reason: 'must be a plain number (digits and a decimal point, no commas or units)' }
  const value = Number(trimmed)
  if (!Number.isFinite(value)) return { ok: false, reason: 'is too large to be a finite number' }
  return { ok: true, value }
}

const blankToNull = (text: string) => (text.trim() === '' ? null : text.trim())

export interface BuiltRequest {
  request: AnalysisRequest
  /** Problems found before sending. If any exist the request is not sent. */
  issues: Issue[]
}

export function buildRequest(form: AnalysisForm): BuiltRequest {
  const issues: Issue[] = []

  const numberField = (text: string, label: string, field: string, row: number | null, testId: string | null) => {
    const parsed = parseNumber(text)
    if (parsed.ok) return parsed.value
    const prefix = row === null ? '' : testId ? `Test ${testId}: ` : `Row ${row}: `
    issues.push({
      severity: 'error',
      code: 'NOT_A_NUMBER',
      message: `${prefix}${label} ${parsed.reason}.`.replace(/^./, (c) => c.toUpperCase()),
      test_id: testId,
      row,
      field,
    })
    return null
  }

  const request: AnalysisRequest = {
    well: {
      well_name: blankToNull(form.wellName),
      field_name: blankToNull(form.fieldName),
      reservoir_zone: blankToNull(form.reservoirZone),
      analysis_date: blankToNull(form.analysisDate),
    },
    reservoir_pressure_psia: numberField(form.reservoirPressure, 'average reservoir pressure', 'reservoir_pressure_psia', null, null),
    observations: form.observations.map((obs, index) => {
      const row = index + 1
      const testId = blankToNull(obs.testId)
      return {
        test_id: testId,
        gas_rate_mscf_d: numberField(obs.rate, 'gas rate', 'gas_rate_mscf_d', row, testId),
        flowing_bhp_psia: numberField(obs.pwf, 'flowing bottom-hole pressure', 'flowing_bhp_psia', row, testId),
        use_in_fit: obs.useInFit,
      }
    }),
  }

  return { request, issues }
}

/** Issues that belong to a given form row (1-based) and field. */
export function issuesFor(issues: Issue[], row: number | null, field: string): Issue[] {
  return issues.filter((i) => i.row === row && i.field === field)
}
