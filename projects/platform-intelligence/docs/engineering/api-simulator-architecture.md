# API simulator architecture

The primary demonstration transport is `StatefulSimulator`. It receives the same request object used by HTTP transport.

## Request handling

1. Resolve API family from the request or host.
2. Apply optional failure injection.
3. Validate the simulated bearer token and audience.
4. Match a registered endpoint handler.
5. Validate method, path, query, and body where the contract requires it.
6. Evaluate tenant settings, application permissions, and resource access.
7. Query tenant state.
8. Apply documented filtering and pagination.
9. Return status, headers, and original response bytes.

Unregistered routes return `NoImplementedRoute`. There is no generic success payload.

## Scanner

Scanner submission binds a scan identifier to the requested workspace batch. Status polling advances deterministically from `NotStarted`/`Running` to `Succeeded` or `Failed`. Results contain only the submitted workspaces.

## Activity

Activity responses use `activityEventEntities`, `continuationUri`, and `continuationToken`. New simulator responses omit undocumented `lastResultSet`. Requests must stay within one UTC day and the 28-day retention window relative to simulation time.

## Pagination

The simulator supports activity continuation URLs, Fabric continuation tokens, and Graph `@odata.nextLink`. Page size is configurable for tests and is not claimed as a Microsoft limit.

## Authorization distinctions

The simulator distinguishes missing tokens, wrong audience, expired tokens, missing Graph permissions, disabled tenant settings, resource-scoped access, Preview disablement, and unsupported unattended sources.

Get Gateways remains caller-scoped. Refresh history requires write-level workspace access in the fictional model. Graph v1.0 group members omit service principals.

## Legacy fixtures

Smoke fixtures and Kinfield replay remain available for unit tests and evidence-4 reproducibility. They are no longer the primary new demonstration transport.
