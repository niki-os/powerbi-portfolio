# Executive Sales & Profitability Intelligence

Two-page executive sales and profitability report for Harborline Supply. The company and these business records were created for demonstration. The public case study is [docs/executive-sales-profitability.html](../../docs/executive-sales-profitability.html).

The report has an Executive Overview and a Performance Drivers page. Overview shows the January–November 2026 headlines, budget and prior-year comparisons, the executive insight, monthly actual and budget, and regional actual and budget. Drivers shows category and channel matrices, a calculation-group comparison, customer-segment revenue, and the gross-profit bridge. Year, Region, and Product Category slicers are on both pages.

## Reproduce

CPython 3.11 or newer. This sample was generated with CPython 3.12.10. Standard library only.

```bash
python data/generate_sales.py
python data/validate_expected_values.py
```

Both commands locate files from their own path. Seed `20251215`, budget seed `20251312`, generator version `1.0.0`. A second run reproduces the sample files byte for byte. Do not edit the CSVs by hand.

`data/validate_expected_values.py` does not import the generator. It writes `validation/expected_values.json` and `validation/data-validation-results.md`. Those files are the numeric contract. Live DAX results are in [docs/semantic-model-validation.md](docs/semantic-model-validation.md).

## Coverage

12,000 order lines and 4,008 orders, from 1 January 2024 through 30 November 2026. Budget is monthly net revenue and gross profit by category and region, from January 2024 through December 2026: 575 rows. The omitted cell is West × Technology Accessories × January 2024.

The default executive window is 1 January 2026 through 30 November 2026. December 2026 has budget and no sales. Measured results are in [validation/data-validation-results.md](validation/data-validation-results.md).

## Documents

| File | What it holds |
| --- | --- |
| [docs/business-requirements.md](docs/business-requirements.md) | Questions, metric meanings, as-of date, disclosure |
| [docs/data-dictionary.md](docs/data-dictionary.md) | Columns, grains, and edge cases |
| [docs/semantic-model-specification.md](docs/semantic-model-specification.md) | Tables, relationships, budget grain, and time behavior |
| [docs/dax-measure-catalog.md](docs/dax-measure-catalog.md) | Measure names, folders, and blank rules |
| [docs/modeling-decisions.md](docs/modeling-decisions.md) | Why the budget, time, and format rules are shaped this way |
| [docs/semantic-model-validation.md](docs/semantic-model-validation.md) | Live DAX results against the expected values |
| [validation/final-qa.md](validation/final-qa.md) | Final dataset, DAX, interaction, and publication checks |

## Open and refresh

Open `ExecutiveSalesProfitability.pbip` in Power BI Desktop. The model uses a `DataFolder` parameter. The committed value is a public placeholder:

`C:/path/to/powerbi-portfolio/projects/executive-sales-profitability/sample-data/`

Replace that text with the local `sample-data` folder and keep the trailing slash. Refresh. Do not commit the local path. The project does not use a gateway.
