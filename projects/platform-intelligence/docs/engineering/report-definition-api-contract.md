# Report definition API contract

Research date: 30 December 2026. No live Microsoft tenant endpoint was contacted.

## Documented endpoints

| Operation | Method | Path | Role |
| --- | --- | --- | --- |
| Get Report Definition | POST | `/v1/workspaces/{workspaceId}/reports/{reportId}/getDefinition` | Logical acquisition source `fabric.report_definition` |
| Get Operation State | GET | `/v1/operations/{operationId}` | Supporting long-running operation status |
| Get Operation Result | GET | `/v1/operations/{operationId}/result` | Supporting result retrieval |

Sources:

- https://learn.microsoft.com/en-us/rest/api/fabric/report/items/get-report-definition
- https://learn.microsoft.com/en-us/rest/api/fabric/articles/item-management/definitions/report-definition
- https://learn.microsoft.com/en-us/rest/api/fabric/core/long-running-operations/get-operation-state
- https://learn.microsoft.com/en-us/rest/api/fabric/core/long-running-operations/get-operation-result
- https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report

## Request contract

- Required path parameters: `workspaceId`, `reportId`.
- Optional query parameter: `format`. The Get Report Definition page types this as a string and does not enumerate values.
- The report definition article states that supported formats are `PBIR` and `PBIR-Legacy`, that a report uses one stored format, and that the stored format is returned. The same article also says PBIR is the default. The Get Report Definition page does not state an omitted-format default. This documentation does not fully reconcile those statements. The simulator returns the stored report format when format is omitted and does not convert formats.
- The framework omits `format` unless `requested_format` is explicitly configured. It does not convert formats.
- No request body is documented.

## Authentication and permissions

- Token audience: `https://api.fabric.microsoft.com`.
- Service principal and managed identities: documented as supported.
- Delegated scopes listed on the API page: `Report.ReadWrite.All` or `Item.ReadWrite.All`.
- The caller must have read and write permissions for the report.
- The framework remains acquisition-only. It does not create, update, rebind, or delete reports, and it does not change permissions.
- Sensitivity labels are not part of the definition. Encrypted sensitivity labels can block retrieval.

## Responses

- `200`: `{ "definition": { "format": "...", "parts": [ { "path", "payload", "payloadType" } ] } }`.
- Documented payload type: `InlineBase64`. Additional types may be added later.
- `202`: empty body with `Location`, `x-ms-operation-id`, and `Retry-After`.
- `429`: `Retry-After`.
- Documented common error: `OperationNotSupportedForItem`.
- Throttling: 200 calls/min for Get Report Definition; 500 calls/min for long-running operation APIs.

## Long-running operations

Documented status values: `Undefined`, `NotStarted`, `Running`, `Succeeded`, `Failed`. `Canceled` is not documented and is not invented here.

A successful operation status is not treated as successful definition acquisition until the result is retrieved and preserved.

## Simulator conventions

These are not established Microsoft behaviors:

- The first status poll returns `Running`; a later poll returns `Succeeded`.
- Simulator `Retry-After` is `0` to keep tests deterministic.
- An omitted `format` returns the stored fictional format.
- An explicit format that differs from the stored format returns `OperationNotSupportedForItem` rather than converting.
- Unauthorized fictional reports return HTTP 403 with simulator code `InsufficientPermissions`.
- Malformed parts, unsafe paths, result-retrieval 500s, and untrusted `Location` hosts are test extensions.
- Fictional PBIR envelopes may include `simulatorNote`. That property is a simulator convention and is preserved as an unknown definition property.
