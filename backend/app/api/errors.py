"""Turn every input problem into the one issue format.

Two kinds of problem reach the client as HTTP 422:
1. Pydantic rejects the structure or a type (a string where a number
   belongs, NaN, an unknown field). FastAPI raises RequestValidationError.
2. The engineering validator rejects the data (Pwf above Pr, too few
   points). The service raises AnalysisInputError.

Both become {"status": "validation_failed", "issues": [...]}, so the
frontend needs one piece of code to show any input error.
"""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.schemas.responses import ValidationFailure
from app.services.analysis import AnalysisInputError
from app.validation.issues import Issue, IssueCode, error

FIELD_LABELS = {
    "well_name": "well name",
    "field_name": "field name",
    "reservoir_zone": "reservoir or zone",
    "analysis_date": "analysis date",
    "reservoir_pressure_psia": "average reservoir pressure",
    "test_id": "test identifier",
    "gas_rate_mscf_d": "gas rate",
    "flowing_bhp_psia": "flowing bottom-hole pressure",
    "use_in_fit": "\u201cUse in fit\u201d",
    "observations": "observations",
    "well": "well information",
    "analysis": "analysis inputs",
}


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _request_validation_handler)
    app.add_exception_handler(AnalysisInputError, _analysis_input_handler)


def failure_response(issues: list[Issue]) -> JSONResponse:
    body = ValidationFailure(issues=issues).model_dump(mode="json")
    return JSONResponse(status_code=422, content=body)


async def _analysis_input_handler(_request: Request, exc: AnalysisInputError) -> JSONResponse:
    return failure_response(exc.issues)


async def _request_validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    body = exc.body if isinstance(exc.body, dict) else {}
    return failure_response([pydantic_error_to_issue(err, body) for err in exc.errors()])


def pydantic_error_to_issue(err: dict[str, Any], body: dict[str, Any]) -> Issue:
    kind = err.get("type", "")
    loc = [part for part in err.get("loc", ()) if part != "body"]

    if kind == "json_invalid":
        return error(IssueCode.MALFORMED_REQUEST, "The request body is not valid JSON.")
    if not loc:
        return error(IssueCode.MALFORMED_REQUEST, "The request body is missing or is not a JSON object.")

    field = next((part for part in reversed(loc) if isinstance(part, str)), None)
    where: dict[str, Any] = {"field": field}
    prefix = ""

    if "observations" in loc:
        index_pos = loc.index("observations") + 1
        if index_pos < len(loc) and isinstance(loc[index_pos], int):
            index = loc[index_pos]
            test_id = _test_id_at(body, loc[: index_pos - 1], index)
            where["row"] = index + 1
            where["test_id"] = test_id
            prefix = f"Test {test_id}: " if test_id else f"Row {index + 1}: "

    if kind == "extra_forbidden":
        message = f"\u201c{field}\u201d is not a recognised field."
    else:
        label = FIELD_LABELS.get(field or "", field or "value")
        if field == "flowing_bhp_psia" and "observations" not in loc:
            label = "selected flowing bottom-hole pressure"
        message = f"{label} {_problem(kind, err)}"
        message = message[0].upper() + message[1:] if not prefix else message

    return error(IssueCode.INVALID_INPUT, prefix + message, **where)


def _problem(kind: str, err: dict[str, Any]) -> str:
    if kind == "finite_number":
        return "must be a finite number (NaN and Infinity are not accepted)."
    if kind.startswith(("float_", "int_")):
        return "must be a number, not text."
    if kind.startswith("bool_"):
        return "must be true or false."
    if kind.startswith(("date_", "datetime_")):
        return "must be a date in YYYY-MM-DD format."
    if kind == "missing":
        return "is required."
    if kind == "string_too_long":
        limit = err.get("ctx", {}).get("max_length")
        return f"is too long (at most {limit} characters)." if limit else "is too long."
    if kind == "string_type":
        return "must be text."
    if kind in {"list_type", "model_type", "model_attributes_type", "dict_type"}:
        return "has the wrong structure."
    return f"is not valid ({err.get('msg', kind)})."


def _test_id_at(body: dict[str, Any], parent_path: list[Any], index: int) -> str | None:
    """Read the test ID of observation `index` from the raw body, if present."""
    node: Any = body
    for part in parent_path:
        node = node.get(part) if isinstance(node, dict) else None
    observations = node.get("observations") if isinstance(node, dict) else None
    if isinstance(observations, list) and 0 <= index < len(observations):
        item = observations[index]
        if isinstance(item, dict) and isinstance(item.get("test_id"), str) and item["test_id"].strip():
            return item["test_id"].strip()
    return None
