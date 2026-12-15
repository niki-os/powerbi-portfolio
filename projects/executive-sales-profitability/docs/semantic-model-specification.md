# Semantic model specification

Not built yet. This is the contract for the import model. `validation/expected_values.json` is the numeric test file. Blank in that file is JSON `null`, and the model returns blank rather than zero.

## Tables and relationships

Import mode. Implicit measures off. `en-US`. Single-direction relationships.

| From | To | Grain |
| --- | --- | --- |
| FactSales.OrderDateKey | DimDate.DateKey | Many order lines to one day |
| FactBudget.MonthStartKey | DimDate.DateKey | Many budget rows to the first of the month |
| DimCategory.CategoryKey | DimProduct.CategoryKey | One category to many products |
| DimProduct.ProductKey | FactSales.ProductKey | One product to many lines |
| DimCategory.CategoryKey | FactBudget.CategoryKey | One category to many budget rows |
| DimCustomer.CustomerKey | FactSales.CustomerKey | One account to many lines |
| DimRegion.RegionKey | FactSales.RegionKey | One region to many lines |
| DimRegion.RegionKey | FactBudget.RegionKey | One region to many budget rows |
| DimChannel.ChannelKey | FactSales.ChannelKey | One channel to many lines |

A category filter reaches sales through the product and reaches budget directly. A product filter does not travel back to the category budget.

`DimDate` is a calculated date table from 1 January 2024 through 31 December 2026, marked as a date table. The as-of parameter is 30 November 2026.

## Budget behavior

Supported grain is a whole month or coarser, category, and region.

| Situation | Budget amount | Variance and attainment |
| --- | --- | --- |
| Every expected cell exists, and actuals exist | Sum of the stored rows | Actual minus budget, and actual divided by budget |
| One or more expected cells are missing | Available sum is visible, and the official budget measure is blank | Blank |
| Product, account, segment, channel, or a partial month | Blank | Blank |
| No sales in the selection | Budget can still be shown when coverage is complete | Blank |
| Stored budget of zero | Would count as coverage. This sample has none. | Attainment blank |

`Budget Cells Expected` counts the month × category × region combinations in a supported filter. `Budget Cells Available` counts the rows that exist. `Budget Completeness` is available divided by expected. `Budget Is Complete` is true only when those counts match.

Do not compare a full actual total with a budget that is missing a cell. Year 2024, all of West, all of Technology Accessories, and January 2024 are incomplete because they contain the missing cell. January–November 2026 is complete: 176 of 176 cells.

## Measures

Base measures: gross sales, discounts, net revenue, cost of goods sold, gross profit, gross margin, quantity, order count, average order value, and discount rate.

Order count is the distinct order count inside the current filter. A time calculation recalculates that distinct count in the target period. It does not add monthly counts together.

Ratios use `DIVIDE` and return blank when the denominator is blank or zero. Margin and discount rate are weighted by their denominators. They are not averages of line rates.

Budget measures follow the table above. Revenue variance is actual net revenue minus budget net revenue. Margin variance in percentage points is `(actual margin − budget margin) × 100`. A raw difference of -0.02 is the measure value -2.0 and displays as -2.0 pp. The format is not a percent format.

Prior-year and year-to-date versions of net revenue, gross profit, and gross margin are explicit measures. They are the comparison contract for the calculation group.

## Time calculation group

One group, `Time Comparison`, precedence 10.

| Item | Additive money and quantity | Order count | Margin, discount rate, average order value | Variance, attainment, percentage points, completeness |
| --- | --- | --- | --- | --- |
| Current | Aggregate | Distinct orders | Recompute | Explicit current measure |
| Prior year | Same period last year | Distinct orders in that period | Recompute in that period | Blank |
| YoY change | Current minus prior | Difference of the two distinct counts | Blank | Blank |
| YoY change % | Change divided by prior | Change divided by prior | Blank | Blank |
| Year to date | Through the as-of cap when the filter would pass it | Distinct orders in that window | Recompute | Blank |
| Prior year to date | That window one year earlier | Distinct orders in that window | Recompute | Blank |
| YTD change and YTD change % | Same pattern as the year-over-year items | Same pattern | Blank | Blank |

A comparison item returns blank when it cannot be calculated. It does not repeat the current value under a prior-year or year-to-date label.

Dynamic format strings keep currency on money, a number format on quantity and orders, and a percent format on the percent-change items. Percentage-point measures stay on their own format.

## Gross profit bridge

Versus the prior year, for a selection that has both actual periods:

Prior gross profit + change in gross sales + discount effect + cost effect = current gross profit.

The discount effect is prior discounts minus current discounts. The cost effect is prior cost minus current cost. An increase in either one reduces profit. The bridge is an accounting identity. It is not a budget bridge, and it does not separate price, volume, and mix.

## Report filters

Year, region, and category. The monthly chart can focus a month. Channel, segment, and product visuals do not filter budget visuals. The hidden drillthrough, if built, is category or region.
