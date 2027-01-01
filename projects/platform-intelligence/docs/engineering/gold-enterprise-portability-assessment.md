# Gold enterprise portability assessment

DE-07B separates analytical rules from local paths, Parquet persistence, DuckDB exploration, and notebook execution. DuckDB and Parquet remain the approved local demonstration technologies. Spark is not a mandatory DE-07B dependency.

## Directly portable

- Assessment context construction
- As-of selection rules
- Evidence eligibility and effective-dated filters
- KPI eligibility, numerator, and denominator rules
- Evidence sufficiency classifications
- Deterministic identifiers

## SQL dialect adaptation

- Timestamp normalization
- Interval and hour calculations
- Latest-row as-of selection
- Deduplicating attribution joins

## Spark-specific implementation

None required for DE-07B correctness. Large attribution and access joins are the likely Spark candidates in DE-10 and DE-11.

## Delta adapters

Local Parquet promotion, staging, and previous-output recovery would need Delta table adapters for enterprise storage. Those adapters were not implemented or tested.

## Local runtime dependencies

- Filesystem staging and promotion
- PyArrow Parquet read and write
- DuckDB exploration queries
- Local runtime configuration

## Unexecuted enterprise tests

Spark compatibility, Delta compatibility, Databricks notebooks, enterprise authentication, and production-volume performance were not executed. DE-07B does not claim Spark or Delta compatibility.

## DE-10 assumptions

Repeated historical evidence scans, cross-assessment duplication, high-cardinality attribution, access-assignment joins, and entity-level inactivity calculations require dedicated scale validation.
