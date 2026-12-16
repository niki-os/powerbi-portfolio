# Final QA

Checked on 16 December 2026 against commit `f2aa4c4` and the model open in Power BI Desktop. Harborline Supply is synthetic demonstration data. No material calculation defect was found, and no measure was changed.

## Dataset

`data/validate_expected_values.py` passed. It does not import the generator. Result: 12,000 lines, 4,008 orders, 25 slices, seed `20251215`, generator `1.0.0`. CSV checksums match `sample-data/generation_manifest.json`. The manifest has no timestamp.

## Live DAX

Connected to the open Desktop model. `FactSales` has 12,000 rows and `FactBudget` has 575. Money is accepted within one cent, counts exactly, ratios within 0.0001, and percentage points within 0.01.

| Check | Executed | Passed | Failed | Unexecuted |
| --- | ---: | ---: | ---: | ---: |
| Contract slices, actuals and official budget | 25 | 25 | 0 | 0 |
| Default January–November 2026 reporting headlines | 1 | 1 | 0 | 0 |
| Rounded audit gaps | 5 | 5 | 0 | 0 |
| Presentation and KPI text measures | 1 | 1 | 0 | 0 |
| Executive insight contexts | 9 | 9 | 0 | 0 |
| Calculation group under Year 2026 | 1 | 1 | 0 | 0 |
| Stored zero budget | 0 | 0 | 0 | 1 |
| Exact zero percentage-point slice | 0 | 0 | 0 | 1 |

The 25 slices are the contract in `expected_values.json`. Official budget, variance, and attainment are blank for incomplete coverage and unsupported grain. December 2026 actuals are blank. Bridges that the contract reconciles return 0.00.

Default Year 2026 reporting results match the contract: net revenue 1,237,645.15, budget 1,078,794.58, prior year 944,789.76, revenue growth 31.00%, attainment 114.72%, gross profit 334,554.80, budget gross profit 440,092.55, prior gross profit 348,471.46, gross profit growth -3.99%, gross profit attainment 76.02%, margin 27.03%, budget margin 40.79%, margin variance -13.76 pp. The period label is `Jan–Nov 2026`. Uncapped 2026 budget is 1,148,164.66. December budget is 69,370.08 and December reporting budget is blank.

Audit gross sales, discount, net revenue, and cost gaps are 0.00. The January–November net audit gap is also 0.00.

`Revenue`, `Capped Gross Profit`, `Margin`, `Discount`, and `vs. Budget` return the reporting measures named in their expressions. The seven KPI text measures are the only measures whose expressions contain the presentation sentences. No financial measure references them.

Under Year 2026, calculation items on net revenue are Current 1,237,645.15, Prior Year 944,789.76, YoY Change 292,855.39, YoY % 0.30997, and the year-to-date items match those same figures. Margin and revenue-variance comparison items stay blank instead of repeating the current value. The drivers visual shows YoY % as `+31.00%`.

## Edge cases

A positive percentage-point result was executed on the production measure: 2025 margin versus the prior year is +0.57 pp. Blank percentage-point results were executed where budget is incomplete or actuals are missing. No stored slice is an exact zero percentage-point result, so that production case was not executed.

A query-only copy of the percentage-point and zero-budget logic returned 2.0, 0, blank, blank attainment, and blank variance. That tests the arithmetic, not a stored zero-budget row. The sample has no zero budget, and the dataset was not changed to create one.

`Budget Is Complete` returns false, not blank, when the grain is unsupported. The measure's boolean branch coerces blank to false. `Budget Status` still says `Unsupported grain`, and official budget, variance, and attainment stay blank. This was not changed.

On a December 2026 filter, prior-year net revenue is blank. The independent December 2025 net revenue is 63,628.64. The prior-year measure removes dates after 30 November 2026 before it shifts, so a December-only filter has no dates left to shift. December actuals, official budget, and the insight remain correct. This was not changed.

## Report interactions

Performed on the open Desktop window:

- Confirmed the window is this model.
- Default view showed Year 2026, Region All, Product Category All, period `Jan–Nov 2026`, net revenue `$1.24M`, and the approved insight sentence.
- Switched the rendered page with the Desktop preview host. Both pages showed the same default slicer state.

Not performed as on-canvas clicks: changing the Year, Region, or Product Category dropdowns, clicking Overview and Drivers, and clicking a channel or segment bar. A zoom shortcut shrank the canvas before those clicks could be made reliably. The same filter contexts were queried live instead:

- 2025 period is `Jan–Dec 2025`. Reporting net revenue is 1,008,418.40, budget 938,088.40, prior year 892,649.18.
- 2024 budget status is `Incomplete coverage`. Net revenue is 892,649.18. Variance is blank.
- The missing January 2024 West × Technology Accessories cell has actual net revenue 3,123.20, status `Incomplete coverage`, blank variance, and blank KPI comparison text.
- South, Midwest, Furniture, and Technology Accessories bridges reconcile to 0.00. Insights match the selected context. Midwest and Furniture do not claim a budget beat. Partner says budget is not defined.
- December insight says there are no actual sales.

## Visual QA

The clean default screenshots are `validation/screenshots/overview.png` and `validation/screenshots/drivers.png`. They show four KPI panels, both comparison lines, the insight, chronological months with December budget and no December actual, Actual and Budget legends, full-dollar matrices without a horizontal scroll, calculation-group `+31.00%`, and the numbered waterfall ending at `$334.6K`. A later window capture was zoomed out and was not kept.

Accepted and not treated as defects: the `Capped Gross Profit` header, full-dollar matrix values, and the edit-view Filter buttons.

## PBIR

`powerbi-report-author validate` returned `succeededWithWarnings`: 0 errors, 3 warnings. Schema download failed for report 3.5.0, visual container 2.16.0, and visual container 2.15.0. Those files were not schema-validated. No other check was skipped.

## Portability and privacy

`DataFolder` is the public placeholder `C:/path/to/powerbi-portfolio/projects/executive-sales-profitability/sample-data/`. Project files have no machine path, credential, cache file, or employer data. `.pbi` local settings stay untracked. Trading Performance Intelligence changes were not staged.

Open `ExecutiveSalesProfitability.pbip`, replace `DataFolder` with the local `sample-data` folder and a trailing slash, then refresh. Do not commit that path.

## Publication

The model contains only this demonstration dataset, so it is ready for a manual Publish to web from a personal workspace. Anonymous public access has not been verified. The report was not published and no embed code was created.

Manual steps for the next prompt:

1. In Power BI Desktop, publish `ExecutiveSalesProfitability.pbip` to a personal workspace. Do not use an employer workspace or change tenant settings.
2. In the Power BI service, open the report.
3. Choose File, Embed report, Publish to web (public), and accept the public-data warning.
4. Copy the public link and embed code.
5. Open the public link in a private browser and confirm both pages render without signing in.
