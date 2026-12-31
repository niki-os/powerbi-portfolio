# DE-06F architecture audit

Status: completed before implementation.

DE-06E is recorded as accepted because the owner issued DE-06F. The six DE-06F architectural directions are approved.

## Starting baseline verified

- Branch: `feature/de-04.1`
- Starting commit: `a578ea8d0b996b15f4e5b944078101594ad5cfee`
- Worktree: `C:\Users\Niki2\AppData\Local\Temp\de04.1-continue`
- Remote: `origin/feature/de-04.1` at the same commit
- Primary checkout preserved

DE-06E reported 85 approved tables, 84 implemented, and `legacy_silver_compat_map` remaining. Those values match the repository catalog and implementation-phase contracts.

## Finalization matrix

| Existing contract | Current implementation | Identified limitation | Proposed correction | Decision | Affected tables | Migration impact | Validation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Timing sidecar `silver-timing-1` | Durable Parquet, not a catalog table | Consumers must know a non-catalog sidecar | Promote temporal evidence to `observation_temporal_evidence`. Keep sidecar as compatibility copy. Catalog table is authoritative | D-06F-01 | `observation_temporal_evidence` | Additive table; sidecar retained | Cutoffs, late evidence, reload |
| `incident` | One identity row; status stored on completeness | Completeness used as business storage | Add `incident_observation` for status, severity, resolution, reopen | D-06F-02 | `incident`, `incident_observation` | Additive observation grain | Progression, reopen, duplicates |
| `capacity_utilization_observation` | Eligible, delayed, rejected counts only | Utilization, duration, interactive/background, and missing-versus-zero semantics incomplete | Extend schema with source-supplied measurements and documented derived duration | D-06F-03 | `capacity_utilization_observation` | Additive nullable columns | Zero utilization, zero throttling, missing telemetry |
| `user_license_assignment`, `license_sku` | SKU assignment and part number | Service plans and disabled plans not standardized | Add `license_service_plan` and `principal_service_plan_observation` | D-06F-04 | licensing tables | Additive tables | Direct/group, disabled, unknown |
| `activity_attribution` | Binding eligibility uses evidence availability versus event time | Effective time not distinguished from observation or availability | Use authoritative effective time when present; do not backdate later observations | D-06F-05 | `report_model_binding`, `activity_attribution` | Additive binding effective-time columns | Later evidence with and without effective time |
| Original 85-table catalog | Design baseline | Inadequate schemas preserved only to keep the count | Add justified tables and extend schemas | D-06F-06 | catalog | Documented additions | Independent validation of new tables |
| `legacy_silver_compat_map` | Unimplemented 4-column stub | Insufficient for DE-07 migration | Implement attribute-level compatibility map | Original DE-06F assignment | `legacy_silver_compat_map` | Schema extension | Mapping completeness |
| Historical `graph.license_details` | Recorded unsupported | Historical baseline licensing would be silently empty | Standardize historical replay evidence as legacy compatibility; keep unattended acquisition unsupported | D-06F-04 | `user_license_assignment` | Historical interpretation only | Compatibility assessment |

## Catalog additions authorized by D-06F-06

1. `observation_temporal_evidence` — one temporal evidence row per Bronze observation.
2. `incident_observation` — one incident state observation.
3. `license_service_plan` — one SKU-to-service-plan observation.
4. `principal_service_plan_observation` — one principal, SKU, and service-plan entitlement observation.

No unrelated domains are added.

## Historical source interpretation

`kinfield-evidence-4` replay includes scanner inventory, activity, refresh history, gateways, supplementary operations, and `graph.license_details`. It does not include report or semantic-model definition acquisition. Silver v2 will process the available historical contracts and document definition, XMLA, and Get Pages limitations.

## Attribution reevaluation

The three metadata-baseline `ViewReport` events remain `missing_historical_binding` unless actual evidence supplies an authoritative effective time at or before the event. Later binding availability alone is not sufficient.
