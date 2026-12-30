# DE-05 Bronze requirements handoff

Status: implemented. See [DE-05-bronze-architecture-implementation.md](DE-05-bronze-architecture-implementation.md).

This handoff remains the requirements record for the Bronze phase.

## Original evidence

Bronze must preserve immutable original response bytes, API envelopes, supplementary evidence, external telemetry evidence, multi-part report and semantic model definitions, original encoded payloads, unknown properties, and native formats and versions.

## Acquisition context

Preserve source identity, resource identity, request identity, effective configuration, observation time, acquisition time, evidence availability time, operation identifiers, operation status, recovery attempts, source contract version, and tenant-state version where applicable.

## Historical evidence

Preserve independent observations, changed and unchanged content, original response checksums, and content fingerprints. DE-05 must decide content-addressable storage, deduplication, late-arriving evidence, original and restated assessments, and replay reproducibility.

## Completeness

Preserve missing, partial, unauthorized, unsupported, failed, blocked, pending, and genuinely empty outcomes, plus resource-specific coverage.

## Security

Original evidence is restricted. Sanitized representations, access control, encryption, retention, auditability, expression sensitivity, connection metadata sensitivity, and security definition sensitivity are required. Fictional public evidence must remain separate from real tenant evidence.

## Portability

The current implementation is a local filesystem store. DE-05 must decide storage abstraction, object-storage compatibility, atomicity, cross-file consistency, and replay and recovery.

## Existing strengths

- Original payloads and checksums are written.
- Definition parts, formats, and unknown properties are preserved.
- Operation identifiers and recovery context are retained.
- Checkpoints distinguish incomplete work.

## Existing deficiencies

- Local Git exclusion is not enterprise evidence security.
- Some inspection artifacts are reconstructed from preserved bytes.
- Content-addressable storage is not implemented.
- Cross-file atomicity is local and not yet an enterprise contract.
- Restricted raw evidence storage, encryption, and retention are not implemented.

## Required architectural decisions

- Storage abstraction and object-storage mapping
- Content-addressable identity and deduplication
- Restricted evidence access model
- Retention and audit model
- How reconstructed inspection artifacts are classified

## Potential DE-05 blockers

No remaining acquisition correctness issue blocks DE-05. Restricted storage and final Bronze design remain DE-05 work, not unfinished acquisition.
