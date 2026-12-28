# Semantic model validation

Live DAX was executed in Power BI Desktop against the imported model after the Prompt 28G.1 evidence-3 refresh. Expected values come from `validation/expected_analytics.json` and `validation/expected_scoring.json`. Production DAX was not used to create those expected values.

Tolerance: 1e-9 for stored scores and actuals.

Loaded model: 52 tables, 33 single-direction relationships, 198 measures. Evidence generation version on the default assessment: `kinfield-evidence-3`.

## Official results

| Check | Result |
| --- | --- |
| Default assessment | 15 December 2026, score 71.51909423507041, grade C |
| Eight platform rows | Match stored official scores, including blank August scores |
| December Inventory Hygiene subject score | 49.815275474479456 |
| December unused / stale / orphan actuals | 0.2708333333333333 / 0.18518518518518517 / 0.07462686567164178 |
| December unused / stale / orphan scores | 65.83333333333334 / 45.925925925925924 / 37.68656716417911 |
| Multiple assessment selection | Official platform score is blank |
| Original August | Incomplete, unused actual blank, bounds 44.12420828132697 to 79 |
| Restated August | Incomplete, unused actual 0.4358974358974359, bounds 57.58306054017923 to 70.08306054017923 |

| Assessment | Official platform score | Grade | Status |
| --- | ---: | --- | --- |
| 2026-06-30 | 60.07525668937586 | D | complete |
| 2026-07-31 | 56.28200905760298 | F | complete |
| 2026-08-31 original | blank | blank | incomplete |
| 2026-08-31 restated | blank | blank | incomplete |
| 2026-09-30 | 62.91124035410517 | D | complete |
| 2026-10-31 | 65.66021745200533 | D | complete |
| 2026-11-30 | 67.93642092293183 | D | complete |
| 2026-12-15 | 71.51909423507041 | C | complete |

## Scenario results

| Check | Result |
| --- | --- |
| Default December scenario | 71.51909423507041, matches official |
| FinOps relative weight 2 | Official score unchanged; scenario score 66.86101756262352 |
| Inventory Hygiene subject weight 0 | Official score unchanged; scenario platform score 75.85985798718862 |
| Unused KPI weight 1 set to 0 | Scenario subject score 41.80624654505252; official subject score unchanged |
| Unused content hypothetical 0.07 | Unused KPI score 100; official unused score unchanged at 65.83333333333334 |

## Inventory Hygiene live DAX

December inventory: 74 items. Usage classification: 35 eligible and used, 13 eligible and unused, 19 new content, 7 outside scope.

Diagnostic filters for unused classification, age bucket, official orphan, stale freshness, item workspace, and model workspace left the official platform score unchanged.

Item workspace `Kinfield | Finance | Close` reduced inventory to 17 and orphans to 4. Model workspace `Kinfield | Operations | Daily` returned 3 stale models. Report workspace filtering changed affected-report counts and left model-grain stale counts unchanged. Unbound Operations models remained visible under the model workspace role and were unmatched under the report workspace role.

November stale diagnostic count is blank because `DISTINCTCOUNT` of an empty stale set returns blank. The official November stale actual is 0.

## Historical Prompt 28C and 28D notes

Earlier presentation checks were captured against evidence-2 scores, including December `72.07345046144953`. Those official values are superseded by the evidence-3 results above. KPI definitions and scoring methodology were not changed.

## Not claimed

These timings and DAX results are from the local Kinfield demonstration model. They are not production validation. Prompt 28H diagnostic visuals were not authored.
