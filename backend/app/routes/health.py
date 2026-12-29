"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.config import settings
from backend.app.schemas.email import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Check backend and model status")
def health_check(request: Request) -> HealthResponse:
    classifier = request.app.state.classifier
    history_repo = request.app.state.history_repo

    model_loaded = bool(classifier and classifier.is_loaded)
    db_connected = bool(history_repo and history_repo.is_connected())

    return HealthResponse(
        status="healthy" if (model_loaded and db_connected) else "degraded",
        model_loaded=model_loaded,
        model_name=classifier.model_name if model_loaded else None,
        database_connected=db_connected,
        version=settings.app_version,
    )
