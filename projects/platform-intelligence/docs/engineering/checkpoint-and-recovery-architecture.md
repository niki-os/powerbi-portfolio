# Checkpoint and recovery architecture

## Semantics

Checkpoints distinguish attempted extraction from committed complete extraction. A checkpoint advances only after required evidence is durably written and the logical scope is complete.

Checkpoints are isolated by source and, where applicable, resource. One resource or optional-source failure does not rewrite unrelated checkpoints.

## Commit sequence

1. Persist original response payloads.
2. Write a logical commit record.
3. Advance the checkpoint.

If execution stops after evidence commitment and before checkpoint advancement, resume reconciles the commit record and advances the checkpoint. Scenario H verified that path.

The framework provides at-least-once acquisition and idempotent logical commitment. It does not claim exactly-once execution against external APIs.

## Recovery

- Interrupted pagination restarts or continues the logical scope and advances the checkpoint only after complete acquisition.
- Interrupted scanner submission resumes polling the persisted scan identifier and does not resubmit that batch.
- Continuation tokens that cannot be reused cause a safe restart of the logical scope.
- Ambiguous non-idempotent scanner submission is not blindly repeated after a transport failure.

## Idempotency

Repeating the same logical observation returns `duplicate`. A later observation time can commit a new snapshot even when the payload is unchanged. Payload checksum equality alone does not discard legitimate evidence.
