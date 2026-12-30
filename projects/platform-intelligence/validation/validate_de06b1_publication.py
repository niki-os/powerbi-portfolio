"""Compare published Silver CSV samples with validated Parquet output."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.storage import table_to_rows

TABLES = [
    "tenant", "capacity", "capacity_observation", "workspace", "workspace_observation",
    "artifact", "artifact_observation", "directory_principal", "directory_principal_observation",
    "group_membership_observation", "unresolved_principal", "workspace_role_assignment",
    "artifact_permission_assignment", "report", "report_observation", "semantic_model",
    "semantic_model_observation", "evidence_lineage", "completeness_record",
    "transformation_run", "data_quality_issue",
]


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    parquet_dir = project / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"
    sample_dir = project / "sample-data" / "silver"
    index = list(csv.DictReader((sample_dir / "table-index.csv").open(encoding="utf-8")))
    failures = []
    compared = {}
    for name in TABLES:
        parquet_rows = table_to_rows(pq.read_table(parquet_dir / f"{name}.parquet"))
        csv_path = next(sample_dir / row["csv_path"] for row in index if row["table_name"] == name)
        with csv_path.open(encoding="utf-8", newline="") as handle:
            csv_rows = list(csv.DictReader(handle))
        if len(parquet_rows) != len(csv_rows):
            failures.append(f"{name} row count parquet={len(parquet_rows)} csv={len(csv_rows)}")
        compared[name] = {"parquet": len(parquet_rows), "csv": len(csv_rows)}
        index_row = next(row for row in index if row["table_name"] == name)
        if int(index_row["published_sample_row_count"]) != len(csv_rows):
            failures.append(f"{name} index count mismatch")
        if index_row["transformation_version"] != "silver-v2-de06b1-1":
            failures.append(f"{name} unexpected transformation version")
        if index_row["evidence_baseline"] != "kinfield-metadata-acquisition-1":
            failures.append(f"{name} unexpected baseline")
    manifest = json.loads((sample_dir / "sample-manifest.json").read_text(encoding="utf-8"))
    if manifest.get("baseline_id") != "kinfield-metadata-acquisition-1":
        failures.append("sample manifest baseline changed")
    result = {"ok": not failures, "failures": failures, "compared": compared, "published_tables": len(compared)}
    output = project / "docs" / "engineering" / "de06b1-evidence" / "publication-validation.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
