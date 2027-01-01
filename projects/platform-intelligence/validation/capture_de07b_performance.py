"""Capture local DE-07B performance measurements."""

from __future__ import annotations

import json
import time
from pathlib import Path

from platform_intelligence.gold_v2.exploration import query

PROJECT = Path(__file__).resolve().parents[1]
SILVER = PROJECT / "runtime" / "de07a1-replay-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current" / "tables"
GOLD = PROJECT / "runtime" / "de07b-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current"
MANIFEST = json.loads((GOLD / "manifest.json").read_text(encoding="utf-8"))


def folder_stats(path: Path) -> dict:
    files = list(path.glob("*.parquet"))
    return {"files": len(files), "bytes": sum(item.stat().st_size for item in files), "rows": None}


def main() -> None:
    started = time.perf_counter()
    query(GOLD / "tables", "SELECT COUNT(*) AS n FROM fact_activity_attribution")
    query_seconds = time.perf_counter() - started
    incremental = {}
    incremental_path = PROJECT / "runtime" / "de07b-incremental-validation.json"
    if incremental_path.is_file():
        incremental = json.loads(incremental_path.read_text(encoding="utf-8"))
    payload = {
        "silver_input": folder_stats(SILVER),
        "gold_output": folder_stats(GOLD / "tables"),
        "historical_assessment_count": 8,
        "transformation_seconds": MANIFEST.get("elapsed_seconds"),
        "gold_output_rows": {name: item.get("row_count") for name, item in (MANIFEST.get("tables") or {}).items()},
        "duckdb_attribution_count_seconds": round(query_seconds, 3),
        "incremental": incremental,
        "peak_memory": "not_measured",
        "notes": [
            "Local demonstration timings are not enterprise capacity claims.",
            "Attribution fact construction is the largest Gold output.",
            "DE-10 remains the dedicated scale phase.",
        ],
    }
    destination = PROJECT / "runtime" / "de07b-performance-baseline.json"
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
