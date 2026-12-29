"""Email spam prediction endpoint."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request, status

from backend.app.schemas.email import PredictRequest, PredictResponse
from backend.app.services.privacy import build_privacy_preview, compute_content_digest

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Prediction"])


@router.post("/predict", response_model=PredictResponse, summary="Classify an email as Spam or Ham")
def predict_email(payload: PredictRequest, request: Request) -> PredictResponse:
    classifier = request.app.state.classifier
    history_repo = request.app.state.history_repo

    if not classifier or not classifier.is_loaded:
        logger.error("Prediction attempted while model is unavailable.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Classification model is currently unavailable.",
        )

    result = classifier.predict(subject=payload.subject, body=payload.body)

    safe_subject = build_privacy_preview(payload.subject, max_length=140) if payload.subject else "(No Subject)"
    safe_preview = build_privacy_preview(payload.body, max_length=220)
    digest = compute_content_digest(payload.subject, payload.body)

    record = history_repo.add_record(
        subject=safe_subject,
        body_preview=safe_preview,
        content_sha256=digest,
        prediction=result["prediction"],
        confidence=result["confidence"],
        spam_probability=result["spam_probability"],
        ham_probability=result["ham_probability"],
        model_name=result["model_name"],
    )

    return PredictResponse(
        id=record.id,
        prediction=record.prediction,
        is_spam=result["is_spam"],
        confidence=record.confidence,
        spam_probability=record.spam_probability,
        ham_probability=record.ham_probability,
        model_name=record.model_name,
        subject=record.subject,
        body_preview=record.body_preview,
        timestamp=record.timestamp,
    )
