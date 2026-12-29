"""Tests for trained ML pipeline and serialized evaluation artifacts."""

from __future__ import annotations

import json
from pathlib import Path

import joblib

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAVED_MODELS_DIR = PROJECT_ROOT / "ml" / "saved_models"


def test_serialized_pipeline_predictions_and_probabilities() -> None:
    pipeline_path = SAVED_MODELS_DIR / "spam_classifier_pipeline.joblib"
    assert pipeline_path.exists()

    pipeline = joblib.load(pipeline_path)
    ham_sample = "Hi Daren, please review the attached meter 988291 gas nomination schedule."
    spam_sample = (
        "URGENT WINNER! Claim your FREE $5000 cash reward voucher now at http://claim.example.com"
    )

    preds = pipeline.predict([ham_sample, spam_sample])
    probs = pipeline.predict_proba([ham_sample, spam_sample])

    assert int(preds[0]) == 0
    assert int(preds[1]) == 1
    assert probs.shape == (2, 2)
    assert abs(float(probs[0].sum()) - 1.0) < 1e-6
    assert abs(float(probs[1].sum()) - 1.0) < 1e-6
    assert float(probs[0][0]) > 0.7
    assert float(probs[1][1]) > 0.7


def test_metrics_and_metadata_artifacts_are_consistent() -> None:
    metrics = json.loads((SAVED_MODELS_DIR / "model_metrics.json").read_text(encoding="utf-8"))
    metadata = json.loads((SAVED_MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))
    summary = json.loads((SAVED_MODELS_DIR / "dataset_summary.json").read_text(encoding="utf-8"))

    assert len(metrics["models"]) == 4
    model_names = {m["model_name"] for m in metrics["models"]}
    assert model_names == {
        "Multinomial Naive Bayes",
        "Logistic Regression",
        "Support Vector Machine",
        "Random Forest",
    }
    assert metrics["best_model"] == metadata["best_model"]

    expected_test_count = summary["split"]["test_rows"]
    for model in metrics["models"]:
        cm = model["confusion_matrix"]
        assert cm["tn"] + cm["fp"] + cm["fn"] + cm["tp"] == expected_test_count
        assert 0.0 < model["f1_score"] <= 1.0
        assert 0.0 < model["roc_auc"] <= 1.0
