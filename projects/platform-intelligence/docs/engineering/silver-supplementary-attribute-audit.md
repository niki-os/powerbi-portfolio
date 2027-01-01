# Silver supplementary attribute audit

This audit inspects every supplementary source in `config/contracts/source-catalog-2.json` against actual Bronze payloads from isolated replay of `kinfield-evidence-4`. It does not treat earlier table validation as proof of attribute preservation.

Machine-readable matrix: [silver-supplementary-attribute-matrix.csv](silver-supplementary-attribute-matrix.csv).

## Catalog sources audited

17 supplementary sources were audited.

| Source | Observations | Records | Historical availability |
| --- | --- | --- | --- |
| `supplementary.ownership_registry` | 1 | 78 | Complete |
| `supplementary.item_permissions` | 1 | 8 | Complete |
| `supplementary.freshness_requirements` | 1 | 28 | Complete |
| `supplementary.gateway_architecture` | 1 | 28 | Complete |
| `supplementary.gateway_availability` | 1 | 12,432 | Complete |
| `supplementary.incidents` | 1 | 20 | Complete |
| `supplementary.capacity_performance` | 1 | 24,480 | Complete |
| `supplementary.license_expenditure` | 1 | 9 | Complete |
| `supplementary.capacity_expenditure` | 1 | 35 | Complete |
| `supplementary.workload_requirements` | 1 | 23 | Complete |
| `supplementary.governance_policy` | 1 | 1 | Complete |
| `supplementary.governance_exceptions` | 1 | 9 | Complete |
| `supplementary.approved_external_admins` | 1 | 1 | Complete |
| `supplementary.adoption_targets` | 1 | 1 document | Complete |
| `supplementary.content_lifecycle` | 1 | 76 | Complete |
| `supplementary.employment_status` | 0 | 0 | Unavailable |
| `supplementary.gateway_inventory` | 0 | 0 | Unavailable |

Bronze observation denominator: 5,133.

## Attribute denominator and coverage

The matrix contains 167 dispositioned rows.

| Disposition | Count |
| --- | --- |
| Preserved directly | 68 |
| Preserved through normalization | 12 |
| Preserved through relational decomposition | 10 |
| Redundant source metadata | 60 |
| Unsupported or unavailable | 17 |
| Missing and requires correction | 0 |
| Requires owner decision | 0 |
| Intentionally Bronze-only | 0 |
| Preserved as restricted evidence | 0 |

Business-relevant source fields observed in Bronze now have an explicit disposition. Envelope fields such as `source_id`, `classification`, `contract`, `records`, and `document` are redundant transport metadata.

## Attributes restored in DE-07A.1

These attributes were present in Bronze and omitted or incomplete in Silver v2 before this phase:

- Ownership: `item_type`, `owner_kind`, `owner_status`, `effective_from`, `effective_to`
- Lifecycle: `created_at`, `deleted_at`, `content_type`, `workspace_id`, `effective_from`, `observed_at`, `source_classification`
- Freshness: `refresh_dependent`, `freshness_class`, `duration_threshold_minutes`
- Exceptions: `exception_type`, `approval_status`, `policy_id`, `workspace_id`, `effective_from`, `effective_to`, `reason`
- Approved administrators: `workspace_id`, `effective_from`
- Workload requirements: `license_requirement`, `capacity_placement`
- Expenditure: `period_end`
- Item permissions: `effective_from`, `effective_to`, `workspace_id`, `observation_kind`
- Adoption targets: monthly `period_start` and `period_end`

## Attributes unavailable in historical evidence

These requested attributes were not supplied by the historical source. They are acquisition or source-contract limitations, not transformation defects:

- Employment observations
- Gateway inventory observations
- Ownership approval status and a separate ownership role
- Freshness effective dates and exception references
- Approved-admin approval status, role scope, and effective end
- Workload requirement effective dates and a separate required SKU
- License expenditure SKU part number
- Lifecycle effective end

Historical commercial records used demonstration-dollar amounts. Silver stores the amount and a demonstration currency code. Period end was restored from the source.

## Ownership sufficiency

The historical baseline contains no employment observations. The ownership registry supplies `owner_status` values `active`, `departed`, `disabled`, and `absent`, plus `owner_kind` values `user`, `service`, `group`, and `none`. Those registry attributes are sufficient for the existing orphaned-content contract. Employment was not inferred from directory account enablement.

## Method

The independent audit read Bronze through `BronzeEvidenceReader`, flattened actual payload fields, and compared them with Silver v2 column contracts and transformations. Expected dispositions were authored from source contracts and payloads, not from the production transformation under test.
