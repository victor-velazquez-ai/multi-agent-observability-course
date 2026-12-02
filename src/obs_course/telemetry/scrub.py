"""Redacción neutral antes de construir atributos o exportar spans."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE = re.compile(r"(?<!\w)(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}(?!\w)")
AUTH = re.compile(r"(?i)(authorization\s*[:=]\s*)(?:bearer|basic)\s+[A-Za-z0-9+/=._-]+")
KEY = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|pk-lf-[A-Za-z0-9_-]{8,}|sk-lf-[A-Za-z0-9_-]{8,})\b")
WINDOWS_USER = re.compile(r"(?i)\b[A-Z]:\\Users\\[^\\\s]+")


def scrub_text(value: str) -> str:
    cleaned = EMAIL.sub("[REDACTED_EMAIL]", value)
    cleaned = PHONE.sub("[REDACTED_PHONE]", cleaned)
    cleaned = AUTH.sub(r"\1[REDACTED_AUTH]", cleaned)
    cleaned = KEY.sub("[REDACTED_KEY]", cleaned)
    return WINDOWS_USER.sub("[REDACTED_USER_PATH]", cleaned)


def scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: scrub(item) for key, item in value.items()}
    if isinstance(value, list):
        return [scrub(item) for item in value]
    if isinstance(value, tuple):
        return tuple(scrub(item) for item in value)
    if isinstance(value, Path):
        return scrub_text(str(value))
    if isinstance(value, str):
        return scrub_text(value)
    return value
