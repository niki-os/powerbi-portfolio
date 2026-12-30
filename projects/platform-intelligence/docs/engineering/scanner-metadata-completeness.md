# Scanner metadata completeness

A successful scan response is not the same as complete detailed metadata.

## Classifications

| Classification | Determination |
| --- | --- |
| `requested_and_returned` | The flag was requested and the documented property is present and not an empty collection |
| `requested_and_confirmed_empty` | The flag was requested and the documented property is present as `[]` |
| `requested_but_partially_returned` | Reserved for mixed artifact outcomes inside one capability assessment |
| `requested_but_unavailable` | A documented retrieval error or confirmed prerequisite failure explains absence |
| `requested_but_restricted` | Authorization prevented the metadata return |
| `requested_but_unsupported` | `schemaRetrievalError` contains documented unsupported-model language |
| `requested_but_missing_unknown` | The flag was requested and the property is absent without a documented explanation |
| `intentionally_disabled` | The flag was not requested |
| `not_applicable` | The capability does not apply to the artifact |
| `not_evaluated` | The scan result was not available |

A missing property is not an empty collection. An unavailable expression is not a blank expression. Missing artifact access is not proof that an artifact is unshared. Unavailable schema is not proof that a model has no tables.

## Coverage denominators

- Workspace coverage uses workspaces requested in the scan batches.
- Report coverage counts distinct report identifiers observed.
- Semantic model coverage counts distinct model identifiers. A model referenced by several reports is counted once.
- Schema and expression coverage use semantic models, not workspaces.
- Datasource coverage uses the scan result `datasourceInstances` collection when `datasourceDetails` is requested.

## Checkpoint behavior

The modified-workspace discovery checkpoint may advance after successful discovery. The scanner checkpoint advances only when every requested workspace is present in the scan results. A completed scan with unavailable model schema can still be a successfully acquired response. Missing scan results or missing workspaces do not advance the scanner checkpoint.

A capability fingerprint change requires reacquisition even when the workspace was not modified. Permanently unsupported metadata is recorded and does not create an endless retry loop.

Interrupted scans resume with the original scan identifier, workspace batch, and requested flags. Scan submission is not retried automatically when the submission outcome is ambiguous.
