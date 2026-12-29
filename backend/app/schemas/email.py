"""Request and response Pydantic schemas for SpamShield AI."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

CONTROL_CHARS_PATTERN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_control_chars(value: str) -> str:
    return CONTROL_CHARS_PATTERN.sub("", value)


class PredictRequest(BaseModel):
    """Input payload for spam classification."""

    subject: str = Field(
        default="",
        max_length=500,
        description="Optional email subject line (max 500 characters).",
    )
    body: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="Email body text to classify (1 to 50,000 characters).",
    )

    @field_validator("subject")
    @classmethod
    def clean_subject(cls, value: str) -> str:
        return _sanitize_control_chars(value).strip()

    @field_validator("body")
    @classmethod
    def clean_body(cls, value: str) -> str:
        cleaned = _sanitize_control_chars(value).strip()
        if not cleaned:
            raise ValueError("Email body must contain non-whitespace text.")
        return cleaned


class PredictResponse(BaseModel):
    """Classification result returned by POST /api/predict."""

    id: int
    prediction: Literal["Spam", "Ham"]
    is_spam: bool
    confidence: float = Field(..., ge=0.0, le=100.0)
    spam_probability: float = Field(..., ge=0.0, le=1.0)
    ham_probability: float = Field(..., ge=0.0, le=1.0)
    model_name: str
    subject: str
    body_preview: str
    timestamp: str


class HealthResponse(BaseModel):
    """Health check response for GET /api/health."""

    status: Literal["healthy", "degraded"]
    model_loaded: bool
    model_name: str | None = None
    database_connected: bool
    version: str


class HistoryItem(BaseModel):
    """Single stored prediction record (privacy-conscious representation)."""

    id: int
    subject: str
    body_preview: str
    prediction: Literal["Spam", "Ham"]
    confidence: float
    spam_probability: float
    ham_probability: float
    model_name: str
    timestamp: str


class HistoryResponse(BaseModel):
    """Response for GET /api/history."""

    total: int
    items: list[HistoryItem]


class ClearHistoryResponse(BaseModel):
    """Response for POST /api/history/clear."""

    status: Literal["cleared"]
    deleted_count: int


class DistributionPoint(BaseModel):
    """Class distribution data point for dashboard charts."""

    name: Literal["Ham", "Spam"]
    count: int
    percentage: float


class AnalyticsResponse(BaseModel):
    """Aggregated analytics returned by GET /api/analytics."""

    total_analyzed: int
    spam_count: int
    ham_count: int
    spam_percentage: float
    ham_percentage: float
    average_confidence: float
    distribution: list[DistributionPoint]
    recent_activity: list[HistoryItem]


class ModelMetricsResponse(BaseModel):
    """Serialized evaluation metrics and dataset summary for frontend inspection."""

    best_model: str
    selection_criteria: str
    models: list[dict[str, Any]]
    dataset_summary: dict[str, Any]
    model_metadata: dict[str, Any]
