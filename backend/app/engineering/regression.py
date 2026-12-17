"""Estimate C and n by least squares on the logarithmic form.

Taking natural logs of q = C (dp2)^n gives a straight line:

    ln q = ln C + n * ln(dp2)

so n is the slope and ln C the intercept of ordinary least squares of
ln q (y) against ln dp2 (x). Every point passed in is used: the fit
never picks two "best" points.

Every statistic here is on the natural-log scale. R-squared measures how
well the straight line explains ln q, not q itself.
"""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike
from scipy import stats

from app import config


@dataclass(frozen=True)
class BackPressureFit:
    n: float
    ln_c: float
    c: float
    n_standard_error: float
    ln_c_standard_error: float
    n_confidence_95: tuple[float, float]
    r_squared_log: float
    rmse_log: float
    points_used: int
    degrees_of_freedom: int


def fit_back_pressure(delta_p2_psia2: ArrayLike, gas_rates_mscf_d: ArrayLike) -> BackPressureFit:
    """Fit n and C to points (dp2, q). Needs 3 or more points."""
    x_raw = np.asarray(delta_p2_psia2, dtype=float)
    y_raw = np.asarray(gas_rates_mscf_d, dtype=float)

    if x_raw.shape != y_raw.shape or x_raw.ndim != 1:
        raise ValueError("Drawdowns and rates must be equal-length lists.")
    if x_raw.size < config.MIN_FIT_POINTS:
        raise ValueError(f"At least {config.MIN_FIT_POINTS} points are needed for a fit.")
    if np.any(x_raw <= 0) or np.any(y_raw <= 0):
        raise ValueError("Drawdowns and rates must all be positive to take logarithms.")

    x = np.log(x_raw)
    y = np.log(y_raw)
    if np.ptp(x) == 0:
        raise ValueError("All points have the same drawdown, so no slope can be fitted.")

    # linregress performs ordinary least squares of y on x and also
    # returns the standard errors of the slope and intercept.
    result = stats.linregress(x, y)
    n = float(result.slope)
    ln_c = float(result.intercept)

    residuals = y - (ln_c + n * x)
    sum_sq_residuals = float(np.sum(residuals**2))
    sum_sq_total = float(np.sum((y - y.mean()) ** 2))

    # R^2 = 1 - SSres / SStot, on the log scale. If every rate is identical
    # SStot is zero and R^2 is undefined; report 0 (the line explains nothing).
    r_squared = 1.0 - sum_sq_residuals / sum_sq_total if sum_sq_total > 0 else 0.0

    points = x.size
    dof = points - 2
    # RMSE uses N: the typical size of a log residual. The standard errors
    # from linregress use N - 2, which the confidence interval needs.
    rmse = float(np.sqrt(sum_sq_residuals / points))

    t_value = float(stats.t.ppf(0.5 + config.CONFIDENCE_LEVEL / 2, dof))
    half_width = t_value * float(result.stderr)

    return BackPressureFit(
        n=n,
        ln_c=ln_c,
        c=float(np.exp(ln_c)),
        n_standard_error=float(result.stderr),
        ln_c_standard_error=float(result.intercept_stderr),
        n_confidence_95=(n - half_width, n + half_width),
        r_squared_log=r_squared,
        rmse_log=rmse,
        points_used=points,
        degrees_of_freedom=dof,
    )
