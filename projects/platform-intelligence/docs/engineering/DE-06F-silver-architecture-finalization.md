# DE-06F Silver architecture finalization

DE-06E is recorded as accepted because the owner issued DE-06F. The six DE-06F architectural directions are approved and implemented.

## Outcome

Silver v2 now provides a first-class relational temporal contract, incident observation history, extended capacity telemetry, supported service-plan entitlement structures, and historical attribution that distinguishes effective time from observation time and evidence availability.

The original 85-table catalog was a design baseline. The final approved catalog contains 89 tables.

Gold remains on legacy Silver. KPI definitions, scoring, and `kinfield-evidence-4` are unchanged.

## Approved decisions

| Decision | Implementation |
| --- | --- |
| D-06F-01 | `observation_temporal_evidence` is authoritative. The `silver-timing-1` sidecar remains a compatibility copy. |
| D-06F-02 | `incident_observation` stores status, severity, resolution, and reopen history. Completeness records no longer store incident business attributes. |
| D-06F-03 | Capacity observations preserve utilization, duration, interactive/background counts, telemetry presence, and throttling classification. CU-seconds are not fabricated. |
| D-06F-04 | `license_service_plan` and `principal_service_plan_observation` standardize supported entitlement evidence. |
| D-06F-05 | Attribution uses authoritative effective time when present, otherwise source observation time. Evidence availability is not a substitute. |
| D-06F-06 | Four justified tables were added and several schemas were extended. |

## Related documents

- [Architecture audit](DE-06F-architecture-audit.md)
- [Final catalog](silver-final-table-catalog.md)
- [Final architecture](silver-final-architecture.md)
- [Validation results](DE-06F-validation-results.md)
- [DE-07 migration plan](DE-07-gold-migration-plan.md)
