# Silver temporal evidence design

Status: DE-06D review complete. Non-breaking formalization implemented. The formalized `silver-timing-1` sidecar remains in use through DE-06E. Catalog inclusion of a first-class temporal table remains a DE-06F owner decision.

## Previous sidecar

DE-06C wrote `current/timing/observation_timing.parquet` because approved observation contracts do not contain `source_observation_time`. The sidecar stored Bronze `source_observation_time`, `evidence_availability_at`, and `acquired_at` keyed by `source_observation_id`.

The sidecar was usable for current-state selection, but it was not yet an explicit versioned contract in the output manifest.

## Required distinctions

| Time | Meaning | Persistence |
| --- | --- | --- |
| Source event time | When the source system says an event occurred | Not fabricated when absent |
| Source observation time | When the source state was observed | Timing sidecar, copied from Bronze |
| Source-reported modification time | Source `modified` or equivalent attribute | Observation tables where acquired |
| Evidence availability time | When the observation became eligible | Observation tables and timing sidecar |
| Authoritative effective time | Effective-dated business interval | Not inferred from snapshot differences |
| Transformation execution time | When Silver ran | `transformation_run` and output manifest |

Evidence availability determines cutoff eligibility. It does not establish source-state recency.

## Alternatives

### Option A — Retain and formalize the sidecar

Make the timing structure durable, versioned, and listed in the output manifest.

### Option B — Extend observation contracts

Add `source_observation_time` to applicable observation tables.

### Option C — Shared temporal evidence table

Add a catalog table referenced by observations.

## Decision

Option A is implemented.

The timing sidecar is now:

- Durable Parquet under `current/timing/observation_timing.parquet`
- Versioned as `silver-timing-1`
- Included in the Silver output manifest with row count and SHA-256
- Reproducible from Bronze observation timing through `BronzeEvidenceReader`
- Traceable to `source_observation_id`
- Available to DuckDB through `observation_timing`
- Rewritten on full and incremental transformations
- Required for reconstructing source chronology when Bronze `source_observation_time` is present

Observation schemas were not changed. No new catalog table was added.

## Why this is not submitted as a material schema change

The approved observation contracts remain unchanged. Downstream consumers can reconstruct historical eligibility from persisted Silver outputs: observation `evidence_availability_at` plus the durable timing sidecar. Hidden in-memory transformation state is not required.

## Optional owner decision D-06D-01

Question: Should `source_observation_time` become a first-class catalog column or table?

Options:

- Keep the formalized sidecar
- Extend observation contracts
- Add a shared temporal evidence table

Tradeoffs: sidecar avoids a breaking schema change and preserves accepted DE-06C behavior. Contract extension makes timing joinable without a sidecar. A shared table is more normalized but adds a catalog object.

Recommendation: keep the formalized sidecar for DE-06D. Revisit catalog inclusion in DE-06F if consumers require a published timing CSV.

Implementation impact of catalog inclusion: owner-approved schema or catalog change, publication path, and independent validation.

## Historical reconstruction

1. Select observations whose `evidence_availability_at` is eligible at the cutoff.
2. Join `observation_timing` on `source_observation_id`.
3. Where `source_observation_time` is present, prefer source chronology over later availability.
4. Where `source_observation_time` is absent, do not fabricate it. Fall back to evidence availability and document the limitation.

The metadata baseline `kinfield-metadata-acquisition-1` does not record `source_observation_time`. Isolated lineage fixtures do record it.

## Validation

- Timing parquet exists for metadata and lineage baselines.
- Output manifests include `timing.durable`, `timing.timing_version`, `timing.sha256`, and `timing.row_count`.
- DuckDB current binding views join the timing sidecar.
- Late-arriving older lineage evidence does not restore the earlier measure name as current.

## Remaining limitations

- Metadata baseline source chronology is unavailable.
- Timing sidecar is a runtime Silver output, not a published catalog CSV.
- Precise assignment start or end timestamps are not inferred from snapshot differences.
