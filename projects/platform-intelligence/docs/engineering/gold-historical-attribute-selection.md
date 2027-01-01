# Gold historical attribute selection

Contract status: implemented in DE-07B.1. Machine-readable source: `config/contracts/gold/historical-attribute-selection.json`.

## Presence semantics

Silver v2 does not preserve per-attribute presence flags. Gold therefore uses source identity, source contracts, observation completeness, and Bronze payload evidence.

The selection rules are:

1. A present non-null value is usable evidence.
2. An empty string is an explicit clear and is not backfilled.
3. A later partial observation may retain a previously observed non-null value as last-known evidence.
4. A later complete observation with a null attribute does not reuse an older value when that source expresses the attribute.
5. A source that omits an attribute cannot clear a previously observed value.
6. Unknown or unavailable evidence preserves uncertainty.
7. Scalar attribute selection does not merge assignment collections or resurrect removed members.

## Historical fabric.items limitation

`kinfield-evidence-4` `fabric.items` payloads contain `id`, `displayName`, `type`, `description`, and `folderId`. They omit `workspaceId` and `datasetId`. `folderId` is not workspace identity. Observation `resource_id` is also absent.

Silver therefore stores null `workspace_key` and `dataset_id` on historical `fabric.items` report and model observations. Those nulls are omissions, not confirmed removal from a workspace.

On 30 June 2026, report `075a6404-e6d9-559f-97bf-18eee5aba81d` has contemporaneous scanner and `fabric.items` observations. The scanner observation retains workspace membership. Gold selects the Fabric name and the scanner workspace membership.

DE-07B backfilled every null from an earlier observation. That recovered workspace membership accidentally, but it also treated every null as reusable. DE-07B.1 replaces that behavior with source-aware selection.

## Provenance

As-of dimensions retain selected value, source observation, source authority, source observation timestamp, evidence availability, selection reason, whether the value was carried forward, and whether the value is confirmed or last-known.

Collections remain observation-scoped. A complete later owner or administrator collection is not merged with an earlier collection.

Canonical identity is preserved through supported rename evidence. Distinct entities are not merged because names match.

## Fixture examples

The isolated fixture `kinfield-gold-inventory-governance-validation-1` independently validated:

- later partial omission retaining a last-known workspace name
- explicit description clear remaining empty
- complete explicit null description remaining null
- unknown workspace type remaining unclassified
- complete collection removal of an earlier assignment
- partial collection unable to establish removal
- historically renamed workspace with stable identity
- two distinct workspaces with the same name
- late-arriving older observation not superseding the assessment-date name
