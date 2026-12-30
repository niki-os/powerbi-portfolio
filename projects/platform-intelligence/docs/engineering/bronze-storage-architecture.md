# Bronze storage architecture

## Purpose

Bronze preserves original acquired evidence. It does not transform business entities.

The current implementation keeps the legacy per-run Bronze layout for analytical compatibility and adds a versioned evidence store beside it.

## Storage abstraction

`EvidenceStore` defines payload, observation, and manifest operations. `LocalEvidenceStore` is the implemented backend.

The interface covers immutable payload creation, existence checks, retrieval, integrity verification, observation persistence, manifest persistence, enumeration, and recovery of incomplete writes.

No cloud adapter is implemented.

## Local backend

Runtime root: `runtime/bronze-v2/`

```text
bronze-v2/
  restricted/{boundary}/payloads/sha256/{aa}/{bb}/{digest}
  observations/{observation_id}.json
  manifests/{kind}/{id}.json
  inspection/{short_hash}/
  state/
```

Legacy analytical files remain under `runtime/bronze/`.

Checkpoints remain mutable operational state under the existing checkpoint store. They are not immutable evidence.

## Content-addressable payloads

Payload identity is the SHA-256 digest of the exact stored bytes.

The architecture distinguishes:

- Original response checksum
- Stored payload identity
- Definition content fingerprint
- Acquisition observation identity
- Resource identity

Identical bytes are stored once within one security boundary. Each acquisition observation remains independent.

Deduplication does not cross tenant or security boundaries. The demonstration boundary is `fictional-kinfield`.

## Security boundaries

Restricted original payloads live under `restricted/`. Ordinary inspection uses sanitized observations. Repository samples are produced only by the controlled exporter.

Git exclusion is not the security boundary.

## Atomicity

Local writes use a temporary file and replace. Temporary names are short so Windows path limits do not prevent payload persistence.

If a content-addressed payload already exists, the store verifies the existing bytes before treating the write as a successful duplicate.

This is a local filesystem contract. It is not an enterprise object-store transaction.

## Enterprise equivalents

| Local behavior | Azure Data Lake / Blob / OneLake equivalent | Implemented |
| --- | --- | --- |
| Replace after temp write | Conditional create or versioned put | Local only |
| Content-addressed path | Object key from digest | Local only |
| Directory listing | Eventually consistent listing on some services | Local only |
| Filesystem ACL | RBAC, managed identity, encryption | Not implemented |
| No automatic deletion | Retention, legal hold, lifecycle | Not implemented |

The local store does not provide distributed concurrency control, object versioning, or customer-managed encryption.
