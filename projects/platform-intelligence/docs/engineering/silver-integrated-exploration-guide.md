# Silver integrated exploration guide

Use DuckDB views over a transformed Silver v2 table directory.

```text
python -m platform_intelligence --project . query-silver-v2 --baseline kinfield-metadata-acquisition-1 --output runtime/de06f-metadata-silver --sql "SELECT * FROM temporal_evidence LIMIT 5"
```

## Documented views

- `temporal_evidence`
- `incident_history`
- `capacity_measurement_semantics`
- `license_service_plans`
- `principal_service_plans`
- `legacy_compatibility`
- `canonical_activity_events`
- `historical_activity_attribution`
- `current_report_model_bindings`
- `unresolved_lineage_references`

SQL examples: `sample-data/silver/examples/de06f-integration-exploration.sql`.

Consumers should not reconstruct identity, source authority, or historical selection independently. Views do not calculate KPIs or scores. Keep baselines isolated.
