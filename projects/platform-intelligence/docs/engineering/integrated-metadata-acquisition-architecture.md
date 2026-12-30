# Integrated metadata acquisition architecture

## Component diagram

```text
Configuration
  profile + scanner flags + report definitions + model definitions
        |
        v
Discovery
  modified workspaces -> Scanner inventory
        |
        +--> report definition tasks
        +--> semantic model definition tasks
        |
        v
Shared API client and enterprise transport
        |
        +--> definition POST  (200/min source policy)
        +--> operation status and result (500/min LRO policy)
        |
        v
Original Bronze evidence + checksum + fingerprint + completeness
        |
        v
Sanitized inspection and consolidated summary
```

## Source discovery

Workspace discovery uses modified-workspace inventory. Scanner returns workspace, report, and semantic model observations. Definition tasks are planned from discovered inventory and configured scope.

## Scanner acquisition

Scanner remains the tenant-wide core. Detail flags stay independently configurable. Scanner success does not establish definition coverage.

## Report definition acquisition

`POST /v1/workspaces/{workspaceId}/reports/{reportId}/getDefinition`. Disabled by default. Requires read and write permission. Original PBIR or PBIR-Legacy bytes are preserved.

## Model definition acquisition

`POST /v1/workspaces/{workspaceId}/semanticModels/{semanticModelId}/getDefinition`. Disabled by default. Omitted format uses the documented TMDL default. Explicit TMDL or TMSL is preserved without conversion.

## Shared API infrastructure

Authentication, destination checks, retry, Retry-After, and rate limiting are shared. Tokens are not forwarded to untrusted operation hosts.

## Shared definition infrastructure

`definition_capabilities.py` and `definition_evidence.py` provide shared planning helpers, decoding, fingerprinting, path safety, and sanitized inspection. Resource-specific wrappers remain.

## Configuration

Report and model capabilities are independently enabled. Empty allowlists mean discovered inventory only. Preview enablement does not enable definition capabilities.

## Authentication

Unattended application identity. No delegated authentication. No permission elevation to maximize coverage.

## Acquisition modes

Initial, incremental, reconciliation, and targeted modes apply to both definition capabilities. Capability expansion baselines previously discovered resources without requiring an unrelated modification signal.

## Long-running operations

A `202` response stores the operation identifier, original resource context, and original effective configuration. Success requires result retrieval and original evidence preservation.

## Recovery

Pending operations resume the original operation where supported. Ambiguous definition submissions are not blindly repeated.

## Evidence preservation

Original response bytes, checksums, formats, part paths, encodings, unknown properties, and operation evidence are preserved. Inspection does not replace original evidence.

## Completeness

Source, resource, and definition completeness remain separate. See [integrated-metadata-completeness-contract.md](integrated-metadata-completeness-contract.md).

## Security

Original evidence retains fictional sentinels. Ordinary logs, summaries, exceptions, and sanitized artifacts do not. Expressions are never executed. Enterprise restricted storage remains a DE-05 requirement.
