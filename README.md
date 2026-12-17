# gas-deliverability

Gas well deliverability analyzer. Fits the Rawlins–Schellhardt back-pressure
equation to multi-rate test data, reports C, n, log-scale fit statistics and
theoretical AOF, and plots the deliverability curve. React + TypeScript,
FastAPI, NumPy/SciPy.

> Work in progress. Milestone 2 of 6: backend engineering calculations.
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

## Backend layout so far

| Folder | Purpose |
| --- | --- |
| `app/config.py` | every warning threshold, in one place |
| `app/schemas/` | Pydantic request models: types and finite numbers only |
| `app/validation/` | engineering checks, reported as errors or warnings |
| `app/engineering/` | Δp², rate at Pwf, AOF, curve, regression, fit evaluation |
| `tests/` | pytest suites; synthetic datasets documented in `tests/fixtures/README.md` |

The engineering modules do not import FastAPI and are tested without a server.
