"""Logging filters preventing accidental credential or token exposure."""

import logging
import re

_SECRET_PATTERNS = [
    (re.compile(r"sk-ant-[A-Za-z0-9\-_]+"), "sk-ant-[REDACTED]"),
    (re.compile(r"AIza[A-Za-z0-9\-_]+"), "AIza[REDACTED]"),
    (re.compile(r"AQ\.[A-Za-z0-9\-_]+"), "AQ.[REDACTED]"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-_\.]+", re.IGNORECASE), r"\1[REDACTED]"),
    (
        re.compile(
            r"(lumo_(?:access|refresh)_token=)[^;\s]+",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
]


def redact_sensitive_text(text: str) -> str:
    """Scrub API keys, bearer tokens, and auth cookies from log strings."""
    result = text
    for pattern, replacement in _SECRET_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


class SensitiveDataFilter(logging.Filter):
    """Sanitize formatted log records before emission."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_sensitive_text(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: redact_sensitive_text(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    redact_sensitive_text(arg) if isinstance(arg, str) else arg
                    for arg in record.args
                )
        return True
