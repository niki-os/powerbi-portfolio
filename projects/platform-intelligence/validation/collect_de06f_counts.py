"""Collect DE-06F runtime counts for transformed baselines."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.silver_v2.storage import table_to_rows

ROOT = Path(__file__).resolve().parents[1]
BASELINES = {
    "metadata": ROOT / "runtime" / "de06f-metadata-silver" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current",
    "operational": ROOT / "runtime" / "de06f-operational-silver" / "kinfield-silver-operational-validation-1" / "silver-schema-0" / "current",
    "integration": ROOT / "runtime" / "de06f-integration-silver" / "kinfield-silver-integration-validation-1" / "silver-schema-0" / "current",
    "historical": ROOT / "runtime" / "de06f-historical-silver" / "kinfield-evidence-4" / "silver-schema-0" / "current",
}
FOCUS = [
    "activity_event",
    "activity_attribution",
    "refresh_event",
    "gateway_availability_interval",
    "capacity_utilization_observation",
    "user_license_assignment",
    "license_service_plan",
    "principal_service_plan_observation",
    "incident",
    "incident_observation",
    "observation_temporal_evidence",
    "legacy_silver_compat_map",
    "ownership_assignment",
    "license_expenditure",
    "capacity_expenditure",
    "unresolved_reference",
    "unresolved_principal",
    "model_expression",
    "expression_dependency",
    "completeness_record",
    "workspace_observation",
    "report_observation",
    "semantic_model_observation",
    "report_model_binding",
]


def load(current: Path) -> dict[str, int]:
    counts = {}
    for folder in (current / "tables", current / "restricted"):
        if not folder.is_dir():
            continue
        for path in folder.glob("*.parquet"):
            counts[path.stem] = pq.read_table(path).num_rows
    return counts


def main() -> None:
    result = {}
    for name, current in BASELINES.items():
        manifest = json.loads((current / "manifest.json").read_text(encoding="utf-8"))
        counts = load(current)
        result[name] = {
            "observations_selected": manifest.get("observations_selected"),
            "elapsed_seconds": manifest.get("elapsed_seconds"),
            "payloads_read": manifest.get("payloads_read"),
            "unique_payloads": manifest.get("unique_payloads"),
            "focus": {key: counts.get(key, 0) for key in FOCUS},
            "implemented_tables": len(counts),
        }
        if name == "historical":
            cap = table_to_rows(pq.read_table(current / "tables" / "capacity_utilization_observation.parquet"))
            result[name]["capacity_missing"] = sum(1 for row in cap if row.get("telemetry_observed") is False)
            result[name]["capacity_zero_utilization"] = sum(1 for row in cap if row.get("telemetry_observed") is True and row.get("utilization_pct") == 0)
            result[name]["capacity_zero_throttling"] = sum(1 for row in cap if row.get("telemetry_observed") is True and row.get("delayed_operations") == 0 and row.get("rejected_operations") == 0)
            licenses = table_to_rows(pq.read_table(current / "tables" / "user_license_assignment.parquet"))
            result[name]["license_sources"] = sorted({row.get("assignment_source") for row in licenses})
            result[name]["license_principals"] = len({row.get("principal_id") for row in licenses if row.get("principal_id")})
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
