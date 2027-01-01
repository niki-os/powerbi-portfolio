"""Publish fictional Silver v2 CSV samples from validated Parquet output."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.contracts import implemented_tables, load_contracts
from platform_intelligence.silver_v2.storage import table_to_rows

APPROVED_ORIGINS = {"simulated_api", "simulator", "historical_replay", "supplementary", "legacy_import"}
PUBLISHABLE_BASELINES = {
    "kinfield-metadata-acquisition-1",
    "kinfield-evidence-4",
    "kinfield-silver-operational-validation-1",
    "kinfield-silver-integration-validation-1",
    "kinfield-silver-de07a1-validation-1",
}
PROHIBITED = ("bearer ", "client_secret", "access_token", "-----begin")
RESTRICTED_TABLES = {"model_expression", "model_data_source", "semantic_model_definition_observation"}
SAMPLE_LIMIT = 250


class PublicationError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _representative_sample(name: str, rows: list[dict], key: str) -> list[dict]:
    ordered = sorted(rows, key=lambda row: str(row.get(key) or ""))
    selected = []
    seen = set()

    def add(row: dict) -> None:
        identity = str(row.get(key) or "")
        if identity in seen:
            return
        seen.add(identity)
        selected.append(row)

    predicates = {
        "activity_event": lambda row: str(row.get("event_at") or "").startswith("2026-08-15") or row.get("operation_name") in {"ViewReport", "CreateReport", "RefreshDataset"},
        "activity_attribution": lambda row: row.get("attribution_kind") in {"missing_historical_binding", "conflicting_historical_binding", "unresolved_model", "competing_structural_binding", "indirect_model", "direct_model", "event_level_model"},
        "refresh_event": lambda row: row.get("refresh_status") in {"Failed", "Completed", "Unknown"},
        "gateway_availability_interval": lambda row: row.get("availability_state") in {"unavailable", "unknown", "available"} or row.get("interval_state") in {"unavailable", "unknown", "available"},
        "capacity_utilization_observation": lambda row: row.get("telemetry_observed") is False or row.get("utilization_pct") == 0 or (row.get("delayed_operations") or 0) > 0,
        "incident_observation": lambda row: True,
        "user_license_assignment": lambda row: True,
        "principal_service_plan_observation": lambda row: True,
        "ownership_assignment": lambda row: True,
        "workspace_role_assignment": lambda row: True,
        "content_lifecycle_observation": lambda row: True,
        "governance_exception": lambda row: True,
        "license_expenditure": lambda row: True,
        "capacity_expenditure": lambda row: True,
        "observation_temporal_evidence": lambda row: row.get("source_observation_time") is None or row.get("effective_start_at") is not None,
        "unresolved_reference": lambda row: True,
        "source_conflict": lambda row: True,
        "completeness_record": lambda row: row.get("completeness_status") not in {"complete", "complete_empty"},
    }
    predicate = predicates.get(name)
    if predicate:
        matching = [row for row in ordered if predicate(row)]
        if name == "activity_attribution":
            priority = {
                "missing_historical_binding": 0,
                "conflicting_historical_binding": 1,
                "unresolved_model": 2,
                "competing_structural_binding": 3,
                "indirect_model": 4,
                "direct_model": 5,
                "event_level_model": 6,
            }
            matching.sort(key=lambda row: (priority.get(row.get("attribution_kind"), 9), str(row.get(key) or "")))
        for row in matching:
            add(row)
            if len(selected) >= SAMPLE_LIMIT:
                return selected
    for row in ordered:
        add(row)
        if len(selected) >= SAMPLE_LIMIT:
            break
    return selected


def publish_samples(project_root: Path, parquet_dir: Path, destination: Path, manifest: dict) -> dict:
    if manifest.get("baseline_id") not in PUBLISHABLE_BASELINES:
        raise PublicationError("Only approved fictional baselines may be published.")
    origins = set(manifest.get("origins") or [])
    if not origins or not origins.issubset(APPROVED_ORIGINS):
        raise PublicationError("Publication rejected enterprise or unknown-origin evidence.")
    contracts = load_contracts(project_root)
    tables = implemented_tables(contracts, ("DE-06B", "DE-06C", "DE-06D", "DE-06E", "DE-06F"))
    if "data_quality_issue" not in tables:
        tables.append("data_quality_issue")
    destination.mkdir(parents=True, exist_ok=True)
    schemas = destination / "schemas"
    schemas.mkdir(exist_ok=True)
    index_rows = []
    published = {}
    for name in tables:
        if name in RESTRICTED_TABLES:
            catalog = next(item for item in contracts["catalog"]["tables"] if item["table_name"] == name)
            index_rows.append({
                "table_name": name,
                "domain": catalog["domain"],
                "description": catalog["description"],
                "row_grain": catalog["row_grain"],
                "primary_key": ",".join(catalog["primary_key"]),
                "csv_path": "",
                "schema_reference": f"schemas/{name}.json",
                "evidence_baseline": manifest["baseline_id"],
                "schema_version": manifest["schema_version"],
                "transformation_version": manifest["transform_version"],
                "full_runtime_row_count": ((manifest.get("tables") or {}).get(name) or {}).get("row_count"),
                "published_sample_row_count": 0,
                "completeness": "see completeness_record",
                "sensitivity": catalog["sensitivity"],
                "publication_status": "restricted_not_published",
                "limitations": "Restricted structural metadata is retained in local runtime storage and is not published to the repository.",
            })
            schema_path = schemas / f"{name}.json"
            schema_path.write_text(json.dumps(contracts["columns"]["tables"][name], indent=2) + "\n", encoding="utf-8")
            continue
        source = parquet_dir / f"{name}.parquet"
        if not source.is_file():
            raise PublicationError(f"Missing runtime table {name}")
        table = pq.read_table(source)
        rows = table_to_rows(table)
        sampled = False
        if manifest.get("baseline_id") != "kinfield-metadata-acquisition-1" and len(rows) > SAMPLE_LIMIT:
            key = (contracts["keys"]["tables"][name]["primary_key"] or [table.column_names[0]])[0]
            rows = _representative_sample(name, rows, key)
            sampled = True
        text = json.dumps(rows, default=str).lower()
        for token in PROHIBITED:
            if token in text:
                raise PublicationError("Publication rejected prohibited credential material.")
        domain = next(item["domain"] for item in contracts["catalog"]["tables"] if item["table_name"] == name)
        folder = destination / domain
        folder.mkdir(exist_ok=True)
        csv_path = folder / f"{name}.csv"
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=table.column_names)
            writer.writeheader()
            for row in rows:
                writer.writerow({key: "" if row.get(key) is None else row.get(key) for key in table.column_names})
        schema_path = schemas / f"{name}.json"
        schema_path.write_text(json.dumps(contracts["columns"]["tables"][name], indent=2) + "\n", encoding="utf-8")
        catalog = next(item for item in contracts["catalog"]["tables"] if item["table_name"] == name)
        index_rows.append({
            "table_name": name,
            "domain": domain,
            "description": catalog["description"],
            "row_grain": catalog["row_grain"],
            "primary_key": ",".join(catalog["primary_key"]),
            "csv_path": str(csv_path.relative_to(destination)).replace("\\", "/"),
            "schema_reference": f"schemas/{name}.json",
            "evidence_baseline": manifest["baseline_id"],
            "schema_version": manifest["schema_version"],
            "transformation_version": manifest["transform_version"],
            "full_runtime_row_count": table.num_rows,
            "published_sample_row_count": len(rows),
            "completeness": "see completeness_record",
            "sensitivity": catalog["sensitivity"],
            "publication_status": "published_sample" if sampled else ("published" if table.num_rows else "schema_only"),
            "limitations": f"Fictional {manifest['baseline_id']} evidence. Baselines are published separately. Confidential identity and access tables are published only because the evidence is fictional.",
        })
        published[name] = {"rows": table.num_rows, "sha256": _sha256(csv_path), "csv": str(csv_path.relative_to(destination)).replace("\\", "/")}
    index_path = destination / "table-index.csv"
    with index_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(index_rows[0]))
        writer.writeheader()
        writer.writerows(index_rows)
    sample_manifest = {
        "baseline_id": manifest["baseline_id"],
        "schema_version": manifest["schema_version"],
        "transform_version": manifest["transform_version"],
        "source_runtime_manifest": manifest,
        "tables": published,
        "publication_status": "published",
    }
    (destination / "sample-manifest.json").write_text(json.dumps(sample_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return sample_manifest
