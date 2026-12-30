# Silver enterprise transferability assessment

Status: proposed DE-06A design.

## Scale assumptions

Fictional planning assumptions only:

- Tens of thousands of users
- Thousands of workspaces
- Large artifact inventories
- Large directory groups
- High activity volumes
- Large models and report definitions
- Millions of structural objects
- Repeated historical observations

No employer inventories or architectures are used.

## High-volume risks

- Activity events
- Visual field references
- Model columns and measures
- Permission inventories
- Historical observations
- Expression storage
- Provenance rows

## Design responses

- Explicit schemas and partitioned high-volume tables
- Parsed-content reuse by payload fingerprint
- Incremental recomputation of affected entities
- Compact lineage references
- Restricted expression tables
- Avoidance of one file per observation

## Dual-write overhead

DE-05 dual-write Bronze remains until legacy retirement is separately approved. Silver must not retire legacy Bronze or the existing Silver pipeline in DE-06A.

## What DE-10 must measure

- Silver row counts and file sizes
- Incremental versus full rebuild time
- DuckDB query latency for inventory, lineage, and historical cutoff queries
- Provenance overhead
- Small-file counts
- Parser throughput on large definitions

Local POC timings are not enterprise performance claims.

## Transferability

Logical contracts can map to Fabric Lakehouse, OneLake, Delta, Spark, ADLS, and Databricks. Local Python and Parquet implementations are not automatically deployable as those systems. Security, orchestration, and scale remain unimplemented.
