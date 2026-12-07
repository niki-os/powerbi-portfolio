# Data generation and validation

The journal is synthetic. Regenerate it from this directory's scripts rather than editing the CSVs by hand.

```bash
python3 data/generate_synthetic_trades.py
python3 data/validate_expected_values.py
```

Both commands work from the repository root or from `projects/trading-intelligence`. They locate files from their own path. They use the Python standard library only and need CPython 3.11 or newer. Seed `20251207` and generator version `1.0.0` are fixed in the script. A second run on the same interpreter should reproduce the sample files byte for byte.

`generate_synthetic_trades.py` writes `sample-data/` and `validation/underlying_reference_path.json`.

`validate_expected_values.py` does not import the generator. It recomputes every trade from prices, direction, quantity, and `DimInstrument`, checks the calendar and the contract-roll rule, and writes:

- `validation/expected_values.json`
- `validation/validation-results.md`

Those two files are the expected values for a later DAX audit. The reference-path JSON is an audit of the synthetic price anchors. It is not a table in the star schema.

Assumptions and column definitions are in [../docs/data-dictionary.md](../docs/data-dictionary.md).
