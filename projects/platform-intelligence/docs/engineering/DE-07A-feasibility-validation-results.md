# DE-07A feasibility validation results

These results are isolated feasibility validation. They are not production Gold validation.

## Executed

- Repository verification at `35f6b164ee16fc8fefffc10ed8d1f38ef65f8b84` on `feature/de-04.1`
- Bronze supplementary payload inspection
- Silver v2 DuckDB queries against historical `kinfield-evidence-4`
- Legacy Gold December 15 actual extraction
- 15 representative consumption queries
- Follow-up attribution, ownership, capacity, and licensing queries
- Hash preservation checks

Evidence files:

- `docs/engineering/de07a-evidence/feasibility-validation.json`
- `docs/engineering/de07a-evidence/followup-queries.json`

Non-production scripts:

- `validation/run_de07a_feasibility.py`
- `validation/query_de07a_followup.py`

## Assertions

All executed feasibility assertions passed, including attribution counts, Bronze field presence, missing telemetry distinct from zero, CU-seconds absent, and hash preservation.

Failed assertions: none.

## Representative query results

- Activity classification: consumption 19,953; creation 36; maintenance 4; administration 3; unclassified 1
- Attribution kinds match DE-06F
- Refresh status: Completed 2,868; Failed 6; Unknown 7; both timestamps present on 2,874 of 2,881 refreshes
- Bindings: resolved 1,370; unresolved 1,370
- Gateway intervals: available 12,401; unavailable 22; unknown 5; planned maintenance 4
- Capacity: missing telemetry 1; throttled 121; none observed 24,358
- ViewReport by month from April through December, including December 1,683 views
- Historical licenses: 528 `legacy_license_details` POWER_BI_PRO rows
- Completeness records include complete, complete_empty, missing, partial, unavailable, and unsupported states

## Unsupported questions

- Field-level, measure-level, visual-level, and page-level consumption
- CU-seconds efficiency
- Employment-based orphan refinement

## Unexecuted

- Production Gold transformations
- Replacement official KPI assessments
- Scoring redesign
- Power BI model modification
- Independent production Gold validators

## Hash preservation

- Analytics hash preserved: `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`
- Scoring hash preserved: `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`
- December 15 score remains `71.64272297979521`
- Expected results were not regenerated

## Material Silver defects

Thirteen dropped Gold-critical attributes were confirmed. Bronze still contains the source fields. These defects block faithful reproduction of several approved KPIs from current Silver v2 tables.

## KPI readiness after DE-07A

| KPI | Existing definition preserved | Historical evidence | Compatibility | Remaining work | Owner decision |
| --- | --- | --- | --- | --- | --- |
| Unused content rate | Yes | Activity present; lifecycle timestamps dropped | Compatible if lifecycle restored and unresolved attribution is not treated as unused | DE-07B | D-07A-ATTR-01 |
| Stale-content rate | Yes | Refresh present; refresh_dependent dropped | Blocked until Silver correction | DE-07B/C | Silver correction |
| Orphaned content rate | Yes | Ownership status dropped; employment absent | Blocked until Silver correction | DE-07B | Silver correction |
| Individual access policy violation rate | Yes | Access present; typed exceptions dropped | Blocked until Silver correction | DE-07B | Silver correction |
| Personal workspace sharing rate | Yes | Access and permissions present | Compatible | DE-07B | None |
| Non-compliant workspace rate | Yes | Access and tags present; typed exceptions dropped | Blocked until Silver correction | DE-07B | Silver correction |
| Elevated access sprawl | Yes | Roles present; admin workspace scope dropped | Blocked until Silver correction | DE-07B | Silver correction |
| Refresh failure rate | Yes | Refresh events present | Compatible | DE-07C | None |
| Long-running refresh rate | Yes | Timestamps present; duration threshold dropped | Blocked until Silver correction | DE-07C | Silver correction |
| Model reuse rate | Yes | Bindings present; exception type dropped | Blocked until Silver correction | DE-07C | Silver correction |
| Gateway dependency rate | Yes | Architecture present | Compatible with documented acquisition limits | DE-07C | None |
| Incident frequency | Yes | Incident observations present | Compatible | DE-07C | None |
| Gateway availability | Yes | Intervals present | Compatible | DE-07C | None |
| Capacity throttling rate | Yes | Operation counts present | Compatible | DE-07C | None |
| Active monthly users | Yes | Activity present | Compatible | DE-07D | None |
| Endorsed content consumption | Yes | Historical endorsement present | Compatible | DE-07D | None |
| Consumption-to-creation ratio | Yes | Taxonomy present | Compatible | DE-07D | None |
| Concentration of attention | Yes | Views present | Compatible | DE-07D | None |
| Cost per active user | Yes | Amounts present; period_end dropped | Blocked until Silver correction | DE-07D | Silver correction |
| Unused capacity cost | Yes | Utilization and amounts present; period_end dropped | Blocked until Silver correction | DE-07D | Silver correction |
| Capacity utilization efficiency | Yes | Utilization percentage present | Compatible | DE-07D | None |
| Workload-to-license alignment | Yes | Assignments present; capacity_placement dropped | Blocked until Silver correction and licensing decision | DE-07D | D-07-LIC-01 |

## Owner decision register

1. D-07A-00: DE-06F accepted because the owner issued DE-07A. Recommended: record acceptance.
2. D-07A-01: Approve the proposed reusable Gold architecture. Recommended: approve.
3. D-07A-02: Authorize targeted Silver correction of dropped supplementary attributes. Recommended: approve before DE-07B domain tables.
4. D-07A-ATTR-01: Unused-content model attribution when historical binding is unknown. Recommended: do not treat unresolved attribution as unused, and do not use event model identifiers as fabricated historical bindings unless explicitly approved.
5. D-07-LIC-01: Licensing KPI. Recommended: Option C for Gold architecture and Option A for the official KPI.
6. D-07A-03: Keep `kinfield-evidence-4` as the authoritative baseline. Recommended: approve. Do not promote tenant-state evidence in DE-07A.
7. D-07A-04: Keep official KPI and scoring definitions unchanged. Recommended: approve.

## DE-07B readiness

DE-07B is not ready to begin until the owner approves the architecture, targeted Silver corrections, and outstanding semantic decisions.
