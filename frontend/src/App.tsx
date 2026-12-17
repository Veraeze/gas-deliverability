import { useState } from 'react'
import { analyse } from './api/client'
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
import type { AnalysisResponse, Issue } from './types/api'
import './App.css'

type Phase =
  | { kind: 'idle' }
  | { kind: 'running' }
  | { kind: 'invalid'; issues: Issue[] }
  | { kind: 'failed'; message: string }
  | { kind: 'done'; result: AnalysisResponse; sentRequest: string }

export default function App() {
  const [form, setForm] = useState<AnalysisForm>(blankForm)
  const [phase, setPhase] = useState<Phase>({ kind: 'idle' })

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
    const outcome = await analyse(request)
    if (outcome.kind === 'ok') setPhase({ kind: 'done', result: outcome.data, sentRequest: JSON.stringify(request) })
    else if (outcome.kind === 'invalid') setPhase({ kind: 'invalid', issues: outcome.issues })
    else setPhase({ kind: 'failed', message: outcome.message })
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
                <SectionHeading title="Summary" id="summary-heading" />
                <AnalysisSummary result={phase.result} />
              </section>
              <section aria-labelledby="params-heading" className="results__section">
                <SectionHeading title="Deliverability" id="params-heading" />
                <ParametersPanel result={phase.result} />
              </section>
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
