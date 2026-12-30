# DE-05 Bronze handoff

Status: implemented for the approved local scope. See [DE-05-bronze-architecture-implementation.md](DE-05-bronze-architecture-implementation.md).

DE-04 added narrowly scoped persistence needed for ingestion recovery. DE-05 added the versioned Bronze evidence architecture while retaining the legacy analytical layout.

## What DE-04 persists

- Original response payloads and metadata
- Per-task manifests
- Logical commit records
- Resource-aware checkpoints
- Execution state, including pending scanner jobs
- Run summaries and completeness statuses

## Remaining persistence limitations

- Payload, metadata, manifest, commit, and checkpoint writes are individually atomic, not one cross-file transaction.
- Interrupted attempts can leave uncommitted payload files from a restarted logical scope.
- Request URL, redacted headers, and continuation metadata are not yet a complete Bronze envelope.
- There is no storage-provider abstraction.
- Replay of new tenant-state ingestion from Bronze alone is not yet the DE-05 contract.
- Completeness metadata exists, but Silver and Gold do not consume the new tenant-state evidence.

## Requirements for DE-05

- Replayable raw evidence with request and response metadata
- Distinguish incomplete attempts from committed logical evidence
- Preserve provenance and evidence origin
- Keep supplementary and telemetry intake distinct from Microsoft API responses
- Retain completeness and limitation metadata for later analytical phases
- Do not promote tenant-state evidence to the official analytical baseline until downstream validation

## Compatibility gaps for later phases

- DE-06 must standardize operational licensing evidence without changing the KPI contract during ingestion.
- DE-07 must decide whether the new licensing evidence satisfies the existing Workload-to-License Alignment KPI.
- Historical evidence-4 remains the official analytical baseline.
