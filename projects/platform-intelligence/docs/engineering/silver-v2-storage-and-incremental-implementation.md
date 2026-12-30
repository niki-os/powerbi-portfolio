# Silver v2 storage and incremental processing

Runtime output is written under `runtime/silver-v2/<baseline>/<schema>/current/tables/*.parquet` with a manifest containing row counts and SHA-256 hashes.

DuckDB registers those Parquet files and creates current-state views. Current workspace selection uses source authority rules rather than an unqualified latest-row operation.

Incremental mode reuses a completed output when the selected observation identifiers and transformation versions are unchanged. A version mismatch forces a full rebuild.

Measured on this fictional baseline: full rebuild 1.31 seconds, incremental reuse 1.616 seconds, Parquet 131,808 bytes, published CSV 309,929 bytes. Incremental reuse was not faster on this small dataset. These measurements are not enterprise performance claims.
