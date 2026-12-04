"""Vistaar AI Document Intelligence Foundation (Task 09C-1)."""

from backend.ai.models import AIObservation, AIStatusResponse, DocumentUnderstandingRequest, DocumentUnderstandingResult
from backend.ai.provider import AIProvider, AIProviderError, APPROVED_FREE_MODELS, GeminiFreeProvider
from backend.ai.service import list_ai_observations, understand_document

__all__ = [
    "AIObservation",
    "AIProvider",
    "AIProviderError",
    "AIStatusResponse",
    "APPROVED_FREE_MODELS",
    "DocumentUnderstandingRequest",
    "DocumentUnderstandingResult",
    "GeminiFreeProvider",
    "list_ai_observations",
    "understand_document",
]
