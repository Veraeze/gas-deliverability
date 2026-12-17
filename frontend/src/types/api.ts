// TypeScript mirror of the backend's Pydantic models
// (backend/app/schemas/requests.py and responses.py).
// Field names keep the backend's snake_case and units so a value
// can never be read in the wrong unit.

export interface WellInfo {
  well_name: string | null
  field_name: string | null
  reservoir_zone: string | null
  analysis_date: string | null // YYYY-MM-DD
}

export interface ObservationInput {
  test_id: string | null
  gas_rate_mscf_d: number | null
  flowing_bhp_psia: number | null
  use_in_fit: boolean
}

export interface AnalysisRequest {
  well: WellInfo
  reservoir_pressure_psia: number | null
  observations: ObservationInput[]
}

export interface ScenarioRequest {
  analysis: AnalysisRequest
  flowing_bhp_psia: number | null
}

export type Severity = 'error' | 'warning'

export interface Issue {
  severity: Severity
  code: string
  message: string
  test_id: string | null
  row: number | null // 1-based position in the submitted list
  field: string | null
}

export type AnalysisStatus = 'completed' | 'completed_with_warnings' | 'fit_rejected'

export interface AnalysisResponse {
  status: AnalysisStatus
  summary: {
    well: {
      well_name: string
      field_name: string | null
      reservoir_zone: string | null
      analysis_date: string
    }
    reservoir_pressure_psia: number
    observations_supplied: number
    observations_used: number
  }
  method: {
    equation: string
    regression: string
    statistics_scale: string
  }
  parameters: {
    c: number
    c_units: string
    ln_c: number
    n: number
    n_standard_error: number
    n_confidence_95: [number, number]
  }
  fit_statistics: {
    r_squared_log: number
    rmse_log: number
    points_used: number
    degrees_of_freedom: number
  }
  aof: {
    aof_mscf_d: number
    basis: string
    drawdown_coverage: number
  } | null
  observations: ObservationResult[]
  curve: {
    tested_pwf_range_psia: [number, number]
    points: CurvePoint[]
  } | null
  issues: Issue[]
  limitations: string[]
}

export interface ObservationResult {
  row: number
  test_id: string
  use_in_fit: boolean
  gas_rate_mscf_d: number
  flowing_bhp_psia: number
  delta_p_squared_psia2: number
  predicted_rate_mscf_d: number
  residual_log: number
  residual_mscf_d: number
  residual_percent: number
}

export interface CurvePoint {
  flowing_bhp_psia: number
  gas_rate_mscf_d: number
  within_tested_range: boolean
}

export interface ScenarioResponse {
  flowing_bhp_psia: number
  delta_p_squared_psia2: number
  gas_rate_mscf_d: number
  within_tested_range: boolean
  note: string
}

export interface ValidationFailure {
  status: 'validation_failed'
  issues: Issue[]
}
