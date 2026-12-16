# Business requirements

Harborline Supply is a fictional US distributor. The report will answer five questions for an executive:

1. Are we meeting the net-revenue and gross-profit targets?
2. How does this period compare with last year, including the year to date?
3. Which regions and categories account for the result?
4. Why did gross profit move?
5. Where should attention go next?

Revenue in every headline means net revenue. Gross profit is net revenue minus cost of goods sold. Gross margin is gross profit divided by net revenue.

## Default window

The as-of date is 30 November 2026. The default headlines use three aligned windows:

- Actuals from 1 January 2026 through 30 November 2026.
- Budget for those same months.
- Actuals from 1 January 2025 through 30 November 2025.

December 2026 budget stays on the monthly trend. December actuals and December variance stay blank. December budget is not part of year-to-date attainment.

A selected month that ends on or before the as-of date uses that month. A full year before 2026 uses that calendar year. Selecting December 2026 shows budget and blank actuals.

## Patterns the sample has to show

For January–November 2026, the records have to support all of these. The measured results are in [../validation/data-validation-results.md](../validation/data-validation-results.md).

- Net revenue is above budget and above the prior-year window.
- Gross margin is below the budget margin.
- Gross-profit growth is slower than revenue growth.
- The South is above its revenue plan. The Midwest is below its revenue plan.
- Furniture’s discount rate is higher than the prior year, and its margin is lower.
- Technology Accessories has a higher unit cost than the prior year, and its revenue growth exceeds its profit growth.
- Partner sales have a higher discount rate and a lower margin than Direct sales.

These are associations in the records. The report must not describe them as proven causes.

## Disclosure

The report and the case study use one sentence: Harborline Supply and these business records were created for demonstration.

That sentence is not repeated in insight text, visual titles, or page headings.

## Budget comparisons

Budget exists for month, product category, and region. Variance and attainment are shown only when every cell in the selection exists and actuals exist.

When a cell is missing, the stored budget can be identified and the comparison stays blank. Product, account, segment, channel, and partial-month filters are below the budget grain. Those budget amounts stay blank. They are not allocated.

A stored zero would count as coverage. This sample has no zero budget. Attainment on a zero budget would be blank.
