# Semantic model validation

Live DAX was executed in Power BI Desktop against the imported model. Expected values come from `validation/expected_analytics.json` and `validation/expected_scoring.json`. Production DAX was not used to create those expected values.

Tolerance: 1e-9 for stored scores and actuals.

## Official results

| Check | Result |
| --- | --- |
| Default assessment | 15 December 2026, score 72.07345046144953, grade C |
| Eight platform rows | Match stored official scores, including blank August scores |
| December subject scores | Match the six independent subject scores |
| 176 KPI actuals | Match `expected_analytics.json` |
| 176 KPI scores | Match `expected_scoring.json` |
| 48 subject scores | Match `expected_scoring.json` |
| December scored KPIs | 22 |
| December critical conditions | 0 |
| December partial month | True |
| July / November / both August versions | 1 / 2 / 2 / 2 confirmed conditions |
| August bounds | Original 45.51369440630509 to 79; restated 62.89756078867894 to 75.39756078867894 |
| Multiple assessment selection | Official platform score is blank |
| September previous complete assessment | July, 63.914302809945916 |
| September previous chronological assessment | Restated August, official score blank |

## Scenario results

| Check | Result |
| --- | --- |
| Default December scenario | 72.07345046144953, matches official |
| FinOps relative weight 2 | Official score unchanged; scenario score 67.33618004237704 |
| All subject weights 0 | Scenario is invalid |
| Unused content hypothetical 0.10 / 0.30 / 0.60 | 100 / 60 / 0 |
| Official unused-content score during hypothetical | Unchanged at 81.19402985074626 |
| Model reuse hypothetical 0.25 | 60 |
| Concentration hypothetical 0.30 | 49.999999999999986 |
| Inventory KPI weight 1 set to 0 | Scenario subject score 42.347020933977454; official subject score unchanged |
| Incomplete August scenario | Platform score withheld |
| November weight scenario raising uncapped score | Uncapped 95.12660855126609, capped 79 |
| One of two November conditions remediated | Still 79 |
| Both November conditions remediated | 95.12660855126609 |
| Cap removed while uncapped score is below 79 | Score remains 68.72356836013617 |

## Not claimed

Report page rendering was not validated. The report is a blank shell.
