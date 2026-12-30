"""Incremental correctness, recovery, cutoff, and publication checks for DE-06B.1."""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.runner import TransformFault, transform
from platform_intelligence.silver_v2.storage import table_to_rows
import pyarrow.parquet as pq

from generate_silver_validation_1 import CAP_1, CAP_2, T1, T2, T4, T5, FixtureWriter, graph, persist_suite
from validate_de06b1 import TABLES, compare_tables

PYTHON_TABLES = TABLES


def table_dir(output_root: Path) -> Path:
    return output_root / "kinfield-silver-validation-1" / "silver-schema-0" / "current" / "tables"


def run_transform(project: Path, bronze: Path, output: Path, mode: str, cutoff: str | None = None, fault: str | None = None):
    context = TransformContext(project, bronze, output, "kinfield-silver-validation-1", cutoff, mode=mode, fault=fault)
    return transform(context)


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    evidence = project / "docs" / "engineering" / "de06b1-evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    runtime = project / "runtime" / "de06b1-incremental-bronze"
    incr_out = project / "runtime" / "de06b1-incremental-silver"
    full_out = project / "runtime" / "de06b1-full-silver"
    if incr_out.exists():
        shutil.rmtree(incr_out)
    if full_out.exists():
        shutil.rmtree(full_out)

    timings = {}
    persist_suite(runtime, through=T1)
    started = time.perf_counter()
    initial = run_transform(project, runtime, incr_out, "full")
    timings["initial_full"] = round(time.perf_counter() - started, 3)
    initial_capacity_obs = len(table_to_rows(pq.read_table(table_dir(incr_out) / "capacity_observation.parquet")))

    writer = FixtureWriter(runtime)
    writer.sequence = len(list((runtime / "bronze-v2").rglob("*"))) + 100
    writer.payload("powerbi.capacities", graph([
        {"id": CAP_1, "displayName": "Kinfield Validation F64", "sku": "F64", "state": "Active", "region": "East US"},
        {"id": CAP_2, "displayName": "Kinfield Validation F32", "sku": "F32", "state": "Active", "region": "West US"},
    ]), "2026-12-11T09:00:00Z")
    started = time.perf_counter()
    repeated = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_repeated_unchanged"] = round(time.perf_counter() - started, 3)
    repeated_capacity_obs = len(table_to_rows(pq.read_table(table_dir(incr_out) / "capacity_observation.parquet")))

    persist_suite(runtime, through=T2)
    started = time.perf_counter()
    changed = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_changed"] = round(time.perf_counter() - started, 3)

    persist_suite(runtime, through=T4)
    started = time.perf_counter()
    late = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_late"] = round(time.perf_counter() - started, 3)

    persist_suite(runtime, through=T5)
    started = time.perf_counter()
    incomplete = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_unauthorized"] = round(time.perf_counter() - started, 3)

    persist_suite(runtime)
    started = time.perf_counter()
    final_incr = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_final"] = round(time.perf_counter() - started, 3)

    started = time.perf_counter()
    reuse = run_transform(project, runtime, incr_out, "incremental")
    timings["incremental_reuse"] = round(time.perf_counter() - started, 3)

    started = time.perf_counter()
    clean = run_transform(project, runtime, full_out, "full")
    timings["clean_full_rebuild"] = round(time.perf_counter() - started, 3)

    differences = compare_tables(table_dir(incr_out), table_dir(full_out))
    t2_out = project / "runtime" / "de06b1-cutoff-t2"
    t4_out = project / "runtime" / "de06b1-cutoff-t4"
    t2 = run_transform(project, runtime, t2_out, "full", cutoff="2026-12-12T10:00:00Z")
    t4 = run_transform(project, runtime, t4_out, "full", cutoff="2026-12-16T10:00:00Z")
    t2_again = run_transform(project, runtime, project / "runtime" / "de06b1-cutoff-t2-rerun", "full", cutoff="2026-12-12T10:00:00Z")
    t2_names = {row["workspace_name"] for row in table_to_rows(pq.read_table(table_dir(t2_out) / "workspace_observation.parquet"))}
    t4_names = {row["workspace_name"] for row in table_to_rows(pq.read_table(table_dir(t4_out) / "workspace_observation.parquet"))}
    t2_rerun_names = {row["workspace_name"] for row in table_to_rows(pq.read_table(table_dir(project / "runtime" / "de06b1-cutoff-t2-rerun") / "workspace_observation.parquet"))}

    recovery = {}
    recovery_root = project / "runtime" / "de06b1-recovery"
    if recovery_root.exists():
        shutil.rmtree(recovery_root)
    baseline_ok = run_transform(project, runtime, recovery_root, "full")
    previous_manifest = json.loads((recovery_root / "kinfield-silver-validation-1" / "silver-schema-0" / "current" / "manifest.json").read_text(encoding="utf-8"))
    for fault in ["before_persist", "during_staging", "before_promote", "before_state", "invalid_manifest"]:
        failed = False
        try:
            run_transform(project, runtime, recovery_root, "full", fault=fault)
        except (TransformFault, RuntimeError):
            failed = True
        current_manifest_path = recovery_root / "kinfield-silver-validation-1" / "silver-schema-0" / "current" / "manifest.json"
        previous_path = recovery_root / "kinfield-silver-validation-1" / "silver-schema-0" / "previous" / "manifest.json"
        state_path = recovery_root / "kinfield-silver-validation-1" / "silver-schema-0" / "state.json"
        recovery[fault] = {
            "failed": failed,
            "current_manifest_present": current_manifest_path.is_file(),
            "previous_manifest_present": previous_path.is_file(),
            "state_present": state_path.is_file(),
            "current_run_status": None if not current_manifest_path.is_file() else json.loads(current_manifest_path.read_text(encoding="utf-8")).get("run_status"),
        }
        run_transform(project, runtime, recovery_root, "full")

    corrupt_root = project / "runtime" / "de06b1-corrupt"
    if corrupt_root.exists():
        shutil.rmtree(corrupt_root)
    shutil.copytree(runtime, corrupt_root)
    payload = next((corrupt_root / "bronze-v2").rglob("*"))
    target = next(path for path in (corrupt_root / "bronze-v2" / "restricted").rglob("*") if path.is_file())
    target.write_bytes(b"corrupt")
    corrupt_failed = False
    try:
        run_transform(project, corrupt_root, project / "runtime" / "de06b1-corrupt-silver", "full")
    except Exception:
        corrupt_failed = True
    recovery["corrupted_input"] = {"failed_closed": corrupt_failed}

    recovered = run_transform(project, runtime, recovery_root, "full")
    recovered_diff = compare_tables(table_dir(recovery_root), table_dir(full_out))

    result = {
        "ok": not differences and not recovered_diff and "Alpha Workspace Late Observed" not in t2_names and "Alpha Workspace Late Observed" in t4_names and t2_names == t2_rerun_names and repeated_capacity_obs > initial_capacity_obs and all(item.get("failed") or item.get("failed_closed") for item in recovery.values()),
        "repeated_unchanged": {
            "initial_capacity_observations": initial_capacity_obs,
            "after_repeated_capacity_observations": repeated_capacity_obs,
            "history_preserved": repeated_capacity_obs > initial_capacity_obs,
        },
        "timings": timings,
        "incremental_vs_full_differences": differences,
        "recovered_vs_full_differences": recovered_diff,
        "excluded_execution_fields": ["transformation_run_id", "lineage_id", "transformation_run"],
        "cutoff": {
            "t2_contains_late": "Alpha Workspace Late Observed" in t2_names,
            "t4_contains_late": "Alpha Workspace Late Observed" in t4_names,
            "t2_reproducible": t2_names == t2_rerun_names,
            "t2_observations": t2["observations_selected"],
            "t4_observations": t4["observations_selected"],
        },
        "recovery": recovery,
        "manifests": {
            "initial": {key: initial[key] for key in initial if key != "tables"},
            "repeated_unchanged": {key: repeated[key] for key in repeated if key != "tables"},
            "changed": {key: changed[key] for key in changed if key != "tables"},
            "late": {key: late[key] for key in late if key != "tables"},
            "unauthorized": {key: incomplete[key] for key in incomplete if key != "tables"},
            "final_incremental": {key: final_incr[key] for key in final_incr if key != "tables"},
            "reuse": {"incremental_reuse": reuse.get("incremental_reuse"), "elapsed_seconds": reuse.get("elapsed_seconds")},
            "clean_full": {key: clean[key] for key in clean if key != "tables"},
            "recovered": {key: recovered[key] for key in recovered if key != "tables"},
        },
        "compared_tables": [name for name in PYTHON_TABLES if name != "transformation_run"],
    }
    (evidence / "incremental-correctness.json").write_text(json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in result if key != "manifests"}, indent=2, default=str))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
