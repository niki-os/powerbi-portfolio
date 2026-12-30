# Report definition evidence and change detection

## Original evidence

Bronze stores the original response bytes. Definition format, part paths, payload types, encoded payloads, unknown properties, and original part order are retained. PBIR is not converted to PBIR-Legacy, and PBIR-Legacy is not converted to PBIR.

## Decoded inspection

Decoded inspection is a separate, labeled representation used for contract checks, hashing, and demonstration. It is not the original encoded evidence and is not a Silver parser.

Only `InlineBase64` parts are decoded. Invalid Base64, unsupported payload types, oversized payloads, malformed JSON, and unsafe paths are recorded as interpretation limitations. Original evidence is still preserved.

## Checksums and fingerprints

- Original response checksum: SHA-256 of the preserved response bytes.
- Definition content fingerprint: SHA-256 of canonical JSON containing returned format, part path, payload type, and decoded part bytes when decoding succeeds.

The fingerprint excludes envelope property order, Base64 representation differences, operation identifiers, timestamps, and response headers. An undecodable part is included as an undecoded limitation rather than omitted.

A matching fingerprint is not proof of semantic equivalence.

## Acquisition modes

- Initial or full: retrieve every eligible discovered report.
- Incremental: retrieve reports without a successful prior observation, reports whose capability fingerprint changed, and reports in workspaces returned by modified-workspace discovery.
- Reconciliation: revisit eligible reports regardless of incremental signals.
- Targeted: retrieve explicitly selected report identifiers and do not advance unrelated report checkpoints.

Workspace modification is not treated as proof that every report definition changed. An unchanged workspace is not treated as proof that definitions are unchanged. The incremental strategy is conservative and can reacquire multiple reports in a modified workspace.

## Historical observations

Each successful acquisition records `no_prior`, `unchanged`, or `changed`. Unchanged content still produces an independent observation. Content-addressable Bronze storage remains DE-05 work.
