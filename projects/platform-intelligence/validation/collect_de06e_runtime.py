"""Collect DE-06E runtime counts and local performance measurements."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.exploration import query
from validate_de06e import DE06E_TABLES, load_runtime

ROOT = Path(__file__).resolve().parents[1]


def size_of(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def main() -> int:
    meta = load_runtime(ROOT / "runtime" / "silver-v2", "kinfield-metadata-acquisition-1")
    ops = load_runtime(ROOT / "runtime" / "de06e-operational-silver", "kinfield-silver-operational-validation-1")
    counts = {
        "metadata": {name: len(meta.get(name) or []) for name in DE06E_TABLES},
        "operational": {name: len(ops.get(name) or []) for name in DE06E_TABLES},
        "metadata_foundation": {
            "relationship_edge": len(meta.get("relationship_edge") or []),
            "expression_dependency": len(meta.get("expression_dependency") or []),
            "report_model_binding": len(meta.get("report_model_binding") or []),
        },
    }
    meta_manifest = json.loads((ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "manifest.json").read_text(encoding="utf-8"))
    ops_manifest = json.loads((ROOT / "runtime" / "de06e-operational-silver" / "kinfield-silver-operational-validation-1" / "silver-schema-0" / "current" / "manifest.json").read_text(encoding="utf-8"))
    table_dir = ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"
    started = time.perf_counter()
    query(table_dir, "SELECT COUNT(*) AS n FROM activity_event")
    query_seconds = round(time.perf_counter() - started, 4)
    performance = {
        "environment": "local Windows worktree; fictional evidence only",
        "metadata_transform_seconds": meta_manifest.get("elapsed_seconds"),
        "operational_transform_seconds": ops_manifest.get("elapsed_seconds"),
        "metadata_observations": meta_manifest.get("observations_selected"),
        "operational_observations": ops_manifest.get("observations_selected"),
        "metadata_activity_events": counts["metadata"]["activity_event"],
        "operational_activity_events": counts["operational"]["activity_event"],
        "runtime_parquet_bytes": size_of(ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"),
        "restricted_parquet_bytes": size_of(ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "restricted"),
        "publication_bytes": size_of(ROOT / "sample-data" / "silver"),
        "representative_query_seconds": query_seconds,
        "limitations": "These measurements are local demonstration-scale timings, not enterprise-scale claims.",
    }
    evidence = ROOT / "docs" / "engineering" / "de06e-evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "runtime-counts.json").write_text(json.dumps(counts, indent=2) + "\n", encoding="utf-8")
    (evidence / "performance.json").write_text(json.dumps(performance, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"counts": counts, "performance": performance}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
