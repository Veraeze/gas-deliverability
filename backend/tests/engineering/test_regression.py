import numpy as np
import pytest

from app.engineering.regression import fit_back_pressure
from tests.fixtures import synthetic as s


def test_dataset_a_recovers_known_c_and_n():
    fit = fit_back_pressure(s.DELTA_P2, s.A_RATES)
    assert fit.n == pytest.approx(s.A_N, rel=1e-9)
    assert fit.c == pytest.approx(s.A_C, rel=1e-9)
    assert fit.r_squared_log == pytest.approx(1.0, abs=1e-12)
    assert fit.rmse_log == pytest.approx(0.0, abs=1e-9)
    assert fit.points_used == 4
    assert fit.degrees_of_freedom == 2


def test_dataset_b_matches_independent_values():
    fit = fit_back_pressure(s.DELTA_P2, s.B_RATES)
    assert fit.n == pytest.approx(s.B_N, rel=1e-6)
    assert fit.c == pytest.approx(s.B_C, rel=1e-6)
    assert fit.ln_c == pytest.approx(s.B_LN_C, rel=1e-6)
    assert fit.r_squared_log == pytest.approx(s.B_R_SQUARED_LOG, rel=1e-6)
    assert fit.rmse_log == pytest.approx(s.B_RMSE_LOG, rel=1e-6)
    assert fit.n_standard_error == pytest.approx(s.B_N_STANDARD_ERROR, rel=1e-6)
    assert fit.n_confidence_95 == pytest.approx(s.B_N_CONFIDENCE_95, rel=1e-6)


def test_fit_agrees_with_a_second_solver():
    """Cross-check against numpy.linalg.lstsq, a different least-squares routine."""
    x = np.log(s.DELTA_P2)
    y = np.log(s.B_RATES)
    design = np.column_stack([np.ones_like(x), x])
    (ln_c, n), *_ = np.linalg.lstsq(design, y, rcond=None)
    fit = fit_back_pressure(s.DELTA_P2, s.B_RATES)
    assert fit.n == pytest.approx(n, rel=1e-12)
    assert fit.ln_c == pytest.approx(ln_c, rel=1e-12)


def test_r_squared_is_on_log_scale_not_rate_scale():
    fit = fit_back_pressure(s.DELTA_P2, s.B_RATES)
    q = np.array(s.B_RATES)
    predicted = fit.c * np.array(s.DELTA_P2) ** fit.n
    rate_scale_r2 = 1 - np.sum((q - predicted) ** 2) / np.sum((q - q.mean()) ** 2)
    assert fit.r_squared_log == pytest.approx(s.B_R_SQUARED_LOG, rel=1e-9)
    assert fit.r_squared_log != pytest.approx(rate_scale_r2, rel=1e-6)


@pytest.mark.parametrize("n", [0.5, 0.65, 1.0])
def test_exact_data_recovers_n_across_physical_range(n):
    fit = fit_back_pressure(s.DELTA_P2, s.exact_rates(0.02, n))
    assert fit.n == pytest.approx(n, rel=1e-9)
    assert fit.c == pytest.approx(0.02, rel=1e-9)


def test_uses_every_point_not_two():
    """Changing any single point must change the fit."""
    base = fit_back_pressure(s.DELTA_P2, s.B_RATES)
    for i in range(4):
        rates = list(s.B_RATES)
        rates[i] *= 1.05
        assert fit_back_pressure(s.DELTA_P2, rates).n != pytest.approx(base.n, rel=1e-9)


def test_three_points_give_wide_confidence_interval():
    fit = fit_back_pressure(s.DELTA_P2[:3], s.B_RATES[:3])
    low, high = fit.n_confidence_95
    assert fit.degrees_of_freedom == 1
    assert high - low > 0.5


def test_needs_three_points():
    with pytest.raises(ValueError, match="At least 3"):
        fit_back_pressure(s.DELTA_P2[:2], s.B_RATES[:2])


def test_identical_drawdowns_cannot_be_fitted():
    with pytest.raises(ValueError, match="same drawdown"):
        fit_back_pressure([1e6, 1e6, 1e6], [100, 110, 120])


def test_rejects_non_positive_values():
    with pytest.raises(ValueError):
        fit_back_pressure([1e6, 2e6, -3e6], [100, 200, 300])
