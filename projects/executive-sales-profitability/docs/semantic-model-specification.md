# Semantic model specification

Import model `ExecutiveSalesProfitability`, compatibility level 1606, culture `en-US`. Implicit measures are off. Automatic date tables are off. The report project is a blank page so the model can be opened in Power BI Desktop. No executive visuals are built yet.

`validation/expected_values.json` is the numeric contract. JSON `null` is a blank measure, not zero. Live DAX results are in [semantic-model-validation.md](semantic-model-validation.md). Measure names and folders are in [dax-measure-catalog.md](dax-measure-catalog.md).

## Tables

| Table | Rows | Role |
| --- | --- | --- |
| FactSales | 12,000 | One order line |
| FactBudget | 575 | One month, category, and region |
| DimProduct | 24 | Product. Category key is hidden |
| DimCustomer | 80 | Account and segment |
| DimCategory | 4 | Filters sales through the product and budget directly |
| DimRegion | 4 | Filters both facts |
| DimChannel | 3 | Filters sales only |
| DimDate | 1,096 | 1 January 2024 through 31 December 2026, marked as the date table |
| Metrics | 1 | All report measures |
| Bridge Step | 5 | Disconnected steps for the gross profit bridge |
| Time Comparison | 8 items | One calculation group, precedence 10 |

`DimDate` includes 29 February 2024. Month name sorts by month number. Year-month sorts by `Year Month Sort`. Category, region, channel, and product sort by their hidden sort columns.

The as-of date is 30 November 2026. It is a measure, `As Of Date`, and the same date literal in the reporting and prior-year filters. It does not use `TODAY()`.

## Relationships

All nine relationships are many-to-one and filter from the dimension toward the fact. There is no bidirectional relationship, no many-to-many relationship, and no relationship between the two facts.

```mermaid
flowchart LR
  DimDate --> FactSales
  DimDate --> FactBudget
  DimCategory --> DimProduct
  DimProduct --> FactSales
  DimCategory --> FactBudget
  DimCustomer --> FactSales
  DimRegion --> FactSales
  DimRegion --> FactBudget
  DimChannel --> FactSales
```

A category filter reaches sales through the product and budget directly. A product filter does not travel back to the category budget. Budget rows relate to the first day of the month.

## Budget grain and coverage

Supported grain is a whole month or coarser, category, and region. The guard checks direct filters on product, customer, segment, channel, and fact keys, and it compares the visible days with the full days of the selected months. `ISINSCOPE` is not the guard.

`Budget Cells Expected` is the cross join of the selected month starts, categories, and regions. It is not a count of stored rows. `Budget Cells Available` is the stored row count, or zero when the grain is supported and no row exists. Official budget, variance, and attainment are blank unless every expected cell exists and the actual amount exists. The available sum stays visible when coverage is incomplete.

The full grid is 576 cells. The file has 575. West × Technology Accessories × January 2024 is the missing cell, so 2024, all of West, all of Technology Accessories, and January 2024 are incomplete. January–November 2026 is 176 of 176.

December 2026 budget is complete and stays on `Budget Net Revenue` for a monthly chart. `Reporting Budget Net Revenue` and `YTD Budget Net Revenue` stop on 30 November 2026, so a year-2026 headline does not include December. December actuals and variance stay blank.

A stored zero would count as coverage and the status would be `Zero budget`. This sample has no zero budget row, so that status was not executed against data.

## Time

Base measures follow the current filter. Use them on the monthly chart.

Reporting measures keep dates on or before 30 November 2026. Prior-year measures shift that capped set back one year and clear other date filters first, so a year or year-month slicer does not wipe the prior year. Year-to-date measures run from 1 January through the earlier of the visible period end and the as-of date.

Under a 2026 year filter, net revenue, prior-year net revenue, and year-to-date net revenue are the January–November comparison. December budget remains available from the uncapped budget measure.

## Calculation group

`Time Comparison` has Current, Prior Year, YoY Change, YoY %, Year to Date, Prior Year to Date, YTD Change, and YTD Change %. Precedence is 10. The Current and YoY % names are the column labels on the calculation-group matrix.

Additive amounts, quantity, order count, margin, discount rate, average order value, and the official budget amounts are shifted. Order count is a distinct count in the shifted period. Margin, discount rate, and average order value are recomputed. Their year-over-year change items are blank. Variance, attainment, percentage points, coverage, bridge, insight, audit, and measures that are already time-shifted return blank on every comparison item.

## Gross profit bridge

Prior-year gross profit plus the change in gross sales, plus prior discounts minus current discounts, plus prior cost minus current cost, equals current gross profit. An increase in discounts or cost reduces profit. The bridge is an accounting identity for the aligned period. It is not a price, volume, or mix analysis, and it is not a budget bridge.

## Insight

`Executive Insight` returns at most two sentences from the same measures as the headlines. The order is no sales, unsupported grain, incomplete or missing budget, zero budget, revenue above budget with margin below plan, revenue growth ahead of profit growth, a large regional share of the revenue change, an opposite discount and margin move, then a short summary. It does not repeat the demonstration disclosure.
