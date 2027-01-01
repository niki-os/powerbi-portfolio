# Gold metric contracts

Contract status: approved definitions preserved. DE-07B calculated candidate Gold v2 results for the seven assigned KPIs without changing official definitions or publishing replacement official assessments.

Machine-readable metrics: `config/contracts/gold/metric-contracts.json`.

Implemented DE-07B KPI references: `config/contracts/gold/implemented-kpi-contracts.json`. Threshold values remain in `config/analytics.json`, Silver governance policy, and per-model freshness requirements. Earlier prompt wording of 36-hour daily freshness, eight-day weekly freshness, and more than five direct users is superseded.

December 15 legacy actuals below are the current authoritative Gold results. They are comparison baselines, not DE-07A replacements.

## Shared rules

- Assessment date is the as-of date.
- Evidence after the assessment cutoff is excluded.
- A zero denominator is not reported as zero or as a perfect rate.
- Missing evidence is not unused, orphaned, fresh, aligned, or zero cost.
- Partial-month December uses 1 December through 15 December.
- Independent expected results must be derived from Bronze, contracts, and legacy Gold, not from the production transformation under test.

## KPI contracts

### Unused content rate

- Definition: unused eligible shared reports and models divided by eligible items aged at least 90 days.
- Numerator: eligible items with no qualifying consumption in the 90-day window.
- Denominator: eligible items aged at least 90 days.
- Eligibility: shared workspace, lifecycle age at least 90 days, not deleted.
- Exclusions: new content, deleted content.
- Grain: content item and assessment.
- Window: 90 days ending on the assessment date.
- Evidence: lifecycle created and deleted timestamps, complete activity coverage, historical attribution.
- Missing evidence: withhold unused status.
- Zero denominator: not applicable.
- Gold tables: `fact_content_lifecycle`, `fact_content_inactivity`, `fact_activity_attribution`.
- December 15 legacy: 13 / 48 = 0.2708333333333333.
- Independent method: reconstruct lifecycle age and 90-day consumption from Bronze and Silver, treating unresolved model attribution as incomplete.

### Stale-content rate

- Numerator: refresh-dependent models whose latest completed refresh is older than the freshness allowance.
- Denominator: refresh-dependent models with complete refresh history.
- Exclusions: non-refresh-dependent models, including DirectQuery.
- Missing evidence: no successful refresh or missing history is unknown.
- Gold tables: `fact_freshness_requirement`, `fact_model_refresh_state`.
- December 15 legacy: 5 / 27 = 0.18518518518518517.
- Silver dependency: `freshness_requirement.refresh_dependent` is restored. Historical effective dates were not supplied.

### Orphaned content rate

- Numerator: departed, disabled, or confirmed-absent owners.
- Denominator: items with resolved ownership.
- Missing ownership: unknown, not orphaned.
- Gold tables: `fact_ownership_state`.
- December 15 legacy: 5 / 67 = 0.07462686567164178.
- Silver dependency: `ownership_assignment.owner_status` and effective dates are restored. Employment observations remain unavailable.

### Individual access policy violation rate

- Numerator: shared workspaces over `max_direct_users` for Member, Contributor, or Viewer users.
- Denominator: eligible shared workspaces.
- Missing access above 10 percent: unavailable.
- Gold tables: `fact_workspace_access_state`, `fact_governance_exception`.
- December 15 legacy: 0 / 15 = 0.

### Personal workspace sharing rate

- Numerator: personal workspaces with a non-owner assignment or item permission, counted once.
- Denominator: personal workspaces.
- December 15 legacy: 0 / 5 = 0.

### Non-compliant workspace rate

- Numerator: shared workspaces missing an enabled administrator or the required tag, counted once.
- Denominator: eligible shared workspaces.
- December 15 legacy: 3 / 16 = 0.1875.

### Elevated access sprawl

- Numerator: shared workspaces with an unapproved guest administrator or more than one member administrator.
- Denominator: eligible shared workspaces.
- December 15 legacy: 0 / 17 = 0.
- Silver dependency: approved-admin `workspace_id` is restored. Historical approval status was not supplied.

### Refresh failure rate

- Numerator: failed terminal refreshes.
- Denominator: completed and failed refreshes in the month.
- Unknown states excluded.
- December 15 legacy: 0 / 174 = 0.

### Long-running refresh rate

- Numerator: completed refreshes longer than the model duration threshold.
- Denominator: completed refreshes with both timestamps.
- Failed refreshes excluded.
- December 15 legacy: 15 / 174 = 0.08620689655172414.
- Silver dependency: `freshness_requirement.duration_threshold_minutes` is restored.

### Model reuse rate

- Numerator: models bound to at least two reports.
- Denominator: models with at least one binding.
- Exclusions: unbound models and single-report exceptions.
- December 15 legacy: 12 / 19 = 0.631578947368421.

### Gateway dependency rate

- Numerator: cloud-preferred models with a gateway id.
- Denominator: cloud-preferred models.
- December 15 legacy: 1 / 11 = 0.09090909090909091.

### Incident frequency

- Numerator: non-duplicate severity 1 or 2 incidents in configured categories.
- Denominator: none. Count KPI.
- December uses the raw count.
- December 15 legacy: 1.

### Gateway availability

- Numerator: available minutes.
- Denominator: observed minutes after maintenance is removed.
- Unknown or missing minutes above 5 percent: insufficient.
- December 15 legacy: 43198 / 43198 = 1.

### Capacity throttling rate

- Numerator: delayed plus rejected operations.
- Denominator: eligible operations.
- Observed hours below 90 percent: insufficient.
- December 15 legacy: 0 / 21600 = 0.

### Active monthly users

- Numerator: distinct users with a report view in the month through the assessment date.
- December 15 legacy: 15.

### Endorsed content consumption

- Numerator: views of Certified or Promoted reports using endorsement on or before the view.
- Denominator: report views.
- December 15 legacy: 238 / 1683 = 0.1414141414141414.

### Consumption-to-creation ratio

- Numerator: views.
- Denominator: creates.
- Zero creates with positive views: undefined.
- Both counts zero: not applicable.
- December 15 legacy: 1683 / 2 = 841.5.

### Concentration of attention

- Numerator: views in the top workspace set, including cutoff ties.
- Denominator: eligible workspace views.
- December 15 legacy: 766 / 1683 = 0.45513963161021986.

### Cost per active user

- Numerator: demonstration expenditure.
- Denominator: active monthly users.
- Zero users with positive expenditure: unavailable.
- December 15 legacy: 2006 / 15 = 133.73333333333332.
- Silver dependency: expenditure `period_end` is restored.

### Unused capacity cost

- Numerator: estimated unused cost after 30 percent headroom.
- Denominator: capacity expenditure.
- Estimate is not recoverable savings.
- December 15 legacy: 168.7 / 845.0 = 0.19964497041420118.

### Capacity utilization efficiency

- Numerator: healthy provisioned minutes.
- Denominator: observed provisioned minutes.
- December 15 legacy: 43200 / 64800 = 0.6666666666666666.

### Workload-to-license alignment

- Numerator: workspaces meeting both license and placement requirements.
- Denominator: eligible classified workspaces.
- December 15 legacy: 6 / 15 = 0.4.
- Owner decision: D-07-LIC-01 approved Options A and C. Official definition unchanged. Silver `capacity_placement` is restored.

## Reusable measurements versus KPI calculations

Content inactivity intelligence includes last consumption, inactivity days, age, and attribution completeness. The 90-day unused flag is one classification of that intelligence. Capacity hours retain utilization, throttling, missing telemetry, and duration independently of the three capacity KPIs. Entitlement and placement remain separate from the combined licensing KPI.
