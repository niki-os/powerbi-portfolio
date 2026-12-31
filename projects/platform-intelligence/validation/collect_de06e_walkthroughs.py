"""Collect actual DE-06E walkthrough evidence from transformed Silver tables."""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.silver_v2.exploration import query

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"
OPS = ROOT / "runtime" / "de06e-operational-silver" / "kinfield-silver-operational-validation-1" / "silver-schema-0" / "current" / "tables"


def main() -> int:
    payload = {
        "A_activity_to_consumption": query(OPS, """
            SELECT e.source_event_id, e.operation_name, e.report_id, e.model_id, c.activity_category, c.taxonomy_version,
                   a.attribution_kind, a.target_artifact_id, a.binding_observation_id, e.completeness_status, e.lineage_id
            FROM activity_event e
            JOIN activity_classification c ON c.activity_event_id = e.activity_event_id
            JOIN activity_attribution a ON a.activity_event_id = e.activity_event_id
            WHERE e.source_event_id = 'evt-view-a'
        """),
        "B_non_consumption": query(OPS, """
            SELECT e.source_event_id, e.operation_name, c.activity_category, a.attribution_kind
            FROM activity_event e
            JOIN activity_classification c ON c.activity_event_id = e.activity_event_id
            LEFT JOIN activity_attribution a ON a.activity_event_id = e.activity_event_id
            WHERE e.source_event_id IN ('evt-create-a', 'evt-refresh-a', 'evt-share-a')
            ORDER BY e.source_event_id, a.attribution_kind
        """),
        "C_august_recovery": {
            "coverage": query(OPS, "SELECT activity_date, coverage_status, available_at FROM activity_coverage_period WHERE activity_date = DATE '2026-08-15'"),
            "cutoff_before_recovery": query(OPS, "SELECT source_event_id FROM activity_event WHERE source_event_id = 'evt-aug15'", cutoff="2026-12-16T10:00:00Z"),
            "cutoff_after_recovery": query(OPS, "SELECT source_event_id, event_at, evidence_availability_at FROM activity_event WHERE source_event_id = 'evt-aug15'", cutoff="2026-12-18T10:00:00Z"),
        },
        "D_refresh": query(OPS, "SELECT request_id, model_id, refresh_status, started_at, ended_at, duration_seconds, normalized_status FROM refresh_operations WHERE request_id = 'ref-complete'"),
        "E_incomplete_refresh": query(OPS, "SELECT scope_key, completeness_status FROM completeness_record WHERE scope_kind = 'resource' AND completeness_status IN ('unauthorized', 'truncated', 'complete_empty')"),
        "F_gateway": {
            "inventory": query(OPS, "SELECT g.gateway_id, o.gateway_name, o.gateway_status FROM gateway g JOIN gateway_observation o ON o.gateway_key = g.gateway_key"),
            "dependency": query(OPS, "SELECT * FROM gateway_dependencies"),
            "intervals": query(OPS, "SELECT gateway_id, interval_start_at, availability_state FROM gateway_availability_interval ORDER BY interval_start_at"),
        },
        "G_capacity": query(OPS, "SELECT capacity_id, interval_start_at, eligible_operations, delayed_operations, rejected_operations, completeness_status FROM capacity_utilization_observation ORDER BY interval_start_at"),
        "H_licenses": query(OPS, "SELECT principal_id, sku_part_number, assignment_source, assignment_state FROM user_license_assignment ORDER BY principal_id, sku_part_number, assignment_source"),
        "I_commercial": query(OPS, "SELECT * FROM commercial_evidence"),
        "J_incident": {
            "canonical": query(OPS, "SELECT incident_id, severity, category, opened_at FROM incident"),
            "observations": query(OPS, "SELECT scope_key, completeness_status, evidence_availability_at FROM completeness_record WHERE scope_kind = 'incident'"),
        },
        "K_ownership_governance": {
            "ownership": query(OPS, "SELECT artifact_id, owner_principal_id, ownership_role FROM ownership_assignment"),
            "exceptions": query(OPS, "SELECT exception_id, exception_scope, exception_reason FROM governance_exception"),
        },
        "L_completeness": {
            "metadata_missing_historical_binding": query(META, "SELECT attribution_kind, COUNT(*) AS n FROM activity_attribution GROUP BY attribution_kind"),
            "unauthorized_refresh": query(META, "SELECT scope_key, completeness_status FROM completeness_record WHERE completeness_status = 'unauthorized'"),
        },
    }
    output = ROOT / "docs" / "engineering" / "de06e-evidence" / "walkthrough.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({key: (len(value) if isinstance(value, list) else "object") for key, value in payload.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
