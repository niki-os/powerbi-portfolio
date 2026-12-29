# Engineering showcase plan

Audit date: 29 December 2026. HEAD: `438e578b502a259618787f12241e5b65162293dd`.

DE-04 captured sanitized ingestion evidence under `docs/engineering/de04-evidence/`, including a catalog-driven plan, Core acquisition summary, full versus incremental activity request counts, sequential versus concurrent timings, and interrupted pagination recovery.

The public showcase presents one end-to-end data solution at `docs/platform-intelligence.html`. The current DE-04P.4 publication focuses on Collect: Microsoft API sources, the Python ingestion framework, one recorded Python demonstration, and the 49 defined data sources count. Incremental comparison, validation scenarios, and methodology remain in technical documentation rather than the primary page. Transform and Understand remain intended later stages. Do not add empty future sections or Coming Soon placeholders. Report screenshots are not the engineering story of this release.

DE-07P will add Transform with an actual Bronze-to-Silver-to-Gold walkthrough. Understand will be added only after the Platform Observability report is complete. DE-11 covers wheel packaging. DE-13 covers practical notebooks and the final engineering showcase. Neither a downloadable wheel nor executable notebooks should be advertised until they exist and have been validated.

Related documents: [target architecture](target-architecture.md), [roadmap](engineering-roadmap.md), [simulator fidelity](api-simulator-fidelity-assessment.md).

## Demonstration constraints

The showcase must remain usable without live tenant connectivity. It must not claim production validation. Generated artifacts should come from actual local pipeline executions after the engineering workstream is complete.

## Recommended artifacts

| Artifact | Purpose | Automatic generation |
| --- | --- | --- |
| Interactive architecture diagrams | Show shared and path-specific components | Manual from target architecture, later regenerated if diagrams are stored as source |
| Documented API request and response examples | Show contract fidelity | Yes, from simulator contract tests and Bronze request metadata |
| Endpoint simulation walkthroughs | Show scanner, pagination, and Graph continuation | Yes, from extraction logs and manifests |
| Source configuration examples | Show configuration-driven extraction | Yes, from committed configs with secrets omitted |
| Extraction run summaries | Show source status, pages, retries, and completeness | Yes, from runner summaries |
| Pagination demonstrations | Show continuation handling | Yes, from multi-page Bronze runs |
| Asynchronous scanner workflow | Show submit, poll, and result retrieval | Yes, from scanner manifests |
| Simulated throttling and recovery | Show `Retry-After` handling | Yes, from fault-injection runs |
| Interrupted extraction and checkpoint recovery | Show no silent omission | Yes, from recovery tests |
| Bronze raw evidence examples | Show immutable payloads and checksums | Yes, from committed or generated Bronze samples |
| Silver normalized data examples | Show reusable operational entities | Yes, from Silver Parquet samples |
| Gold analytical data examples | Show domain outputs and KPI actuals | Yes, from Gold Parquet samples |
| End-to-end evidence lineage | Show tenant state to scorecard | Yes, from manifests, Silver lineage, and assessment outputs |
| Historical replay demonstration | Show original versus restated assessments | Yes, from versioned evidence runs |
| Data quality results | Show coverage, quarantine, and reconciliation | Yes, from validators |
| Pipeline observability metrics | Show framework health independent of the scorecard | Yes, after DE-08 |
| Independent validation results | Show correctness claims | Yes, from validation reports |
| Performance benchmarks | Show measured local behavior | Yes, after DE-10 |
| Deployment configuration examples | Show demonstration versus enterprise overlays | Yes, from config examples without secrets |
| Source code references | Show implementation evidence | Manual links to repository paths |
| Reproduction instructions | Allow a reviewer to rerun the local pipeline | Manual, verified by a clean run |

## Artifacts that can be generated automatically

After the target pipeline exists, a local run can emit:

- Run summaries
- Source manifests
- Bronze sample payloads
- Silver and Gold sample tables
- Lineage maps
- Data quality reports
- Pipeline health metrics
- Validation reports
- Benchmark results

Architecture narrative, decision rationale, and limitation statements remain authored documentation.

## What the current repository can already show

The current repository can already show source configuration, fixture-based extraction, retry tests, Bronze checksums, Silver and Gold outputs, scoring, and independent validators. DE-03 adds sanitized tenant-state simulation, audience isolation, scanner batch isolation, throttling recovery, and local HTTP transport evidence. Those artifacts are simulated or mock-tested. They are not live Microsoft execution.

## What must wait

The following showcase claims should wait until the corresponding engineering phases are complete:

- Full Kinfield-scale tenant-state analytical baseline
- Live authentication and tenant validation
- Shared fan-out without Kinfield-only drivers
- Bronze replay without log reconstruction
- Pipeline observability dataset
- Enterprise configuration overlays
- Measured scale benchmarks

## Public presentation rules

- Use fictional Kinfield evidence only.
- Do not include credentials, tenant identifiers from a real organization, or employer data.
- Distinguish implemented, independently validated, simulated, designed, and live-validation-required functionality.
- Do not modify the public website during DE-01.
- Website publication, if later requested, belongs to DE-13 or a separately approved documentation phase.
