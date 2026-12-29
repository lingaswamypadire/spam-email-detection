"""History repository protocol and in-memory implementation (replaced by SQLite in Phase 5)."""

from __future__ import annotations

from datetime import datetime, timezone
from threading import Lock
from typing import Protocol

from backend.app.models.domain import EmailAnalysisRecord


class HistoryRepository(Protocol):
    """Storage interface for email analysis records."""

    def is_connected(self) -> bool:
        ...

    def add_record(
        self,
        subject: str,
        body_preview: str,
        content_sha256: str,
        prediction: str,
        confidence: float,
        spam_probability: float,
        ham_probability: float,
        model_name: str,
    ) -> EmailAnalysisRecord:
        ...

    def list_records(
        self,
        search: str | None = None,
        classification: str | None = None,
        limit: int = 100,
    ) -> list[EmailAnalysisRecord]:
        ...

    def get_analytics(self) -> dict:
        ...

    def clear_records(self) -> int:
        ...


class InMemoryHistoryRepository:
    """Thread-safe in-memory history store used prior to SQLite wiring or for isolated tests."""

    def __init__(self, max_records: int = 500) -> None:
        self._records: list[EmailAnalysisRecord] = []
        self._next_id = 1
        self._max_records = max_records
        self._lock = Lock()

    def is_connected(self) -> bool:
        return True

    def add_record(
        self,
        subject: str,
        body_preview: str,
        content_sha256: str,
        prediction: str,
        confidence: float,
        spam_probability: float,
        ham_probability: float,
        model_name: str,
    ) -> EmailAnalysisRecord:
        with self._lock:
            record = EmailAnalysisRecord(
                id=self._next_id,
                subject=subject,
                body_preview=body_preview,
                content_sha256=content_sha256,
                prediction=prediction,
                confidence=confidence,
                spam_probability=spam_probability,
                ham_probability=ham_probability,
                model_name=model_name,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            self._next_id += 1
            self._records.insert(0, record)
            if len(self._records) > self._max_records:
                self._records = self._records[: self._max_records]
            return record

    def list_records(
        self,
        search: str | None = None,
        classification: str | None = None,
        limit: int = 100,
    ) -> list[EmailAnalysisRecord]:
        with self._lock:
            items = list(self._records)

        if classification and classification.lower() in {"spam", "ham"}:
            target = classification.lower()
            items = [r for r in items if r.prediction.lower() == target]

        if search:
            q = search.strip().lower()
            items = [
                r
                for r in items
                if q in r.subject.lower() or q in r.body_preview.lower()
            ]

        return items[:limit]

    def get_analytics(self) -> dict:
        with self._lock:
            items = list(self._records)

        total = len(items)
        spam_count = sum(1 for r in items if r.prediction == "Spam")
        ham_count = total - spam_count
        spam_pct = round((spam_count / total) * 100.0, 2) if total else 0.0
        ham_pct = round((ham_count / total) * 100.0, 2) if total else 0.0
        avg_conf = round(sum(r.confidence for r in items) / total, 2) if total else 0.0

        return {
            "total_analyzed": total,
            "spam_count": spam_count,
            "ham_count": ham_count,
            "spam_percentage": spam_pct,
            "ham_percentage": ham_pct,
            "average_confidence": avg_conf,
            "distribution": [
                {"name": "Ham", "count": ham_count, "percentage": ham_pct},
                {"name": "Spam", "count": spam_count, "percentage": spam_pct},
            ],
            "recent_activity": items[:5],
        }

    def clear_records(self) -> int:
        with self._lock:
            count = len(self._records)
            self._records.clear()
            return count
