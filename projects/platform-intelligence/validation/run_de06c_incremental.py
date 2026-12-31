"""Incremental correctness and recovery checks for DE-06C structural transformation."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import pyarrow.parquet as pq

from generate_silver_structural_validation_1 import T1, T2, T3, persist_structural_suite
from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.runner import TransformFault, transform
from platform_intelligence.silver_v2.storage import table_to_rows
from validate_de06c import DE06C_TABLES, load_runtime

BASELINE = "kinfield-silver-structural-validation-1"


def run_transform(project: Path, bronze: Path, output: Path, mode: str, fault: str | None = None):
    context = TransformContext(project, bronze, output, BASELINE, None, mode=mode, fault=fault)
    return transform(context)


EXECUTION_FIELDS = {"transformation_run_id", "lineage_id"}


def _normalize(rows: list[dict]) -> list[str]:
    cleaned = []
    for row in rows:
        item = {key: (str(value) if value is not None and ("at" in key or key.endswith("_at")) else value) for key, value in row.items() if key not in EXECUTION_FIELDS}
        cleaned.append(json.dumps(item, sort_keys=True, default=str))
    return sorted(cleaned)


def compare(left: dict, right: dict) -> list[str]:
    failures = []
    for name in DE06C_TABLES:
        if _normalize(left.get(name, [])) != _normalize(right.get(name, [])):
            failures.append(name)
    return failures


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    evidence = project / "docs" / "engineering" / "de06c-evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    runtime = project / "runtime" / "de06c-incremental-bronze"
    incr_out = project / "runtime" / "de06c-incremental-silver"
    full_out = project / "runtime" / "de06c-full-silver"
    if runtime.exists():
        shutil.rmtree(runtime)
    if incr_out.exists():
        shutil.rmtree(incr_out)
    if full_out.exists():
        shutil.rmtree(full_out)
    timings = {}
    persist_structural_suite(runtime, through=T1)
    started = time.perf_counter()
    initial = run_transform(project, runtime, incr_out, "full")
    timings["initial_full"] = round(time.perf_counter() - started, 3)
    persist_structural_suite(runtime, through=T2)
    started = time.perf_counter()
    repeated = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_repeated"] = round(time.perf_counter() - started, 3)
    persist_structural_suite(runtime, through=T3)
    started = time.perf_counter()
    changed = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_changed"] = round(time.perf_counter() - started, 3)
    persist_structural_suite(runtime)
    started = time.perf_counter()
    final_incr = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_final"] = round(time.perf_counter() - started, 3)
    started = time.perf_counter()
    final_full = run_transform(project, runtime, full_out, "full")
    timings["clean_full"] = round(time.perf_counter() - started, 3)
    incr_tables = load_runtime(incr_out, BASELINE)
    full_tables = load_runtime(full_out, BASELINE)
    mismatches = compare(incr_tables, full_tables)
    recovery = {}
    for fault in ("before_persist", "during_staging", "before_promote", "before_state", "invalid_manifest"):
        fault_out = project / "runtime" / f"de06c-fault-{fault}"
        if fault_out.exists():
            shutil.rmtree(fault_out)
        failed = False
        try:
            run_transform(project, runtime, fault_out, "full", fault=fault)
        except (TransformFault, RuntimeError):
            failed = True
        recovered = run_transform(project, runtime, fault_out, "full")
        recovered_tables = load_runtime(fault_out, BASELINE)
        recovery[fault] = {"failed_closed": failed, "rerun_matches_full": compare(recovered_tables, full_tables) == [], "run_status": recovered.get("run_status")}
    page_obs_initial = initial["tables"]["report_page_observation"]["row_count"]
    page_obs_repeated = repeated["tables"]["report_page_observation"]["row_count"]
    result = {
        "ok": mismatches == [] and all(item["failed_closed"] and item["rerun_matches_full"] for item in recovery.values()) and page_obs_repeated > page_obs_initial,
        "mismatches": mismatches,
        "timings": timings,
        "page_observations_initial": page_obs_initial,
        "page_observations_repeated": page_obs_repeated,
        "recovery": recovery,
        "incremental_reuse_claimed": False,
        "note": "Incremental correctness is required. Efficient parsed-definition reuse is not claimed.",
    }
    (evidence / "incremental-correctness.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in result if key != "recovery"}, indent=2))
    print(json.dumps(recovery, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
