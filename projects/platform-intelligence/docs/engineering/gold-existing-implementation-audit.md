# Gold existing implementation audit

Audit date: 31 December 2026. Starting commit: `35f6b164ee16fc8fefffc10ed8d1f38ef65f8b84`.

This audit inspected actual code, contracts, sample exports, and runtime evidence. Prior completion reports were not treated as sufficient.

## Current Gold runtime

Authoritative Gold still reads legacy Silver under the analytics runtime. `gold/build.py` writes dimensions, operational facts, bridges, KPI actuals, contributions, and coverage. `gold/inventory_diagnostics.py` writes assessment-relative inventory diagnostics. `gold/kpis.py` calculates the 22 approved KPIs. Scoring later writes assessment scores into the same Gold directory.

## Existing Gold tables and responsibilities

| Table | Responsibility | Classification |
| --- | --- | --- |
| DimAssessment | Assessment identity, cutoff, restatement | Assessment context |
| DimDate | Calendar | Analytical dimension |
| DimKPI, DimSubject | KPI and subject reference | Presentation / scoring reference |
| DimEvidenceStatus, DimPolicyVersion, DimOrganization | Status and policy labels | Analytical / policy reference |
| DimWorkspace, DimContent, DimSemanticModel, DimUser, DimCapacity, DimGateway | Last-assessment identity only | Presentation dimension with historical leakage risk |
| FactInventorySnapshot, FactActivity, FactRefresh, FactWorkspaceAccess, FactItemPermission, FactContentLifecycle, FactIncident, FactGatewayAvailability, FactCapacityPerformance, FactLicenseExpenditure, FactCapacityExpenditure | Near-copy operational facts from legacy Silver | Operational evidence copied into Gold |
| FactIngestionExecution | Ingestion provenance | Operational evidence |
| BridgeReportModel, BridgeWorkspaceCapacity | Snapshot relationships | Analytical bridge |
| FactAssessmentKPI, FactKPIContribution, FactEvidenceCoverage | KPI actuals, contributions, coverage | Assessment-specific calculations |
| Inventory diagnostic dimensions and facts | Assessment-relative hygiene diagnostics | Analytical classifications and presentation diagnostics |
| Scoring tables written after Gold | Scores, grades, critical conditions, opportunities | Scoring outputs |

Approximate current Gold table count from `gold/build.py` and `gold/inventory_diagnostics.py`: 43 analytical tables, plus scoring outputs.

## Distinctions

- Operational evidence: legacy Silver snapshots and events copied into Gold facts.
- Reusable analytical facts: inventory diagnostics, consumption attribution, freshness, ownership.
- Analytical dimensions: last-snapshot identity dimensions plus assessment-relative diagnostic dimensions.
- Analytical classifications: usage, inactivity, ownership, freshness, age buckets.
- Business metrics: 22 KPI actuals.
- Assessment-specific calculations: contributions and coverage.
- Scoring outputs: KPI scores, subject scores, platform scores, critical conditions, opportunities.
- Presentation-specific transformations: Power BI export display columns and Assessment Key.

## Scoring dependencies

`scoring/pipeline.py` reads `FactAssessmentKPI`, `FactKPIContribution`, and `DimAssessment`. Critical conditions still read legacy Silver: `incident`, `capacity_hour`, `gateway_interval`, `access_assignment`, `access_extract`, `user_snapshot`, `fabric_workspace_snapshot`, `approved_external_admin`.

Scoring does not read inventory diagnostic facts.

## Power BI dependencies

The Platform Intelligence semantic model is generated locally from `powerbi/` and is not committed as PBIP. Sample exports in `sample-data/` import assessment, scoring, and inventory diagnostic tables. Operational event facts are not imported. Assessment Key is `date|version`. Original and restated August are separate rows.

## Disposition

| Existing object | Disposition after successful migration |
| --- | --- |
| DimAssessment | Retain and extend with baseline, rule version, contract version, and run identity |
| DimDate | Retain |
| Last-snapshot identity dimensions | Redesign as as-of dimensions |
| Copied operational facts | Redesign from Silver v2; do not keep 1:1 Silver copies |
| Inventory diagnostics | Consolidate into reusable inactivity, ownership, freshness, and binding facts |
| FactAssessmentKPI and contributions | Retain as assessment outputs, separated from reusable facts |
| FactIngestionExecution | Retire from the Gold analytical surface; provenance remains in Silver and Gold run identity |
| Scoring tables | Remain scoring outputs |
| Power BI sample exports | Preserve until DE-07F; do not overwrite during DE-07A |

## Silver v2 readiness versus actual attributes

DE-06F identity reconciliation is insufficient for Gold. Actual Silver v2 tables currently omit attributes required by approved KPI implementations even though Bronze payloads still contain them. See the dependency matrix and feasibility results.

## Legacy compatibility map

`legacy_silver_compat_map` contains 36 mappings. Those mappings remain a migration aid. DE-07A extends them with proposed Gold dependencies in `config/contracts/gold/dependency-matrix.json`.
