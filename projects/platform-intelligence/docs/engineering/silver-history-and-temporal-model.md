# Silver history and temporal model

Status: proposed DE-06A design.

## Time kinds

Silver distinguishes:

- Source event time
- Source-reported modification time
- Source observation time
- Acquisition time
- Evidence availability time
- Transformation time
- Entity validity where supportable
- Observation validity
- Current-state selection

Current-state attributes must not leak into historical assessments.

## Historical patterns

| Pattern | Used for |
| --- | --- |
| Identity | Stable entity keys |
| Append observation | Inventory, access, structure, permissions |
| Immutable event | Activity, refresh, incidents |
| Periodic observation | Capacity telemetry, gateway intervals, coverage |
| Effective-dated reference | Ownership, exceptions, freshness, workload requirements |
| Versioned derived | Activity classification, relationship derivation |

One pattern is not applied to every table.

## Evidence cutoff reconstruction

A consumer must reconstruct what was known at a specified evidence cutoff by selecting observations whose `evidence_availability_at` is less than or equal to the cutoff.

POC 5 showed that the sample runtime uses one evaluation timestamp, so all 122 observations are visible at both cutoffs. The efficiency runtime distinguished an early cutoff of 32 observations from a later and current count of 107.

## Late-arriving evidence

Late evidence is appended with its own availability time. Original assessments remain reconstructable. Restated assessments may include later evidence when the analytical cutoff changes. DE-06A does not change historical expected analytical values.

## Deletion and absence

Absence from an incomplete acquisition does not establish deletion. Deletion requires an explicit deletion event or an authoritative complete snapshot that covers the resource. Inaccessible, unsupported, and temporarily unavailable resources remain completeness states.

## Observed versus effective time

An observed change is recorded at evidence availability time unless the source establishes an authoritative effective time. Silver does not infer that a change became effective at the exact observation timestamp.
