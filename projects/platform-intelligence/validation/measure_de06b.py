"""Collect local DE-06B performance and storage measurements."""

from __future__ import annotations

import json
import time
from pathlib import Path

from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.exploration import query
from platform_intelligence.silver_v2.runner import transform


def dir_size(path: Path) -> int:
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    bronze = project / "runtime" / "de05-samples"
    full_root = project / "runtime" / "de06b-measure-full"
    incr_root = project / "runtime" / "de06b-measure-incr"
    table_dir = project / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"
    sample_dir = project / "sample-data" / "silver"

    started = time.perf_counter()
    full = transform(TransformContext(project, bronze, full_root, "kinfield-metadata-acquisition-1", None, mode="full"))
    full_elapsed = time.perf_counter() - started

    transform(TransformContext(project, bronze, incr_root, "kinfield-metadata-acquisition-1", None, mode="full"))
    started = time.perf_counter()
    incremental = transform(TransformContext(project, bronze, incr_root, "kinfield-metadata-acquisition-1", None, mode="incremental"))
    incr_elapsed = time.perf_counter() - started

    queries = {
        "workspace_inventory": "SELECT * FROM current_workspace_inventory",
        "artifact_inventory": "SELECT COUNT(*) AS n FROM artifact_observation",
        "capacity_placement": "SELECT * FROM workspace_capacity_placement",
        "membership": "SELECT * FROM group_membership_observation",
        "workspace_access": "SELECT * FROM workspace_role_assignments",
        "artifact_permissions": "SELECT * FROM artifact_permissions",
        "completeness": "SELECT COUNT(*) AS n FROM completeness_record",
        "provenance": "SELECT COUNT(*) AS n FROM evidence_lineage",
    }
    query_timings = {}
    for name, sql in queries.items():
        started = time.perf_counter()
        rows = query(table_dir, sql)
        query_timings[name] = {"elapsed_seconds": round(time.perf_counter() - started, 4), "row_count": len(rows)}

    result = {
        "baseline_id": "kinfield-metadata-acquisition-1",
        "schema_version": "silver-schema-0",
        "transform_version": "silver-v2-de06b-1",
        "environment": "local Windows Python demonstration runtime",
        "runs": 1,
        "full_rebuild": {
            "elapsed_seconds": round(full_elapsed, 3),
            "observations_selected": full.get("observations_selected"),
            "payloads_read": full.get("payloads_read"),
            "unique_payloads": full.get("unique_payloads"),
            "parsed_reuse": full.get("parsed_reuse"),
            "run_id": full.get("run_id"),
            "row_counts": {name: item["row_count"] for name, item in full["tables"].items()},
        },
        "incremental": {
            "elapsed_seconds": round(incr_elapsed, 3),
            "incremental_reuse": incremental.get("incremental_reuse"),
            "mode": incremental.get("mode"),
        },
        "parquet_bytes": dir_size(table_dir),
        "csv_bytes": dir_size(sample_dir),
        "query_timings": query_timings,
        "limitations": "These measurements describe a small fictional tenant. They are not enterprise performance claims.",
    }
    output = project / "docs" / "engineering" / "de06b-evidence" / "performance-measurements.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
