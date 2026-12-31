-- DE-06F Silver v2 exploration examples.
-- Run against a transformed Silver v2 table directory with query-silver-v2.
-- These queries do not calculate KPIs or scores.

SELECT source_observation_id, source_id, source_observation_time, evidence_availability_at, effective_start_at, authoritative
FROM temporal_evidence
ORDER BY evidence_availability_at, source_observation_id
LIMIT 20;

SELECT incident_id, native_status, normalized_status, severity, normalized_severity, opened_at, resolved_at, reopened, evidence_availability_at
FROM incident_history
ORDER BY incident_id, evidence_availability_at;

SELECT capacity_id, interval_start_at, telemetry_observed, utilization_pct, delayed_operations, rejected_operations, completeness_status, throttling_classification
FROM capacity_measurement_semantics
ORDER BY interval_start_at;

SELECT principal_id, sku_id, service_plan_id, plan_state, assignment_source
FROM principal_service_plans
ORDER BY principal_id, sku_id, service_plan_id;

SELECT sku_id, service_plan_id, service_plan_name
FROM license_service_plans
ORDER BY sku_id, service_plan_id;

SELECT attribution_kind, COUNT(*) AS attribution_rows
FROM historical_activity_attribution
GROUP BY attribution_kind
ORDER BY attribution_kind;

SELECT legacy_table, legacy_attribute, silver_v2_table, silver_v2_attribute, compatibility_classification
FROM legacy_compatibility
ORDER BY legacy_table, legacy_attribute;

SELECT completeness_status, COUNT(*) AS records
FROM completeness_record
GROUP BY completeness_status
ORDER BY completeness_status;
