"""Collect local DE-06C performance measurements."""

from __future__ import annotations

import json
import time
from pathlib import Path

from platform_intelligence.silver_v2.exploration import query

ROOT = Path(__file__).resolve().parents[1]
CURRENT = ROOT / "runtime/silver-v2/kinfield-metadata-acquisition-1/silver-schema-0/current"


def size(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    if path.is_dir():
        return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())
    return 0


def main() -> None:
    manifest = json.loads((CURRENT / "manifest.json").read_text(encoding="utf-8"))
    started = time.perf_counter()
    pages = query(CURRENT / "tables", "SELECT COUNT(*) AS n FROM current_report_pages")
    visuals = query(CURRENT / "tables", "SELECT COUNT(*) AS n FROM current_report_visuals")
    tables = query(CURRENT / "tables", "SELECT COUNT(*) AS n FROM current_semantic_model_tables")
    elapsed = round(time.perf_counter() - started, 3)
    result = {
        "baseline": manifest["baseline_id"],
        "transform_version": manifest["transform_version"],
        "parser_version": "silver-parser-de06c-1",
        "observations_selected": manifest["observations_selected"],
        "payloads_read": manifest["payloads_read"],
        "full_transformation_seconds": manifest["elapsed_seconds"],
        "tables": {name: item["row_count"] for name, item in manifest["tables"].items()},
        "ordinary_parquet_bytes": size(CURRENT / "tables"),
        "restricted_parquet_bytes": size(CURRENT / "restricted"),
        "publication_bytes": size(ROOT / "sample-data/silver"),
        "duckdb_query_seconds": elapsed,
        "duckdb_counts": {"pages": pages, "visuals": visuals, "tables": tables},
        "limitations": "Local fictional baseline only. No enterprise-scale claim.",
    }
    output = ROOT / "docs/engineering/de06c-evidence/performance.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in result if key != "tables"}, indent=2))


if __name__ == "__main__":
    main()
