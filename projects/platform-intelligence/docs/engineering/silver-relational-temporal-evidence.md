# Silver relational temporal evidence

## Contract

`observation_temporal_evidence` is the authoritative temporal representation. Grain: one row per Bronze observation. Primary key: `temporal_evidence_id`. Association: `source_observation_id`. Cardinality: one temporal row per selected observation.

The sidecar `current/timing/observation_timing.parquet` remains a compatibility copy. Consumers should use the catalog table.

## Distinguished timestamps

| Timestamp | Meaning | Missing semantics |
| --- | --- | --- |
| Event occurrence | Activity or incident event time on the business row | Null when the source does not supply it |
| Source observation time | When the source state was observed | Null; not replaced by availability |
| Source-reported modification | Source modification time when supplied | Null |
| Authoritative effective start/end | Relationship or state validity | Null; later observation does not backdate |
| Evidence availability | When Silver may use the evidence | Required for cutoff eligibility except documented historical replay rules |
| Snapshot time | Inventory snapshot time when supplied | Null |
| Interval start/end | Capacity or gateway interval | Null when not supplied |
| Transformation execution | `transformation_run` | Execution-specific; excluded from incremental comparison |

Unavailable timestamps are not fabricated. Timestamp values remain UTC.

## Historical query behavior

Assessment reconstruction selects observations with `observation_eligible()`. Historical replay uses source observation time for original extracts. Genuine late recovery remains unavailable until its availability cutoff. Record-level filters apply to capacity hours, gateway intervals, incidents, and expenditure periods.

A late-arriving older observation does not automatically replace a newer source observation.

## Validation

Independent checks covered cutoff reproducibility, late older observations, authoritative effective time, missing effective time, conflicting bindings, and persistence reload.
