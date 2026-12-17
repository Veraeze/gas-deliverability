import { useState } from 'react'
import { analyse, report } from './api/client'
import { BackPressurePlot } from './charts/BackPressurePlot'
import { backPressureSeries } from './charts/chartData'
import { ChartLegend } from './charts/ChartLegend'
import { DeliverabilityCurve } from './charts/DeliverabilityCurve'
import './charts/Charts.css'
import { SectionHeading } from './components/SectionHeading'
import { TitleBlock } from './components/TitleBlock'
import { ObservationsTable } from './forms/ObservationsTable'
import { ReservoirForm } from './forms/ReservoirForm'
import { WellInfoForm } from './forms/WellInfoForm'
import { blankForm, buildRequest, exampleForm, type AnalysisForm } from './forms/formState'
import { AnalysisSummary } from './results/AnalysisSummary'
import { EmptyState } from './results/EmptyState'
import { FitTable } from './results/FitTable'
import { IssuesList } from './results/IssuesList'
import { LimitationsNote } from './results/LimitationsNote'
import { ParametersPanel } from './results/ParametersPanel'
import { PressureCalculator } from './results/PressureCalculator'
import type { AnalysisRequest, AnalysisResponse, Issue, ScenarioResponse } from './types/api'
import './App.css'

type Phase =
  | { kind: 'idle' }
  | { kind: 'running' }
  | { kind: 'invalid'; issues: Issue[] }
  | { kind: 'failed'; message: string }
  | { kind: 'done'; result: AnalysisResponse; sentRequest: string; request: AnalysisRequest }

export default function App() {
  const [form, setForm] = useState<AnalysisForm>(blankForm)
  const [phase, setPhase] = useState<Phase>({ kind: 'idle' })
  const [selected, setSelected] = useState<ScenarioResponse | null>(null)
  const [reportState, setReportState] = useState<{ busy: boolean; error: string | null }>({ busy: false, error: null })

  const patch = (changes: Partial<AnalysisForm>) => setForm((current) => ({ ...current, ...changes }))

  // Issues shown against the form cells: input errors, or warnings from the last analysis.
  const formIssues = phase.kind === 'invalid' ? phase.issues : phase.kind === 'done' ? phase.result.issues : []

  const isStale = phase.kind === 'done' && JSON.stringify(buildRequest(form).request) !== phase.sentRequest

  async function runAnalysis() {
    const { request, issues } = buildRequest(form)
    if (issues.length > 0) {
      setPhase({ kind: 'invalid', issues })
      return
    }
    setPhase({ kind: 'running' })
    setSelected(null)
    setReportState({ busy: false, error: null })
    const outcome = await analyse(request)
    if (outcome.kind === 'ok') setPhase({ kind: 'done', result: outcome.data, sentRequest: JSON.stringify(request), request })
    else if (outcome.kind === 'invalid') setPhase({ kind: 'invalid', issues: outcome.issues })
    else setPhase({ kind: 'failed', message: outcome.message })
  }

  async function downloadReport(request: AnalysisRequest) {
    setReportState({ busy: true, error: null })
    const outcome = await report(request)
    if (outcome.kind !== 'ok') {
      setReportState({ busy: false, error: outcome.kind === 'failed' ? outcome.message : 'Report could not be built from these inputs.' })
      return
    }
    const url = URL.createObjectURL(outcome.data.blob)
    const link = document.createElement('a')
    link.href = url
    link.download = outcome.data.filename
    link.click()
    URL.revokeObjectURL(url)
    setReportState({ busy: false, error: null })
  }

  function loadExample() {
    setForm(exampleForm())
    setPhase({ kind: 'idle' })
  }

  function clearForm() {
    setForm(blankForm())
    setPhase({ kind: 'idle' })
  }

  return (
    <div className="sheet">
      <TitleBlock wellName={form.wellName} fieldName={form.fieldName} reservoirZone={form.reservoirZone} analysisDate={form.analysisDate} />

      <div className="layout">
        <form
          className="inputs"
          aria-label="Analysis inputs"
          noValidate
          onSubmit={(event) => {
            event.preventDefault()
            void runAnalysis()
          }}
        >
          <WellInfoForm form={form} issues={formIssues} onChange={patch} />
          <ReservoirForm form={form} issues={formIssues} onChange={patch} />
          <ObservationsTable rows={form.observations} issues={formIssues} onChange={(observations) => patch({ observations })} />

          <div className="inputs__actions">
            <button type="submit" className="primary-button" disabled={phase.kind === 'running'}>
              {phase.kind === 'running' ? 'Analysing…' : 'Run analysis'}
            </button>
            <button type="button" className="text-button" onClick={loadExample}>
              Load example
            </button>
            <button type="button" className="text-button text-button--quiet" onClick={clearForm}>
              Clear
            </button>
          </div>
        </form>

        <main className="results" aria-live="polite" aria-busy={phase.kind === 'running'}>
          {phase.kind === 'idle' && <EmptyState onLoadExample={loadExample} />}

          {phase.kind === 'running' && <p className="results__status">Fitting…</p>}

          {phase.kind === 'failed' && (
            <div className="notice notice--error" role="alert">
              {phase.message}
            </div>
          )}

          {phase.kind === 'invalid' && (
            <section aria-labelledby="check-heading">
              <SectionHeading title="Input check" id="check-heading" />
              <p className="results__lead">
                <strong>Not run.</strong> {countErrors(phase.issues)} to fix.
              </p>
              <IssuesList issues={phase.issues} />
            </section>
          )}

          {phase.kind === 'done' && (
            <>
              {isStale && (
                <div className="notice notice--stale" role="status">
                  Inputs changed. Run again to update.
                </div>
              )}
              <section aria-labelledby="summary-heading" className="results__section">
                <SectionHeading
                  title="Summary"
                  id="summary-heading"
                  aside={
                    <button type="button" className="text-button" disabled={reportState.busy} onClick={() => void downloadReport(phase.request)}>
                      {reportState.busy ? 'Preparing PDF…' : 'Download report (PDF)'}
                    </button>
                  }
                />
                {reportState.error && (
                  <div className="notice notice--error" role="alert">
                    {reportState.error}
                  </div>
                )}
                <AnalysisSummary result={phase.result} />
              </section>
              <section aria-labelledby="params-heading" className="results__section">
                <SectionHeading title="Deliverability" id="params-heading" />
                <ParametersPanel result={phase.result} />
              </section>
              <section aria-labelledby="curves-heading" className="results__section">
                <SectionHeading title="Curves" id="curves-heading" />
                <div className="charts">
                  <div className="charts__panel">
                    <p className="micro charts__title">Deliverability</p>
                    <DeliverabilityCurve
                      result={phase.result}
                      selected={selected ? { q: selected.gas_rate_mscf_d, pwf: selected.flowing_bhp_psia } : null}
                    />
                  </div>
                  <div className="charts__panel">
                    <p className="micro charts__title">
                      Back-pressure, log–log <span className="num charts__slope">· slope 1/n = {backPressureSeries(phase.result).slope.toFixed(3)}</span>
                    </p>
                    <BackPressurePlot result={phase.result} />
                  </div>
                </div>
                <ChartLegend />
              </section>
              {phase.result.status !== 'fit_rejected' && (
                <section aria-labelledby="rate-heading" className="results__section">
                  <SectionHeading title="Rate at pressure" id="rate-heading" />
                  <PressureCalculator
                    analysis={phase.request}
                    reservoirPressure={phase.result.summary.reservoir_pressure_psia}
                    onResult={setSelected}
                  />
                </section>
              )}
              <section aria-labelledby="fit-heading" className="results__section">
                <SectionHeading title="Test fit" id="fit-heading" />
                <FitTable result={phase.result} />
              </section>
              <section aria-labelledby="notes-heading" className="results__section">
                <SectionHeading title="Warnings" id="notes-heading" aside={<span className="num">{phase.result.issues.length}</span>} />
                {phase.result.issues.length > 0 ? (
                  <IssuesList issues={phase.result.issues} />
                ) : (
                  <p className="results__clear">No warnings.</p>
                )}
              </section>
              <section aria-labelledby="limits-heading" className="results__section">
                <SectionHeading title="Limitations" id="limits-heading" />
                <LimitationsNote limitations={phase.result.limitations} />
              </section>
            </>
          )}
        </main>
      </div>
    </div>
  )
}

function countErrors(issues: Issue[]): string {
  const errors = issues.filter((i) => i.severity === 'error').length
  return `${errors} error${errors === 1 ? '' : 's'}`
}
