# DE-06C validation results

## Independent checks

`validation/validate_de06c.py` executed 16,151 independent checks and passed. Evidence: `de06c-evidence/independent-validation.json`.

All 29 implemented DE-06C tables were independently validated. Newly implemented attributes recorded in `de06c-evidence/attribute-validation-matrix.csv` were independently validated. The shared matrix `silver-v2-attribute-validation-matrix.csv` now contains 95 independently validated attributes.

Expected structural results were produced by independent Base64/JSON decoding and independent TMDL line scans. Production parsers were not used to generate expected results.

## Scenarios

All scenarios A through AE were executed and passed. Evidence: `de06c-evidence/scenario-results.json`.

Scenario G records the documented limitation that acquired TMDL fixtures do not include lineage tags. Rename continuity is not fabricated. Scenario H confirms that a measure rename without lineage evidence creates a new identity. Scenario J now checks current-state visual removal. Scenario K checks that an incomplete definition does not replace current renamed pages. Scenario X checks that a late-arriving older TMDL observation does not supersede the newer current measure set.

## Incremental and recovery

Incremental output reconciled with a clean full rebuild after execution fields were excluded from comparison. Repeated unchanged definitions increased page observations from 6 to 11. Recovery faults failed closed and reruns matched the clean rebuild. Evidence: `de06c-evidence/incremental-correctness.json`.

Efficient parsed-definition reuse is not claimed.

## Publication

Published CSV row counts matched validated Parquet output. Restricted tables were not published. Evidence: `de06c-evidence/publication-validation.json`.

## DE-06B.1 compatibility

`validation/validate_de06b1.py` executed 1,688 checks and passed against the DE-06C transformation.

## Historical analytical regression

The isolated historical regression passed. Official expected hashes remained:

- analytics: `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`
- scoring: `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`

Official December 15 platform score remained `71.64272297979521`. Evidence: `de06c-evidence/historical-regression.json`.

## Failures, interruptions, and reruns

- The first metadata transformation failed because unsupported-construct lists were concatenated incorrectly. The defect was corrected and the transformation was rerun.
- The first incremental comparison failed because transformation run identifiers differed. Comparison was corrected to exclude execution fields.
- A later incremental rerun started from a leftover fixture runtime and did not increase observation counts. The test was corrected to start from a clean runtime and then passed.
- Current-state views initially retained removed visuals and allowed a late-arriving older model definition to become current. Selection was corrected to use complete parent definitions, source observation chronology, and native format. Independent validation was rerun and passed.

## Remaining limitations

- Approved schemas omit page type, hierarchy levels, cultures, and identity-method columns.
- TMDL parsing is a documented subset. Official .NET deserialization was unavailable locally.
- Field references remain unbound pending DE-06D.
- Restricted tables are unpublished.
- Name-based fallback identity does not support rename continuity.
- The canonical metadata baseline does not record `source_observation_time`; current-state selection then uses evidence availability. Isolated structural fixtures do record source observation time.
- Current model views keep TMDL and TMSL structures separate when both native formats exist.
