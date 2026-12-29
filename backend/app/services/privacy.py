"""Privacy-conscious email representation helpers.

Instead of persisting full raw email bodies (which may contain PII, credentials,
or sensitive correspondence), SpamShield AI stores only a redacted, truncated
preview alongside a one-way SHA-256 content digest.
"""

from __future__ import annotations

import hashlib
import re

EMAIL_REDACT_PATTERN = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
LONG_NUMBER_PATTERN = re.compile(r"\b\d{6,}\b")
WHITESPACE_PATTERN = re.compile(r"\s+")


def redact_sensitive_tokens(text: str) -> str:
    """Mask email addresses and long numeric sequences (e.g., phone/card/account numbers)."""
    masked = EMAIL_REDACT_PATTERN.sub("[redacted-email]", text)
    masked = LONG_NUMBER_PATTERN.sub("[redacted-number]", masked)
    return WHITESPACE_PATTERN.sub(" ", masked).strip()


def build_privacy_preview(text: str, max_length: int = 200) -> str:
    """Create a redacted, length-bounded preview suitable for UI history display."""
    redacted = redact_sensitive_tokens(text)
    if len(redacted) <= max_length:
        return redacted
    return redacted[: max_length - 3].rstrip() + "..."


def compute_content_digest(subject: str, body: str) -> str:
    """Compute a SHA-256 fingerprint of the analyzed email without storing raw content."""
    payload = f"{subject}\n{body}".encode("utf-8", errors="replace")
    return hashlib.sha256(payload).hexdigest()
