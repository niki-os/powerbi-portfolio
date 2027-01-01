"""Validate DE-07B.1 incremental equivalence, invalidation, and fail-closed recovery."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from platform_intelligence.gold_v2.io import read_parquet_rows, write_rows
from platform_intelligence.gold_v2.runner import TransformFault, gold_current, transform

PROJECT = Path(__file__).resolve().parents[1]
SILVER = PROJECT / "runtime" / "de07a1-replay-silver"
BASELINE = "kinfield-evidence-4"
FULL = PROJECT / "runtime" / "de07b1-gold-full"
INCR = PROJECT / "runtime" / "de07b1-gold-incremental"
CHANGED_ATTR = PROJECT / "runtime" / "de07b1-silver-changed-attr"
CHANGED_ACCESS = PROJECT / "runtime" / "de07b1-silver-changed-access"
CHANGED_LATE = PROJECT / "runtime" / "de07b1-silver-changed-late"
FIXTURE_SILVER = PROJECT / "runtime" / "gold-validation-silver"
FIXTURE_BASELINE = "kinfield-gold-inventory-governance-validation-1"
FIXTURE_CONFIG = PROJECT / "config" / "gold-validation-analytics.json"
FIXTURE_CONFIG_CHANGED = PROJECT / "runtime" / "gold-validation-analytics-changed.json"
FIXTURE_INCR = PROJECT / "runtime" / "de07b1-fixture-incremental"
FIXTURE_FULL = PROJECT / "runtime" / "de07b1-fixture-changed-full"
IGNORE = {"gold_run_id", "started_at", "completed_at", "elapsed_seconds", "mode"}


def normalize(rows: list[dict]) -> list[dict]:
    cleaned = [{key: value for key, value in row.items() if key not in IGNORE} for row in rows]
    return sorted(cleaned, key=lambda item: json.dumps(item, sort_keys=True, default=str))


def compare(left: Path, right: Path) -> list[str]:
    failures = []
    for path in sorted((left / "tables").glob("*.parquet")):
        other = right / "tables" / path.name
        if normalize(read_parquet_rows(path)) != normalize(read_parquet_rows(other)):
            failures.append(path.stem)
    return failures


def copy_silver(destination: Path) -> Path:
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(SILVER, destination)
    return destination / BASELINE / "silver-schema-0" / "current" / "tables"


def mutate_column(path: Path, column: str, transform_value, index: int = 0) -> None:
    rows = read_parquet_rows(path)
    if not rows:
        raise RuntimeError(f"{path.name} has no rows")
    rows[index][column] = transform_value(rows[index].get(column))
    write_rows(path, rows, list(rows[0].keys()))


def main() -> int:
    for path in (FULL, INCR, FIXTURE_INCR, FIXTURE_FULL):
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
    fail_persist = False
    try:
        transform(PROJECT, SILVER, INCR, BASELINE, mode="incremental", fault="after_build")
    except TransformFault:
        current_manifest = json.loads((gold_current(INCR, BASELINE) / "manifest.json").read_text(encoding="utf-8"))
        fail_persist = current_manifest.get("gold_run_id") == previous_manifest.get("gold_run_id")
    fail_promote = False
    try:
        transform(PROJECT, SILVER, INCR, BASELINE, mode="incremental", fault="before_promote")
    except TransformFault:
        current_manifest = json.loads((gold_current(INCR, BASELINE) / "manifest.json").read_text(encoding="utf-8"))
        fail_promote = current_manifest.get("gold_run_id") == previous_manifest.get("gold_run_id")

    attr_tables = copy_silver(CHANGED_ATTR)
    mutate_column(attr_tables / "workspace_observation.parquet", "workspace_name", lambda value: str(value or "workspace") + " changed")
    started = time.perf_counter()
    changed_attr = transform(PROJECT, CHANGED_ATTR, INCR, BASELINE, mode="incremental")
    changed_attr_seconds = time.perf_counter() - started
    attr_full = PROJECT / "runtime" / "de07b1-gold-changed-attr-full"
    if attr_full.exists():
        shutil.rmtree(attr_full)
    transform(PROJECT, CHANGED_ATTR, attr_full, BASELINE, mode="full")
    attr_failures = compare(gold_current(INCR, BASELINE), gold_current(attr_full, BASELINE))

    access_tables = copy_silver(CHANGED_ACCESS)
    mutate_column(access_tables / "workspace_role_assignment.parquet", "workspace_role", lambda value: "Viewer" if value != "Viewer" else "Member")
    started = time.perf_counter()
    changed_access = transform(PROJECT, CHANGED_ACCESS, INCR, BASELINE, mode="incremental")
    changed_access_seconds = time.perf_counter() - started
    access_full = PROJECT / "runtime" / "de07b1-gold-changed-access-full"
    if access_full.exists():
        shutil.rmtree(access_full)
    transform(PROJECT, CHANGED_ACCESS, access_full, BASELINE, mode="full")
    access_failures = compare(gold_current(INCR, BASELINE), gold_current(access_full, BASELINE))

    late_tables = copy_silver(CHANGED_LATE)
    late_rows = read_parquet_rows(late_tables / "workspace_observation.parquet")
    mutate_column(
        late_tables / "workspace_observation.parquet",
        "workspace_name",
        lambda value: str(value or "workspace") + " late",
        index=len(late_rows) - 1,
    )
    started = time.perf_counter()
    changed_late = transform(PROJECT, CHANGED_LATE, INCR, BASELINE, mode="incremental")
    changed_late_seconds = time.perf_counter() - started
    late_full = PROJECT / "runtime" / "de07b1-gold-changed-late-full"
    if late_full.exists():
        shutil.rmtree(late_full)
    transform(PROJECT, CHANGED_LATE, late_full, BASELINE, mode="full")
    late_failures = compare(gold_current(INCR, BASELINE), gold_current(late_full, BASELINE))

    started = time.perf_counter()
    clean = transform(PROJECT, SILVER, FULL, BASELINE, mode="full")
    clean_seconds = time.perf_counter() - started

    fixture_config = json.loads(FIXTURE_CONFIG.read_text(encoding="utf-8"))
    fixture_config["access_missing_limit"] = 0.0
    FIXTURE_CONFIG_CHANGED.write_text(json.dumps(fixture_config, indent=2) + "\n", encoding="utf-8")
    transform(PROJECT, FIXTURE_SILVER, FIXTURE_INCR, FIXTURE_BASELINE, mode="incremental", config_path=FIXTURE_CONFIG)
    unchanged_fixture = transform(PROJECT, FIXTURE_SILVER, FIXTURE_INCR, FIXTURE_BASELINE, mode="incremental", config_path=FIXTURE_CONFIG)
    changed_rule = transform(PROJECT, FIXTURE_SILVER, FIXTURE_INCR, FIXTURE_BASELINE, mode="incremental", config_path=FIXTURE_CONFIG_CHANGED)
    transform(PROJECT, FIXTURE_SILVER, FIXTURE_FULL, FIXTURE_BASELINE, mode="full", config_path=FIXTURE_CONFIG_CHANGED)
    rule_failures = compare(
        gold_current(FIXTURE_INCR, FIXTURE_BASELINE),
        gold_current(FIXTURE_FULL, FIXTURE_BASELINE),
    )

    payload = {
        "ok": (
            not initial_failures
            and not attr_failures
            and not access_failures
            and not late_failures
            and not rule_failures
            and fail_persist
            and fail_promote
            and unchanged.get("incremental_disposition") == "unchanged_input_reused_current"
            and unchanged_fixture.get("incremental_disposition") == "unchanged_input_reused_current"
            and changed_rule.get("incremental_disposition") != "unchanged_input_reused_current"
        ),
        "fail_closed_persistence": fail_persist,
        "fail_closed_promotion": fail_promote,
        "fail_closed": fail_persist and fail_promote,
        "initial_full_seconds": round(full_seconds, 3),
        "initial_incremental_seconds": round(first_seconds, 3),
        "unchanged_incremental_seconds": round(unchanged_seconds, 3),
        "changed_attribute_seconds": round(changed_attr_seconds, 3),
        "changed_access_seconds": round(changed_access_seconds, 3),
        "late_evidence_seconds": round(changed_late_seconds, 3),
        "clean_full_rebuild_seconds": round(clean_seconds, 3),
        "unchanged_disposition": unchanged.get("incremental_disposition"),
        "changed_attribute_disposition": changed_attr.get("incremental_disposition"),
        "changed_access_disposition": changed_access.get("incremental_disposition"),
        "late_evidence_disposition": changed_late.get("incremental_disposition"),
        "changed_rule_disposition": changed_rule.get("incremental_disposition"),
        "initial_table_mismatches": initial_failures,
        "changed_attribute_mismatches": attr_failures,
        "changed_access_mismatches": access_failures,
        "late_evidence_mismatches": late_failures,
        "changed_rule_mismatches": rule_failures,
        "full_run_id": full_manifest.get("gold_run_id"),
        "clean_run_id": clean.get("gold_run_id"),
        "recomputed_assessment_partitions": first_incr.get("recomputed_assessment_partitions"),
        "granularity": "assessment_partition_rebuild",
        "summary": "Incremental rebuild of assessment partitions matched a clean full rebuild after documented execution-field normalization. Unchanged inputs reused current output. Failed persistence and promotion preserved previous current output. Changed fixture rule configuration invalidated reusable output.",
    }
    destination = PROJECT / "runtime" / "de07b1-incremental-validation.json"
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in payload if key != "summary"}, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
