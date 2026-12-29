# DE-04 — Ingestion orchestration, resilience, and incremental processing

Starting commit: `8c5992c683c0cd398a0dd7923761284948b23340`.  
Branch: `feature/platform-intelligence`.

DE-04 makes the versioned source catalog the executable acquisition registry and adds a catalog-driven ingestion engine on the DE-03 shared client, authentication providers, HTTP transport, fictional tenant state, and stateful simulator.

## Scope

Implemented:

- `source-catalog-2` as the active acquisition registry for new ingestion runs
- Catalog validation, planning, dependency resolution, discovery, and fan-out
- Full, incremental, targeted, backfill, reconciliation, resume, and retry execution
- Scanner batching and asynchronous job recovery
- Checkpoint isolation, idempotent logical commits, and interrupted-run recovery
- Proactive local rate limiting and bounded concurrency
- Machine-readable completeness, Core and Extended profiles, and CLI commands

Not implemented:

- Live Microsoft connectivity
- Full Bronze redesign
- Silver, Gold, KPI, or scoring changes
- Persistent operational scheduler or monitoring dashboard
- Promotion of tenant-state evidence to the official analytical baseline

## Decisions

ADR-26 records unattended acquisition of `assignedLicenses`, `licenseAssignmentStates`, and subscribed SKUs.  
ADR-27 records Core and Extended demonstration profiles.  
ADR-28 records the catalog cutover.

## Architecture

```text
source-catalog-2 + profile + rate-limit policies
    -> planner
    -> dependency resolution
    -> tenant discovery through the shared API client
    -> dynamic task generation
    -> execution engine
    -> Bronze evidence, execution state, completeness
```

Demonstration and enterprise modes share the planner, engine, and strategies. Only authentication, transport, environment configuration, and endpoint availability differ.

The engine does not read fictional tenant-state files. Discovery identifiers come from API responses.

## Results

Core tenant-state ingestion discovered 6 workspaces, 8 users, 2 groups, 6 datasets, and 6 reports from simulated API responses. The Core run used 66 requests and 51 tasks in 2.875 seconds on the demonstration tenant. Restricted refresh-history and Fabric item calls were recorded as `unauthorized`, so the run status was `partial_success`.

Full activity acquisition used 6 requests. Incremental activity acquisition with a late-arriving event used 7 requests. Sequential execution of four independent sources took 0.379 seconds. The same sources with 3 workers took 0.197 seconds and returned the same user coverage.

Scenarios A through S passed. Historical evidence-4 remains the official analytical baseline.

## Related documents

- [Ingestion engine architecture](ingestion-engine-architecture.md)
- [Catalog execution and cutover](catalog-execution-and-cutover.md)
- [Acquisition coverage matrix](acquisition-coverage-matrix.md)
- [DE-04 validation results](DE-04-validation-results.md)
- [DE-04 demonstration guide](DE-04-demonstration-guide.md)
- [DE-05 Bronze handoff](DE-05-bronze-handoff.md)
