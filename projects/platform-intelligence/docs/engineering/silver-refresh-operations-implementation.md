# Silver refresh operations implementation

`refresh_event` standardizes per-model refresh history. Native status, type, start, and end are preserved. Duration is calculated in the `refresh_operations` DuckDB view only when both timestamps are valid and the end is not earlier than the start. Invalid intervals remain quality findings.

Unauthorized, truncated, and complete-empty histories are recorded on `completeness_record`. Unauthorized history is not treated as a model with no refreshes.

`refreshable_observation` preserves tenant-level Refreshables grain. Aggregate statistics are not used to invent missing event-level records.

Refresh configuration and freshness requirements are stored separately from observed refresh operations. Gold freshness thresholds are not applied in Silver.
