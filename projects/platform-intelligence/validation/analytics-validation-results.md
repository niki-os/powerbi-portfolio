# Analytical validation results

Executed on 28 December 2026 from `projects/platform-intelligence` against `kinfield-evidence-3`.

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

December Inventory Hygiene actuals after the evidence-3 rebuild:

| KPI | Numerator | Denominator | Actual |
| --- | ---: | ---: | ---: |
| Unused content rate | 13 | 48 | 0.2708333333333333 |
| Stale content rate | 5 | 27 | 0.18518518518518517 |
| Orphaned content rate | 5 | 67 | 0.07462686567164178 |

## Regression

Command: `.\.venv\Scripts\python.exe -m pytest -q` from `projects/platform-intelligence` with `KINFIELD_BRONZE=%TEMP%\kinfield-bronze-v3`.

| Measure | Result |
| --- | --- |
| Executed | 93 |
| Passed | 93 |
| Failed | 0 |
| Skipped | 0 |
| Runtime | 818.77 seconds |
