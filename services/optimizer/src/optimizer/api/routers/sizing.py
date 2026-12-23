"""BESS sizing studies: create and edit them, see what they still need, run them."""

from fastapi import APIRouter, Depends, Response

from optimizer.api.dependencies import get_access_token, get_sizing_service
from optimizer.schemas.api_models import ProfilePreviewRequest, StudyWriteRequest
from optimizer.schemas.formulation import SizingFormulation
from optimizer.schemas.sizing import Checklist, ProfilePreview, Study, StudySummary
from optimizer.sizing.service import SizingService

router = APIRouter(prefix="/sizing", tags=["sizing"])


@router.get("/studies", response_model=list[StudySummary], summary="List sizing studies")
async def list_studies(
    service: SizingService = Depends(get_sizing_service),
) -> list[StudySummary]:
    return await service.list_studies()


@router.post("/studies", response_model=Study, status_code=201, summary="Create a sizing study")
async def create_study(
    body: StudyWriteRequest, service: SizingService = Depends(get_sizing_service)
) -> Study:
    return await service.create(body.name, body.inputs)


@router.get("/studies/{study_id}", response_model=Study, summary="A sizing study")
async def get_study(study_id: int, service: SizingService = Depends(get_sizing_service)) -> Study:
    return await service.get(study_id)


@router.put(
    "/studies/{study_id}",
    response_model=Study,
    summary="Replace a study's name and inputs (clears its last result)",
)
async def replace_study(
    study_id: int, body: StudyWriteRequest, service: SizingService = Depends(get_sizing_service)
) -> Study:
    return await service.replace(study_id, body.name, body.inputs)


@router.delete("/studies/{study_id}", status_code=204, summary="Delete a study")
async def delete_study(
    study_id: int, service: SizingService = Depends(get_sizing_service)
) -> Response:
    await service.delete(study_id)
    return Response(status_code=204)


@router.get(
    "/studies/{study_id}/checklist",
    response_model=Checklist,
    summary="What the study still needs before it can run",
)
async def study_checklist(
    study_id: int, service: SizingService = Depends(get_sizing_service)
) -> Checklist:
    return await service.checklist(study_id)


@router.get(
    "/studies/{study_id}/formulation",
    response_model=SizingFormulation,
    summary="The study's last run written out: sizes tried, dispatch rules and selection rule",
)
async def study_formulation(
    study_id: int, service: SizingService = Depends(get_sizing_service)
) -> SizingFormulation:
    return await service.formulation(study_id)


@router.post(
    "/studies/{study_id}/run",
    response_model=Study,
    summary="Run the study: read its profile, size every candidate, store the result",
)
async def run_study(
    study_id: int,
    service: SizingService = Depends(get_sizing_service),
    access_token: str | None = Depends(get_access_token),
) -> Study:
    return await service.run(study_id, access_token)


@router.post(
    "/preview",
    response_model=ProfilePreview,
    summary="The load and PV a run would size against, summarised (no study needed)",
)
async def preview_profiles(
    body: ProfilePreviewRequest,
    service: SizingService = Depends(get_sizing_service),
    access_token: str | None = Depends(get_access_token),
) -> ProfilePreview:
    return await service.preview(body.timezone, body.load, body.pv, access_token)
