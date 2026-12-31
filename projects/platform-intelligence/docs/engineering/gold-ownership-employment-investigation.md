# Gold ownership and employment investigation

Investigation date: 31 December 2026.

## Approved Orphaned Content Rate contract

Departed, disabled, or confirmed-absent owners divided by items with an ownership row. Every shared item must have an ownership row. Employment is not inferred from directory account enablement. Ownership is not inferred from workspace administration or content creation.

## Actual evidence

### Bronze `supplementary.ownership_registry`

- Observations: 1 complete
- Records: 78
- Fields present on all 78 records: `item_id`, `owner_principal_id`, `owner_kind`, `owner_status`, `effective_from`, `item_type`
- `effective_to` populated on 2 records
- Sample: item `f1454cb6-6394-5eaa-b639-e71df2ebfbdf`, `owner_kind=none`, `owner_status=absent`, `effective_from=2026-03-31`

### Bronze `supplementary.employment_status`

- Observations: 0
- Records: 0

### Legacy Silver ownership

- Rows: 78
- Kind and status: group/active 2, none/absent 1, service/active 3, user/active 67, user/departed 3, user/disabled 2
- Distinct `effective_from` values: 53
- `effective_to` populated: 2

### Silver v2 `ownership_assignment`

- Rows: 78
- Columns retained: `ownership_assignment_id`, `artifact_id`, `owner_principal_id`, `ownership_role`, plus provenance
- `ownership_role` counts: user 72, group 2, service 3, none 1
- Missing: `owner_status`, `item_type`, `effective_from`, `effective_to`
- Catalog claims effective-dated grain, but the implemented transformation does not persist effective dates

### Silver v2 `employment_status_observation`

- Rows: 0

### Directory account enablement

- Observation counts: enabled 718, disabled 74
- Departed owner principal `097c0861-482d-599a-9b03-0bc2955059c3` has both enabled and disabled directory observations
- Disabled owner principal `042de3cf-c556-5f59-ba13-47c50786ca93` has disabled directory observations

Account enablement is not employment status. The departed owner walkthrough shows that directory state can change independently of the ownership-registry status required by the KPI.

## Where the required information exists

| Required information | Location |
| --- | --- |
| owner_status active/departed/disabled/absent | Bronze ownership registry and legacy Silver. Dropped by Silver v2 |
| owner_kind user/service/group/none | Bronze, legacy Silver, and Silver v2 `ownership_role` |
| effective dates | Bronze and legacy Silver. Dropped by Silver v2 |
| employment observations | Genuinely unavailable. Not present in Bronze, legacy employment acquisition, or Silver v2 |
| directory account enablement | Present. Not a substitute for employment or ownership status |

## Semantics

- Active employee: ownership registry `owner_status=active` and `owner_kind=user`. Employment observations are unavailable and are not required by the approved contract.
- Departed employee: ownership registry `owner_status=departed`.
- Disabled identity: ownership registry `owner_status=disabled`.
- Approved service identity: `owner_kind=service` and `owner_status=active`.
- Approved group: `owner_kind=group` and `owner_status=active`.
- Unknown ownership: missing ownership row or unresolved status. Missing ownership is not treated as orphaned.
- Confirmed absent: `owner_kind=none` or `owner_status=absent`.

## Recommendation

A targeted Silver correction is required. Restore `owner_kind`, `owner_status`, `item_type`, `effective_from`, and `effective_to` from `supplementary.ownership_registry`. Do not infer employment from directory account enablement. Do not weaken the approved orphaned-content definition.

Existing standardized Silver v2 ownership evidence is not sufficient for Orphaned Content Rate. Legacy Silver still contains the required attributes. December 15 legacy actual remains 5 / 67 = 0.07462686567164178.

Employment-based refinement of orphan status is unsupported until `supplementary.employment_status` is acquired.
