# Semantic model specification

**Status:** Built in the local Desktop model and exported to this project's PBIP. This document remains the design. Validation is in [semantic model validation](../validation/semantic-model-validation.md). Decisions that go beyond this design are in [modeling decisions](modeling-decisions.md).

## Storage and refresh

Import the six CSVs in `sample-data/`. Leave `generation_manifest.json` and `validation/underlying_reference_path.json` outside the model.

Use Import mode. The journal is a static demonstration file, so DirectQuery and incremental refresh add nothing. Refresh is a local file reload.

In Power Query:

- UTF-8, comma separator, period decimal, no disclaimer row above the header.
- Parse timestamps with the invariant format `yyyy-MM-dd HH:mm:ss`. Do not let a locale guess the date.
- Keys, hours, minutes, hold, quantity, and the direction sign are whole numbers.
- Prices, P&L, commission, risk, R, point value, tick size, and tick value are fixed decimal numbers. Fixed decimal avoids binary-float drift against the cent-rounded CSV.
- Booleans stay boolean.
- Do not add a running-total column in Power Query. Drawdown is a measure so it respects filters and a defined sort.

Mark `DimDate[Date]` as the date table. The column is continuous for all 365 days of 2025.

There is no row-level security. The data are synthetic and contain no account identifier.

## Star

```mermaid
flowchart LR
  FactTrades[FactTrades<br/>one closed trade]
  DimDate[DimDate]
  DimInstrument[DimInstrument]
  DimStrategy[DimStrategy]
  DimSession[DimSession]
  ModelParameters[ModelParameters<br/>one row, disconnected]
  FactTrades -->|ExitDateKey active| DimDate
  FactTrades -->|EntryDateKey inactive| DimDate
  FactTrades --> DimInstrument
  FactTrades --> DimStrategy
  FactTrades --> DimSession
  ModelParameters -.-> FactTrades
```

`ModelParameters` is not a dimension of the trade. It holds the reference equity and the risk budget so those literals are data. Measures read the single row. Do not join it to the fact.

Entry hour and entry minute stay on the fact as degenerate attributes. A 48-row time dimension is easy to add later from those two columns. It is omitted here so the star stays the four dimensions that were requested. Weekday for the drivers page is a calculated column on the entry timestamp, described below, because `DimDate[DayName]` follows whichever date role is active.

## Relationships

All are many-to-one, single-direction, from the fact to the dimension.

| From | To | Active | Role |
| --- | --- | --- | --- |
| `FactTrades[ExitDateKey]` | `DimDate[DateKey]` | Yes | Exit date. Default for P&L over time |
| `FactTrades[EntryDateKey]` | `DimDate[DateKey]` | No | Entry date |
| `FactTrades[InstrumentKey]` | `DimInstrument[InstrumentKey]` | Yes | Instrument |
| `FactTrades[StrategyKey]` | `DimStrategy[StrategyKey]` | Yes | Strategy |
| `FactTrades[SessionKey]` | `DimSession[SessionKey]` | Yes | Entry session |

Hide both date keys, the instrument key, the strategy key, and the session key on the fact once the relationships exist. Analysts should filter through the dimensions.

The exit-date relationship is active because a closed trade's P&L is realized at the exit. A month axis on `DimDate` then answers "what did I book this month?" Seven trades exit on the next calendar day. They move from the entry day's bucket to the exit day's bucket. That is the behavior the acceptance test for March uses.

Entry-date analysis uses `USERELATIONSHIP` when a measure must follow the entry calendar. The weekday and hour charts do not need that function, because they use entry columns that travel with the fact under the exit-date filter. A Sunday night trade that exits Monday is Sunday on the weekday chart and Monday on the date slicer. The drivers page says so.

## Calculated columns

Create these on `FactTrades` after import. They are not in the CSV, so the file stays the source data and the labels stay under model control.

Locale-fixed weekday, Monday = 1:

```dax
Entry Day of Week Number = WEEKDAY(FactTrades[EntryTimestamp], 2)
```

```dax
Entry Day Name =
VAR DayNumber = FactTrades[Entry Day of Week Number]
RETURN
    SWITCH(
        DayNumber,
        1, "Monday",
        2, "Tuesday",
        3, "Wednesday",
        4, "Thursday",
        5, "Friday",
        6, "Saturday",
        7, "Sunday"
    )
```

Sort `Entry Day Name` by `Entry Day of Week Number`.

Half-hour label for a future drill. The first drivers page uses `EntryHour`, which is already stored.

```dax
Entry Time Bucket Sort =
FactTrades[EntryHour] * 60
    + IF(FactTrades[EntryMinute] < 30, 0, 30)
```

```dax
Entry Time Bucket =
VAR BucketMinute = IF(FactTrades[EntryMinute] < 30, 0, 30)
RETURN
    FORMAT(FactTrades[EntryHour], "00") & ":" & FORMAT(BucketMinute, "00")
```

Sort `Entry Time Bucket` by `Entry Time Bucket Sort`. `FORMAT` here is applied to whole numbers, not to a date, so it does not depend on the desktop locale.

R buckets for the risk page. Boundaries are inclusive on the right of each losing bin and on the right of each winning bin up to 2R. An exact zero is its own bin. This sample has no exact-zero net, so that bin will be empty unless a filter creates one.

```dax
R Bucket Sort =
VAR ResultR = FactTrades[RMultiple]
RETURN
    SWITCH(
        TRUE(),
        ResultR <= -1.5, 1,
        ResultR <= -0.5, 2,
        ResultR < 0, 3,
        ResultR = 0, 4,
        ResultR <= 1, 5,
        ResultR <= 2, 6,
        7
    )
```

```dax
R Bucket =
SWITCH(
    FactTrades[R Bucket Sort],
    1, "1.5R or worse",
    2, "-1.5R to -0.5R",
    3, "-0.5R to 0",
    4, "Breakeven",
    5, "0 to 1R",
    6, "1R to 2R",
    "Above 2R"
)
```

Sort `R Bucket` by `R Bucket Sort`.

## Hierarchies and sort

| Table | Hierarchy | Sort |
| --- | --- | --- |
| DimDate | Year, Quarter, Month, Date | `MonthName` by `MonthNumber`. `DayName` by `DayOfWeekNumber`. `QuarterLabel` by `Quarter` |
| DimInstrument | Underlying, Product Size, Symbol | Symbol is the leaf |
| DimStrategy | Setup Family, Strategy Name | Strategy key order is a reasonable display order: Opening Drive, VWAP Reversion, Trend Continuation, Opening Range Breakout, Afternoon Continuation |
| DimSession | None. The table is already a short ordered list | `SessionName` by `SortOrder` |

Use `YearMonth` on charts rather than `MonthName`, so a later second year cannot collapse January into one column. With only 2025 loaded, `MonthName` is safe if it is sorted by `MonthNumber`. Prefer `YearMonth` anyway.

Do not build a hierarchy on `IsoWeek` unless `IsoYear` is the parent. December 29–31, 2025 are ISO week 1 of 2026.

## Display folders

On the fact, once the model exists:

- Keys and the classification column can sit in a `Technical` folder, hidden where a relationship already exposes them.
- Prices, quantity, direction, timestamps, and the reason columns stay visible for tooltips and for the risk-page axes.
- Measures get the folders in the measure catalog: Performance, Consistency, Risk, Discipline, Drivers, Audit.

Hide `ModelParameters[Disclaimer]` from the field list if it clutters the pane, and surface the same sentence as the report banner. Keep the column in the table so the file remains self-describing.

## Modeling choices worth keeping

**P&L is stored on the fact and checked, not only calculated in DAX.** The CSV is the trader's journal: the money was "booked" at the trade. DAX sums those columns. A second set of audit measures recomputes the same money from prices and `DimInstrument`. The two must agree. That is the bridge to the Python validator.

**Initial risk stays at the entry stop.** Realized loss can exceed it. The risk page uses that gap. Do not replace `InitialRisk` with the absolute value of a losing trade.

**Planned risk is on the trade and on the parameter row.** They match in this sample. The fact column is the historized rule, so a later year can change the budget without rewriting old trades. The parameter row is what measures read for the reference equity, which is not a property of a single trade.

**No bidirection.** Session, strategy, and instrument filters flow from the dimension to the fact. The strategy-by-session matrix still works because both dimensions filter the same fact.

**No prior-year measures as headlines.** `DATEADD` of one month is valid inside 2025. `SAMEPERIODLASTYEAR` will be blank and should not be placed on the overview.
