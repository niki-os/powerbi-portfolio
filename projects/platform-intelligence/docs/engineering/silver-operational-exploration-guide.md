# Silver operational exploration guide

Executable queries are in `sample-data/silver/examples/operational-exploration.sql`. Actual results are in `de06e-evidence/sql-results.json`. Walkthroughs using persisted evidence are in `de06e-evidence/walkthrough.json`.

## Walkthroughs

### A — Activity to consumption

Operational event `evt-view-a` is a native `ViewReport` event. Silver preserves that operation, classifies it as consumption under `kinfield-activity-ops-1`, attributes it directly to report `b1111111-1111-4111-8111-111111111111`, and attributes it indirectly to model `c1111111-1111-4111-8111-111111111111` through binding observation `obs-31cb325f42510a5b921c8ac76001fa99`.

### B — Non-consumption activity

`evt-create-a` is creation and authoring. `evt-refresh-a` is maintenance. `evt-share-a` is administration. None of these events receive indirect consumption attribution.

### C — Historical activity recovery

On the operational validation baseline, August 15 coverage is `recovered` and becomes available at `2026-12-18T10:00:00Z`. A cutoff of `2026-12-16T10:00:00Z` does not include `evt-aug15`. The historical analytical baseline independently recovered `2026-08-15` at `2026-09-10T00:00:00Z`.

### D — Refresh operation

`ref-complete` is a completed refresh of model `c1111111-1111-4111-8111-111111111111` from `2026-12-11T01:00:00Z` to `2026-12-11T01:04:00Z`, duration 240 seconds.

### E — Incomplete refresh history

Unauthorized, truncated, and complete-empty model histories remain explicit completeness states.

### F — Gateway dependency and availability

Model `c1111111-1111-4111-8111-111111111111` references gateway `d1111111-1111-4111-8111-111111111111`. Inventory origin is supplementary. Intervals include available, unavailable, planned maintenance, and unknown states.

### G — Capacity utilization and throttling

Hour `2026-12-10T00:00:00Z` has observed zero delay. Hour `2026-12-10T01:00:00Z` has delayed and rejected operations. Hour `2026-12-10T02:00:00Z` is missing telemetry with null counts.

### H — License assignment

Principal `f1111111-1111-4111-8111-111111111111` has direct and group origins for `POWER_BI_PRO` and a second SKU `POWER_BI_PREMIUM_PER_USER`. Canonical principal-SKU counting does not treat the two origins as two licensed users.

### I — Commercial evidence

License and capacity expenditure records preserve `USD`, period start, amount, and supplementary provenance.

### J — Incident history

`INC-OPS-1` is one incident. Completeness records preserve the open observation and the later closed observation.

### K — Ownership and governance

Report `b1111111-1111-4111-8111-111111111111` has user and group owners. Exceptions `EX-EFFECTIVE` and `EX-EXPIRED` remain distinguishable historical records.

### L — Operational completeness

On the metadata baseline, ViewReport events cannot be indirectly attributed because binding evidence became available after the events. Unauthorized refresh history remains unauthorized rather than empty.
