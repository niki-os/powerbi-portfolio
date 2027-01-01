# DE-07B.1 validation results

Candidate Gold v2 results are parallel migration candidates. They are not replacement official assessments.

Original 79-scenario reconciliation: {"Passed": 79}.
Original DE-07B dispositions remain traceable: {"Not applicable": 1, "Partially validated": 13, "Passed": 65}.

| Scenario | Original DE-07B status | DE-07B.1 status | Evidence |
| --- | --- | --- | --- |
| Original versus restated assessment | Passed | Passed | original cutoff 2026-09-01T00:00:00Z; restated cutoff 2026-09-16T00:00:00Z |
| Historically renamed entity | Partially validated | Passed | Isolated fixture V01 passed. Historical note: renamed workspaces none observed; identities remain distinct |
| Historical workspace classification | Passed | Passed | June classifications Counter({'shared': 18, 'personal': 6}) |
| Missing temporal evidence | Partially validated | Passed | Isolated fixture V02 passed. Historical note: lifecycle rows without creation timestamp 0 |
| Complete-empty evidence | Passed | Passed | complete-empty permission rows 26 |
| Observed zero | Passed | Passed | December personal sharing numerator is an observed zero |
| Unavailable evidence | Passed | Passed | non-available KPI dispositions 5 |
| Non-applicable population | Passed | Passed | Original August unused content is insufficient because 90-day coverage is incomplete |
| Deterministic analytical identity | Passed | Passed | Eight deterministic assessment keys |
| Late-arriving older evidence | Passed | Passed | August original attribution 21033; restated 21169 |
| Newly created content | Passed | Passed | new content rows 85 |
| Historically deleted content | Passed | Passed | deleted lifecycle rows 24 |
| Known creation timestamp | Passed | Passed | lifecycle rows with creation timestamp 470 |
| Unknown creation timestamp | Partially validated | Passed | Isolated fixture V03 passed. Historical note: unknown creation rows 0 |
| Exact inactivity | Passed | Passed | exact inactivity rows 318 |
| Bounded inactivity | Passed | Passed | bounded inactivity rows 11 |
| Unknown inactivity | Passed | Passed | unknown inactivity rows 141 |
| Complete 90-day coverage | Passed | Passed | complete coverage rows 417 |
| Incomplete 90-day coverage | Passed | Passed | incomplete coverage rows 53 |
| Verified event-level model consumption | Passed | Passed | event-level consumption rows 102185 |
| Historical binding fallback | Passed | Passed | indirect model consumption rows 7 |
| Unresolved ExportReport attribution | Passed | Passed | unresolved attribution rows 67 |
| Competing structural candidate exclusion | Passed | Passed | competing structural rows 66 |
| Duplicate event prevention | Passed | Passed | consumption-eligible attribution keys are unique within assessment |
| Cross-workspace model consumption | Passed | Passed | cross-workspace stale diagnostic rows 38 |
| Exact 90-day eligibility boundary | Passed | Passed | content aged exactly 90 days 2 |
| Daily threshold boundary | Passed | Passed | freshness uses per-model required_freshness_hours from the approved contract |
| Weekly threshold boundary | Passed | Passed | weekly or >=168 hour requirements 128 |
| Latest failed refresh following a successful refresh | Passed | Passed | models with later non-success attempt and retained success 8 |
| Missing refresh history | Partially validated | Passed | Isolated fixture V04 passed. Historical note: missing refresh history rows 0 |
| Truncated refresh history | Partially validated | Passed | Isolated fixture V05 passed. Historical note: truncated refresh history rows 0 |
| Non-refresh-dependent model | Passed | Passed | refresh not required rows 8 |
| Unknown refresh dependency | Partially validated | Passed | Isolated fixture V06 passed. Historical note: unknown dependency rows 0 |
| Stale model with multiple reports | Passed | Passed | stale models with multiple reports 3 |
| Stale model without associated reports | Passed | Passed | stale models without reports 18 |
| Cross-workspace report-model relationship | Passed | Passed | cross-workspace diagnostic rows 38 |
| Active employee owner | Passed | Passed | active employee ownership rows 395 |
| Departed owner | Passed | Passed | departed owner rows 15 |
| Multiple owners | Partially validated | Passed | Isolated fixture V07 passed. Historical note: multi-owner artifact assessments 0 |
| Approved service identity | Passed | Passed | active service owner rows 20 |
| Approved group | Passed | Passed | active group owner rows 16 |
| Confirmed absent owner | Passed | Passed | absent owner rows 8 |
| Missing ownership evidence | Partially validated | Passed | Isolated fixture V08 passed. Historical note: unknown ownership rows 0 |
| Unknown ownership status | Partially validated | Passed | Isolated fixture V09 passed. Historical note: unknown ownership classifications 0 |
| Historical ownership change | Passed | Passed | owner identity or status changes across assessments |
| Exactly five direct non-admin users | Partially validated | Passed | Isolated fixture V10 passed. Historical note: workspaces with exactly five direct non-admin users 0; approved threshold remains max_direct_users=8 |
| More than five direct non-admin users | Passed | Passed | workspaces over approved max_direct_users=8: 9; prompt wording of more than five is not the approved Kinfield contract |
| Duplicate direct assignments | Passed | Passed | workspace role assignments are unique at assessment, workspace, principal, and role |
| Group assignment exclusion | Passed | Passed | group assignment rows 8 |
| Administrator assignment exclusion | Passed | Passed | administrator roles are retained as access evidence and excluded from direct non-admin counts |
| Approved scoped exception | Passed | Passed | applicable exceptions 43 |
| Unrelated exception | Passed | Passed | exceptions remain typed and workspace-scoped |
| Expired exception | Passed | Passed | exceptions outside effective period 21 |
| Unknown exception approval | Partially validated | Passed | Isolated fixture V11 passed. Historical note: unknown approval exceptions 0; historical registry records carry explicit approval_status |
| Complete-empty permissions | Passed | Passed | complete-empty permission rows 26 |
| Missing permission extraction | Passed | Passed | missing access extracts 2 |
| Personal workspace artifact sharing | Passed | Passed | shared personal workspaces 21 |
| Personal workspace workspace-level sharing | Passed | Passed | shared-workspace viewer assignments 7 |
| Multiple shared artifacts in one workspace | Passed | Passed | Shared-both personal workspace is counted once |
| No personal workspaces | Not applicable | Passed | Isolated fixture P01 passed. Historical note: Kinfield historical assessments contain personal workspaces |
| Missing administrator evidence | Partially validated | Passed | Isolated fixture V12 passed. Historical note: missing access is classified unavailable rather than confirmed absent administrator |
| Confirmed missing required administrator | Passed | Passed | workspaces missing enabled admin 16 |
| Missing tag evidence | Passed | Passed | missing tag evidence rows 0 |
| Confirmed missing required tag | Passed | Passed | workspaces missing required tag 16 |
| Multiple violations in one workspace | Passed | Passed | workspaces with admin and tag violations 8 |
| Administrator within approved baseline | Passed | Passed | shared workspaces within baseline 133 |
| Administrator beyond approved baseline | Passed | Passed | elevated violation workspaces 3 |
| Workspace-scoped external approval | Passed | Passed | authorized external admin rows 8 |
| External administrator in another workspace | Passed | Passed | unauthorized external admin rows 3 |
| Unknown administrator approval status | Partially validated | Passed | Isolated fixture V13 passed. Historical note: unknown authorization rows 0; registry presence is treated as approval under the approved legacy contract |
| All eight historical contexts | Passed | Passed | assessment context rows 8 |
| All 56 KPI-assessment dispositions | Passed | Passed | KPI rows 56 |
| Independent numerator and denominator reconciliation | Passed | Passed | independent failures 0 |
| Legacy-to-v2 differences | Passed | Passed | August governance differences were independently reconciled to assessment-date access evidence; last-known 24 August facts remain diagnostic |
| Referential integrity | Passed | Passed | Gold quality checks require unique keys, assessment isolation, and 56 KPI dispositions |
| Incremental equivalence | Passed | Passed | Incremental rebuild of assessment partitions matched a clean full rebuild after documented execution-field normalization. Unchanged inputs reused current output. Failed persistence and promotion preserved previous current output. Changed fixture rule configuration invalidated reusable output. |
| Failed output promotion | Passed | Passed | failed promotion preserved previous current output |
| Publication correspondence | Passed | Passed | Published historical and fixture Gold samples match their manifests and remain labeled parallel migration candidates. |
| Authoritative legacy regression | Passed | Passed | December 15 score 71.64272297979521 |

## Isolated fixture scenarios

Passed: 49. Failed: 0.

| ID | Purpose | Status |
| --- | --- | --- |
| V01 | Historically renamed entity | Passed |
| V02 | Missing temporal evidence | Passed |
| V03 | Unknown creation timestamp | Passed |
| V04 | Missing refresh history | Passed |
| V05 | Truncated refresh history | Passed |
| V06 | Unknown refresh dependency | Passed |
| V07 | Multiple owners | Passed |
| V08 | Missing ownership evidence | Passed |
| V09 | Unknown ownership status | Passed |
| V10 | Individual access threshold boundary | Passed |
| V11 | Unknown exception approval | Passed |
| V12 | Missing administrator evidence | Passed |
| V13 | Unknown administrator approval status | Passed |
| P01 | Confirmed empty personal workspace population | Passed |
| P02 | Unknown personal workspace population | Passed |
| A01 | Complete assessment-date access snapshot | Passed |
| A02 | Older complete snapshot with missing assessment evidence | Passed |
| A06 | Complete empty access collection | Passed |
| A07 | Incomplete access collection | Passed |
| A08 | Unauthorized access extraction | Passed |
| A04 | Assignment removed before assessment | Passed |
| A05 | Assignment added after assessment | Passed |
| A11 | Expired exception | Passed |
| A13 | Workspace-scoped administrator approval | Passed |
| A14 | Complete approval registry with confirmed absence | Passed |
| A15 | Incomplete approval registry with unknown authorization | Passed |
| H08 | Two distinct entities with the same name | Passed |
| H02 | Explicitly cleared attribute | Passed |
| H01 | Later partial observation omits previously known attribute | Passed |
| H04 | Attribute becomes unknown | Passed |
| H03 | Complete observation explicit null | Passed |
| A03 | Authoritative effective-dated assignment covering the assessment | Passed |
| A10 | Original versus restated evidence cutoff | Passed |
| A09 | Late-arriving older observation does not rewrite assessment-date access | Passed |
| H06 | Partial collection cannot establish removal | Passed |
| H10 | Conflicting source authority prefers Fabric workspace evidence | Passed |
| H11 | Observation missing required temporal evidence | Passed |
| H09 | Late-arriving older observation | Passed |
| I01 | Exact inactivity despite earlier coverage gap | Passed |
| I02 | Bounded inactivity after subsequent coverage gap | Passed |
| I03 | Known consumption on assessment date | Passed |
| I05 | No observed consumption with complete lifetime coverage | Passed |
| I05b | No observed consumption without complete lifetime coverage | Passed |
| I06 | No observed consumption with limited lifetime coverage | Passed |
| I09 | Exact inactivity with insufficient official KPI coverage | Passed |
| I10 | Exact 90-day KPI eligibility boundary | Passed |
| I08 | Unresolved model attribution is not confirmed non-consumption | Passed |
| I03b | Known consumption on assessment date is exact inactivity | Passed |
| I04 | Complete coverage after known consumption | Passed |

## Independent validation

56 historical KPI-assessment dispositions independently validated. Failures: 0.

## Incremental and recovery

Incremental equivalence: Passed. Fail-closed persistence and promotion: Passed. Changed fixture rule configuration invalidated reusable output.

## Historical legacy regression

Official December 15 score: 71.64272297979521. Analytics hash: `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`. Scoring hash: `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`. Expected results were not regenerated.
