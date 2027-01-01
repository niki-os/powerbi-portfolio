"""Incremental versus full Silver v2 equivalence for DE-07A.1."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq

from generate_silver_operational_validation_1 import persist_operational_suite
from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.runner import transform
from platform_intelligence.silver_v2.storage import table_to_rows

ROOT = Path(__file__).resolve().parents[1]
IGNORE = {"transformation_run_id", "lineage_id"}


def normalize(rows: list[dict]) -> list[dict]:
    cleaned = []
    for row in rows:
        cleaned.append({key: value for key, value in row.items() if key not in IGNORE})
    return sorted(cleaned, key=lambda row: json.dumps(row, sort_keys=True, default=str))


def load(path: Path) -> dict[str, list[dict]]:
    tables = {}
    for parquet in sorted((path / "tables").glob("*.parquet")):
        tables[parquet.stem] = normalize(table_to_rows(pq.read_table(parquet)))
    restricted = path / "restricted"
    if restricted.exists():
        for parquet in sorted(restricted.glob("*.parquet")):
            tables[parquet.stem] = normalize(table_to_rows(pq.read_table(parquet)))
    return tables


def main() -> int:
    bronze_incr = ROOT / "runtime" / "de07a1-incr-bronze"
    bronze_full = ROOT / "runtime" / "de07a1-incr-full-bronze"
    silver_incr = ROOT / "runtime" / "de07a1-incr-silver"
    silver_full = ROOT / "runtime" / "de07a1-incr-full-silver"
    persist_operational_suite(bronze_incr, through="2026-12-12T10:00:00Z")
    transform(TransformContext(ROOT, bronze_incr, silver_incr, "kinfield-silver-operational-validation-1", None, mode="full"))
    persist_operational_suite(bronze_incr)
    transform(TransformContext(ROOT, bronze_incr, silver_incr, "kinfield-silver-operational-validation-1", None, mode="incremental"))
    persist_operational_suite(bronze_full, through="2026-12-18T10:00:00Z")
    transform(TransformContext(ROOT, bronze_full, silver_full, "kinfield-silver-operational-validation-1", None, mode="full"))
    incr = load(silver_incr / "kinfield-silver-operational-validation-1" / "silver-schema-0" / "current")
    full = load(silver_full / "kinfield-silver-operational-validation-1" / "silver-schema-0" / "current")
    diffs = [name for name in sorted(set(incr) | set(full)) if incr.get(name) != full.get(name)]
    result = {"ok": not diffs, "differences": diffs, "tables": len(full)}
    out = ROOT / "docs" / "engineering" / "de07a1-evidence" / "incremental-equivalence.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
