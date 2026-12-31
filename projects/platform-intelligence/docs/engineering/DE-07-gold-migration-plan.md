# DE-07 Gold migration plan

DE-07A completed architecture, compatibility audit, and analytical contracts. Production Gold implementation has not started. Gold remains on legacy Silver.

## Current dependencies

Legacy Silver tables under the analytics runtime remain the authoritative Gold input. Silver v2 equivalents are listed in `legacy_silver_compat_map`. DE-07A extends that map in `gold-silver-dependency-matrix.md`.

## Migration sequence

1. Obtain owner approval of the DE-07A architecture and outstanding decisions.
2. Apply targeted Silver corrections for dropped supplementary attributes.
3. Keep legacy Gold and scoring unchanged.
4. Build Gold domain transformations from corrected Silver v2 evidence.
5. Reconstruct the eight historical assessment contexts from Silver v2.
6. Propagate completeness rather than treating missing evidence as zero.
7. Independently validate each KPI against Bronze and legacy Gold.
8. Compare legacy and v2 analytical results in parallel.
9. Obtain owner acceptance before cutover.
10. Retain rollback to legacy Silver until acceptance.

## Expected differences

Silver v2 preserves observation history, missing telemetry, complete-empty licenses, and unresolved bindings. Gold must not treat those states as negative business facts. Row-count equality with legacy snapshot tables is not an acceptance criterion.

## Scoring separation

Scoring remains a separate evaluation of Gold results. DE-07 must not change scoring curves, weights, or critical conditions unless a later owner decision authorizes it.

## Acceptance and rollback

Cutover requires independent KPI validation, historical assessment reproducibility, and owner approval. Rollback is restoration of the legacy Silver Gold path. Legacy Silver is not retired in DE-07A.

## Remaining owner decisions

- D-07A architecture approval
- Targeted Silver correction approval
- D-07A-ATTR-01 unused-content attribution
- D-07-LIC-01 Workload-to-License Alignment
- Possible later promotion of a tenant-state analytical baseline
