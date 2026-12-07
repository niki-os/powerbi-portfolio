# Semantic model validation

Live DAX against the Desktop model `TradingPerformanceIntelligence`, compared with `expected_values.json`. The JSON file was not edited. Monetary sums must match to the cent. Averages must match within $0.01. Ratios must match within 0.0001. The Python file rounds some averages half up and keeps full precision on rates.

The model was built with AI assistance in Cursor. These queries are the check on that work.

## Portfolio

| Metric | Measure | Expected | Actual | Difference | Result |
| --- | --- | ---: | ---: | ---: | --- |
| Total Trades | Trade Count | 536 | 536 | 0 | Pass |
| Winning Trades | Win Count | 258 | 258 | 0 | Pass |
| Losing Trades | Loss Count | 278 | 278 | 0 | Pass |
| Breakeven Trades | Breakeven Count | 0 | 0 | 0 | Pass |
| Gross P&L | Total Gross P&L | 40,061.00 | 40,061.00 | 0.00 | Pass |
| Total Commission | Total Commission | 5,724.38 | 5,724.38 | 0.00 | Pass |
| Net P&L | Total Net P&L | 34,336.62 | 34,336.62 | 0.00 | Pass |
| Win Rate | Win Rate | 0.48134328358208955 | 0.48134328358208955 | 0 | Pass |
| Expectancy | Expectancy | 64.06123134328358 | 64.0609 | -0.00033 | Pass |
| Profit Factor | Profit Factor | 1.2555292856903654 | 1.2555292856903653 | about 0 | Pass |
| Maximum Drawdown | Max Drawdown | 9,871.31 | 9,871.31 | 0.00 | Pass |
| Maximum Drawdown % | Max Drawdown (%) | 0.08792598807856886 | 0.08792598807856886 | 0 | Pass |
| Adherent Trades | Adherent Trades | 438 | 438 | 0 | Pass |
| Non-Adherent Trades | Broken Trades | 98 | 98 | 0 | Pass |
| Adherent Net P&L | Net P&L Adherent | 39,473.16 | 39,473.16 | 0.00 | Pass |
| Non-Adherent Net P&L | Net P&L Broken | -5,136.54 | -5,136.54 | 0.00 | Pass |
| Longest Winning Streak | Longest Winning Streak | 13 | 13 | 0 | Pass |
| Longest Losing Streak | Longest Losing Streak | 14 | 14 | 0 | Pass |
| Opening Drive Trades | Trade Count | 100 | 100 | 0 | Pass |
| Opening Drive Net P&L | Total Net P&L | 11,742.42 | 11,742.42 | 0.00 | Pass |
| March Net P&L | Total Net P&L | -6,582.06 | -6,582.06 | 0.00 | Pass |

Expectancy in the JSON is stored as `64.06`. The unrounded quotient of the exact net and the trade count is 34,336.62 / 536 = 64.06123134328358. The measure returns a fixed decimal, 64.0609. Both gaps are inside the $0.01 tolerance. The displayed card is $64.06.

Profit factor uses the full-precision JSON value. Average win is 653.9191 against the cent-rounded 653.92. Average loss is -483.3615 against -483.36. Average R adherent is 0.1809 and average R broken is -0.1580. Average hold is 41.4347 minutes. Rule adherence is 0.8171641791044776. Planned risk averages 500.00. Those are inside the stated tolerances.

Winning streak endpoints are `SYN-2025-0233` through `SYN-2025-0245`. Losing streak endpoints are `SYN-2025-0034` through `SYN-2025-0046`.

The losing-streak endpoints are the first and last trades in exit order, not a continuous inclusive range of trade codes. Exit order is `ExitTimestamp`, then `TradeId`. Queried on 2025-12-07, exit ranks 33 through 46 are 14 losses:

| Exit order | TradeId | Trade code | Exit timestamp | Outcome |
| ---: | ---: | --- | --- | --- |
| 33 | 34 | SYN-2025-0034 | 2025-01-21 10:18 | Loss |
| 34 | 33 | SYN-2025-0033 | 2025-01-21 10:52 | Loss |
| 35 | 35 | SYN-2025-0035 | 2025-01-21 14:00 | Loss |
| 36 | 36 | SYN-2025-0036 | 2025-01-22 10:53 | Loss |
| 37 | 37 | SYN-2025-0037 | 2025-01-22 11:47 | Loss |
| 38 | 38 | SYN-2025-0038 | 2025-01-22 12:15 | Loss |
| 39 | 39 | SYN-2025-0039 | 2025-01-23 12:10 | Loss |
| 40 | 40 | SYN-2025-0040 | 2025-01-23 15:10 | Loss |
| 41 | 41 | SYN-2025-0041 | 2025-01-23 16:00 | Loss |
| 42 | 42 | SYN-2025-0042 | 2025-01-24 14:36 | Loss |
| 43 | 43 | SYN-2025-0043 | 2025-01-24 16:00 | Loss |
| 44 | 44 | SYN-2025-0044 | 2025-01-24 16:00 | Loss |
| 45 | 45 | SYN-2025-0045 | 2025-01-27 10:52 | Loss |
| 46 | 46 | SYN-2025-0046 | 2025-01-28 09:30 | Loss |

`SYN-2025-0033` was entered before `SYN-2025-0034` and exits second. Codes 0034 through 0046 inclusive are 13 identifiers. The fourteenth trade is `SYN-2025-0033`. The published start and end codes match this exit order, and the length is 14. This is a wording clarification, not a measure defect. `SYN-2025-0043` and `SYN-2025-0044` share an exit timestamp, so `TradeId` decides their order.

## Audit

| Measure | Actual | Result |
| --- | ---: | --- |
| Audit Gross Gap | 0.00 | Pass |
| Audit Commission Gap | 0.00 | Pass |
| Audit Risk Gap | 0.00 | Pass |
| Audit Net Gap | 0.00 | Pass |

## Filters

| Check | Expected | Actual | Result |
| --- | ---: | ---: | --- |
| Opening Drive trades / net | 100 / 11,742.42 | 100 / 11,742.42 | Pass |
| VWAP Reversion net | 7,326.74 | 7,326.74 | Pass |
| Trend Continuation net | 6,746.61 | 6,746.61 | Pass |
| Opening Range Breakout net | 1,710.42 | 1,710.42 | Pass |
| Afternoon Continuation net | 6,810.43 | 6,810.43 | Pass |
| ES trades / net | 118 / 18,675.50 | 118 / 18,675.50 | Pass |
| After Hours trades / net | 38 / -657.92 | 38 / -657.92 | Pass |
| Monday entry trades / net | 96 / -2,981.33 | 96 / -2,981.33 | Pass |
| Long net | 10,861.93 | 10,861.93 | Pass |
| March exit trades / net | 53 / -6,582.06 | 53 / -6,582.06 | Pass |
| March prior month | February 14,246.54 | 14,246.54 | Pass |
| January prior month | blank | blank | Pass |
| Running net on 31 Jan 2025 | -3,179.77 | -3,179.77 | Pass |
| Running net on 31 Mar 2025 | 4,484.71 | 4,484.71 | Pass |
| Running net on 30 Dec 2025 | 34,336.62 | 34,336.62 | Pass |
| Months with trades / positive months | 12 / 9 | 12 / 9 | Pass |
| Best / worst trade | 2,432.00 / -1,268.00 | 2,432.00 / -1,268.00 | Pass |
| Median net | -114.04 | -114.04 | Pass |
| Stop exceeded | 23 | 23 | Pass |
| Average initial risk | 537.48 | 537.4813 | Pass |

`SYN-2025-0059` enters on 2025-02-02 and exits on 2025-02-03. The active exit-date relationship includes that trade on the exit date and does not include it on the entry date. `USERELATIONSHIP` on the inactive entry-date relationship includes it on the entry date.

## Measures without an independent expected value

`Running Equity Peak` is 134,550.71 on the full journal. `Drawdown` at the last trade is 214.09. Those two figures are not in `expected_values.json`. Their difference equals the published ending equity of 134,336.62, which only shows that the two measures use the same curve. It is not a separate proof of the peak.

## Not tested

No report visuals were built, so slicer click behavior and chart rendering were not tested. Share of Trades and Share of Net P&L were not evaluated inside a visual. Security roles were not created. The date-axis running total was queried for four dates, not for every day.
