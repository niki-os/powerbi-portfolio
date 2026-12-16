# DAX measure catalog

All measures live on `Metrics`. Expressions are in `ExecutiveSalesProfitability.SemanticModel/definition/tables/Metrics.tmdl`. Hidden measures are for audit and grain checks. Report authors should use the visible names.

Base amounts are blank when the filter has no sales lines. Ratios use `DIVIDE` and stay blank when the denominator is blank or zero. Percentage-point measures are the ratio difference times 100, with a `pp` format rather than a percent format.

## Actuals and rates

| Measure | Definition |
| --- | --- |
| Gross Sales, Discounts, Net Revenue, Cost of Goods Sold | Sums of the stored line amounts |
| Gross Profit | Net revenue minus cost of goods sold |
| Sales Quantity | Sum of quantity |
| Order Count | Distinct order ids |
| Gross Margin % | Gross profit divided by net revenue |
| Discount Rate % | Discounts divided by gross sales |
| Average Order Value | Net revenue divided by distinct orders |

## Budget and coverage

| Measure | When it returns a value |
| --- | --- |
| Available Budget Net Revenue, Available Budget Gross Profit | Supported grain, including a partial grid |
| Budget Net Revenue, Budget Gross Profit, Budget Gross Margin % | Supported grain and complete coverage |
| Budget Cells Expected, Budget Cells Available, Budget Coverage % | Supported grain |
| Budget Status | Unsupported grain, no applicable budget, incomplete coverage, zero budget, or complete |
| Revenue Variance, Gross Profit Variance, and their percent measures | Both actual and official budget are non-blank |
| Revenue Attainment %, Gross Profit Attainment % | Same, and the budget amount is not zero |
| Margin Variance (pp) | Both margins are non-blank |

## Time

Reporting measures cut the current filter at 30 November 2026. Prior-year measures use that capped window shifted one year. Year-to-date measures run from 1 January through the earlier of the period end and the as-of date.

Use the uncapped `Net Revenue` and `Budget Net Revenue` on a monthly chart. Use `Reporting` or `YTD` measures on headline cards when the slicer includes December 2026.

`Reporting Budget Gross Margin %` and `Reporting Gross Profit Attainment %` use that same capped budget. `Reporting Revenue Variance %` and `Reporting Gross Profit Variance %` divide those capped variances by the capped budget. `Reporting Revenue Status` returns the attainment sentence used on the revenue card. `Reporting Period` is a short header label for the capped window, such as Jan–Nov 2026. `Executive Insight` states the budget, margin, and year-over-year result without repeating that period. These measures were added for the report pages. They do not change the validated measures.

`Revenue`, `Margin`, `Discount`, `vs. Budget`, and `YoY Margin` are presentation measures. Each one returns the measure named in its expression. `Capped Gross Profit` returns `Reporting Gross Profit`. `Discount` is `DIVIDE ( [Reporting Discounts], [Reporting Gross Sales] )`. `Revenue`, `Capped Gross Profit`, and `vs. Budget` keep full currency format strings because a compact custom format rendered as a stray thousands suffix. The channel matrix uses the same presentation measures so its headers stay Revenue, Margin, and Discount. KPI support lines are `FORMAT` text measures and do not replace the numeric measures. This report file format rejects a field-parameter alias, so the gross-profit column header is the measure name.

The explicit prior-year and year-to-date measures are the test contract. The `Time Comparison` calculation group matches them for net revenue, gross profit, quantity, and order count. It returns blank for variance, percentage points, coverage, bridge, insight, and audit measures.

## Bridge and insight

| Measure | Role |
| --- | --- |
| Bridge Prior Gross Profit | Starting level |
| Bridge Gross Sales Change | Current gross sales minus prior gross sales |
| Bridge Discount Effect | Prior discounts minus current discounts |
| Bridge Cost Effect | Prior cost minus current cost |
| Bridge Current Gross Profit | Ending level |
| Bridge Amount | The selected `Bridge Step` |
| Executive Insight | At most two sentences |

`Bridge Reconciliation` is hidden. Zero means the parts add back to current gross profit.

## Audit

Hidden audit measures recompute gross sales from quantity times list price, discounts with half-up rounding to the cent, net revenue from that gross minus that discount, and cost from quantity times unit cost. The discount step converts the line gross to a decimal before rounding so a four-decimal currency product does not move a half-cent. The gap measures round to the cent.
