# Gold shared foundation implementation

Gold v2 constructs eight historical assessment identities, including original and restated August. Measurement period and evidence cutoff remain distinct. A later cutoff does not expand the business measurement period.

As-of dimensions select the latest eligible observation on or before the assessment date and cutoff. Later partial observations with null attributes are backfilled from earlier eligible observations. Current December state is not used to reconstruct earlier months.

Historical selection distinguishes event time, observation time, effective dates, evidence availability, and transformation time. Replay persistence at `2026-12-16` remains historically eligible when the source observation time is missing or not after the cutoff.

Evidence sufficiency distinguishes available, incomplete, insufficient, unavailable, not applicable, observed zero, and undefined results. Missing evidence is not converted to zero.

Every material analytical row carries assessment identity, rule version, analytical contract version, Gold run identity, and evidence status. Provenance uses relational references rather than copied Bronze payloads.

Incremental processing fingerprints Silver v2 inputs. Unchanged incremental runs reuse the current Gold output. Changed inputs rebuild the eight assessment partitions. DE-07B does not claim row-level incremental processing.

Reusable interfaces:

- `transform-gold-v2`
- `inspect-gold-v2`
- `query-gold-v2`
- `publish-gold-samples`
