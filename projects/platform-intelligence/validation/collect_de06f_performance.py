"""Collect preliminary DE-06F performance measurements."""

from __future__ import annotations

import json
import time
from pathlib import Path

from platform_intelligence.silver_v2.exploration import query

ROOT = Path(__file__).resolve().parents[1]


def dir_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    metadata = manifest(ROOT / "runtime" / "de06f-metadata-silver" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "manifest.json")
    operational = manifest(ROOT / "runtime" / "de06f-operational-silver" / "kinfield-silver-operational-validation-1" / "silver-schema-0" / "current" / "manifest.json")
    historical = manifest(ROOT / "runtime" / "de06f-historical-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "manifest.json")
    started = time.perf_counter()
    query(ROOT / "runtime" / "de06f-historical-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables", "SELECT COUNT(*) AS n FROM activity_event")
    query_seconds = round(time.perf_counter() - started, 4)
    incremental = json.loads((ROOT / "docs" / "engineering" / "de06f-evidence" / "incremental-correctness.json").read_text(encoding="utf-8"))
    result = {
        "environment": "local Windows worktree; fictional evidence only",
        "metadata_observations": metadata["observations_selected"],
        "operational_observations": operational["observations_selected"],
        "historical_observations": historical["observations_selected"],
        "metadata_payloads_read": metadata["payloads_read"],
        "historical_payloads_read": historical["payloads_read"],
        "historical_unique_payloads": historical["unique_payloads"],
        "metadata_transform_seconds": metadata["elapsed_seconds"],
        "operational_transform_seconds": operational["elapsed_seconds"],
        "historical_transform_seconds": historical["elapsed_seconds"],
        "historical_query_seconds": query_seconds,
        "historical_runtime_bytes": dir_bytes(ROOT / "runtime" / "de06f-historical-silver"),
        "historical_restricted_bytes": dir_bytes(ROOT / "runtime" / "de06f-historical-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "restricted"),
        "publication_bytes": dir_bytes(ROOT / "sample-data" / "silver"),
        "incremental_ok": incremental.get("ok"),
        "limitations": "These measurements are local demonstration-scale timings, not enterprise-scale claims. Stage-level timings beyond total transformation and one DuckDB query were not separately instrumented.",
        "de10_concerns": [
            "Historical transformation remains dominated by observation enumeration and operational row construction.",
            "Publication sampling of large historical tables is slower than metadata publication.",
            "DuckDB view construction over the full historical population should be remeasured in DE-10.",
        ],
    }
    out = ROOT / "docs" / "engineering" / "de06f-evidence" / "performance.json"
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
