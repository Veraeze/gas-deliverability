"""Engineering assumptions and limitations of the analysis.

Kept in one place so the interface and the report show the same wording.
"""

METHOD_EQUATION = "q = C (Pr\u00b2 \u2212 Pwf\u00b2)^n"
METHOD_REGRESSION = "Ordinary least squares of ln(q) on ln(Pr\u00b2 \u2212 Pwf\u00b2), using every test marked \u201cUse in fit\u201d"
STATISTICS_SCALE = "natural_log"

LIMITATIONS: list[str] = [
    "Rawlins\u2013Schellhardt is an empirical deliverability relationship, not a rigorous flow model.",
    "Assumes stabilised flow-after-flow data. Isochronal tests are not supported.",
    "Applicability depends on the reservoir and gas-flow conditions of the test.",
    "Pressure-squared is a simplification (constant \u03bcZ), least reliable at high reservoir pressure.",
    "Gas pseudopressure analysis is the more rigorous alternative.",
    "C and n describe the tested conditions and may change as the well depletes.",
    "AOF is a theoretical extrapolation to 0 psia, not an operating rate. Uncertainty grows with extrapolation.",
    "R\u00b2 and RMSE are on the natural-log scale, not on gas rate.",
    "Pressures must be absolute (psia).",
]
