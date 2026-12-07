# DAX measure catalog

**Status:** Implemented in the live Desktop model and exported to the PBIP. The formulas below were the implementation target. Unfiltered results for seed `20251207` are unchanged. Query results are in [semantic model validation](../validation/semantic-model-validation.md).

The prompt names and the measure names in the model:

| Prompt name | Measure |
| --- | --- |
| Total Trades | Trade Count |
| Winning Trades | Win Count |
| Losing Trades | Loss Count |
| Breakeven Trades | Breakeven Count |
| Gross P&L | Total Gross P&L |
| Net P&L | Total Net P&L |
| Average R-Multiple | Average R |
| Aggregate Realized R | Realized R |
| Cumulative Net P&L | Running Net P&L |
| Reference Equity | Reference Account Equity |
| Non-Adherent Trades | Broken Trades |
| Adherent Net P&L | Net P&L Adherent |
| Non-Adherent Net P&L | Net P&L Broken |
| Adherent Expectancy | Expectancy Adherent |
| Non-Adherent Expectancy | Expectancy Broken |
| Maximum Drawdown | Max Drawdown |
| Maximum Drawdown Percentage | Max Drawdown (%) |

Compare a measure to `validation/expected_values.json` with no slicer selected. Additive sums of gross, commission, net, and initial risk must match to the cent. Averages and ratios must match within $0.01 or 0.0001. The Python figures round half up; a DAX average may show a fraction of a cent more precision before the format string is applied.

Slice checks use the same measure under a filter. Opening Drive must return 100 trades and net P&L of $11,742.42. Exit-month 2025-03 must return −$6,582.06. Those two are the acceptance probes in the business requirements.

## Unfiltered targets

| Measure | Expected value |
| --- | --- |
| Trade Count | 536 |
| Win Count / Loss Count / Breakeven Count | 258 / 278 / 0 |
| Total Gross P&L | 40061.00 |
| Total Commission | 5724.38 |
| Total Net P&L | 34336.62 |
| Win Rate | 258/536 = 48.1% |
| Average Win | 653.92 |
| Average Loss | −483.36 |
| Payoff Ratio | 1.353 |
| Expectancy | 64.06 |
| Profit Factor | 1.256 at three decimals. The unrounded ratio is in `expected_values.json` |
| Average R | 0.1189 |
| Realized R | 0.1192 |
| Median Net P&L | −114.04 |
| Average Hold Minutes | 41.4 |
| Average Initial Risk | 537.48 |
| Rule Adherence Rate | 438/536 = 81.7% |
| Adherent Trades / Broken Trades | 438 / 98 |
| Net P&L Adherent / Net P&L Broken | 39473.16 / −5136.54 |
| Expectancy Adherent / Expectancy Broken | 90.12 / −52.41 |
| Max Drawdown | 9871.31 |
| Longest Winning Streak / Longest Losing Streak | 13 / 14 |
| Positive Month Count / Months With Trades | 9 / 12 |

Best trade `SYN-2025-0499` net $2,432.00. Worst trade `SYN-2025-0307` net −$1,268.00. Streak endpoints and the drawdown peak and trough are in `validation/validation-results.md`.

## Performance

```dax
Trade Count = COUNTROWS(FactTrades)
```

Format `#,0`.

```dax
Total Gross P&L = SUM(FactTrades[GrossPnL])
```

```dax
Total Commission = SUM(FactTrades[Commission])
```

```dax
Total Net P&L = SUM(FactTrades[NetPnL])
```

Money format `$#,0.00;($#,0.00)` on every money measure below.

```dax
Win Count =
CALCULATE([Trade Count], FactTrades[Outcome] = "Win")
```

```dax
Loss Count =
CALCULATE([Trade Count], FactTrades[Outcome] = "Loss")
```

```dax
Breakeven Count =
VAR Result =
    CALCULATE ( [Trade Count], FactTrades[Outcome] = "Breakeven" )
RETURN
    IF ( ISBLANK ( [Trade Count] ), BLANK (), COALESCE ( Result, 0 ) )
```

The original `CALCULATE` returns blank when no row is a breakeven. A count of none, while other trades remain, is 0. An empty filter stays blank so a date with no trades does not become a zero.

```dax
Winning Net P&L =
CALCULATE([Total Net P&L], FactTrades[NetPnL] > 0)
```

```dax
Losing Net P&L =
CALCULATE([Total Net P&L], FactTrades[NetPnL] < 0)
```

Hide the two component measures. Profit factor and the expectancy cross-check use them.

```dax
Win Rate =
DIVIDE([Win Count], [Win Count] + [Loss Count])
```

Format `0.0%`. Breakeven trades are out of the denominator.

```dax
Average Win = DIVIDE([Winning Net P&L], [Win Count])
```

```dax
Average Loss = DIVIDE([Losing Net P&L], [Loss Count])
```

`Average Loss` is negative when the book has losses. Do not wrap it in `ABS` inside the measure. The payoff ratio takes the absolute value.

```dax
Payoff Ratio =
DIVIDE([Average Win], ABS([Average Loss]))
```

Format `0.000`.

```dax
Expectancy = DIVIDE([Total Net P&L], [Trade Count])
```

```dax
Profit Factor =
DIVIDE([Winning Net P&L], ABS([Losing Net P&L]))
```

Format `0.000`. Blank when the filter has no losing trades, which is the correct `DIVIDE` result.

```dax
Average R = AVERAGE(FactTrades[RMultiple])
```

```dax
Realized R =
DIVIDE([Total Net P&L], SUM(FactTrades[InitialRisk]))
```

Format both R measures `0.0000` while validating, and `0.00` on the card if the card is tight. Average R weights trades equally. Realized R weights them by dollars of initial risk.

```dax
Average Hold Minutes = AVERAGE(FactTrades[HoldMinutes])
```

Format `0.0`.

```dax
Median Net P&L = MEDIANX(FactTrades, FactTrades[NetPnL])
```

`MEDIANX` averages the two central values when the count is even. The Python median does the same and then rounds to the cent. Tolerance is $0.01. Expected unfiltered value −114.04.

## Consistency

`Running Net P&L` uses the active exit-date relationship. On a line chart with `DimDate[Date]` on the axis, each point is the sum of net P&L for exits on or before that date, inside the current slicer selection.

```dax
Running Net P&L =
CALCULATE(
    [Total Net P&L],
    FILTER(
        ALLSELECTED(DimDate[Date]),
        DimDate[Date] <= MAX(DimDate[Date])
    )
)
```

This is a daily curve. A decline that starts and ends inside one calendar day can be deeper than the daily line. The Max Drawdown KPI is trade-level for that reason. Say so in the overview caption.

```dax
Net P&L Prior Month =
CALCULATE(
    [Total Net P&L],
    DATEADD(DimDate[Date], -1, MONTH)
)
```

January is blank. That is expected. Do not add a prior-year measure to the overview.

```dax
Months With Trades =
COUNTROWS(
    FILTER(
        SUMMARIZE(
            DimDate,
            DimDate[YearMonth],
            "@Trades", [Trade Count]
        ),
        [@Trades] > 0
    )
)
```

```dax
Positive Month Count =
COUNTROWS(
    FILTER(
        SUMMARIZE(
            DimDate,
            DimDate[YearMonth],
            "@PnL", [Total Net P&L],
            "@Trades", [Trade Count]
        ),
        [@Trades] > 0 && [@PnL] > 0
    )
)
```

```dax
Percent of Months Profitable =
DIVIDE([Positive Month Count], [Months With Trades])
```

Unfiltered target: 9 positive months out of 12, which is 75.0%. A month with trades and a net of zero would count as traded and not as positive. This sample has no such month.

```dax
Best Trade = MAXX(FactTrades, FactTrades[NetPnL])
```

```dax
Worst Trade = MINX(FactTrades, FactTrades[NetPnL])
```

Expected unfiltered values: 2432.00 and −1268.00.

### Max drawdown

Proposed, and not executed. The unfiltered expected value is **9871.31**. Do not put the measure on a page until Desktop returns that value on the full model.

The pattern walks trades in the current filter, orders them by exit timestamp and `TradeId`, and returns the largest peak-to-trough gap of cumulative net P&L. It is quadratic in the trade count. At 536 rows that is acceptable.

```dax
Max Drawdown =
VAR TradeLevel =
    ADDCOLUMNS(
        SUMMARIZE(
            FactTrades,
            FactTrades[TradeId],
            FactTrades[ExitTimestamp]
        ),
        "@Net", CALCULATE(SUM(FactTrades[NetPnL]))
    )
VAR WithCumulative =
    ADDCOLUMNS(
        TradeLevel,
        "@Cumulative",
            VAR ExitAt = [ExitTimestamp]
            VAR TradeAt = [TradeId]
            RETURN
                SUMX(
                    FILTER(
                        TradeLevel,
                        [ExitTimestamp] < ExitAt
                            || ([ExitTimestamp] = ExitAt && [TradeId] <= TradeAt)
                    ),
                    [@Net]
                )
    )
VAR WithPeak =
    ADDCOLUMNS(
        WithCumulative,
        "@Peak",
            VAR ExitAt = [ExitTimestamp]
            VAR TradeAt = [TradeId]
            RETURN
                MAXX(
                    FILTER(
                        WithCumulative,
                        [ExitTimestamp] < ExitAt
                            || ([ExitTimestamp] = ExitAt && [TradeId] <= TradeAt)
                    ),
                    [@Cumulative]
                )
    )
RETURN
    MAXX(WithPeak, [@Peak] - [@Cumulative])
```

Column names inside `SUMMARIZE` sometimes need the table prefix when this is pasted. If Desktop returns a blank or a different number, fix the column references and re-check against 9871.31 before changing the business definition. The daily `Running Net P&L` visual is not a substitute for this test.

Percent of the reference-equity peak divides that dollar decline by the equity peak at which it occurred. The Python value is 8.8% when shown to one decimal. Implement the percent measure only after the dollar measure matches, using a curve that starts at `Reference Account Equity`.

### Streaks

Proposed, and not executed. Unfiltered targets: longest winning streak **13** (`SYN-2025-0233` through `SYN-2025-0245`) and longest losing streak **14** (`SYN-2025-0034` through `SYN-2025-0046`).

Algorithm, in exit order then `TradeId`:

1. Walk the filtered trades.
2. A win extends the current win run and resets the loss run. A loss does the opposite.
3. A breakeven resets both. This sample has no breakeven, so the rule is here for the definition.
4. Return the longest run.

A calculated column cannot answer this under a slicer, because the run depends on which trades remain and on their exit order. Implement the measure when the model exists, and ship it only after the unfiltered lengths and the endpoint trade codes match.

## Risk

```dax
Total Initial Risk = SUM(FactTrades[InitialRisk])
```

```dax
Average Initial Risk = AVERAGE(FactTrades[InitialRisk])
```

```dax
Average Planned Risk = AVERAGE(FactTrades[PlannedRisk])
```

Unfiltered planned risk is 500.00 on every row, so the average is 500.00.

```dax
Average Risk vs Plan =
DIVIDE([Average Initial Risk], [Average Planned Risk])
```

```dax
Reference Account Equity =
MAX(ModelParameters[ReferenceAccountEquity])
```

```dax
Average Risk % of Reference Equity =
DIVIDE([Average Initial Risk], [Reference Account Equity])
```

Format `0.00%`. Unfiltered average risk of 537.48 is 0.54% of the $100,000 reference. The written rule is 0.50%. The gap is contract granularity inside the $200–$750 band, plus the oversized trades.

```dax
Stop Exceeded Count =
CALCULATE([Trade Count], FactTrades[ExitReason] = "Stop exceeded")
```

Unfiltered target: 23.

```dax
Worst R = MIN(FactTrades[RMultiple])
```

`Worst Trade` and `Worst R` can be different trades. The risk page should say which is which. `Worst Trade` is the largest dollar loss. `Worst R` is the worst multiple of that trade's own initial risk.

## Discipline

```dax
Adherent Trades =
CALCULATE([Trade Count], FactTrades[RuleAdherence] = "Adherent")
```

```dax
Broken Trades =
CALCULATE([Trade Count], FactTrades[RuleAdherence] = "Broken")
```

```dax
Rule Adherence Rate = DIVIDE([Adherent Trades], [Trade Count])
```

```dax
Net P&L Adherent =
CALCULATE([Total Net P&L], FactTrades[RuleAdherence] = "Adherent")
```

```dax
Net P&L Broken =
CALCULATE([Total Net P&L], FactTrades[RuleAdherence] = "Broken")
```

```dax
Expectancy Adherent =
CALCULATE([Expectancy], FactTrades[RuleAdherence] = "Adherent")
```

```dax
Expectancy Broken =
CALCULATE([Expectancy], FactTrades[RuleAdherence] = "Broken")
```

```dax
Average R Adherent =
CALCULATE([Average R], FactTrades[RuleAdherence] = "Adherent")
```

```dax
Average R Broken =
CALCULATE([Average R], FactTrades[RuleAdherence] = "Broken")
```

The catalog does not need a separate net measure for a break-reason chart. Page 3 uses `Violation Reason`, which is blank when `RuleBreakReason` is None, so the violation chart shows only the four non-adherent reasons. Each trade has one reason, so those four nets sum to the non-adherent total without double-counting. A sum over `Violation Reason` that includes the blank row also includes the 438 adherent trades. The chart value is `Driver Net P&L`, which equals `Total Net P&L` and shows cents. Tooltips use `Trade Count`, `Expectancy`, `Average Initial Risk`, and `Average R`.

Unfiltered break totals to preserve when that visual is tested:

| Reason | Trades | Net P&L | Average initial risk |
| --- | ---: | ---: | ---: |
| None | 438 | 39473.16 | 496.48 |
| Oversized | 23 | 9099.50 | 1020.87 |
| Stop not honored | 33 | −7126.13 | 481.82 |
| No valid setup | 24 | −426.37 | 474.58 |
| Revenge entry | 18 | −6683.54 | 1103.33 |

## Drivers

```dax
Share of Trades =
DIVIDE([Trade Count], CALCULATE([Trade Count], ALLSELECTED(FactTrades)))
```

```dax
Share of Net P&L =
DIVIDE(
    [Total Net P&L],
    CALCULATE([Total Net P&L], ALLSELECTED(FactTrades))
)
```

`Share of Net P&L` is negative for a losing slice when the selected total is positive, and it can exceed 100% when slices offset each other. Prefer net P&L and expectancy on the drivers page, and use the share measures only where that behavior is labeled.

Strategy, instrument, session, weekday, and hour visuals use the performance measures above. They do not need a private copy of net P&L.

## Audit

Hide this folder. These measures recompute the journal from prices and the instrument table. They are the in-model form of the Python check. On the full model each gap should be $0.00.

```dax
Audit Gross P&L =
SUMX(
    FactTrades,
    FactTrades[DirectionSign]
        * (FactTrades[ExitPrice] - FactTrades[EntryPrice])
        * RELATED(DimInstrument[PointValue])
        * FactTrades[Quantity]
)
```

```dax
Audit Commission =
SUMX(
    FactTrades,
    RELATED(DimInstrument[CommissionPerContractRoundTurn]) * FactTrades[Quantity]
)
```

```dax
Audit Initial Risk =
SUMX(
    FactTrades,
    ABS(FactTrades[EntryPrice] - FactTrades[StopPrice])
        * RELATED(DimInstrument[PointValue])
        * FactTrades[Quantity]
)
```

```dax
Audit Gross Gap = [Audit Gross P&L] - [Total Gross P&L]
```

```dax
Audit Commission Gap = [Audit Commission] - [Total Commission]
```

```dax
Audit Risk Gap = [Audit Initial Risk] - [Total Initial Risk]
```

```dax
Audit Net Gap =
([Audit Gross P&L] - [Audit Commission]) - [Total Net P&L]
```

If a gap is more than a cent, stop and reconcile before formatting the report. The Python validator already found an exact match on all 536 rows, so a nonzero gap means the import types, the relationships, or the direction sign drifted.

## Folders

| Folder | Measures |
| --- | --- |
| Performance | Trade Count through Average Hold Minutes, plus Median Net P&L |
| Consistency | Running Net P&L, prior month, month counts, best and worst trade, simple return, running equity peak, drawdown, max drawdown, streaks |
| Risk | Initial risk, planned risk, reference equity, stop-exceeded count, worst R |
| Discipline | Adherence counts, rates, and the adherent/broken expectancy and R |
| Drivers | Share of Trades, Share of Net P&L |
| Audit | Audit Gross P&L, Audit Commission, Audit Initial Risk, and the four gap measures. Hidden |
| Report | Average Loss (Absolute), Reporting Period, Performance Narrative, the Page 2 driver measures, and the Page 3 display, equity, risk-band, color, and narrative measures. Average Loss itself stays negative |

## Filter context

Selected-period measures, including sums, rates, expectancy, streaks, and max drawdown, use only the trades that remain in the filter. Streaks and drawdown sort those trades by exit timestamp, then `TradeId`. A slicer restarts that sequence. It does not continue the full-history equity curve.

`Reference Account Equity` reads the disconnected parameter row. Fact filters do not change it.

`Simple Return` divides selected-period net P&L by that constant. It is not the return from equity at the start of the slice, and it is not time-weighted.

`Running Net P&L` is the daily curve. On a `DimDate[Date]` axis, each point sums exit-date net P&L on or before that date, inside the dates that remain selected. A query that filters one date and does not place the other dates in the selection does not accumulate earlier dates. That is `ALLSELECTED`.

`Max Drawdown` is trade-level because a decline can start and end inside one calendar day. `Max Drawdown (%)` divides that dollar decline by reference equity plus the cumulative net at the peak where the decline occurred. On a slice, cumulative net restarts, so the percent is not the account's drawdown from its actual equity at the start of the slice. On the unfiltered journal the curve starts at the reference equity.

`Running Equity Peak` is the highest reference-equity balance inside the current filter. It is a scalar for the whole selection. `Drawdown` is the gap at the last trade in that same sequence. It is not the maximum gap.

## Additions

These measures were not given a formula in the original catalog. Drawdown and streaks use the exit order defined above.

```dax
Simple Return =
DIVIDE ( [Total Net P&L], [Reference Account Equity] )
```

```dax
Max Drawdown (%) =
VAR ReferenceEquity = [Reference Account Equity]
VAR TradeLevel =
    ADDCOLUMNS (
        SUMMARIZE ( FactTrades, FactTrades[TradeId], FactTrades[ExitTimestamp] ),
        "@Net", CALCULATE ( SUM ( FactTrades[NetPnL] ) )
    )
VAR WithCumulative =
    ADDCOLUMNS (
        TradeLevel,
        "@Cumulative",
            VAR ExitAt = [ExitTimestamp]
            VAR TradeAt = [TradeId]
            RETURN
                SUMX (
                    FILTER (
                        TradeLevel,
                        [ExitTimestamp] < ExitAt
                            || ( [ExitTimestamp] = ExitAt && [TradeId] <= TradeAt )
                    ),
                    [@Net]
                )
    )
VAR WithPeak =
    ADDCOLUMNS (
        WithCumulative,
        "@Peak",
            VAR ExitAt = [ExitTimestamp]
            VAR TradeAt = [TradeId]
            RETURN
                MAXX (
                    FILTER (
                        WithCumulative,
                        [ExitTimestamp] < ExitAt
                            || ( [ExitTimestamp] = ExitAt && [TradeId] <= TradeAt )
                    ),
                    [@Cumulative]
                )
    )
VAR MaxGap = MAXX ( WithPeak, [@Peak] - [@Cumulative] )
VAR EquityPeak =
    MAXX (
        FILTER ( WithPeak, [@Peak] - [@Cumulative] = MaxGap ),
        ReferenceEquity + [@Peak]
    )
RETURN
    DIVIDE ( MaxGap, EquityPeak )
```

`Running Equity Peak`, `Drawdown`, and `Drawdown (%)` use the same trade ordering. `Longest Winning Streak` and `Longest Losing Streak` group consecutive outcomes in that order. A breakeven resets both runs. The expressions are in `FactTrades.tmdl`.

The Performance Overview page uses three more measures. `Average Loss (Absolute)` is `ABS ( [Average Loss] )` so the comparison visual can show magnitude while `Average Loss` stays negative. `Reporting Period` formats the earliest and latest exit timestamps still in the filter. `Performance Narrative` uses the existing `Payoff Ratio` and states whether the filtered book is profitable, unprofitable, or breakeven, plus the win rate, expectancy, and how average wins compare with average losses. An empty filter says there are no closed trades. The text says the figures are synthetic.

Performance Drivers adds twelve measures and the `Performance Metric` field parameter. `Driver Net P&L` and `Driver Win Rate` equal the base measures and carry the Page 2 formats `$#,0.00;($#,0.00)` and `0.00%`. Expectancy, Profit Factor, and Trade Count are used directly because their formats already match the page. `Minimum Sample Size` is 20. `Sample Size Note` says whether the current category is missing, under that cutoff, or at or above it. `Selected Metric Name` reads the field parameter's hidden fields column. `Selected Driver Value` returns the numeric measure for that name and is used for ranking and color, not as a chart value. `Driver Narrative` names the highest strategy and session on the selected metric among categories with at least 20 trades, including ties, an empty filter, and a filter where nothing qualifies. `Driver Point Color` returns a hex color for the selected metric. Four title measures prefix the selected metric name. The expressions are in `FactTrades.tmdl`.

Risk & Discipline adds ten measures. `Max Drawdown (Full)`, `Rule Adherence Rate (Detail)`, and `Average R (Display)` repeat the base measures with formats `$#,0.00;($#,0.00)`, `0.00%`, and `0.00"R"`. Unfiltered Average R of 0.1189 displays as 0.12R. The Page 1 card keeps the whole-dollar drawdown format, and existing tooltips keep the one-decimal adherence format. `Reference Equity Curve` adds `Running Net P&L` to the synthetic $100,000 reference. `Daily Equity Peak` is the highest of that curve on or before the current exit date inside the selected dates. `Daily Drawdown` is the curve minus that peak, so it is zero or negative. These three are daily exit-date grain. They are not the closed-trade `Max Drawdown`. `Risk Band Trade Count` counts trades in the selected `Risk Band` label and returns 0 when that band is empty and the filter still has trades. `Risk Band Share` divides that count by `Trade Count`. `R Bin Color` and `Risk Band Color` return hex colors. `Risk Discipline Narrative` states adherence, adherent and non-adherent net, closed-trade drawdown, and the violation category with the largest absolute net. It says a positive category total is not evidence that breaking the rule helped. An empty filter says no closed trades match. The text says the figures are synthetic. The expressions are in `FactTrades.tmdl`.

`Reference Equity Curve`, `Daily Equity Peak`, `Daily Drawdown`, and the risk-band counts are not rows in `validation/expected_values.json`. The display wrappers were checked against the existing drawdown and adherence values.

## Inventory at publication

The model has 8 tables, 109 columns, 11 calculated columns, 2 calculated tables, 86 measures, 5 relationships, 3 hierarchies, and 1 Power Query parameter. All 86 measures are on `FactTrades`. Display folders are Performance, Consistency, Risk, Discipline, Drivers, Audit, Report, and Technical.
