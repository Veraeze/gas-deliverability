"""Engineering thresholds used by validation and fit evaluation.

Every number here is an engineering-judgement default chosen for this
application (Milestone 1, decision D6). None of them is an industry
standard. Keeping them in one place makes them easy to find, explain
and change.
"""

# Minimum number of valid observations marked "Use in fit".
MIN_FIT_POINTS = 3

# Hard limit on observations in one request. A multi-rate test normally
# has 3 to 8 points; 50 leaves plenty of room while stopping abuse.
MAX_OBSERVATIONS = 50

# The theoretical range of the deliverability exponent n:
# 1.0 = laminar (Darcy) flow, 0.5 = fully turbulent flow.
N_MIN_EXPECTED = 0.5
N_MAX_EXPECTED = 1.0

# Warn when the 95% confidence interval of n is wider than +/- this value.
N_CONFIDENCE_HALF_WIDTH_WARNING = 0.15

# Warn when R-squared (computed on ln q vs ln dp2) is below this value.
MIN_R_SQUARED_LOG = 0.95

# Warn when a fitted point's measured rate is more than this many percent
# away from the rate the model predicts for it.
MAX_POINT_DEVIATION_PERCENT = 10.0

# Warn when a test's drawdown (Pr - Pwf) is below this fraction of Pr.
# Small drawdowns turn small gauge errors into large dp2 errors.
MIN_DRAWDOWN_FRACTION = 0.02

# Warn when the largest dp2 in the fit is less than this multiple of the
# smallest. A narrow spread gives the regression little to work with.
MIN_DELTA_P2_SPREAD_RATIO = 1.5

# Drawdown coverage = largest tested dp2 / Pr^2. Below this the AOF is a
# long extrapolation beyond the test data.
MIN_DRAWDOWN_COVERAGE = 0.25

# Pressure-squared analysis is commonly considered reasonable below about
# 2,000 psia. Above it, pseudopressure is the more rigorous approach.
PRESSURE_SQUARED_ADVISORY_PSIA = 2000.0

# Number of points used to draw the deliverability curve from 0 to Pr.
CURVE_POINTS = 101

# Confidence level for the interval reported on n.
CONFIDENCE_LEVEL = 0.95
