# DE-06B.1 — Silver v2 foundation validation and hardening

Status: accepted. Owner issuance of DE-06C is the recorded acceptance of DE-06B and DE-06B.1.

## Objective

Close the DE-06B owner-review validation gaps without redesigning the approved 85-table Silver architecture or expanding functional scope.

## Starting point

- Repository: `niki-os/powerbi-portfolio`
- Branch: `feature/de-04.1`
- Starting commit: `be37b034da8966e5ff9adea0edcaa0d3427417b1`
- Worktree: `C:\Users\Niki2\AppData\Local\Temp\de04.1-continue`
- Primary checkout preserved: `C:\Users\Niki2\OneDrive\Documents\powerbi-portfolio`

## Validation gap matrix

| Requirement | Existing implementation | Existing validation evidence | Missing validation | Corrective action | Acceptance status |
| --- | --- | --- | --- | --- | --- |
| Historical correctness | Cutoff filter on evidence availability | Single-timestamp metadata baseline | Multi-timestamp rename and restatement | Isolated validation fixtures | Closed by DE-06B.1 fixtures |
| Independent attribute validation | 35 attributes standardized | 6 independently validated | 29 attributes | Independent payload inspection | Closed: 35 of 35 |
| Identity continuity | Native identifier keys | Duplicate names on metadata baseline | Rename continuity | Scenario E fixtures | Closed |
| Completeness propagation | Completeness records written | Unauthorized fabric.items records | Scoped status overwritten by observation envelope | Preserve scoped completeness status | Defect corrected |
| Source authority | Workspace current-state reconciliation | Workspace name and capacity fallback | Broader DE-06B authority cases | Expanded current-state reconciliation and fixtures | Closed for DE-06B rules |
| Incremental correctness | Reuse or rebuild selected evidence | Unchanged reuse only | Incremental versus clean rebuild | Sequence comparison | Closed |
| Validation reporting | Scenario runner recorded passed with limitation notes | Original `de06b-evidence` | Explicit unexecuted outcomes | Corrected DE-06B reporting; preserved original file | Closed |

Implementation defects found and corrected:

- Completeness scoped status was overwritten by the observation envelope.
- Workspace tags were never extracted.
- Permission processing before inventory created duplicate Unknown artifacts for known reports.
- Quality issues for the same unresolved reference collided on primary key.
- Quality provenance for Unknown artifacts used an unrelated first observation.
- Current artifact views mixed observation rows with identity rows.
- Promotion deleted current output before replacement.

Missing coverage added:

- `kinfield-silver-validation-1` fixtures through Bronze persistence and `BronzeEvidenceReader`
- Scenarios E, G, P, and S
- Multi-timestamp historical cutoffs
- Incremental versus full rebuild comparison
- Interrupted transformation recovery

## Baselines

- `kinfield-evidence-4` remains the authoritative historical analytical baseline.
- `kinfield-metadata-acquisition-1` remains the integrated metadata acquisition baseline.
- `kinfield-silver-validation-1` is an isolated validation baseline and is not publication eligible.

## Scope retained

The approved 85-table architecture, ten DE-06A decisions, 21 implemented tables, and `data_quality_issue` remain in place. No DE-06C structural parsing, binding resolution, Gold cutover, or portfolio website changes were made.

## Reproducible commands

```text
python validation/generate_silver_validation_1.py runtime/silver-validation-1
python -m platform_intelligence --project . --runtime runtime/silver-validation-1 transform-silver-v2 --bronze runtime/silver-validation-1 --baseline kinfield-silver-validation-1 --output runtime/silver-v2-validation
python -m platform_intelligence --project . --runtime runtime/de05-samples transform-silver-v2 --bronze runtime/de05-samples --baseline kinfield-metadata-acquisition-1 --output runtime/silver-v2
python validation/validate_de06b1.py
python validation/run_de06b1_incremental.py
python validation/validate_de06b1_publication.py
python validation/measure_de06b1.py
python validation/run_de06b1_regression.py
python validation/run_de06b1_legacy_export.py
```
