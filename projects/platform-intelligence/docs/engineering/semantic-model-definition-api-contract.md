# Semantic model definition API contract

Research date: 30 December 2026. No live Microsoft tenant was contacted.

## Endpoint

`POST https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/semanticModels/{semanticModelId}/getDefinition`

Optional query parameter `format` is a case-sensitive string. The Get Semantic Model Definition page lists `TMDL` and `TMSL`. If `format` is omitted, the documented default is `TMDL`.

This default differs from Get Report Definition, where an omitted format returns the stored report format. The framework records requested format and returned format separately. It does not claim that the returned format is the stored model representation unless a later live validation establishes that.

Sources:

- https://learn.microsoft.com/en-us/rest/api/fabric/semanticmodel/items/get-semantic-model-definition
- https://learn.microsoft.com/en-us/rest/api/fabric/articles/item-management/definitions/semantic-model-definition
- https://learn.microsoft.com/en-us/rest/api/fabric/core/long-running-operations/get-operation-state
- https://learn.microsoft.com/en-us/rest/api/fabric/core/long-running-operations/get-operation-result

## Authentication and permissions

- Token audience: `https://api.fabric.microsoft.com`
- Service principal and managed identity: supported
- Caller must have read and write permission on the semantic model
- Delegated scopes documented on the API page: `SemanticModel.ReadWrite.All` or `Item.ReadWrite.All`
- The framework remains acquisition-only even when write permission is required
- Sensitivity labels are not part of the definition. An encrypted sensitivity label may block retrieval if the caller cannot remove the label

The framework uses unattended application identity only. It does not elevate permissions.

## Responses

- `200` with `{definition:{format, parts:[{path, payload, payloadType}]}}`
- `202` with empty body and `Location`, `x-ms-operation-id`, and `Retry-After`
- `429` with `Retry-After`
- Documented error: `OperationNotSupportedForItem`

Documented payload type: `InlineBase64`. Additional payload types may be added later.

Long-running operation status values documented: `Undefined`, `NotStarted`, `Running`, `Succeeded`, `Failed`. `Canceled` is not documented.

A succeeded operation is not successful acquisition until the result is retrieved and preserved.

Documented throttling: 200 calls per minute for the definition API and 500 calls per minute for operation status and result retrieval. Definition submission uses the 200 per minute policy. Operation status and result retrieval use the 500 per minute long-running operation policy.

## Formats

TMDL uses a folder of `.tmdl` files. Documented parts include `definition/database.tmdl`, `definition/model.tmdl`, `definition/tables/*.tmdl`, `definition/relationships.tmdl`, `definition/expressions.tmdl`, roles, and cultures. `definition.pbism` is required. `model.bim` is required for TMSL.

TMSL is a JSON database document, typically `model.bim`.

The framework preserves the returned format and does not convert TMDL to TMSL or TMSL to TMDL.

## Metadata not provided by the definition

The definition does not establish sensitivity labels, actual model data, credentials, refresh execution history, VertiPaq or memory statistics, column cardinality measurements, query performance, field consumption, or effective security evaluation.

Role members in a definition, when present, are definition membership. They are not effective access.

## Simulator conventions

These are not Microsoft behavior:

- When `format` is omitted, the simulator returns an independently authored TMDL representation, matching the documented default
- Explicit `TMDL` or `TMSL` selects the independently authored representation for that format. The simulator does not convert formats
- An unsupported format string returns `OperationNotSupportedForItem`
- The first operation poll returns `Running`, then `Succeeded`
- `Retry-After` is `0`
- Unauthorized responses use `403` and `InsufficientPermissions`
- RealTime models are skipped from Scanner `contentProviderType` after a Scanner schema retrieval error
- Malformed parts, unsafe paths, result failures, untrusted `Location` hosts, and missed incremental signals are test extensions
