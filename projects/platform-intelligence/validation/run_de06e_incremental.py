"""Incremental correctness and recovery checks for DE-06E."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from generate_silver_operational_validation_1 import T2, T3, T_RECOVERY, persist_operational_suite
from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.runner import TransformFault, transform
from validate_de06e import DE06E_TABLES, load_runtime

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "kinfield-silver-operational-validation-1"
EXECUTION_FIELDS = {"transformation_run_id", "lineage_id"}


def run_transform(bronze: Path, output: Path, mode: str, fault: str | None = None, cutoff: str | None = None):
    context = TransformContext(ROOT, bronze, output, BASELINE, cutoff, mode=mode, fault=fault)
    return transform(context)


def normalize(rows: list[dict]) -> list[str]:
    cleaned = []
    for row in rows:
        item = {key: (str(value) if value is not None else None) for key, value in row.items() if key not in EXECUTION_FIELDS}
        cleaned.append(json.dumps(item, sort_keys=True, default=str))
    return sorted(cleaned)


def main() -> int:
    bronze_full = ROOT / "runtime" / "de06e-incr-full-bronze"
    bronze_incr = ROOT / "runtime" / "de06e-incr-bronze"
    silver_full = ROOT / "runtime" / "de06e-incr-full-silver"
    silver_incr = ROOT / "runtime" / "de06e-incr-silver"
    persist_operational_suite(bronze_full, T_RECOVERY)
    persist_operational_suite(bronze_incr, T2)
    run_transform(bronze_incr, silver_incr, "full")
    persist_operational_suite(bronze_incr, T3)
    run_transform(bronze_incr, silver_incr, "incremental")
    persist_operational_suite(bronze_incr, T_RECOVERY)
    run_transform(bronze_incr, silver_incr, "incremental")
    run_transform(bronze_full, silver_full, "full")
    left = load_runtime(silver_full, BASELINE)
    right = load_runtime(silver_incr, BASELINE)
    mismatches = [name for name in DE06E_TABLES if normalize(left.get(name) or []) != normalize(right.get(name) or [])]
    fault_dir = ROOT / "runtime" / "de06e-fault-silver"
    if fault_dir.exists():
        shutil.rmtree(fault_dir)
    recovered = False
    try:
        run_transform(bronze_full, fault_dir, "full", fault="before_promote")
    except TransformFault:
        recovered = True
    run_transform(bronze_full, fault_dir, "full")
    recovered_tables = load_runtime(fault_dir, BASELINE)
    recovery_ok = all(normalize(left.get(name) or []) == normalize(recovered_tables.get(name) or []) for name in DE06E_TABLES)
    result = {"incremental_equivalent": not mismatches, "mismatches": mismatches, "fault_injected": recovered, "recovery_ok": recovery_ok}
    output = ROOT / "docs" / "engineering" / "de06e-evidence" / "incremental-correctness.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["incremental_equivalent"] and result["recovery_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
