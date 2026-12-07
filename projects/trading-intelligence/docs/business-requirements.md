# Business requirements

**Status:** Implemented. The semantic model and three report pages are in the PBIP. This document remains the requirements record. It is not a claim that every later visual choice matches the first draft.

## Audience and decisions

The reader is a discretionary intraday futures trader reviewing a one-year closed-trade journal, and a second reader checking that the numbers are defined and tested. The book trades ES, MES, NQ, and MNQ.

| Question | Decision the page should support |
| --- | --- |
| Is the book profitable, and is the profit consistent enough to keep trading this way? | Continue, cut size, or stop. A strong year total sitting on top of a deep decline is not a green light by itself. |
| Which instruments, setups, weekdays, and entry times carry the result? | Keep, reduce, or drop a slice. Small samples and mixed setup schedules have to stay visible. |
| Are losses contained, and are the written rules followed? | Whether the $500 risk budget is intact, and which kind of rule break is actually expensive. |

The data are synthetic. Page titles can describe the sample. They should not read as advice to trade a live account, and they should not present simulator inputs as discoveries. See the reading notes on the drivers page below.

## Scope

In scope for the later build:

- An Import-mode star schema, as specified in the semantic model document.
- The measure catalog, including the hidden audit measures.
- Three report pages on a 16:9 canvas.
- Slicers that change the KPI values, not only the chart highlight.
- A visible synthetic-data banner on every page.

Out of scope:

- Building or publishing the PBIP project in this phase.
- A live brokerage connection, a personal journal, or account identifiers.
- Open positions, scaling out, partial fills, MAE/MFE, and deposits or withdrawals.
- Prior-year time intelligence. The date table is 2025 only.
- A risk-of-ruin or Monte Carlo model.

## Metric contract

Use these definitions in DAX and in any caption. They match `validation/expected_values.json`.

| Metric | Definition |
| --- | --- |
| Trade count | Rows of `FactTrades` in the current filter. Grain is one closed trade. |
| Total gross P&L | Sum of price results before commission. |
| Total commission | Sum of round-turn commission. |
| Total net P&L | Gross P&L minus commission. This is the headline money result. |
| Win, loss, breakeven | Sign of net P&L. A price gain smaller than commission is a loss. |
| Win rate | Wins / (wins + losses). Breakeven trades are excluded. This sample has none, so the rate also equals wins / trades. |
| Average win | Mean net P&L of winning trades. |
| Average loss | Mean net P&L of losing trades. The number is negative. |
| Payoff ratio | Average win / absolute average loss. |
| Expectancy | Total net P&L / trade count, breakeven trades included. |
| Profit factor | Sum of positive net P&L / absolute sum of negative net P&L. Commission is already in the net. |
| Average R | Mean of `RMultiple`. Each trade has equal weight. |
| Realized R | Total net P&L / total initial risk. Trades with larger risk weigh more. |
| Initial risk | Planned dollar risk at entry: absolute distance from entry to the initial stop, times point value, times quantity. It does not change if the stop is later ignored. |
| R multiple | Net P&L / initial risk. A full stop is slightly worse than −1R because commission, and up to two ticks of slippage, sit on top of the stop distance. |
| Max drawdown | Largest peak-to-trough decline of cumulative net P&L, ordered by exit timestamp and then `TradeId`. Report dollars and the percent of the peak on a curve that starts at the $100,000 reference equity. |
| Rule adherence rate | Trades with `RuleAdherence = Adherent` / trade count. |
| Simple return | Total net P&L / $100,000. This is not a time-weighted return and ignores intra-year compounding. |

Unfiltered targets for this seed are in the measure catalog and in `validation/validation-results.md`. Additive money totals must match to the cent. Averages and ratios must match within $0.01 or 0.0001, because displayed averages are rounded.

Two comparisons are required on the overview because they change the story:

- Expectancy is $64.06 and the median trade is −$114.04. Most trades are small losses. The average is positive because winners are larger.
- Average R (0.1189) and realized R (0.1192) are close in this sample because risk per trade is fairly tight. They will diverge when a slicer isolates oversized trades. Show both once the risk page is in play. The overview can show average R and leave realized R to the risk page.

## Global report behavior

- Canvas 1280 × 720, 16:9, to be confirmed in Desktop.
- Banner on every page: "Synthetic demonstration data — not a real trading record."
- Titles are the question the page answers.
- Win and loss are labeled with words or signs. Color is an extra cue, not the only cue.
- Money format `$#,0.00;($#,0.00)`. Rates `0.0%`. Profit factor and payoff `0.000`. R on cards `0.00`, with four decimals available in a tooltip.
- Slicers filter. Charts that sit next to KPI cards filter those cards too. Highlight-only interactions leave the cards stale and should not be used.
- Synced slicers across pages: exit date (`DimDate[Date]`), instrument, strategy, direction.
- The active date relationship is the exit date, because closed-trade P&L is realized then. Say "Exit date" on the slicer.
- Tooltips include trade count whenever a rate or an average is shown.

## Page 1 — Performance Overview

**Question:** Is this book profitable, and is the profit consistent enough to keep?

**Reading order:** year result, shape of the equity curve, which months paid, then win rate next to payoff so a sub-50% win rate is not misread as a failing book.

| Region | Visual | Fields |
| --- | --- | --- |
| Banner | Text | Synthetic disclaimer |
| Slicers | Exit date, instrument, strategy, direction | `DimDate[Date]`, `DimInstrument[Symbol]`, `DimStrategy[StrategyName]`, `FactTrades[Direction]` |
| KPI row | Six cards | Total Net P&L, Expectancy, Win Rate, Profit Factor, Max Drawdown, Trade Count |
| Payoff strip | Three cards or a small table | Average Win, Average Loss, Median Net P&L |
| Primary | Line chart | Axis `DimDate[Date]`. Values `Running Net P&L`. The July 14–18 time off should appear as a flat stretch. |
| Secondary | Column chart | Axis `DimDate[YearMonth]`, sorted by `YearMonth`. Values `Total Net P&L`. Zero line visible. |
| Caption | Text | Win rate excludes nothing material here (no breakeven trades). Drawdown is trade-level, in exit order, and the daily line can hide a decline that reverses before the day ends. The KPI is the trade-level measure. |

Unfiltered story the page must be able to show: net $34,336.62, win rate 48.1%, expectancy $64.06, median −$114.04, profit factor 1.256, max drawdown $9,871.31. The drawdown runs from `SYN-2025-0124` (2025-03-12 14:15) to `SYN-2025-0165` (2025-04-02 15:46).

## Page 2 — Performance Drivers

**Question:** Where does the result come from?

**Decision:** which setup, contract, weekday, or time window to keep. The page has to make sample size and confounding visible before that decision.

**How to read the page.** Put this note on the canvas, in plain language:

- Setup results can be discussed as differences in the trading plan. Opening Range Breakout was given a lower base win rate in the simulator. In this seed it is the weakest setup and still slightly positive.
- Month-to-month changes line up with simulator regimes, including weaker inputs in January, March, April, and August, and a no-trade week of July 14–18. Those labels are inputs. They are not a market classification, and they are not columns in the model.
- Weekday, hour, long versus short, and ES versus MES were not given different win rates. ES and MES share a price path and the same outcome draw. Rank them only with the trade count in view. Treat hour cells under about 15 trades as anecdotes.
- A session total mixes the session with the setups scheduled into it. The strategy-by-session count table is required, not optional.

| Region | Visual | Fields |
| --- | --- | --- |
| Slicers | Synced slicers plus entry session and rule adherence | `DimSession[SessionName]` sorted by `SortOrder`. `FactTrades[RuleAdherence]` |
| Setups | Table with data bars | `StrategyName`. Values: Trade Count, Total Net P&L, Expectancy, Win Rate, Profit Factor, Average R |
| Instruments | Column chart plus a product-size slicer or legend | `Symbol` or `Underlying` / `ProductSize`. Values: Total Net P&L. Tooltip: Trade Count, Expectancy |
| Weekday | Column chart | `Entry Day Name`, sorted Monday–Sunday by `Entry Day of Week Number`. Values: Total Net P&L. Tooltip: Trade Count. Subtitle: entry weekday; the date slicer still filters exit date |
| Session | Bar chart | `SessionName` by `SortOrder`. Values: Total Net P&L and Trade Count |
| Hour | Column chart | `EntryHour`. Values: Total Net P&L. Tooltip: Trade Count, Expectancy. Do not encode a rank that hides the count |
| Mix | Matrix | Rows `StrategyName`, columns `SessionName`. Values: Trade Count. This is the check on session-versus-setup confounding |

A Sunday evening trade that exits after midnight is an Asia Overnight trade on Sunday for the weekday and session charts, and it lands on Monday for the exit-date slicer. Seven trades in this sample cross midnight.

## Page 3 — Risk & Discipline

**Question:** Are losses contained, and which broken rule costs money?

The written rule in this sample is a $500 initial risk per trade, 0.50% of the $100,000 reference equity. Contract size is lumpy, so adherent risk from $200 through $750 still counts as inside the rule. Oversized and revenge trades are outside that band by construction. A stop that slips by at most two ticks is still an honored stop. A fill four or more ticks through the stop is `Stop not honored`.

The page has to be able to show all of the following at once. A single adherence percentage hides the useful part.

- Adherent trades: 438, net $39,473.16, expectancy $90.12, average initial risk $496.48.
- Broken trades: 98, net −$5,136.54, expectancy −$52.41, average initial risk $720.71.
- Oversized: 23 trades, net $9,099.50, average initial risk $1,020.87. Dollar profit and a broken risk rule coexist here.
- Revenge entry: 18 trades, net −$6,683.54, average initial risk $1,103.33.
- Stop not honored: 33 trades, net −$7,126.13. Of those, the 23 that exited through the stop lost $13,883.06. The rest were stop-not-honored trades that still reached a target. The reason is the decision to abandon the stop, not the exit label alone.
- Early scratches net −$36.58. Several are positive in price and negative after commission.

| Region | Visual | Fields |
| --- | --- | --- |
| KPI row | Cards | Rule Adherence Rate, Expectancy Adherent, Expectancy Broken, Average Initial Risk, Average Risk vs Plan, Stop Exceeded Count |
| Breaks | Bar chart and a table | Axis `RuleBreakReason`, with `None` included as the baseline. Values: Total Net P&L. Table adds Trade Count, Expectancy, Average Initial Risk, Average R |
| R distribution | Column chart | `R Bucket`, sorted by `R Bucket Sort`. Values: Trade Count. Tooltip: Total Net P&L |
| Risk budget | Clustered column or two cards | Average Initial Risk for Adherent and for Broken, against a constant reference line at Planned Risk ($500) |
| Extremes | Cards plus caption | Worst Trade, Worst R, Max Drawdown, Longest Losing Streak. Caption states the streak and drawdown definitions and that they are exit-order statistics |

Longest losing streak in the full sample is 14 (`SYN-2025-0034` through `SYN-2025-0046`). Longest winning streak is 13 (`SYN-2025-0233` through `SYN-2025-0245`). Show these only after the DAX matches those unfiltered values, including the endpoints. Filtered streaks are a different statistic and need the same definition stated on the visual.

## Acceptance tests for the later build

The model and report are acceptable for a portfolio review when all of the following are true.

1. Hidden audit measures for gross P&L, commission, net P&L, and initial risk match the stored sums. Each gap measure is $0.00 on the full model.
2. Unfiltered additive totals match `expected_values.json` to the cent: gross $40,061.00, commission $5,724.38, net $34,336.62, trade count 536.
3. Unfiltered win rate, expectancy, profit factor, average R, realized R, adherence, and max drawdown match the validation report within the tolerances above.
4. A strategy slicer set to Opening Drive matches that slice in the validation report (100 trades, net $11,742.42).
5. Exit-month March matches net −$6,582.06. The date used by the month axis is the exit date.
6. The synthetic banner is on every page. No visual title states a weekday, an hour, or an ES-versus-MES gap as a discovered edge.
7. PBIR validation has been run, Desktop interactions have been exercised, and screenshots have been reviewed. File-level validation alone does not finish the report.

## Current status against those tests

Tests 1 through 6 are specified, and the Python side of tests 2, 3, and 4 is already computed. None of them have been run in Power BI. Test 7 has not been started.
