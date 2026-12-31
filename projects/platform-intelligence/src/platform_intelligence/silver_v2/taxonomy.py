"""Versioned activity taxonomy shared with the approved Gold compatibility file."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path


TAXONOMY_VERSION = "kinfield-activity-ops-1"


def taxonomy_path(project_root: Path) -> Path:
    return project_root / "config" / "activity-operations.json"


@lru_cache(maxsize=4)
def load_taxonomy(project_root: str) -> dict:
    return json.loads(taxonomy_path(Path(project_root)).read_text(encoding="utf-8"))


def classify_operation(project_root: Path, operation: str | None) -> dict:
    catalog = load_taxonomy(str(project_root))
    version = catalog.get("classification_version") or TAXONOMY_VERSION
    default = catalog.get("default_category") or "unclassified"
    if not operation:
        return {
            "taxonomy_version": version,
            "operation_name": operation,
            "activity_category": default,
            "item_attribution": "none",
            "classification_status": "unclassified",
            "classification_rule": "missing_operation",
        }
    row = (catalog.get("operations") or {}).get(operation)
    if not row:
        return {
            "taxonomy_version": version,
            "operation_name": operation,
            "activity_category": default,
            "item_attribution": "none",
            "classification_status": "unclassified",
            "classification_rule": "unknown_operation",
        }
    category = row.get("category") or default
    return {
        "taxonomy_version": version,
        "operation_name": operation,
        "activity_category": category,
        "item_attribution": row.get("item_attribution") or "none",
        "classification_status": "classified" if category != "unclassified" else "unclassified",
        "classification_rule": "approved_operation_mapping",
    }


def taxonomy_rows(project_root: Path) -> list[dict]:
    catalog = load_taxonomy(str(project_root))
    version = catalog.get("classification_version") or TAXONOMY_VERSION
    rows = []
    for operation, spec in sorted((catalog.get("operations") or {}).items()):
        rows.append(
            {
                "taxonomy_version": version,
                "operation_name": operation,
                "activity_category": spec.get("category") or catalog.get("default_category") or "unclassified",
                "item_attribution": spec.get("item_attribution") or "none",
            }
        )
    return rows
