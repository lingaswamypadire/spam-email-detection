"""Training and serialization pipeline for SpamShield AI."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.eda import run_eda
from ml.evaluate import (
    evaluate_classifier,
    export_evaluation_plots,
    select_best_model,
    serialize_metrics_report,
)
from ml.preprocessing import (
    RANDOM_SEED,
    TextCleaningTransformer,
    TextPreprocessor,
    load_and_clean_dataset,
)

DATA_PATH = PROJECT_ROOT / "ml" / "data" / "spam_ham_dataset.csv"
SAVED_MODELS_DIR = PROJECT_ROOT / "ml" / "saved_models"
FIGURES_DIR = PROJECT_ROOT / "docs" / "figures"


def build_candidate_models() -> dict[str, Any]:
    """Instantiate the four candidate classification models with fixed random seeds."""
    return {
        "Multinomial Naive Bayes": MultinomialNB(alpha=0.5),
        "Logistic Regression": LogisticRegression(
            C=2.0,
            max_iter=1000,
            random_state=RANDOM_SEED,
        ),
        "Support Vector Machine": CalibratedClassifierCV(
            estimator=LinearSVC(C=1.0, random_state=RANDOM_SEED),
            cv=5,
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=None,
            n_jobs=-1,
            random_state=RANDOM_SEED,
        ),
    }


def train_and_evaluate(
    data_path: Path = DATA_PATH,
    saved_models_dir: Path = SAVED_MODELS_DIR,
    figures_dir: Path = FIGURES_DIR,
) -> dict:
    """Execute full leakage-free ML training, evaluation, comparison, and Joblib export."""
    saved_models_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    # Run EDA first to ensure dataset_summary.json and EDA plots exist
    run_eda(data_path=data_path, figures_dir=figures_dir, output_dir=saved_models_dir)

    df, _ = load_and_clean_dataset(data_path)
    X_raw = df["stripped_text"].to_numpy()
    y = df["label_num"].to_numpy()

    # Step 1: Stratified train/test split BEFORE any vectorization to prevent leakage
    X_train_raw, X_test_raw, y_train, y_test = train_test_split(
        X_raw,
        y,
        test_size=0.20,
        random_state=RANDOM_SEED,
        stratify=y,
    )

    # Step 2: Stateless per-document NLP normalization (lemmatization, stopword removal)
    preprocessor = TextPreprocessor(method="lemmatize", min_token_length=2)
    X_train_clean = preprocessor.preprocess_batch(X_train_raw)
    X_test_clean = preprocessor.preprocess_batch(X_test_raw)

    # Step 3: Fit TF-IDF vectorizer strictly on training corpus
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=20000,
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
    )
    X_train_vec = vectorizer.fit_transform(X_train_clean)
    X_test_vec = vectorizer.transform(X_test_clean)

    candidates = build_candidate_models()
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)

    evaluation_results = []
    cv_scores: dict[str, dict[str, float]] = {}
    trained_models: dict[str, Any] = {}

    for name, model in candidates.items():
        # 5-fold stratified CV on training set only (using an isolated pipeline so TF-IDF
        # is refit inside each CV fold — zero leakage during cross-validation as well!)
        cv_pipeline = Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        ngram_range=(1, 2),
                        max_features=20000,
                        min_df=2,
                        max_df=0.95,
                        sublinear_tf=True,
                    ),
                ),
                ("clf", model),
            ]
        )
        fold_f1 = cross_val_score(
            cv_pipeline,
            np.asarray(X_train_clean, dtype=object),
            y_train,
            cv=skf,
            scoring="f1",
            n_jobs=-1,
        )
        cv_scores[name] = {
            "mean": round(float(np.mean(fold_f1)), 4),
            "std": round(float(np.std(fold_f1)), 4),
        }

        # Fit final candidate on full training TF-IDF matrix and evaluate on held-out test set
        model.fit(X_train_vec, y_train)
        trained_models[name] = model

        res = evaluate_classifier(name, model, X_test_vec, y_test)
        evaluation_results.append(res)

    best_result = select_best_model(evaluation_results)
    best_model_name = best_result["model_name"]
    best_classifier = trained_models[best_model_name]

    # Build end-to-end scikit-learn Pipeline for inference on raw email text
    inference_pipeline = Pipeline(
        [
            ("cleaner", TextCleaningTransformer(method="lemmatize", min_token_length=2)),
            ("tfidf", vectorizer),
            ("classifier", best_classifier),
        ]
    )

    # Persist artifacts with Joblib
    joblib.dump(inference_pipeline, saved_models_dir / "spam_classifier_pipeline.joblib")
    joblib.dump(vectorizer, saved_models_dir / "tfidf_vectorizer.joblib")
    joblib.dump(best_classifier, saved_models_dir / "best_model.joblib")

    export_evaluation_plots(evaluation_results, figures_dir)
    report = serialize_metrics_report(
        evaluation_results,
        best_result,
        cv_scores,
        saved_models_dir / "model_metrics.json",
    )

    # Save concise model metadata for backend /info or /analytics
    metadata = {
        "best_model": best_model_name,
        "random_seed": RANDOM_SEED,
        "vocabulary_size": int(len(vectorizer.vocabulary_)),
        "ngram_range": [1, 2],
        "train_samples": int(len(X_train_raw)),
        "test_samples": int(len(X_test_raw)),
        "best_metrics": {
            "accuracy": best_result["accuracy"],
            "precision": best_result["precision"],
            "recall": best_result["recall"],
            "f1_score": best_result["f1_score"],
            "roc_auc": best_result["roc_auc"],
        },
    }
    with open(saved_models_dir / "model_metadata.json", "w", encoding="utf-8") as fp:
        json.dump(metadata, fp, indent=2)

    return report


if __name__ == "__main__":
    report = train_and_evaluate()
    print(json.dumps(report, indent=2))
