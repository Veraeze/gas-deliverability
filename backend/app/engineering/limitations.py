"""Engineering assumptions and limitations of the analysis.

Kept in one place so the interface and the report show the same wording.
"""

METHOD_EQUATION = "q = C (Pr\u00b2 \u2212 Pwf\u00b2)^n"
METHOD_REGRESSION = "Ordinary least squares of ln(q) on ln(Pr\u00b2 \u2212 Pwf\u00b2), using every test marked \u201cUse in fit\u201d"
STATISTICS_SCALE = "natural_log"

LIMITATIONS: list[str] = [
    "The Rawlins\u2013Schellhardt back-pressure equation is an empirical deliverability "
    "relationship, not a rigorous model of gas flow.",
    "The analysis assumes stabilised flow-after-flow test data. Isochronal and modified "
    "isochronal tests need a different treatment and are not supported.",
    "Its applicability depends on reservoir and gas-flow conditions during the test.",
    "Pressure-squared analysis is a simplified treatment that assumes gas viscosity times "
    "Z-factor is roughly constant. It becomes less reliable at higher reservoir pressures.",
    "Gas pseudopressure analysis is the more rigorous alternative when gas properties and "
    "pressure-dependent behaviour need to be considered.",
    "The fitted C and n describe the well under the tested conditions. They should not be "
    "assumed to stay constant as the reservoir depletes or the well changes.",
    "AOF is a theoretical value extrapolated to a flowing pressure of 0 psia. It is not an "
    "achievable or safe operating rate, and it becomes more uncertain the further it lies "
    "beyond the tested drawdowns.",
    "R\u00b2 and RMSE are calculated on the natural-log scale (ln q against ln \u0394p\u00b2), not on "
    "gas rates directly. Predicted rates from a log-scale fit sit slightly below the mean "
    "of the scatter; this small bias is not corrected.",
    "Pressures must be absolute (psia). Gauge pressures entered by mistake cannot be detected.",
]
