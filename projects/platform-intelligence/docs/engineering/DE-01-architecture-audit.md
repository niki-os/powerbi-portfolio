# DE-01 architecture audit

Audit date: 29 December 2026.  
Branch: `feature/platform-intelligence`.  
HEAD: `438e578b502a259618787f12241e5b65162293dd` — Measure content inactivity from classified consumption and version Kinfield evidence-4.

This document is the current-state audit. Endpoint contracts are in [api-source-contract-register.md](api-source-contract-register.md). Simulator fidelity is in [api-simulator-fidelity-assessment.md](api-simulator-fidelity-assessment.md). Target design, decisions, gaps, roadmap, transferability, and showcase planning are in the companion documents in this directory.

This phase did not implement, refactor, rebuild Bronze/Silver/Gold, change KPI definitions, change scoring, modify the semantic model or report, resume Prompt 28H, or publish anything.

## 1. Repository state

| Item | Finding |
| --- | --- |
| Branch | `feature/platform-intelligence` |
| HEAD | `438e578b502a259618787f12241e5b65162293dd` |
| Tracking | Ahead of `origin/feature/platform-intelligence` by 3 commits |
| Recent commits | `129a7bf` Inventory Hygiene diagnostic facts. `49cc955` Inventory Hygiene validation and evidence lifecycle. `438e578` Prompt 28G.2 inactivity and `kinfield-evidence-4` |
| Engineering source | `src/`, `config/`, `generation/`, `tests/`, and `fixtures/` were clean at audit time |
| Unrelated dirty work | Report, semantic model, trading, executive-sales, and validation expected-contract files remain uncommitted. Those files were not modified by this audit. `validation/expected_scoring.json` and `validation/expected_analytics.json` currently differ from HEAD |
| Prompt 28G.2 | Complete on HEAD. Validation notes record 94 pytest passes, independent unused recomputation, and original versus restated August assessments |
| Prompt 28H | Uncommitted report and diagnostic work exists in the working tree. Report development remains suspended |
| README drift | `README.md` still says report pages are not authored. The working tree contains report pages. That statement is stale relative to later report work |

No maturity percentage is assigned. The framework is a working local demonstration pipeline with independent analytical validators. It is not an enterprise-transferable ingestion platform.

## 2. Honest validation claims

| Class | What is true now |
| --- | --- |
| Implemented | Local fixture ingestion, Bronze persistence, Silver/Gold rebuild, scoring, export, and CLI commands |
| Independently validated | KPI actuals, scoring, Inventory Hygiene diagnostics, and content inactivity, using validators that do not import the production calculation modules |
| Simulated integration | Extractors call in-process transports that return fixture JSON. This is not HTTP and not a live tenant |
| Designed but unimplemented | Authenticated HTTP transport, service principal auth, tenant-state simulator, shared fan-out, storage providers |
| Requires live tenant validation | Token audiences, tenant settings, real throttling, scanner timing, activity retention, Graph membership, gateway scope, refresh permissions |
| Production scalability | Unmeasured. Kinfield is a small fictional tenant. Enterprise volumes are design targets only |

The framework must not be described as production-validated or live-connected.

## 3. Current-state implementation inventory

### 3.1 Source and ingestion configuration

| Component | Purpose | Files | Status | Disposition |
| --- | --- | --- | --- | --- |
| Source registry | Declare 27 sources, strategies, paths, and limitations | `config/sources.json` | Implemented for smoke and Kinfield | Enhance |
| Ingestion settings | Retry, scanner polls, overlap, smoke window | `config/ingestion.json` | Demonstration-only | Enhance |
| Demonstration settings | Seeds, date range, activity targets | `config/demonstration.json` | Implemented | Retain |
| Analytics settings | Assessment dates, evidence window, KPI policy inputs | `config/analytics.json` | Implemented, Kinfield-specific | Enhance |
| Activity classification | Operation taxonomy `kinfield-activity-ops-1` | `config/activity-operations.json` | Implemented | Retain mapping, move application |
| Scoring policy | `kinfield-score-1` | `config/scoring/kinfield-score-1.json` | Implemented | Retain definitions |

`config/sources.json` smoke entries hardcode demonstration GUIDs such as `aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa`. That is acceptable for smoke tests. It is not tenant discovery.

### 3.2 Python packages

Ingestion uses the standard library. Analytics optionally uses PyArrow and DuckDB. `pyproject.toml` declares no runtime dependency.

| Module | Purpose | Status | Disposition |
| --- | --- | --- | --- |
| `config.py` | Load and validate JSON | Implemented | Retain |
| `models.py` | Request, response, result types | Implemented. `ApiRequest` has no headers | Enhance |
| `simulator.py` | Smoke fixture transport and faults | Implemented fixture replay | Replace as primary simulator |
| `kinfield_transport.py` | Historical fixture transport | Implemented fixture replay | Replace as primary simulator |
| `extract.py` | Snapshot, daily activity, scanner | Implemented | Retain and enhance |
| `retry.py` | 429/5xx retry and `Retry-After` | Implemented | Retain and enhance |
| `runner.py` | Execute source, manifest, checkpoint | Implemented. `execute_many` always uses smoke transport | Enhance |
| `replay.py` | Kinfield historical driver and fan-out | Implemented | Refactor fan-out into shared engine |
| `bronze.py` | Atomic local writes and checksums | Implemented | Enhance with storage contract |
| `bronze_reader.py` | Manifest-driven trusted extracts | Implemented. Request URL recovered from logs | Enhance |
| `checkpoints.py` | Logical commits and watermarks | Implemented | Retain and enhance |
| `logbook.py` | JSONL logs labeled simulator | Implemented | Enhance origin labeling |
| `supplementary.py` | Local file intake | Implemented | Retain |
| `cli.py` | Local commands | Implemented | Enhance |
| `silver/build.py` | Bronze to Silver | Implemented | Enhance / partial refactor |
| `gold/build.py` | Silver to Gold | Implemented | Enhance |
| `gold/kpis.py` | 22 KPI actuals | Implemented | Retain definitions |
| `gold/consumption.py` | Activity classification and attribution | Implemented in Gold | Move application after approval |
| `gold/inventory_diagnostics.py` | Inventory Hygiene facts | Implemented | Retain definitions |
| `scoring/*` | Assessment and scoring application | Implemented, writes into Gold | Retain logic, split publication after approval |
| `analytics/pipeline.py` | Rebuild Silver and Gold | Implemented | Retain |
| `generation/*` | Kinfield evidence generator | Implemented, writes API-shaped files | Refactor to tenant state after approval |

### 3.3 Tests, validation, documentation, packaging

| Area | Evidence | Status | Disposition |
| --- | --- | --- | --- |
| Unit tests | `tests/unit/test_config.py`, `test_extraction.py`, `test_retry.py`, `test_supplementary.py` | Implemented | Enhance |
| Integration tests | `tests/integration/test_smoke.py`, `test_kinfield.py` | Implemented against fixtures | Enhance |
| Analytics tests | `tests/analytics/*` | Implemented | Retain |
| Scoring tests | `tests/scoring/test_scoring.py` | Implemented | Retain |
| Independent validators | `validation/validate_analytics.py`, `validate_inventory_hygiene.py`, `validate_scoring.py`, `validate_evidence.py` | Implemented | Retain |
| Provenance | `PROVENANCE.md` | Present. Documentation dates in that file are 17 December 2026 | Retain and update later |
| Architecture docs | `docs/architecture.md`, `docs/ingestion-contracts.md`, `docs/source-catalog.md` | Present. `docs/architecture.md` correctly states authenticated HTTP is not implemented | Retain as current-state docs |
| Packaging | `pyproject.toml`, editable install | Local only | Enhance |

### 3.4 Demonstration-specific assumptions

- Smoke and Kinfield fixtures, not live APIs.
- Replay clock fixed at `2026-12-16T00:00:00Z` in `replay.py`.
- Evidence window 1 April 2026 through 15 December 2026.
- Silver coverage walk hardcoded to those dates.
- Gold `DimOrganization` is Kinfield with demonstration dollars.
- Scanner poll interval is 0 seconds.
- Retry base delay is 0 seconds.
- Supplementary files are original demonstration contracts.

## 4. API source coverage

Configured API sources:

| Family | Sources |
| --- | --- |
| Power BI REST | `powerbi.modified_workspaces`, `powerbi.workspace_scanner`, `powerbi.activity_events`, `powerbi.refresh_history`, `powerbi.capacities`, `powerbi.workspace_access`, `powerbi.gateways` |
| Fabric REST | `fabric.admin_workspaces`, `fabric.items` |
| Microsoft Graph | `graph.users`, `graph.license_details`, `graph.subscribed_skus` |
| Supplementary | 15 original demonstration sources, including ownership, permissions, lifecycle, incidents, gateway availability, capacity performance, expenditure, and policy files |

Documentation was reviewed on 29 December 2026. URLs, methods, pagination, throttling, permissions, and uncertainties are recorded in the contract register.

Foundation coverage is useful for a demonstration scorecard. It is not yet a complete enterprise collection set. Essential gaps include:

- Graph groups and memberships
- Service-principal-compatible license assignment
- Tenant refresh inventory that does not require dataset Write
- Tenant Fabric item inventory that does not require joining every workspace
- Gateway inventory under the intended authentication model

High-value unused APIs include Admin GetGroupsAsAdmin, GetDatasetsAsAdmin, GetReportsAsAdmin, GetDatasourcesAsAdmin, and item-user admin APIs. Capacity utilization is not returned by Get Capacities As Admin. Current utilization evidence is supplementary.

Supplementary sources are not native API output. Ownership, incidents, gateway intervals, capacity hours, and expenditure remain organization-specific or external evidence unless a documented API is later adopted.

## 5. Simulator fidelity

The current simulator is fixture replay. `KinfieldTransport._kinfield` loads prebuilt JSON by path and `observation_at`. Scanner submit ignores the request body and returns the day's prebuilt scan id. Scan result returns the full snapshot, not the submitted workspace subset.

The extractor is more faithful than the simulator. `extract.run_scanner` discovers workspaces, submits batches of 100, polls, and reads the result only after `Succeeded`. Activity extraction issues one UTC day per request and follows `continuationUri`. Fabric and Graph pagination are implemented in the extractor.

The demonstration path does not write generated data directly to Bronze. Replay calls `execute_source`. The architectural gap is that the generator already decided response shape, paging, and scan ids. The simulator does not project tenant state through documented contracts.

Activity pages include `lastResultSet`. The reviewed Activity Events response definition lists `activityEventEntities`, `continuationToken`, and `continuationUri`. It does not list `lastResultSet`. Kinfield generation still writes that field in `generation/activity.py`.

Recommended simulator architecture: fictional tenant state, in-process contract simulator as the default, optional loopback HTTP adapter, small fixtures for unit tests, and a separate fault-injection profile. Details are in the fidelity assessment.

## 6. Demonstration evidence architecture

Current path:

```text
generation/generate_evidence.py
  -> fixtures/kinfield/api/*.json
  -> KinfieldTransport
  -> extractors
  -> Bronze
```

Target path:

```text
fictional tenant state
  -> contract-faithful API simulator
  -> shared ingestion engine
  -> Bronze
  -> Silver
  -> Gold
```

Bypasses and couplings:

| Pathway | Present | Evidence |
| --- | --- | --- |
| Direct Bronze writes of generated data | No on the canonical path | Replay uses `execute_source` |
| Fan-out only in Kinfield replay | Yes | `replay.py` iterates workspaces, import models, and license users |
| Authentication bypass | Yes | No auth layer exists |
| Hardcoded Kinfield dates in Silver | Yes | `silver/build.py` lines 350-354 |
| Undocumented convenience attributes | Yes | `lastResultSet` |
| Undated licenses | Yes | `KinfieldTransport` reads `api/licenses.json` without `observation_at` |

`kinfield-evidence-4` remains the canonical demonstration evidence. A simulator redesign should create a new evidence version rather than rewrite evidence-4 in place. That requires user approval.

## 7. Transport and authentication

There is a useful `send(request) -> response` boundary. There is no HTTP client, no Authorization header, and no token provider. A search of `src/platform_intelligence/` found no MSAL, Azure Identity, `requests`, or `httpx` usage. `simulator.py` imports `urllib.parse` only to read query strings.

`ApiRequest` stores method, URL, query, body, and source id. It does not store headers. `ApiResponse.simulated` defaults to `True`.

Power BI, Fabric, and Graph use different token audiences. One token must not be assumed valid across families. Demonstration mode must keep a simulated auth provider so 401 and 403 can be tested without credentials.

Recommended approach: keep `send`, add an in-process simulator, add an HTTP transport tested against mocks, and keep authentication independent of extractors. A mandatory local HTTP server is not required for ordinary demonstration runs.

## 8. Ingestion framework

Strengths:

- Source registry and named strategies
- Snapshot pagination, daily activity incrementality, and scanner workflow
- Retry, backoff, and `Retry-After` capping
- Checkpoints that do not advance on partial extraction
- Logical duplicate detection for identical reruns
- Supplementary schema validation and quarantine

Limitations:

- `runner.execute_many` always constructs `SimulatedTransport` against smoke fixtures
- Shared CLI cannot inventory a tenant because fan-out lives in `replay.py`
- Scanner discovery calls modified workspaces with no `modifiedSince`
- No proactive rate limiting
- 401 and 403 are permanent failures with no token refresh
- No request timeout class
- Persistence and logs hardcode `origin: simulator`

Adding a new source currently requires a registry entry and, if the strategy is new, extractor and simulator changes. Parameterized sources also require replay or caller-supplied GUIDs. That is not yet configuration-driven tenant discovery.

## 9. Bronze

Bronze stores original response bytes, SHA-256 checksums, sidecars, manifests, and logical commits. Writes use a temporary file and `os.replace`. Failed attempts are retained. Incomplete runs do not advance watermarks.

Gaps:

- Sidecars omit request method, URL, query, and body
- `bronze_reader._request_for` recovers the request from JSONL logs
- Origin is hardcoded as simulator
- Storage is local filesystem only
- No compression, retention, or partitioning policy
- Checkpoint files are not checksummed

Bronze can reproduce payloads from retained files. Silver identity currently depends on logs remaining available. That is not a fully self-contained raw evidence layer.

## 10. Silver

Silver normalizes committed Bronze extracts into snapshot, event, relationship, supplementary, coverage, quarantine, and ingestion-execution tables. It supports historical snapshots and activity events. It is closer to a reusable operational layer than a pure KPI staging area, but several structures remain Kinfield- or scorecard-oriented.

Defects and limitations:

- `GROUP_RE` looks for `/groups/{uuid}`. Fabric item URLs use `/workspaces/{uuid}/items`, so `fabric_item_snapshot.workspace_id` falls back to `folderId`
- Activity coverage dates are hardcoded
- Group membership is absent
- Activity classification is applied in Gold, not Silver
- Parquet types are inferred from row values
- Licenses are undated

Prompt 28G.2 correctly separated consumption from maintenance. That classification belongs in a reusable operational layer if later consumers should not import Gold diagnostic modules. The mapping file can stay. The application layer is an approval item.

Silver can support future inventory, governance, and adoption consumers after identity, coverage, membership, and classification placement are corrected. Current KPI consumers already read Silver successfully for the demonstration tenant.

## 11. Gold

Gold currently publishes dimensions, facts, bridges, KPI actuals, evidence coverage, Inventory Hygiene diagnostics, and later scoring outputs. `gold/build.py` filters `DimWorkspace`, `DimContent`, and related dimensions to the last assessment date. Historical facts remain available for several tables, and Inventory Hygiene already publishes assessment-relative diagnostics.

The 22 KPI actuals and `kinfield-score-1` should be preserved. Gold should be organized into Inventory, Governance, Semantic Model, Operational, Adoption, and Capacity/FinOps domains. Assessment and scoring should become a downstream application that consumes Gold actuals. That publication split requires approval and must not change scoring policy.

`gold/kpis.py` `Silver.__init__` loads Silver tables into memory. That is acceptable for Kinfield. It is not a measured enterprise execution strategy.

## 12. Historical processing and reproducibility

The demonstration already distinguishes event time, extraction time, assessment date, and evidence cutoff. Original and restated 31 August assessments are independently validated. Recovered 15 August activity creates a restatement rather than rewriting the original assessment.

Remaining risks:

- Gold last-snapshot dimensions can leak later names into historical joins
- Transformation version is not stored on every Silver/Gold output
- License history is undated
- Activity retention is not simulated as a live 28-day constraint
- Bronze request identity depends on logs
- Look-ahead is controlled for assessments, but current-state dimensions are not historical

A historical assessment can be reproduced from retained Kinfield evidence and configuration for the current demonstration. That claim does not extend to a redesigned simulator until a new evidence version is generated and revalidated.

## 13. Orchestration and observability

Execution is CLI-driven. `replay.py` walks snapshot dates sequentially. `execute_many` runs smoke sources sequentially. There are no independent source schedules, no pipeline health dataset, and no alerting integration.

Manifests already record status, completeness, pages, records, retries, throttles, and watermarks. Silver `ingestion_execution` exposes some of that evidence. Pipeline health should become its own dataset, independent of the platform scorecard.

A local runner is the recommended first orchestration step. Airflow, Fabric pipelines, or another platform should not be added for portfolio appearance.

## 14. Data quality and testing

The suite includes unit, smoke, Kinfield integration, analytics, scoring, and independent validators. Prompt 28G.2 validation recorded 94 pytest passes on 28 December 2026. Independent unused recomputation does not import Gold diagnostic functions.

This audit reran `python -m pytest -q` on 29 December 2026. Result: 92 passed, 2 failed, in 1780.97 seconds. The two failures were:

- `tests/analytics/test_inventory_hygiene.py::test_canonical_diagnostics_reconcile`, because `tests/analytics/conftest.py` defaults to `%TEMP%\kinfield-bronze-v2`, which is dated 21 December 2026 and predates `kinfield-evidence-4`. The same test passed against `%TEMP%\kinfield-bronze-28g2`.
- `tests/test_powerbi_export.py::test_scoring_configuration_export_and_precision`, because the working tree copy of `validation/expected_scoring.json` currently records December official platform score `72.07345046144953`, while HEAD and `sample-data/FactAssessmentPlatform.csv` record `71.64272297979521`. `validate_scoring.py` rewrites that expected-contract file.

HEAD engineering source was not changed by this audit. The default full-suite result is therefore not a clean HEAD measurement. It does show that analytical tests depend on a machine-local Bronze runtime and that expected-contract files can drift in a dirty working tree.

Existing tests establish useful demonstration correctness when the matching Bronze runtime and committed expected contracts are present. They do not establish contract-faithful HTTP behavior, authentication, or enterprise recovery.

Missing or thin coverage includes invalid request bodies, 401/403, timeouts, network failures, expired continuation tokens, checkpoint corruption, schema evolution, and shared-engine fan-out. Retry tests use a scripted transport, which is appropriate for unit tests and is not an end-to-end simulator test.

Live tenant tests remain required later for permissions, tenant settings, real throttling, and retention. Those tests are outside current scope.

## 15. Enterprise scalability

Kinfield generation manifest records 19,932 activity events, 2,881 refresh attempts, and 44 snapshots. That is a demonstration volume.

The current Python and Parquet stack is appropriate for local development and deterministic demonstration. It has not been measured against thousands of workspaces, hundreds of thousands of items, or multi-year activity retention. In-memory KPI calculation, per-run JSON Bronze files, and sequential replay are the main scale risks.

Distributed processing is not recommended solely because the illustrative enterprise is large. DE-10 should measure request volume, memory, file counts, transform duration, and recovery duration first.

## 16. Deployment portability and security

Demonstration execution requires no service principal, Azure app registration, live tenant, extra license, or paid cloud resource. That constraint is satisfied.

Enterprise transfer currently requires code changes for HTTP, authentication, origin labeling, fan-out, storage, and several source contracts. Configuration, credentials, tenant settings, permissions, and organization policy will still be required after those code changes. The current implementation is not configuration-only transferable.

Public repository safety depends on fictional evidence and the absence of secrets. Activity, access, and identity extracts in a real tenant would contain personally identifiable information and would need retention and access controls.

## 17. Technology decisions

Retain Python, JSON configuration, standard-library ingestion, PyArrow Parquet, DuckDB validation, pytest, and local CLI execution. Add HTTP and authentication libraries only when the enterprise transport is implemented. Do not add Spark, a warehouse, or an orchestration platform without measured need.

Significant decisions and unresolved approvals are in [architecture-decision-register.md](architecture-decision-register.md).

## 18. Component dispositions

| Disposition | Components |
| --- | --- |
| Retain | Source registry concept, extractor strategies, retry policy, Bronze atomic writes, checkpoint rules, independent validators, KPI definitions, scoring policy, Kinfield evidence versions, provenance distinctions |
| Enhance | Configuration overlays, Bronze metadata, Silver coverage and schemas, Gold domain organization, CLI runner, tests, packaging, documentation dates |
| Refactor | `replay.py` fan-out, Silver Fabric identity, activity classification placement, scoring publication boundary |
| Replace | Fixture-file simulator as the primary demonstration transport. Keep fixtures for unit tests |
| Remove | Nothing in this audit. Hardcoded simulator origin and undocumented `lastResultSet` should be removed in later phases |

## 19. Target architecture summary

Demonstration and enterprise execution should share source configuration, extraction strategies, the ingestion engine, checkpoints, Bronze, Silver, Gold, scoring, validation, and local orchestration. They should differ in tenant state, transport, and authentication.

Diagrams and sequences are in [target-architecture.md](target-architecture.md).

## 20. Gap summary

| Priority | Count |
| --- | --- |
| P0 | 8 |
| P1 | 17 |
| P2 | 13 |
| P3 | 6 |
| Total | 44 |

P0 items are missing HTTP transport, missing authentication, fixture-replay simulation, shared-engine fan-out, licenseDetails application-permission incompatibility, refresh-history permission model, Get Gateways auth uncertainty, and hardcoded simulator origin. Full evidence is in [engineering-gap-register.md](engineering-gap-register.md).

## 21. Roadmap summary

The next implementation phase is DE-02, API source coverage and extraction contracts. The critical path is DE-02 through DE-07, then DE-12. DE-08, DE-09, DE-10, and DE-11 can overlap after their dependencies. DE-13 is last. Report work remains suspended.

## 22. Audit limitations

- No live Microsoft tenant was contacted.
- Microsoft documentation was reviewed from public pages on 29 December 2026. Some pages are incomplete or internally inconsistent, especially service principal admin API troubleshooting versus admin API reference pages.
- Activity event property sets were not revalidated operation by operation.
- Performance was not benchmarked.
- Report rendering and DAX were not re-executed. Prompt 28G.2 notes already recorded `HOST_UNAVAILABLE` for live DAX.
- Unrelated dirty working-tree files were inspected only to establish repository state. They were not audited as engineering framework components. Dirty `validation/expected_scoring.json` and `validation/expected_analytics.json` affected one pytest assertion.
- This audit did not regenerate Kinfield evidence. It rebuilt analytics only as needed to re-run one inventory hygiene test against the 28G.2 Bronze runtime.
- The default pytest run used a stale local Bronze directory. A clean HEAD suite result was not re-established in this audit.

## 23. Approvals required before implementation

1. Whether delegated authentication is allowed for any source, especially Graph licenseDetails.
2. Whether Preview Fabric admin item APIs are acceptable for the foundation.
3. Whether activity classification moves from Gold to Silver.
4. Whether scoring publication is split from Gold.
5. Whether a new Kinfield evidence version may be generated after the simulator redesign.
6. Whether Get Gateways remains a configured source with an explicit limitation.

Implementation must not begin until this audit is reviewed.
