# Report definition completeness

## Discovery and eligibility

Candidates come from Scanner report inventory. Reports are deduplicated by workspace identifier and report identifier. Names are not used as identity.

A failed Scanner discovery is not treated as proof that no reports exist. Preview item inventory is not required.

Paginated reports are recorded as unsupported and are not submitted to Get Report Definition. Dedicated paginated definition documentation remains unresolved.

## Outcomes

The framework distinguishes complete, unauthorized, unsupported, failed, partial, disabled, out of configured scope, and not due. An inaccessible definition is not an empty report. Acquisition success is distinct from decoded inspection success.

## Coverage denominators

`inspect-report-definitions` reports discovered, eligible, out of scope, not due, attempted, complete, unauthorized, unsupported, failed, unchanged, and changed counts. Successful retrieval among attempted reports is not tenant-wide coverage.

## Checkpoints and recovery

Each report has an independent checkpoint. One unauthorized report does not block unrelated reports. Unsupported outcomes are committed so they are not retried endlessly. Enabling the capability after inventory-only runs baselines previously discovered reports. Scope expansion considers newly eligible reports. Historical evidence is not deleted when scope contracts.

If acquisition is interrupted after `202`, resume continues the original operation identifier and original configuration. Ambiguous POST submission is not retried.
