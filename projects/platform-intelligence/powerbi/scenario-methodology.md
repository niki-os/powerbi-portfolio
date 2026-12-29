# Scenario methodology

Official assessment tables are not filtered by scenario parameters. Default scenario inputs reproduce the stored official result.

## Inputs

- Six subject relative weights. Default 1. Effective weight is the selected weight divided by the sum of the six weights. All-zero weights are invalid. Negative weights are not offered.
- KPI weights apply to one selected subject at a time. Default 1. A zero KPI weight excludes that KPI from the alternative subject score.
- `Scenario Ratio Input` supplies a hypothetical ratio from 0.00 to 1.00 in steps of 0.01.
- `Scenario Quantity Input` supplies a hypothetical count, views-per-create value, or demonstration-dollar value from 0 to 400.
- `Scenario Policy` is Official, Stricter, or More lenient.
- `Scenario Remediation` assumes selected confirmed conditions are resolved in the scenario only.

## Scoring

The scenario engine interpolates the imported curve points. It does not keep a second set of official thresholds.

Special cases:

- Active monthly users are scored as attainment against the stored applicable target.
- Consumption with creation uses the views-per-create curve. Consumption with zero creation uses the no-creation curve and does not invent a ratio.
- December incident frequency uses the exported partial-month curve.
- Workload alignment below 0.70 uses the imported below-first-point score of 0.

## Policy limits

Arbitrary curve editing is not implemented. Stricter and More lenient adjust the scoring input by 20 percent in the direction that makes the official curve harder or easier. Target-range KPIs keep the official curve under those policy choices. Official historical configuration is unchanged.

## Incomplete assessments

Official incomplete assessments stay incomplete. Scenario platform scores are withheld. Hypothetical values are not treated as recovered evidence.

## Critical caps

A scenario applies the lowest remaining confirmed cap. Removing a cap does not raise a score that is already below the cap. Canonical evidence is not modified to demonstrate this.
