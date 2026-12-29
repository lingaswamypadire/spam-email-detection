"""Model evaluation, comparison, and diagnostic chart generation for SpamShield AI."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    auc,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)


def evaluate_classifier(
    name: str,
    model: Any,
    X_test_vec: Any,
    y_test: np.ndarray,
) -> dict[str, Any]:
    """Compute classification metrics, confusion matrix, and ROC curve points for a trained model."""
    y_pred = model.predict(X_test_vec)

    if hasattr(model, "predict_proba"):
        y_scores = model.predict_proba(X_test_vec)[:, 1]
    elif hasattr(model, "decision_function"):
        raw_scores = model.decision_function(X_test_vec)
        y_scores = 1.0 / (1.0 + np.exp(-raw_scores))
    else:
        y_scores = y_pred.astype(float)

    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    tn, fp, fn, tp = (int(v) for v in cm.ravel())

    fpr, tpr, _ = roc_curve(y_test, y_scores)
    roc_auc = float(roc_auc_score(y_test, y_scores))

    # Downsample ROC curve to at most 40 points for compact frontend JSON rendering
    if len(fpr) > 40:
        indices = np.linspace(0, len(fpr) - 1, 40, dtype=int)
        fpr_sampled = fpr[indices]
        tpr_sampled = tpr[indices]
    else:
        fpr_sampled = fpr
        tpr_sampled = tpr

    roc_points = [
        {"fpr": round(float(x), 4), "tpr": round(float(y), 4)}
        for x, y in zip(fpr_sampled, tpr_sampled)
    ]

    return {
        "model_name": name,
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(roc_auc, 4),
        "confusion_matrix": {
            "matrix": [[tn, fp], [fn, tp]],
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "tp": tp,
        },
        "roc_curve": roc_points,
        "_fpr_full": fpr,
        "_tpr_full": tpr,
        "_auc_full": auc(fpr, tpr),
    }


def select_best_model(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Select the best model using F1-score, ROC-AUC, and Precision (not accuracy alone).

    Because spam datasets are moderately imbalanced and false positives harm usability,
    F1-score balances precision and recall, while ROC-AUC validates probability ranking.
    """
    return max(
        results,
        key=lambda r: (r["f1_score"], r["roc_auc"], r["precision"]),
    )


def export_evaluation_plots(
    results: list[dict[str, Any]],
    figures_dir: Path,
) -> None:
    """Save model comparison, confusion matrices, and ROC curves to docs/figures."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    # 1. Grouped metric comparison bar chart
    model_names = [r["model_name"] for r in results]
    metrics_keys = ["accuracy", "precision", "recall", "f1_score", "roc_auc"]
    metric_labels = ["Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC"]

    x = np.arange(len(model_names))
    width = 0.15
    fig, ax = plt.subplots(figsize=(12, 5.5))
    palette = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444"]

    for idx, (key, label) in enumerate(zip(metrics_keys, metric_labels)):
        vals = [r[key] for r in results]
        bars = ax.bar(x + (idx - 2) * width, vals, width, label=label, color=palette[idx])
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.3f}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.5,
                rotation=90,
            )

    ax.set_ylabel("Score")
    ax.set_title("Model Performance Comparison on Held-Out Test Set")
    ax.set_xticks(x)
    ax.set_xticklabels(model_names)
    ax.set_ylim(0.80, 1.06)
    ax.legend(loc="lower right", ncol=5, frameon=True)
    fig.tight_layout()
    fig.savefig(figures_dir / "model_comparison.png", dpi=150)
    plt.close(fig)

    # 2. Confusion matrices grid
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    for ax, res in zip(axes.ravel(), results):
        cm = np.array(res["confusion_matrix"]["matrix"])
        sns.heatmap(
            cm,
            annot=True,
            fmt="d",
            cmap="Blues",
            cbar=False,
            xticklabels=["Pred Ham", "Pred Spam"],
            yticklabels=["Actual Ham", "Actual Spam"],
            ax=ax,
        )
        ax.set_title(f"{res['model_name']} (F1={res['f1_score']:.4f})")
    fig.tight_layout()
    fig.savefig(figures_dir / "confusion_matrices.png", dpi=150)
    plt.close(fig)

    # 3. ROC Curves comparison
    fig, ax = plt.subplots(figsize=(8, 6))
    for res, color in zip(results, ["#2563eb", "#10b981", "#ef4444", "#f59e0b"]):
        ax.plot(
            res["_fpr_full"],
            res["_tpr_full"],
            lw=2,
            color=color,
            label=f"{res['model_name']} (AUC = {res['roc_auc']:.4f})",
        )
    ax.plot([0, 1], [0, 1], color="gray", linestyle="--", lw=1, label="Random Baseline")
    ax.set_xlim((0.0, 1.0))
    ax.set_ylim((0.0, 1.02))
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("ROC Curves — Spam Classification Models")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(figures_dir / "roc_curves.png", dpi=150)
    plt.close(fig)


def serialize_metrics_report(
    results: list[dict[str, Any]],
    best_result: dict[str, Any],
    cv_scores: dict[str, dict[str, float]],
    output_path: Path,
) -> dict[str, Any]:
    """Strip internal numpy arrays and persist evaluation report as JSON."""
    clean_models = []
    for res in results:
        clean_entry = {k: v for k, v in res.items() if not k.startswith("_")}
        clean_entry["cv_f1_mean"] = cv_scores[res["model_name"]]["mean"]
        clean_entry["cv_f1_std"] = cv_scores[res["model_name"]]["std"]
        clean_models.append(clean_entry)

    report = {
        "selection_criteria": (
            "Primary: F1-Score (Spam class) & ROC-AUC; Tie-breaker: Precision "
            "(minimizing false spam flags on legitimate ham emails) rather than accuracy alone."
        ),
        "best_model": best_result["model_name"],
        "models": clean_models,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as fp:
        json.dump(report, fp, indent=2)
    return report
