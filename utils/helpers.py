import re
from pathlib import Path
from typing import Any


def slugify(value: str, default: str = "file") -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", value.strip()).strip("-._")
    return slug.lower() or default


def safe_output_path(directory: Path, filename: str, suffix: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    base = slugify(filename)
    if not base.endswith(suffix):
        base = f"{base}{suffix}"
    return directory / base


def merge_profile(existing: dict[str, Any], updates: dict[str, Any] | None) -> dict[str, Any]:
    merged = dict(existing)
    for key, value in (updates or {}).items():
        if value not in (None, "", []):
            merged[key] = value
    return merged


def normalize_documents(documents: list[str]) -> list[str]:
    return [doc.strip().lower() for doc in documents if doc.strip()]
