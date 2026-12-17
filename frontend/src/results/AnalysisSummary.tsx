import type { AnalysisResponse } from '../types/api'
import { fixed, longDate } from '../lib/format'
import './AnalysisSummary.css'

const STATUS_TEXT = {
  completed: 'Completed',
  completed_with_warnings: 'Completed with warnings',
  fit_rejected: 'Fit rejected',
} as const

export function AnalysisSummary({ result }: { result: AnalysisResponse }) {
  const { summary, status } = result
  const warnings = result.issues.filter((i) => i.severity === 'warning').length
  const location = [summary.well.field_name, summary.well.reservoir_zone].filter(Boolean).join(' · ')

  return (
    <dl className="summary">
      <div className="summary__cell summary__cell--well">
        <dt className="micro">Well</dt>
        <dd>
          <strong>{summary.well.well_name}</strong>
          {location && <span className="summary__sub">{location}</span>}
          <span className="summary__sub num">{longDate(summary.well.analysis_date)}</span>
        </dd>
      </div>
      <div className="summary__cell">
        <dt className="micro">Reservoir pressure</dt>
        <dd className="num">
          {fixed(summary.reservoir_pressure_psia)} <span className="summary__unit">psia</span>
        </dd>
      </div>
      <div className="summary__cell">
        <dt className="micro">Observations</dt>
        <dd className="num">
          {summary.observations_used} <span className="summary__unit">of {summary.observations_supplied} used</span>
        </dd>
      </div>
      <div className="summary__cell">
        <dt className="micro">Status</dt>
        <dd>
          <span className={`stamp stamp--${status}`}>{STATUS_TEXT[status]}</span>
          {warnings > 0 && <span className="summary__sub num">{warnings} warning{warnings === 1 ? '' : 's'}</span>}
        </dd>
      </div>
    </dl>
  )
}
