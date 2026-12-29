# API simulator requirements

Documentation access date: 29 December 2026.

These requirements guide DE-03. DE-02 does not build the simulator. The demonstration must exercise the same extraction logic intended for enterprise execution. It must not deliver preconstructed analytical datasets in place of ingestion.

Examples: `fixtures/contracts/`. Catalog: `config/contracts/source-catalog-1.json`.

## Shared capabilities

| Capability | Requirement |
| --- | --- |
| Routing | Method + path + required query/body. Unknown routes return a documented-style 404, not a fixture miss |
| Authentication | Simulated audience token. Wrong or missing audience is 401. Demonstration remains credential-free |
| Authorization | Tenant setting, admin role, workspace role, dataset Write, and Graph application permission failures are 403 |
| Pagination | Implement each documented mechanism: activity continuation, Fabric continuation token, Graph `@odata.nextLink`, OData `$top`/`$skip` |
| Async jobs | Scanner submit, status, result bound to one scan id and the submitted workspace subset |
| Errors | 400 for invalid windows, batch size, or missing required query such as refreshables `$top` |
| Throttling | Per-source 429 with `Retry-After` as a fault profile, separate from happy-path contracts |
| Determinism | Same tenant state and clock produce the same responses |
| Evidence classes | Empty success, partial page, unavailable, and unsupported remain distinct |
| No convenience fields | Do not emit `lastResultSet` or other undocumented attributes |

## Tenant state required

Workspaces, capacities, reports, semantic models, Fabric items, dataflows, users, groups, memberships, service principals, licenses, workspace and item permissions, datasources, gateways, refresh executions, activity events, and tenant settings. Historical state must support dated snapshots, activity days, and refresh timestamps.

## Endpoint-specific requirements

| Source | Dedicated behavior |
| --- | --- |
| Activity events | Same UTC day; quoted timestamps; 28-day live window versus labeled historical demonstration mode; continuation; no `lastResultSet` |
| Modified workspaces | Optional `modifiedSince` filtering; array of `{id}` |
| Scanner | Validate 1 to 100 ids; 202 + Location; poll; result subset; 24-hour result retention in live-contract mode |
| Refreshables | Require `$top`; return aggregates and `lastRefresh`, not a full history |
| Refresh history | Require group and dataset ids; `$top`; Failed/Unknown/Completed shapes |
| Gateways | Caller-visible list only. Do not claim tenant-wide coverage |
| Fabric admin workspaces | `workspaces` envelope and continuation |
| Fabric items | `value` envelope; include `workspaceId`; require workspace path id |
| Fabric admin items | Preview; `itemEntities` envelope |
| Graph users | `$select`; `@odata.nextLink` |
| Graph license assignments | `assignedLicenses` and `licenseAssignmentStates` |
| Graph licenseDetails | Do not emit successful unattended responses |
| Graph group members | Do not invent v1.0 service principal members |
| Graph deleted users | Require OData cast |
| Capacity events | CloudEvents-shaped telemetry, not Get Capacities output |
| Supplementary files | Schema validation only. Never wrap as a Microsoft API response |

## Fault injection

Separate from contract-faithful happy paths: 401, 403, 429, 5xx, timeout, malformed JSON, expired continuation, scanner Failed, and partial parent inventory.

## Live validation still required

Token audiences, tenant settings, real throttling, scanner timing, activity retention and late arrival, Graph membership, gateway scope, refresh Write permission, and Preview admin items.
