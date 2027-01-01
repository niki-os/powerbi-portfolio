"""Validate Gold sample publication correspondence."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
GOLD = PROJECT / "sample-data" / "gold"
FIXTURE = PROJECT / "sample-data" / "gold-validation"
RUNTIME = PROJECT / "runtime" / "de07b1-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current" / "manifest.json"
OUT = PROJECT / "runtime" / "de07b1-publication-validation.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(destination: Path, expected_baseline: str, expected_run: str | None) -> dict:
    manifest = json.loads((destination / "sample-manifest.json").read_text(encoding="utf-8"))
    failures = []
    if manifest.get("baseline_id") != expected_baseline:
        failures.append(f"baseline {manifest.get('baseline_id')}")
    if expected_run and manifest.get("gold_run_id") != expected_run:
        failures.append(f"run {manifest.get('gold_run_id')}")
    if len(manifest.get("tables") or {}) != 30:
        failures.append(f"table count {len(manifest.get('tables') or {})}")
    for name, item in (manifest.get("tables") or {}).items():
        csv_path = destination / item["csv"]
        if not csv_path.is_file():
            failures.append(f"missing {item['csv']}")
            continue
        if sha256(csv_path) != item.get("sha256"):
            failures.append(f"hash mismatch {name}")
    kpi_path = destination / "assessment" / "fact_assessment_kpi.csv"
    with kpi_path.open(encoding="utf-8", newline="") as handle:
        kpi_rows = list(csv.DictReader(handle))
    return {
        "ok": not failures,
        "failures": failures,
        "kpi_rows": len(kpi_rows),
        "gold_run_id": manifest.get("gold_run_id"),
        "baseline_id": manifest.get("baseline_id"),
        "candidate_status": manifest.get("candidate_status"),
    }


def main() -> int:
    runtime = json.loads(RUNTIME.read_text(encoding="utf-8"))
    historical = check(GOLD, "kinfield-evidence-4", runtime.get("gold_run_id"))
    fixture = check(FIXTURE, "kinfield-gold-inventory-governance-validation-1", None)
    payload = {
        "ok": historical["ok"] and fixture["ok"] and historical["kpi_rows"] == 56,
        "historical": historical,
        "fixture": fixture,
        "summary": "Published historical and fixture Gold samples match their manifests and remain labeled parallel migration candidates.",
    }
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
