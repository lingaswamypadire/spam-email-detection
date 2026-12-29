"""Unit tests for NLP text preprocessing and dataset loading."""

from __future__ import annotations

from pathlib import Path

import pytest

from ml.preprocessing import (
    TextCleaningTransformer,
    TextPreprocessor,
    clean_raw_text,
    combine_subject_and_body,
    load_and_clean_dataset,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "ml" / "data" / "spam_ham_dataset.csv"


def test_clean_raw_text_normalizes_urls_emails_html_and_case() -> None:
    raw = "Subject: <p>WIN BIG at https://promo.example.com! Contact hero@spam.org now &amp; save.</p>"
    cleaned = clean_raw_text(raw)
    assert "subject" not in cleaned
    assert "urltoken" in cleaned
    assert "emailtoken" in cleaned
    assert "https" not in cleaned
    assert cleaned == cleaned.lower()


def test_combine_subject_and_body_handles_optional_subject() -> None:
    assert combine_subject_and_body("Subject: Meeting", "See you at 3pm") == "Meeting\nSee you at 3pm"
    assert combine_subject_and_body("", "Only body") == "Only body"
    assert combine_subject_and_body("   ", "  Trimmed  ") == "Trimmed"


def test_text_preprocessor_removes_stopwords_and_lemmatizes() -> None:
    prep = TextPreprocessor(method="lemmatize")
    output = prep.preprocess("The meetings are running smoothly for our teams!")
    tokens = output.split()
    assert "the" not in tokens
    assert "are" not in tokens
    assert "meeting" in tokens
    assert "team" in tokens


def test_text_preprocessor_stemming_and_invalid_method() -> None:
    prep = TextPreprocessor(method="stem")
    output = prep.preprocess("Running meetings quickly")
    assert "run" in output.split()

    with pytest.raises(ValueError, match="method must be"):
        TextPreprocessor(method="invalid")


def test_sklearn_transformer_fit_transform() -> None:
    transformer = TextCleaningTransformer(method="lemmatize")
    transformed = transformer.fit_transform([
        "Subject: Urgent Offer\nClaim your free cash prizes now!",
        "Hi team, please find the quarterly gas reports attached.",
    ])
    assert len(transformed) == 2
    assert all(isinstance(item, str) and len(item) > 0 for item in transformed)


def test_load_and_clean_dataset_deduplicates_and_validates() -> None:
    df, stats = load_and_clean_dataset(DATA_PATH)
    assert stats["missing_values"] == 0
    assert stats["duplicates_removed"] > 0
    assert stats["clean_rows"] == len(df)
    assert df["stripped_text"].duplicated().sum() == 0
    assert set(df["label_num"].unique()) == {0, 1}
