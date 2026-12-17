"""Controlled, configurable conversation title generation without extra AI calls."""

import re

from django.conf import settings

_MARKDOWN_PREFIX_RE = re.compile(r"^[#>\-\*\d\.\s`]+")
_WHITESPACE_RE = re.compile(r"\s+")


def generate_conversation_title(content: str) -> str:
    """Derive a clean, bounded conversation title from the first user prompt."""
    strategy = getattr(settings, "CONVERSATION_TITLE_STRATEGY", "first_prompt")
    max_length = max(12, int(getattr(settings, "CONVERSATION_TITLE_MAX_LENGTH", 60)))

    if strategy == "static" or not content or not content.strip():
        return "New Chat"

    first_non_empty_line = next(
        (line.strip() for line in content.splitlines() if line.strip()),
        "",
    )
    cleaned = _MARKDOWN_PREFIX_RE.sub("", first_non_empty_line)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()

    if not cleaned:
        cleaned = _WHITESPACE_RE.sub(" ", content).strip()
    if not cleaned:
        return "New Chat"

    if len(cleaned) <= max_length:
        return cleaned

    truncated = cleaned[:max_length].rsplit(" ", 1)[0].strip()
    if not truncated:
        truncated = cleaned[:max_length].strip()
    return f"{truncated}..."
