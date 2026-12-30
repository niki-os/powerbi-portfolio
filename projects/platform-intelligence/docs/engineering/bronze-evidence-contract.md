# Bronze evidence contract

Contract versions:

- Evidence: `bronze-evidence-1`
- Observation: `bronze-observation-1`
- Manifest: `bronze-manifest-1`

## Identities

| Identity | Meaning |
| --- | --- |
| Payload identity | SHA-256 of exact stored bytes |
| Observation identity | Hash of run, source, sequence, resource, checksum, period, configuration fingerprint, requested format, acquisition time, and acquisition execution identifier |
| Resource identity | Source resource identifier when the acquisition has one |
| Definition fingerprint | Existing definition content fingerprint. It does not replace the response checksum |

Unknown fields remain null. Source observation time is recorded only when a source or historical fixture supplies it.

## Request and response context

Observations record method, sanitized URL, parameters, redacted headers, API family, and authentication audience when the acquisition captured them.

Access tokens and client secrets are not persisted.

Legacy evidence imported from the earlier Bronze layout keeps a reconstruction limitation when original request context was not stored.

## Timing

Observations distinguish acquisition completion, source observation, evidence availability, and persistence time.

Replay execution time is recorded on the selection, not written back onto the original observation.

## Provenance

Allowed origins include simulated API, enterprise HTTP, historical replay, supplementary, external telemetry, framework-generated metadata, derived inspection, and legacy import.

Simulated responses are not labeled as live Microsoft responses. Supplementary evidence is not labeled as an HTTP API response.

## Completeness

An observation can exist without a successful payload. Failed, unauthorized, unsupported, pending, and complete-empty outcomes remain distinct.

Empty payloads are not invented to represent a failed acquisition. An error response body may be preserved when the source returned one.

## Relationships

Run manifests, task manifests, page sequence, operation identifiers, and payload references connect observations to stored bytes.

A successful long-running submission is not treated as successful result acquisition.
