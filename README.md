# gas-deliverability

Gas well deliverability analyzer. Fits the Rawlins–Schellhardt back-pressure
equation to multi-rate test data, reports C, n, log-scale fit statistics and
theoretical AOF, and plots the deliverability curve. React + TypeScript,
FastAPI, NumPy/SciPy.

![Analysis results](docs/screenshots/desktop-results.png)

## What it does

1. Enter the well, the average reservoir pressure and three or more
   stabilised flow-after-flow test points.
2. The backend validates every input and either names each problem against
   its test and field, or fits the back-pressure equation.
3. The results show C and n with the uncertainty of n, the log-scale R² and
   RMSE, measured vs predicted rates with residuals, the theoretical AOF and
   any engineering warnings.
4. Two charts: the deliverability curve (Pwf against q) and the log–log
   back-pressure plot (Δp² against q).
5. A calculator gives the predicted rate at any flowing pressure from 0 to
   Pr, and says whether that pressure lies inside the tested range.
6. A PDF report holds the inputs, results, both charts, warnings, method and
   limitations.

There is no database and no login. Nothing is stored: every request carries
its own data.

## Method

    q = C (Pr² − Pwf²)^n

| Symbol | Meaning | Unit |
| --- | --- | --- |
| q | gas rate | Mscf/d |
| Pr | average reservoir pressure, one value for the test series | psia |
| Pwf | flowing bottom-hole pressure | psia |
| C | performance coefficient | Mscf/d / (psia²)^n |
| n | deliverability exponent, 0.5 (fully turbulent) to 1.0 (laminar) | none |

**Fit.** Taking logs gives a straight line, ln q = ln C + n · ln(Pr² − Pwf²).
n and ln C come from ordinary least squares over every valid test marked
"Use in fit" (never from two chosen points). C = e^(ln C).

**Statistics.** R² and RMSE are calculated on ln q, and labelled as log-scale
everywhere. RMSE divides by N. The standard error of n uses N − 2 degrees of
freedom, and its 95% interval uses Student's t. A high log-scale R² can sit
beside a wide interval of n, which is why both are shown.

**Residuals.** Each test shows its residual three ways: ln q − ln q̂,
q − q̂ in Mscf/d, and as a percentage of q̂. Tests excluded from the fit
still get a prediction and residuals, so they can be judged against the
line.

**AOF.** AOF = C · Pr^(2n), the rate at Pwf = 0 psia. It is labelled
everywhere as a theoretical extrapolation, not an operating rate. The
drawdown coverage (largest tested Δp² / Pr²) shows how far that
extrapolation reaches.

**Curve.** 101 points from Pwf = 0 to Pr, never outside that range. The part
inside the tested pressures is drawn solid and the extrapolated parts dashed.

## Validation

Errors stop the analysis. Warnings let it run but appear beside the results
and in the report. Nothing is ever corrected or dropped silently: every
problem names its test and field, and an invalid row is reported, not
removed.

| Check | Result |
| --- | --- |
| Missing well name, date, Pr, test ID, rate or Pwf | error |
| Text, NaN or Infinity where a number belongs | error |
| Pr, rate or Pwf zero or negative | error |
| Pwf at or above Pr (Δp² not positive) | error |
| Duplicate test IDs | error |
| Fewer than 3 tests in the fit, or more than 50 tests | error |
| All tests in the fit at one drawdown | error |
| Fitted n zero or negative | fit rejected, no AOF or curve |
| Only 3 tests in the fit | warning |
| Identical tests, or one Pwf with different rates | warning |
| Rate does not rise as Pwf falls | warning |
| Drawdown under 2% of Pr | warning |
| Largest Δp² under 1.5 × the smallest | warning |
| Pr above 2,000 psia (pressure-squared less reliable) | advisory |
| n outside 0.5 to 1.0 | warning |
| 95% interval of n wider than ± 0.15 | warning |
| Log-scale R² below 0.95 | warning |
| A test more than 10% from its predicted rate | warning |
| Drawdown coverage below 25% of Pr² | warning |

All thresholds live in `backend/app/config.py`. They are engineering-judgement
defaults for this tool, not industry standards.

## Setup

Requires Python 3.12 or newer and Node 22.12 or newer.

Backend, in one terminal:

    cd backend
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt
    uvicorn app.main:app --reload

Frontend, in a second terminal:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173 and press "Load example". Vite forwards `/api`
requests to the backend on port 8000, so no CORS setup is needed. API
documentation is at http://127.0.0.1:8000/docs.

## Tests

    cd backend
    pytest

    cd frontend
    npm test
    npm run build
    npm run lint

131 backend tests (pytest) and 35 frontend tests (Vitest + React Testing
Library). The synthetic datasets, their expected values and tolerances are
documented in [backend/tests/fixtures/README.md](backend/tests/fixtures/README.md).
Frontend tests use real API responses saved in `frontend/test/fixtures/`.

| Acceptance test from the brief | Where it is checked |
| --- | --- |
| 1. Accepts a valid series of 3+ tests | `test_dataset_b_is_valid_with_no_issues`, `test_three_points_accepted_with_warning` |
| 2. C and n by the specified regression | `test_uses_every_point_not_two`, `test_fit_agrees_with_a_second_solver` |
| 3. Known C and n recovered from synthetic data | `test_dataset_a_recovers_known_c_and_n`, `test_exact_data_recovers_n_across_physical_range` |
| 4. Predicted rates match independent values | `test_dataset_b_predictions_and_residuals`, `test_rate_at_pressure_reproduces_dataset_a` |
| 5. AOF matches the equation | `test_aof_matches_equation`, `test_rate_at_zero_pressure_equals_aof` |
| 6. Invalid pressures and rates rejected with useful messages | `test_bad_rate_names_the_test`, `test_bad_flowing_pressure`, `test_engineering_errors_return_422_with_test_ids` |
| 7. Pwf ≥ Pr cannot be a valid test | `test_pwf_at_or_above_pr_is_an_error` |
| 8. Non-finite numbers rejected | `test_non_finite_numbers_are_rejected` (schema and API), frontend `rejects numbers too large to be finite` |
| 9. Insufficient or unsuitable data identified | `test_fewer_than_three_fit_points_is_an_error`, `test_identical_drawdowns_in_fit_are_an_error`, `test_negative_n_rejects_the_fit`, `test_absurd_fit_returns_422_not_500` |
| 10. Statistics on the stated log scale | `test_r_squared_is_on_log_scale_not_rate_scale`, `test_dataset_b_matches_independent_values` |
| 11. Chart shows tests and the fitted curve | `test_curve_runs_from_zero_to_pr_only`, `test_curve_marks_tested_range`, frontend `chartData.test.ts` |
| 12. Calculator returns the expected rate | `test_rate_at_1000_psia`, `test_scenario_rate_dataset_a`, frontend `calculates the rate at a chosen pressure` |
| 13. Report holds the actual results and limitations | `test_report_contains_the_actual_results`, `test_report_contains_method_and_limitations` |
| 14. Backend and frontend tests pass | `pytest`, `npm test` |
| 15. Production build completes | `npm run build` |

## API

| Method and path | Purpose |
| --- | --- |
| GET /api/health | the server is running |
| POST /api/analyses | validate, fit, and return statistics, residuals, AOF and the curve |
| POST /api/scenarios | predicted rate at one flowing pressure |
| POST /api/reports | the same analysis as a PDF file |

Fields are snake_case and carry their unit (`gas_rate_mscf_d`,
`flowing_bhp_psia`). Example requests are in `backend/examples/`.

Every input problem returns HTTP 422 as
`{"status": "validation_failed", "issues": [...]}`. Each issue has
`severity`, `code`, `message`, `test_id`, `row` and `field`. A fit that runs
but gives n ≤ 0 returns 200 with status `fit_rejected` and no AOF or curve.

The scenario and report endpoints take the original inputs and re-run the
whole analysis on the server, so a report or a predicted rate can never
disagree with the data it came from.

## Project layout

    backend/
      app/
        api/           routes and the single error format
        services/      runs validate, fit, evaluate, derive in order
        schemas/       Pydantic request and response models
        validation/    input checks, reported as errors or warnings
        engineering/   Δp², rate at Pwf, AOF, curve, regression, fit checks, limitations
        reporting/     PDF report (ReportLab) and its charts
        config.py      every threshold in one place
      tests/
      examples/
    frontend/
      src/
        api/           calls the API; each call ends as ok, invalid or failed
        types/         TypeScript mirror of the API models
        forms/         well, reservoir and test inputs
        results/       summary, parameters, fit table, warnings, calculator
        charts/        deliverability curve and back-pressure plot (Recharts)
        components/    shared layout pieces
      test/

The engineering modules do not import FastAPI and are tested without a
server.

## Libraries and why

| Library | Why |
| --- | --- |
| FastAPI, Pydantic, Uvicorn | API, strict request validation (no NaN, no numbers as text), server |
| NumPy, SciPy | arrays, `linregress` and the t-distribution for the interval of n |
| ReportLab | builds the PDF and its charts in Python, without a browser |
| pytest, httpx2, pypdf | tests, the FastAPI test client, reading the PDF text back in tests |
| React, TypeScript, Vite | the interface |
| Recharts | React charts with log axes and custom point shapes |
| @fontsource IBM Plex Sans and Mono | self-hosted fonts; the PDF bundles the same fonts (SIL Open Font License) because the built-in PDF fonts lack Δ and μ |
| Vitest, Testing Library, jsdom, oxlint | frontend tests and lint |

## Screenshots

| | |
| --- | --- |
| ![Empty start](docs/screenshots/desktop-start.png) | ![Calculator](docs/screenshots/desktop-calculator.png) |
| ![Input errors](docs/screenshots/desktop-validation.png) | ![Warnings](docs/screenshots/desktop-warnings.png) |

Mobile: [docs/screenshots/mobile-results.png](docs/screenshots/mobile-results.png).
PDF report, page 1: [docs/screenshots/report-page-1.png](docs/screenshots/report-page-1.png).

## Limitations

- Rawlins–Schellhardt is an empirical relationship, not a rigorous flow
  model. How well it applies depends on the reservoir and the gas-flow
  conditions of the test.
- The tool assumes stabilised flow-after-flow data. Isochronal and modified
  isochronal tests are not handled.
- Pressure-squared assumes μZ is roughly constant. It is least reliable at
  high reservoir pressure (an advisory appears above 2,000 psia). Gas
  pseudopressure is the more rigorous alternative.
- C and n describe the tested conditions and may change as the well
  depletes. One reservoir pressure applies to the whole test series.
- AOF is a theoretical extrapolation to 0 psia, not an achievable or safe
  rate. Its uncertainty grows with the distance from the tested drawdowns.
- R² and RMSE are on the natural-log scale, not on gas rate.
- All pressures must be absolute (psia). Gauge pressures are not converted.
- Warning thresholds are judgement defaults, not standards.
- The frontend bundle is over 500 kB because of Recharts. That is harmless
  for a local tool.

## Future extensions

Outside the MVP scope, listed for later:

- Gas pseudopressure analysis, with gas properties from composition or a PVT
  correlation.
- Isochronal and modified isochronal test support, with a separate
  stabilised point.
- The Houpeurt (LIT) laminar–inertial–turbulent deliverability equation,
  compared with Rawlins–Schellhardt on the same data.
- CSV import of test data.
- Unit choices (kPa, m³/d), with the conversion shown.
- Weighted regression or robust fitting when one test is suspect.
