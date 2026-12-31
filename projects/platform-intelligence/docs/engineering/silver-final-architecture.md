# Silver final architecture

Bronze preserves evidence. Silver standardizes evidence. Gold interprets evidence. Scoring evaluates analytical results.

```text
Bronze v2 observations
        |
        v
BronzeEvidenceReader
        |
        +--> source-specific transformations
        |         |
        |         +--> canonical identities
        |         +--> structural metadata
        |         +--> relationships and dependencies
        |         +--> operational intelligence
        |
        +--> observation_temporal_evidence
        +--> completeness and provenance
        +--> restricted metadata
        |
        v
Parquet runtime
        |
        +--> DuckDB consumption views
        +--> repository publication of fictional samples
        |
        v
Future Gold consumers (DE-07; not redirected in DE-06F)
```

## Authority

- Canonical identities remain stable hashes of tenant, resource type, and native identifier.
- Current-state selection for refresh and incident identity uses source observation time.
- Historical attribution uses effective time when the source supplies it.
- A later observation alone does not prove that a relationship existed earlier.
- Missing evidence remains distinct from a negative observation.

## Consumption

Consumers should use the documented DuckDB views rather than reconstructing identity, deduplication, or historical selection independently. Baseline isolation is preserved. KPI and scoring logic are not embedded in Silver views.
