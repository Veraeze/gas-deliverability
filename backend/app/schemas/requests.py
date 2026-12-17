"""Pydantic models for the data a user submits.

These models check the *shape and type* of the request: is each number a
real, finite number, is the date a date, are there unexpected fields.
They deliberately do NOT check engineering rules (Pwf below Pr, positive
rates, at least three points). Those live in app/validation so that every
engineering problem can be reported with the test it belongs to, as an
error or a warning, in one consistent format.

Numeric fields may be null. A missing value is an engineering problem
("Test 3 has no gas rate"), so the validator reports it, not Pydantic.
"""

from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

# A strict, finite number:
# - strict=True rejects strings such as "1500". The app never converts
#   text into numbers on the user's behalf. Whole numbers (1500) are fine.
# - allow_inf_nan=False rejects NaN, Infinity and values that overflow to
#   infinity, such as 1e999.
FiniteNumber = Annotated[float, Field(strict=True, allow_inf_nan=False)]


class StrictModel(BaseModel):
    # Reject unknown fields so a typo such as "flowing_bhp_psig" is not
    # silently ignored.
    model_config = ConfigDict(extra="forbid")


class WellInfo(StrictModel):
    well_name: str | None = Field(default=None, max_length=100)
    field_name: str | None = Field(default=None, max_length=100)
    reservoir_zone: str | None = Field(default=None, max_length=100)
    analysis_date: date | None = None


class Observation(StrictModel):
    test_id: str | None = Field(default=None, max_length=40)
    gas_rate_mscf_d: FiniteNumber | None = None
    flowing_bhp_psia: FiniteNumber | None = None
    use_in_fit: bool = True


class AnalysisRequest(StrictModel):
    well: WellInfo
    reservoir_pressure_psia: FiniteNumber | None = None
    observations: list[Observation]


class ScenarioRequest(StrictModel):
    analysis: AnalysisRequest
    flowing_bhp_psia: FiniteNumber | None = None
