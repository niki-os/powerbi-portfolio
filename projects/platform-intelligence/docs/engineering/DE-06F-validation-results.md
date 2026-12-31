# DE-06F validation results

## Independent checks

`validation/validate_de06f.py` executed 1,127 independent checks and passed. Expected facts were derived from Bronze payloads, contracts, and independently inspected identities. Production transformations were not used to generate expected outputs.

## Scenarios

Required integration scenarios are recorded in `de06f-evidence/scenario-results.json`. Capacity consumed-CU seconds are partially validated because the source did not supply that measurement.

## Incremental and recovery

Incremental outputs matched a clean full rebuild after documented execution-field normalization. Interrupted recovery succeeded and did not advance transformation state.

## Publication

All four fictional baselines published 89 table dispositions. Restricted tables remained unpublished.

## Regression

Historical analytical regression preserved:

- December 15 score `71.64272297979521`
- Analytics hash `8F5E0ABED6E04A20F319BE7F561B0E9ED5D3507983D56AFB117DE94A0A084F59`
- Scoring hash `33D7B5526239ABB75F2BC3F1DA48130ABEA7A6B48D8F5A933BDEA2D3ACD4BF22`

Export of 55 Gold CSV tables and 12 scoring CSV tables succeeded. Gold was not redirected to Silver v2.

The intermittent Scanner resume test remains a DE-09 gap.
