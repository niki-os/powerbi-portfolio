# Bronze integrity and recovery

## Checksums

SHA-256 is calculated over the exact stored bytes. Payload identity is that digest.

If a payload already exists, the store verifies the existing bytes before accepting a duplicate write. A corrupt existing payload is not overwritten.

## Commit ordering

1. Persist original bytes to the legacy Bronze file.
2. Persist the content-addressed payload and verify it.
3. Persist the observation.
4. Persist manifests.
5. Advance the checkpoint only after required payload evidence exists.

A checkpoint cannot indicate completion before the versioned payload store contains the referenced bytes.

## Failure windows

| Failure | Recovery |
| --- | --- |
| Interrupted payload write | Temporary files are removed. Committed payloads stay. |
| Payload without observation | Integrity verification reports an unreferenced payload. It is not deleted. |
| Observation with missing payload | Integrity verification reports the missing payload. |
| Manifest or checkpoint failure | Checkpoint does not advance. |
| Concurrent identical writes | Existing bytes are verified. Duplicate observations remain independent. |

## Idempotency

Repeating the same observation write is safe when the stored observation is identical. A different observation body for the same identifier is rejected.

Repeated recovery does not create extra observations.

## Limitations

The local store does not provide a distributed transaction. Unreferenced payloads are retained until an explicitly authorized retention process exists.

`verify-bronze-integrity` reports missing, corrupt, and unreferenced payloads.
