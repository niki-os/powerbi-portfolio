# Trading Performance Intelligence

A three-page Power BI report and import star schema for a synthetic closed-trade futures journal. The question is whether a trading record is profitable, where that result comes from, and whether risk and rules stayed inside the plan.

These figures are synthetic demonstration results. They are not investment performance, not a live account, and not evidence that a setup causes a profit.

## Executive summary

The model holds 536 closed trades on ES, MES, NQ, and MNQ for calendar year 2025. P&L is recomputed from price, direction, quantity, and contract specifications, then checked against an independent expected-values file. The report answers profitability, drivers, and discipline on a shared set of slicers.

Niki Bird-Keith defined the business questions, the metric contract, the star-schema direction, and the acceptance targets, and visually approved each page. AI assistance in Cursor implemented the PBIP, TMDL, DAX, and report files. Those files were then queried and reviewed. They were not treated as correct because they had been generated.

## Business problem

A one-year journal can look successful on a single net-profit number while hiding a deep drawdown, a thin sample, or a rule that was ignored. The report has to keep the sample size, the risk budget, and the synthetic-data label next to the result.

## Business questions

| Page | Question |
| --- | --- |
| Performance Overview | Is the book profitable, and is that profit consistent? |
| Performance Drivers | Which instruments, strategies, sessions, and entry times carry the result? |
| Risk & Discipline | How large are drawdowns, is initial risk inside the plan, and what happens when rules are broken? |

## Solution overview

Import-mode star schema. Exit date is the active date role because P&L is realized on the exit. Entry date is an inactive relationship. `ModelParameters`, the metric field parameter, and the risk-band list are disconnected. The report is a PBIP with enhanced PBIR and a dark theme, 1600 × 900, with one synthetic-data banner on every page.

![Performance Overview, unfiltered synthetic journal](../../docs/assets/trading-intelligence/performance-overview.png)

![Performance Drivers on Net P&L](../../docs/assets/trading-intelligence/performance-drivers.png)

![Risk & Discipline, unfiltered synthetic journal](../../docs/assets/trading-intelligence/risk-discipline.png)

![Star schema: FactTrades in the center, with date, instrument, strategy, and session related, and three disconnected tables](../../docs/assets/trading-intelligence/semantic-model.png)

## Semantic model

| Object | Count |
| --- | ---: |
| Tables | 8 |
| Columns | 109 |
| Calculated columns | 11 |
| Calculated tables | 2 |
| Measures | 86 |
| Relationships | 5 (4 active, 1 inactive) |
| Hierarchies | 3 |
| Power Query parameters | 1 |

`FactTrades` is one closed trade. Dimensions are date, instrument, strategy, and session. Display folders are Performance, Consistency, Risk, Discipline, Drivers, Audit, Report, and Technical. Audit measures recompute gross P&L, commission, and initial risk from the source columns so the stored amounts can be checked.

## Data

The CSVs under `sample-data/` are synthetic. `DataClassification` is Synthetic. Trade codes look like `SYN-2025-0001`. The generator is `data/generate_synthetic_trades.py`, seed `20251207`. Do not hand-edit the CSVs. Do not replace them with a personal journal.

`DataFolder` in `definition/expressions.tmdl` is a required text parameter and must end with a slash. The committed value is the placeholder `C:/path/to/powerbi-portfolio/projects/trading-intelligence/sample-data/`. Power Query `File.Contents` does not use a portable relative path here, so another developer replaces that placeholder with the local `sample-data` folder before the first refresh. Table queries only concatenate the parameter with the file name.

## Power Query

Each table is a CSV import: UTF-8, comma-separated, `en-US`. Dates are `yyyy-MM-dd`. Timestamps are `yyyy-MM-dd HH:mm:ss`. Money and prices use fixed decimal. The queries do not contain a second hardcoded path.

## DAX and analysis

Measures follow the catalog names. Win rate excludes breakeven trades. Expectancy includes them. Average R gives each trade equal weight. Realized R weights trades by initial risk. Max drawdown walks closed trades in exit order, then `TradeId`. Streaks use that same order.

Page 2 uses a field parameter to switch Net P&L, win rate, expectancy, profit factor, and trade count without a second set of charts. Page 3 keeps the closed-trade drawdown on the KPI card and uses a separate daily equity curve. A filtered curve restarts. It is not a brokerage balance. Daily drawdown can be shallower than the closed-trade maximum because the line has one point per exit date.

The full expressions are in [docs/dax-measure-catalog.md](docs/dax-measure-catalog.md). Modeling choices are in [docs/modeling-decisions.md](docs/modeling-decisions.md).

## Interaction

Synced slicers on all three pages: exit date, instrument, strategy, and trading session. The group names in the PBIR are ExitDate, Instrument, Strategy, and Session. Dynamic titles and narratives respond to the filter and, on the drivers page, to the selected metric. Chart and matrix colors follow that metric or the sign of the result. Narratives say the figures are synthetic. An empty selection says no closed trades match.

## Synthetic findings

These are properties of the seeded sample, not trading advice.

- Net P&L is $34,336.62 on 536 trades. Win rate is 48.13%. Expectancy is $64.06. The median trade is a loss, so the average is carried by larger winners.
- Maximum closed-trade drawdown is $9,871.31, about 8.8% of the equity peak on a curve that starts at the synthetic $100,000 reference.
- Opening Drive is the largest strategy net in the sample ($11,742.42, 100 trades). After Hours is the only session with a negative total.
- Adherent trades net $39,473.16 (438). Non-adherent trades net −$5,136.54 (98). Oversized trades are positive in aggregate and also carry about $1,021 of average initial risk. A positive category total is not evidence that breaking the rule helped.
- Rule adherence is 81.72%. The longest winning streak is 13 and the longest losing streak is 14.

## Validation

`validation/expected_values.json` was computed from prices, direction, quantity, and contract specs. Stored P&L was not an input. Unfiltered DAX was compared with that file. March 2025 and Opening Drive were checked with DAX filters. R bins and risk bands each reconcile to 536 trades. The four violation categories reconcile to the non-adherent net, and each broken trade has one reason.

The check log is [validation/final-qa.md](validation/final-qa.md). Page notes are in the other files under `validation/`.

## Challenges

- Card visuals follow the measure format string. Display measures carry cents, two-decimal adherence, and `0.00R` so the Page 1 formats stay unchanged.
- `Running Equity Peak` is a scalar for the current filter, so the equity chart uses a daily peak measure instead of plotting that scalar as a line.
- The zero “below band” category does not exist on the fact table. A disconnected `Risk Band` table keeps it visible.
- A field-parameter label cannot be read with `SELECTEDVALUE` because the label is grouped by the hidden fields column. Titles read the hidden column.
- Desktop can save an older in-memory page over the PBIP, and it can drop `$schema` from the project files. Reload from disk when the window has no unsaved changes, and restore `$schema` if validation reports `PBIR_JSON_FILE_NO_SCHEMA`.

## Reproduce

1. Install Power BI Desktop. Python is only required if the CSVs are regenerated. The checked-in files are the sample.
2. Clone the repository and open `TradingPerformanceIntelligence.pbip`.
3. In Power Query, replace the `DataFolder` placeholder with the full path to the local `sample-data` folder, including the trailing slash. The published parameter is not a working path.
4. Refresh the model.
5. Compare unfiltered results with `validation/expected_values.json` before trusting a visual.

```bash
python3 data/generate_synthetic_trades.py
python3 data/validate_expected_values.py
```

CPython 3.11 or newer. This sample was generated with CPython 3.12.3. Do not regenerate unless the seed and the expected values are meant to change together.

## Limitations

- One synthetic year. No prior-year comparison.
- No open positions, partial fills, deposits, or withdrawals.
- Drawdown on a filtered slice restarts. It is not the account path through that slice.
- The 20-trade note is a display cutoff, not a significance test.
- Heatmap color is banded, not a continuous scale.
- Dropdown slicers on pages 2 and 3 are shorter than the PBIR validator prefers. One caption is at the text-height floor. Report schema 3.4.0 and visual container schema 2.15.0 could not be downloaded during validation.
- The report is not published to the Power BI service and is not embedded in the portfolio site.

## Technology

Power BI Desktop, PBIP, enhanced PBIR, TMDL, Power Query, DAX, a field parameter, and the Power BI report-authoring CLI. The portfolio page is static HTML.

## Roles

| Area | Owner |
| --- | --- |
| Requirements, metric definitions, architecture direction, visual approval | Niki Bird-Keith |
| PBIP, TMDL, DAX, and report implementation | AI assistance in Cursor, reviewed against the expected values and the approved pages |
| Independent expected values | `data/validate_expected_values.py`, not the model |

## Resume description

Built a three-page Power BI performance report on an import star schema, with tested DAX for profitability, drawdown, rule adherence, and a field-parameter driver view. Validated 536 synthetic trades against an independent expected-values file before treating the report as finished.

- Modeled a closed-trade star schema in TMDL, with an active exit-date relationship, an inactive entry-date relationship, and disconnected parameter tables.
- Wrote and checked DAX for net P&L, expectancy, profit factor, trade-level drawdown, streaks, and rule-break totals against an independent calculation.
- Designed an interactive report with synced slicers, dynamic narratives, and a metric field parameter, and kept synthetic results labeled as demonstration data.
