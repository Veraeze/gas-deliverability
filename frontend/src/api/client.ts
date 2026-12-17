import type { AnalysisRequest, AnalysisResponse, Issue, ScenarioResponse, ValidationFailure } from '../types/api'

// Every call resolves to one of three outcomes, so components never have
// to inspect HTTP status codes themselves.
export type ApiResult<T> =
  | { kind: 'ok'; data: T }
  | { kind: 'invalid'; issues: Issue[] } // HTTP 422: the inputs cannot be analysed
  | { kind: 'failed'; message: string } // server unreachable or unexpected reply

export function analyse(request: AnalysisRequest): Promise<ApiResult<AnalysisResponse>> {
  return postJson<AnalysisResponse>('/api/analyses', request)
}

/** Predicted rate at one flowing pressure. The server re-runs the analysis from the same inputs. */
export function scenario(analysis: AnalysisRequest, flowingBhpPsia: number | null): Promise<ApiResult<ScenarioResponse>> {
  return postJson<ScenarioResponse>('/api/scenarios', { analysis, flowing_bhp_psia: flowingBhpPsia })
}

export interface ReportFile {
  blob: Blob
  filename: string
}

/** The PDF report for the same inputs. */
export async function report(analysis: AnalysisRequest): Promise<ApiResult<ReportFile>> {
  const outcome = await post('/api/reports', analysis)
  if (outcome.kind !== 'response') return outcome
  const disposition = outcome.response.headers.get('Content-Disposition') ?? ''
  const filename = /filename="([^"]+)"/.exec(disposition)?.[1] ?? 'deliverability-report.pdf'
  return { kind: 'ok', data: { blob: await outcome.response.blob(), filename } }
}

async function postJson<T>(path: string, body: unknown): Promise<ApiResult<T>> {
  const outcome = await post(path, body)
  if (outcome.kind !== 'response') return outcome
  return { kind: 'ok', data: (await outcome.response.json()) as T }
}

type PostOutcome = { kind: 'response'; response: Response } | Exclude<ApiResult<never>, { kind: 'ok' }>

async function post(path: string, body: unknown): Promise<PostOutcome> {
  let response: Response
  try {
    response = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  } catch {
    return { kind: 'failed', message: 'Server unreachable. Is the backend running on port 8000?' }
  }

  if (response.status === 422) {
    const failure = (await response.json()) as ValidationFailure
    return { kind: 'invalid', issues: failure.issues }
  }
  if (!response.ok) {
    return { kind: 'failed', message: `Unexpected server error (HTTP ${response.status}).` }
  }
  return { kind: 'response', response }
}
