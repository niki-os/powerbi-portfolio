# Analytical validation results

Executed on 18 December 2026 from `projects/platform-intelligence`.

The independent checker reads Silver tables and `config/analytics.json`. It does not import `platform_intelligence.gold.kpis`.

| Measure | Result |
| --- | --- |
| KPI-assessment combinations | 154 |
| Independently recomputed | 154 |
| Matched | 154 |
| Failed | 0 |
| Not independently verified | 0 |
| Scores calculated | 0 |

The checker compares evidence status and, where an actual is defined, the numeric actual within 0.0001. Observed actuals on insufficient orphan, personal-sharing, and workload rows are compared as well. Count KPIs are reconciled to contributing-entity rows. The published matrix is in the analytical output directory, not in Git. The machine-readable contract is `validation/expected_analytics.json`.

Known coverage outcomes confirmed by the checker:

- Unused content is insufficient on 31 Aug, 30 Sep, and 31 Oct.
- August active users are insufficient.
- November gateway availability is insufficient.
- No KPI score, subject score, platform score, or letter grade was calculated.

The full pytest suite after this phase was 59 executed, 59 passed, 0 failed, 0 skipped.
