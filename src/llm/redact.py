"""PII redaction layer applied to all outbound LLM messages."""

from __future__ import annotations

import copy
import re
from typing import Any

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"
)
LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?", re.IGNORECASE)
GITHUB_PROFILE_RE = re.compile(r"https?://(?:www\.)?github\.com/SiD-array/?", re.IGNORECASE)


def redact_text(text: str, extra_literals: list[str] | None = None) -> str:
    """Redact emails, phone numbers, personal links, and optional literal PII."""
    if not text:
        return text
    out = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    out = PHONE_RE.sub("[REDACTED_PHONE]", out)
    out = LINKEDIN_RE.sub("[REDACTED_LINKEDIN]", out)
    out = GITHUB_PROFILE_RE.sub("[REDACTED_GITHUB]", out)
    if extra_literals:
        for lit in extra_literals:
            if lit and len(lit) > 3:
                out = out.replace(lit, "[REDACTED]")
    return out


def redact_messages(
    messages: list[dict[str, Any]], extra_literals: list[str] | None = None
) -> list[dict[str, Any]]:
    """Return a deep-copied message list with PII redacted from all string content."""
    cleaned = copy.deepcopy(messages)
    for msg in cleaned:
        content = msg.get("content")
        if isinstance(content, str):
            msg["content"] = redact_text(content, extra_literals=extra_literals)
    return cleaned
