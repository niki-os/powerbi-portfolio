# Sample data

**Synthetic demonstration data.** This folder is not a brokerage export, not a personal trading journal, and not historical market data. Every table has `DataClassification = Synthetic`. Trade codes look like `SYN-2025-0001`. The full disclaimer is on `ModelParameters.csv` and in `generation_manifest.json`.

These CSVs are the tables to import when the Power BI model is built:

| File | Rows | Grain |
| --- | ---: | --- |
| `FactTrades.csv` | 536 | One closed trade |
| `DimDate.csv` | 365 | One calendar day in 2025 |
| `DimInstrument.csv` | 4 | ES, MES, NQ, MNQ |
| `DimStrategy.csv` | 5 | One teaching setup |
| `DimSession.csv` | 7 | One entry session |
| `ModelParameters.csv` | 1 | Reference equity and risk budget |

`generation_manifest.json` records the seed, contract specs, commission assumption, and roll rule. Load the six CSVs. Leave the manifest and the validation folder outside the model.

Encoding is UTF-8 without a byte-order mark. Decimals use a period. Booleans are `true` and `false`. Timestamps are `YYYY-MM-DD HH:MM:SS` in America/New_York, with no offset stored in the file.

Regenerate with `data/generate_synthetic_trades.py`. Do not hand-edit these files. Column definitions are in [../docs/data-dictionary.md](../docs/data-dictionary.md).
