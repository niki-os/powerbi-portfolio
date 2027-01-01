"""Validate Gold v2 incremental equivalence and fail-closed promotion."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from platform_intelligence.gold_v2.io import read_parquet_rows
from platform_intelligence.gold_v2.runner import TransformFault, gold_current, transform

PROJECT = Path(__file__).resolve().parents[1]
SILVER = PROJECT / "runtime" / "de07a1-replay-silver"
BASELINE = "kinfield-evidence-4"
FULL = PROJECT / "runtime" / "de07b-gold-full"
INCR = PROJECT / "runtime" / "de07b-gold-incremental"
CHANGED_SILVER = PROJECT / "runtime" / "de07b-silver-changed"
IGNORE = {"gold_run_id", "started_at", "completed_at", "elapsed_seconds", "mode"}


def normalize(rows: list[dict]) -> list[dict]:
    cleaned = []
    for row in rows:
        cleaned.append({key: value for key, value in row.items() if key not in IGNORE})
    return sorted(cleaned, key=lambda item: json.dumps(item, sort_keys=True, default=str))


def compare(left: Path, right: Path) -> list[str]:
    failures = []
    left_tables = left / "tables"
    right_tables = right / "tables"
    for path in sorted(left_tables.glob("*.parquet")):
        other = right_tables / path.name
        if normalize(read_parquet_rows(path)) != normalize(read_parquet_rows(other)):
            failures.append(path.stem)
    return failures


def copy_silver() -> None:
    if CHANGED_SILVER.exists():
        shutil.rmtree(CHANGED_SILVER)
    shutil.copytree(SILVER, CHANGED_SILVER)
    target = CHANGED_SILVER / BASELINE / "silver-schema-0" / "current" / "tables" / "workspace_observation.parquet"
    table = pq.read_table(target)
    names = table.column("workspace_name").to_pylist()
    if names:
        names[0] = str(names[0] or "workspace") + " changed"
        index = table.schema.get_field_index("workspace_name")
        table = table.set_column(index, "workspace_name", pa.array(names))
    pq.write_table(table, target)


def main() -> int:
    for path in (FULL, INCR):
        if path.exists():
            shutil.rmtree(path)
    started = time.perf_counter()
    full_manifest = transform(PROJECT, SILVER, FULL, BASELINE, mode="full")
    full_seconds = time.perf_counter() - started
    started = time.perf_counter()
    first_incr = transform(PROJECT, SILVER, INCR, BASELINE, mode="incremental")
    first_seconds = time.perf_counter() - started
    started = time.perf_counter()
    unchanged = transform(PROJECT, SILVER, INCR, BASELINE, mode="incremental")
    unchanged_seconds = time.perf_counter() - started
    initial_failures = compare(gold_current(FULL, BASELINE), gold_current(INCR, BASELINE))
    previous_manifest = json.loads((gold_current(INCR, BASELINE) / "manifest.json").read_text(encoding="utf-8"))
    fail_closed = False
    try:
        transform(PROJECT, SILVER, INCR, BASELINE, mode="incremental", fault="before_promote")
    except TransformFault:
        current_manifest = json.loads((gold_current(INCR, BASELINE) / "manifest.json").read_text(encoding="utf-8"))
        fail_closed = current_manifest.get("gold_run_id") == previous_manifest.get("gold_run_id")
    copy_silver()
    started = time.perf_counter()
    changed_incr = transform(PROJECT, CHANGED_SILVER, INCR, BASELINE, mode="incremental")
    changed_seconds = time.perf_counter() - started
    changed_full_root = PROJECT / "runtime" / "de07b-gold-changed-full"
    if changed_full_root.exists():
        shutil.rmtree(changed_full_root)
    transform(PROJECT, CHANGED_SILVER, changed_full_root, BASELINE, mode="full")
    changed_failures = compare(gold_current(INCR, BASELINE), gold_current(changed_full_root, BASELINE))
    payload = {
        "ok": not initial_failures and not changed_failures and fail_closed and unchanged.get("incremental_disposition") == "unchanged_input_reused_current",
        "fail_closed": fail_closed,
        "initial_full_seconds": round(full_seconds, 3),
        "initial_incremental_seconds": round(first_seconds, 3),
        "unchanged_incremental_seconds": round(unchanged_seconds, 3),
        "changed_incremental_seconds": round(changed_seconds, 3),
        "unchanged_disposition": unchanged.get("incremental_disposition"),
        "changed_disposition": changed_incr.get("incremental_disposition"),
        "initial_table_mismatches": initial_failures,
        "changed_table_mismatches": changed_failures,
        "full_run_id": full_manifest.get("gold_run_id"),
        "summary": "Incremental rebuild of assessment partitions matched a clean full rebuild after documented execution-field normalization.",
        "granularity": "assessment_partition_rebuild",
    }
    destination = PROJECT / "runtime" / "de07b-incremental-validation.json"
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
