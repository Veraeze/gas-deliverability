# gas-deliverability

Gas well deliverability analyzer. Fits the Rawlins–Schellhardt back-pressure
equation to multi-rate test data, reports C, n, log-scale fit statistics and
theoretical AOF, and plots the deliverability curve. React + TypeScript,
FastAPI, NumPy/SciPy.

> Work in progress. Milestone 4 of 6: frontend. Charts, the pressure calculator and the report arrive in Milestone 5.
> The full README (method, limitations, API, screenshots) arrives in Milestone 6.

## Method in one line

    q = C (Pr² − Pwf²)^n

C and n are found by ordinary least squares of ln q against ln(Pr² − Pwf²),
using every test point marked "Use in fit". Pressures are absolute (psia),
rates are Mscf/d. R² and RMSE are reported on the natural-log scale.

## Backend setup (Python 3.12 or newer)

    cd backend
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt
    pytest

## Run the API

    cd backend
    source .venv/bin/activate
    uvicorn app.main:app --reload

Interactive documentation: http://127.0.0.1:8000/docs

| Method and path | Purpose |
| --- | --- |
| GET /api/health | the server is running |
| POST /api/analyses | fit C and n, return statistics, residuals, AOF and the curve |
| POST /api/scenarios | predicted rate at one selected flowing pressure |

Example requests are in `backend/examples/`. Every input problem returns
HTTP 422 as `{"status": "validation_failed", "issues": [...]}`, each issue
naming the test and field it concerns.

## Frontend setup (Node 22.12 or newer)

Start the backend first (above), then in a second terminal:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. Vite forwards `/api` requests to the backend on
port 8000. Other commands: `npm test`, `npm run build`, `npm run lint`.

## Backend layout so far

| Folder | Purpose |
| --- | --- |
| `app/main.py` | creates the FastAPI app |
| `app/api/` | routes and the single error format |
| `app/services/` | runs validate, fit, evaluate, derive in order |
| `app/config.py` | every warning threshold, in one place |
| `app/schemas/` | Pydantic request and response models |
| `app/validation/` | engineering checks, reported as errors or warnings |
| `app/engineering/` | Δp², rate at Pwf, AOF, curve, regression, fit evaluation, limitations |
| `tests/` | pytest suites; synthetic datasets documented in `tests/fixtures/README.md` |

The engineering modules do not import FastAPI and are tested without a server.

## Frontend layout so far

| Folder | Purpose |
| --- | --- |
| `src/types/api.ts` | TypeScript mirror of the API request and response models |
| `src/api/client.ts` | calls the API; every call ends as ok, invalid (422) or failed |
| `src/forms/` | well, reservoir and test-observation inputs; text is parsed, never corrected |
| `src/results/` | summary, parameters, fit table, engineering notes, limitations |
| `src/components/` | title block, section headings, ruled input cells |
| `test/` | Vitest + React Testing Library; `test/fixtures/` holds real API responses |
