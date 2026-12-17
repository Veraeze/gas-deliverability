import pytest

from app.engineering.backpressure import (
    absolute_open_flow,
    deliverability_curve,
    pressure_squared_drawdown,
    rate_at_pressure,
)
from tests.fixtures import synthetic as s


def test_pressure_squared_drawdown_matches_hand_values():
    assert list(pressure_squared_drawdown(s.PR, s.PWF)) == s.DELTA_P2


def test_rate_at_pressure_reproduces_dataset_a():
    for pwf, expected in zip(s.PWF, s.A_RATES_ROUNDED, strict=True):
        assert rate_at_pressure(s.A_C, s.A_N, s.PR, pwf) == pytest.approx(expected, abs=5e-4)


def test_rate_at_1000_psia():
    assert rate_at_pressure(s.A_C, s.A_N, s.PR, 1000) == pytest.approx(s.A_RATE_AT_1000, rel=1e-9)


def test_aof_matches_equation():
    assert absolute_open_flow(s.A_C, s.A_N, s.PR) == pytest.approx(s.A_AOF, rel=1e-9)


def test_rate_at_zero_pressure_equals_aof():
    assert rate_at_pressure(s.A_C, s.A_N, s.PR, 0) == pytest.approx(absolute_open_flow(s.A_C, s.A_N, s.PR), rel=1e-12)


def test_rate_at_reservoir_pressure_is_zero():
    assert rate_at_pressure(s.A_C, s.A_N, s.PR, s.PR) == 0


@pytest.mark.parametrize("pwf", [-1, 2000.01, 5000])
def test_rate_at_pressure_rejects_pressure_outside_zero_to_pr(pwf):
    with pytest.raises(ValueError):
        rate_at_pressure(s.A_C, s.A_N, s.PR, pwf)


@pytest.mark.parametrize("c, n, pr", [(0, 0.8, 2000), (0.05, 0, 2000), (0.05, -0.5, 2000), (0.05, 0.8, 0)])
def test_model_functions_reject_meaningless_parameters(c, n, pr):
    with pytest.raises(ValueError):
        absolute_open_flow(c, n, pr)


def test_curve_runs_from_zero_to_pr_only():
    curve = deliverability_curve(s.A_C, s.A_N, s.PR, (1200, 1800))
    assert len(curve) == 101
    assert curve[0].flowing_bhp_psia == 0
    assert curve[-1].flowing_bhp_psia == s.PR
    assert all(0 <= p.flowing_bhp_psia <= s.PR for p in curve)


def test_curve_end_points_are_aof_and_zero():
    curve = deliverability_curve(s.A_C, s.A_N, s.PR, (1200, 1800))
    assert curve[0].gas_rate_mscf_d == pytest.approx(s.A_AOF, rel=1e-9)
    assert curve[-1].gas_rate_mscf_d == 0


def test_curve_rate_falls_as_pressure_rises():
    rates = [p.gas_rate_mscf_d for p in deliverability_curve(s.A_C, s.A_N, s.PR, (1200, 1800))]
    assert all(a > b for a, b in zip(rates, rates[1:]))


def test_curve_marks_tested_range():
    curve = deliverability_curve(s.A_C, s.A_N, s.PR, (1200, 1800))
    inside = [p.flowing_bhp_psia for p in curve if p.within_tested_range]
    assert min(inside) == 1200
    assert max(inside) == 1800
    assert not next(p for p in curve if p.flowing_bhp_psia == 1000).within_tested_range
