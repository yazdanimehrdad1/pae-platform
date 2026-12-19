"""HTTP client for backend-ot's read API. Every call this service makes to backend-ot goes
through BackendOtClient.

The optimizer has no identity of its own: each call carries the token of the user who asked
(nginx puts it on /optimizer-api requests), so it reads only what that user may read."""

from datetime import datetime
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from optimizer.schemas.backend_ot import BackendOtSite, TimeseriesResponse
from optimizer.utils.exceptions import BackendOtError, BackendOtRefusedError


class BackendOtClient:
    def __init__(
        self, base_url: str, timeout_s: float, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"), timeout=httpx.Timeout(timeout_s), transport=transport
        )

    async def get_site(self, site_id: int, access_token: str | None) -> BackendOtSite | None:
        response = await self._get(f"/api/sites/{site_id}", {}, access_token)
        return None if response is None else _parse(BackendOtSite, response)

    async def timeseries(
        self,
        site_id: int,
        device_id: int,
        point_id: int,
        start: datetime,
        end: datetime,
        max_points: int,
        access_token: str | None,
    ) -> TimeseriesResponse:
        query = {
            "point_ids": str(point_id),
            "start_time": start.isoformat(),
            "end_time": end.isoformat(),
            "max_points": str(max_points),
        }
        response = await self._get(
            f"/api/device-point-readings/timeseries/site/{site_id}/device/{device_id}",
            query,
            access_token,
        )
        if response is None:
            raise BackendOtError(f"backend-ot has no device {device_id} on site {site_id}")
        return _parse(TimeseriesResponse, response)

    async def _get(
        self,
        path: str,
        query: dict[str, str],
        access_token: str | None,
    ) -> bytes | None:
        """The body, or None for a 404."""
        headers = {"Authorization": f"Bearer {access_token}"} if access_token else {}
        try:
            response = await self._client.get(path, params=query, headers=headers)
        except httpx.HTTPError as error:
            raise BackendOtError(f"backend-ot is unreachable ({type(error).__name__})") from error
        if response.status_code == 404:
            return None
        if response.status_code in (401, 403):
            raise BackendOtRefusedError(
                f"backend-ot refused the request ({response.status_code}): log in again, or "
                "check that you have access to this site"
            )
        if response.status_code >= 400:
            raise BackendOtError(f"backend-ot answered {response.status_code} for {path}")
        return response.content

    async def aclose(self) -> None:
        await self._client.aclose()


ModelT = TypeVar("ModelT", bound=BaseModel)


def _parse(model: type[ModelT], body: bytes) -> ModelT:
    try:
        return model.model_validate_json(body)
    except ValidationError as error:
        raise BackendOtError(
            f"backend-ot's answer doesn't match the expected shape ({error.error_count()} "
            "problems; contract drift?)"
        ) from error
