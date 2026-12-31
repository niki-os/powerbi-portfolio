# Silver final publication results

Publication remains limited to approved fictional baselines. Restricted tables are unpublished. Power BI export samples were not overwritten.

| Baseline | Destination | Sampling |
| --- | --- | --- |
| `kinfield-metadata-acquisition-1` | `sample-data/silver` | Full tables |
| `kinfield-evidence-4` | `sample-data/silver/baselines/historical-kinfield-evidence-4` | Deterministic representative sample, 250-row cap |
| `kinfield-silver-operational-validation-1` | `sample-data/silver/baselines/operational-validation` | Full or sampled |
| `kinfield-silver-integration-validation-1` | `sample-data/silver/baselines/integration-validation` | Full |

Historical samples include August 15 recovery events and the missing-telemetry capacity observation. Integration samples include incident progression, disabled plans, and attribution cases.

Each destination contains 89 table dispositions, including 3 restricted unpublished tables. Publication validation: `de06f-evidence/publication-validation.json`.

Reproduction:

```text
python -m platform_intelligence --project . publish-silver-samples --baseline kinfield-evidence-4 --silver runtime/de06f-historical-silver --destination sample-data/silver/baselines/historical-kinfield-evidence-4
```
