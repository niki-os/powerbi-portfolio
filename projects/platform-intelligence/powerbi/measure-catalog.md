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

## Optimization

Improvement measures read one stored opportunity at a time: `Current KPI Score`, `Target KPI Score`, `Potential KPI Score Gain`, `Potential Subject Score Gain`, `Potential Uncapped Platform Gain`, `Potential Official Platform Gain`, `Potential Platform Score`, `Improvement Opportunity Rank`, `Critical Cap Impact on Improvement`, `Improvement Target Display`, `Improvement Action Description`.

Scenario measures: `Scenario KPI Actual`, `Scenario KPI Score`, `Scenario KPI Score Change`, `Scenario Effective KPI Weight`, `Scenario Subject Score`, `Scenario Subject Score Change`, `Scenario Effective Subject Weight`, `Scenario Uncapped Platform Score`, `Scenario Critical Cap`, `Scenario Platform Score`, `Scenario Platform Grade`, `Scenario Platform Score Change`, `Scenario Weighted Evidence Coverage`, `Scenario Status`, `Scenario Description`, `Scenario Is Valid`, `Scenario Is Modified`.

## Presentation

`Platform Overview Insight`, `Subject Insight`, `Scenario Insight`.

`KPI Actual` uses a dynamic format string. Ratio actuals display as percentages. Scores stay numeric scores.
