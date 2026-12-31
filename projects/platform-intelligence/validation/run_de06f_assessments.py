"""Reconstruct the eight historical assessment contexts through Silver v2."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.runner import transform
from platform_intelligence.silver_v2.storage import table_to_rows

ROOT = Path(__file__).resolve().parents[1]
BRONZE = Path(r"C:\Users\Niki2\AppData\Local\Temp\de06e-baseline-runtime")
OUTPUT = ROOT / "runtime" / "de06f-assessment-silver"
FOCUS = [
    "workspace_observation",
    "report_observation",
    "semantic_model_observation",
    "activity_event",
    "activity_attribution",
    "refresh_event",
    "ownership_assignment",
    "workspace_role_assignment",
    "gateway_availability_interval",
    "capacity_utilization_observation",
    "user_license_assignment",
    "license_expenditure",
    "incident_observation",
    "governance_exception",
    "content_lifecycle_observation",
    "completeness_record",
    "observation_temporal_evidence",
]


def assessments() -> list[dict]:
    with (ROOT / "sample-data" / "DimAssessment.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def counts(current: Path) -> dict:
    result = {}
    for name in FOCUS:
        path = current / "tables" / f"{name}.parquet"
        result[name] = pq.read_table(path).num_rows if path.is_file() else 0
    events = table_to_rows(pq.read_table(current / "tables" / "activity_event.parquet"))
    result["august_15_activity"] = sum(1 for row in events if str(row.get("event_at") or "").startswith("2026-08-15"))
    missing = table_to_rows(pq.read_table(current / "tables" / "completeness_record.parquet"))
    result["missing_or_incomplete"] = sum(1 for row in missing if row.get("completeness_status") not in {"complete", "complete_empty"})
    return result


def main() -> int:
    results = []
    for row in assessments():
        cutoff = row["Evidence Cutoff"]
        context = TransformContext(ROOT, BRONZE, OUTPUT, "kinfield-evidence-4", cutoff)
        manifest = transform(context)
        current = OUTPUT / "kinfield-evidence-4" / "silver-schema-0" / "current"
        snapshot = {
            "assessment_key": row["Assessment Key"],
            "assessment_date": row["Assessment Date"],
            "assessment_version": row["Assessment Version"],
            "cutoff": cutoff,
            "observations_selected": manifest["observations_selected"],
            "elapsed_seconds": manifest["elapsed_seconds"],
            "counts": counts(current),
        }
        dest = OUTPUT / row["Assessment Key"].replace("|", "_")
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "assessment-summary.json").write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
        results.append(snapshot)
        print(json.dumps({"assessment": snapshot["assessment_key"], "observations": snapshot["observations_selected"], "august_15": snapshot["counts"]["august_15_activity"]}), flush=True)
    out = ROOT / "docs" / "engineering" / "de06f-evidence" / "assessment-reconstruction.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
