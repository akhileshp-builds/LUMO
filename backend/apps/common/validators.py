"""Shared input sanitization helpers."""


def strip_nul_bytes(value: str) -> str:
    """Remove NUL (0x00) characters that PostgreSQL TEXT columns reject."""
    return value.replace("\x00", "")
