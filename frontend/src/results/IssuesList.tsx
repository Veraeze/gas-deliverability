import type { Issue } from '../types/api'
import './IssuesList.css'

const FIELD_NAMES: Record<string, string> = {
  well_name: 'Well name',
  analysis_date: 'Analysis date',
  reservoir_pressure_psia: 'Reservoir pressure',
  test_id: 'Test ID',
  gas_rate_mscf_d: 'Gas rate',
  flowing_bhp_psia: 'Flowing BHP',
  n: 'Fit',
  r_squared_log: 'Fit',
  aof: 'AOF',
}

function location(issue: Issue): string {
  const field = issue.field ? FIELD_NAMES[issue.field] ?? issue.field : null
  if (issue.row !== null) {
    const who = issue.test_id ? `Test ${issue.test_id}` : `Row ${issue.row}`
    return field ? `${who} · ${field}` : who
  }
  return field ?? 'Test series'
}

interface Props {
  issues: Issue[]
}

/** Errors first, then warnings, each with where it applies. */
export function IssuesList({ issues }: Props) {
  const ordered = [...issues].sort((a, b) => Number(a.severity === 'warning') - Number(b.severity === 'warning'))
  return (
    <table className="issues">
      <caption className="visually-hidden">Validation errors and engineering warnings</caption>
      <thead className="visually-hidden">
        <tr>
          <th scope="col">Severity</th>
          <th scope="col">Applies to</th>
          <th scope="col">Message</th>
        </tr>
      </thead>
      <tbody>
        {ordered.map((issue, index) => (
          <tr key={index} className={`issues__row issues__row--${issue.severity}`}>
            <td className="issues__tag">
              <span className="num">{issue.severity === 'error' ? 'ERR' : 'WARN'}</span>
            </td>
            <td className="issues__where micro">{location(issue)}</td>
            <td className="issues__message">{issue.message}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
