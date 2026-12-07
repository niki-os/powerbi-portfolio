# Performance Drivers validation

Page 2 was authored with AI assistance in Cursor. `validation/expected_values.json` was not edited. These checks were run against the live Desktop model. The page itself has PBIR validation only. Desktop had unsaved changes, so the page was not reloaded and was not screenshotted.

## DAX checks

| Check | Result |
| --- | --- |
| Opening Drive | 100 trades, net P&L 11,742.42 |
| Opening Range Breakout | net P&L 1,710.42 |
| After Hours | net P&L −657.92, 38 trades |
| Unfiltered book | 536 trades, net P&L 34,336.62 |
| March 2025 | 53 trades, net P&L −6,582.06 |
| Strategy × session trade total | 536 |
| SYN-2025-0059 on Monday 2025-02-03 exit, entry day Sunday | 1 |
| Same trade counted as a Monday entry | blank |
| Unfiltered narrative | Highest Net P&L: Opening Drive (100 trades); RTH Afternoon (132 trades). States the 20-trade line is descriptive and the data is synthetic |
| Win Rate selection | Highest win rate: VWAP Reversion (111 trades); Pre-Market (45 trades) |
| Empty instrument | "No closed trades match this filter." |
| Strategy × session cells under 20 trades | 14 cells, from 3 through 19. They stay in the matrix |

## Formats

`Driver Net P&L` is `$#,0.00;($#,0.00)`. `Driver Win Rate` is `0.00%`. Expectancy stays `$#,0.00;($#,0.00)`. Profit Factor stays `0.00`. Trade Count stays `#,0`. Page 1 measures were not given new format strings.

## Report checks

`powerbi-report-author validate` returned succeededWithWarnings, error count 0. The report schema 3.4.0 and visualContainer schema 2.15.0 could not be downloaded, so those files were not schema-checked.

Authored, not yet rendered:

- Field parameter slicer with strict single select, intended to open on Net P&L.
- Dynamic titles bound to `Strategy Chart Title`, `Instrument Chart Title`, `Session Chart Title`, and `Entry Timing Title`.
- Horizontal bars for strategy, instrument, and session. Strategy and instrument sort by `Selected Driver Value` descending. Session keeps `SessionName` sort by `SortOrder`.
- Entry heatmap rows `FactTrades[Entry Day Name]`, columns `FactTrades[Entry Time Bucket]`.
- Strategy × session matrix values are `Trade Count` only, with row and column subtotal properties set to true.
- Tooltip page `Driver tooltip` assigned with visual tooltip type Canvas. Matrix visuals have no Tooltips role, so this page is the matrix tooltip. Whether Desktop treats the page as a tooltip has not been rendered.
- Slicer sync groups ExitDate, Instrument, Strategy, and Session on Pages 1 and 2.

## Layout refinement

The heatmap now uses `FactTrades[Entry Hour]` (21 populated Eastern Time hours, labels such as `9a` and `2p`). Hour rollup is 536 trades and $34,336.62. `Entry Time Bucket` is unchanged. `SYN-2025-0059` is still a Sunday entry when the Monday exit date is selected.

`Driver Point Color` for entry hour 10 is `#34D399` on Net P&L, `#0284C7` on Win Rate, and `#38BDF8` on Total Trades. Entry hour 16 is `#FB7185` on Net P&L and on Profit Factor. The matrix binds that measure to each field-parameter value. Rendering of those cell colors is not confirmed until Desktop reloads the page.

Rankings for the five selector options: Net P&L, Expectancy, and Profit Factor name Opening Drive and RTH Afternoon. Win Rate names VWAP Reversion and Pre-Market. Total Trades names Trend Continuation (153) and RTH Afternoon (132).

PBIR validation after the layout edit succeeded with warnings. Three dropdown slicers are 56px tall, below the 76px header floor, so their headers may clip. Report schema 3.4.0 and visual container schema 2.15.0 were not downloaded.

## What this does not confirm

Desktop rendering, label fit, the 40 entry-time columns, heatmap contrast, tooltip-page hover, synced slicer clicks, and the metric slicer's horizontal layout.
