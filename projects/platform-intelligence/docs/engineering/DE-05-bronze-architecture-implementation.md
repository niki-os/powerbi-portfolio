# DE-05 Bronze architecture and implementation

Research and validation date: 30 December 2026. No live Microsoft tenant was contacted.

## Objectives

Design, implement, and validate a reusable Bronze evidence layer that preserves original acquired evidence, acquisition context, historical observations, completeness, and provenance.

Architectural principle: collect broadly, preserve faithfully, transform once, consume many ways.

Bronze is not designed only around the 22 Platform Observability KPIs. Future consumers include Silver, Gold, observability, discovery, optimization, governance, AI-assisted authoring, and operational automation.

## Starting point

- Branch: `feature/de-04.1`
- Worktree: isolated continuation worktree
- Starting commit: `2d845bef774c84df01800ea24c051eb205b04d1a`
- Primary checkout was not modified

## Existing architecture audit

### Retained capabilities

- Original response bytes written as received
- Per-payload SHA-256 checksums
- Per-run manifests
- Atomic temporary-file writes
- Definition fingerprints separate from response checksums
- Scanner and Fabric operation recovery context
- Completeness statuses for unauthorized, unsupported, pending, and failed acquisition
- Legacy `discover_bronze` reader used by evidence-4 analytics

### Deficiencies addressed

- Request context was reconstructed from logs
- No storage abstraction
- No content-addressable payload store
- Repeated identical payloads were stored once per run
- Restricted originals were not separated from ordinary inspection
- Repository samples of actual ingested Bronze evidence did not exist
- Observation identity was not a versioned contract

### Compatibility requirements

The analytical pipeline still reads `runtime/bronze/{source}/{period}/{run}/`. DE-05 keeps that layout and dual-writes a versioned store under `runtime/bronze-v2/`.

Historical evidence is not rewritten in place.

## Architectural decisions

| Decision | Choice |
| --- | --- |
| Compatibility | Keep legacy Bronze and add a versioned evidence store |
| Payload identity | SHA-256 of exact stored bytes |
| Deduplication | Identical bytes once per security boundary; independent observations retained |
| Publication | Explicit exporter for approved fictional evidence only |
| Cloud adapters | Documented, not implemented |

Routine implementation choices stayed within the approved DE-05 principles. No irreversible cloud or security-platform choice was required.

## Target architecture

```text
Acquisition / supplementary intake
        |
        v
+------------------+     +------------------------+
| Payload storage  |<----| Acquisition observations|
| immutable bytes  |     | request, timing, origin |
+------------------+     +------------------------+
        |                           |
        v                           v
+------------------+     +------------------------+
| Completeness and |     | Evidence relationships |
| outcomes         |     | run, task, page, op    |
+------------------+     +------------------------+
        \                           /
         \                         /
          v                       v
     Inspection / replay / Silver reader
                    |
                    v
         Controlled fictional publication
                    |
                    v
         Repository sample-data/bronze
```

Storage operations go through `EvidenceStore`. The local backend is `LocalEvidenceStore`.

## Implementation

- `bronze_storage.py`: portable store interface and local backend
- `bronze_observations.py`: versioned observation contract
- `bronze_layer.py`: persistence, integrity, selection, statistics
- `bronze.py`: dual-write from the existing Bronze store
- `bronze_legacy.py`: non-destructive legacy import
- `bronze_reader_v2.py`: Silver-facing reader
- `bronze_inspection.py`: derived definition inspection
- `bronze_publication.py`: controlled sample export
- CLI inspection, integrity, selection, replay, export, and restricted payload commands

Original response checksum, stored payload identity, definition fingerprint, observation identity, and resource identity remain distinct.

## Physical organization

```text
runtime/bronze/                         legacy analytical layout
runtime/bronze-v2/restricted/...        original payload bytes
runtime/bronze-v2/observations/         acquisition observations
runtime/bronze-v2/manifests/            run, task, and replay manifests
runtime/bronze-v2/inspection/           derived inspection artifacts
runtime/checkpoints/                    mutable operational state
sample-data/bronze/                     published fictional samples
```

Restricted originals stay in runtime storage. Full runtime evidence remains Git-ignored.

## Validation

See [DE-05-validation-results.md](DE-05-validation-results.md).

## Remaining limitations

- Local filesystem only
- Dual-write increases local storage relative to the legacy layout
- Enterprise encryption, RBAC, retention, and audit are not implemented
- Live tenant validation remains open
- Production definition parsers remain unimplemented
- Comprehensive test isolation remains DE-09
- The intermittent Scanner recovery unit test remains an open DE-09 gap

## Completion recommendation

Bronze is complete for the approved local DE-05 scope when repository samples are committed and pushed, historical analytical results remain unchanged, and remaining enterprise controls stay explicitly unimplemented.

DE-06 can begin after that closeout. DE-06 must consume the Silver reader contract and must not start from physical storage paths.
