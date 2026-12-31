# Silver source authority and reconciliation

Status: implemented for DE-06B through DE-06E attribute-level authority.

## Rule

Do not use universal last-write-wins. Preserve original observations. Select canonical values only when an attribute-level rule and required completeness are satisfied. Conflicting values remain queryable.

Machine-readable matrix: `config/contracts/silver/source-authority.json`.

## Overlapping attributes

| Attribute | Preferred | Fallback | Conflict |
| --- | --- | --- | --- |
| Workspace name | Fabric admin workspaces | Scanner | Preserve both |
| Workspace capacity | Fabric admin workspaces | Scanner | Preserve both |
| Report-to-model binding | Report definition | Scanner | Preserve both |
| Model object names and expressions | Semantic model definition | Scanner schema | Preserve both |
| Workspace roles | Workspace access | None | Preserve both |
| Artifact permissions | Item permissions | None | Preserve both |
| Ownership | Ownership registry | Configured-by evidence | Preserve both |
| Employment status | Employment registry | None | Do not infer from account enabled |
| License assignment | Assigned licenses and states | License details only if acquired | Preserve both |
| Gateway inventory | Supplementary gateway inventory | Model gateway reference | Preserve both |
| Endorsement | Fabric admin items | Scanner | Preserve both |
| Capacity utilization | Capacity telemetry | None | Missing is not idle |

## Canonical selection

A canonical value may be selected only when:

- The preferred source is complete for the attribute.
- Resource identity is resolved.
- The observation is available at the requested cutoff.
- No unresolved conflict remains, or the rule explicitly prefers one source.

If those conditions fail, Silver stores no authoritative value and records the conflict or incompleteness.

## POC evidence

POC 6 retained scanner observation `obs-1dcb2b76cca14d91347d88a6e0e7c5d1` and definition observation `obs-0b1878b747e9839c7cf68fc0ce6ed9a4`. The scanner observation did not return tables. The definition returned Calendar, Customer, Product, Sales, and Time Intelligence. Both observations remain available. Reconciliation was not performed in the POC.

A native definition is not universally authoritative for every property. Names, availability, and inventory identity can still prefer administrative sources.
