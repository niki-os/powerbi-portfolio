# DE-07B validation results

Scenario counts: {"Passed": 65, "Partially validated": 13, "Not applicable": 1}.

| Scenario | Status | Evidence |
| --- | --- | --- |
| Original versus restated assessment | Passed | original cutoff 2026-09-01T00:00:00Z; restated cutoff 2026-09-16T00:00:00Z |
| Historically renamed entity | Partially validated | renamed workspaces none observed; identities remain distinct |
| Historical workspace classification | Passed | June classifications Counter({'shared': 18, 'personal': 6}) |
| Missing temporal evidence | Partially validated | lifecycle rows without creation timestamp 0 |
| Complete-empty evidence | Passed | complete-empty permission rows 26 |
| Observed zero | Passed | December personal sharing numerator is an observed zero |
| Unavailable evidence | Passed | non-available KPI dispositions 1 |
| Non-applicable population | Passed | Original August unused content is insufficient because 90-day coverage is incomplete |
| Deterministic analytical identity | Passed | Eight deterministic assessment keys |
| Late-arriving older evidence | Passed | August original attribution 21033; restated 21169 |
| Newly created content | Passed | new content rows 85 |
| Historically deleted content | Passed | deleted lifecycle rows 24 |
| Known creation timestamp | Passed | lifecycle rows with creation timestamp 470 |
| Unknown creation timestamp | Partially validated | unknown creation rows 0 |
| Exact inactivity | Passed | exact inactivity rows 384 |
| Bounded inactivity | Passed | bounded inactivity rows 23 |
| Unknown inactivity | Passed | unknown inactivity rows 63 |
| Complete 90-day coverage | Passed | complete coverage rows 417 |
| Incomplete 90-day coverage | Passed | incomplete coverage rows 53 |
| Verified event-level model consumption | Passed | event-level consumption rows 102185 |
| Historical binding fallback | Passed | indirect model consumption rows 7 |
| Unresolved ExportReport attribution | Passed | unresolved attribution rows 67 |
| Competing structural candidate exclusion | Passed | competing structural rows 66 |
| Duplicate event prevention | Passed | consumption-eligible attribution keys are unique within assessment |
| Cross-workspace model consumption | Passed | cross-workspace stale diagnostic rows 38 |
| Exact 90-day eligibility boundary | Passed | content aged exactly 90 days 2 |
| Daily threshold boundary | Passed | freshness uses per-model required_freshness_hours from the approved contract |
| Weekly threshold boundary | Passed | weekly or >=168 hour requirements 128 |
| Latest failed refresh following a successful refresh | Passed | models with later non-success attempt and retained success 8 |
| Missing refresh history | Partially validated | missing refresh history rows 0 |
| Truncated refresh history | Partially validated | Historical Kinfield refresh extracts do not include a separately flagged truncated history population |
| Non-refresh-dependent model | Passed | refresh not required rows 8 |
| Unknown refresh dependency | Partially validated | unknown dependency rows 0 |
| Stale model with multiple reports | Passed | stale models with multiple reports 3 |
| Stale model without associated reports | Passed | stale models without reports 18 |
| Cross-workspace report-model relationship | Passed | cross-workspace diagnostic rows 38 |
| Active employee owner | Passed | active employee ownership rows 395 |
| Departed owner | Passed | departed owner rows 15 |
| Multiple owners | Partially validated | multi-owner artifact assessments 0 |
| Approved service identity | Passed | active service owner rows 20 |
| Approved group | Passed | active group owner rows 16 |
| Confirmed absent owner | Passed | absent owner rows 8 |
| Missing ownership evidence | Partially validated | unknown ownership rows 0 |
| Unknown ownership status | Partially validated | unknown ownership classifications 0 |
| Historical ownership change | Passed | owner identity or status changes across assessments |
| Exactly five direct non-admin users | Partially validated | workspaces with exactly five direct non-admin users 0; approved threshold remains max_direct_users=8 |
| More than five direct non-admin users | Passed | workspaces over approved max_direct_users=8: 11; prompt wording of more than five is not the approved Kinfield contract |
| Duplicate direct assignments | Passed | workspace role assignments are unique at assessment, workspace, principal, and role |
| Group assignment exclusion | Passed | group assignment rows 8 |
| Administrator assignment exclusion | Passed | administrator roles are retained as access evidence and excluded from direct non-admin counts |
| Approved scoped exception | Passed | applicable exceptions 43 |
| Unrelated exception | Passed | exceptions remain typed and workspace-scoped |
| Expired exception | Passed | exceptions outside effective period 21 |
| Unknown exception approval | Partially validated | unknown approval exceptions 0; historical registry records carry explicit approval_status |
| Complete-empty permissions | Passed | complete-empty permission rows 26 |
| Missing permission extraction | Passed | missing access extracts 0 |
| Personal workspace artifact sharing | Passed | shared personal workspaces 21 |
| Personal workspace workspace-level sharing | Passed | shared-workspace viewer assignments 7 |
| Multiple shared artifacts in one workspace | Passed | Shared-both personal workspace is counted once |
| No personal workspaces | Not applicable | Kinfield historical assessments contain personal workspaces |
| Missing administrator evidence | Partially validated | missing access is classified unavailable rather than confirmed absent administrator |
| Confirmed missing required administrator | Passed | workspaces missing enabled admin 16 |
| Missing tag evidence | Passed | missing tag evidence rows 0 |
| Confirmed missing required tag | Passed | workspaces missing required tag 16 |
| Multiple violations in one workspace | Passed | workspaces with admin and tag violations 8 |
| Administrator within approved baseline | Passed | shared workspaces within baseline 135 |
| Administrator beyond approved baseline | Passed | elevated violation workspaces 3 |
| Workspace-scoped external approval | Passed | authorized external admin rows 8 |
| External administrator in another workspace | Passed | unauthorized external admin rows 3 |
| Unknown administrator approval status | Partially validated | unknown authorization rows 0; registry presence is treated as approval under the approved legacy contract |
| All eight historical contexts | Passed | assessment context rows 8 |
| All 56 KPI-assessment dispositions | Passed | KPI rows 56 |
| Independent numerator and denominator reconciliation | Passed | independent failures 0 |
| Legacy-to-v2 differences | Passed | August governance differences investigated as historical selection of the 24 August access observation |
| Referential integrity | Passed | Gold quality checks require unique keys, assessment isolation, and 56 KPI dispositions |
| Incremental equivalence | Passed | Incremental rebuild of assessment partitions matched a clean full rebuild after documented execution-field normalization. |
| Failed output promotion | Passed | failed promotion preserved previous current output |
| Publication correspondence | Passed | published Gold sample manifest is present |
| Authoritative legacy regression | Passed | December 15 score 71.64272297979521 |

## Independent validation

56 KPI-assessment dispositions independently validated. Failures: 0.

## Incremental and recovery

Incremental equivalence: Passed. Fail-closed promotion: Passed.

## Historical legacy regression

Official December 15 score: 71.64272297979521. Analytics hash: `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`. Scoring hash: `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`.
