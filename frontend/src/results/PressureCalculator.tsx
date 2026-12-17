import { useState } from 'react'
import { scenario } from '../api/client'
import { Field } from '../components/Field'
import { parseNumber } from '../forms/formState'
import { fixed } from '../lib/format'
import type { AnalysisRequest, Issue, ScenarioResponse } from '../types/api'
import './PressureCalculator.css'

interface Props {
  analysis: AnalysisRequest // the inputs the results on screen came from
  reservoirPressure: number
  onResult: (result: ScenarioResponse | null) => void
}

export function PressureCalculator({ analysis, reservoirPressure, onResult }: Props) {
  const [pwf, setPwf] = useState('')
  const [result, setResult] = useState<ScenarioResponse | null>(null)
  const [issues, setIssues] = useState<Issue[]>([])
  const [busy, setBusy] = useState(false)

  async function calculate() {
    const parsed = parseNumber(pwf)
    if (!parsed.ok || parsed.value === null) {
      show(null, [fieldIssue(parsed.ok ? 'Enter a pressure.' : `Pressure ${parsed.reason}.`)])
      return
    }
    setBusy(true)
    const outcome = await scenario(analysis, parsed.value)
    setBusy(false)
    if (outcome.kind === 'ok') show(outcome.data, [])
    else if (outcome.kind === 'invalid') show(null, outcome.issues.map((i) => ({ ...i, field: 'flowing_bhp_psia', row: null })))
    else show(null, [fieldIssue(outcome.message)])
  }

  function show(next: ScenarioResponse | null, nextIssues: Issue[]) {
    setResult(next)
    setIssues(nextIssues)
    onResult(next)
  }

  return (
    <form
      className="calculator"
      noValidate
      onSubmit={(event) => {
        event.preventDefault()
        void calculate()
      }}
    >
      <div className="calculator__input">
        <Field
          label={<>Flowing BHP, <span className="sym">Pwf</span></>}
          numeric
          unit="psia"
          value={pwf}
          placeholder={`0 to ${fixed(reservoirPressure)}`}
          issues={issues}
          onChange={setPwf}
        />
        <button type="submit" className="primary-button primary-button--small" disabled={busy}>
          Calculate
        </button>
      </div>
      <output className="calculator__result" aria-live="polite">
        {result ? (
          <>
            <span className="micro">Predicted rate</span>
            <span className="calculator__value num">
              {fixed(result.gas_rate_mscf_d)} <span className="calculator__unit">Mscf/d</span>
            </span>
            <span className={`calculator__range ${result.within_tested_range ? '' : 'calculator__range--out'}`}>
              {result.within_tested_range ? 'Within tested range' : 'Extrapolated'}
            </span>
          </>
        ) : (
          <span className="calculator__empty">Rate at any Pwf from 0 to P̄r.</span>
        )}
      </output>
    </form>
  )
}

function fieldIssue(message: string): Issue {
  return { severity: 'error', code: 'SCENARIO_INPUT', message, test_id: null, row: null, field: 'flowing_bhp_psia' }
}
