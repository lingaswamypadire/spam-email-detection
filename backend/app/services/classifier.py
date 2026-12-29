"""ML model loading and inference service for SpamShield AI."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

import joblib

logger = logging.getLogger(__name__)


def _ensure_ml_on_path(project_root: Path) -> None:
    root_str = str(project_root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


class SpamClassifierService:
    """Loads the serialized Joblib pipeline and performs email spam inference."""

    def __init__(
        self,
        model_path: Path,
        metrics_path: Path,
        dataset_summary_path: Path,
        model_metadata_path: Path,
        project_root: Path,
    ) -> None:
        self.model_path = model_path
        self.metrics_path = metrics_path
        self.dataset_summary_path = dataset_summary_path
        self.model_metadata_path = model_metadata_path
        self.project_root = project_root
        self._pipeline: Any = None
        self._metrics_cache: dict[str, Any] | None = None
        self._dataset_cache: dict[str, Any] | None = None
        self._metadata_cache: dict[str, Any] | None = None

    @property
    def is_loaded(self) -> bool:
        return self._pipeline is not None

    @property
    def model_name(self) -> str:
        meta = self.get_model_metadata()
        return str(meta.get("best_model", "SpamShield Classifier"))

    def load(self) -> None:
        """Load the serialized Joblib pipeline and evaluation metadata."""
        _ensure_ml_on_path(self.project_root)
        # Import ml.preprocessing so joblib can resolve TextCleaningTransformer
        import ml.preprocessing  # noqa: F401

        if not self.model_path.exists():
            raise FileNotFoundError(f"Serialized model not found at {self.model_path}")

        self._pipeline = joblib.load(self.model_path)
        self._metrics_cache = self._read_json(self.metrics_path)
        self._dataset_cache = self._read_json(self.dataset_summary_path)
        self._metadata_cache = self._read_json(self.model_metadata_path)
        logger.info("Loaded SpamShield model pipeline from %s", self.model_path)

    @staticmethod
    def _read_json(path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        with open(path, "r", encoding="utf-8") as fp:
            return json.load(fp)

    def predict(self, subject: str, body: str) -> dict[str, Any]:
        """Classify a single email into Spam or Ham with calibrated probabilities."""
        if not self.is_loaded:
            raise RuntimeError("Classifier model is not loaded.")

        from ml.preprocessing import combine_subject_and_body

        combined_text = combine_subject_and_body(subject, body)
        proba = self._pipeline.predict_proba([combined_text])[0]
        ham_prob = float(proba[0])
        spam_prob = float(proba[1])
        is_spam = spam_prob >= 0.5
        confidence_pct = round((spam_prob if is_spam else ham_prob) * 100.0, 2)

        return {
            "prediction": "Spam" if is_spam else "Ham",
            "is_spam": is_spam,
            "confidence": confidence_pct,
            "spam_probability": round(spam_prob, 4),
            "ham_probability": round(ham_prob, 4),
            "model_name": self.model_name,
        }

    def get_model_metrics(self) -> dict[str, Any]:
        if self._metrics_cache is None:
            self._metrics_cache = self._read_json(self.metrics_path)
        return self._metrics_cache

    def get_dataset_summary(self) -> dict[str, Any]:
        if self._dataset_cache is None:
            self._dataset_cache = self._read_json(self.dataset_summary_path)
        return self._dataset_cache

    def get_model_metadata(self) -> dict[str, Any]:
        if self._metadata_cache is None:
            self._metadata_cache = self._read_json(self.model_metadata_path)
        return self._metadata_cache
