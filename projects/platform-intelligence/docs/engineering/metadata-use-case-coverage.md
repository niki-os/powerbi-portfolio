# Metadata use-case coverage

Research date: 29 December 2026.

This matrix maps potential downstream capabilities to required metadata. No downstream use case is implemented in this phase.

Related documents: [matrix](deep-metadata-acquisition-matrix.md), [authority](metadata-authority-and-provenance.md).

| Use case | Required metadata | Optional enrichment | Operational evidence | Interfaces | Direct evidence sufficient? | Parsing or inference | Validation needed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Platform observability | Workspace, report, model, capacity, refresh, activity inventory | Tenant settings, domains | Activity, refresh, capacity telemetry | Current sources plus scanner flags | Mostly yes for current KPIs | No for current KPIs | Live inventory later |
| Content inventory | Workspace and item identifiers, names, types, state | Endorsement, sensitivity, tags | None required | Scanner, Fabric admin workspaces, Fabric items | Yes | No | Live inventory later |
| Content discovery | Names, descriptions, endorsement, domains | Pages, measures, report format | Usage | Scanner, definitions | Partial | Descriptions help; pages need definitions | Search quality later |
| Semantic model recommendation | Model inventory, storage mode, report bindings | Schema, endorsement | Usage | Scanner, admin datasets | Partial | Ranking is inferred | Later analytical validation |
| Business metric discovery | Measure names and descriptions | Measure expressions, display folders | None | Scanner schema and expressions, model definitions | Names yes; meaning no | Expression interpretation later | Business review later |
| Report page discovery | Report inventory and format | Page name, display name, order, hidden, size | None | Get Pages or definitions | Get Pages is partial | Hidden and layout need definitions | Format coverage later |
| Duplicate report identification | Report names, bindings, page and visual structure | Definition hashes | None | Scanner plus definitions | Names alone are insufficient | Structure comparison later | Later |
| Duplicate measure identification | Measure names and expressions | Parsed dependencies | None | Scanner expressions or definitions | Names alone are insufficient | Expression comparison later | Later |
| DAX optimization | Measure and calculated-column expressions | XMLA dependencies | Query telemetry if available | Scanner expressions, definitions, XMLA | Expressions yes; optimization no | Parsing and analysis later | Later |
| Power Query optimization | Mashup expressions and partitions | Datasource details | Refresh | Scanner expressions, definitions | Expressions yes | Parsing later | Later |
| Potentially unused fields | Schema plus report bindings | Parsed DAX references | Consumption evidence, currently unsupported | Scanner, definitions | No | Inference required; unused is not proven by absence | High |
| Model complexity assessment | Table, column, measure, relationship counts | Partitions, calculation groups | None | Scanner schema, definitions | Counts yes after schema acquisition | Complexity scoring later | Later |
| Dependency analysis | Lineage, bindings, relationships | Parsed DAX and M, XMLA dependencies | None | Scanner lineage, definitions, XMLA | Partial | Parsing required for expression dependencies | Later |
| Change impact analysis | Stable identities, dependencies, history | Definition hashes | Activity and refresh | Scanner, definitions | Partial | Impact ranking later | Later |
| Governance evaluation | Endorsement, sensitivity, access, domains, tenant settings | RLS roles | None | Scanner, workspace access, tenant settings | Partial | Policy evaluation later | Later |
| Security analysis | Workspace roles, artifact users, model roles | Graph group expansion | None | Scanner users, workspace access, Graph, definitions | Explicit assignments yes; effective access no | Effective access remains incomplete | Later |
| AI-assisted report authoring | Report definitions, pages, visuals, bindings | Model schema | None | Report definitions | Definitions required | Parsing required | Format validation later |
| AI-assisted semantic model authoring | Model definitions, expressions, relationships | XMLA | None | Model definitions, scanner expressions | Definitions preferred | Parsing required | Later |
| Capacity and workload optimization | Capacity inventory, assignment, refresh | Capacity telemetry, storage mode | Capacity events or Metrics app | Capacities, scanner, telemetry | Inventory yes; utilization no | Later | Later |

Acquisition sources with the broadest reuse are detailed scanner metadata, report definitions, and semantic model definitions. XMLA is valuable for dependency and advanced model metadata, with narrower access.
