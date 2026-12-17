import { SectionHeading } from '../components/SectionHeading'
import type { Issue } from '../types/api'
import { emptyRow, issuesFor, nextTestId, type ObservationRow } from './formState'
import './ObservationsTable.css'

interface Props {
  rows: ObservationRow[]
  issues: Issue[]
  onChange: (rows: ObservationRow[]) => void
}

const FIELDS = [
  { key: 'testId', field: 'test_id', label: 'Test', symbol: '', unit: '', numeric: false },
  { key: 'rate', field: 'gas_rate_mscf_d', label: 'Gas rate', symbol: 'q', unit: 'Mscf/d', numeric: true },
  { key: 'pwf', field: 'flowing_bhp_psia', label: 'Flowing BHP', symbol: 'Pwf', unit: 'psia', numeric: true },
] as const

export function ObservationsTable({ rows, issues, onChange }: Props) {
  const update = (key: string, patch: Partial<ObservationRow>) =>
    onChange(rows.map((row) => (row.key === key ? { ...row, ...patch } : row)))

  const used = rows.filter((r) => r.useInFit).length

  return (
    <section aria-labelledby="tests-heading" className="form-section">
      <SectionHeading title="Test observations"
        id="tests-heading"
        aside={<span className="num">{used} of {rows.length} in fit</span>}
      />
      <table className="obs-table">
        <thead>
          <tr>
            {FIELDS.map((f) => (
              <th key={f.key} scope="col" className="micro">
                {f.label}
                {f.symbol && (
                  <>
                    , <span className="sym">{f.symbol}</span>
                  </>
                )}
                {f.unit && <span className="obs-table__unit num">{f.unit}</span>}
              </th>
            ))}
            <th scope="col" className="micro obs-table__narrow" title="Untick to leave a test out of the fit">
              Fit
            </th>
            <th scope="col" className="obs-table__narrow">
              <span className="visually-hidden">Remove</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => {
            const rowNumber = index + 1
            const name = row.testId.trim() ? `test ${row.testId.trim()}` : `row ${rowNumber}`
            return (
              <tr key={row.key} className={row.useInFit ? undefined : 'obs-table__row--excluded'}>
                {FIELDS.map((f) => {
                  const cellIssues = issuesFor(issues, rowNumber, f.field)
                  const severity = cellIssues.some((i) => i.severity === 'error') ? 'error' : cellIssues.length ? 'warning' : ''
                  return (
                    <td key={f.key} className={severity ? `obs-table__cell--${severity}` : undefined}>
                      <input
                        className={f.numeric ? 'num' : undefined}
                        aria-label={`${f.label} for ${name}`}
                        inputMode={f.numeric ? 'decimal' : undefined}
                        autoComplete="off"
                        value={row[f.key]}
                        aria-invalid={severity === 'error' || undefined}
                        title={cellIssues.map((i) => i.message).join('\n') || undefined}
                        onChange={(event) => update(row.key, { [f.key]: event.target.value })}
                      />
                    </td>
                  )
                })}
                <td className="obs-table__narrow">
                  <input
                    type="checkbox"
                    checked={row.useInFit}
                    aria-label={`Use ${name} in fit`}
                    onChange={(event) => update(row.key, { useInFit: event.target.checked })}
                  />
                </td>
                <td className="obs-table__narrow">
                  <button
                    type="button"
                    className="obs-table__remove"
                    aria-label={`Remove ${name}`}
                    onClick={() => onChange(rows.filter((r) => r.key !== row.key))}
                  >
                    ×
                  </button>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <div className="obs-table__actions">
        <button type="button" className="text-button" onClick={() => onChange([...rows, emptyRow(nextTestId(rows))])}>
          + Add test
        </button>
      </div>
    </section>
  )
}
