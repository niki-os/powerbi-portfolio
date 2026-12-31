# Silver legacy compatibility matrix

`legacy_silver_compat_map` contains 36 attribute-level mappings. It is a migration aid, not the authoritative Silver architecture.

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
