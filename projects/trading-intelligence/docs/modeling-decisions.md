# Modeling decisions

The semantic model follows `semantic-model-specification.md` and `dax-measure-catalog.md`. This note records the choices made while building it, including the ones a later developer has to change. The model was implemented with AI assistance in Cursor against the connected Power BI Desktop model. The synthetic CSVs and `validation/expected_values.json` were not regenerated or edited.

## Source

Import mode. Each table reads one CSV through the `DataFolder` Power Query parameter. The published value is a placeholder:

`C:/path/to/powerbi-portfolio/projects/trading-intelligence/sample-data/`

`File.Contents` needs a full folder path, so a relative path is not used. Replace the placeholder with the local `sample-data` folder before refresh. The value must end with a slash. The queries concatenate the folder and the file name. They do not contain a second path. A machine-specific copy of the working path can sit in `local/datafolder.local.txt`, which is gitignored.

CSV files are UTF-8, comma-separated, with an `en-US` culture. Calendar dates use `yyyy-MM-dd`. Timestamps use `yyyy-MM-dd HH:mm:ss`. Whole numbers are Int64. Money, prices, R, point value, tick size, and tick value are fixed decimal (`Currency.Type`) so the cent-rounded journal does not pick up binary-float drift. Booleans stay boolean. `DataClassification` is imported on every table and hidden in the Technical folder. The disclaimer column is hidden. The sentence stays in the table.

`generation_manifest.json` and `validation/underlying_reference_path.json` are not in the model.

## Star

`FactTrades` is one closed trade. Relationships are many-to-one and filter from the dimension to the fact.

| Relationship | Active |
| --- | --- |
| ExitDateKey to DimDate[DateKey] | Yes |
| EntryDateKey to DimDate[DateKey] | No |
| InstrumentKey | Yes |
| StrategyKey | Yes |
| SessionKey | Yes |

`ModelParameters` has no relationship. `DimDate` is the date table: the table category is Time, and `Date` is the key. Automatic date/time is off (`__PBI_TimeIntelligenceEnabled = 0`). Implicit measures are discouraged. Compatibility level stays 1606. Calculation groups were not added.

`Performance Metric` is a field parameter calculated table. It switches the Page 2 strategy, instrument, session, and entry day/time visuals among Net P&L, Win Rate, Expectancy, Profit Factor, and Total Trades. The label column is grouped by the hidden fields column, so a measure cannot read that label with `SELECTEDVALUE`. Titles, colors, and the narrative read the hidden fields column instead. `Driver Net P&L` and `Driver Win Rate` repeat the base measures with Page 2 formats (cents, and a win rate at two decimal places). Page 1 keeps `Total Net P&L` in whole dollars and `Win Rate` at one decimal place.

Calculated columns on the fact are the entry weekday, the half-hour bucket, the abbreviated Eastern Time entry hour, the R bucket, the risk-budget band, and the violation reason, with hidden sort columns where a chart needs a numeric order. `Entry Hour` is the heatmap column. `Entry Time Bucket` remains for half-hour detail. `Risk Budget Band` compares `InitialRisk` with `ModelParameters[AcceptableRiskLow]` and `AcceptableRiskHigh` ($200 and $750). Planned risk stays $500. The band is budget compliance, not realized loss. `Violation Reason` repeats `RuleBreakReason` and is blank when the reason is None. `DimSession[Session Label]` is a short display name. `SessionName` is unchanged. Hierarchies are Calendar on `DimDate`, Product on `DimInstrument`, and Setup on `DimStrategy`. There is no ISO-week hierarchy.

`Risk Band` is a disconnected calculated table with the three band names, including Below band. The fact column omits a band that has no trades. The chart uses the disconnected table so a zero band stays visible. It is not related to `FactTrades`. `Risk Band Trade Count` applies the band name.

The R-multiple chart uses the existing `R Bucket` and `R Bucket Sort`. The boundaries are 1.5R or worse, −1.5R to −0.5R, −0.5R to 0, Breakeven, 0 to 1R, 1R to 2R, and Above 2R. A second set of bins at −2R, −1R, 0, 1R, and 2R was not added.

## Measures

Catalog formulas were created under their catalog names. Prompt labels such as Total Trades and Non-Adherent Trades are documented as aliases in the measure catalog. They are not a second set of measures.

`Breakeven Count` returns 0 when the filter has trades and none are breakeven. The catalog `CALCULATE` returned blank, which is not a count of zero. An empty selection stays blank.

`Simple Return`, `Max Drawdown (%)`, `Running Equity Peak`, `Drawdown`, and `Drawdown (%)` were added because the business definition asks for the reference-equity curve and for both the ending gap and the maximum gap. `Max Drawdown` matches the catalog expression and the independent dollar value of 9,871.31.

Expectancy is a fixed-decimal quotient, 64.0609, rather than the full rational 64.06123134328358. The gap is under one cent. The formula was not rewritten to force more precision.

## Assumptions

- Exit date remains the active date role. Entry-date analysis uses `USERELATIONSHIP`.
- Weekday and hour charts use entry columns on the fact, so they do not follow the exit-date relationship.
- Drawdown percent on a filtered slice restarts cumulative net at the first remaining trade and still adds the full $100,000 reference equity. It is not the account's drawdown from equity at the start of that slice.
- No row-level security. The journal has no account identifier.
- There is no prior-year measure. `Net P&L Prior Month` is blank in January.

## Limitations

- `Running Equity Peak` and ending `Drawdown` do not have an independent expected value in the JSON file. Max drawdown dollars, the drawdown percent, and the streak endpoints do.
- `Running Net P&L` depends on `ALLSELECTED`. It accumulates along a date axis. A query that filters a single date, with no other dates selected, returns that date only.
- On 2026-12-07 the three report pages were visually approved, then reloaded from disk and captured. Those captures are in `docs/assets/trading-intelligence`. The filter rail on the right of each capture is Power BI chrome, not part of the page design.
- `DataFolder` is a placeholder in the public model because `File.Contents` needs a full folder. Set it to the local `sample-data` folder, with a trailing slash, before refresh.
- `Daily Equity Peak`, `Daily Drawdown`, and the risk-band counts are not in `validation/expected_values.json`. The deepest daily drawdown in the unfiltered sample is shallower than the closed-trade maximum, because the line uses one point per exit date.
- `Minimum Sample Size` is the constant 20. It flags thin categories in the tooltip text. It does not hide them, and it is not a significance test.
- The entry heatmap color is a banded hex measure. Net P&L and expectancy split at zero, profit factor splits at 1, and win rate and trade count use a blue sequence. It is not a continuous gradient.
