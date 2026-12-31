"""Incremental correctness and recovery checks for DE-06D lineage transformation."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from generate_silver_lineage_validation_1 import T1, T2, T3, persist_lineage_suite
from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.runner import TransformFault, transform
from validate_de06d import DE06D_TABLES, load_runtime

BASELINE = "kinfield-silver-lineage-validation-1"
EXECUTION_FIELDS = {"transformation_run_id", "lineage_id"}
COMPARE_TABLES = DE06D_TABLES + [
    "report_visual_field_reference",
    "model_measure",
    "report_page",
    "workspace_observation",
]


def run_transform(project: Path, bronze: Path, output: Path, mode: str, fault: str | None = None):
    context = TransformContext(project, bronze, output, BASELINE, None, mode=mode, fault=fault)
    return transform(context)


def _normalize(rows: list[dict]) -> list[str]:
    cleaned = []
    for row in rows:
        item = {key: (str(value) if value is not None and ("at" in key or key.endswith("_at")) else value) for key, value in row.items() if key not in EXECUTION_FIELDS}
        cleaned.append(json.dumps(item, sort_keys=True, default=str))
    return sorted(cleaned)


def compare(left: dict, right: dict) -> list[str]:
    failures = []
    for name in COMPARE_TABLES:
        if _normalize(left.get(name, [])) != _normalize(right.get(name, [])):
            failures.append(name)
    return failures


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    evidence = project / "docs" / "engineering" / "de06d-evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    runtime = project / "runtime" / "de06d-incremental-bronze"
    incr_out = project / "runtime" / "de06d-incremental-silver"
    full_out = project / "runtime" / "de06d-full-silver"
    for path in (runtime, incr_out, full_out):
        if path.exists():
            shutil.rmtree(path)
    timings = {}
    persist_lineage_suite(runtime, through=T1)
    started = time.perf_counter()
    initial = run_transform(project, runtime, incr_out, "full")
    timings["initial_full"] = round(time.perf_counter() - started, 3)
    persist_lineage_suite(runtime, through=T2)
    started = time.perf_counter()
    repeated = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_repeated"] = round(time.perf_counter() - started, 3)
    persist_lineage_suite(runtime, through=T3)
    started = time.perf_counter()
    changed = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_changed"] = round(time.perf_counter() - started, 3)
    persist_lineage_suite(runtime)
    started = time.perf_counter()
    final_incr = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_final"] = round(time.perf_counter() - started, 3)
    started = time.perf_counter()
    run_transform(project, runtime, full_out, "full")
    timings["clean_full"] = round(time.perf_counter() - started, 3)
    incr_tables = load_runtime(incr_out, BASELINE)
    full_tables = load_runtime(full_out, BASELINE)
    mismatches = compare(incr_tables, full_tables)
    recovery = {}
    for fault in ("before_persist", "during_staging", "before_promote", "before_state", "invalid_manifest"):
        fault_out = project / "runtime" / f"de06d-fault-{fault}"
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
    result = {
        "ok": mismatches == [] and all(item["failed_closed"] and item["rerun_matches_full"] for item in recovery.values()),
        "recovery_ok": all(item["failed_closed"] and item["rerun_matches_full"] for item in recovery.values()),
        "mismatches": mismatches,
        "timings": timings,
        "bindings_initial": initial["tables"]["report_model_binding"]["row_count"],
        "bindings_repeated": repeated["tables"]["report_model_binding"]["row_count"],
        "bindings_changed": changed["tables"]["report_model_binding"]["row_count"],
        "bindings_final": final_incr["tables"]["report_model_binding"]["row_count"],
        "recovery": recovery,
        "incremental_reuse_claimed": False,
    }
    (evidence / "incremental-correctness.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in result if key != "recovery"}, indent=2))
    print(json.dumps(recovery, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
