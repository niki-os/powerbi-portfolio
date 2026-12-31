"""Legacy Silver to Silver v2 compatibility map."""

from __future__ import annotations

from platform_intelligence.silver_v2.identity import observation_key

MAPPINGS = [
    ("workspace_snapshot", "workspace_id", "one workspace snapshot", "workspace", "workspace_id", "one workspace identity", "workspace_observation", "snapshot_date", "", "direct identity", "Direct equivalent", "Legacy stores snapshot rows; Silver v2 separates identity and observation."),
    ("workspace_snapshot", "capacity_id", "one workspace snapshot", "workspace_observation", "capacity_id", "one workspace observation", "workspace_capacity_assignment", "snapshot chronology", "", "historical placement", "Equivalent with historical context", "Placement history is reconstructed from observations."),
    ("report_snapshot", "report_id", "one report snapshot", "report", "report_id", "one report identity", "report_observation", "snapshot_date", "", "direct identity", "Direct equivalent", ""),
    ("report_snapshot", "dataset_id", "one report snapshot", "report_model_binding", "model_id", "one binding observation", "semantic_model", "historical binding", "", "relationship resolution", "Equivalent after relationship resolution", "Binding evidence type is preserved."),
    ("model_snapshot", "dataset_id", "one model snapshot", "semantic_model", "model_id", "one semantic model identity", "semantic_model_observation", "snapshot_date", "", "direct identity", "Direct equivalent", ""),
    ("fabric_workspace_snapshot", "workspace_id", "one Fabric workspace snapshot", "workspace", "workspace_id", "one workspace identity", "workspace_observation", "snapshot_date", "", "source reconciliation", "Equivalent after documented transformation", "Fabric and Power BI workspace evidence remain distinguishable."),
    ("fabric_item_snapshot", "item_id", "one Fabric item snapshot", "artifact", "artifact_id", "one artifact identity", "artifact_observation", "snapshot_date", "", "direct identity", "Direct equivalent", ""),
    ("capacity_snapshot", "capacity_id", "one capacity snapshot", "capacity", "capacity_id", "one capacity identity", "capacity_observation", "snapshot_date", "", "direct identity", "Direct equivalent", ""),
    ("gateway_snapshot", "gateway_id", "one gateway snapshot", "gateway", "gateway_id", "one gateway identity", "gateway_observation", "snapshot_date", "", "direct identity", "Direct equivalent", "Unattended Get Gateways remains unsupported."),
    ("user_snapshot", "user_id", "one user snapshot", "directory_principal", "principal_id", "one principal identity", "directory_principal_observation", "snapshot_date", "principal_type=User", "direct identity", "Direct equivalent", ""),
    ("license_detail", "sku_id", "one user SKU snapshot", "user_license_assignment", "sku_id", "one assignment observation", "directory_principal", "snapshot_date", "", "legacy historical compatibility", "Partial equivalent", "Historical license_details evidence is standardized for compatibility. Unattended acquisition remains unsupported."),
    ("license_detail", "sku_part_number", "one user SKU snapshot", "user_license_assignment", "sku_part_number", "one assignment observation", "license_sku", "snapshot_date", "", "SKU inventory join", "Equivalent after relationship resolution", "Part number may come from subscribed SKUs."),
    ("access_assignment", "principal_id", "one access assignment", "workspace_role_assignment", "principal_id", "one role observation", "directory_principal", "snapshot_date", "", "direct assignment", "Direct equivalent", ""),
    ("activity_event", "event_id", "one activity event", "activity_event", "source_event_id", "one canonical activity event", "", "event_at", "", "native event identity", "Direct equivalent", "Canonical identity is hashed from tenant and native event id."),
    ("activity_event", "operation", "one activity event", "activity_event", "operation_name", "one canonical activity event", "activity_classification", "taxonomy version", "", "preserve native operation", "Direct equivalent", "Classification is stored separately."),
    ("refresh_attempt", "request_id", "one refresh attempt", "refresh_event", "request_id", "one refresh event", "semantic_model", "refresh history", "", "native refresh identity", "Direct equivalent", ""),
    ("refresh_attempt", "status", "one refresh attempt", "refresh_event", "refresh_status", "one refresh event", "", "refresh history", "", "preserve native status", "Direct equivalent", "Normalized status is exposed through DuckDB."),
    ("ownership", "owner_principal_id", "one ownership record", "ownership_assignment", "owner_principal_id", "one ownership observation", "artifact", "ownership validity", "", "authoritative ownership", "Direct equivalent", "Creator and administrator are not owners."),
    ("item_permission", "item_id", "one item permission", "artifact_permission_assignment", "artifact_id", "one permission observation", "directory_principal", "permission observation", "", "direct permission", "Direct equivalent", ""),
    ("content_lifecycle", "content_id", "one lifecycle record", "content_lifecycle_observation", "artifact_id", "one lifecycle observation", "artifact", "lifecycle observation", "", "lifecycle state", "Direct equivalent", "Missing endorsement is not unendorsed."),
    ("freshness_requirement", "model_id", "one freshness requirement", "freshness_requirement", "model_id", "one freshness requirement", "semantic_model", "policy effective period", "", "policy input", "Direct equivalent", "Gold applies freshness thresholds."),
    ("gateway_architecture", "model_id", "one architecture assignment", "gateway_architecture_assignment", "model_id", "one architecture assignment", "semantic_model", "architecture observation", "", "supplementary architecture", "Direct equivalent", ""),
    ("gateway_interval", "gateway_id", "one gateway interval", "gateway_availability_interval", "gateway_id", "one availability interval", "gateway", "interval start", "", "preserve interval state", "Direct equivalent", "Unknown intervals remain unknown."),
    ("incident", "incident_id", "one incident", "incident", "incident_id", "one incident identity", "incident_observation", "opened_at", "", "identity plus observations", "Equivalent after documented transformation", "Status history is stored on incident_observation."),
    ("incident", "status", "one incident", "incident_observation", "native_status", "one incident observation", "incident", "observation availability", "", "state observation", "Equivalent after documented transformation", "Completeness records no longer store incident status."),
    ("capacity_hour", "capacity_id", "one capacity hour", "capacity_utilization_observation", "capacity_id", "one capacity telemetry observation", "capacity", "hour_start", "", "preserve source grain", "Direct equivalent", ""),
    ("capacity_hour", "utilization_pct", "one capacity hour", "capacity_utilization_observation", "utilization_pct", "one capacity telemetry observation", "capacity", "hour_start", "telemetry_observed=true", "preserve source percentage", "Direct equivalent", "Missing telemetry is not zero utilization."),
    ("capacity_hour", "telemetry_observed", "one capacity hour", "capacity_utilization_observation", "telemetry_observed", "one capacity telemetry observation", "completeness_record", "hour_start", "", "missing versus observed", "Direct equivalent", ""),
    ("license_expenditure", "sku_part_number", "one license expenditure", "license_expenditure", "sku_part_number", "one expenditure observation", "", "period_start", "", "preserve currency and period", "Direct equivalent", "Fictional commercial inputs."),
    ("capacity_expenditure", "capacity_id", "one capacity expenditure", "capacity_expenditure", "capacity_id", "one expenditure observation", "capacity", "period_start", "", "preserve currency and period", "Direct equivalent", ""),
    ("workload_requirement", "workspace_id", "one workload requirement", "workload_requirement", "workload_id", "one workload requirement", "", "requirement observation", "", "supplementary requirement", "Direct equivalent", "KPI semantic decision remains DE-07."),
    ("governance_exception", "exception_id", "one exception", "governance_exception", "exception_id", "one exception record", "", "exception validity", "", "preserve exception", "Partial equivalent", "Legacy exception rows may omit explicit validity periods."),
    ("approved_external_admin", "principal_id", "one approved admin", "approved_external_admin", "principal_id", "one approved admin record", "directory_principal", "approval observation", "", "reference dataset", "Direct equivalent", ""),
    ("activity_coverage_day", "activity_date", "one coverage day", "activity_coverage_period", "activity_date", "one coverage day", "", "coverage day", "", "preserve extraction completeness", "Direct equivalent", "Missing activity is not zero activity."),
    ("quarantine", "record_key", "one quarantined record", "quarantine_record", "record_key", "one quarantined record", "", "quarantine observation", "", "preserve unusable records", "Direct equivalent", ""),
    ("ingestion_execution", "source_id", "one ingestion execution", "evidence_lineage", "source_id", "one lineage record", "observation_temporal_evidence", "observation timing", "", "provenance", "Partial equivalent", "Silver v2 provenance is observation-grained."),
]


def compat_rows() -> list[dict]:
    rows = []
    for item in MAPPINGS:
        (
            legacy_table,
            legacy_attribute,
            legacy_grain,
            silver_table,
            silver_attribute,
            silver_grain,
            relationship,
            historical,
            required_filter,
            transformation,
            classification,
            difference,
        ) = item
        compat_id = observation_key("compat", legacy_table, legacy_attribute, silver_table, silver_attribute)
        rows.append(
            {
                "compat_map_id": compat_id,
                "legacy_table": legacy_table,
                "legacy_attribute": legacy_attribute,
                "legacy_grain": legacy_grain,
                "silver_v2_table": silver_table,
                "silver_v2_attribute": silver_attribute,
                "silver_v2_grain": silver_grain,
                "required_relationship": relationship or None,
                "required_historical_context": historical or None,
                "required_filter": required_filter or None,
                "required_transformation": transformation or None,
                "completeness_semantics": "Missing evidence remains distinct from a negative observation.",
                "compatibility_classification": classification,
                "semantic_difference": difference or None,
                "validation_status": "implemented",
                "proposed_table": silver_table,
                "mapping_status": "validated",
            }
        )
    return rows
