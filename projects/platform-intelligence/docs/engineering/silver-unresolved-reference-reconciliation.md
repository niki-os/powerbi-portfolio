# Silver unresolved-reference reconciliation

DE-06D carry-forward counts were reconciled at their actual grains.

## Metadata baseline

| Grain | Count |
| --- | --- |
| Unresolved-reference records | 8 |
| Distinct unresolved native references | 2 (`[Year-over-Year Change]`, `missing-model-id`) |
| Unresolved relationship edges | 54 |
| Unresolved dependency kinds | 76 |
| Non-parsed dependency rows | 111 (`unsupported` 69, `partial` 35, `unresolved` 7) |
| Unresolved binding observations | 1 |

The previously reported 54 and 76 counts correspond to unresolved relationship edges and unresolved dependency kinds. They are not the same grain as the 8 unresolved-reference records.

Every unresolved-reference row retains `source_observation_id` and `target_reference`.

## Historical baseline

1,370 unresolved-reference records are missing report model identifiers. These are legitimate unresolved source references, not broken foreign keys. Historical replay has no definition acquisition, so model-relationship and expression grains are empty.

Queries: `docs/engineering/de06f-evidence/integration-reconciliation.json`.
