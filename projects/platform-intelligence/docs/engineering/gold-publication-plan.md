# Gold publication plan

DE-07A does not publish fabricated Gold rows and does not overwrite existing Power BI export samples.

## Future repository-browsable structure

After implementation, publish actual generated fictional Gold outputs under a dedicated Gold sample path, separate from:

- `sample-data/` Power BI exports
- `sample-data/silver/` Silver samples

Proposed contents:

- Baseline-isolated Gold tables
- Assessment identity files
- Original and restated assessment distinctions
- Deterministic samples
- Relational closure extracts
- Restricted metadata exclusions
- Reproduction instructions
- Sample manifests
- Integrity hashes

## Rules

- Use actual transformed fictional evidence.
- Do not publish fabricated example rows as transformed evidence.
- Preserve `kinfield-evidence-4` isolation.
- Do not publish restricted expressions or definition payloads.
- Do not modify the portfolio website during DE-07A.
- DE-07P owns portfolio publication after Gold implementation and validation.
