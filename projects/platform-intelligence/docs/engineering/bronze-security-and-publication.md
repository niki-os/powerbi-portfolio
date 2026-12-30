# Bronze security and publication

## Restricted original evidence

Original payloads, including fictional DAX, Power Query, SQL, and security expressions, remain in restricted runtime storage.

Ordinary CLI summaries print observation metadata and payload identifiers. They do not print payload bodies.

Restricted payload inspection requires `inspect-bronze-payload --restricted`.

## Sanitized inspection

Sanitized observations redact authorization headers and replace request destinations with sanitized URLs. Continuation references are redacted in ordinary inspection.

## Publication

Repository samples are created only by explicit export. The exporter:

- Accepts fictional origins: simulated API, historical replay, supplementary, and legacy import
- Rejects enterprise HTTP and unknown origins
- Rejects credential material
- Verifies original checksums
- Labels derived inspection and continuation-stripped publication copies

A runtime named `demo` is not sufficient authorization. The approved baseline identifier and evidence origin are required.

Fictional definition sentinels remain inside approved original fictional payloads. They are demonstration content, not credentials.

## Local limitations

Local filesystem permissions are the only access control. Encryption at rest, managed identity, tenant isolation, audit logging, retention, legal hold, and secure deletion are documented future requirements. They are not implemented.

## Publication limitations

The exporter trusts local provenance fields. A compromised local runtime could mislabel origin. That is a local demonstration limitation, not an enterprise publication control.
