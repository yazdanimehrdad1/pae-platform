"""The EMS scheduler: a backtest of the dispatch policies on a site's history, and the LP one of
its re-plans solved, written out."""

from fastapi import APIRouter, Depends

from optimizer.api.dependencies import get_access_token, get_scheduling_service
from optimizer.scheduling.service import SchedulingService
from optimizer.schemas.backtest import BacktestRequest, BacktestResponse
from optimizer.schemas.formulation import FormulationRequest, LpFormulation

router = APIRouter(prefix="/scheduling", tags=["scheduling"])


@router.post(
    "/backtest",
    response_model=BacktestResponse,
    summary="Replay the scheduler on history: each policy's bill against no battery and hindsight",
)
async def backtest(
    body: BacktestRequest,
    service: SchedulingService = Depends(get_scheduling_service),
    access_token: str | None = Depends(get_access_token),
) -> BacktestResponse:
    return await service.backtest(body, access_token)


@router.post(
    "/formulation",
    response_model=LpFormulation,
    summary="The dispatch LP one re-plan of a backtest solved, written out with its numbers",
)
async def formulation(
    body: FormulationRequest,
    service: SchedulingService = Depends(get_scheduling_service),
    access_token: str | None = Depends(get_access_token),
) -> LpFormulation:
    return await service.formulation(body, access_token)
