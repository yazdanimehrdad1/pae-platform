"""
Response models for endpoints that don't declare a `response_model` in the app.

TEST-ONLY: used by integration tests to parse these responses into typed objects. Each
mirrors what the router returns today. App code must never import `schemas.tests_models`.
When an endpoint gains a real `response_model`, move its model to
`schemas/api_models/responses.py` and delete it here.
"""


from pydantic import BaseModel

# --- Error bodies (AppError -> HTTPException in the routers) -------------------------------


class ApiErrorDetail(BaseModel):
    error: str
    message: str


class ApiErrorResponse(BaseModel):
    """`detail` is structured for AppError-derived errors, a plain string otherwise."""

    detail: ApiErrorDetail | str


class ApiValidationErrorDetail(ApiErrorDetail):
    """A 400 that lists every problem (e.g. a report definition that doesn't fit its site)."""

    errors: list[str]


class ApiValidationErrorResponse(BaseModel):
    detail: ApiValidationErrorDetail


class ApiVersionConflictDetail(ApiErrorDetail):
    """A 409 for a save made on an outdated version (e.g. a site dashboard)."""

    current_version: int


class ApiVersionConflictResponse(BaseModel):
    detail: ApiVersionConflictDetail


# --- /api/readyz ---------------------------------------


class ReadinessChecks(BaseModel):
    database: bool
    redis: bool
    scheduler: bool


class ReadinessResponse(BaseModel):
    ready: bool
    checks: ReadinessChecks
