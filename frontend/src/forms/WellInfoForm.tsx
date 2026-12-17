import { Field } from '../components/Field'
import { SectionHeading } from '../components/SectionHeading'
import type { Issue } from '../types/api'
import { issuesFor, type AnalysisForm } from './formState'

interface Props {
  form: AnalysisForm
  issues: Issue[]
  onChange: (patch: Partial<AnalysisForm>) => void
}

export function WellInfoForm({ form, issues, onChange }: Props) {
  return (
    <section aria-labelledby="well-heading" className="form-section">
      <SectionHeading title="Well" id="well-heading" />
      <div className="cell-grid cell-grid--2">
        <Field label="Well name or ID" required value={form.wellName} issues={issuesFor(issues, null, 'well_name')} onChange={(wellName) => onChange({ wellName })} />
        <Field label="Analysis date" required type="date" value={form.analysisDate} issues={issuesFor(issues, null, 'analysis_date')} onChange={(analysisDate) => onChange({ analysisDate })} />
        <Field label="Field" value={form.fieldName} placeholder="Optional" issues={issuesFor(issues, null, 'field_name')} onChange={(fieldName) => onChange({ fieldName })} />
        <Field label="Reservoir or zone" value={form.reservoirZone} placeholder="Optional" issues={issuesFor(issues, null, 'reservoir_zone')} onChange={(reservoirZone) => onChange({ reservoirZone })} />
      </div>
    </section>
  )
}
