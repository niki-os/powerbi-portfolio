"""Execute required DE-06E DuckDB exploration queries against actual transformed evidence."""

from __future__ import annotations

import json
import time
from pathlib import Path

from platform_intelligence.silver_v2.exploration import query

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"
OPS = ROOT / "runtime" / "de06e-operational-silver" / "kinfield-silver-operational-validation-1" / "silver-schema-0" / "current" / "tables"

QUERIES = {
    "01_activity_by_operation": "SELECT operation_name, COUNT(*) AS event_count FROM activity_event GROUP BY operation_name ORDER BY operation_name",
    "02_activity_by_taxonomy": "SELECT activity_category, COUNT(*) AS event_count FROM activity_classification GROUP BY activity_category ORDER BY activity_category",
    "03_consumption_for_report": "SELECT source_event_id, operation_name, event_at FROM consumption_events WHERE report_id = 'b1111111-1111-4111-8111-111111111111' ORDER BY event_at",
    "04_consumption_for_model": "SELECT e.source_event_id, a.attribution_kind, a.target_artifact_id FROM consumption_events e JOIN activity_attribution a ON a.activity_event_id = e.activity_event_id WHERE a.target_artifact_id = 'c1111111-1111-4111-8111-111111111111' ORDER BY e.source_event_id",
    "05_direct_vs_indirect": "SELECT attribution_kind, COUNT(*) AS attribution_count FROM activity_attribution GROUP BY attribution_kind ORDER BY attribution_kind",
    "06_cross_workspace": "SELECT e.source_event_id, e.workspace_id, a.target_artifact_id FROM activity_event e JOIN activity_attribution a ON a.activity_event_id = e.activity_event_id WHERE e.source_event_id = 'evt-cross'",
    "07_unclassified": "SELECT e.source_event_id, e.operation_name FROM activity_event e JOIN activity_classification c ON c.activity_event_id = e.activity_event_id WHERE c.classification_status = 'unclassified'",
    "08_coverage_by_day": "SELECT activity_date, coverage_status FROM activity_coverage_period ORDER BY activity_date",
    "09_recovered_activity": "SELECT activity_date, coverage_status, available_at FROM activity_coverage_period WHERE coverage_status = 'recovered'",
    "10_refresh_for_model": "SELECT request_id, refresh_status, started_at, ended_at FROM refresh_event WHERE model_id = 'c1111111-1111-4111-8111-111111111111' ORDER BY started_at",
    "11_completed_failed_refresh": "SELECT refresh_status, COUNT(*) AS refresh_count FROM refresh_event GROUP BY refresh_status ORDER BY refresh_status",
    "12_refresh_durations": "SELECT request_id, duration_seconds, normalized_status FROM refresh_operations ORDER BY request_id",
    "13_incomplete_refresh_history": "SELECT scope_key, completeness_status FROM refresh_history_completeness WHERE completeness_status <> 'complete' ORDER BY scope_key",
    "14_refreshables_vs_history": "SELECT r.model_id, r.refresh_kind, COUNT(e.refresh_event_id) AS detailed_refresh_count FROM refreshable_observation r LEFT JOIN refresh_event e ON e.model_id = r.model_id GROUP BY r.model_id, r.refresh_kind",
    "15_models_for_gateway": "SELECT scope_key, completeness_status FROM gateway_dependencies",
    "16_gateway_intervals": "SELECT gateway_id, interval_start_at, availability_state FROM gateway_availability ORDER BY gateway_id, interval_start_at",
    "17_capacity_utilization": "SELECT capacity_id, interval_start_at, eligible_operations, completeness_status FROM capacity_utilization ORDER BY interval_start_at",
    "18_capacity_throttling": "SELECT capacity_id, interval_start_at, delayed_operations, rejected_operations FROM capacity_throttling ORDER BY interval_start_at",
    "19_missing_capacity_telemetry": "SELECT capacity_id, interval_start_at, completeness_status FROM capacity_utilization WHERE completeness_status = 'missing'",
    "20_historical_placement": "SELECT * FROM historical_capacity_placement ORDER BY evidence_availability_at",
    "21_licenses_by_sku": "SELECT sku_part_number, COUNT(*) AS assignment_origin_records FROM user_license_assignment GROUP BY sku_part_number",
    "22_direct_vs_group": "SELECT assignment_source, COUNT(*) AS origin_records FROM user_license_assignment GROUP BY assignment_source",
    "23_unique_principals_vs_origins": "SELECT (SELECT COUNT(*) FROM canonical_principal_sku_assignments) AS canonical_assignments, (SELECT COUNT(*) FROM user_license_assignment) AS origin_records",
    "24_sku_inventory": "SELECT sku_id, sku_part_number FROM license_sku ORDER BY sku_part_number",
    "25_commercial_by_period": "SELECT expenditure_kind, period_start, amount, currency_code FROM commercial_evidence ORDER BY expenditure_kind",
    "26_incidents": "SELECT incident_id, severity, category, opened_at FROM incident",
    "27_ownership": "SELECT artifact_id, owner_principal_id, ownership_role, evidence_availability_at FROM ownership_assignment ORDER BY artifact_id, owner_principal_id",
    "28_exceptions": "SELECT exception_id, exception_scope, exception_reason FROM governance_exception ORDER BY exception_id",
    "29_lifecycle": "SELECT artifact_id, lifecycle_state, evidence_availability_at FROM content_lifecycle_observation ORDER BY evidence_availability_at",
    "30_provenance": "SELECT source_id, origin, COUNT(*) AS observation_count FROM operational_provenance GROUP BY source_id, origin ORDER BY source_id",
    "31_completeness": "SELECT scope_kind, completeness_status, COUNT(*) AS record_count FROM completeness_record GROUP BY scope_kind, completeness_status ORDER BY scope_kind, completeness_status",
    "32_cutoff_comparison": "SELECT source_event_id, evidence_availability_at FROM activity_event ORDER BY evidence_availability_at, source_event_id",
}


def run_set(table_dir: Path, cutoff: str | None = None) -> dict:
    results = {}
    for name, sql in QUERIES.items():
        started = time.perf_counter()
        rows = query(table_dir, sql, cutoff=cutoff)
        results[name] = {"row_count": len(rows), "elapsed_seconds": round(time.perf_counter() - started, 4), "rows": rows[:20]}
    return results


def main() -> int:
    payload = {
        "operational": run_set(OPS),
        "operational_cutoff_2026_12_12": run_set(OPS, "2026-12-12T10:00:00Z"),
        "metadata": run_set(META),
    }
    output = ROOT / "docs" / "engineering" / "de06e-evidence" / "sql-results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({key: {name: item["row_count"] for name, item in value.items()} for key, value in payload.items()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
