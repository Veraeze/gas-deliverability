"""The Rawlins-Schellhardt back-pressure equation and what follows from it.

    q = C (Pr^2 - Pwf^2)^n

Units throughout: pressures in psia (absolute), rates in Mscf/d.
These functions assume their inputs have already been validated; they
raise ValueError if called with values that make no physical sense,
as a safety net rather than as user-facing validation.
"""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike

from app import config


def pressure_squared_drawdown(reservoir_pressure_psia: float, flowing_bhp_psia: ArrayLike) -> np.ndarray:
    """Pr^2 - Pwf^2, in psia^2."""
    pwf = np.asarray(flowing_bhp_psia, dtype=float)
    return reservoir_pressure_psia**2 - pwf**2


def rate_at_pressure(c: float, n: float, reservoir_pressure_psia: float, flowing_bhp_psia: float) -> float:
    """Predicted gas rate (Mscf/d) at one flowing bottom-hole pressure.

    Pwf must lie between 0 and Pr psia, both included. At Pwf = Pr the
    drawdown is zero, so the rate is zero. At Pwf = 0 the result is AOF.
    """
    _check_model(c, n, reservoir_pressure_psia)
    if not 0 <= flowing_bhp_psia <= reservoir_pressure_psia:
        raise ValueError("Flowing bottom-hole pressure must be between 0 and the reservoir pressure.")
    delta_p2 = float(pressure_squared_drawdown(reservoir_pressure_psia, flowing_bhp_psia))
    return c * delta_p2**n


def absolute_open_flow(c: float, n: float, reservoir_pressure_psia: float) -> float:
    """Theoretical AOF: the rate extrapolated to Pwf = 0 psia.

    AOF = C (Pr^2 - 0)^n = C * Pr^(2n). A reference value only: no well
    can or should be produced at a sandface pressure of zero.
    """
    _check_model(c, n, reservoir_pressure_psia)
    return c * reservoir_pressure_psia ** (2 * n)


@dataclass(frozen=True)
class CurvePoint:
    flowing_bhp_psia: float
    gas_rate_mscf_d: float
    within_tested_range: bool


def deliverability_curve(
    c: float,
    n: float,
    reservoir_pressure_psia: float,
    tested_pwf_range_psia: tuple[float, float],
    points: int = config.CURVE_POINTS,
) -> list[CurvePoint]:
    """Rates at evenly spaced Pwf values from 0 to Pr psia.

    The curve never goes below 0 psia or above Pr. Each point says
    whether its pressure lies inside the range of pressures actually
    tested, so charts can draw the extrapolated part differently.
    """
    _check_model(c, n, reservoir_pressure_psia)
    if points < 2:
        raise ValueError("A curve needs at least 2 points.")
    low, high = tested_pwf_range_psia
    pwf_values = np.linspace(0.0, reservoir_pressure_psia, points)
    with np.errstate(over="raise"):
        rates = c * pressure_squared_drawdown(reservoir_pressure_psia, pwf_values) ** n
    # linspace can land a hair above Pr through rounding; the last point
    # is exactly Pr, where the rate is exactly zero.
    rates[-1] = 0.0
    return [
        CurvePoint(float(pwf), float(rate), bool(low <= pwf <= high))
        for pwf, rate in zip(pwf_values, rates, strict=True)
    ]


def _check_model(c: float, n: float, reservoir_pressure_psia: float) -> None:
    if reservoir_pressure_psia <= 0:
        raise ValueError("Reservoir pressure must be positive.")
    if c <= 0 or n <= 0:
        raise ValueError("C and n must be positive to calculate rates.")
