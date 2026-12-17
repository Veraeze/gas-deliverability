"""Charts for the PDF report, drawn with ReportLab's own graphics.

Two charts, matching the on-screen ones:
- the deliverability curve: Pwf on the vertical axis, rate on the
  horizontal (the usual IPR layout), solid inside the tested pressure range
  and dashed outside it, with the measured points;
- the log-log back-pressure plot: dp2 against rate, where the model is a
  straight line of slope 1/n.
"""

import math

from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, String
from reportlab.lib import colors

from app.schemas.responses import AnalysisResponse

INK = colors.HexColor("#16181b")
INK_2 = colors.HexColor("#4a4f57")
GRID = colors.HexColor("#e3e5e8")
SIGNAL = colors.HexColor("#d4441c")
SANS = "Plex"
MONO = "PlexMono"


def _nice_step(span: float, target_ticks: int = 5) -> float:
    raw = span / target_ticks
    magnitude = 10 ** math.floor(math.log10(raw))
    for factor in (1, 2, 2.5, 5, 10):
        if raw <= factor * magnitude:
            return factor * magnitude
    return 10 * magnitude


def _linear_ticks(upper: float) -> list[float]:
    step = _nice_step(upper)
    count = int(math.floor(upper / step + 1e-9))
    return [i * step for i in range(count + 1)]


def _log_ticks(low: float, high: float) -> list[float]:
    ticks = []
    for exponent in range(math.floor(math.log10(low)), math.ceil(math.log10(high)) + 1):
        for mantissa in (1, 2, 5):
            value = mantissa * 10**exponent
            if low <= value <= high:
                ticks.append(value)
    return ticks


def _label(value: float) -> str:
    if value >= 1e6:
        return f"{value / 1e6:g}M"
    if value >= 1e4:
        return f"{value / 1e3:g}k"
    return f"{value:,.0f}"


class _Frame:
    """Maps data values to drawing coordinates inside a plot area."""

    def __init__(self, x0, y0, width, height, x_range, y_range, log=False):
        self.x0, self.y0, self.width, self.height = x0, y0, width, height
        self.log = log
        f = math.log10 if log else (lambda v: v)
        self.fx, self.fy = f, f
        self.xa, self.xb = f(x_range[0]), f(x_range[1])
        self.ya, self.yb = f(y_range[0]), f(y_range[1])

    def x(self, value):
        return self.x0 + (self.fx(value) - self.xa) / (self.xb - self.xa) * self.width

    def y(self, value):
        return self.y0 + (self.fy(value) - self.ya) / (self.yb - self.ya) * self.height


def _axes(d: Drawing, frame: _Frame, x_ticks, y_ticks, x_title: str, y_title: str) -> None:
    for t in x_ticks:
        x = frame.x(t)
        d.add(Line(x, frame.y0, x, frame.y0 + frame.height, strokeColor=GRID, strokeWidth=0.5))
        d.add(String(x, frame.y0 - 11, _label(t), fontName=MONO, fontSize=6.5, fillColor=INK_2, textAnchor="middle"))
    for t in y_ticks:
        y = frame.y(t)
        d.add(Line(frame.x0, y, frame.x0 + frame.width, y, strokeColor=GRID, strokeWidth=0.5))
        d.add(String(frame.x0 - 4, y - 2.2, _label(t), fontName=MONO, fontSize=6.5, fillColor=INK_2, textAnchor="end"))
    d.add(Line(frame.x0, frame.y0, frame.x0 + frame.width, frame.y0, strokeColor=INK, strokeWidth=0.8))
    d.add(Line(frame.x0, frame.y0, frame.x0, frame.y0 + frame.height, strokeColor=INK, strokeWidth=0.8))
    d.add(String(frame.x0 + frame.width / 2, frame.y0 - 24, x_title, fontName=SANS, fontSize=7.5, fillColor=INK, textAnchor="middle"))
    title = String(0, 0, y_title, fontName=SANS, fontSize=7.5, fillColor=INK, textAnchor="middle")
    # Rotated y-axis title.
    from reportlab.graphics.shapes import Group

    group = Group(title)
    group.translate(frame.x0 - 34, frame.y0 + frame.height / 2)
    group.rotate(90)
    d.add(group)


def _points(d: Drawing, result: AnalysisResponse, frame: _Frame, x_of, y_of) -> None:
    for o in result.observations:
        x, y = frame.x(x_of(o)), frame.y(y_of(o))
        if o.use_in_fit:
            d.add(Circle(x, y, 2.6, fillColor=INK, strokeColor=INK, strokeWidth=0.8))
        else:
            d.add(Circle(x, y, 2.6, fillColor=colors.white, strokeColor=INK, strokeWidth=0.8))


def deliverability_curve(result: AnalysisResponse, width: float, height: float) -> Drawing:
    d = Drawing(width, height)
    pr = result.summary.reservoir_pressure_psia
    max_rate = max(
        [o.gas_rate_mscf_d for o in result.observations]
        + ([result.aof.aof_mscf_d] if result.aof else [])
    )
    x_ticks = _linear_ticks(max_rate * 1.05)
    x_max = max(x_ticks[-1], max_rate * 1.05)
    if x_ticks[-1] < x_max:
        x_ticks.append(x_ticks[-1] + _nice_step(max_rate * 1.05))
        x_max = x_ticks[-1]
    y_ticks = [t for t in _linear_ticks(pr) if t <= pr]
    frame = _Frame(42, 34, width - 52, height - 44, (0, x_max), (0, pr))
    _axes(d, frame, x_ticks, y_ticks, "Gas rate, q (Mscf/d)", "Flowing BHP, Pwf (psia)")

    if result.curve:
        segments: list[tuple[bool, list[float]]] = []
        for p in result.curve.points:
            xy = [frame.x(p.gas_rate_mscf_d), frame.y(p.flowing_bhp_psia)]
            if segments and segments[-1][0] == p.within_tested_range:
                segments[-1][1].extend(xy)
            else:
                if segments:
                    segments[-1][1].extend(xy)  # join segments without a gap
                segments.append((p.within_tested_range, list(xy)))
        for tested, coords in segments:
            if len(coords) >= 4:
                d.add(
                    PolyLine(
                        coords,
                        strokeColor=SIGNAL,
                        strokeWidth=1.6 if tested else 1.0,
                        strokeDashArray=None if tested else [3, 2],
                    )
                )
        aof = result.aof.aof_mscf_d
        d.add(Circle(frame.x(aof), frame.y(0), 2.6, fillColor=colors.white, strokeColor=SIGNAL, strokeWidth=1))
        d.add(String(frame.x(aof) - 4, frame.y(0) + 6, f"AOF {aof:,.0f}", fontName=MONO, fontSize=6.5, fillColor=SIGNAL, textAnchor="end"))

    _points(d, result, frame, lambda o: o.gas_rate_mscf_d, lambda o: o.flowing_bhp_psia)
    return d


def back_pressure_plot(result: AnalysisResponse, width: float, height: float) -> Drawing:
    d = Drawing(width, height)
    pr2 = result.summary.reservoir_pressure_psia ** 2
    rates = [o.gas_rate_mscf_d for o in result.observations]
    dp2 = [o.delta_p_squared_psia2 for o in result.observations]
    p = result.parameters

    x_hi = max(rates + ([result.aof.aof_mscf_d] if result.aof else []))
    x_range = (min(rates) / 1.5, x_hi * 1.5)
    y_range = (min(dp2) / 1.5, max(max(dp2), pr2) * 1.5)
    x_range = (10 ** math.floor(math.log10(x_range[0])), 10 ** math.ceil(math.log10(x_range[1])))
    y_range = (10 ** math.floor(math.log10(y_range[0])), 10 ** math.ceil(math.log10(y_range[1])))
    frame = _Frame(42, 34, width - 52, height - 44, x_range, y_range, log=True)
    _axes(d, frame, _log_ticks(*x_range), _log_ticks(*y_range), "Gas rate, q (Mscf/d)", "Pr\u00b2 \u2212 Pwf\u00b2 (psia\u00b2)")

    if result.status != "fit_rejected":
        # dp2 = (q / C)^(1/n): a straight line on log-log axes.
        def dp2_at(q: float) -> float:
            return (q / p.c) ** (1 / p.n)

        q_lo, q_hi = min(rates), max(rates)
        q_aof = result.aof.aof_mscf_d
        solid = [frame.x(q_lo), frame.y(dp2_at(q_lo)), frame.x(q_hi), frame.y(dp2_at(q_hi))]
        dashed = [frame.x(q_hi), frame.y(dp2_at(q_hi)), frame.x(q_aof), frame.y(pr2)]
        d.add(PolyLine(solid, strokeColor=SIGNAL, strokeWidth=1.6))
        d.add(PolyLine(dashed, strokeColor=SIGNAL, strokeWidth=1.0, strokeDashArray=[3, 2]))
        d.add(Line(frame.x0, frame.y(pr2), frame.x0 + frame.width, frame.y(pr2), strokeColor=INK_2, strokeWidth=0.5, strokeDashArray=[1, 2]))
        d.add(String(frame.x0 + 3, frame.y(pr2) + 3, "Pr\u00b2", fontName=SANS, fontSize=6.5, fillColor=INK_2))
        d.add(Circle(frame.x(q_aof), frame.y(pr2), 2.6, fillColor=colors.white, strokeColor=SIGNAL, strokeWidth=1))
        d.add(String(frame.x0 + frame.width - 2, frame.y0 + 6, f"slope 1/n = {1 / p.n:.3f}", fontName=MONO, fontSize=6.5, fillColor=INK_2, textAnchor="end"))

    _points(d, result, frame, lambda o: o.gas_rate_mscf_d, lambda o: o.delta_p_squared_psia2)
    return d
