# Data dictionary

**Classification:** Synthetic demonstration data. Not a brokerage statement, not a real trading record, and not investment advice. Prices are a seeded random walk, not historical market data.

**Grain:** `FactTrades` has one row per closed trade. Quantity is constant from entry to exit. There is one exit price. Open trades are absent.

**Timezone:** `EntryTimestamp` and `ExitTimestamp` are exchange-local America/New_York clock times. The files do not store an offset. Date keys are the calendar date of those clock times. Sunday evening is part of the futures week. Saturday is closed.

**Files:** `sample-data/`. The generator is `data/generate_synthetic_trades.py`, seed `20251207`, version `1.0.0`.

## Formulas

Point value and tick size live on `DimInstrument` and are joined by `InstrumentKey`. Direction text sets the sign: Long = +1, Short = −1.

```
Gross P&L     = DirectionSign × (ExitPrice − EntryPrice) × PointValue × Quantity
Commission    = CommissionPerContractRoundTurn × Quantity
Net P&L       = Gross P&L − Commission
Initial risk  = |EntryPrice − StopPrice| × PointValue × Quantity
R multiple    = Net P&L / Initial risk
```

The tick form is the same money, because tick value = point value × 0.25:

```
Gross P&L = DirectionSign × tick move × TickValue × Quantity
```

Stored money is rounded half up to the cent. R is rounded half up to four decimal places. Outcome is Win when net is positive, Loss when net is negative, and Breakeven when net is zero.

`InitialRisk` is the risk implied by the stop that was recorded at entry. A later decision to hold through that stop does not rewrite initial risk, so R can be worse than −1.

`PlannedRisk` is the written budget for that trade. In this sample it is $500.00 on every row. The acceptable band for an adherent trade is $200.00 through $750.00, because a single contract cannot always land on $500. Oversized and revenge trades are above $750.00.

## Worked examples

These are hand-calculated. They are not rows from the journal. The validator asserts each result.

**Long ES, 1 contract.** Entry 6000.00, exit 6002.00, stop 5992.00. Point value $50. Commission $4.50.

- Gross = 2 × 50 × 1 = $100.00
- Net = 100.00 − 4.50 = $95.50
- Initial risk = 8 × 50 × 1 = $400.00
- R = 95.50 / 400 = 0.23875, stored as 0.2388
- Outcome = Win

**Short MNQ, 5 contracts.** Entry 21000.00, exit 21010.00, stop 21040.00. Point value $2. Commission $1.24 per contract.

- Gross = −1 × 10 × 2 × 5 = −$100.00
- Commission = 1.24 × 5 = $6.20
- Net = −$106.20
- Initial risk = 40 × 2 × 5 = $400.00
- R = −0.2655
- Outcome = Loss

**Long MES, 10 contracts.** Entry 6000.00, exit 6001.25, stop 5996.00. Five ticks. Tick value $1.25. Point value $5.

- Gross from points = 1.25 × 5 × 10 = $62.50
- Gross from ticks = 5 × 1.25 × 10 = $62.50
- Commission = $12.40
- Net = $50.10
- Initial risk = 4 × 5 × 10 = $200.00
- R = 0.2505

**Short NQ, 1 contract.** Entry 21000.00, exit 20980.00, stop 21025.00. Point value $20. Commission $4.50.

- Gross = −1 × (20980 − 21000) × 20 = $400.00
- Net = $395.50
- Initial risk = 25 × 20 = $500.00
- R = 0.7910

## FactTrades

536 rows. Sorted by `TradeId`, which is entry time, with creation order as the tie-break. Drawdown and streaks are computed by re-sorting on exit time. Do not store a running equity balance on this table.

| Column | Type | Description |
| --- | --- | --- |
| TradeId | Whole number | Surrogate key, 1 through 536 |
| TradeCode | Text | `SYN-2025-` plus the id on four digits. Marks the row as synthetic even if it is copied alone |
| DataClassification | Text | Always `Synthetic` |
| InstrumentKey | Whole number | Foreign key to `DimInstrument` |
| StrategyKey | Whole number | Foreign key to `DimStrategy` |
| SessionKey | Whole number | Foreign key to `DimSession`. This is the session of the entry, including when the exit lands on the session boundary |
| ContractCode | Text | Root, month code, and two-digit year, such as `ESH25` or `MNQH26`. Chosen from the entry date by the roll rule below |
| EntryDateKey | Whole number | `YYYYMMDD` of the entry clock date |
| ExitDateKey | Whole number | `YYYYMMDD` of the exit clock date. Seven trades differ from the entry date |
| EntryTimestamp | Datetime | Entry, minute resolution, local exchange time |
| ExitTimestamp | Datetime | Exit, after the entry, inside the entry session's close |
| EntryHour | Whole number | Hour of `EntryTimestamp`, 0–23. Degenerate attribute for the hour chart |
| EntryMinute | Whole number | Minute of `EntryTimestamp` |
| HoldMinutes | Whole number | Whole minutes from entry to exit. In this sample, 8 through 150 |
| Direction | Text | `Long` or `Short` |
| DirectionSign | Whole number | +1 or −1. Must agree with `Direction` |
| Quantity | Whole number | Contracts. The generator caps adherent e-minis at 4 and adherent micros at 20. Size breaks are capped at 6 e-minis or 40 micros. In this seed the largest e-mini quantity is 4 and the largest micro quantity is 34 |
| EntryPrice | Fixed decimal | Fill, multiple of 0.25. Within 0.40% of that day's synthetic reference for the underlying |
| ExitPrice | Fixed decimal | Fill, multiple of 0.25 |
| StopPrice | Fixed decimal | Initial protective stop, multiple of 0.25, on the losing side of entry |
| GrossPnL | Fixed decimal | Formula above, in USD |
| Commission | Fixed decimal | Formula above, in USD |
| NetPnL | Fixed decimal | Formula above, in USD |
| InitialRisk | Fixed decimal | Formula above, in USD. Always positive |
| PlannedRisk | Fixed decimal | Always 500.00 in this sample |
| RMultiple | Fixed decimal | Net / initial risk, four decimal places |
| Outcome | Text | `Win`, `Loss`, or `Breakeven` from the sign of net P&L |
| RuleAdherence | Text | `Adherent` or `Broken` |
| RuleBreakReason | Text | `None` when adherent. Otherwise one of `Oversized`, `Stop not honored`, `No valid setup`, `Revenge entry` |
| ExitReason | Text | `Target`, `Stop`, `Early scratch`, `Time stop`, or `Stop exceeded` |

`RuleAdherence = Adherent` only when `RuleBreakReason = None`. `ExitReason = Stop exceeded` only when the reason is `Stop not honored`. A stop-not-honored trade can still exit at a target if price recovers after the stop was abandoned. An early scratch or a time stop stays inside the original stop. An honored stop fill is at the stop or up to two ticks through it.

## DimDate

365 rows, 2025-01-01 through 2025-12-31, with no gaps. Mark `Date` as the model's date column when the model is built.

| Column | Type | Description |
| --- | --- | --- |
| DateKey | Whole number | `YYYYMMDD`. Relationship key |
| Date | Date | Calendar date |
| Year | Whole number | 2025 |
| Quarter | Whole number | 1–4 |
| QuarterLabel | Text | `2025 Q1` through `2025 Q4` |
| MonthNumber | Whole number | 1–12. Sort column for `MonthName` |
| MonthName | Text | English month name, locale-fixed in the generator |
| MonthShort | Text | Jan–Dec |
| YearMonth | Text | `2025-01` style. Sorts as text. Use this on the monthly chart |
| IsoWeek | Whole number | ISO week number |
| IsoYear | Whole number | ISO week-year. December 29–31, 2025 fall in ISO week 1 of 2026. Do not group weeks by `Year` alone |
| DayOfMonth | Whole number | 1–31 |
| DayOfWeekNumber | Whole number | ISO weekday, Monday = 1 through Sunday = 7 |
| DayName | Text | English weekday. This is the calendar date's weekday. The drivers page uses the entry timestamp's weekday instead, because the active relationship is the exit date |
| DayShort | Text | Mon–Sun |
| IsWeekend | Boolean | Saturday and Sunday |
| IsUSEquityHoliday | Boolean | Full US equity close. See the holiday list below |
| HolidayName | Text | Holiday name, or blank |
| IsFuturesTradingDay | Boolean | A session can open. Sundays are true except the Sunday before a Monday holiday. Saturdays and full holidays are false |
| IsCashSessionDay | Boolean | Weekday that is not a full holiday |
| IsScheduledTimeOff | Boolean | True on 2025-07-14 through 2025-07-18. The trader is away. The market is open and the price path still moves |
| DataClassification | Text | `Synthetic` |

Full closes in this calendar: New Year's Day (Jan 1), Martin Luther King Jr. Day (Jan 20), Presidents Day (Feb 17), Good Friday (Apr 18), Memorial Day (May 26), Juneteenth (Jun 19), Independence Day (Jul 4), Labor Day (Sep 1), Thanksgiving Day (Nov 27), Christmas Day (Dec 25). The Sunday evening before a Monday holiday is also closed. July 3, the Friday after Thanksgiving, and Christmas Eve are ordinary sessions in this sample.

## DimInstrument

| Column | Type | Description |
| --- | --- | --- |
| InstrumentKey | Whole number | 1 ES, 2 MES, 3 NQ, 4 MNQ |
| Symbol | Text | Root symbol |
| InstrumentName | Text | CME product name |
| AssetClass | Text | `Equity index futures` |
| Underlying | Text | `S&P 500` or `Nasdaq-100`. MES follows the ES path. MNQ follows the NQ path |
| ProductSize | Text | `E-mini` or `Micro E-mini` |
| Exchange | Text | `CME` |
| Currency | Text | `USD` |
| TickSize | Fixed decimal | 0.25 index points for all four |
| TickValue | Fixed decimal | Dollars per tick per contract: ES 12.50, MES 1.25, NQ 5.00, MNQ 0.50 |
| PointValue | Fixed decimal | Dollars per index point: ES 50, MES 5, NQ 20, MNQ 2 |
| CommissionPerContractRoundTurn | Fixed decimal | Synthetic retail round-turn: ES 4.50, MES 1.24, NQ 4.50, MNQ 1.24. This is not an exchange fee schedule |
| DataClassification | Text | `Synthetic` |

Tick value equals point value times tick size on every row.

## DimStrategy

Names are generic teaching labels for common intraday ideas. They are not a private playbook and not a recommendation.

| Key | Code | Name | Family | Preferred session |
| --- | --- | --- | --- | --- |
| 1 | OD | Opening Drive | Momentum | RTH Open |
| 2 | VWAP | VWAP Reversion | Mean reversion | RTH Midday |
| 3 | TC | Trend Continuation | Trend | RTH Midday |
| 4 | ORB | Opening Range Breakout | Breakout | RTH Open |
| 5 | AC | Afternoon Continuation | Momentum | RTH Afternoon |

`HoldingStyle` is `Intraday` for all five. `PreferredSessionName` is the usual session, not a constraint. Trades occur in other sessions. `PlanSummary` is a one-sentence description. `DataClassification` is `Synthetic`.

The generator's base win rates are not columns. They are documented below so a measured win rate is not mistaken for the input.

## DimSession

Times are America/New_York. `SessionKey` is assigned from the entry clock. Entries are sampled inside the session and not in its last 15 minutes, so a time stop still has a few minutes of room. The dimension shows the full analytical window.

| Key | Code | Name | Sort | Window | Crosses midnight | RTH | Group |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ASIA | Asia Overnight | 1 | 18:00–02:00 | true | false | Overnight |
| 2 | LONDON | London | 2 | 02:00–08:00 | false | false | Overnight |
| 3 | PRE | Pre-Market | 3 | 08:00–09:30 | false | false | Cash adjacent |
| 4 | RTH_OPEN | RTH Open | 4 | 09:30–11:00 | false | true | Regular trading hours |
| 5 | RTH_MID | RTH Midday | 5 | 11:00–14:00 | false | true | Regular trading hours |
| 6 | RTH_AFT | RTH Afternoon | 6 | 14:00–16:00 | false | true | Regular trading hours |
| 7 | AFTER | After Hours | 7 | 16:00–17:00 | false | false | Cash adjacent |

`CrossesMidnight` is true only for Asia Overnight. The 17:00–18:00 halt has no session. Asia entries in this sample are evening entries only (18:00 up to 23:30). Exits from those entries may fall after midnight and before 02:00. The 00:00–02:00 window is not used for new entries.

Friday has no evening Asia session. A Sunday before a Monday holiday has none either.

## ModelParameters

One row. No relationship to the fact. Measures read it with `MAX` or `SELECTEDVALUE`.

| Column | Value in this sample |
| --- | --- |
| ParameterKey | 1 |
| ReferenceAccountEquity | 100000.00 |
| PlannedRiskPerTrade | 500.00 |
| AcceptableRiskLow | 200.00 |
| AcceptableRiskHigh | 750.00 |
| PriceTimeZone | America/New_York |
| GeneratorSeed | 20251207 |
| GeneratorVersion | 1.0.0 |
| DataClassification | Synthetic |
| Disclaimer | The full synthetic-data sentence |

## Contract roll

The front contract is the nearest quarterly month (H March, M June, U September, Z December) whose roll date is still strictly after the entry date. The roll date is the third Friday of the contract month minus eight days, which is the Thursday of the prior week. An entry on the roll date uses the next contract.

Examples the validator locks: `ESH25` on 2025-01-02, `MESH25` on 2025-03-12, `NQM25` on 2025-03-13, `ESU25` on 2025-06-12, `ESZ25` on 2025-09-11, `MESZ25` on 2025-12-10, `MNQH26` on 2025-12-11.

## Generator assumptions

The script is the authority for every coefficient. This section records what those coefficients mean. Measured statistics will not match the inputs one-for-one. Do not publish the inputs as findings.

**Price path.** A Gaussian random walk, ES then NQ, snapped to a 0.25 tick. Cash-session weekdays take a session step. Open Sundays take a small gap. Holidays and Saturdays carry forward. The walk is mean-reverting once price is far from the 6000 / 21000 anchors. The daily value is a reference level used to place the entry. It is not an official open or close. The exit is a tick offset from the entry, so it is not required to match the next day's reference. The path file is `validation/underlying_reference_path.json`. `SimulatorRegime` on that file is the month's input name.

**Monthly inputs.** Each month has its own drift, volatility, participation, win-rate adjustment, stop-width bias, and optional setup adjustment. The input names are January range, February trend, March high volatility, April disrupted, May lighter participation, June mean reversion, July quiet, August whipsaw, September trend, October mixed volatility, November trend, and December thin participation. April 7–11 and August 4–8 add a further win-rate penalty, a higher chance of a rule break, and wider stops.

**Setups.** Base win rates differ. Opening Range Breakout is the weak input. Targets are multiples of the stop distance and differ by setup: mean-reversion targets are nearer, trend and breakout targets are farther. In this seed Opening Range Breakout still finished slightly positive. That is a sample result, not a second input.

**Scheduling.** Setups are weighted toward the sessions where they are usually taught (opening drive at the cash open, VWAP midday, afternoon continuation into the close). Session P&L therefore mixes time-of-day with setup mix. No separate weekday or hour edge is planted.

**Instruments.** The outcome draw does not depend on the symbol. ES and MES share the S&P path. NQ and MNQ share the Nasdaq path. When an adherent e-mini stop would risk more than $750 per contract, the trade is recorded on the micro instead. That is why NQ has fewer rows than MNQ. Differences between ES and MES in the results are sampling variation plus the quantity needed to hold risk near $500.

**Rules.** A trade breaks a rule more often after two or three consecutive closed losses, and somewhat more often after four consecutive closed wins. The closed trades that count are those whose exit is at or before the new entry. Oversizing keeps the setup's outcome model and increases quantity, so it can be profitable in dollars while violating the budget. Revenge entries increase quantity and use a worse win rate. Trades with no valid setup use a weak, roughly flat model and a 1R target. Stop-not-honored trades usually exit beyond the stop; a minority still reach the original target.

**Fills.** Honored stop losses slip by 0, 1, or 2 ticks. Stop-exceeded fills are at least 4 ticks through the stop on ES/MES and at least 8 ticks on NQ/MNQ. Targets can slip a tick or two either way. About 7% of ordinary trades, and 10% in the two stress weeks, are early scratches inside the stop. A trade whose sampled hold would run past the session close is cut at the close and the price result is shortened with it. Hold time is otherwise a draw from a setup-specific range. It is not a reconstructed tick path. Winners are not systematically given a longer clock except through that time-stop rule.

**Account.** Reference equity $100,000. Planned risk $500. No deposits, withdrawals, or open-trade marks. Simple return is net P&L divided by $100,000.

**Calendar exceptions.** The trader takes July 14–18 off. Early-close sessions around July 4, Thanksgiving, and Christmas are full sessions here. A Dec 31 evening entry is not generated, because the exit would fall on January 1 and outside the date table. This seed has no such entry anyway. The last entry is December 30.

## Limitations

- One lot size and one exit. No scale-out, no partial fill, no added contracts.
- Commission is the only cost. There is no separate exchange, clearing, or platform fee, and no borrow or funding cost.
- Slippage is a small tick draw, not a function of the day's range or of quantity.
- The outcome is drawn when the trade is entered. It is not the result of a path that a later bar could have invalidated.
- Overlapping trades are allowed. The psychology state ignores a trade that has not exited yet. The published streaks ignore entry order and use exit order instead. Those two sequences answer different questions.
- The reference price and the fill are linked only at entry, and only within 0.40%.
- ISO weeks at the end of December belong to 2026. The report hierarchy should use calendar year and month.
- The model, the DAX, and the report pages are not built yet.
