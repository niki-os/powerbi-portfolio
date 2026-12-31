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
PROHIBITED = ("bearer ", "client_secret", "access_token", "-----begin")
RESTRICTED_TABLES = {"model_expression", "model_data_source", "semantic_model_definition_observation"}


class PublicationError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def publish_samples(project_root: Path, parquet_dir: Path, destination: Path, manifest: dict) -> dict:
    if manifest.get("baseline_id") != "kinfield-metadata-acquisition-1":
        raise PublicationError("Only the approved fictional metadata baseline may be published.")
    origins = set(manifest.get("origins") or [])
    if not origins or not origins.issubset(APPROVED_ORIGINS):
        raise PublicationError("Publication rejected enterprise or unknown-origin evidence.")
    contracts = load_contracts(project_root)
    tables = implemented_tables(contracts, ("DE-06B", "DE-06C", "DE-06D", "DE-06E"))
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
            "published_sample_row_count": table.num_rows,
            "completeness": "see completeness_record",
            "sensitivity": catalog["sensitivity"],
            "publication_status": "published" if table.num_rows else "schema_only",
            "limitations": "Fictional metadata baseline. Confidential identity and access tables are published only because the evidence is fictional.",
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
