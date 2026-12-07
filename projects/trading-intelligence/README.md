# Trading Performance Intelligence

**Status:** Foundation ready for review. The semantic model and report have not been built, and nothing has been published.

**Focus:** Star-schema modeling, trade-level P&L, and an analytical report on profitability, drivers, and risk discipline. This phase delivers the synthetic journal, the business specification, and the expected values a later DAX model must match.

## Business problem

A discretionary futures trader needs one place to answer three questions: whether the book is profitable and consistent, which instruments, setups, weekdays, and entry times carry the result, and whether risk and the written rules are being respected. The audience is that trader, plus a reviewer who wants to see the modeling and validation behind the report.

The Power BI report itself is the next phase. The page plan is in [business requirements](docs/business-requirements.md).

## Data source and privacy

All trades, prices, and results are synthetic. They were produced by [data/generate_synthetic_trades.py](data/generate_synthetic_trades.py) with seed `20251207`. Prices are a seeded random walk anchored at ES `6000` and NQ `21000`. They are not 2025 settlements and not a brokerage statement.

The sample is 536 closed trades from January 2 through December 30, 2025, in ES, MES, NQ, and MNQ. Contract multipliers and tick sizes follow public CME equity-index specifications. Commissions, the $100,000 reference equity, and the $500 risk budget are simulator assumptions.

There is no personal trading journal, account identifier, or private strategy in this project. Setup names are generic teaching labels.

This foundation was drafted with AI assistance in Cursor and is meant to be reviewed before a model is built. The generator, the independent validator, and the worked examples are the audit trail. Do not describe the project as a finished hand-built report.

## Model and calculations

The agreed star is `FactTrades` at one closed trade, with `DimDate`, `DimInstrument`, `DimStrategy`, and `DimSession`. `ModelParameters` is a one-row disconnected table for the reference equity and the risk budget. It is not part of the trade grain.

P&L, commission, initial risk, and R were recomputed from prices and contract specs by [data/validate_expected_values.py](data/validate_expected_values.py). That script does not import the generator. All 536 stored money columns matched the recomputation exactly. Unfiltered headline results:

| Measure | Value |
| --- | --- |
| Trades | 536 |
| Total net P&L | $34,336.62 |
| Win rate | 48.1% (258 wins, 278 losses, 0 breakeven) |
| Expectancy | $64.06 |
| Profit factor | 1.256 |
| Average R | 0.1189 |
| Median net P&L | -$114.04 |
| Max drawdown | $9,871.31 (8.8% of the reference-equity peak) |
| Rule adherence | 81.7% (438 adherent, 98 broken) |

Full definitions, slices, streaks, and the check log are in [validation/validation-results.md](validation/validation-results.md). The machine-readable copy is [validation/expected_values.json](validation/expected_values.json).

The model and the DAX have not been executed. Proposed measures are in [docs/dax-measure-catalog.md](docs/dax-measure-catalog.md). The relationship design is in [docs/semantic-model-specification.md](docs/semantic-model-specification.md).

## Report experience

Three pages are specified and not yet built: Performance Overview, Performance Drivers, and Risk & Discipline. No screenshots exist. A report should not be described as finished from this file-level validation alone.

## What this sample can support

These are properties of the seeded simulator, not trading advice and not market research.

- The year is profitable with a win rate under 50%. The median trade is a loss. Average win ($653.92) is larger than the absolute average loss ($483.36), which is why expectancy stays positive.
- Cumulative net P&L peaks on March 12, 2025 (`SYN-2025-0124`) and the deepest decline ends on April 2 (`SYN-2025-0165`). The decline is $9,871.31. The longest winning run is 13 trades and the longest losing run is 14.
- January, March, and August are the negative months. February is the strongest month in the sample.
- Opening Range Breakout is the weakest setup and still slightly positive here ($1,710.42, profit factor 1.097). The generator gave that setup a lower base win rate than the others. After Hours is the only session with a negative total (−$657.92).
- Adherent trades made $39,473.16. Broken trades lost $5,136.54. That split is not uniform: oversized trades made $9,099.50 at an average initial risk of $1,020.87, while revenge entries and dishonored stops lost $6,683.54 and $7,126.13.
- Weekday, hour, long-versus-short, and ES-versus-MES gaps were not given an edge in the generator. ES and MES share a price path and the same outcome model. Session results are also mixed with which setups are scheduled into that session. The drivers page has to show trade counts and that confounding before anyone ranks a weekday or a contract.

## Development workflow

1. Read the business requirements and the data dictionary.
2. Regenerate the CSVs with the generator, then run the validator. Both use only the Python standard library and resolve paths from their own file location.
3. Build the import model and the measures in a later change. Compare unfiltered DAX with `validation/expected_values.json` before trusting a visual.
4. Build the three pages in a PBIP project, validate PBIR, and review Desktop screenshots and slicer behavior. That work is not in this change.

```bash
python3 data/generate_synthetic_trades.py
python3 data/validate_expected_values.py
```

CPython 3.11 or newer is required for byte-identical output. This environment used CPython 3.12.3. The random stream is `random.Random` with seed `20251207`.

## Quality checks

- [x] No private, employer, or brokerage data
- [x] P&L recomputed independently from prices, direction, quantity, and contract specs
- [x] Hand-calculated worked examples passed
- [x] Calendar, roll rule, tick grid, foreign keys, and risk-band rules checked
- [ ] DAX executed in a model and compared with the expected values
- [ ] PBIR validation
- [ ] Desktop rendering, slicer behavior, and screenshots
- [x] Sample files are labeled Synthetic and contain no account identifiers or personal paths

## Files and reproduction

| Path | Role |
| --- | --- |
| [data/generate_synthetic_trades.py](data/generate_synthetic_trades.py) | Seeded generator |
| [data/validate_expected_values.py](data/validate_expected_values.py) | Independent expected values and data-quality checks |
| [data/README.md](data/README.md) | How to regenerate |
| [sample-data/](sample-data/) | Model-ready CSV tables and the generation manifest |
| [validation/validation-results.md](validation/validation-results.md) | Review copy of the statistics and checks |
| [validation/expected_values.json](validation/expected_values.json) | Machine-readable expected values |
| [validation/underlying_reference_path.json](validation/underlying_reference_path.json) | Synthetic daily anchors. Not a model table |
| [docs/business-requirements.md](docs/business-requirements.md) | Questions, pages, and acceptance tests |
| [docs/data-dictionary.md](docs/data-dictionary.md) | Columns, formulas, assumptions, limitations |
| [docs/semantic-model-specification.md](docs/semantic-model-specification.md) | Star schema and relationships to build later |
| [docs/dax-measure-catalog.md](docs/dax-measure-catalog.md) | Proposed measures and the unfiltered targets |

## Lessons and next steps

Build the import model and the audit measures first, and stop if unfiltered totals disagree with the validator by more than one cent on additive P&L. Then build the three pages. Keep the synthetic banner on every page. Leave prior-year time intelligence out until a second year exists. Do not publish the dataset or the report without an explicit decision to do so.
