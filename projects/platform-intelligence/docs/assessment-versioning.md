# Assessment versioning

Official historical scores are stored with:

- Assessment date
- Assessment version
- Evidence-generation version
- Evidence cutoff
- Scoring configuration version
- Scoring run identifier

Original assessments use `kinfield-assessment-1`. Restated 31 August uses `kinfield-assessment-1-restated` and points at the superseded version. Restatement preserves the original August rows.

Selection rules:

- Original historical assessment: `kinfield-assessment-1` for that date.
- Latest restated assessment: the restated version when one exists, otherwise the original.
- Official assessment under the applicable configuration: the selected assessment version scored with `kinfield-score-1`.
- Alternative configuration evaluation: the same actuals scored with another configuration identifier, stored separately.

A new scoring configuration does not rewrite previously published official scores. An identical rerun of the same logical inputs replaces the same official rows and does not append duplicates.

Simulated publication time comes from the assessment run. Actual execution time is the local scoring clock and is stored only on the scoring manifest.
