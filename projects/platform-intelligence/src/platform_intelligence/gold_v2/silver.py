"""Silver v2 access for Gold. Gold does not read Bronze or legacy Silver."""

from __future__ import annotations

from pathlib import Path

from platform_intelligence.gold_v2.io import read_parquet_rows
from platform_intelligence.gold_v2 import SILVER_SCHEMA_VERSION

REQUIRED_TABLES = [
    "workspace",
    "workspace_observation",
    "report",
    "report_observation",
    "semantic_model",
    "semantic_model_observation",
    "artifact",
    "directory_principal",
    "directory_principal_observation",
    "capacity",
    "capacity_observation",
    "gateway",
    "gateway_observation",
    "content_lifecycle_observation",
    "ownership_assignment",
    "activity_event",
    "activity_attribution",
    "activity_classification",
    "activity_coverage_period",
    "freshness_requirement",
    "refresh_event",
    "report_model_binding",
    "workspace_role_assignment",
    "artifact_permission_assignment",
    "governance_exception",
    "governance_policy",
    "approved_external_admin",
    "observation_temporal_evidence",
    "completeness_record",
]


class SilverAccessError(RuntimeError):
    pass


def silver_current(silver_root: Path, baseline: str) -> Path:
    return silver_root / baseline / SILVER_SCHEMA_VERSION / "current"


def load_silver(silver_root: Path, baseline: str) -> dict:
    current = silver_current(silver_root, baseline)
    tables_dir = current / "tables"
    manifest_path = current / "manifest.json"
    if not tables_dir.is_dir():
        raise SilverAccessError(f"Silver v2 tables are missing under {tables_dir}")
    tables = {}
    missing = []
    for name in REQUIRED_TABLES:
        path = tables_dir / f"{name}.parquet"
        if not path.is_file():
            missing.append(name)
            tables[name] = []
        else:
            tables[name] = read_parquet_rows(path)
    if missing:
        raise SilverAccessError("Silver v2 is missing required tables: " + ", ".join(missing))
    temporal = {row["source_observation_id"]: row for row in tables["observation_temporal_evidence"] if row.get("source_observation_id")}
    manifest = {}
    if manifest_path.is_file():
        import json

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return {"tables": tables, "temporal": temporal, "manifest": manifest, "tables_dir": tables_dir, "current": current}
