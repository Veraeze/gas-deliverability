"""Synthetic test datasets with known answers.

Documented in tests/fixtures/README.md. Expected values were computed
independently of the application code (closed-form equations for the
exact dataset, numpy.polyfit for the noisy one) and are written here as
literal numbers so the tests do not reuse the code they are checking.
"""

PR = 2000.0
PWF = [1800.0, 1600.0, 1400.0, 1200.0]
DELTA_P2 = [760_000.0, 1_440_000.0, 2_040_000.0, 2_560_000.0]

# Dataset A: generated exactly from C = 0.05, n = 0.80, no noise.
A_C = 0.05
A_N = 0.80
A_RATES = [A_C * dp2**A_N for dp2 in DELTA_P2]
A_RATES_ROUNDED = [2532.917, 4223.378, 5580.513, 6692.093]
A_AOF = 9563.524997900377  # 0.05 * 2000 ** 1.6
A_RATE_AT_1000 = 7597.435261681778  # 0.05 * (2000**2 - 1000**2) ** 0.8

# Dataset B: dataset A rates x 1.03, 0.97, 1.02, 0.99, rounded to 0.1.
B_RATES = [2608.9, 4096.7, 5692.1, 6625.2]
B_N = 0.7781047344106401
B_C = 0.06846160231204147
B_LN_C = -2.6814822410701264
B_R_SQUARED_LOG = 0.9963361380765952
B_RMSE_LOG = 0.021629824641176434
B_N_STANDARD_ERROR = 0.03336488772461937
B_N_CONFIDENCE_95 = (0.6345472001476434, 0.9216622686736368)
B_AOF = 9387.310768530471
B_PREDICTED = [2578.31489601, 4239.33826061, 5559.04468519, 6633.28894686]


def exact_rates(c: float, n: float, delta_p2: list[float] = DELTA_P2) -> list[float]:
    return [c * dp2**n for dp2 in delta_p2]


def request_dict(rates=None, pwf=None, pr=PR, **overrides) -> dict:
    """A valid analysis request as plain JSON-like data (dataset B by default)."""
    rates = B_RATES if rates is None else rates
    pwf = PWF if pwf is None else pwf
    data = {
        "well": {"well_name": "SYN-1", "field_name": None, "reservoir_zone": None, "analysis_date": "2026-12-17"},
        "reservoir_pressure_psia": pr,
        "observations": [
            {"test_id": str(i + 1), "gas_rate_mscf_d": q, "flowing_bhp_psia": p, "use_in_fit": True}
            for i, (q, p) in enumerate(zip(rates, pwf, strict=True))
        ],
    }
    data.update(overrides)
    return data
