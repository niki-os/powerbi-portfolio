# Silver target architecture

Status: proposed DE-06A design. Owner approval is required before implementation.

## Principle

Collect broadly. Preserve faithfully. Transform once. Consume many ways.

Silver is a reusable operational foundation. It is not a model designed only for the current Platform Observability report.

## Component boundaries

```text
BronzeEvidenceReader
  -> evidence selection and integrity
  -> source-specific extraction
  -> native definition parsers
  -> standardized entity construction
  -> identity resolution
  -> source authority reconciliation
  -> historical versioning
  -> relationship construction
  -> activity classification
  -> completeness and data quality
  -> Parquet publication
  -> DuckDB exploration
  -> repository CSV samples
  -> Gold, discovery, governance, and automation consumers
```

Source-specific parsers extract native objects. Reusable entity builders assign identity, completeness, and lineage. KPI calculations remain in Gold.

## Shared infrastructure for DE-06B

- Bronze reader adapter
- Observation envelope
- Deterministic key helpers
- Completeness propagation
- Lineage writer
- Transformation run ledger
- Parquet writer with explicit schemas
- Contract validator

Later domains reuse this infrastructure.

## Domain structure

| Domain | Responsibility |
| --- | --- |
| Inventory | Tenant, capacity, workspace, artifact identity and observations |
| Identity | Directory principals, membership, unresolved principals |
| Access | Roles, permissions, ownership |
| Report structure | Definitions, pages, visuals, filters, field references |
| Model structure | Tables, columns, measures, relationships, partitions, roles |
| Relationships | Bindings, generic edges, unresolved references, expression dependencies |
| Activity | Events, taxonomy, classification, attribution, coverage |
| Operations | Refresh, refreshables, gateways |
| Capacity and licensing | Utilization, SKUs, assignments, expenditure |
| Governance | Policies, lifecycle, incidents, exceptions |
| Quality | Lineage, parser outcomes, conflicts, completeness, quarantine |

Identity tables and observation tables are shared patterns. Not every acquired attribute becomes its own table.

## Bronze, Silver, Gold, and scoring

| Layer | Responsibility |
| --- | --- |
| Bronze | Original evidence, observations, completeness, integrity, replay |
| Silver | Standardized entities, parsing, identity, history, relationships, classification, quality, lineage |
| Gold | KPI definitions, eligibility, windows, aggregations, analytical dimensions |
| Scoring | Score curves, caps, opportunities, scenario analysis |

Examples:

- Silver stores refresh events. Gold calculates refresh failure rates.
- Silver stores ownership evidence. Gold applies orphaned-content eligibility.
- Silver stores capacity utilization. Gold applies utilization thresholds.
- Silver classifies activity. Gold selects qualifying consumption windows.

## Enterprise equivalents

Logical contracts can map to Fabric Lakehouse, OneLake, Delta, Spark, ADLS, and Databricks. Local Python and Parquet are not automatically deployable as those implementations. Execution semantics, security, and scale must be validated separately.

## Implementation boundary

DE-06A designs this architecture. DE-06B through DE-06F implement it after owner approval. The existing Silver pipeline remains available for historical compatibility.
