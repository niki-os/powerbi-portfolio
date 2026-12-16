# Modeling decisions

These choices refine the approved design. The import model is built. Live results are in [semantic-model-validation.md](semantic-model-validation.md).

## Dataset

The sample is generated, seeded, and small enough to refresh quickly. Public retail extracts would not guarantee the margin, region, and budget patterns, and they would add a distribution question this portfolio does not need.

Sales and budget are separate rules. Budget is a plan from category prices, pre-increase technology costs, and a region mix that expects more Midwest volume and less South volume than 2026 produced. Actual discounts, costs, and demand then diverge from that plan. Totals are not pasted back onto the files.

The 2026 technology budget uses the four continuing products at their earlier unit costs. The two products that launch in January 2026 are outside that plan. Continuing technology products carry a higher 2026 unit cost on the sales lines.

## Budget completeness

Missing, zero, unsupported, and complete are different states.

- Complete means every month × category × region cell in the filter has a row.
- Incomplete means the grain is supported and at least one cell is absent. The only absent cell in this sample is West × Technology Accessories × January 2024. Higher totals that include it are incomplete even though 191 of 192 year-2024 cells exist.
- Zero would be a stored row whose amount is zero. It would count as present. This sample has no such row.
- Unsupported means the filter is a product, account, segment, channel, or a partial month. No budget is allocated down to that level.

Variance and attainment use only complete coverage, and only when actuals exist. Otherwise a nearly complete budget could be compared with a full actual total and look like a miss. The available sum remains visible so the gap can be named. January–November 2026 does not contain the missing cell, so the default headlines can show attainment.

December 2026 is complete budget with no actuals. The monthly trend shows the budget. The variance stays blank, and the year-to-date window stops on 30 November 2026.

## Time calculations

The explicit prior-year and year-to-date measures are the test contract. The calculation group has to match them on those measures.

The group does not pass a current result through under another label. Ratios are recomputed from the numerator and denominator in the target period. Percentage-point, variance, and attainment items are blank on every comparison label, because a prior-year version of an already-compared measure is a different question.

Order count is recalculated as a distinct count. In this sample each order has one date, so a sum of monthly distinct counts happens to equal the period count. That is a property of the file, not the measure pattern.

## Percentage points

Gross margin stays a true ratio: 0.38 formats as 38.0% under a percent format. The percentage-point measure multiplies the ratio difference by 100, so 0.38 minus 0.40 is -2.0, displayed as -2.0 pp. Positive, negative, zero, and blank cases are in `validation/expected_values.json` under `percentage_point_examples`. Real slices add negative and blank results. The hand-worked tests cover all four.

## Implementation notes

A measure cannot sit inside a boolean filter, so the reporting and prior-year filters use the date literal 30 November 2026. `As Of Date` returns that same date for labels. Year-to-date measures read the measure in a scalar expression.

Prior-year calculations clear filters on `DimDate` before applying the shifted dates. A year or year-month slicer would otherwise keep the current year and blank the prior year.

`Budget Cells Available` is zero, not blank, when the grain is supported and the cell is missing. The official budget amount stays blank.

Discount audit converts the line gross to a decimal before half-up rounding. Multiplying two currency values first rounds to four decimals and moves nine lines by one cent.

## Disclosure

One sentence carries the demonstration notice, in the report and later in the case study. Insight text stays on the business result.
