# Data generation and validation

Regenerate the sample from these scripts. Do not edit the CSVs by hand.

```bash
python data/generate_sales.py
python data/validate_expected_values.py
```

The commands work from the repository root or from `projects/executive-sales-profitability`. They use the Python standard library and need CPython 3.11 or newer. This sample was generated with CPython 3.12.10.

`generate_sales.py` writes `sample-data/`. Seed `20251215` drives sales. Seed `20251312` drives the one-percent budget noise. Generator version `1.0.0`. A second run on the same interpreter reproduces the files byte for byte. The manifest has no timestamp.

`validate_expected_values.py` does not import the generator. It reads the CSVs with `Decimal`, checks identities, coverage, and the executive patterns, and writes:

- `validation/expected_values.json`
- `validation/data-validation-results.md`

Money must match to the cent. Counts must match exactly. Ratios must match within 0.0001. Percentage-point measure values must match within 0.01. Blank values stay null. They are not stored as zero.

Column definitions are in [../docs/data-dictionary.md](../docs/data-dictionary.md).
