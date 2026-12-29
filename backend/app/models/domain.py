"""Domain dataclasses representing persisted prediction records."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EmailAnalysisRecord:
    """Privacy-conscious representation of a classified email."""

    id: int
    subject: str
    body_preview: str
    content_sha256: str
    prediction: str
    confidence: float
    spam_probability: float
    ham_probability: float
    model_name: str
    timestamp: str
