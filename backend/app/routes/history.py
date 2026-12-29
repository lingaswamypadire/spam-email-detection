"""Email analysis history endpoints."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Query, Request

from backend.app.schemas.email import ClearHistoryResponse, HistoryItem, HistoryResponse

router = APIRouter(tags=["History"])


@router.get("/history", response_model=HistoryResponse, summary="List previously analyzed emails")
def get_history(
    request: Request,
    search: str | None = Query(default=None, max_length=120, description="Filter by subject or preview text"),
    classification: Literal["all", "spam", "ham"] = Query(default="all", description="Filter by predicted class"),
    limit: int = Query(default=100, ge=1, le=500),
) -> HistoryResponse:
    history_repo = request.app.state.history_repo
    filter_cls = None if classification == "all" else classification
    records = history_repo.list_records(search=search, classification=filter_cls, limit=limit)
    items = [
        HistoryItem(
            id=r.id,
            subject=r.subject,
            body_preview=r.body_preview,
            prediction=r.prediction,
            confidence=r.confidence,
            spam_probability=r.spam_probability,
            ham_probability=r.ham_probability,
            model_name=r.model_name,
            timestamp=r.timestamp,
        )
        for r in records
    ]
    return HistoryResponse(total=len(items), items=items)


@router.post("/history/clear", response_model=ClearHistoryResponse, summary="Clear stored prediction history")
def clear_history(request: Request) -> ClearHistoryResponse:
    history_repo = request.app.state.history_repo
    deleted_count = history_repo.clear_records()
    return ClearHistoryResponse(status="cleared", deleted_count=deleted_count)
