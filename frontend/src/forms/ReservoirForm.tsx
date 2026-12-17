import { Field } from '../components/Field'
import { SectionHeading } from '../components/SectionHeading'
import type { Issue } from '../types/api'
import { issuesFor, type AnalysisForm } from './formState'

interface Props {
  form: AnalysisForm
  issues: Issue[]
  onChange: (patch: Partial<AnalysisForm>) => void
}

export function ReservoirForm({ form, issues, onChange }: Props) {
  return (
    <section aria-labelledby="reservoir-heading" className="form-section">
      <SectionHeading title="Reservoir" id="reservoir-heading" />
      <div className="cell-grid">
        <Field
          label={<>Average reservoir pressure, <span className="sym">P̄r</span></>}
          required
          numeric
          unit="psia"
          value={form.reservoirPressure}
          hint="Absolute, not gauge."
          issues={issuesFor(issues, null, 'reservoir_pressure_psia')}
          onChange={(reservoirPressure) => onChange({ reservoirPressure })}
        />
      </div>
    </section>
  )
}
