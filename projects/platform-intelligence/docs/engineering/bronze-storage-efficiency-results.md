# Bronze storage efficiency results

Measurements are local filesystem results from fictional Kinfield evidence. They are not enterprise savings claims.

## Methodology

Two measurements were taken.

1. Repository sample acquisition runtime `runtime/de05-samples`, including the later TMSL reconciliation pass.
2. Dedicated efficiency scenario `runtime/de05-efficiency`: initial acquisition, unchanged reconciliation, changed Sales Performance definition, repeated supplementary snapshot, and a TMSL envelope pass.

Payload-only deduplication is calculated from logical payload bytes versus unique stored payload bytes. Observation and manifest bytes are reported separately. Dual-write keeps the legacy per-run Bronze layout, so total runtime bytes are not treated as a replacement saving.

## Sample acquisition runtime

| Measure | Value |
| --- | --- |
| Logical observations | 122 |
| Unique payloads | 96 |
| Duplicate payload references | 26 |
| Logical payload bytes | 745,982 |
| Unique payload bytes | 681,522 |
| Observation bytes | 374,454 |
| Manifest bytes | 88,694 |
| Versioned physical storage bytes | 1,179,397 |
| Payload deduplication | 8.64% |

This single demonstration run has limited repetition, so payload deduplication is modest. The later TMSL pass adds distinct envelopes.

## Dedicated efficiency scenario

| Measure | Value |
| --- | --- |
| Logical observations | 107 |
| Unique payloads | 49 |
| Duplicate payload references | 58 |
| Logical payload bytes | 717,325 |
| Unique payload bytes | 388,433 |
| Observation bytes | 353,253 |
| Manifest bytes | 64,019 |
| Versioned physical storage bytes | 805,705 |
| Legacy Bronze bytes | 598,532 |
| Payload deduplication | 45.85% |
| Integrity verification duration | 1.5466 seconds |
| Replay selection duration | 0.1838 seconds |

Payload-only deduplication is 45.85% in this repeated-acquisition scenario. Versioned physical storage is larger than unique payload bytes because observations and manifests are retained. Dual-write also keeps the legacy layout, so overall runtime storage is larger than the legacy layout alone. No overall storage reduction is claimed.

## Limitations

- Local NTFS file sizes only.
- Dual-write is a compatibility choice, not a storage-reduction claim.
- Formal enterprise-scale testing remains DE-10.
- These results must not be extrapolated to a production tenant.
