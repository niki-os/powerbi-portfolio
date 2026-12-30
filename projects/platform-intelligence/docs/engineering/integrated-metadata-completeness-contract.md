# Integrated metadata completeness contract

## Coverage dimensions

Completeness remains multi-dimensional:

- Source and inventory discovery
- Configured capability and scope
- Resource eligibility and due status
- Attempted acquisition
- Successful transport, operation completion, and result retrieval
- Original evidence preservation
- Definition format identification, part availability, and decoding
- Structural inspection
- Historical comparison
- Resource authorization

These dimensions are not collapsed into one success percentage.

## Resource outcomes

Existing outcomes remain: complete, complete empty, partial, failed, unauthorized, restricted, unsupported, unavailable, disabled, out of scope, not due, pending, blocked, not evaluated, and unknown. Equivalent names were not migrated.

## Denominators

Report separate counts for discovered, eligible, in-scope, due, attempted, successful, inaccessible, partial, unsupported, excluded, and unknown resources. Shared semantic models are counted once per observation, not once per referencing report.

Catalog attribute coverage, resource acquisition coverage, structural inspection coverage, evidence completeness, and future Silver standardization coverage remain distinct.

Successful acquisition among attempted resources is not tenant-wide coverage.

## Capability scope

Disabled capabilities issue no definition requests. Contraction retains historical evidence and does not treat prior success as current coverage.

## Partial acquisition

Unauthorized, unsupported, malformed, and inaccessible resources remain independent. A successful report definition does not conceal a failed model definition. Missing evidence is not empty evidence.

## Historical comparison

Changed and unchanged content remain distinguishable. Historical observations remain available after later runs.

## Interpretation limitations

Decoded inspection is not Silver standardization. Simulator coverage is not live tenant coverage.

## Consolidated inspection commands

```text
python -m platform_intelligence inspect-scanner-coverage
python -m platform_intelligence inspect-report-definitions
python -m platform_intelligence inspect-semantic-model-definitions
python -m platform_intelligence inspect-metadata-acquisition
```

`inspect-metadata-acquisition` prints run identifier, catalog version, mode, profile, capabilities, status counts, definition coverage, and sanitized source outcomes. It excludes raw expressions, connection information, definition payloads, and credentials.
