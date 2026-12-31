# DE-07 Gold migration plan

DE-07 is not started. Gold remains on legacy Silver.

## Current dependencies

Legacy Silver tables under the analytics runtime remain the authoritative Gold input. Silver v2 equivalents are listed in `legacy_silver_compat_map` and `silver-legacy-compatibility-matrix.md`.

## Migration sequence

1. Keep legacy Gold and scoring unchanged.
2. Build Gold domain transformations from Silver v2 evidence.
3. Reconstruct the eight historical assessment contexts from Silver v2.
4. Propagate completeness rather than treating missing evidence as zero.
5. Independently validate each KPI against Bronze and legacy Gold.
6. Compare legacy and v2 analytical results in parallel.
7. Obtain owner acceptance before cutover.
8. Retain rollback to legacy Silver until acceptance.

## Expected differences

Silver v2 preserves observation history, missing telemetry, complete-empty licenses, and unresolved bindings. Gold must not treat those states as negative business facts. Row-count equality with legacy snapshot tables is not an acceptance criterion.

## Scoring separation

Scoring remains a separate evaluation of Gold results. DE-07 must not change scoring curves, weights, or critical conditions unless a later owner decision authorizes it.

## Acceptance and rollback

Cutover requires independent KPI validation, historical assessment reproducibility, and owner approval. Rollback is restoration of the legacy Silver Gold path. Legacy Silver is not retired in DE-06F.

## Remaining owner decisions

- D-07-LIC-01 Workload-to-License Alignment
- Possible later promotion of a tenant-state analytical baseline
