# Engineering roadmap

Audit date: 29 December 2026. HEAD at DE-01: `438e578b502a259618787f12241e5b65162293dd`.  
DE-02 update: 29 December 2026.  
DE-03 update: 29 December 2026.  
DE-04 update: 29 December 2026.  
DE-04P update: 29 December 2026.  
DE-04P.3 update: 29 December 2026.  
DE-04P.7 update: 29 December 2026.  
DE-04.1A update: 29 December 2026.

This roadmap revises the starting DE-02 through DE-13 workstreams from the audit findings. It does not authorize implementation. Report work, including Prompt 28H, remains suspended until the data engineering workstream is complete.

Related documents: [gap register](engineering-gap-register.md), [target architecture](target-architecture.md), [decision register](architecture-decision-register.md).

## Roadmap changes from the starting list

| Starting phase | Disposition |
| --- | --- |
| DE-02 API source coverage and extraction contracts | Keep. It is the critical first implementation phase |
| DE-03 Transport abstraction, authentication, and API simulation | Keep. Depends on DE-02 contracts |
| DE-04 Ingestion resilience and incremental processing | Keep, narrowed to shared fan-out, checkpoints, and recovery. Retry already exists |
| DE-05 Bronze architecture and evidence management | Keep. Request metadata and storage contract are the main work |
| DE-06 Silver architecture and operational data model | Keep. Includes activity classification placement |
| DE-07 Gold architecture and analytical domains | Keep. Includes scoring publication split |
| DE-08 Pipeline orchestration and monitoring | Keep, as a local runner. Do not add Airflow or Fabric pipelines for appearance |
| DE-09 Contract testing, data quality, and fault injection | Keep. Expand after the simulator exists |
| DE-10 Enterprise-scale performance testing | Keep. Benchmark before any distributed-processing decision |
| DE-11 Deployment portability and configuration | Keep and strengthen as Enterprise Portability & Deployment, including Databricks-compatible packaging, storage adapters, and deployment procedures |
| DE-12 Independent end-to-end engineering validation | Keep |
| DE-04P Initial engineering portfolio publication | Added. Publish the completed DE-01 through DE-04 foundation before Bronze work |
| DE-07P Medallion architecture portfolio update | Added. Add the Transform showcase after Gold, using actual Bronze-to-Silver-to-Gold evidence |
| DE-13 Engineering portfolio showcase | Keep as the final showcase after independent validation |

No starting workstream is removed. DE-04 is narrowed because retry, daily activity incrementality, and scanner polling already exist.

## Critical path

```text
DE-02 -> DE-03 -> DE-04 -> DE-04P -> DE-04.1A -> DE-04.1B -> DE-04.1C -> DE-04.1D -> DE-04.1E -> DE-05 -> DE-06 -> DE-07 -> DE-07P -> DE-12
```

DE-08 can start after DE-04. DE-09 should start with DE-03 and continue through DE-07. DE-10 needs DE-05 and DE-06. DE-11 can start after DE-03. DE-13 is last.

## Parallel work

After DE-02:

- DE-03 simulator and transport can proceed while DE-11 drafts configuration overlays.
- After DE-05, DE-10 benchmark harness design can start while DE-06 continues.
- DE-09 contract tests should be written with DE-03 rather than deferred to the end.

## DE-02 — API source coverage and extraction contracts

**Status.** Specified in DE-02. Implementation of new sources remains later.

**Objective.** Freeze documented contracts for configured and proposed foundation sources, and decide authentication-incompatible sources.

**Scope.** Endpoint register updates, permission matrix, token audiences, source classification, extraction-contract specifications, machine-readable catalog, examples, and isolated baseline. No live calls.

**Dependencies.** Owner approval of ADR-15 through ADR-20.

**Expected changes.** Documentation, catalog, schema validation, and examples. `config/sources.json` remains executable. No simulator rewrite yet.

**Deliverables.** See [DE-02-source-coverage-and-contracts.md](DE-02-source-coverage-and-contracts.md).

**Acceptance.** Every configured source has a documented contract or an explicit uncertainty. Incompatible sources have an approved alternative or limitation.

**Validation.** Review against public Microsoft documentation. Catalog tests. Isolated baseline. No live tenant calls.

**Effort.** Medium.

**Approvals recorded.** No delegated authentication. Preview APIs optional. Gateway limitations explicit.

## DE-03 — Transport abstraction, authentication, and API simulation

**Objective.** Make demonstration extraction exercise documented API contracts against a tenant-state simulator, and introduce the HTTP and authentication abstractions.

**Scope.** Simulated transport, simulated auth, HTTP transport tested against mocks, token-audience model, request validation, scanner workspace filtering, Fabric and Graph pagination, fault injection.

**Dependencies.** DE-02 contracts, examples, and simulator requirements.

**Expected changes.** Replace fixture replay as the primary simulator. Keep fixtures for unit tests. Add headers to requests. Remove hardcoded simulator origin from shared processing. Remove undocumented `lastResultSet`. Do not simulate delegated licenseDetails or tenant-wide Get Gateways.

**Deliverables.** Simulator, transport implementations, auth providers, contract tests, new Kinfield evidence version if approved. Preview admin items remain optional.

**Acceptance.** Demonstration ingestion uses the same extractors and scanner sequence as enterprise ingestion. Scanner results reflect submitted workspace ids. No generated data is written directly to Bronze.

**Validation.** Contract tests, scanner sequence tests, 401/403/429 tests. No live tenant.

**Effort.** Large.

**Approvals.** New Kinfield evidence version after simulator redesign.

**DE-03 status.** Communication foundation implemented. Tenant-state simulator is available for demonstration. Evidence-4 remains the official analytical baseline. DE-04 is next and is not started.

## DE-04 — Ingestion resilience and incremental processing

**Objective.** Make shared ingestion independently runnable, recoverable, and incremental without Kinfield-only drivers.

**Scope.** Shared fan-out, source isolation, checkpoint recovery, interrupted runs, watermark rules, per-source concurrency limits, historical backfill commands.

**Dependencies.** DE-03.

**Expected changes.** Move fan-out from `replay.py` into the shared runner. Keep existing retry policy. Add recovery tests.

**Deliverables.** Shared runner, recovery procedures, incremental and backfill commands.

**Acceptance.** A failed source does not advance its checkpoint. A completed sibling source remains committed. Interrupted extraction can resume without duplicating committed evidence.

**Validation.** Failure injection and interrupted-run tests.

**Effort.** Large.

**Approvals.** None beyond DE-03.

**DE-04 status.** Catalog-driven ingestion, discovery, fan-out, incremental processing, recovery, rate limiting, and completeness are implemented and locally validated. Evidence-4 remains the official analytical baseline. DE-04P is complete. DE-05 follows.

## DE-04P — Initial engineering portfolio publication

**Status.** Complete.

**Objective.** Publish the completed DE-01 through DE-04 foundation as a public Collect case study before Bronze work.

**Publication.** PR #14 merged the approved release `00796cfbe08b494260f1b4bf80ccd8e88063be38` to `main` as `dadfbe83277336195db930e1796db9f2c3201df4`. PR #15 merged the source-link correction `76936ae3b071739ef1eba27d3888cd455d026f6c` as `c84d9e3c362a0ead83567640724e3b98cad7d432`. GitHub Pages deployed `c84d9e3` successfully.

**Public URLs.** Homepage `https://niki-os.github.io/powerbi-portfolio/`. Platform Intelligence case study `https://niki-os.github.io/powerbi-portfolio/platform-intelligence.html`. Source and documentation links use `main`.

**Validation.** The live homepage and all four case studies loaded. The six Platform Intelligence GitHub links resolved on `main`. The temporary `release/de-04p-portfolio` branch is deleted and is no longer required.

**Continuation.** `feature/de-04.1` was prepared from verified `main`. After the DE-04P closeout merge, the continuation worktree started DE-04.1A from `ea59edcd31010a3e3d4171fc55f0a86d7dea9b39`.

## DE-04.1A — Deep metadata discovery and acquisition strategy

**Status.** Research complete. Implementation not started.

**Objective.** Establish the broadest practical metadata acquisition scope before additional collection or Bronze and Silver redesign.

**Scope.** Official documentation research, attribute-level acquisition matrix, interface and authentication assessment, authority and provenance recommendations, workload model, security boundaries, simulator requirements, use-case coverage, and decision gate.

**Dependencies.** DE-04 and DE-04P closeout.

**Expected changes.** Documentation and research contracts only. No executable catalog or runtime changes.

**Deliverables.** See [DE-04.1A-metadata-discovery.md](DE-04.1A-metadata-discovery.md) and [DE-04.1-implementation-plan.md](DE-04.1-implementation-plan.md).

**Acceptance.** Matrix schema validation, unresolved claims explicit, no live tenant calls, no deep metadata implementation.

**Validation.** Matrix validation and existing catalog and ingestion regression tests.

**Approvals.** D-04.1A-01 through D-04.1A-11 are approved with the refinements recorded in the decision register.

## DE-04.1B — Scanner API enhancement

**Status.** Implemented for fictional Scanner acquisition. Live tenant validation remains outstanding.

**Objective.** Acquire and preserve detailed scanner metadata.

**Deliverables.** See [DE-04.1B-scanner-metadata-acquisition.md](DE-04.1B-scanner-metadata-acquisition.md).

## DE-04.1C — Report metadata acquisition

**Status.** Implemented for fictional report definition acquisition. Live tenant validation remains outstanding.

**Objective.** Acquire and preserve original report definitions.

**Deliverables.** See [DE-04.1C-report-definition-acquisition.md](DE-04.1C-report-definition-acquisition.md).

## DE-04.1D — Advanced semantic model metadata

**Status.** Implemented as optional semantic model definition acquisition. See [DE-04.1D-semantic-model-definition-acquisition.md](DE-04.1D-semantic-model-definition-acquisition.md). XMLA remains unimplemented.

## DE-04.1E — Integration and validation

**Status.** Implemented as deep metadata integration, correction, validation, and closeout. See [DE-04.1E-deep-metadata-integration-closeout.md](DE-04.1E-deep-metadata-integration-closeout.md). XMLA remains deferred optional enrichment.

## DE-05 — Bronze architecture and evidence management

**Objective.** Make Bronze a replayable raw evidence layer with request metadata, completeness, and a storage contract.

**Scope.** Persist request URL, headers with redaction, response metadata, availability timestamps, storage interface, local implementation, retention notes.

**Dependencies.** DE-04.1E after approval of the DE-04.1A decisions. DE-04 remains the ingestion foundation.

**Expected changes.** Bronze envelope and store interface. Keep atomic writes and checksums.

**Deliverables.** Bronze contract, local store, replay without log reconstruction.

**Acceptance.** A historical extraction can be reconstructed from Bronze alone. Incomplete runs remain distinguishable from complete runs.

**Validation.** Checksum, atomicity, incomplete-run, and replay tests.

**Status.** Implemented as a versioned Bronze evidence layer with legacy analytical compatibility, integrity verification, point-in-time replay, and repository-browsable fictional samples. See [DE-05-bronze-architecture-implementation.md](DE-05-bronze-architecture-implementation.md).

**Effort.** Medium.

**Approvals.** None.

## DE-06 — Silver architecture and operational data model

**Objective.** Make Silver a reusable operational intelligence layer with stable identity, history, and coverage.

**Scope.** Workspace identity from scanner and Fabric paths, item taxonomy, ownership and access, bindings, activity events, refresh history, coverage dates from configuration, quarantine, and classification placement.

**Dependencies.** DE-05. Approval of activity classification placement.

**Expected changes.** Silver schemas and builders. Remove hardcoded coverage window and Fabric `/groups/` assumption.

**Deliverables.** Silver model documentation, rebuilt Silver from Bronze, coverage and quarantine outputs.

**Acceptance.** Silver can support inventory, governance, operations, and adoption consumers without scorecard-specific grains. Historical relationships remain effective-dated.

**Validation.** Independent Silver reconciliation and historical identity tests.

**Effort.** Large.

**Approvals.** Whether activity classification moves to Silver.

## DE-07 — Gold architecture and analytical domains

**Objective.** Organize Gold as reusable analytical domains and separate scoring publication if approved.

**Scope.** Domain grouping, current-state versus historical facts, KPI actuals, scoring application outputs, export boundaries.

**Dependencies.** DE-06. Approval of scoring split.

**Expected changes.** Gold layout and publication. Do not change `kinfield-score-1` or approved KPI definitions unless an analytical defect is found.

**Deliverables.** Domain Gold tables, KPI actuals, scoring outputs, export mapping.

**Acceptance.** Scoring is a consumer of Gold. Inventory and governance consumers do not require scoring tables.

**Validation.** Existing analytical validators plus export reconciliation.

**Effort.** Large.

**Approvals.** Scoring publication split. Gold domain organization.

## DE-08 — Pipeline orchestration and monitoring

**Objective.** Provide local orchestration and a pipeline observability dataset.

**Scope.** Source schedules, dependency order, selective rebuilds, run status, freshness, retries, throttles, checkpoints, and structured logs.

**Dependencies.** DE-04. Can overlap DE-05 through DE-07.

**Expected changes.** Local runner and observability outputs. No new orchestration platform.

**Deliverables.** Runner commands, pipeline health dataset, run summaries.

**Acceptance.** A failed source can be recovered without rebuilding unrelated sources. Pipeline health is visible without the scorecard.

**Validation.** Failed-source recovery and selective rebuild tests.

**Effort.** Medium.

**Approvals.** Local orchestration first.

## DE-09 — Contract testing, data quality, and fault injection

**Objective.** Establish independent correctness tests for contracts, failures, and analytical outputs.

**Scope.** Contract tests, transport tests, auth tests, simulated integration tests, data quality tests, historical reproducibility, and independent reconciliation.

**Dependencies.** Starts with DE-03 and continues through DE-07.

**Expected changes.** Test suite expansion. Fixtures remain for unit tests.

**Deliverables.** Test catalog, fault-injection cases, validation reports.

**Acceptance.** Tests cover invalid requests, auth failures, throttling, pagination failures, partial extraction, checkpoint errors, missing evidence, and late evidence. Analytical assertions are not generated by the implementation under test. Tests bind to a declared evidence version and do not rewrite committed expected contracts.

**Validation.** Pytest and independent validators.

**Effort.** Large.

**Approvals.** None.

## DE-10 — Enterprise-scale performance testing

**Objective.** Measure local and moderate-scale behavior before any distributed-processing decision.

**Scope.** Synthetic scale fixtures, request volume, memory, file counts, transform duration, and recovery duration.

**Dependencies.** DE-05 and DE-06.

**Expected changes.** Benchmark harness and scale fixtures. No production infrastructure.

**Deliverables.** Benchmark methodology, measured results, acceptance criteria.

**Acceptance.** Results distinguish measured performance from estimates. Distributed processing is recommended only if measurements require it.

**Validation.** Repeatable local benchmarks.

**Effort.** Medium.

**Approvals.** Technology stack decision after measurements.

## DE-11 — Enterprise Portability & Deployment

**Objective.** Make environment transfer a configuration, credential, storage, and infrastructure task wherever the code allows, including Databricks-compatible execution.

**Scope.** Installable Python wheel, clean-environment installation validation, configuration-driven simulated and enterprise execution modes, Databricks-compatible ingestion entry points, pluggable storage and transformation interfaces, Spark and Delta compatibility assessment, enterprise authentication and permission matrix, Databricks notebook examples, initial and incremental deployment procedures, monitoring, recovery, rollback, enterprise security, restricted metadata requirements, deployment architecture, and runbook.

**Dependencies.** DE-03. Can overlap later phases. DE-07B documented Gold portability dependencies and did not implement a Databricks adapter.

**Expected changes.** Configuration, packaging, storage adapters, and deployment procedures. No live tenant connection.

**Deliverables.** See `DE-11-enterprise-deployment-plan.md`.

**Acceptance.** Kinfield-to-enterprise differences are listed as configuration, credentials, infrastructure, permissions, tenant administration, policy, validation, or code. Remaining code changes are explicit. DE-11 alone does not establish readiness for a specific enterprise tenant.

**Validation.** Config validation, overlay tests, wheel installation, and Spark or Delta compatibility assessment where those tests are actually executed.

**Effort.** Medium.

**Approvals.** None beyond earlier auth decisions.

## DE-12 — Independent end-to-end engineering validation

**Objective.** Prove the demonstration path from tenant state through scoring without bypasses.

**Scope.** Full pipeline, incremental pipeline, historical replay, restatement, data quality, and independent reconciliation.

**Dependencies.** DE-07, DE-08, DE-09.

**Expected changes.** Validation scripts and reports. No report redesign.

**Deliverables.** End-to-end validation report and reproduction instructions.

**Acceptance.** Demonstration ingestion exercises documented contracts. Historical assessments reproduce from retained evidence and configuration. Claims remain limited to simulated integration.

**Validation.** Independent validators and pytest.

**Effort.** Medium.

**Approvals.** None.

## DE-13 — Engineering portfolio showcase

**Objective.** Demonstrate the engineering framework publicly without live tenant connectivity.

**Scope.** Architecture diagrams, contract examples, extraction summaries, Bronze/Silver/Gold samples, lineage, replay, quality, observability, and reproduction instructions. Include practical demonstration notebooks, API ingestion examples, incremental acquisition examples, medallion pipeline examples, reproducible execution instructions, and links to validated package artifacts. Do not advertise executable notebooks until they exist and have been tested.

**Dependencies.** DE-12.

**Expected changes.** Showcase artifacts generated from pipeline executions. Public website changes only if later approved.

**Deliverables.** Showcase plan execution and generated artifacts.

**Acceptance.** The showcase demonstrates the framework itself. It does not claim live tenant validation.

**Validation.** Artifact regeneration from a clean local run.

**Effort.** Medium.

**Approvals.** Any later public website change.

## Public presentation sequence

The public project communicates one journey: Collect, Transform, Understand.

- Current release, DE-04P: Collect. Show API sources, the Python ingestion framework, representative recorded execution, and the defined data source count. Keep detailed measurements in technical documentation. DE-04P is complete.
- DE-05 through DE-07: complete the enhanced Bronze, Silver, and Gold architecture.
- DE-07P: add Transform. Show the medallion architecture, an actual Bronze-to-Silver-to-Gold data walkthrough, lineage, and representative analytical datasets.
- DE-08 through DE-12: continue the approved engineering roadmap. Python wheel packaging and installation validation belong to DE-11.
- DE-13: complete practical notebooks, package demonstrations, and the final engineering showcase.
- Platform Observability report completion: add Understand. Show the actual Power BI report, platform health insights, improvement opportunities, and an interactive report experience where appropriate.

## Approved publication sequence

- DE-01 through DE-04: completed engineering foundation.
- DE-04P: initial engineering portfolio publication. Complete.
- DE-04P.3: simplified end-to-end portfolio showcase focused on Collect.
- DE-04P.4: final visual refinement of the Collect showcase.
- DE-04P.7: publication closeout. Complete.
- DE-05: Bronze architecture.
- DE-06: Silver architecture.
- DE-07: Gold architecture.
- DE-07P: Transform showcase with the medallion walkthrough.
- DE-08: orchestration and monitoring.
- DE-09: testing and fault injection.
- DE-10: enterprise-scale performance testing.
- DE-11: deployment portability, including wheel packaging and installation validation.
- DE-12: independent end-to-end engineering validation.
- DE-13: final engineering showcase, including practical notebooks.
- Resume Platform Observability report development after the engineering workstream, then add Understand.

## Recommended next implementation phase

DE-06A Silver architecture and data contracts are designed for owner review. DE-06B implementation must not begin until the project owner approves the proposed architecture.

DE-05 Bronze architecture is implemented for the approved local scope. Report development, including Prompt 28H, remains suspended. DE-06 must consume the Bronze reader contract and must not begin from physical storage paths.
