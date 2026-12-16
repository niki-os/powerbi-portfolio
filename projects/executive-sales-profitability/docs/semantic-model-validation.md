# Semantic model validation

Live queries ran against the model open in Power BI Desktop after a full refresh. They were not static inspections of the TMDL. The independent contract is `validation/expected_values.json`. Money is accepted within one cent, counts must match exactly, and ratios within 0.0001 before formatting.

The dataset validator was rerun before the model was built. It passed: 12,000 lines, 4,008 orders, 25 slices. Imported row counts after refresh were FactSales 12,000, FactBudget 575, DimDate 1,096, DimProduct 24, DimCustomer 80, DimCategory 4, DimRegion 4, and DimChannel 3.

## Default period

Filter 1 January 2026 through 30 November 2026, and the same result under a 2026 year filter for the reporting measures.

| Measure | Result |
| --- | --- |
| Net revenue | 1,237,645.15 |
| Budget net revenue | 1,078,794.58 |
| Prior-year net revenue | 944,789.76 |
| Gross profit | 334,554.80 |
| Prior-year gross profit | 348,471.46 |
| Revenue change | 31.00% |
| Revenue attainment | 114.72% |
| Gross profit change | -3.99% |
| Gross margin | 27.03% |
| Budget gross margin | 40.79% |
| Margin variance | -13.76 pp |
| Budget coverage | 176 of 176 |
| Orders | 1,422 |
| Quantity | 22,190 |

A 2026 year filter leaves December in the date table. Uncapped budget for that year is 1,148,164.66, which is the January–November budget plus the December budget of 69,370.08. Reporting budget stays 1,078,794.58. December actuals and variance are blank. The monthly budget measure still returns December.

## Gross profit bridge

Default period, live reconciliation of 0.00:

348,471.46 + 368,582.80 − 75,727.41 − 306,772.05 = 334,554.80

The South bridge under the 2026 year filter also reconciled to the current gross profit of 103,864.07.

## Default insight

Under the 2026 year filter:

> From January 2026 through November 2026, net revenue is $1,237,645, 14.7% above budget, while gross margin is 27.0% versus a 40.8% plan. Gross profit is $334,555, 4.0% below the prior-year period.

Other live contexts: South states revenue above budget and margin below plan. Midwest states revenue up 12.0% and gross profit down 17.9%, and does not claim a budget beat. Furniture states revenue down 6.0% and gross profit down 29.2%. Partner and a product say budget is not defined. December 2026 says there are no actual sales. Calendar 2024 says coverage is incomplete and does not show a variance. The missing budget cell says the same and returns available cells of 0.

## Slice checks

These slices were queried live and matched the contract within tolerance. Official budget was blank for incomplete and unsupported slices. December actuals were blank. Bridges that the contract marks as reconciled returned a reconciliation of 0.00.

Passed: unfiltered, full year 2025, January–November 2026, January–November 2025, March 2026, South 2025, Furniture, Technology Accessories, South, and Midwest for January–November 2026, calendar 2024, West, Technology Accessories, West × Technology Accessories, January 2024, the missing cell, December 2026, Partner, Direct, PRD-01, ACCT-001, Public Sector, Wireless Keyboard, that product in 2025, and Disinfectant Wipes in 2026.

Additional live checks that passed: partial March 2026 and a single day return unsupported grain. 2026 Q1 and Furniture × South for January–November return complete budget. A product-and-year grouping returns sales and a blank budget. Prior-year, year-to-date, change, and change percent calculation items match the explicit net revenue measures under both the January–November filter and a 2026 year filter. Order count and quantity match. Margin year-over-year change and a prior-year variance item return blank. Prior-year margin and average order value are recomputed. DimDate is marked as a time table.

Audit gross sales and cost match the stored columns. Discount audit matches after the half-up decimal conversion. The net audit difference observed live was under one cent. The committed gap measures round that difference to the cent. That rounded gap expression was not re-queried after the last edit.

## Not executed

A stored zero budget was not added to the sample, so the zero-budget status and a zero-budget attainment blank were not executed against data. A positive percentage-point value and a formatted zero were not produced by a live slice. The format strings for positive, negative, and zero are on the measures, and the live margin variance for the default period is -13.76 pp. Calculation-item format strings were not read back from a rendered visual. No visual interaction test was run. The report page is blank.

## Counts

25 contract slices executed and passed. Grain, coverage, calculation-group, bridge, insight, row-count, and audit checks above were also executed. One follow-up, the rounded net audit gap, was not re-queried. The zero-budget case was not executed. No executed contract slice failed.
