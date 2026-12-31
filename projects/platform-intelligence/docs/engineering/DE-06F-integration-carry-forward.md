# DE-06F integration carry-forward

DE-06F resolved the concerns below. Residual acquisition and parser limitations remain explicit.

## Temporal evidence

The durable `silver-timing-1` sidecar remains in use. DE-06F must evaluate whether it should become a first-class shared relational contract. No catalog change was made in DE-06E.

## Unresolved relationship reconciliation

DE-06D counts remain:

- 8 unresolved-reference records
- 54 unresolved relationship observations
- 76 unresolved dependency rows

DE-06F must determine how those grains correspond.

## Expression-level parser coverage

DE-06D reported 248 restricted expression observations. DE-06F must distinguish fully analyzed, partially analyzed, unsupported, unresolved, and unexamined expressions.

## Remaining metadata validation

Carry forward the difference between implemented metadata mappings and independently validated metadata mappings.

## Structural limitations

Retain explicit limitations for schema-only bookmark extraction, hierarchy-level persistence, cultures and translations, comprehensive DAX and M parsing, SQL column lineage, XMLA, Get Pages, actual field-level consumption, and undocumented Scanner relationship schema.

## DE-06E catalog and acquisition limitations

- Approved operational column contracts omit some narrative attributes such as refresh duration, gateway interval end, utilization percentage, and incident status.
- Metadata baseline lacks gateway inventory and employment-status acquisition.
- Unattended Get Gateways and `graph.license_details` remain unsupported.
- `legacy_silver_compat_map` remains unimplemented and assigned to DE-06F.
- Gold remains on legacy Silver pending DE-07.
