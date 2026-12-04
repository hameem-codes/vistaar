"""AI Document Intelligence API routes (Task 09C-1)."""

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.ai.models import (
    AIObservation,
    AIObservationDetailResponse,
    AIObservationReviewRequest,
    AIStatusResponse,
    DocumentUnderstandingRequest,
    DocumentUnderstandingResult,
)
from backend.ai.provider import AIProviderError, APPROVED_FREE_MODELS, get_configured_provider
from backend.ai.service import (
    find_cross_document_candidates,
    get_ai_observation_detail,
    list_ai_observations,
    review_ai_observation,
    understand_document,
)
from backend.api.routes.projects import get_project_scoped_settings
from backend.config import Settings

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])


@router.get("/status", response_model=AIStatusResponse)
def ai_status() -> AIStatusResponse:
    provider = get_configured_provider()
    if provider is None:
        return AIStatusResponse(
            enabled=False,
            reason="AI disabled: set VISTAAR_AI_PROVIDER, VISTAAR_AI_API_KEY, and an approved free-tier model.",
        )
    approved = provider.model_name in APPROVED_FREE_MODELS.get(provider.provider_name, set())
    return AIStatusResponse(
        enabled=True,
        provider=provider.provider_name,
        model=provider.model_name,
        approved_free_model=approved,
    )


@router.post("/understand", response_model=DocumentUnderstandingResult)
def ai_understand_document(
    body: DocumentUnderstandingRequest,
    project_id: str | None = Query(default=None),
    settings: Settings = Depends(get_project_scoped_settings),
) -> DocumentUnderstandingResult:
    provider = get_configured_provider()
    if provider is None:
        raise HTTPException(status_code=503, detail="AI provider is disabled or unconfigured.")
    try:
        return understand_document(
            body,
            provider,
            settings.resolved_processed_data_dir,
            project_id=project_id,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc))


@router.get("/observations", response_model=list[AIObservation])
def ai_observations(
    document_id: str | None = Query(default=None),
    settings: Settings = Depends(get_project_scoped_settings),
) -> list[AIObservation]:
    return list_ai_observations(settings.resolved_processed_data_dir, document_id=document_id)


@router.get("/candidates")
def ai_cross_document_candidates(
    settings: Settings = Depends(get_project_scoped_settings),
) -> list[dict]:
    return find_cross_document_candidates(settings.resolved_processed_data_dir)


@router.get("/observations/{observation_id}", response_model=AIObservationDetailResponse)
def ai_observation_detail(
    observation_id: str,
    project_id: str | None = Query(default=None),
    settings: Settings = Depends(get_project_scoped_settings),
) -> AIObservationDetailResponse:
    detail = get_ai_observation_detail(settings.resolved_processed_data_dir, observation_id, project_id=project_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"AI observation '{observation_id}' not found.")
    return detail


@router.post("/observations/{observation_id}/review", response_model=AIObservationDetailResponse)
def ai_observation_review(
    observation_id: str,
    body: AIObservationReviewRequest,
    project_id: str | None = Query(default=None),
    settings: Settings = Depends(get_project_scoped_settings),
) -> AIObservationDetailResponse:
    detail = review_ai_observation(settings.resolved_processed_data_dir, observation_id, body, project_id=project_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"AI observation '{observation_id}' not found.")
    return detail
