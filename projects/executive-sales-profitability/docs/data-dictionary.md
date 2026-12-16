# Data dictionary

Import these CSVs. `DimDate` is not a file. The semantic model will calculate the calendar from 1 January 2024 through 31 December 2026.

Money is rounded half up to the cent. Discount rates are stored to four decimal places and stay between 0 and 0.40. Gross profit is not stored.

## Dimensions

| Table | Rows | Key | Columns |
| --- | ---: | --- | --- |
| DimCategory | 4 | CategoryKey | CategoryName, CategorySort |
| DimRegion | 4 | RegionKey | RegionName, RegionSort |
| DimChannel | 3 | ChannelKey | ChannelName, ChannelSort |
| DimProduct | 24 | ProductKey | ProductName, CategoryKey, ListUnitPrice, LaunchDate, DiscontinueDate, ProductSort |
| DimCustomer | 80 | CustomerKey | AccountName, Segment, RegionKey |

Account names are the keys `ACCT-001` through `ACCT-080`. Segments are Enterprise, Mid-Market, Small Business, and Public Sector. Each account has one region.

Categories are Facilities Consumables, Safety Equipment, Furniture, and Technology Accessories. Six products each. Regions are Northeast, Midwest, South, and West. Channels are Direct, Partner, and Ecommerce.

`PRD-06` is discontinued on 30 September 2025. `PRD-23` and `PRD-24` launch on 1 January 2026.

## FactSales

One row is one order line. 12,000 lines and 4,008 orders. Order dates run from January 2024 through 30 November 2026. There are no December 2026 sales.

| Column | Meaning |
| --- | --- |
| SalesLineId | Line key |
| OrderId | Order key. Every line on an order shares one date, account, region, and channel. |
| OrderDate, OrderDateKey | Order date. DateKey is `YYYYMMDD`. |
| ProductKey, CustomerKey, RegionKey, ChannelKey | Foreign keys. Region matches the account. |
| Quantity | Units, a positive integer |
| ListUnitPrice, UnitCost | Price and cost for the line |
| DiscountRate | Share of gross sales |
| GrossSales | Quantity × list price |
| DiscountAmount | Gross sales × discount rate, rounded half up |
| NetRevenue | Gross sales − discount |
| COGS | Quantity × unit cost |

An order can contain more than one line. Order count for a period is the distinct `OrderId` values in that period.

## FactBudget

One row is one month, category, and region. 575 rows, from January 2024 through December 2026.

| Column | Meaning |
| --- | --- |
| BudgetId | Row key |
| MonthStart, MonthStartKey | First day of the month |
| CategoryKey, RegionKey | Budget grain |
| BudgetNetRevenue, BudgetGrossProfit | Planned amounts. Both are positive. Margin is not stored. |

The grid would be 36 × 4 × 4 = 576. The file omits West × Technology Accessories × January 2024 and no other cell. No budget amount is zero. There is no budget by product, account, segment, channel, or day.

## Edge cases

| Case | What the file contains |
| --- | --- |
| Missing budget cell | No row. Actual sales in that cell can still exist. |
| Higher-level total that includes the cell | The other rows are present. Coverage is incomplete. |
| December 2026 | Sixteen budget rows. No sales. |
| New products in 2025 | No sales. |
| Discontinued product in 2026 | No sales. |
| Unsupported grain | No budget columns exist to filter. Do not spread a category budget down. |
