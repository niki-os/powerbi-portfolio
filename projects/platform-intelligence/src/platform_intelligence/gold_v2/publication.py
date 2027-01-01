"""Publish fictional Gold v2 CSV samples from validated Parquet output."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from platform_intelligence.gold_v2.io import read_parquet_rows
from platform_intelligence.gold_v2.schema import IMPLEMENTED_TABLES, IMPLEMENTED_VIEWS, TABLE_COLUMNS

PUBLISHABLE_BASELINES = {"kinfield-evidence-4", "kinfield-gold-inventory-governance-validation-1"}
PROHIBITED = ("bearer ", "client_secret", "access_token", "-----begin")
SAMPLE_LIMIT = 250
DOMAIN = {
    "gold_assessment_context": "shared",
    "gold_date": "shared",
    "gold_transformation_run": "shared",
    "gold_business_rule_version": "shared",
    "dim_workspace_as_of": "shared",
    "dim_content_as_of": "shared",
    "dim_semantic_model_as_of": "shared",
    "dim_principal_as_of": "shared",
    "dim_capacity_as_of": "shared",
    "dim_gateway_as_of": "shared",
    "fact_content_lifecycle": "inventory",
    "fact_content_inactivity": "inventory",
    "fact_activity_attribution": "inventory",
    "fact_ownership_state": "inventory",
    "fact_freshness_requirement": "inventory",
    "fact_model_refresh_state": "inventory",
    "fact_workspace_access_state": "governance",
    "fact_item_permission_state": "governance",
    "fact_governance_exception": "governance",
    "fact_approved_external_admin": "governance",
    "fact_workspace_governance_classification": "governance",
    "fact_evidence_sufficiency": "evidence",
    "fact_assessment_kpi": "assessment",
    "fact_kpi_contribution": "assessment",
    "vw_content_inactivity_distribution": "views",
    "vw_unused_content_investigation": "views",
    "vw_orphaned_content": "views",
    "vw_workspace_access": "views",
    "vw_governance_exceptions": "views",
    "vw_stale_models_and_reports": "views",
}


class PublicationError(RuntimeError):
    pass


def _sample(name: str, rows: list[dict]) -> list[dict]:
    if name not in {"fact_activity_attribution", "fact_kpi_contribution"}:
        return rows
    preferred = []
    if name == "fact_activity_attribution":
        preferred = [
            row
            for row in rows
            if row.get("attribution_kind")
            in {"missing_historical_binding", "competing_structural_binding", "indirect_model", "direct_model", "event_level_model"}
            or row.get("target_artifact_id") == "a118e99c-cf4d-5817-a886-8209275d2426"
        ]
    elif name == "fact_assessment_kpi":
        return rows
    elif name == "gold_assessment_context":
        return rows
    selected = []
    seen = set()
    for row in preferred + rows:
        identity = json.dumps(row, sort_keys=True, default=str)
        if identity in seen:
            continue
        seen.add(identity)
        selected.append(row)
        if len(selected) >= SAMPLE_LIMIT:
            break
    return selected


def publish_samples(current: Path, destination: Path, manifest: dict) -> dict:
    if manifest.get("baseline_id") not in PUBLISHABLE_BASELINES:
        raise PublicationError("Only approved fictional Gold baselines may be published.")
    destination.mkdir(parents=True, exist_ok=True)
    published = {}
    index_rows = []
    tables_dir = current / "tables"
    for name in IMPLEMENTED_TABLES + IMPLEMENTED_VIEWS:
        rows = read_parquet_rows(tables_dir / f"{name}.parquet")
        text = json.dumps(rows, default=str).lower()
        for token in PROHIBITED:
            if token in text:
                raise PublicationError("Publication rejected prohibited credential material.")
        sampled = _sample(name, rows)
        folder = destination / DOMAIN.get(name, "other")
        folder.mkdir(exist_ok=True)
        csv_path = folder / f"{name}.csv"
        columns = TABLE_COLUMNS[name]
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            for row in sampled:
                writer.writerow({key: "" if row.get(key) is None else row.get(key) for key in columns})
        digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()
        published[name] = {"rows": len(rows), "sample_rows": len(sampled), "sha256": digest, "csv": str(csv_path.relative_to(destination)).replace("\\", "/")}
        index_rows.append(
            {
                "table_name": name,
                "domain": DOMAIN.get(name, "other"),
                "full_runtime_row_count": len(rows),
                "published_sample_row_count": len(sampled),
                "csv_path": published[name]["csv"],
                "publication_status": "published_sample" if len(sampled) < len(rows) else "published",
                "candidate_status": "parallel_gold_v2_migration_candidate",
            }
        )
    with (destination / "table-index.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(index_rows[0]))
        writer.writeheader()
        writer.writerows(index_rows)
    sample_manifest = {
        "baseline_id": manifest["baseline_id"],
        "schema_version": manifest["schema_version"],
        "transform_version": manifest["transform_version"],
        "gold_run_id": manifest["gold_run_id"],
        "publication_status": "published",
        "candidate_status": "parallel_gold_v2_migration_candidate",
        "tables": published,
    }
    (destination / "sample-manifest.json").write_text(json.dumps(sample_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return sample_manifest
