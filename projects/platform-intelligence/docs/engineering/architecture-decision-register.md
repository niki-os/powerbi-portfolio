# Architecture decision register

Audit date: 29 December 2026.  
DE-02 update: 29 December 2026.  
DE-03 update: 29 December 2026.  
DE-04 update: 29 December 2026.  
DE-04.1A update: 29 December 2026.

DE-01 recommendations remain below. ADR-15 through ADR-20 record the six decisions approved by the project owner for DE-02. Those approved decisions do not implement transport, simulator, Silver, Gold, or scoring changes. Approved KPI definitions and `kinfield-score-1` remain unchanged unless a later decision explicitly revises them.

Related documents: [target architecture](target-architecture.md), [gap register](engineering-gap-register.md), [roadmap](engineering-roadmap.md).

## ADR-01 — Keep the `send(request) -> response` transport boundary

| Item | Decision |
| --- | --- |
| Current approach | Extractors call `transport.send`. Demonstration transports return fixture bytes |
| Problem | The boundary exists, but request objects have no headers and origin is hardcoded as simulator |
| Alternatives | Replace with a full HTTP client inside each extractor. Or keep `send` and add headers, auth, and origin metadata |
| Recommendation | Keep `send`. Extend `ApiRequest` / `ApiResponse`. Add HTTP and simulator implementations |
| Rationale | The current extractor already depends on this boundary. Replacing it would discard working pagination and scanner code |
| Trade-offs | The in-process path is not a byte-level HTTP test |
| Migration | Additive. Existing tests keep using the simulator |
| Validation | Shared extractor tests against both transports |
| Status | Recommended, awaiting approval |

## ADR-02 — Default simulator remains in-process

| Item | Decision |
| --- | --- |
| Current approach | In-process fixture transports |
| Problem | Fixture replay is not contract-faithful tenant simulation |
| Alternatives | Mandatory local HTTP mock server. Recorded Microsoft responses. In-process stateful simulator. Hybrid |
| Recommendation | Hybrid: tenant state + in-process contract simulator as default. Optional loopback HTTP adapter. Small fixtures for unit tests |
| Rationale | Demonstration must stay credential-free and simple. HTTP is useful later for client tests, not for ordinary Bronze production |
| Trade-offs | Header and TLS behavior remain unproven until the HTTP adapter or live tests |
| Migration | Replace Kinfield URL-file lookup with state projection. Preserve evidence versions |
| Validation | Contract tests listed in the simulator assessment |
| Status | Recommended, awaiting approval |

## ADR-03 — Separate fictional tenant state from API responses

| Item | Decision |
| --- | --- |
| Current approach | Generator writes API-shaped files. Transports serve those files |
| Problem | The generator already decides response shape, paging, and scan ids. The simulator does not project state |
| Alternatives | Keep generating response files. Generate only tenant state and let the simulator emit responses |
| Recommendation | Generator writes tenant state. Simulator emits API responses. Response fixtures may still be materialized for inspection |
| Rationale | This is the required demonstration architecture |
| Trade-offs | Larger simulator. Existing fixture checksums will change and need a new evidence version |
| Migration | New evidence generation version. Do not rewrite `kinfield-evidence-4` in place |
| Validation | Deterministic regeneration and replay |
| Status | Recommended, awaiting approval |

## ADR-04 — Authentication is audience-specific

| Item | Decision |
| --- | --- |
| Current approach | No authentication |
| Problem | Power BI, Fabric, and Graph do not share one token audience |
| Alternatives | One token for all calls. Per-family providers. Interactive user auth |
| Recommendation | Per-family token providers. Demonstration uses a simulated provider. Enterprise uses service principal credentials |
| Rationale | Documented resources differ. One token is not valid across families |
| Trade-offs | More configuration |
| Migration | New auth package. Extractors remain unaware of secrets |
| Validation | Unit tests for audience, cache, expiry, and redaction |
| Status | Recommended, awaiting approval |

## ADR-05 — Prefer certificate or federated credentials over client secrets

| Item | Decision |
| --- | --- |
| Current approach | No credentials |
| Problem | Enterprise transfer needs a supported unattended credential |
| Alternatives | Client secret. Certificate. Federated credential. Managed identity |
| Recommendation | Support client secret for lab use. Prefer certificate or federated credentials for enterprise. Support managed identity where the host provides it |
| Rationale | Microsoft recommends certificates over secrets for service principal embedding. Admin API guidance also mentions federated credentials |
| Trade-offs | Certificate handling is more work locally |
| Migration | Configuration only after the provider exists |
| Validation | Provider unit tests. Live tests later |
| Status | Recommended, awaiting approval |

## ADR-06 — Replace service-principal-incompatible sources

| Item | Decision |
| --- | --- |
| Current approach | Graph licenseDetails, Get Gateways, per-dataset refresh history, Core Fabric items |
| Problem | These sources do not match unattended tenant admin collection |
| Alternatives | Keep them and require extra permissions. Replace them. Dual-source |
| Recommendation | Replace licenseDetails with Graph `assignedLicenses` unless delegated auth is approved. Add Admin Get Refreshables. Treat Get Gateways as limited. Prefer Fabric admin items if preview risk is accepted |
| Rationale | The stated transfer model is service principal authentication |
| Trade-offs | KPI evidence contracts may need a documented mapping change. Preview APIs can change |
| Migration | New source ids. Do not silently rewrite historical Bronze |
| Validation | Contract register update and KPI evidence review |
| Status | Approved in principle by ADR-15, ADR-16, and ADR-20. Implementation remains later |

## ADR-07 — Fan-out belongs in the shared engine

| Item | Decision |
| --- | --- |
| Current approach | `replay.py` iterates workspaces, models, and users |
| Problem | The reusable runner cannot inventory a tenant |
| Alternatives | Keep replay-specific orchestration. Generate a static parameter list. Discover from prior extracts |
| Recommendation | Discovery strategies in the shared engine. Replay becomes a dated driver over that engine |
| Rationale | Enterprise transfer cannot depend on Kinfield coverage files |
| Trade-offs | More engine complexity |
| Migration | Move loops out of `replay.py` without changing Bronze contracts more than necessary |
| Validation | Multi-workspace simulated run through the CLI |
| Status | Recommended, awaiting approval |

## ADR-08 — Bronze remains immutable raw evidence

| Item | Decision |
| --- | --- |
| Current approach | Original response bytes, checksums, manifests, logical commits |
| Problem | Request metadata is missing. Origin is hardcoded. Storage is local only |
| Alternatives | Normalize in Bronze. Store only parsed tables. Keep raw payloads |
| Recommendation | Keep raw payloads. Add request metadata, origin, and a storage interface |
| Rationale | Historical replay and independent validation depend on original bytes |
| Trade-offs | More files |
| Migration | Additive sidecar fields |
| Validation | Checksum and rebuild tests |
| Status | Recommended, awaiting approval |

## ADR-09 — Silver is the reusable operational model

| Item | Decision |
| --- | --- |
| Current approach | Silver normalizes Bronze for KPI calculation |
| Problem | Classification, coverage dates, and some identities are coupled to Kinfield or Gold |
| Alternatives | Keep Silver as a KPI staging area. Expand Silver into a reusable operational model |
| Recommendation | Expand Silver. Move activity classification into Silver. Remove hardcoded Kinfield dates. Fix Fabric item workspace identity |
| Rationale | Future consumers should not import Gold KPI modules |
| Trade-offs | Silver grows. 28G.2 currently classifies in Gold |
| Migration | Additive tables first. Then switch Gold diagnostics to Silver classifications |
| Validation | Existing inactivity validators plus Silver contract tests |
| Status | Approved by ADR-17. Implementation remains a later Silver phase |

## ADR-10 — Assessment and scoring are a downstream application

| Item | Decision |
| --- | --- |
| Current approach | Scoring reads Gold actuals and writes assessment facts beside Gold tables |
| Problem | Gold is currently justified mainly by the scorecard |
| Alternatives | Keep scoring inside Gold. Split scoring into a downstream application |
| Recommendation | Keep approved KPI actuals in Gold. Treat assessment, scoring, critical conditions, and opportunities as a downstream application with its own outputs |
| Rationale | Inventory, governance, and operations consumers should not depend on scoring |
| Trade-offs | More output directories and export steps |
| Migration | Do not change `kinfield-score-1`. Change publication boundaries only |
| Validation | Existing scoring validators |
| Status | Approved by ADR-18. Implementation remains a later Gold phase |

## ADR-11 — Gold is organized by analytical domain

| Item | Decision |
| --- | --- |
| Current approach | One Gold directory of dimensions, facts, KPI actuals, and Inventory Hygiene diagnostics |
| Problem | Later subjects will continue to accrete tables without domain ownership |
| Alternatives | Keep one Gold folder. Split by domain. Move all analytics into the semantic model |
| Recommendation | Organize Gold into Inventory, Governance, Semantic Model, Operational, Adoption, and Capacity/FinOps domains. Keep a thin shared publication layer |
| Rationale | Matches the intended consumers and the existing subject model |
| Trade-offs | More folders. Semantic model import lists must stay explicit |
| Migration | Logical grouping first. Physical split when tables move |
| Validation | Export and semantic model reconciliation |
| Status | Recommended, awaiting approval |

## ADR-12 — Local orchestration first

| Item | Decision |
| --- | --- |
| Current approach | CLI commands and Kinfield replay |
| Problem | No independent schedules or pipeline health dataset |
| Alternatives | Airflow, Fabric pipelines, Prefect, or a small local runner |
| Recommendation | A local runner with source isolation and manifests. Add an enterprise scheduler adapter later |
| Rationale | Portfolio appearance is not a reason to add an orchestration platform |
| Trade-offs | Enterprise scheduling remains an adapter task |
| Migration | Wrap existing commands |
| Validation | Failed-source recovery and selective rebuild tests |
| Status | Recommended, awaiting approval |

## ADR-13 — Python, JSON, Parquet, and DuckDB remain the default stack

| Item | Decision |
| --- | --- |
| Current approach | Standard-library ingestion. PyArrow Parquet. DuckDB for validation |
| Problem | In-memory Python will not be the long-term enterprise execution engine for very large tenants |
| Alternatives | Spark, Fabric notebooks, a warehouse, or continued local Python/DuckDB |
| Recommendation | Keep the current stack for demonstration and moderate volumes. Measure before introducing distributed processing. Use DuckDB for set-based transforms where Python loops become the bottleneck |
| Rationale | The demonstration tenant is small. Distributed infrastructure is not justified by illustrative enterprise size alone |
| Trade-offs | A later scale phase may still replace hot paths |
| Migration | Benchmark first |
| Validation | DE-10 methodology |
| Status | Recommended, awaiting approval |

## ADR-14 — JSON configuration remains

| Item | Decision |
| --- | --- |
| Current approach | JSON source registry and settings |
| Problem | Enterprise overlays will add environments, secrets references, and schedules |
| Alternatives | YAML, TOML, Python config objects |
| Recommendation | Keep JSON. Add environment overlays and secret references. Do not add a parser dependency without need |
| Rationale | Current validation is simple and already tested |
| Trade-offs | JSON is verbose |
| Migration | Additive files |
| Validation | `validate-config` |
| Status | Recommended, awaiting approval |

## ADR-15 — No delegated authentication

| Item | Decision |
| --- | --- |
| Decision | The enterprise ingestion framework uses unattended application or workload identity authentication only |
| Consequence | Interactive login, individual user credentials, and delegated authentication are out of scope |
| Unsupported endpoints | Identify an alternative documented endpoint, evaluate other supported acquisition methods, define supplementary evidence where appropriate, or document the limitation |
| Simulation | Unsupported authentication capabilities must not be simulated as supported |
| Current example | Graph `licenseDetails` remains a demonstration source and is unsupported for unattended acquisition. `graph.user_license_assignments` is the documented alternative |
| Status | Approved |

## ADR-16 — Preview APIs are permitted with restrictions

| Item | Decision |
| --- | --- |
| Decision | Documented Preview Fabric admin APIs may be included as optional, configurable sources |
| Restrictions | Record Preview status, authentication support, limitations, breaking-change risk, dependencies, and generally available alternatives |
| Mandatory use | Preview APIs must not become mandatory core dependencies without explicit approval |
| Current example | `fabric.admin_items` is optional Preview. `fabric.items` remains the generally available fallback |
| Status | Approved |

## ADR-17 — Activity classification belongs in Silver

| Item | Decision |
| --- | --- |
| Decision | Reusable activity classifications belong in Silver. Gold consumes those classifications |
| Scope | Consumption, creation, maintenance, administration, other, and unclassified |
| Timing | Implementation migration occurs in the later Silver phase. DE-02 does not move classification |
| Status | Approved |

## ADR-18 — Scoring is a downstream consumer of Gold

| Item | Decision |
| --- | --- |
| Decision | Gold provides reusable analytical intelligence independently of the scoring engine |
| Preservation | Approved scoring policies and KPI definitions remain unchanged |
| Timing | DE-02 does not implement the separation |
| Status | Approved |

## ADR-19 — New fictional evidence versions are permitted

| Item | Decision |
| --- | --- |
| Decision | Kinfield fictional tenant state may evolve to support contract-faithful simulation and broader source coverage |
| Preservation | Existing evidence versions and historical reproducibility remain |
| Prohibition | Evidence must not be manipulated to preserve previous platform scores |
| Timing | DE-02 does not generate a new canonical evidence version |
| Status | Approved |

## ADR-20 — Gateway endpoint limitations must be explicit

| Item | Decision |
| --- | --- |
| Decision | Documented gateway endpoints remain in the source contract register |
| Classification | An endpoint is not a supported unattended enterprise source unless authentication and accessible scope support that classification |
| Alternatives | Evaluate other gateway acquisition methods and supplementary evidence contracts |
| Current example | `powerbi.gateways` is retained as restricted. `supplementary.gateway_inventory` is proposed |
| Status | Approved |

## ADR-21 — Application-compatible license acquisition

| Item | Decision |
| --- | --- |
| Decision | Use Microsoft Graph user properties `assignedLicenses` and `licenseAssignmentStates` as the primary unattended license assignment acquisition strategy. Use subscribed SKU information for enrichment |
| Historical contract | Retain `licenseDetails` for documentation and historical reproducibility. Do not treat it as a supported unattended acquisition source |
| KPI | Do not modify the Workload-to-License Alignment KPI evidence contract during DE-03. Compatibility is validated in a later analytical phase |
| Status | Approved |

## ADR-22 — Optional Preview Fabric Admin Items

| Item | Decision |
| --- | --- |
| Decision | Support the documented Preview Fabric Admin Items endpoint as an optional capability |
| Default | Disabled |
| Core behavior | The core framework remains functional when the endpoint is disabled, unavailable, or unauthorized |
| Coverage | Resulting inventory coverage limitations must be explicit |
| Status | Approved |

## ADR-23 — Transition to an executable source catalog

| Item | Decision |
| --- | --- |
| Decision | Begin the transition from the legacy executable registry to the authoritative source catalog during DE-03 |
| Catalog use | Endpoint definitions, request routing, authentication requirements, token audiences, source eligibility, Preview restrictions, and simulator contract requirements |
| Deferred | Discovery, fan-out, scheduling, dependencies, and extraction orchestration migrate in DE-04 |
| Retirement | Retire the legacy registry only after compatibility and regression validation pass |
| Prohibition | Do not establish two permanent competing sources of acquisition configuration |
| Status | Approved |

## ADR-24 — Optional Preview Unused Artifacts enrichment

| Item | Decision |
| --- | --- |
| Decision | Support the documented Preview Unused Artifacts endpoint as an optional enrichment capability |
| Default | Disabled |
| Methodology | Do not replace or override the independently defined consumption-based inactivity methodology |
| Comparison | Future comparisons must account for differences in definitions, scope, historical windows, and evidence coverage |
| Status | Approved |

## ADR-25 — In-process demonstration simulator

| Item | Decision |
| --- | --- |
| Decision | Use an in-process stateful simulator as the default demonstration transport. Use local HTTP infrastructure only to test the enterprise HTTP transport |
| Rationale | Demonstration remains credential-free and simple. HTTP header, timeout, and TLS behavior are still tested without contacting Microsoft |
| Trade-off | In-process simulation does not exercise TLS. That behavior is covered by the HTTP transport tests |
| Status | Approved for DE-03 |

## ADR-26 — Licensing KPI compatibility

| Item | Decision |
| --- | --- |
| Decision | Proceed with unattended acquisition of `assignedLicenses`, `licenseAssignmentStates`, and subscribed SKU inventory |
| DE-04 | Implement acquisition |
| DE-06 | Standardize the resulting operational licensing data |
| DE-07 | Determine whether the resulting evidence satisfies the existing Workload-to-License Alignment KPI contract |
| KPI | Do not change the KPI definition, wording, calculation, or evidence requirements during DE-04 |
| Prohibition | Do not use delegated-only `licenseDetails` as an unattended acquisition source |
| Status | Approved |

## ADR-27 — Core and Extended demonstration profiles

| Item | Decision |
| --- | --- |
| Core | Default profile. Supported unattended acquisition foundation. No mandatory Preview dependencies |
| Extended | Same underlying fictional tenant state wherever practical. Explicitly enables supported optional Preview sources |
| Preview | Fabric Admin Items and Unused Artifacts remain disabled by default |
| Isolation | Failure or unavailability of an optional source must not prevent independent Core acquisition |
| Analytics | Extended coverage does not alter underlying analytical definitions |
| Status | Approved |

## ADR-28 — Source catalog cutover

| Item | Decision |
| --- | --- |
| Decision | Make the source catalog the single authoritative executable acquisition registry during DE-04 |
| Gate | Complete the transition only after compatibility and regression validation |
| Legacy registry | May remain as a frozen historical compatibility artifact for reproducing previous evidence versions |
| Prohibition | After successful cutover, the legacy registry must not serve as a competing active registry for new ingestion runs |
| Status | Approved. Cutover gate passed for new catalog-driven ingestion |

## DE-04.1A approved decisions

These decisions do not reopen ADR-15 through ADR-28. DE-04.1B implements the scanner portions. DE-04.1C implements optional report definition acquisition.

| Identifier | Approved decision | Status |
| --- | --- | --- |
| D-04.1A-01 | Enable all five Scanner detail flags by default. Each flag is independently configurable. Core capability does not override organizational policy | Approved and implemented for Scanner acquisition |
| D-04.1A-02 | Use report definitions as the primary structural source. Defer Get Pages until unattended authentication is confirmed. Do not implement page acquisition in DE-04.1B | Approved. Definition acquisition implemented in DE-04.1C. Get Pages remains deferred |
| D-04.1A-03 | Implement report definition acquisition later as an independently configurable capability, disabled by default. Do not grant elevated permissions merely to maximize coverage | Approved and implemented as a disabled-by-default capability |
| D-04.1A-04 | Implement semantic model definition acquisition later as an independently configurable capability, disabled by default. Scanner schema remains the tenant-wide core | Approved. Implemented in DE-04.1D as optional acquisition |
| D-04.1A-05 | Establish XMLA as a potential optional, separately deployable enrichment adapter. Defer implementation until after definition acquisition and a gap reassessment. No XMLA dependency in this phase | Approved with modification. Implementation deferred |
| D-04.1E-01 | XMLA is optional future enrichment. It is not a prerequisite for deep metadata acquisition completion, Bronze architecture, Silver operational data modeling, Gold analytical domains, Platform Observability, or the current engineering release. Future Silver architecture should accommodate additional runtime model observations without requiring XMLA connectivity or introducing XMLA-specific structures prematurely. Do not implement XMLA connectivity, install XMLA dependencies, or introduce delegated authentication. Do not reopen this decision unless a materially new requirement is identified and separately approved | Approved. XMLA deferred |
| D-04.1A-06 | Preserve exactly what acquisition interfaces return, including format, version, and original content. Prefer native formats. Do not convert definitions in Bronze | Approved with clarification. Applied to Scanner evidence now |
| D-04.1A-07 | Preserve independent, historically versioned source observations. Use attribute-level authority later in Silver. Do not silently overwrite conflicting observations | Approved. Preservation implemented. Reconciliation deferred |
| D-04.1A-08 | Future definition acquisition must support initial, incremental, periodic reconciliation, and targeted forced retrieval. Use reliable change signals and content hashes. Do not assume modified timestamps capture every definition change | Approved with modification. Implemented for report definitions in DE-04.1C |
| D-04.1A-09 | Record unauthorized, restricted, unsupported, unavailable, incomplete, disabled, and genuinely empty outcomes independently | Approved and applied to Scanner completeness |
| D-04.1A-10 | Preserve restricted original evidence and separate sanitized representations. Do not redact originals in place. Basic protection begins in DE-04.1B | Approved with modification. Basic protection implemented |
| D-04.1A-11 | Use independent metadata capabilities within Core and Extended. Do not create additional executable profiles. Scanner flags are configurable now. Preserve Preview behavior | Approved and implemented for Scanner flags |
| D-05-01 | Keep the legacy Bronze layout for analytical compatibility and add a versioned content-addressable evidence store beside it | Approved by DE-05 principles. Implemented |
| D-05-02 | Use SHA-256 of exact stored bytes as payload identity. Keep definition fingerprints separate | Approved by DE-05 principles. Implemented |
| D-05-03 | Deduplicate identical payloads only within one security boundary and retain independent observations | Approved by DE-05 principles. Implemented |
| D-05-04 | Publish only approved fictional samples through an explicit exporter. Full runtime evidence remains unpublished | Approved by DE-05 principles. Implemented |

Detail is in [DE-04.1-implementation-plan.md](DE-04.1-implementation-plan.md).

## DE-06A approved decisions

These decisions were approved by the project owner for DE-06. They do not implement Silver tables or change KPI definitions.

| Identifier | Approved decision | Status |
| --- | --- | --- |
| D-06A-01 | Move reusable activity classification and taxonomy into Silver. Gold determines KPI eligibility, windows, aggregations, and business calculations. Do not maintain competing classifiers | Approved. Implemented in DE-06E using shared `kinfield-activity-ops-1`. Gold remains on the same file until DE-07 |
| D-06A-02 | Bronze v2 `BronzeEvidenceReader` is the authoritative evidence input for new Silver processing. Silver must not depend on physical Bronze paths, content-addressed payload paths, legacy file names, reconstructed request URLs, mutable acquisition checkpoints, or simulator internals. Retain legacy compatibility until regression validation | Approved. Implemented for Silver v2 in DE-06B. Legacy Silver retained |
| D-06A-03 | `kinfield-evidence-4` remains the authoritative historical analytical baseline. The integrated metadata acquisition baseline remains separate. Do not promote newer tenant-state acquisition evidence without DE-07 validation and separate owner approval | Approved. No baseline promotion in DE-06B |
| D-06A-04 | Use Parquet for full runtime Silver datasets, DuckDB for local SQL exploration and independent validation, and CSV for repository-browsable samples. Design logical contracts independently of these physical implementations. Do not claim that local Python and Parquet are automatically deployable as enterprise Spark or Delta | Approved. Implemented for DE-06B tables |
| D-06A-05 | The proposed 85-table architecture is approved. Table count is not immutable. Avoid unnecessary duplication. Contract changes require documented technical justification. Material architectural changes require owner approval. Common current-state and historical views should simplify consumption | Approved. DE-06B implemented the assigned tables. `data_quality_issue` moved from DE-06F to DE-06B with unchanged grain |
| D-06A-06 | Use an optional official .NET TMDL parser adapter where appropriate. Evaluate parser fidelity during DE-06C. Do not implement the native definition parser suite during DE-06B | Approved. DE-06C implemented PBIR, PBIR-Legacy, TMSL, Scanner, and a documented TMDL subset parser. Official .NET deserialization was unavailable locally |
| D-06A-07 | Store sensitive expressions and security metadata in dedicated restricted structures. Physical separation does not itself establish access control | Approved. DE-06C stores restricted expressions and data-source references in `current/restricted/` |
| D-06A-08 | Implement Silver v2 in parallel with legacy Silver. Use compatibility views or adapters where appropriate. Do not redirect the existing authoritative Gold pipeline during DE-06B | Approved. Gold remains on legacy Silver |
| D-06A-09 | Use typed relational bridges and generic relationship edges. Typed relationships are authoritative. Full generic lineage construction remains DE-06D | Approved. DE-06B preserves typed inventory and access observations |
| D-06A-10 | Prefer reliable native identifiers and lineage tags. Use documented parent-scoped identity as a fallback. Record identity limitations. Full subartifact identity remains DE-06C | Approved. DE-06C implements parent-scoped subartifact identity. Acquired TMDL fixtures have no lineage tags, so name-based fallback does not claim rename continuity |

## DE-06E recorded decisions

| Identifier | Decision | Status |
| --- | --- | --- |
| D-06E-01 | DE-06D is accepted because the owner issued DE-06E | Recorded |
| D-06E-02 | Retain the formalized `silver-timing-1` sidecar through DE-06E. Catalog inclusion remains DE-06F | Recorded |

## DE-06F recorded decisions

| Identifier | Decision | Status |
| --- | --- | --- |
| D-06F-00 | DE-06E is accepted because the owner issued DE-06F | Recorded |
| D-06F-01 | Promote temporal evidence from the durable timing sidecar into a first-class relational Silver contract | Approved. Implemented as `observation_temporal_evidence` |
| D-06F-02 | Introduce a dedicated incident observation structure. Do not use completeness records as storage for incident business attributes | Approved. Implemented as `incident_observation` |
| D-06F-03 | Verify and extend capacity telemetry contracts to preserve measurements necessary for reusable operational and FinOps analytics | Approved. Implemented |
| D-06F-04 | Standardize supported service plan entitlement and disabled-plan evidence | Approved. Implemented |
| D-06F-05 | Validate effective time independently from observation time and evidence availability time | Approved. Implemented |
| D-06F-06 | The original 85-table catalog is a design baseline. Justified schema extensions and table additions for the approved directions are authorized | Approved. Catalog is now 89 tables |

## DE-07A recorded decisions

| Identifier | Decision | Status |
| --- | --- | --- |
| D-07A-00 | DE-06F is accepted because the owner issued DE-07A. Silver development is closed except for targeted corrections of material defects | Recorded |
| D-07A-01 | Approve the proposed reusable Gold architecture: 41 tables, 15 consumption views, shared analytical context, reusable facts, assessment-specific KPI outputs, and separate scoring outputs. Production Gold is not implemented in DE-07A.1 | Approved by owner issuance of DE-07A.1 |
| D-07A-02 | Restore missing supplementary attributes and audit remaining supplementary source-to-Silver mappings | Approved and implemented in DE-07A.1 |
| D-07A-03 | Preserve `kinfield-evidence-4` as the authoritative historical analytical baseline | Approved |
| D-07A-04 | Preserve existing KPI definitions, scoring curves, weights, grade thresholds, critical conditions, incomplete-assessment behavior, and improvement-opportunity semantics | Approved |
| D-07A-ATTR-01 | Use verified event-level model identifiers, then historically valid report-model bindings. Preserve unresolved outcomes. Event-level attribution does not establish a structural binding | Approved and implemented where verified |
| D-07-LIC-01 | Preserve the official combined KPI. Design separate entitlement and placement intelligence. Defer Option B | Approved |

DE-07A originally used D-07A-02 for architecture submission and D-07A-03 for targeted Silver correction. DE-07A.1 owner issuance approved the 41-table architecture under D-07A-01 and assigned D-07A-02, D-07A-03, and D-07A-04 as recorded above.

## DE-07A.1 recorded decisions

| Identifier | Decision | Status |
| --- | --- | --- |
| D-07A-00 | DE-06F acceptance is retained. Silver development remains closed except for targeted compatibility corrections | Accepted |
| D-07A-01 | Approve the proposed reusable Gold architecture: 41 tables, 15 consumption views, shared context, reusable facts, assessment KPI outputs, and separate scoring outputs. Do not implement production Gold in this phase | Approved |
| D-07A-02 | Restore missing supplementary attributes and audit remaining supplementary source-to-Silver mappings | Approved and implemented |
| D-07A-ATTR-01 | Use verified event-level model identifiers, then historically valid report-model bindings. Preserve unresolved outcomes. Event-level attribution does not establish a structural binding | Approved and implemented where verified |
| D-07-LIC-01 | Preserve the official combined Workload-to-License Alignment KPI. Design separate entitlement and placement intelligence. Defer Option B | Approved |
| D-07A-03 | Preserve `kinfield-evidence-4` as the authoritative historical analytical baseline | Approved |
| D-07A-04 | Preserve existing KPI definitions, scoring curves, weights, grade thresholds, critical conditions, incomplete-assessment behavior, and improvement-opportunity semantics | Approved |

## DE-07B recorded decisions

| Identifier | Decision | Status |
| --- | --- | --- |
| D-07B-00 | DE-07A.1 is accepted because the owner issued DE-07B | Recorded |
| D-07B-01 | Close targeted Silver compatibility corrections | Approved |
| D-07B-02 | Implement DE-07B, including the shared Gold foundation | Approved and implemented as parallel Gold v2 candidates |
| D-07B-03 | Preserve corrected attribution semantics and independently reconcile legitimate analytical differences | Approved |
| D-07B-04 | Preserve the authoritative historical baseline until controlled cutover | Approved |
| D-07B-05 | Strengthen DE-11 to explicitly include Databricks-compatible enterprise deployment and portability | Approved |

The seven previously approved DE-07A decisions remain in force.

## DE-07B.1 recorded decisions

| Identifier | Decision | Status |
| --- | --- | --- |
| D-07B.1-01 | Conditionally accept DE-07B, subject to targeted validation | Approved |
| D-07B.1-02 | Accept the implementation of 24 Gold tables rather than the original 19 assigned to DE-07B | Approved |
| D-07B.1-03 | Authorize DE-07B.1 and require execution of all outstanding validation scenarios using isolated fictional evidence | Approved |
| D-07B.1-04 | Require explicit distinction between last-known access state and assessment-confirmed access state | Approved |
| D-07B.1-05 | Reconcile KPI contract discrepancies without changing official thresholds or historical definitions | Approved |
| D-07B.1-06 | Validate historical attribute backfilling and separate inactivity evidence from official KPI eligibility | Approved |
| D-07B.1-07 | Carry attribution storage amplification and historical query performance into DE-10 | Approved |
| D-07B.1-08 | Preserve the authoritative historical baseline and defer DE-07C until DE-07B.1 is accepted | Approved |

All previous DE-07A, DE-07A.1, and DE-07B architectural approvals remain in force.

## Remaining decisions requiring later approval

1. Whether tenant-state ingestion evidence may become a later official analytical baseline after DE-05 through DE-07 validation.
2. Whether Option B should later change official entitlement evaluation using service plan evidence.
3. Owner acceptance of DE-07B.1 before DE-07C begins.

The six DE-01 unresolved decisions are closed by ADR-15 through ADR-20. Decisions 7 through 10 are closed by ADR-21 through ADR-24. Decisions 11 through 13 are closed by ADR-26 through ADR-28.
