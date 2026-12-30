# DE-06A Silver architecture design

Status: architecture complete for owner review. The proposed Silver architecture is not approved merely because this phase is complete.

## Objectives

Design a reusable, historically reproducible Silver operational architecture and data contracts. Do not implement the Silver pipeline.

## Starting point

- Branch: `feature/de-04.1`
- Worktree: isolated continuation worktree
- Approved DE-05 commit: `59c18b71ce326321b23c23001132955862d0ca30`
- Official analytical baseline: `kinfield-evidence-4`
- Metadata acquisition baseline: `kinfield-metadata-acquisition-1`
- Acquisition coverage: 84 of 97

## Approved decisions

| Identifier | Decision |
| --- | --- |
| D-06A-01 | Move reusable activity classification to Silver. Gold keeps KPI eligibility and calculations |
| D-06A-02 | `BronzeEvidenceReader` is the authoritative input for new Silver processing |
| D-06A-03 | `kinfield-evidence-4` remains the official analytical baseline |
| D-06A-04 | Parquet for runtime Silver, DuckDB for exploration and validation, CSV for repository samples |

## Existing architecture audit

The current Silver builder writes 30 tables from legacy Bronze discovery, reconstructs request context from logs, and hardcodes the Kinfield coverage window. Structural metadata, attribute-level authority, and reusable classification are absent. Full audit: [silver-existing-architecture-audit.md](silver-existing-architecture-audit.md).

## Target architecture

New Silver processing consumes Bronze observations, parses native definitions, constructs standardized entities, resolves identity, preserves history, reconciles sources, classifies activity, and publishes Parquet. Gold and scoring remain downstream. Detail: [silver-target-architecture.md](silver-target-architecture.md).

## Domain architecture

Eighty-five proposed tables cover inventory, identity, access, report structure, model structure, relationships, activity, operations, capacity, licensing, governance, and quality. Catalog: [silver-table-catalog.md](silver-table-catalog.md).

## Design recommendations

- Identity tables plus append-only observations
- Parent-scoped subartifact names where immutable identifiers are absent
- Domain-specific relationship tables plus generic edges
- Restricted expression and data-source tables
- Parallel Silver v2 with legacy compatibility until DE-07
- Optional TMDL adapter rather than a required .NET dependency in DE-06B

## Report and model structural contracts

Report structure includes identity, format, definition version, model binding, pages, visuals, field references, filters, sorting, and supported bookmarks. PBIR and PBIR-Legacy share a standardized representation and retain format provenance.

Model structure includes tables, columns, measures, relationships, partitions, expressions, calculation groups, hierarchies, roles, and permissions. Expressions live in restricted `model_expression` rows. Structural presence is not runtime usage.

## KPI boundary

Silver stores operational evidence. Gold calculates the 22 KPI actuals. Scoring remains downstream of Gold. No KPI definitions changed.

## Proofs of concept

All ten isolated POCs passed against actual fictional Bronze evidence. Results: [de06a-evidence/poc-results.json](de06a-evidence/poc-results.json).

## Remaining risks

- TMDL and DAX parsing remain incomplete
- Subartifact rename continuity is limited
- Scanner relationship schema remains undocumented
- Effective access cannot be fully computed from current evidence
- Field and visual consumption remain excluded
- Enterprise security and scale are unimplemented

## Completion recommendation

The architecture and contracts are ready for owner review. DE-06B must wait for approval. Implementation gaps remain open.
