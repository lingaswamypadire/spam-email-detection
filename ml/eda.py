"""Exploratory Data Analysis (EDA) script for SpamShield AI email dataset."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.preprocessing import RANDOM_SEED, TextPreprocessor, load_and_clean_dataset

DATA_PATH = PROJECT_ROOT / "ml" / "data" / "spam_ham_dataset.csv"
FIGURES_DIR = PROJECT_ROOT / "docs" / "figures"
SAVED_MODELS_DIR = PROJECT_ROOT / "ml" / "saved_models"


def run_eda(
    data_path: Path = DATA_PATH,
    figures_dir: Path = FIGURES_DIR,
    output_dir: Path = SAVED_MODELS_DIR,
) -> dict:
    """Execute dataset validation, EDA computations, and visualization exports."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    df, cleaning_stats = load_and_clean_dataset(data_path)

    # Stratified 80/20 split check to confirm exact split sizes without leakage
    train_df, test_df = train_test_split(
        df,
        test_size=0.20,
        random_state=RANDOM_SEED,
        stratify=df["label_num"],
    )

    preprocessor = TextPreprocessor(method="lemmatize")
    df["processed_text"] = preprocessor.preprocess_batch(df["stripped_text"])

    sns.set_theme(style="whitegrid", palette="muted")

    # 1. Class distribution plot
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    class_counts = df["label"].value_counts().reindex(["ham", "spam"])
    colors = ["#2563eb", "#ef4444"]
    sns.barplot(
        x=["Ham (Not Spam)", "Spam"],
        y=class_counts.values,
        hue=["Ham (Not Spam)", "Spam"],
        palette=colors,
        legend=False,
        ax=axes[0],
    )
    axes[0].set_title("Email Class Distribution (Deduplicated)")
    axes[0].set_ylabel("Number of Emails")
    for idx, val in enumerate(class_counts.values):
        axes[0].text(idx, val + 40, f"{val:,}", ha="center", fontweight="bold")

    axes[1].pie(
        class_counts.values,
        labels=["Ham", "Spam"],
        autopct="%1.1f%%",
        startangle=140,
        colors=colors,
        wedgeprops={"edgecolor": "white", "linewidth": 2},
    )
    axes[1].set_title("Class Share (%)")
    fig.tight_layout()
    fig.savefig(figures_dir / "class_distribution.png", dpi=150)
    plt.close(fig)

    # 2. Text length distribution (word count & char length capped at 95th pct for readability)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    word_cap = int(df["word_count"].quantile(0.95))
    char_cap = int(df["char_length"].quantile(0.95))

    sns.histplot(
        data=df[df["word_count"] <= word_cap],
        x="word_count",
        hue="label",
        bins=35,
        kde=True,
        palette={"ham": "#2563eb", "spam": "#ef4444"},
        ax=axes[0],
    )
    axes[0].set_title(f"Word Count Distribution (<= 95th pct: {word_cap} words)")
    axes[0].set_xlabel("Word Count")

    sns.histplot(
        data=df[df["char_length"] <= char_cap],
        x="char_length",
        hue="label",
        bins=35,
        kde=True,
        palette={"ham": "#2563eb", "spam": "#ef4444"},
        ax=axes[1],
    )
    axes[1].set_title(f"Character Length Distribution (<= 95th pct: {char_cap} chars)")
    axes[1].set_xlabel("Character Length")
    fig.tight_layout()
    fig.savefig(figures_dir / "text_length_distribution.png", dpi=150)
    plt.close(fig)

    # 3. Top tokens in Ham vs Spam
    ham_tokens = Counter(" ".join(df[df["label"] == "ham"]["processed_text"]).split())
    spam_tokens = Counter(" ".join(df[df["label"] == "spam"]["processed_text"]).split())
    top_ham = ham_tokens.most_common(15)
    top_spam = spam_tokens.most_common(15)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    ham_words, ham_freqs = zip(*reversed(top_ham))
    spam_words, spam_freqs = zip(*reversed(top_spam))

    axes[0].barh(ham_words, ham_freqs, color="#2563eb")
    axes[0].set_title("Top 15 Preprocessed Tokens — Ham Emails")
    axes[0].set_xlabel("Frequency")

    axes[1].barh(spam_words, spam_freqs, color="#ef4444")
    axes[1].set_title("Top 15 Preprocessed Tokens — Spam Emails")
    axes[1].set_xlabel("Frequency")

    fig.tight_layout()
    fig.savefig(figures_dir / "top_tokens_by_class.png", dpi=150)
    plt.close(fig)

    length_stats = {}
    for cls in ("ham", "spam"):
        sub = df[df["label"] == cls]
        length_stats[cls] = {
            "mean_word_count": round(float(sub["word_count"].mean()), 2),
            "median_word_count": round(float(sub["word_count"].median()), 2),
            "mean_char_length": round(float(sub["char_length"].mean()), 2),
            "median_char_length": round(float(sub["char_length"].median()), 2),
        }

    summary = {
        "dataset_name": "Enron-Spam Email Dataset (spam_ham_dataset.csv)",
        "dataset_type": "Email (Subject + Body)",
        "cleaning": cleaning_stats,
        "split": {
            "test_size": 0.20,
            "random_seed": RANDOM_SEED,
            "stratified": True,
            "train_rows": int(len(train_df)),
            "train_ham": int((train_df["label_num"] == 0).sum()),
            "train_spam": int((train_df["label_num"] == 1).sum()),
            "test_rows": int(len(test_df)),
            "test_ham": int((test_df["label_num"] == 0).sum()),
            "test_spam": int((test_df["label_num"] == 1).sum()),
        },
        "length_stats": length_stats,
        "top_tokens": {
            "ham": [{"token": t, "count": int(c)} for t, c in top_ham],
            "spam": [{"token": t, "count": int(c)} for t, c in top_spam],
        },
    }

    with open(output_dir / "dataset_summary.json", "w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2)

    return summary


if __name__ == "__main__":
    result = run_eda()
    print(json.dumps(result, indent=2))
