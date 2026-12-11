"""backend-ot's /api/edge, called outbound over HTTPS with the box token. The cloud never calls the box."""

import httpx

from edge_collector import VERSION
from edge_collector.schemas.backend_ot import (
    EdgeFingerprintResponse,
    EdgePollPlan,
    EdgeReadingsResult,
    EdgeReadingsUpload,
    EdgeStatusReport,
    EdgeStatusResult,
)


class CloudRefusedError(Exception):
    """backend-ot refused the box: 401 (unknown or replaced token) or 409 (its site isn't in edge mode).
    Retrying won't help until someone fixes the pairing, so the box keeps collecting and waits."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code


class CloudClient:
    def __init__(self, base_url: str, token: str, timeout_seconds: float, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/") + "/api/edge",
            headers={"Authorization": f"Bearer {token}", "X-Edge-Collector-Version": VERSION},
            timeout=timeout_seconds,
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    @staticmethod
    def _check(response: httpx.Response) -> None:
        if response.status_code in (401, 409):
            raise CloudRefusedError(response.status_code, response.text[:300])
        response.raise_for_status()

    async def poll_plan(self) -> EdgePollPlan:
        response = await self._client.get("/poll-plan")
        self._check(response)
        return EdgePollPlan.model_validate_json(response.content)

    async def fingerprint(self, held: str | None) -> str:
        headers = {"X-Edge-Plan-Fingerprint": held} if held else None
        response = await self._client.get("/poll-plan/fingerprint", headers=headers)
        self._check(response)
        return EdgeFingerprintResponse.model_validate_json(response.content).fingerprint

    async def upload(self, upload: EdgeReadingsUpload) -> EdgeReadingsResult:
        response = await self._client.post(
            "/readings", content=upload.model_dump_json(), headers={"Content-Type": "application/json"}
        )
        self._check(response)
        return EdgeReadingsResult.model_validate_json(response.content)

    async def report_status(self, report: EdgeStatusReport) -> EdgeStatusResult:
        response = await self._client.post(
            "/status", content=report.model_dump_json(), headers={"Content-Type": "application/json"}
        )
        self._check(response)
        return EdgeStatusResult.model_validate_json(response.content)
