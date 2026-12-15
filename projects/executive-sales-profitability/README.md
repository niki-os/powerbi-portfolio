# Executive Sales & Profitability Intelligence

Dataset for a two-page executive sales and profitability report. Harborline Supply and these business records were created for demonstration.

The semantic model and report are not built yet. Trading Performance Intelligence remains the featured portfolio project. The Financial Intelligence roadmap entry stays in place until this project is ready to replace it.

## Reproduce

CPython 3.11 or newer. This sample was generated with CPython 3.12.10. Standard library only.

```bash
python data/generate_sales.py
python data/validate_expected_values.py
```

Both commands locate files from their own path. Seed `20251215`, budget seed `20251312`, generator version `1.0.0`. A second run reproduces the sample files byte for byte. Do not edit the CSVs by hand.

`data/validate_expected_values.py` does not import the generator. It writes `validation/expected_values.json` and `validation/data-validation-results.md`. Those files are the contract for a later DAX audit. They do not show that a Power BI measure or visual has been tested.

## Coverage

12,000 order lines and 4,008 orders, from 1 January 2024 through 30 November 2026. Budget is monthly net revenue and gross profit by category and region, from January 2024 through December 2026: 575 rows. The omitted cell is West × Technology Accessories × January 2024.

The default executive window is 1 January 2026 through 30 November 2026. December 2026 has budget and no sales. Measured results are in [validation/data-validation-results.md](validation/data-validation-results.md).

## Documents

| File | What it holds |
| --- | --- |
| [docs/business-requirements.md](docs/business-requirements.md) | Questions, metric meanings, as-of date, disclosure |
| [docs/data-dictionary.md](docs/data-dictionary.md) | Columns, grains, and edge cases |
| [docs/semantic-model-specification.md](docs/semantic-model-specification.md) | Model contract for the next build |
| [docs/modeling-decisions.md](docs/modeling-decisions.md) | Why the budget, time, and format rules are shaped this way |
