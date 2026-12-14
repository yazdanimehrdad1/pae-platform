"""
Unit tests for api/error_handling.py: the one place errors become HTTP responses.

Guards that an AppError is answered with its class's status code and
`{"detail": {"error": <class name>, "message": ..., **payload}}`, that an unexpected exception
in an AppErrorRoute endpoint is a plain 500 `{"detail": "An internal server error occurred"}`,
and that HTTPException still passes through with its own status and detail.
"""

import httpx
import pytest
from fastapi import APIRouter, FastAPI, HTTPException, status

from api.error_handling import AppErrorRoute, app_error_handler
from constants.api_errors import API_INTERNAL_ERROR_MESSAGE
from schemas.tests_models import ApiErrorResponse, ApiValidationErrorResponse
from utils.exceptions import AppError, ConflictError, NotFoundError, ValidationError


def build_app() -> FastAPI:
    router = APIRouter(route_class=AppErrorRoute)

    @router.get("/not-found")
    async def not_found() -> None:
        raise NotFoundError("Site 7 not found")

    @router.get("/conflict")
    async def conflict() -> None:
        raise ConflictError("Name taken")

    @router.get("/with-payload")
    async def with_payload() -> None:
        raise ValidationError("Invalid links", payload={"errors": ["a", "b"]})

    @router.get("/base-app-error")
    async def base_app_error() -> None:
        raise AppError("Something broke")

    @router.get("/http-exception")
    async def http_exception() -> None:
        raise HTTPException(status_code=status.HTTP_418_IM_A_TEAPOT, detail="teapot")

    @router.get("/unexpected")
    async def unexpected() -> None:
        raise RuntimeError("boom")

    app = FastAPI()
    app.add_exception_handler(AppError, app_error_handler)
    app.include_router(router)
    return app


async def get(path: str) -> httpx.Response:
    transport = httpx.ASGITransport(app=build_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get(path)


class TestAppErrorHandler:
    @pytest.mark.parametrize(
        ("path", "status_code", "error_name"),
        [
            ("/not-found", 404, "NotFoundError"),
            ("/conflict", 409, "ConflictError"),
            ("/base-app-error", 500, "AppError"),
        ],
    )
    async def test_status_code_and_detail_come_from_the_error_class(
        self, path: str, status_code: int, error_name: str
    ) -> None:
        response = await get(path)
        assert response.status_code == status_code
        body = ApiErrorResponse.model_validate(response.json())
        assert not isinstance(body.detail, str)
        assert body.detail.error == error_name

    async def test_payload_is_merged_into_the_detail(self) -> None:
        response = await get("/with-payload")
        assert response.status_code == 400
        body = ApiValidationErrorResponse.model_validate(response.json())
        assert body.detail.error == "ValidationError"
        assert body.detail.message == "Invalid links"
        assert body.detail.errors == ["a", "b"]


class TestAppErrorRoute:
    async def test_unexpected_exception_is_a_plain_500(self) -> None:
        response = await get("/unexpected")
        assert response.status_code == 500
        assert ApiErrorResponse.model_validate(response.json()).detail == API_INTERNAL_ERROR_MESSAGE

    async def test_http_exception_passes_through(self) -> None:
        response = await get("/http-exception")
        assert response.status_code == 418
        assert ApiErrorResponse.model_validate(response.json()).detail == "teapot"

    def test_a_sync_endpoint_is_refused(self) -> None:
        router = APIRouter(route_class=AppErrorRoute)
        with pytest.raises(TypeError):
            router.add_api_route("/sync", lambda: None)
