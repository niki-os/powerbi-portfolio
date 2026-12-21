# Analytical validation results

Executed on 21 December 2026 from `projects/platform-intelligence` against `kinfield-evidence-2`.

The independent checker reads Silver tables and `config/analytics.json`. It does not import `platform_intelligence.gold.kpis`.

| Measure | Result |
| --- | --- |
| Original KPI-assessment combinations | 154 |
| Restated August combinations | 22 |
| Independently recomputed | 176 |
| Matched | 176 |
| Failed | 0 |
| Skipped | 0 |
| Not independently verified | 0 |
| Scores calculated | 0 |

The checker compares evidence status and, where an actual is defined, the numeric actual within 0.0001. Count KPIs are reconciled to contributing-entity rows. Additional checks cover recovered August activity, original versus restated August cutoffs, empty license and permission observations, confirmed absent ownership, lifecycle evidence, effective-dated exceptions, and the four critical-condition evidence sets. The machine-readable contract is `validation/expected_analytics.json`. The evidence-1 contract remains in `validation/baseline/`.

Known coverage outcomes confirmed by the checker:

- 30 Jun, 31 Jul, 30 Sep, 31 Oct, 30 Nov, and 15 Dec are complete.
- Original 31 Aug remains incomplete because recovered activity was not yet available and the excess-access extract is missing.
- Restated 31 Aug uses recovered activity and still withholds the access-dependent KPIs.
- No KPI score, subject score, platform score, or letter grade was calculated.

## Regression

Command: `python -m pytest -q` from `projects/platform-intelligence`.

| Measure | Result |
| --- | --- |
| Baseline tests | 59 |
| New tests | 7 |
| Executed | 66 |
| Passed | 66 |
| Failed | 0 |
| Skipped | 0 |
| Not executed | 0 |
| Runtime | 375 seconds |
