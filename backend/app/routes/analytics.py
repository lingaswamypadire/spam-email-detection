"""Analytics and model evaluation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.schemas.email import AnalyticsResponse, HistoryItem, ModelMetricsResponse

router = APIRouter(tags=["Analytics"])


def _to_history_item(record) -> HistoryItem:
    return HistoryItem(
        id=record.id,
        subject=record.subject,
        body_preview=record.body_preview,
        prediction=record.prediction,
        confidence=record.confidence,
        spam_probability=record.spam_probability,
        ham_probability=record.ham_probability,
        model_name=record.model_name,
        timestamp=record.timestamp,
    )


@router.get("/analytics", response_model=AnalyticsResponse, summary="Get live classification analytics")
def get_analytics(request: Request) -> AnalyticsResponse:
    history_repo = request.app.state.history_repo
    stats = history_repo.get_analytics()
    return AnalyticsResponse(
        total_analyzed=stats["total_analyzed"],
        spam_count=stats["spam_count"],
        ham_count=stats["ham_count"],
        spam_percentage=stats["spam_percentage"],
        ham_percentage=stats["ham_percentage"],
        average_confidence=stats["average_confidence"],
        distribution=stats["distribution"],
        recent_activity=[_to_history_item(item) for item in stats["recent_activity"]],
    )


@router.get(
    "/models/metrics",
    response_model=ModelMetricsResponse,
    summary="Get ML model comparison metrics and dataset summary",
)
def get_model_metrics(request: Request) -> ModelMetricsResponse:
    classifier = request.app.state.classifier
    metrics = classifier.get_model_metrics()
    dataset_summary = classifier.get_dataset_summary()
    model_metadata = classifier.get_model_metadata()
    return ModelMetricsResponse(
        best_model=metrics.get("best_model", "Unknown"),
        selection_criteria=metrics.get("selection_criteria", ""),
        models=metrics.get("models", []),
        dataset_summary=dataset_summary,
        model_metadata=model_metadata,
    )
