# Silver legacy compatibility matrix

`legacy_silver_compat_map` contains 64 attribute-level mappings after DE-07A.1. It is a migration aid, not the authoritative Silver architecture.

Restored business attributes now map from legacy supplementary tables to Silver v2, including ownership status and effective dates, lifecycle timestamps, refresh dependency and duration thresholds, typed exceptions, approved-admin workspace scope, workload capacity placement, and expenditure period end.

Identity compatibility is not business-value compatibility. Independent validation compared actual restored values with Bronze payloads. Attribution coverage differs from legacy behavior where verified event-level evidence is now used. Those differences are documented for later Gold review and were not forced to equality.

Classifications used:

- Direct equivalent
- Equivalent after documented transformation
- Equivalent after relationship resolution
- Equivalent with historical context
- Partial equivalent

Notable mappings:

- Incident status maps to `incident_observation.native_status`.
- Capacity utilization and telemetry presence map directly, with missing telemetry remaining distinct from zero.
- Historical license details map as a partial equivalent because unattended acquisition remains unsupported.
- Ingestion execution maps partially to observation-grained provenance and temporal evidence.

Published sample: `sample-data/silver/quality/legacy_silver_compat_map.csv`.

Silver v2 does not reproduce undesirable legacy modeling decisions such as placeholder license rows with null SKU.
