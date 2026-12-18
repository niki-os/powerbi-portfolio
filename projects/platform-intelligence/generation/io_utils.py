"""Shared writers for deterministic JSON."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def dump(path: Path, payload) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def by_key(rows: list[dict]) -> dict[str, dict]:
    return {row["key"]: row for row in rows}
