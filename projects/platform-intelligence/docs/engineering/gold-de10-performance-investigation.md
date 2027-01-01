# DE-10 performance investigation plan

Status: recorded for DE-10. DE-07B.1 does not redesign attribution storage.

## Reported DE-07B measurements

- Canonical activity events: 19,997
- Gold attribution rows: 204,676
- Historical assessment contexts: 8
- Initial full build: 40.462 seconds
- Repeated unchanged build: 17.876 seconds
- Changed-input build: 26.712 seconds
- Gold output: 10,039,557 bytes

The reported attribution row count is approximately 10.24 times the canonical activity event count. This is a combined effect of attribution grain and assessment-specific materialization.

## Required DE-10 comparison

1. Existing assessment-specific materialized attribution facts.
2. Canonical event-level attribution facts with assessment eligibility views.
3. Assessment-specific partitions.
4. Hybrid materialization of reusable aggregates and on-demand detailed evidence.

## Evaluation criteria

- Storage amplification
- Query performance
- Transformation performance
- Repeated historical evidence scans
- Incremental recomputation
- Memory requirements
- Partition pruning
- Historical cutoff correctness
- Provenance preservation
- Power BI consumption implications
- Databricks and Delta implementation implications

## DE-07B.1 corrected local measurements

These measurements describe the local demonstration only.

- Silver input files: 86
- Silver input rows: 205,000
- Silver input bytes: 11,047,196
- Canonical activity events: 19,997
- Gold attribution rows: 204,676
- Attribution-to-event ratio: 10.235
- Historical assessment contexts: 8
- Historical Gold full rebuild: 26.982 seconds
- Incremental initial full build: 31.583 seconds
- Repeated unchanged build: 10.046 seconds
- Changed-attribute build: 23.702 seconds
- Changed-access build: 36.166 seconds
- Gold output files: 30
- Gold output rows: 212,045
- Gold output bytes: 10,178,367
- DuckDB attribution count query: 0.256 seconds
- Peak transform memory: not reliably measured. `psutil` is not installed, and the Windows virtual-environment launcher process is distinct from the interpreter process.

## DE-07B.1 constraint

Do not redesign attribution storage during DE-07B.1. Local demonstration timings are not enterprise capacity claims. Spark, Delta, and enterprise compatibility remain unclaimed until applicable executed tests exist. Gold v2 remains locally persisted as Parquet and queried through DuckDB. No mandatory Spark dependency was introduced.
