# Final QA — 2026-12-07

Trading Performance Intelligence was checked before portfolio publication. The three report pages had already been visually approved. This pass did not redesign the report. `validation/expected_values.json` was not edited. Its hash is `94c518f3e15eab1d19634cfa8ec3bb6dc6cc3a58`.

AI assistance executed the DAX queries, PBIR validation, file review, and screenshot capture. Niki Bird-Keith set the requirements, approved the pages visually, and owns the analytical decisions.

## What was executed

Unfiltered DAX on the connected Desktop model matched the independent expected values:

| Check | Result |
| --- | ---: |
| Trades | 536 |
| Net P&L | 34,336.62 |
| Win rate | 0.48134328358208955 |
| Profit factor | 1.2555292856903653 |
| Expectancy | 64.0609 |
| Average R | 0.1189 |
| Realized R | 0.11918712902218057 |
| Max drawdown | 9,871.31 |
| Max drawdown % | 0.08792598807856886 |
| Adherent / net | 438 / 39,473.16 |
| Non-adherent / net | 98 / −5,136.54 |
| Adherence rate | 0.8171641791044776 |
| Winning / losing streak | 13 / 14 |
| R-bin trade count | 536 |
| Risk-band trade count | 536 |
| Reference equity | 100,000 |

A DAX filter for `DimDate[YearMonth] = "2025-03"` returned 53 trades and −6,582.06. A DAX filter for `DimStrategy[StrategyName] = "Opening Drive"` returned 100 trades and 11,742.42. These were query filters, not slicer clicks.

A DAX filter for an instrument name that does not exist returned a blank trade count. The three narrative measures returned: "No closed trades match this filter. This is synthetic demonstration data, not actual trading results."

The unfiltered query above is the result that clearing filters should restore. The Clear filters button was not clicked in this pass. The captured pages show the full 2025 exit-date range and All on the other slicers.

The `Performance Metric` field parameter contains Net P&L, Win Rate, Expectancy, Profit Factor, and Total Trades, in that order. The Performance Drivers screenshot shows Net P&L selected and titles that name Net P&L. The other four buttons were not clicked in this pass.

## What was inspected in files

- Eight tables, five relationships, one inactive entry-date relationship, three hierarchies (Calendar, Product, Setup), 86 measures on `FactTrades`, 11 calculated columns, and two calculated tables (`Performance Metric`, `Risk Band`).
- Display folders: Performance, Consistency, Risk, Discipline, Drivers, Audit, Report, Technical.
- Sync group names ExitDate, Instrument, Strategy, and Session are present on the matching slicers of all three visible pages. Cross-page clicking was not performed in this pass.
- The tooltip page remains in `pages.json`. Tooltip hover was not performed in this pass.
- The violation visual filters to `RuleAdherence = Broken` and excludes a blank violation reason.

## What the screenshots show

After `hasUnsavedChanges` was false, Desktop was reloaded from disk. Three page captures were then taken from that window:

- `docs/assets/trading-intelligence/performance-overview.png`
- `docs/assets/trading-intelligence/performance-drivers.png`
- `docs/assets/trading-intelligence/risk-discipline.png`

The images show the report canvas, the synthetic banner, and the unfiltered 2025 range. They also include the Power BI Filters rail on the right. They do not show selection borders. The model diagram was not captured. See the manual steps below.

On the captured Risk & Discipline page, the R bins, the 0 / 495 / 41 risk bands, both adherence rows, and the four violation categories are visible. Average R displays as 0.12R. The violation chart has no blank category. Conditional colors are visible on the overview monthly bars, the drivers charts and heatmap, and the violation bars. That is what these images show. It is not a click-through of every format state.

## PBIR validation

`powerbi-report-author validate` returned `succeededWithWarnings`, error count 0. Remaining warnings:

- Dropdown slicers on Performance Drivers and Risk & Discipline are shorter than the validator's 76px estimate. Page 1 slicers are taller and were not flagged.
- One Risk & Discipline caption is about 18px tall for a 9pt font. The validator warns that a scrollbar can appear.
- Report schema 3.4.0 and visual container schema 2.15.0 could not be downloaded, so those schema checks were skipped.

Desktop has previously removed `$schema` from `TradingPerformanceIntelligence.pbip` and `definition.pbir` when it saves. Those keys were restored before the successful validation. A later Desktop save can remove them again. Restore them before the commit if validation fails with `PBIR_JSON_FILE_NO_SCHEMA`.

## Privacy

- Sample tables are labeled Synthetic. Trade codes use the `SYN-2025-` pattern. No brokerage account identifier was found.
- No credentials, tokens, or employer data files were found in the project documents or model.
- The public `DataFolder` parameter is the placeholder `C:/path/to/powerbi-portfolio/projects/trading-intelligence/sample-data/`. The machine-specific path is kept only in gitignored `local/datafolder.local.txt`. Refresh requires replacing the placeholder.
- `.pbi/localSettings.json` and `.pbi/cache.abf` are gitignored. `.pbi/editorSettings.json` is generic Desktop editor state and is now gitignored as well.
- Local PBIP backups stay outside the repository. Their paths were removed from the publishable validation note.

## Manual interaction tests

The release request did not include a list of completed manual interaction tests. None are recorded here as passed. File checks and DAX queries above stand on their own.

## Not claimed as tested

- Clicking slicers, then changing pages, to prove sync behavior.
- Clicking the four Performance Drivers metrics other than the Net P&L state visible in the screenshot.
- Hovering tooltips.
- Clicking Clear filters.

## Screenshots

The three report pages and the Model view diagram are saved under `docs/assets/trading-intelligence`. The report captures still include the Power BI filter rail. That is a cosmetic limitation, not a calculation defect.

Optional tighter report captures, if the Filters rail should not appear on the website:

1. On each page, click the Filters arrow so the pane collapses.
2. Choose View, then Fit to page. Click a blank area of the canvas so nothing is selected.
3. Replace the three PNGs already in `docs/assets/trading-intelligence` with canvas-only captures of the same names.
