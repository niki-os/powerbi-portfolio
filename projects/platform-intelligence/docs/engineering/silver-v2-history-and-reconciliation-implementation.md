# Silver v2 history and reconciliation

Each source observation produces independent Silver observation rows. Repeated Scanner results therefore increase observation counts without duplicating workspace or artifact identities.

Historical selection uses `evidence_availability_at <= cutoff`. A cutoff of `2026-12-14T00:00:00Z` produced zero workspace rows for the metadata baseline, whose observations are available at `2026-12-15T12:00:00Z`.

Current workspace inventory prefers Fabric admin workspace evidence and uses Scanner fallback for omitted capacity attributes. Fabric observations that omit `capacity_id` remain stored beside Scanner observations that include it.
