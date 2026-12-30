# Silver provenance and security

Status: proposed DE-06A design.

## Provenance recommendation

Use row-level `lineage_id` references plus the dedicated `evidence_lineage` table. Do not copy complete Bronze observation metadata onto every Silver row. Do not introduce attribute-level provenance for every field.

Traceability:

- Silver entity to source observation to original payload to source contract
- Native object to definition part to original definition response
- Derived relationship to contributing observations and derivation method
- Canonical value to selected evidence and competing observations

## Sensitivity

| Class | Examples |
| --- | --- |
| Operational | Inventory names, identifiers, completeness |
| Confidential | Directory identities, permissions, ownership, activity actors |
| Secret risk | DAX, Power Query, SQL, connection details, role filters |

Restricted tables: `model_expression`, `model_data_source`, and definition observations that retain original restricted content.

POC 9 showed that measure name and expression can be separated while retaining the structural relationship.

## Local limitations

File naming and Git exclusion are not access control. Local demonstration storage does not implement enterprise RBAC, encryption, audit, or tenant isolation.

## Enterprise requirements

Storage permissions, role-based access, row-level and column-level access where applicable, managed identities, encryption, audit logging, tenant isolation, and retention are required for enterprise transfer. These controls are not implemented.

## Publication

Repository CSV publication remains restricted to approved fictional evidence. Real tenant metadata is not published. Derived Silver data is not automatically safe.
