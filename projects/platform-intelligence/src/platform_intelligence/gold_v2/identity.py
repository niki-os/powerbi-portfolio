"""Deterministic Gold identifiers."""

from __future__ import annotations

import hashlib


def gold_key(*parts: object) -> str:
    payload = "|".join("" if part is None else str(part) for part in parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def assessment_key(assessment_date: str, assessment_version: str) -> str:
    return f"{assessment_date}|{assessment_version}"
