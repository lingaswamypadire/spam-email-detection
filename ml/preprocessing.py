"""Text preprocessing and dataset loading utilities for SpamShield AI."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Iterable

import nltk
import pandas as pd
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer, WordNetLemmatizer
from nltk.tokenize import word_tokenize
from sklearn.base import BaseEstimator, TransformerMixin

RANDOM_SEED = 42

URL_PATTERN = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", re.IGNORECASE)
HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
SUBJECT_PREFIX_PATTERN = re.compile(r"^\s*subject\s*:\s*", re.IGNORECASE)
NON_ALPHA_PATTERN = re.compile(r"[^a-z0-9\s]")
MULTISPACE_PATTERN = re.compile(r"\s+")

# Minimal fallback stopwords if NLTK corpus is unavailable in isolated test runs
_FALLBACK_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "has", "he", "in", "is", "it", "its", "of", "on", "that", "the",
        "to", "was", "were", "will", "with", "this", "they", "you", "your",
        "i", "me", "my", "we", "our", "or", "but", "not", "so", "if",
    }
)


def ensure_nltk_resources() -> None:
    """Download required NLTK resources if not already present locally."""
    resources = [
        ("corpora/stopwords", "stopwords"),
        ("corpora/wordnet", "wordnet"),
        ("corpora/omw-1.4", "omw-1.4"),
        ("tokenizers/punkt", "punkt"),
        ("tokenizers/punkt_tab", "punkt_tab"),
    ]
    for resource_path, package_name in resources:
        try:
            nltk.data.find(resource_path)
        except LookupError:
            nltk.download(package_name, quiet=True)


def _get_stopwords() -> set[str]:
    try:
        return set(stopwords.words("english"))
    except LookupError:
        try:
            ensure_nltk_resources()
            return set(stopwords.words("english"))
        except Exception:
            return set(_FALLBACK_STOPWORDS)


def _safe_tokenize(text: str) -> list[str]:
    try:
        return word_tokenize(text)
    except LookupError:
        try:
            ensure_nltk_resources()
            return word_tokenize(text)
        except Exception:
            return text.split()


def combine_subject_and_body(subject: str | None, body: str | None) -> str:
    """Combine email subject and body into a unified text string."""
    clean_subject = SUBJECT_PREFIX_PATTERN.sub("", (subject or "").strip())
    clean_body = (body or "").strip()
    if clean_subject and clean_body:
        return f"{clean_subject}\n{clean_body}"
    return clean_subject or clean_body


def clean_raw_text(text: str) -> str:
    """Clean raw email text while preserving semantic indicators like URLs and emails."""
    if not isinstance(text, str):
        text = "" if text is None else str(text)

    decoded = html.unescape(text)
    without_prefix = SUBJECT_PREFIX_PATTERN.sub("", decoded)
    without_html = HTML_TAG_PATTERN.sub(" ", without_prefix)
    normalized_urls = URL_PATTERN.sub(" urltoken ", without_html)
    normalized_emails = EMAIL_PATTERN.sub(" emailtoken ", normalized_urls)
    lowercased = normalized_emails.lower()
    alphanumeric_only = NON_ALPHA_PATTERN.sub(" ", lowercased)
    return MULTISPACE_PATTERN.sub(" ", alphanumeric_only).strip()


class TextPreprocessor:
    """Configurable NLP preprocessor supporting tokenization, stopwords, and lemmatization/stemming."""

    def __init__(self, method: str = "lemmatize", min_token_length: int = 2) -> None:
        if method not in {"lemmatize", "stem"}:
            raise ValueError("method must be 'lemmatize' or 'stem'")
        self.method = method
        self.min_token_length = min_token_length
        self._stop_words = _get_stopwords()
        self._lemmatizer = WordNetLemmatizer() if method == "lemmatize" else None
        self._stemmer = PorterStemmer() if method == "stem" else None

    def preprocess(self, text: str) -> str:
        """Clean, tokenize, remove stopwords, and normalize a single text string."""
        cleaned = clean_raw_text(text)
        if not cleaned:
            return ""

        tokens = _safe_tokenize(cleaned)
        processed_tokens: list[str] = []
        for token in tokens:
            if len(token) < self.min_token_length:
                continue
            if token in self._stop_words:
                continue
            if token.isdigit():
                continue

            if self._lemmatizer is not None:
                try:
                    normalized = self._lemmatizer.lemmatize(token)
                except LookupError:
                    ensure_nltk_resources()
                    normalized = self._lemmatizer.lemmatize(token)
            elif self._stemmer is not None:
                normalized = self._stemmer.stem(token)
            else:
                normalized = token

            if len(normalized) >= self.min_token_length:
                processed_tokens.append(normalized)

        return " ".join(processed_tokens)

    def preprocess_batch(self, texts: Iterable[str]) -> list[str]:
        """Preprocess an iterable of text strings."""
        return [self.preprocess(text) for text in texts]


class TextCleaningTransformer(BaseEstimator, TransformerMixin):
    """Scikit-learn compatible transformer wrapping TextPreprocessor."""

    def __init__(self, method: str = "lemmatize", min_token_length: int = 2) -> None:
        self.method = method
        self.min_token_length = min_token_length

    def fit(self, X: Iterable[str], y: object = None) -> "TextCleaningTransformer":
        self._preprocessor = TextPreprocessor(
            method=self.method,
            min_token_length=self.min_token_length,
        )
        return self

    def transform(self, X: Iterable[str]) -> list[str]:
        preprocessor = getattr(self, "_preprocessor", None)
        if preprocessor is None:
            preprocessor = TextPreprocessor(
                method=self.method,
                min_token_length=self.min_token_length,
            )
        return preprocessor.preprocess_batch(X)


def load_and_clean_dataset(csv_path: str | Path) -> tuple[pd.DataFrame, dict[str, int | float]]:
    """Load dataset CSV, validate columns, handle missing values, and deduplicate.

    Returns the cleaned DataFrame and an audit dictionary of cleaning stats.
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    raw_df = pd.read_csv(path)
    required_columns = {"label", "text", "label_num"}
    missing_cols = required_columns - set(raw_df.columns)
    if missing_cols:
        raise ValueError(f"Dataset missing required columns: {sorted(missing_cols)}")

    total_raw_rows = int(len(raw_df))
    missing_values_count = int(raw_df[["label", "text", "label_num"]].isnull().sum().sum())

    df = raw_df[["label", "text", "label_num"]].copy()
    df = df.dropna(subset=["label", "text", "label_num"])
    df["text"] = df["text"].astype(str).str.strip()
    df["label"] = df["label"].astype(str).str.strip().str.lower()
    df["label_num"] = df["label_num"].astype(int)

    # Remove rows with empty text after stripping the Subject: header
    df["stripped_text"] = df["text"].apply(lambda val: SUBJECT_PREFIX_PATTERN.sub("", val).strip())
    empty_after_strip = int((df["stripped_text"] == "").sum())
    df = df[df["stripped_text"] != ""].copy()

    # Deduplicate on normalized raw text to prevent train/test leakage across duplicates
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["stripped_text"]).reset_index(drop=True)
    duplicates_removed = int(before_dedup - len(df))

    df["char_length"] = df["stripped_text"].str.len()
    df["word_count"] = df["stripped_text"].str.split().str.len()

    ham_count = int((df["label_num"] == 0).sum())
    spam_count = int((df["label_num"] == 1).sum())
    total_clean_rows = int(len(df))

    stats: dict[str, int | float] = {
        "raw_rows": total_raw_rows,
        "missing_values": missing_values_count,
        "empty_rows_removed": empty_after_strip,
        "duplicates_removed": duplicates_removed,
        "clean_rows": total_clean_rows,
        "ham_count": ham_count,
        "spam_count": spam_count,
        "ham_percentage": round((ham_count / total_clean_rows) * 100, 2) if total_clean_rows else 0.0,
        "spam_percentage": round((spam_count / total_clean_rows) * 100, 2) if total_clean_rows else 0.0,
    }
    return df, stats
