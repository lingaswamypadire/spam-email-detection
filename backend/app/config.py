"""Application configuration for SpamShield AI backend."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel


def _resolve_project_root() -> Path:
    # backend/app/config.py -> parent^2 is backend/, parent^3 is repo root
    return Path(__file__).resolve().parent.parent.parent


class Settings(BaseModel):
    """Runtime settings loaded from environment variables with safe defaults."""

    app_name: str = "SpamShield AI API"
    app_version: str = "1.0.0"
    project_root: Path = _resolve_project_root()
    model_path: Path = Path(
        os.getenv(
            "SPAMSHIELD_MODEL_PATH",
            str(_resolve_project_root() / "ml" / "saved_models" / "spam_classifier_pipeline.joblib"),
        )
    )
    metrics_path: Path = Path(
        os.getenv(
            "SPAMSHIELD_METRICS_PATH",
            str(_resolve_project_root() / "ml" / "saved_models" / "model_metrics.json"),
        )
    )
    dataset_summary_path: Path = Path(
        os.getenv(
            "SPAMSHIELD_DATASET_SUMMARY_PATH",
            str(_resolve_project_root() / "ml" / "saved_models" / "dataset_summary.json"),
        )
    )
    model_metadata_path: Path = Path(
        os.getenv(
            "SPAMSHIELD_MODEL_METADATA_PATH",
            str(_resolve_project_root() / "ml" / "saved_models" / "model_metadata.json"),
        )
    )
    database_path: Path = Path(
        os.getenv(
            "SPAMSHIELD_DB_PATH",
            str(_resolve_project_root() / "backend" / "data" / "spamshield.db"),
        )
    )
    cors_origins: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "SPAMSHIELD_CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://localhost:80",
        ).split(",")
        if origin.strip()
    ]
    max_history_records: int = int(os.getenv("SPAMSHIELD_MAX_HISTORY", "500"))


settings = Settings()
