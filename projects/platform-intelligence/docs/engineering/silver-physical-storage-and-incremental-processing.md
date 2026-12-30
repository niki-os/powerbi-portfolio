# Silver physical storage and incremental processing

Status: proposed DE-06A design.

## Approved formats

- Parquet for full runtime Silver datasets
- DuckDB for local SQL exploration and independent validation
- CSV for repository-browsable samples

Logical contracts are independent of these physical implementations.

## Parquet layout

```text
runtime/silver-v2/
  schema_version=silver-schema-0/
    table_name/
      part-000.parquet
```

High-volume tables such as activity events, field references, and observations may later partition by tenant and evidence month. Low-volume identity tables are not partitioned by date.

Use explicit Arrow schemas, Snappy or ZSTD compression, atomic directory publication, and schema versioning. Avoid one file per observation.

## DuckDB

DuckDB views over Parquet are sufficient for local exploration, joins, validation, traversal, and reconciliation. A proprietary DuckDB file is not the only authoritative representation.

POC 7 wrote a temporary representative dataset to Parquet and joined workspace and report rows through DuckDB. Those rows are not Silver implementation output.

## Incremental processing

Silver processing checkpoints are separate from acquisition checkpoints. Repeated identical payloads can still create a new observation. Incremental work includes new observations, changed payloads, late evidence, parser version changes, taxonomy changes, and authority changes.

A transformation is complete only after required outputs and validation are committed. Failed runs do not advance processing state.

Parsed-content caching may reuse a payload fingerprint. Entity recomputation is limited to affected keys where possible. Full rebuild and historical replay remain available.

## Schema evolution

Additive changes are preferred. Breaking changes require a new schema version. Column meaning is not silently changed. Historical analytical expectations are not overwritten.

## Enterprise mapping

Parquet tables can map to Delta or Lakehouse tables. DuckDB maps to warehouse SQL. Local execution semantics are not claimed to be Spark or Fabric execution semantics.
