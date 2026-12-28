# Measure catalog

Measures live on `Metrics`.

## Official Assessment

Platform: `Official BI Platform Score`, `Uncapped BI Platform Score`, `Official Platform Grade`, `Assessment Display Period`, `Possible Score Lower Bound`, `Possible Score Upper Bound`.

Subjects and KPIs: `Official Subject Score`, `Official KPI Score`, `KPI Actual`, `KPI Numerator`, `KPI Denominator`, `KPI Display Status`.

Evidence: `Weighted Evidence Coverage`, `Assessment Completeness`, `Assessment Status`, `Applicable KPI Count`, `Scored KPI Count`, `Not Applicable KPI Count`, `Insufficient KPI Count`, `Unavailable KPI Count`, `Available but Not Official KPI Count`.

Critical conditions: `Active Critical Condition Count`, `Unevaluated Critical Condition Count`, `Applicable Critical Cap`, `Critical Cap Reduction`.

History: `Platform Score (Default Trend)`, `Previous Chronological Platform Score`, `Previous Official Platform Score`, `Platform Score Change`, `Baseline Platform Score`, `Platform Score Change Since Baseline`.

September's previous chronological assessment is restated August, whose official score is blank. September's previous complete official assessment is July.

## Operational Diagnostics

`Contributing Entity Count`, `Violating Entity Count`. Numerator contribution rows are the violating entities in the Gold contribution grain.

## Inventory Diagnostics

Inventory: `Inventory Item Count`.

Unused content: `Eligible Item Count`, `Used Eligible Item Count`, `Unused Eligible Item Count`, `Newly Created Item Count`, `Insufficient Evidence Item Count`, `Inventory Item Count % of Grand Total`, `Unused Content Rate Diagnostic`.

Stale content: `Refresh Dependent Model Count`, `Stale Semantic Model Count`, `Fresh Semantic Model Count`, `Insufficient Refresh Evidence Model Count`, `Reports Affected By Stale Models`, `Stale Content Rate Diagnostic`.

Orphaned content: `Ownership Assessed Item Count`, `Orphaned Item Count`, `Valid Ownership Item Count`, `Items Without Active Employee Owner`, `Approved Non Person Ownership Item Count`, `Insufficient Ownership Evidence Item Count`, `Orphaned Content Rate Diagnostic`.

Reconciliation: `Official Unused Content Actual`, `Official Stale Content Actual`, `Official Orphaned Content Actual`. These stored official actuals do not change when diagnostic filters are applied.

## Optimization

Improvement measures read one stored opportunity at a time: `Current KPI Score`, `Target KPI Score`, `Potential KPI Score Gain`, `Potential Subject Score Gain`, `Potential Uncapped Platform Gain`, `Potential Official Platform Gain`, `Potential Platform Score`, `Improvement Opportunity Rank`, `Critical Cap Impact on Improvement`, `Improvement Target Display`, `Improvement Action Description`.

Scenario measures: `Scenario KPI Actual`, `Scenario KPI Score`, `Scenario KPI Score Change`, `Scenario Effective KPI Weight`, `Scenario Subject Score`, `Scenario Subject Score Change`, `Scenario Effective Subject Weight`, `Scenario Uncapped Platform Score`, `Scenario Critical Cap`, `Scenario Platform Score`, `Scenario Platform Grade`, `Scenario Platform Score Change`, `Scenario Weighted Evidence Coverage`, `Scenario Status`, `Scenario Description`, `Scenario Is Valid`, `Scenario Is Modified`.

## Presentation

`Platform Overview Insight`, `Subject Insight`, `Scenario Insight`.

`KPI Actual` uses a dynamic format string. Ratio actuals display as percentages. Scores stay numeric scores.

Scorecard presentation additions for Prompt 28C do not change official scores, grades, ranks, or scenario calculations:

- `History Axis` is a disconnected calculated table with one default-trend row per assessment date. Tooltip charts use `History Axis[Assessment Date]` so the assessment slicer cannot collapse the historical axis to the selected point.
- `Platform Score Tooltip Trend`, `Subject Score Tooltip Trend`, `Platform Score History Selected`, and `Subject Score History Selected` plot history through the selected assessment date. August remains blank when the official score is blank.
- `DimKPI[Opportunity Label]` is a sentence-case label without the KPI sort column. The Scorecard opportunity chart sorts by full-precision `Platform Improvement Points`.
- `Scorecard Priority Insight` writes the Recommended Focus sentence from the top two ranked opportunities. Embedded KPI names use sentence-lowercase wording; chart labels stay sentence case.
- `Platform Score History Status` and `Subject Score History Status` identify incomplete or unavailable history points without plotting a fabricated score.
- `Official Platform Grade In Donut`, `Official Subject Grade In Donut`, and `Scenario Platform Grade In Donut` return a letter only when the corresponding official or scenario score exists.
- `Scorecard Change Line`, `Scorecard Change Color`, `Scorecard Assessment Line`, and `Opportunity Points Display` are display-only.
