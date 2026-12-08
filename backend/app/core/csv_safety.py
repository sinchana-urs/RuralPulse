"""Shared CSV serialization safety helpers to prevent spreadsheet formula injection."""

import re
from typing import Any

_NUMERIC_RE = re.compile(r"^-?\d+(?:\.\d+)?$")
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: Any) -> Any:
    """
    Neutralizes CSV/DDE spreadsheet formula injection by prefixing risky leading
    characters with a single quote while preserving valid numeric scalars.
    """
    if value is None or isinstance(value, (int, float)):
        return value
    text = str(value)
    if not text:
        return ""
    stripped = text.lstrip(" ")
    if stripped.startswith(_FORMULA_PREFIXES):
        if stripped.startswith("-") and _NUMERIC_RE.match(stripped):
            return text
        return f"'{text}"
    return text
