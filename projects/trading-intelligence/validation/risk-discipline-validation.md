# Risk & Discipline validation

Page 3 was authored with AI assistance in Cursor on 2026-12-07. The live Desktop model was queried through the Modeling MCP. The page files were written to the PBIP. `validation/expected_values.json` was not edited. The synthetic journal was not regenerated.

This file records DAX checks and PBIR validation. The page has not been rendered in Desktop. File validation is not a finished-page review.

## What the page uses

The R-multiple chart uses the existing `FactTrades[R Bucket]` and `R Bucket Sort`. The bins are 1.5R or worse, −1.5R to −0.5R, −0.5R to 0, Breakeven, 0 to 1R, 1R to 2R, and Above 2R. A second binning at −2R, −1R, 0, 1R, and 2R was not added. Breakeven has no trades in this sample, so that label does not appear. Every trade is in exactly one of the six populated bins.

The equity lines are daily. `Reference Equity Curve` adds selected-period `Running Net P&L` to the synthetic $100,000 reference. `Daily Drawdown` is that curve minus `Daily Equity Peak`, so the line is zero at a peak and negative below it. The Maximum Drawdown card stays the closed-trade calculation. A filtered date range restarts the daily sum. It is not a brokerage balance, and an intraday extreme can be deeper than the daily line.

Risk bands use `ModelParameters` AcceptableRiskLow 200 and AcceptableRiskHigh 750. Planned risk is 500. `Risk Band` is a disconnected table so Below band stays visible when its count is zero. The band is initial risk, not realized loss.

`Violation Reason` is blank when `RuleBreakReason` is None. The chart therefore omits adherent trades. Each non-adherent trade has one reason, so the four category nets do not overlap. A `SUMX` over every `Violation Reason` value, including blank, also includes the adherent trades.

## Unfiltered checks against expected_values.json

| Check | Expected | Live model |
| --- | ---: | ---: |
| Total trades | 536 | 536 |
| Net P&L | 34,336.62 | 34,336.62 |
| Maximum drawdown | 9,871.31 | 9,871.31 through `Max Drawdown (Full)` |
| Maximum drawdown % | 0.08792598807856886 | existing `Max Drawdown (%)`, displayed 8.8% |
| Average R | 0.1189 | existing `Average R` |
| Realized R | 0.1192 in the JSON | existing `Realized R`, not changed on this page |
| Rule adherence | 0.8171641791044776 | 0.8171641791044776 through `Rule Adherence Rate (Detail)` |
| Adherent trades | 438 | 438 |
| Non-adherent trades | 98 | 98 |
| Adherent net | 39,473.16 | 39,473.16 |
| Non-adherent net | −5,136.54 | −5,136.54 |
| Longest winning streak | 13 | 13 |
| Longest losing streak | 14 | 14 |

March is 53 trades and −6,582.06. Opening Drive is 100 trades and 11,742.42. The sum of monthly trade counts is 536. An empty instrument filter returns the narrative sentence that no closed trades match.

## New results that are not in the expected-values file

| Check | Result |
| --- | ---: |
| R bins populated | 6 |
| R-bin trade count | 536 |
| R-bin net | 34,336.62 |
| Risk-band trade count | 536 |
| Below band | 0 |
| Within band | 495 |
| Above band | 41 |
| Deepest daily drawdown | −9,746.11 |
| Highest daily drawdown | 0 |
| Reference account equity | 100,000 |

R-bin detail:

| Bin | Sort | Trades | Net |
| --- | ---: | ---: | ---: |
| 1.5R or worse | 1 | 3 | −2,414.52 |
| −1.5R to −0.5R | 2 | 235 | −125,644.91 |
| −0.5R to 0 | 3 | 40 | −6,315.07 |
| 0 to 1R | 5 | 102 | 36,917.28 |
| 1R to 2R | 6 | 145 | 115,993.96 |
| Above 2R | 7 | 11 | 15,799.88 |

Violation categories, one reason per trade:

| Reason | Trades | Net |
| --- | ---: | ---: |
| Oversized | 23 | 9,099.50 |
| Revenge entry | 18 | −6,683.54 |
| No valid setup | 24 | −426.37 |
| Stop not honored | 33 | −7,126.13 |
| Total | 98 | −5,136.54 |

The unfiltered narrative names Oversized, $9,099.50 across 23 trades, as the largest absolute category net, and says a positive category total is not evidence that breaking the rule helped.

## PBIR validation

`powerbi-report-author validate` on the report folder returned `succeededWithWarnings`, error count 0. Remaining warnings:

- Dropdown slicers on Performance Drivers and the copied Risk & Discipline slicers are shorter than the validator's 76px header-plus-selector estimate. Page 3 copies the approved Page 2 slicer geometry and the same sync groups: ExitDate, Instrument, Strategy, and Session.
- The report schema 3.4.0 and visual container schema 2.15.0 could not be downloaded, so those schema checks were skipped.

Page 1 and Page 2 visual files were not edited. `pages.json` adds the Risk & Discipline page before the existing tooltip page.

## Layout refinement

The comparison matrix is 180px tall, with column headers on one line, so Adherent and Broken and the five metrics can show without a scrollbar. The violation chart is the same height. It has a visual filter for `RuleAdherence = Broken` and a second filter that excludes a blank `Violation Reason`. Under that filter the live model returns 98 trades and −5,136.54. Tooltips are unchanged. Chart container padding is 0. The adherence line is linear, with 5px circle markers, and the value axis is fixed from 0 to 1 so the percentage axis reads 0% to 100%. The risk title reads “Planned risk $500 · band $200–$750”. Title text boxes use the Page 1 border treatment: background `#0F172A`, border off, no radius.

## What was not rendered

Desktop preview and screenshots were not taken. The open Desktop window has unsaved changes. Reloading or saving that window can replace the files on disk. Close it without saving, discard recovery, and reopen `TradingPerformanceIntelligence.pbip`.

Properties that validation accepted and that still need a visual check:

- Line and column colors from `R Bin Color` and `Risk Band Color`.
- Green and rose fills on the violation bars.
- Card display units set to None, with cents on Maximum Drawdown and two decimal places on Rule Adherence Rate.
- Neutral white text on Average R, Rule Adherence Rate, and both streak cards.
- Matrix values for trade count, net P&L, expectancy, win rate, and average initial risk. The matrix has no tooltip role, so those values are the comparison.
- Long R-bucket labels on a 500px chart, and four violation bars in a 100px-tall chart. Labels may truncate. If they do, widen the R chart or shorten the violation chart title in Desktop. Do not add a second R-bin column.

## Backups

- Local backups of the PBIP were kept outside the repository, under the Power BI Report Authoring backups folder, before and after Page 3 was written. Those folders are not part of the public project.
