# DE-07A.1 Silver compatibility corrections

DE-07A.1 is a targeted Silver correction phase. It restores business attributes that remained in Bronze, implements the approved historical attribution hierarchy where source semantics are verified, and reassesses Gold evidence readiness. Production Gold was not implemented. Official KPI and scoring definitions were not changed.

## Owner approvals recorded

The owner issued DE-07A.1 after DE-07A. The following decisions are recorded and respected:

| Identifier | Decision | Status |
| --- | --- | --- |
| D-07A-00 | Retain DE-06F acceptance. Silver development remains closed except for targeted compatibility corrections. | Accepted |
| D-07A-01 | Approve the proposed 41-table, 15-view Gold architecture. Do not implement production Gold in this phase. | Approved |
| D-07A-02 | Restore missing supplementary attributes and audit remaining supplementary source-to-Silver mappings. | Approved and implemented |
| D-07A-ATTR-01 | Use verified event-level model identifiers, then historically valid report-model bindings. Preserve unresolved and conflicting outcomes. Event-level attribution does not establish a structural binding. | Approved and implemented where verified |
| D-07-LIC-01 | Preserve the official combined Workload-to-License Alignment KPI. Design separate entitlement and placement intelligence. Defer Option B. | Approved |
| D-07A-03 | Preserve `kinfield-evidence-4` as the authoritative historical analytical baseline. | Approved |
| D-07A-04 | Preserve existing KPI definitions, scoring curves, weights, grade thresholds, critical conditions, incomplete-assessment behavior, and improvement-opportunity semantics. | Approved |

## Architectural boundary

Bronze preserves evidence. Silver standardizes evidence. Gold interprets evidence. Scoring evaluates analytical results.

Gold must not compensate for missing Silver attributes by reading Bronze. Corrected Silver v2 now preserves the restored supplementary attributes required by the approved analytical contracts.

## Versions

| Contract | Version |
| --- | --- |
| Schema | `silver-schema-0` |
| Transformation | `silver-v2-de07a1-1` |
| Attribution rule | `silver-attribution-de07a1-1` |
| Previous attribution rule | `silver-attribution-de06e-1` |
| Activity taxonomy | `kinfield-activity-ops-1` |
| Identity | `silver-identity-3` |
| Authority | `silver-authority-2` |
| Parser | `silver-parser-de06d-2` |
| Timing | `silver-timing-2` |

The Silver catalog remains 89 tables. No table was added. Existing tables were extended.

## Starting baseline verification

Verified historical populations from isolated replay of `kinfield-evidence-4`:

| Population | Count |
| --- | --- |
| Bronze observations | 5,133 |
| Canonical activity events | 19,997 |
| Qualifying consumption events | 19,953 |
| Refresh operations | 2,881 |
| Capacity telemetry observations | 24,480 |
| Gateway availability intervals | 12,432 |
| Ownership registry records | 78 |
| Workspaces | 24 |
| Reports | 48 |
| Semantic models | 28 |

These counts match the DE-07A reported baseline. Table-count validation from DE-06F was not treated as proof of attribute preservation.

## Corrections implemented

Restored attributes are documented in `silver-restored-business-attributes.md`. The complete source-to-Silver matrix is `silver-supplementary-attribute-matrix.csv`.

Material restorations:

- Ownership status, kind, artifact type, and effective dates
- Lifecycle creation and deletion timestamps
- Refresh dependency, freshness class, and duration thresholds
- Typed, approved, and effective-dated governance exceptions
- Workspace-scoped approved external administrators
- Workload license and capacity placement requirements
- Capacity and license expenditure period ends
- Item permission effective dates and workspace scope
- Adoption target period ends
- Versioned event-level and historical-binding attribution

## Attribution outcome

Previous attribution used historical bindings only for report consumption. Corrected attribution uses verified `ViewReport` `DatasetId` evidence first.

| Attribution kind | Previous | Corrected |
| --- | --- | --- |
| Direct report | 19,992 | 19,992 |
| Indirect historical binding | 19,196 | 4 |
| Event-level model | 0 | 19,947 |
| Missing historical binding | 420 | 1 |
| Conflicting historical binding | 336 | 0 unresolved consumption rows |
| Native direct model | 5 | 1 |
| Competing structural binding | 0 | 22 |
| Total attribution rows | 39,949 | 39,967 |

Of the original 420 missing-binding outcomes, 419 `ViewReport` events were resolved by verified event-level evidence and 1 `ExportReport` event remains unresolved. All 336 original conflicting-binding outcomes were `ViewReport` events and were resolved for event-level consumption while the structural conflict remains preserved.

## Historical protection

- Authoritative baseline remains `kinfield-evidence-4`.
- Official December 15 score remains `71.64272297979521`.
- Expected analytics hash remains `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`.
- Expected scoring hash remains `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`.
- Production Gold remains on legacy Silver.
- No new authoritative analytical baseline was promoted.

Corrected Silver v2 attribution differs from legacy analytical assumptions. Those differences are documented for DE-07B and DE-07E review. Official outputs were not forced to match.

## Related documents

- [Supplementary attribute audit](silver-supplementary-attribute-audit.md)
- [Attribute matrix](silver-supplementary-attribute-matrix.csv)
- [Restored business attributes](silver-restored-business-attributes.md)
- [Attribution contract](silver-event-model-attribution-contract.md)
- [Source semantics](silver-event-attribution-source-semantics.md)
- [Attribution reconciliation](silver-historical-attribution-reconciliation.md)
- [Attribute reconciliation](silver-historical-attribute-reconciliation.md)
- [Critical-condition evidence](silver-critical-condition-evidence-compatibility.md)
- [Gold readiness](silver-gold-readiness-matrix.md)
- [Validation results](DE-07A.1-validation-results.md)
