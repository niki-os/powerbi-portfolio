# Bronze history and replay

## Historical observations

Repeated acquisition of unchanged bytes stores one payload and multiple observations. Changed bytes store a new payload and keep the previous payload.

Later evidence does not overwrite earlier evidence.

## Evidence availability

Point-in-time selection uses `evidence_availability_time`. Evidence that became available after the cutoff is excluded, even if it describes an earlier event.

Bronze selects evidence. It does not calculate KPIs.

## Replay

`select-bronze-evidence` and `replay-bronze-evidence` verify referenced payloads, preserve source and observation identity, and write a selection manifest.

Replay does not contact Microsoft endpoints and does not modify original evidence.

Selection manifests are operational replay records. They are not new source acquisitions.

## Original, restated, and current evidence

- Original historical selection uses the original cutoff.
- Restated selection uses a later cutoff and can include late-arriving evidence.
- Current selection omits the cutoff and returns currently stored observations.

## Legacy compatibility

The analytical pipeline still reads the legacy Bronze layout through `discover_bronze`.

`import-legacy-bronze` copies legacy payloads into the versioned store without modifying the originals. Missing historical request context is labeled as a reconstruction limitation.

The new physical file count does not need to equal the 4,423 legacy replay manifests. Logical observations are reconciled separately from physical layout.
