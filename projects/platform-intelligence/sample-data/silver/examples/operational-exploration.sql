-- DE-06E operational exploration. Execute through query-silver-v2 against transformed Parquet.

SELECT operation_name, COUNT(*) AS event_count FROM activity_event GROUP BY operation_name ORDER BY operation_name;
SELECT activity_category, COUNT(*) AS event_count FROM activity_classification GROUP BY activity_category ORDER BY activity_category;
SELECT source_event_id, operation_name, event_at FROM consumption_events ORDER BY event_at;
SELECT attribution_kind, COUNT(*) AS attribution_count FROM activity_attribution GROUP BY attribution_kind;
SELECT activity_date, coverage_status FROM activity_coverage_period ORDER BY activity_date;
SELECT request_id, refresh_status, duration_seconds, normalized_status FROM refresh_operations ORDER BY request_id;
SELECT scope_key, completeness_status FROM refresh_history_completeness WHERE completeness_status <> 'complete';
SELECT gateway_id, interval_start_at, availability_state FROM gateway_availability ORDER BY gateway_id, interval_start_at;
SELECT capacity_id, interval_start_at, eligible_operations, completeness_status FROM capacity_utilization ORDER BY interval_start_at;
SELECT principal_id, sku_part_number, assignment_source, assignment_state FROM license_assignments;
SELECT * FROM commercial_evidence;
SELECT * FROM incident_state;
SELECT * FROM ownership_evidence;
SELECT scope_kind, completeness_status, COUNT(*) AS record_count FROM completeness_record GROUP BY scope_kind, completeness_status;
