import type { AnalysisRequest, AnalysisResponse, Issue, ValidationFailure } from '../types/api'

// Every call resolves to one of three outcomes, so components never have
// to inspect HTTP status codes themselves.
export type ApiResult<T> =
  | { kind: 'ok'; data: T }
  | { kind: 'invalid'; issues: Issue[] } // HTTP 422: the inputs cannot be analysed
  | { kind: 'failed'; message: string } // server unreachable or unexpected reply

export function analyse(request: AnalysisRequest): Promise<ApiResult<AnalysisResponse>> {
  return postJson<AnalysisResponse>('/api/analyses', request)
}

async function postJson<T>(path: string, body: unknown): Promise<ApiResult<T>> {
  let response: Response
  try {
    response = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  } catch {
    return {
      kind: 'failed',
      message: 'Server unreachable. Is the backend running on port 8000?',
    }
  }

  if (response.status === 422) {
    const failure = (await response.json()) as ValidationFailure
    return { kind: 'invalid', issues: failure.issues }
  }
  if (!response.ok) {
    return { kind: 'failed', message: `The analysis server returned an unexpected error (HTTP ${response.status}).` }
  }
  return { kind: 'ok', data: (await response.json()) as T }
}
