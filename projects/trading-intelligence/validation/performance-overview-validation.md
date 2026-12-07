# Performance Overview validation

Checked on 2025-12-07. The page was authored with the Power BI Report Authoring CLI and PBIR. AI assistance in Cursor wrote the theme, the page, and three report measures. This file separates file checks, DAX checks, and rendered checks.

## Persistence checks before the page

| Check | Result |
| --- | --- |
| Saved TMDL contains six tables, five relationships, and 60 measures | Pass, before the three page measures below were added |
| Losing streak of 14 versus endpoints SYN-2025-0034 through SYN-2025-0046 | Pass. Exit order is timestamp, then TradeId. The first exit is SYN-2025-0034 and the last is SYN-2025-0046. SYN-2025-0033 exits second, so the code range is not 14 consecutive identifiers. The row list is in `semantic-model-validation.md` |
| `expected_values.json` unchanged | Pass. Working tree and HEAD are both `94c518f3e15eab1d19634cfa8ec3bb6dc6cc3a58` |
| DataFolder and refresh instructions | Pass. `docs/modeling-decisions.md` tells another developer to change the parameter, keep the trailing slash, and refresh. The expression is a local absolute path |
| Git diff for caches, credentials, and machine-specific metadata | No credentials and no `cache.abf`. `.pbi/localSettings.json` and `cache.abf` are gitignored. `DataFolder` is an absolute path in `expressions.tmdl` and is documented configuration. `.pbi/editorSettings.json` is generic Desktop editor state inside the untracked model folder. Nothing was committed |

The page then added three measures on `FactTrades`, in the Report folder: `Average Loss (Absolute)`, `Reporting Period`, and `Performance Narrative`. The live model now has 63 measures. `Average Loss` is still negative.

## What the page contains

Canvas 1600 by 900. Theme `TradingPerformance-7c4e9a21.json`.

- Header, Performance Overview subtitle, gold Synthetic Data designation, and the filter-aware reporting-period measure.
- Slicers: exit date between, instrument, strategy, and trading session.
- KPI cards: Total Net P&L, Win Rate, Profit Factor, Trade Count, Expectancy, and Max Drawdown.
- Line chart of Running Net P&L on DimDate[Date], with daily net and trade count in the tooltip, plus a caption that the curve is the selected-period `ALLSELECTED` result.
- Monthly clustered columns on YearMonth, sorted ascending, green at or above zero, rose below zero, and a dashed zero line.
- Win, loss, and breakeven counts, and average win versus absolute average loss.
- Narrative measure. The unfiltered text says the book is profitable, cites $34,336.62, 536 trades, a 48.13% win rate, a $653.92 average win, and a ($483.36) average loss, and says these are synthetic demonstration results.
- Footer: Synthetic futures trading data | 2025. and Niki Bird-Keith | Power BI Portfolio.

## Automated PBIR validation

`powerbi-report-author validate` on the `.Report` folder returned `succeededWithWarnings`. Error count 0. One warning: the schema `report/3.4.0/schema.json` could not be fetched, so schema validation was skipped for `definition/report.json`. The other report files were schema-checked by the CLI.

## DAX checks

These queries hit the live model. They do not prove the visuals are bound or that the slicers filter the page.

Unfiltered measures, already compared with `expected_values.json`:

| Card | Measure result | Expected display |
| --- | ---: | --- |
| Net P&L | 34,336.62 | $34,336.62 |
| Win Rate | 0.48134328358208955 | 48.13% with card format `0.00%` |
| Profit Factor | 1.2555292856903653 | about 1.26. The card format is `0.00`, so the intended display is 1.26 |
| Total Trades | 536 | 536 |
| Expectancy | 64.0609 | $64.06 |
| Maximum Drawdown | 9,871.31 | $9,871.31 |

March, filtered by `DimDate[YearMonth] = "2025-03"`:

| Metric | Actual | Expected | Result |
| --- | ---: | ---: | --- |
| Trades | 53 | 53 | Pass |
| Net P&L | -6,582.06 | -6,582.06 | Pass |

Opening Drive, filtered by `DimStrategy[StrategyName] = "Opening Drive"`:

| Metric | Actual | Expected | Result |
| --- | ---: | ---: | --- |
| Trades | 100 | 100 | Pass |
| Net P&L | 11,742.42 | 11,742.42 | Pass |
| Win rate | 0.53 | 0.53 | Pass |
| Profit factor | 1.435156996671772 | 1.435156996671772 | Pass |
| Expectancy | 117.4242 | 117.42 | Pass, inside $0.01 |
| Average win | 730.6934 | 730.69 | Pass, inside $0.01 |
| Average loss | -574.1347 | -574.13 | Pass, inside $0.01 |

Opening Drive is a strategy. It is not a trading session.

## Refinements after the first render

The page was edited in place on 2025-12-07. Previously validated measures were not rewritten. `Payoff Ratio` was already `DIVIDE ( [Average Win], ABS ( [Average Loss] ) )`. Unfiltered it returns 1.3528572300441801, the same value as dividing the live average win 653.9191 by the absolute average loss 483.3615. The display rounding is 1.35.

Card display units are set to None (`1D`). Formats stay bound to the measures:

| Card | Format | Unfiltered display |
| --- | --- | --- |
| Net P&L | `$#,0;($#,0)` | $34,337 |
| Win Rate | `0.0%` | 48.1% |
| Profit Factor | `0.00` | 1.26 |
| Total Trades | `#,0` | 536 |
| Expectancy | `$#,0.00;($#,0.00)` | $64.06 |
| Maximum Drawdown | `$#,0;($#,0)` | $9,871 |

Chart subtitles are hidden. The monthly chart uses `MonthShort`, which is sorted by `MonthNumber`. The category axis has no rotation property, so horizontal alignment depends on the three-letter labels fitting. The zero line and the green/rose rules remain. The cumulative line color is `#34D399`. Trade outcomes are a donut of `Outcome` and `Trade Count`, with count and percent labels and the positive, negative, and neutral colors. A zero breakeven count does not draw a slice. Average win versus absolute average loss is a horizontal bar chart with `$#,0.00` labels.

The narrative was queried: unfiltered is profitable, 48.1% win rate, $64.06 expectancy, and 1.35 times. March is unprofitable. A filter with no trades returns the empty-state sentence. The breakeven branch is in the measure and was not hit by a published slice.

`powerbi-report-author validate` again returned `succeededWithWarnings` and the same skipped `report/3.4.0` schema download. Coordinate check of the 23 visuals found no overlapping rectangles and none past the 1600 by 900 canvas. Slicer files were not changed.

## Rendered preview

The first version of the page rendered in Desktop. These refinements were written to disk afterward. Status still reports `hasUnsavedChanges: true`, so the refined PBIR was not reloaded and no new screenshot was taken. A capture of the open window would show the page from before these edits.

Coordinate alignment was checked in the PBIR. Clipping, month-label rotation, donut label fit, and the white-bar correction were not confirmed on screen.

## Manual step required

Do not save the open report. That save can replace the refined page files with the report Desktop currently has in memory.

The narrative change is already in the live model and in `FactTrades.tmdl`. Reload the report from disk so Performance Overview picks up the refined PBIR. After that reload, the card formats, donut, bars, and heading can be checked on screen.

Nothing was committed, pushed, or published. Performance Drivers and Risk & Discipline were not built.
