# Engineering gap register

Audit date: 29 December 2026. HEAD at DE-01: `438e578b502a259618787f12241e5b65162293dd`.  
DE-02 update: 29 December 2026. Starting commit `d7b73ef13177adc2af6bf177d39ccb9f7f1b652c`.  
DE-03 update: 29 December 2026. Starting commit `a28af00c2b58c22d1c5a2263103128b9de331ca1`.  
DE-04 update: 29 December 2026. Starting commit `8c5992c683c0cd398a0dd7923761284948b23340`.  
DE-04.1A update: 29 December 2026. Starting commit `ea59edcd31010a3e3d4171fc55f0a86d7dea9b39`.  
DE-04.1C update: 30 December 2026. Starting commit `2af352dd9fd6e18798d48abcd929874062cff74f`.

Priorities:

- P0 — Architectural correctness or fundamental portability blocker
- P1 — Required for a reliable, transferable framework
- P2 — Valuable improvement or scalability enhancement
- P3 — Optional future extension

Type values: defect, missing capability, architectural limitation.

Related documents: [DE-01 architecture audit](DE-01-architecture-audit.md), [roadmap](engineering-roadmap.md).

## Summary counts

DE-01 counts are preserved below. DE-02 does not close transport, simulator, extraction, or deployment gaps merely because the intended design is documented.

| Priority | DE-01 | DE-02 | DE-03 remaining | DE-04 remaining | DE-04.1A remaining | DE-04.1B remaining | DE-04.1C remaining |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P0 | 8 | 8 | 5 | 4 | 6 | 4 | 4 |
| P1 | 17 | 21 | 20 | 16 | 23 | 23 | 22 |
| P2 | 13 | 16 | 18 | 16 | 19 | 19 | 19 |
| P3 | 6 | 6 | 6 | 6 | 8 | 8 | 8 |
| Total remaining | 44 | 51 | 49 | 42 | 56 | 54 | 53 |

DE-03 remaining counts keep a gap remaining unless implementation and validation closed the original defect. Live Microsoft validation is still outstanding and is not treated as closed by mocks. New DE-03 identifiers: G052 and G053.

New DE-02 identifiers: G045 through G051. Existing identifiers are retained.

## P0

### DE-01-G001 — No enterprise HTTP transport

| Field | Value |
| --- | --- |
| Domain | Transport |
| Type | Missing capability |
| Current | Only `SimulatedTransport` and `KinfieldTransport`. `docs/architecture.md` states that authenticated HTTP is not implemented |
| Target | Interchangeable HTTP transport that executes documented Microsoft endpoints |
| Evidence | `src/platform_intelligence/simulator.py`, `kinfield_transport.py`, `models.ApiRequest` has no headers |
| Impact | The framework cannot run against a real tenant |
| Remediation | Add an HTTP transport behind the existing `send` boundary. Keep demonstration on the simulator |
| Dependencies | DE-01-G002, DE-01-G003 |
| Effort | Large |
| Validation | Mock HTTP tests. Live tenant tests later |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No |

### DE-01-G002 — No authentication provider

| Field | Value |
| --- | --- |
| Domain | Authentication |
| Type | Missing capability |
| Current | No token acquisition, caching, audience selection, or secret handling |
| Target | Provider that supplies audience-specific tokens independently of extractors |
| Evidence | No MSAL, Azure Identity, or Authorization header in `src/platform_intelligence/` |
| Impact | Service principal deployment is impossible |
| Remediation | Implement client-secret, certificate, and external-credential providers. Cache and renew tokens. Redact secrets |
| Dependencies | None for design. HTTP transport for execution |
| Effort | Large |
| Validation | Unit tests with fake token endpoints. Live tests later |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | Yes, because 401/403 cannot be simulated honestly without an auth boundary |

### DE-01-G003 — Simulator is fixture replay, not tenant-state endpoint simulation

| Field | Value |
| --- | --- |
| Domain | Simulation |
| Type | Architectural limitation |
| Current | Transports load prebuilt JSON by path and date. Scanner submit ignores the request body and returns the full snapshot |
| Target | Fictional tenant state projected through documented endpoint contracts |
| Evidence | `kinfield_transport.py` `_kinfield`, `simulator.py` `_success`, `generation/generate_evidence.py` writes URL-shaped files |
| Impact | Demonstration does not prove the production extraction sequence against a changing tenant |
| Remediation | Introduce tenant state and a contract simulator. Keep fixture files as generated projections or test fixtures |
| Dependencies | DE-02 contracts |
| Effort | Large |
| Validation | Scanner subset, pagination, retention, and auth contract tests |
| Blocks enterprise transfer | No |
| Blocks contract-faithful demonstration | Yes |

### DE-01-G004 — Shared engine cannot inventory a tenant

| Field | Value |
| --- | --- |
| Domain | Ingestion |
| Type | Missing capability |
| Current | `execute_source` uses hardcoded smoke parameters. Fan-out exists only in `replay.py` for Kinfield |
| Target | Configuration-driven discovery and fan-out for workspace, dataset, user, and item sources |
| Evidence | `config/sources.json` parameters such as `group_id: aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa`. `runner.execute_many` always uses smoke transport. `cli.py` `run` has no Kinfield profile |
| Impact | `python -m platform_intelligence run --source powerbi.workspace_access` cannot extract a real tenant |
| Remediation | Add discovery strategies that consume prior Bronze extracts or live list APIs |
| Dependencies | Source contracts |
| Effort | Large |
| Validation | Simulated multi-workspace extraction without `replay.py` |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | Yes |

### DE-01-G005 — Graph licenseDetails cannot use application permissions

| Field | Value |
| --- | --- |
| Domain | Source coverage |
| Type | Architectural limitation |
| Current | `graph.license_details` is a required smoke and Kinfield source |
| Target | Service-principal-compatible license evidence, currently documented as `assignedLicenses` on the user resource |
| Evidence | https://learn.microsoft.com/en-us/graph/api/user-list-licensedetails?view=graph-rest-1.0 documents Application: Not supported |
| Impact | Licensing KPIs cannot be collected unattended with the current source |
| Remediation | Add a Graph users license projection. Keep licenseDetails only if delegated auth is explicitly approved. DE-02 specified `graph.user_license_assignments`. Decision 1 prohibits delegated acquisition. The executable source is unchanged |
| Dependencies | Later implementation. KPI evidence wording still needs approval if `assignedLicenses` replaces licenseDetails |
| Effort | Medium |
| Validation | Contract tests and KPI reconciliation after the source change |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | Yes, if the simulator claims service principal execution |

### DE-01-G006 — Refresh history source is not a tenant admin API

| Field | Value |
| --- | --- |
| Domain | Source coverage |
| Type | Architectural limitation |
| Current | `GET /groups/{groupId}/datasets/{datasetId}/refreshes` requires dataset Write permission |
| Target | Admin refresh inventory for unattended tenant collection, plus per-dataset history where permissions allow |
| Evidence | https://learn.microsoft.com/en-us/rest/api/power-bi/datasets/get-refresh-history-in-group ; Admin Get Refreshables documents service principal support |
| Impact | A Fabric admin service principal may be unable to collect refresh history with the current source |
| Remediation | Add Admin Get Refreshables. Retain per-dataset history as a permissioned detail source. DE-02 specified `powerbi.refreshables`. Implementation remains later |
| Dependencies | DE-03/DE-04 implementation |
| Effort | Medium |
| Validation | Contract tests. KPI impact review because retention differs |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No for current fictional permissions. Yes if the demo claims admin-only collection |

### DE-01-G007 — Get Gateways is caller-scoped and does not document service principal support

| Field | Value |
| --- | --- |
| Domain | Source coverage |
| Type | Architectural limitation |
| Current | `powerbi.gateways` calls `GET /v1.0/myorg/gateways` |
| Target | A documented tenant gateway inventory path, or an explicit limitation plus datasource-derived gateway ids |
| Evidence | https://learn.microsoft.com/en-us/rest/api/power-bi/gateways/get-gateways requires gateway admin permissions and does not mention service principal. Admin index has no Get Gateways As Admin |
| Impact | Gateway inventory may be empty or unauthorized under the intended auth model |
| Remediation | Document the limitation. Collect gateway ids from datasource APIs. Keep availability as supplementary evidence. Decision 6 retains Get Gateways with an explicit limitation. DE-02 added proposed `supplementary.gateway_inventory` |
| Dependencies | Datasource source design and supplementary acquisition |
| Effort | Medium |
| Validation | Auth contract review and later live check |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | Yes, if the demo claims service principal gateway inventory |

### DE-01-G008 — Persistence and logs hardcode simulator origin

| Field | Value |
| --- | --- |
| Domain | Bronze / observability |
| Type | Defect |
| Current | `extract._persist` sets `simulated: True` and `origin: simulator`. `runner._manifest` does the same. `logbook.ExecutionLog` always writes simulator notes |
| Target | Origin derived from the active transport and execution profile |
| Evidence | `extract.py` lines 88-96, `runner.py` lines 110-112, `logbook.py` lines 21-25 |
| Impact | A future HTTP run would still be labeled simulated, or the labels would have to be rewritten under pressure |
| Remediation | Pass origin from transport metadata |
| Dependencies | Transport abstraction |
| Effort | Small |
| Validation | Manifest tests for simulated and non-simulated transports |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No |

## P1

### DE-01-G009 — Fabric item workspace identity uses folderId

| Field | Value |
| --- | --- |
| Domain | Silver |
| Type | Defect |
| Current | `GROUP_RE` looks for `/groups/{uuid}`. Fabric item URLs use `/workspaces/{uuid}/items`. Fallback is `item.folderId` |
| Target | Workspace id from the request path or from the item payload |
| Evidence | `silver/build.py` lines 16 and 162-176. Kinfield items include `folderId` |
| Impact | `fabric_item_snapshot.workspace_id` can store a folder id |
| Remediation | Parse `/workspaces/{id}/items` and prefer payload `workspaceId` when present |
| Dependencies | None |
| Effort | Small |
| Validation | Silver unit test with a Fabric items extract |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No for current KPIs, which do not appear to consume this table. Still a Silver correctness defect |

### DE-01-G010 — Bronze omits request metadata

| Field | Value |
| --- | --- |
| Domain | Bronze |
| Type | Missing capability |
| Current | Payload sidecars store source, run, sequence, status, extracted_at, scenario, simulated, origin. Request URL is recovered from logs |
| Target | Request method, URL, query, body hash, and selected headers stored with the extract |
| Evidence | `extract._persist`, `bronze_reader._request_for` |
| Impact | Replay and Silver identity depend on mutable log files |
| Remediation | Write request metadata beside each payload and on the manifest |
| Dependencies | DE-01-G008 |
| Effort | Medium |
| Validation | Silver rebuild with logs removed |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No |

### DE-01-G011 — No per-endpoint rate limiting

| Field | Value |
| --- | --- |
| Domain | Ingestion |
| Type | Missing capability |
| Current | Retry after 429. No proactive pacing |
| Target | Configurable limits matching documented hourly or per-minute caps |
| Evidence | `retry.py`. Documented limits include 30/hour for modified workspaces and 200/hour for activity events |
| Impact | Enterprise runs will throttle heavily or fail |
| Remediation | Token-bucket or equivalent limiter keyed by source |
| Dependencies | HTTP transport |
| Effort | Medium |
| Validation | Simulated 429 and limiter tests |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No |

### DE-01-G012 — Scanner is full-scan only

| Field | Value |
| --- | --- |
| Domain | Ingestion |
| Type | Missing capability |
| Current | `run_scanner` calls modified workspaces with no `modifiedSince` |
| Target | Full scan plus documented incremental scan |
| Evidence | `extract.run_scanner`. Scanner run guide Step 2 |
| Impact | Enterprise scans will resubmit every workspace |
| Remediation | Persist last successful scan start and call `modifiedSince` when the 30-day window allows |
| Dependencies | Checkpoint design |
| Effort | Medium |
| Validation | Simulator tests for modifiedSince filtering |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No |

### DE-01-G013 — Activity retention is not enforced

| Field | Value |
| --- | --- |
| Domain | Simulation / ingestion |
| Type | Missing capability |
| Current | Simulator serves Kinfield dates outside 28 days |
| Target | Live-mode rejection of out-of-window dates. Demonstration historical mode explicitly labeled |
| Evidence | `docs/ingestion-contracts.md` known limitations. Activity Events API page |
| Impact | Demonstration can hide a live retention constraint |
| Remediation | Separate historical demonstration mode from live-contract mode |
| Dependencies | Simulator redesign |
| Effort | Small |
| Validation | Contract test for out-of-window requests |
| Blocks enterprise transfer | No |
| Blocks contract-faithful demonstration | Yes |

### DE-01-G014 — No authentication or authorization failure handling

| Field | Value |
| --- | --- |
| Domain | Ingestion |
| Type | Missing capability |
| Current | 401 and 403 are permanent failures. No token refresh |
| Target | Distinguish expired token, missing permission, and tenant-setting denial. Refresh once on expiry |
| Evidence | `retry.py` `RETRYABLE_STATUS` |
| Impact | Long enterprise runs fail permanently on token expiry |
| Remediation | Auth recovery in the transport or retry layer |
| Dependencies | DE-01-G002 |
| Effort | Medium |
| Validation | Simulated 401 then success after refresh |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | Yes |

### DE-01-G015 — Silver coverage window is hardcoded to Kinfield dates

| Field | Value |
| --- | --- |
| Domain | Silver |
| Type | Architectural limitation |
| Current | `build_silver` walks `date(2026, 4, 1)` through `date(2026, 12, 15)` |
| Target | Coverage derived from configuration or observed extracts |
| Evidence | `silver/build.py` lines 350-354 |
| Impact | Another tenant or date range produces false missing-day lists |
| Remediation | Read evidence window from analytics configuration |
| Dependencies | None |
| Effort | Small |
| Validation | Silver build with a non-Kinfield window |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No |

### DE-01-G016 — Activity classification lives in Gold

| Field | Value |
| --- | --- |
| Domain | Silver / Gold |
| Type | Architectural limitation |
| Current | `gold/consumption.py` classifies operations for diagnostics. Silver stores raw `operation` |
| Target | Reusable Silver classification available to inventory, adoption, and governance consumers |
| Evidence | `gold/consumption.py`, `config/activity-operations.json`, `docs/activity-operation-classification.md` |
| Impact | Later analytical domains must import Gold diagnostic modules |
| Remediation | Move classification application to Silver. Keep the versioned mapping file |
| Dependencies | User approval because 28G.2 placed this in Gold |
| Effort | Medium |
| Validation | Existing inactivity tests plus a Silver classification table check |
| Blocks enterprise transfer | No |
| Blocks contract-faithful demonstration | No |

### DE-01-G017 — Gold mixes operational facts, KPI actuals, and scoring outputs

| Field | Value |
| --- | --- |
| Domain | Gold |
| Type | Architectural limitation |
| Current | `gold/build.py` writes inventory facts, KPI actuals, and later scoring writes assessment facts into the same Gold directory |
| Target | Gold analytical domains plus a downstream assessment application |
| Evidence | `gold/build.py`, `scoring/pipeline.py`, `docs/analytical-model.md` |
| Impact | Scoring consumers and inventory consumers share one publication surface |
| Remediation | Keep approved KPI definitions. Separate assessment outputs from reusable Gold domains |
| Dependencies | User approval. Do not change scoring policy |
| Effort | Large |
| Validation | Existing independent actual and scoring validators |
| Blocks enterprise transfer | No |
| Blocks contract-faithful demonstration | No |

### DE-01-G018 — Gold dimensions are last-snapshot identity

| Field | Value |
| --- | --- |
| Domain | Gold |
| Type | Architectural limitation |
| Current | `DimWorkspace`, `DimContent`, and related dimensions filter to the last assessment date |
| Target | Current-state dimensions plus historical snapshot facts, already partly done for Inventory Hygiene |
| Evidence | `gold/build.py` lines 27-31 and 69-73. `docs/inventory-hygiene-architecture.md` |
| Impact | Consumers that join current dimensions to historical facts can leak later names |
| Remediation | Publish historical dimension snapshots or require snapshot facts for historical attributes |
| Dependencies | Silver history |
| Effort | Medium |
| Validation | Historical name and workspace placement tests |
| Blocks enterprise transfer | No |
| Blocks contract-faithful demonstration | No |

### DE-01-G019 — No storage abstraction

| Field | Value |
| --- | --- |
| Domain | Bronze |
| Type | Missing capability |
| Current | Local filesystem via `BronzeStore` |
| Target | Portable storage contract for local disk, object storage, and OneLake |
| Evidence | `bronze.py` |
| Impact | Enterprise deployment requires code changes for storage |
| Remediation | Introduce a storage interface. Implement local first |
| Dependencies | None |
| Effort | Medium |
| Validation | Local contract tests. Other providers later |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No |

### DE-01-G020 — Orchestration is a CLI replay script

| Field | Value |
| --- | --- |
| Domain | Orchestration |
| Type | Missing capability |
| Current | Sequential `replay.py`, sequential `execute_many`, no independent source schedules |
| Target | Local runner with source isolation, selectable rebuilds, and a later enterprise scheduler adapter |
| Evidence | `replay.py`, `runner.py`, `cli.py` |
| Impact | Enterprise operations cannot schedule activity daily and inventory weekly without new code |
| Remediation | Add a local pipeline runner. Do not introduce a heavy orchestrator for appearance |
| Dependencies | Fan-out engine |
| Effort | Medium |
| Validation | Independent source runs and failed-source recovery |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No |

### DE-01-G021 — Pipeline observability is incidental

| Field | Value |
| --- | --- |
| Domain | Observability |
| Type | Missing capability |
| Current | JSONL logs, manifests, Silver `ingestion_execution` |
| Target | Pipeline health dataset independent of the platform scorecard |
| Evidence | `logbook.py`, `silver/build.py` ingestion_execution |
| Impact | Operators cannot see freshness, throttle, and failure trends without reading Bronze |
| Remediation | Publish run and source status tables from manifests |
| Dependencies | Origin labeling |
| Effort | Medium |
| Validation | Observability tables after a smoke run |
| Blocks enterprise transfer | No |
| Blocks contract-faithful demonstration | No |

### DE-01-G022 — Missing contract, auth, and fault tests

| Field | Value |
| --- | --- |
| Domain | Testing |
| Type | Missing capability |
| Current | Unit, smoke, Kinfield integration, independent KPI validators. Default full pytest on 29 December 2026: 92 passed, 2 failed, for the environment and working-tree reasons recorded in G043 and G044 |
| Target | Contract, transport, auth, and expanded fault tests |
| Evidence | `tests/unit/test_extraction.py` covers several simulator faults. No 401/403/timeout/network tests |
| Impact | Transfer defects will not be caught locally |
| Remediation | Add the missing test classes listed in the audit |
| Dependencies | Simulator and auth work |
| Effort | Large |
| Validation | CI-equivalent local pytest |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | Yes |

### DE-01-G023 — Graph groups and memberships are absent

| Field | Value |
| --- | --- |
| Domain | Source coverage |
| Type | Missing capability |
| Current | Workspace access can include group principals. Group membership is not extracted |
| Target | Graph groups and members, with the documented v1.0 service principal membership issue recorded |
| Evidence | `docs/source-catalog.md` states Graph groups are not a source |
| Impact | Group-based access cannot be expanded to users |
| Remediation | Add Graph group sources. DE-02 specified `graph.groups`, `graph.group_members`, and `graph.group_transitive_members`. Implementation remains later |
| Dependencies | Auth provider |
| Effort | Medium |
| Validation | Contract tests and access expansion checks |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No |

### DE-01-G043 — Analytical tests depend on a machine-local Bronze runtime

| Field | Value |
| --- | --- |
| Domain | Testing |
| Type | Defect |
| Current | `tests/analytics/conftest.py` defaults to `%TEMP%\kinfield-bronze-v2`. On 29 December 2026 that directory was dated 21 December 2026. The default suite failed `test_canonical_diagnostics_reconcile`. The same test passed against `%TEMP%\kinfield-bronze-28g2` |
| Target | Tests use a declared, versioned Bronze runtime that matches the committed evidence version, or they skip with an explicit reason |
| Evidence | `tests/analytics/conftest.py`. Default pytest run: 92 passed, 2 failed. Targeted rerun with `KINFIELD_BRONZE=%TEMP%\kinfield-bronze-28g2`: 1 passed. DE-02 isolated baseline regenerated `kinfield-evidence-4` and passed the same test against `de02-baseline-runtime` |
| Impact | A reviewer can observe false analytical failures, or false confidence if an old runtime happens to match old assertions |
| Remediation | Bind tests to a documented runtime path and evidence version. Fail or skip when the runtime version does not match |
| Dependencies | None |
| Effort | Small |
| Validation | Clean checkout pytest with and without the declared runtime |
| Blocks enterprise transfer | No |
| Blocks contract-faithful demonstration | No |

### DE-01-G024 — Fabric items source is workspace-scoped

| Field | Value |
| --- | --- |
| Domain | Source coverage |
| Type | Architectural limitation |
| Current | Core List Items requires viewer workspace role |
| Target | Tenant admin item inventory, with preview status acknowledged, or explicit workspace membership for the service principal |
| Evidence | https://learn.microsoft.com/en-us/rest/api/fabric/core/items/list-items ; admin preview API https://learn.microsoft.com/en-us/rest/api/fabric/admin/items/list-items |
| Impact | Tenant item discovery may fail unless the service principal is added to every workspace |
| Remediation | Prefer admin inventory if preview risk is accepted. Otherwise document workspace-role provisioning. Decision 2 allows Preview admin items only as optional. `fabric.items` remains the GA fallback |
| Dependencies | Optional Preview enablement |
| Effort | Medium |
| Validation | Contract tests for the chosen API |
| Blocks enterprise transfer | Yes |
| Blocks contract-faithful demonstration | No |

## P2

| ID | Domain | Type | Gap | Evidence | Effort |
| --- | --- | --- | --- | --- | --- |
| DE-01-G025 | Simulation | Missing capability | Scanner `Location` headers unused | `extract.run_scanner` builds URLs from scan id | Small |
| DE-01-G026 | Simulation | Missing capability | Request timeout handling absent | `retry.py` has no timeout class | Small |
| DE-01-G027 | Bronze | Missing capability | No compression, retention, or partitioning policy | `bronze.py` writes JSON files | Medium |
| DE-01-G028 | Bronze | Missing capability | Checkpoint file is not checksummed | `checkpoints.py` | Small |
| DE-01-G029 | Silver | Missing capability | No explicit schema enforcement beyond inferred Parquet types | `silver/build.py` `_write` | Medium |
| DE-01-G030 | Silver | Missing capability | Group membership and identity normalization incomplete | No Graph group tables | Medium |
| DE-01-G031 | Gold | Architectural limitation | KPI engine loads all Silver rows into memory | `gold/kpis.py` `Silver.__init__` | Medium |
| DE-01-G032 | History | Missing capability | Transformation version is not stored on Silver/Gold outputs | Analytics config stores some versions only | Small |
| DE-01-G033 | Scalability | Missing capability | No benchmark suite | README timings only | Medium |
| DE-01-G034 | Deployment | Missing capability | No environment overlay for tenant, storage, or secrets | `config/ingestion.json` is demonstration-only | Medium |
| DE-01-G035 | Sources | Missing capability | Datasource and admin content inventory APIs unused | Source catalog | Medium |
| DE-01-G036 | Sources | Missing capability | Capacity utilization has no supported acquisition adapter | Supplementary hourly file only | Medium |
| DE-01-G044 | Testing | Defect | Independent scoring validation rewrites committed expected contracts | `validation/validate_scoring.py` writes `validation/expected_scoring.json`. The primary working tree copy differs from HEAD. DE-02 isolated baseline used the committed file, scoring validation passed, and the export precision test passed | Small |

## P3

| ID | Domain | Type | Gap | Effort |
| --- | --- | --- | --- | --- |
| DE-01-G037 | Sources | Optional | Admin unused artifacts, widely shared artifacts, pipelines, apps | Medium |
| DE-01-G038 | Sources | Optional | Sensitivity labels | Medium |
| DE-01-G039 | Simulation | Optional | Loopback HTTP adapter | Medium |
| DE-01-G040 | Storage | Optional | OneLake and object-storage providers | Large |
| DE-01-G041 | Orchestration | Optional | Enterprise scheduler adapter | Medium |
| DE-01-G042 | Showcase | Optional | Public engineering site pages | Medium |

## DE-02 additions

### DE-02-G045 — Graph v1.0 group members omit service principals

| Field | Value |
| --- | --- |
| Domain | Source coverage |
| Type | Architectural limitation |
| Priority | P1 |
| Current | Group membership is not extracted. The documented v1.0 members API has a known issue omitting service principals |
| Target | Direct and transitive membership with the v1.0 limitation recorded. Do not invent service principal members |
| Evidence | https://learn.microsoft.com/en-us/graph/api/group-list-members?view=graph-rest-1.0 |
| Remediation | Implement members extraction later. Evaluate the documented beta or `$expand=members` workaround only with explicit qualification |
| Validation | Contract tests that do not emit v1.0 service principal members |
| Status | Open. Specified in DE-02, not implemented |

### DE-02-G046 — Licensing KPI evidence wording still names license details

| Field | Value |
| --- | --- |
| Domain | Analytical contract |
| Type | Missing capability |
| Priority | P1 |
| Current | Workload-to-license alignment requires license details for named users |
| Target | An approved mapping from `assignedLicenses` / `licenseAssignmentStates` to the KPI evidence contract |
| Evidence | `docs/kpi-catalog.md`; Graph user resource |
| Remediation | Obtain approval before changing executable licensing sources or KPI wording |
| Validation | KPI reconciliation after any later source change |
| Status | Open. Requires approval |

### DE-02-G047 — Get Gateways service principal support is unresolved

| Field | Value |
| --- | --- |
| Domain | Source coverage |
| Type | Architectural limitation |
| Priority | P1 |
| Current | Reviewed page requires gateway admin permissions and does not document service principal support |
| Target | Live confirmation or a documented alternative |
| Evidence | https://learn.microsoft.com/en-us/rest/api/power-bi/gateways/get-gateways |
| Remediation | Keep the limitation. Use datasource gateway ids and supplementary inventory |
| Validation | Later live integration test |
| Status | Unresolved |

### DE-02-G048 — Activity simulator still emits undocumented `lastResultSet`

| Field | Value |
| --- | --- |
| Domain | Simulation |
| Type | Defect |
| Priority | P1 |
| Current | Smoke fixtures, Kinfield generation, and the extractor still recognize `lastResultSet` |
| Target | Documented continuation fields only |
| Evidence | Activity Events response definition; `generation/activity.py`; `extract.py` |
| Remediation | Remove the convenience field in DE-03. Do not change the current extractor in DE-02 |
| Validation | Contract examples already omit the field |
| Status | Open. Specified, not implemented |

### DE-02-G049 — Source contract catalog is not yet the executable registry

| Field | Value |
| --- | --- |
| Domain | Configuration |
| Type | Missing capability |
| Priority | P2 |
| Current | `config/sources.json` remains executable. `source-catalog-1.json` is a parallel specification |
| Target | Catalog becomes authoritative after proposed sources can execute |
| Evidence | `config/contracts/README.md` |
| Remediation | Later migration. Do not break the current pipeline |
| Validation | Catalog tests already require current_executable ids to match `sources.json` |
| Status | Open by design |

### DE-02-G050 — Employment status cannot be inferred from Graph account state

| Field | Value |
| --- | --- |
| Domain | Identity |
| Type | Missing capability |
| Priority | P2 |
| Current | Graph users expose `accountEnabled` |
| Target | Supplementary employment evidence where orphaned-owner analysis needs it |
| Evidence | Graph user resource; proposed `supplementary.employment_status` |
| Remediation | Keep directory state and employment distinct |
| Validation | Later Silver identity rules |
| Status | Open. Specified, not implemented |

### DE-02-G051 — Power BI admin 401 documentation conflict remains unresolved

| Field | Value |
| --- | --- |
| Domain | Authentication |
| Type | Architectural limitation |
| Priority | P2 |
| Current | Admin API pages and a troubleshooting page disagree about application permissions and admin consent |
| Target | Live resolution |
| Evidence | Enable service principal admin APIs; Troubleshoot Power BI REST APIs |
| Remediation | Do not choose one statement as proven |
| Validation | Later live integration test |
| Status | Unresolved |

## DE-03 status updates

### DE-01-G001 — No enterprise HTTP transport

| Field | Value |
| --- | --- |
| Original severity | P0 |
| Implementation | `http_transport.py` behind `send`. TLS verification required. No automatic retries |
| Files | `src/platform_intelligence/http_transport.py`, `tests/unit/test_communication.py` |
| Validation | Local loopback HTTP tests and scenario I |
| Remaining | Live Microsoft HTTP execution |
| Status | Validated and resolved for local transport. Live tenant execution remains open |

### DE-01-G002 — No authentication provider

| Field | Value |
| --- | --- |
| Original severity | P0 |
| Implementation | Simulated provider and Azure Identity enterprise provider |
| Files | `src/platform_intelligence/auth.py` |
| Validation | Audience, cache, expiry, renewal, and mocked enterprise credential tests |
| Remaining | Real token acquisition |
| Status | Validated and resolved for local providers. Live authentication remains open |

### DE-01-G003 — Simulator is fixture replay

| Field | Value |
| --- | --- |
| Original severity | P0 |
| Implementation | Tenant-state simulator is the new demonstration path. Fixture replay remains for tests and evidence-4 |
| Files | `tenant_state.py`, `endpoint_simulator.py` |
| Validation | Scanner subset, pagination, Preview, and authorization tests |
| Remaining | Deferred endpoints and full Kinfield-scale tenant-state evidence |
| Status | In progress |

### DE-01-G008 — Persistence and logs hardcode simulator origin

| Field | Value |
| --- | --- |
| Original severity | P0 |
| Implementation | Origin and evidence origin now come from the active transport. Secrets are redacted |
| Files | `extract.py`, `runner.py`, `logbook.py` |
| Validation | Legacy origin tests still pass. New client logs `simulated_api` or `enterprise_http` |
| Remaining | Bronze redesign remains DE-05 |
| Status | Validated and resolved for communication metadata |

### DE-01-G014 — No authentication or authorization failure handling

| Field | Value |
| --- | --- |
| Original severity | P1 |
| Implementation | Client renews once on expired-token 401. Other 401/403 remain permanent |
| Files | `client.py`, `auth.py`, `endpoint_simulator.py` |
| Validation | Expired-token renewal test and authorization scenario F |
| Remaining | Live tenant-setting and permission enforcement |
| Status | Validated and resolved for simulated recovery |

### DE-02-G048 — Activity simulator still emits undocumented `lastResultSet`

| Field | Value |
| --- | --- |
| Original severity | P1 |
| Implementation | New simulator omits the field. Legacy fixtures and extractor still accept it for evidence-4 |
| Files | `endpoint_simulator.py`, `extract.py` |
| Validation | Scenario A and activity contract test |
| Remaining | Evidence-4 fixture path |
| Status | In progress |

### DE-02-G049 — Source contract catalog is not yet the executable registry

| Field | Value |
| --- | --- |
| Original severity | P2 |
| Implementation | Catalog now drives client eligibility, routing, audience, and Preview restrictions |
| Files | `catalog_runtime.py`, `client.py` |
| Validation | `validate-catalog` and unsupported-source tests |
| Remaining | DE-04 orchestration migration and registry retirement |
| Status | In progress |

### DE-03-G052 — Catalog and registry path placeholders differ

| Field | Value |
| --- | --- |
| Severity | P2 |
| Current | Registry uses `{group_id}`; catalog uses `{groupId}` |
| Implementation | Compatibility comparison normalizes placeholders |
| Remaining | DE-04 should adopt one placeholder convention |
| Status | Open |

### DE-03-G053 — Tenant-state evidence is not an analytical baseline

| Field | Value |
| --- | --- |
| Severity | P2 |
| Current | `kinfield-tenant-state-1` supports simulator development |
| Remaining | Later evidence versioning and analytical reconciliation. Do not replace evidence-4 prematurely |
| Status | Deferred |

## DE-04 status updates

Opening remaining gaps: P0 5, P1 20, P2 18, P3 6, total 49. No newly discovered gaps. No severity changes.

### DE-01-G004 — Shared engine cannot inventory a tenant

| Field | Value |
| --- | --- |
| Original severity | P0 |
| Implementation | Catalog-driven discovery and fan-out without predefined resource identifiers |
| Files | `ingest.py`, `source-catalog-2.json` |
| Validation | Scenarios A and C, `test_core_discovery_and_fanout_use_api_identifiers` |
| Remaining | Live tenant inventory |
| Status | Validated and resolved for local catalog-driven demonstration |

### DE-01-G011 — No per-endpoint rate limiting

| Field | Value |
| --- | --- |
| Original severity | P1 |
| Implementation | Local sliding-window limiter keyed by catalog policy, with shared cooldown |
| Files | `rate_limit.py`, `config/rate-limits.json` |
| Validation | Rate-limiter test and scenario I |
| Remaining | Distributed multi-worker coordination |
| Status | Validated and resolved for local execution |

### DE-01-G012 — Scanner is full-scan only

| Field | Value |
| --- | --- |
| Original severity | P1 |
| Implementation | Incremental modified-workspace discovery and scanner resume |
| Files | `ingest.py` |
| Validation | Scenario D and scenario G |
| Remaining | Live scanner behavior |
| Status | Validated and resolved for simulated incremental scanning |

### DE-01-G020 — Orchestration is a CLI replay script

| Field | Value |
| --- | --- |
| Original severity | P1 |
| Implementation | Catalog-driven planner and execution engine with isolation, resume, and retry |
| Files | `ingest.py`, `cli.py` |
| Validation | Scenarios A, J, F, and H |
| Remaining | Persistent scheduler and monitoring remain DE-08 |
| Status | Validated and resolved for local ingestion orchestration |

### DE-01-G023 — Graph groups and memberships are absent

| Field | Value |
| --- | --- |
| Original severity | P1 |
| Implementation | Catalog-driven group, direct-member, and transitive-member acquisition |
| Files | `ingest.py`, `source-catalog-2.json` |
| Validation | Scenario C |
| Remaining | Graph v1.0 still omits service principals from direct members |
| Status | Validated and resolved for simulated acquisition |

### DE-02-G049 — Source contract catalog is not yet the executable registry

| Field | Value |
| --- | --- |
| Original severity | P2 |
| Implementation | `source-catalog-2` is the active registry for new ingestion runs |
| Files | `catalog_execution.py`, `source-catalog-2.json` |
| Validation | Catalog validation and scenario P |
| Remaining | Historical replay still uses the frozen legacy registry |
| Status | Validated and resolved for new ingestion |

### DE-03-G052 — Catalog and registry path placeholders differ

| Field | Value |
| --- | --- |
| Original severity | P2 |
| Implementation | Catalog-2 uses one camelCase placeholder convention |
| Files | `source-catalog-2.json`, `tools/emit_source_catalog_2.py` |
| Validation | Catalog-2 validation rejects snake_case placeholders |
| Remaining | Legacy registry keeps historical names for evidence-4 replay |
| Status | Validated and resolved for the executable catalog |

### DE-03-G053 — Tenant-state evidence is not an analytical baseline

| Field | Value |
| --- | --- |
| Original severity | P2 |
| Treatment | Distinguished historical analytical evidence, new tenant-state ingestion evidence, and future canonical analytical evidence |
| Remaining | Do not promote tenant-state evidence before DE-05 through DE-07 validation |
| Status | Deferred |

Critical path is now DE-04 complete, then DE-05 Bronze architecture. Live Microsoft validation remains open and is not closed by simulated or mock execution.

Remaining after DE-04: P0 4, P1 16, P2 16, P3 6, total 42.

## DE-04.1A new gaps

Existing unresolved gaps are retained. These identifiers record research findings only. They are not closed by documentation.

### DE-04.1A-G054 — DE-04 scanner omits documented detail flags

| Field | Value |
| --- | --- |
| Domain | Scanner acquisition |
| Type | Missing capability |
| Current | `IngestionEngine` submits `getInfo` with an empty query. Catalog-2 has no executable scan-query fields. Legacy `sources.json` still requests datasource details and artifact users |
| Target | Approved scanner flags requested, preserved, and simulated |
| Evidence | `ingest.py` `_execute_scanner`; `source-catalog-2.json` `powerbi.workspace_scanner`; `sources.json` `scan_query` |
| Impact | Tables, columns, measures, expressions, lineage, datasources, and artifact users are not reliably acquired by catalog-driven ingestion |
| Remediation | DE-04.1B after D-04.1A-01 approval |
| Priority | P0 |
| Status | Closed. Catalog-driven scans send the five documented flags, and scenario validation confirmed the request parameters |

### DE-04.1A-G055 — Scanner simulator lacks nested metadata and flag fidelity

| Field | Value |
| --- | --- |
| Domain | Simulator |
| Type | Missing capability |
| Current | Stateful simulator ignores scan flags and emits shallow inventory |
| Target | Flag-dependent nested scanner responses, including incompleteness fields |
| Evidence | `endpoint_simulator.py` `_scan_submit` and `_scan_result` |
| Impact | Demonstration cannot validate detailed metadata acquisition |
| Remediation | DE-04.1B simulator work |
| Priority | P0 |
| Status | Closed. The simulator reads scan query flags and returns nested fictional metadata, including incompleteness cases |

### DE-04.1A-G056 — Report pages, visuals, and definitions are not acquired

| Field | Value |
| --- | --- |
| Domain | Report metadata |
| Type | Missing capability |
| Current | Report definition acquisition is implemented as optional `fabric.report_definition`. Get Pages remains unimplemented |
| Target | Optional definition acquisition after approval |
| Evidence | Catalog-2 source list; interface assessment |
| Impact | Page and visual intelligence cannot be supported |
| Remediation | DE-04.1C after approval |
| Priority | P1 |
| Status | Closed for acquisition and preservation. Page and visual Silver standardization remains DE-06. Get Pages remains unimplemented |

### DE-04.1A-G057 — Semantic model definitions and advanced model objects are not acquired

| Field | Value |
| --- | --- |
| Domain | Semantic model metadata |
| Type | Missing capability |
| Current | Optional TMDL and TMSL definition acquisition is implemented and disabled by default. XMLA remains unimplemented |
| Target | Optional TMDL or TMSL preservation; XMLA remains optional |
| Evidence | Catalog-2 source `fabric.semantic_model_definition` and DE-04.1D validation |
| Impact | Definition metadata is available when the capability is enabled and the model is accessible. XMLA runtime statistics remain unavailable |
| Remediation | DE-04.1D acquisition complete. XMLA remains a separate decision |
| Priority | P1 |
| Status | Closed for definition acquisition and original evidence preservation. Silver standardization remains DE-06 |

### DE-04.1A-G058 — Scanner relationship schema is undocumented

| Field | Value |
| --- | --- |
| Domain | Relationships |
| Type | Documentation uncertainty |
| Current | GetScanResult sample includes `relationships`, but the API definitions do not describe a Relationship object |
| Target | Confirmed scanner relationship properties or explicit reliance on definitions and XMLA |
| Evidence | GetScanResult documentation accessed 29 December 2026 |
| Impact | Relationship completeness cannot be claimed from scanner alone |
| Remediation | Later live validation or definition acquisition |
| Priority | P1 |
| Status | Open |

### DE-04.1A-G059 — Get Pages service principal support is unresolved

| Field | Value |
| --- | --- |
| Domain | Authentication |
| Type | Documentation uncertainty |
| Current | Get Pages In Group documents service principal profiles, not regular service principals |
| Target | Documented or live-validated unattended classification |
| Evidence | Get Pages In Group API page |
| Impact | Page listing cannot be treated as a core unattended source |
| Remediation | Documentation follow-up and later live validation |
| Priority | P1 |
| Status | Open |

### DE-04.1A-G060 — Definition APIs require write permission

| Field | Value |
| --- | --- |
| Domain | Access |
| Type | Permission or access limitation |
| Current | Get Report Definition and Get Semantic Model Definition require read and write permissions |
| Target | Optional acquisition with explicit restricted outcomes |
| Evidence | Fabric definition API pages |
| Impact | Least-privilege read-only identities cannot retrieve definitions |
| Remediation | Keep definitions optional; report coverage |
| Priority | P1 |
| Status | Open |

### DE-04.1A-G061 — Silver does not standardize nested scanner metadata

| Field | Value |
| --- | --- |
| Domain | Silver |
| Type | Metadata preserved but not standardized |
| Current | Silver projects inventory fields from scanner results |
| Target | Later Silver support for nested metadata after Bronze preservation |
| Evidence | `silver/build.py` |
| Impact | Even if scanner later returns schema, current Silver will not expose it |
| Remediation | DE-06 after acquisition and Bronze work |
| Priority | P1 |
| Status | Open |

### DE-04.1A-G062 — Field, visual, and page consumption evidence is unsupported

| Field | Value |
| --- | --- |
| Domain | Usage |
| Type | Unsupported acquisition interface |
| Current | Reviewed activity events document report-level operations, not field or visual consumption |
| Target | Keep unused-field conclusions from treating missing references as proof |
| Evidence | Activity Events API page |
| Impact | Potentially unused field analysis cannot claim consumption evidence |
| Remediation | Preserve the limitation |
| Priority | P2 |
| Status | Open |

### DE-04.1A-G063 — XMLA is not an HTTP acquisition source

| Field | Value |
| --- | --- |
| Domain | XMLA |
| Type | Architectural limitation |
| Current | No XMLA adapter |
| Target | Optional separately deployable adapter if approved |
| Evidence | XMLA and DMV documentation |
| Impact | Advanced model enrichment is unavailable |
| Remediation | DE-04.1D or later adapter phase |
| Priority | P2 |
| Status | Open |

### DE-04.1A-G064 — Domain inventory is not cataloged

| Field | Value |
| --- | --- |
| Domain | Tenant platform |
| Type | Source not cataloged |
| Current | Workspace `domainId` is acquired; domain inventory is not |
| Target | Optional Fabric admin domains source after approval |
| Evidence | Fabric Admin List Domains |
| Impact | Domain names and hierarchy are unavailable |
| Remediation | DE-04.1E if approved |
| Priority | P2 |
| Status | Open |

### DE-04.1A-G065 — Git integration metadata remains unresolved

| Field | Value |
| --- | --- |
| Domain | Workspace |
| Type | Documentation uncertainty |
| Current | No confirmed Git API assessment in this phase |
| Target | Documented source or explicit deferral |
| Evidence | Matrix attribute `workspace.git.connection` |
| Impact | Git governance metadata is unavailable |
| Remediation | Later research |
| Priority | P3 |
| Status | Open |

### DE-04.1A-G066 — Paginated report definition documentation was not retrieved

| Field | Value |
| --- | --- |
| Domain | Reports |
| Type | Documentation uncertainty |
| Current | Dedicated paginated report definition page returned 404 during research |
| Target | Confirmed definition contract |
| Evidence | Research fetch on 29 December 2026 |
| Impact | Paginated report structure acquisition remains unresolved |
| Remediation | Later documentation follow-up |
| Priority | P3 |
| Status | Open |

### DE-04.1A-G067 — Scanner flag defaults are undocumented

| Field | Value |
| --- | --- |
| Domain | Scanner acquisition |
| Type | Documentation uncertainty |
| Current | PostWorkspaceInfo documents optional flags but not omitted-flag defaults |
| Target | Live validation of omitted-flag behavior |
| Evidence | PostWorkspaceInfo API page |
| Impact | Current empty-query DE-04 scans cannot be assumed to return datasource or user metadata |
| Remediation | Later live validation |
| Priority | P1 |
| Status | Open |

Remaining after DE-04.1A: P0 6, P1 23, P2 19, P3 8, total 56. Live Microsoft validation remains open.

## DE-04.1C notes

G056 is closed only for report definition acquisition and original evidence preservation. G057 is closed only for semantic model definition acquisition and original evidence preservation. G058 remains open because the Scanner relationship schema is still undocumented. Model definitions provide another relationship source and do not close G058. G059, G060, G066, G043, XMLA, field consumption, live tenant validation, and final Bronze and Silver architecture remain open.

## DE-04.1E notes

The omitted semantic model format discrepancy and the definition-polling rate-limit discrepancy are closed by implementation and validation. XMLA is approved as optional future enrichment and remains unimplemented. Remaining gaps do not block DE-05. Get Pages unattended authentication, undocumented Scanner relationship schema, field-consumption telemetry, other Fabric artifact definitions, live tenant validation, restricted evidence storage, final Bronze architecture, final Silver architecture, production definition parsing, production dependency resolution, historical model object identity, comprehensive test isolation, and remaining acquisition contract uncertainty stay open with later phase assignments.

## DE-05 notes

Closed or locally resolved by implementation and validation:

- DE-01-G010 request metadata is stored on versioned observations. Legacy Silver still reconstructs request text from logs until DE-06 consumes the Bronze reader.
- DE-01-G019 storage abstraction exists as `EvidenceStore` with a local backend. Cloud adapters remain unimplemented.
- Restricted original payloads are stored separately from sanitized inspection and repository samples. Enterprise encryption, RBAC, retention, and audit remain open.

Remain open and do not block DE-06: live tenant validation, production definition parsing, production dependency resolution, G043 analytical test runtime coupling, G058 Scanner relationship schema, XMLA, Get Pages, field-consumption telemetry, comprehensive test isolation, and the intermittent `test_scanner_resume_polls_existing_job` failure.

No remaining Bronze correctness gap blocks DE-06 if Silver consumes observation contracts rather than physical paths.

## DE-06A notes

DE-06A designed the Silver architecture and contracts. Design completion does not close implementation gaps.

| Identifier | Description | Priority | Current status | Architectural resolution | Implementation phase | Acceptance condition | Remaining limitation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DE-01-G010 | Legacy Silver reconstructs request context | P1 | Closed for Silver v2 | Consume Bronze observation context | DE-06B | New Silver reads reader context without log reconstruction | Legacy pipeline remains |
| DE-01-G015 | Hardcoded Kinfield coverage window | P1 | Design completed. Implementation pending | Coverage from configuration and observations | DE-06E | Non-Kinfield window works | Legacy builder unchanged |
| DE-01-G016 | Activity classification lives in Gold | P1 | Design completed. Implementation pending | Silver classification tables | DE-06E | Taxonomy compatibility validated | Gold still classifies until cutover |
| DE-01-G029 | No explicit Silver schema enforcement | P2 | Closed for Silver v2 | Machine-readable contracts and explicit Parquet schemas | DE-06B | Schema validation on write | Legacy Silver writer unchanged |
| DE-01-G030 | Group membership incomplete | P2 | Closed for Silver v2 standardization | Directory and membership tables | DE-06B | Membership observations standardized | Graph v1.0 service principal membership limits remain |
| DE-04.1A-G061 | Nested scanner metadata not standardized | P1 | Design completed. Implementation pending | Structural Silver tables | DE-06C | Scanner schema objects standardized | Parser limits remain |
| DE-04.1A-G058 | Scanner relationship schema undocumented | P1 | Partially resolved | Prefer definition relationships; preserve Scanner evidence | DE-06D | Conflicts preserved | Scanner schema still undocumented |
| DE-06A-G068 | Native definition parsing unimplemented | P1 | Design completed. Implementation pending | Format-aware parser architecture | DE-06C | Parser outcomes independently validated | TMDL and DAX subsets remain limited |
| DE-06A-G069 | Cross-workspace bindings not standardized | P1 | Closed for Silver v2 | Preserve `dataset_id` and `dataset_workspace_id` | DE-06D | Cross-workspace binding resolved | Binding completeness depends on acquisition |
| DE-06A-G070 | Sensitive expressions not separated in Silver | P1 | Design completed. Implementation pending | Restricted expression and data-source tables | DE-06C | Restricted tables isolated | Enterprise access control unimplemented |
| DE-06A-G071 | Silver repository samples unpublished | P2 | Closed for DE-06B tables | Related-key CSV publication | DE-06B onward | Actual transformed samples committed | Later-phase tables unpublished |
| DE-06A-G072 | Incremental Silver processing unimplemented | P2 | Partially resolved | Separate Silver checkpoints and rebuild rules | DE-06F | Idempotent incremental runs | Scale unmeasured. Incremental reuse was not faster on this baseline |

## DE-06B notes

DE-06B implemented Silver v2 foundation tables for inventory, directory identity, and access. Closed or locally resolved: G010 for Silver v2, G029 for Silver v2, G030 for Silver v2 membership standardization, and G071 for implemented DE-06B samples.

Remain open: G061, G068, G069, G070, G072 scale measurement, live tenant validation, XMLA, Get Pages, enterprise security, Gold cutover, and the intermittent `test_scanner_resume_polls_existing_job` failure.

## DE-06B.1 notes

DE-06B.1 independently validated the 21 implemented tables and 35 implemented metadata attributes, executed previously unexecuted rename, late-arrival, unauthorized-membership, and complete-empty scenarios, and corrected completeness-status, tag extraction, identity-order, quality-provenance, and current-view defects.

Closed or locally resolved for DE-06B.1: historical fixture coverage, independent table and attribute validation, incremental versus full rebuild comparison, and interrupted transformation recovery on the local runtime.

Remain open: G061, G068, G069, G070, G072 scale measurement, live tenant validation, XMLA, Get Pages, enterprise security, Gold cutover, and the intermittent `test_scanner_resume_polls_existing_job` failure.

## DE-06C notes

DE-06C implemented the 29 approved structural tables, native definition parsers, restricted expression storage, and fictional structural samples.

Closed or locally resolved for DE-06C: G061 for Scanner schema standardization, G068 for native definition parsing to the documented subset, and G070 for restricted expression and data-source isolation.

Remain open: G058 undocumented Scanner relationship schema, G072 scale measurement, live tenant validation, XMLA, Get Pages, field consumption, comprehensive dependency extraction, enterprise security, Gold cutover, and the intermittent `test_scanner_resume_polls_existing_job` failure.

## DE-06D notes

DE-06D implemented the six approved relationship tables, durable timing sidecar formalization, cross-format identity reconciliation, and fictional lineage samples.

Closed or locally resolved for DE-06D: G069 cross-workspace binding resolution.

Partially resolved: G058 Scanner relationship schema remains undocumented; definition relationships are preferred and Scanner evidence is preserved.

Remain open: G058, G072 scale measurement, live tenant validation, XMLA, Get Pages, field consumption, comprehensive DAX and M parsing, enterprise security, Gold cutover, and the intermittent `test_scanner_resume_polls_existing_job` failure.

## DE-06E notes

DE-06E implemented the 28 approved operational tables, migrated the shared activity taxonomy into Silver, and published fictional operational samples.

Closed or locally resolved for DE-06E: reusable Silver activity classification, operational completeness states, and supported unattended license-assignment standardization.

Partially resolved: gateway inventory remains unavailable on the metadata baseline; incident status history is retained on completeness records because the approved incident contract has no status column.

Remain open: DE-06F integration, Gold cutover, licensing KPI compatibility, G058, G072, live tenant validation, XMLA, Get Pages, field consumption, comprehensive DAX and M parsing, enterprise security, and the intermittent `test_scanner_resume_polls_existing_job` failure.

## DE-06F notes

DE-06F finalized the Silver architecture, processed the full historical analytical evidence through Silver v2, and published isolated fictional samples.

Closed or locally resolved for DE-06F: relational temporal evidence, incident observation history, capacity measurement semantics, supported service-plan structures, historical attribution using effective and observation time, and `legacy_silver_compat_map`.

Remain open: DE-07 Gold cutover, D-07-LIC-01, G058, G072 scale measurement, live tenant validation, XMLA, Get Pages, field consumption, comprehensive DAX and M parsing, enterprise security, and the intermittent `test_scanner_resume_polls_existing_job` failure.

## DE-07A notes

DE-07A designed the proposed Gold architecture and audited actual Silver v2 attributes. Architecture documentation does not close engineering gaps.

New material defects:

- DE-07A-G073: Silver v2 dropped Gold-critical supplementary attributes that remain in Bronze, including ownership status, lifecycle timestamps, freshness flags, typed exceptions, approved-admin workspace scope, workload capacity placement, and expenditure period end. Closed in DE-07A.1 after independent Bronze-to-Silver validation of the restored attributes.

Carry-forward gaps remain open and are assigned as follows:

| Gap | Assignment |
| --- | --- |
| Changed schema-version validation | DE-09 |
| Changed parser-version validation | DE-09 |
| Changed taxonomy-version validation | DE-09 |
| Changed temporal-contract-version validation | DE-09 |
| Invalid manifest recovery | DE-09 |
| Corrupt Bronze payload handling | DE-09 |
| Intermittent Scanner resume failure | DE-09 |
| DuckDB initialization and query performance | DE-10 |
| Historical observation enumeration performance | DE-10 |
| Enterprise-scale transformation performance | DE-10 |
| Legacy dual-write retirement | DE-11 |
| Unsupported acquisition interfaces | DE-11 |
| Restricted metadata controls | DE-11 |
| Incomplete structural parser coverage | DE-11 |

## DE-07B.1 notes

DE-07B.1 completed targeted validation and contract hardening of the existing Gold v2 foundation. Official assessments remain on legacy Gold. No new authoritative baseline was promoted.

Closed where independently demonstrated:

- Historical access selection now requires assessment-date confirmed evidence for official KPI eligibility.
- Last-known access state is retained separately from assessment-confirmed access state.
- KPI contract discrepancies for 36-hour daily freshness, eight-day weekly freshness, and more-than-five-user access were reconciled to the verified Kinfield contracts without changing thresholds.
- Historical attribute backfilling is source-aware. Complete later collections do not resurrect removed assignments.
- Exact inactivity is independent from official unused-content eligibility.
- The 13 previously partially validated DE-07B scenarios and the empty personal-workspace scenario were executed against isolated fictional evidence and passed.
- Repository verification established DE-07B commit `401af2c00caf04ee07040912df2cbf83defbb7c6` as the DE-07B.1 starting implementation baseline.

Remain deferred, not closed:

- Attribution storage amplification and historical query performance remain DE-10 investigations.
- Historical `fabric.items` payloads omit `workspaceId` and `datasetId`. Gold uses source-aware selection rather than a Silver redesign.
- Silver `workspace_role_assignment` does not preserve assignment effective dates. Older complete snapshots remain last-known unless an assessment-date extract confirms state.

Remain open: remaining unresolved `ExportReport` model attribution, unverified non-`ViewReport` identifier semantics, historical employment observation limitations, missing CU-seconds, historical service plan limitations, incomplete structural parser coverage, changed contract-version validation, invalid manifest recovery, corrupt Bronze payload handling, intermittent Scanner resume failure, enterprise-scale performance, Spark and Delta adaptation, enterprise security controls, and legacy dual-write retirement.

## DE-07B notes

DE-07B implemented the shared Gold v2 foundation, Inventory Hygiene, Governance & Security, and candidate KPI dispositions. Official assessments remain on legacy Gold. No new authoritative baseline was promoted.

Closed only where independently demonstrated: none of the carry-forward acquisition, employment, CU-seconds, service-plan, XMLA, Get Pages, field-consumption, parser-coverage, enterprise-scale, Spark/Delta, enterprise-security, or dual-write gaps.

Remain open: remaining unresolved `ExportReport` model attribution, unverified non-`ViewReport` identifier semantics, historical employment observation limitations, missing CU-seconds, historical service plan limitations, incomplete structural parser coverage, changed contract-version validation, invalid manifest recovery, corrupt Bronze payload handling, intermittent Scanner resume failure, enterprise-scale performance, Spark and Delta adaptation, enterprise security controls, and legacy dual-write retirement.

## DE-07A.1 notes

DE-07A.1 restored the dropped supplementary attributes and implemented verified `ViewReport` event-level attribution. Closed: DE-07A-G073 and D-07-LIC-01.

Remain open: DE-07B through DE-07F, G058, G072, live tenant validation, XMLA, Get Pages, field consumption, comprehensive DAX and M parsing, enterprise security, unsupported acquisition interfaces, missing CU-seconds, historical service plan limitations, missing independent employment observations, unverified non-`ViewReport` event identifier semantics, genuine historical source conflicts, incomplete structural parser coverage, and the intermittent Scanner resume failure.

## Defects versus preferences

Actual defects: G008, G009, G043, G044.

Missing capabilities required for transfer: G001, G002, G005, G006, G007, G010, G014, G019, G022, G024. G004, G011, G020, and G023 are locally resolved for catalog-driven demonstration and remain unproven against a live tenant.

Architectural limitations that block the stated demonstration or reuse goals: G003, G013, G015, G016, G017, G018.

Preferences that should not drive a rewrite by themselves: G039, G040, G041, G042.
