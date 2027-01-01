# Gold KPI contract reconciliation

Contract status: approved historical definitions preserved. DE-07B.1 reconciled documentation and machine-readable references without changing thresholds, curves, weights, grades, or KPI definitions.

## Authoritative sources

Numeric thresholds remain in the existing configuration sources:

- `config/analytics.json`
- Silver `governance_policy.policy_document`
- Silver `freshness_requirement.required_freshness_hours`
- Legacy Gold `src/platform_intelligence/gold/kpis.py`

`config/contracts/gold/implemented-kpi-contracts.json` records the seven implemented KPI identities, versions, populations, evidence requirements, and configuration references. It is not a competing numeric source of truth.

Metric definition version remains `kinfield-assessment-1`. Business rule version for Gold v2 candidates is `kinfield-gold-rules-de07b1-1`. Analytical contract version is `gold-analytical-de07b1-1`.

## Resolved discrepancies

| Reported discrepancy | Authoritative Kinfield rule | Disposition |
| --- | --- | --- |
| Daily model freshness 36 hours | Per-model `required_freshness_hours`; Kinfield daily models use 24 hours | Earlier prompt wording is superseded. Threshold unchanged. |
| Weekly model freshness eight days | Per-model `required_freshness_hours`; Kinfield weekly models use 168 hours | Earlier prompt wording is superseded. Threshold unchanged. |
| Individual access more than five users | Policy `max_direct_users=8`; violation when distinct direct non-administrator users `> 8` | Earlier prompt wording is superseded. Threshold unchanged. |
| Per-model freshness | Approved implemented rule | Confirmed from freshness requirements and legacy Gold. |
| Eight-user access limit | Approved implemented rule | Confirmed from governance policy and legacy Gold. |

## Implemented KPI contracts

| KPI | Authoritative location | Threshold and boundary | Missing evidence |
| --- | --- | --- | --- |
| Unused content rate | `implemented-kpi-contracts.json`, `analytics.json` `unused_observation_days=90` | Age `>= 90` days and complete 90-day coverage | Incomplete coverage is insufficient, not unused |
| Stale content rate | `freshness_requirement.required_freshness_hours` | Hours since last successful refresh `>` required hours | Missing or truncated history is insufficient |
| Orphaned content rate | ownership registry and employment evidence | Confirmed absence of a valid owner | Missing ownership is unknown, not confirmed orphaned |
| Individual access policy violation rate | `governance_policy.max_direct_users=8` | Count `> 8` | Missing assessment-date access is unknown; missing share `> 10%` makes the KPI unavailable |
| Personal workspace sharing rate | approved personal-sharing contract | Non-owner access or item permission | Empty confirmed personal population is not applicable; incomplete inventory is insufficient |
| Non-compliant workspace rate | required tag `Kinfield-Governed` plus enabled administrator | Missing tag or missing valid administrator | Missing assessment-date access or tags is insufficient |
| Elevated access sprawl | approved external-admin registry and member-admin baseline of 1 | Unapproved guest admin or member admin count `> 1` | Missing assessment-date access is unknown; incomplete registry is unknown authorization |

Historical definitions remain unchanged. Candidate Gold v2 results are not replacement official assessments.
