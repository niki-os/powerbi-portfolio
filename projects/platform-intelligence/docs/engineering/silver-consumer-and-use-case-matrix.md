# Silver consumer and use-case matrix

Status: approved architecture. DE-06B implemented inventory, identity, access, completeness, and provenance contracts. DE-06C implemented report and semantic model structural contracts. DE-06D implemented bindings, relationship edges, expression dependencies, unresolved references, and source conflicts. Activity, licensing, and governance contracts remain later phases.

| Consumer | Required Silver contracts |
| --- | --- |
| Platform Observability | Inventory observations, activity events and classification, refresh events, gateway intervals, capacity utilization, licensing, ownership, access, incidents, expenditure, coverage, completeness |
| Workspace discovery | Workspace and artifact inventory, ownership, classification, capacity placement, access, activity, governance |
| Content discovery and reuse | Report and model names and descriptions, pages, visuals, tables, columns, measures, endorsements, bindings, usage, ownership |
| AI-assisted authoring | Model structure, measures, columns, types, relationships, descriptions, report bindings, security context where available |
| Semantic model optimization | Model structure, relationships, expressions, partitions, storage modes, data sources, refresh behavior, dependency evidence |
| Report optimization | Pages, visuals, field references, filters, sorting, bindings, usage. Structural complexity is not measured performance |
| Governance and security | Roles, permissions, directory identities, groups, membership, ownership, employment, tenant settings where acquired, model roles, security expressions |
| Operational automation | Resource identity, current and historical state, completeness, ownership, events, changes, relationships. Silver remains read-oriented |

## KPI evidence boundary

| KPI | Silver evidence | Gold calculation |
| --- | --- | --- |
| Unused content rate | Activity events, classification, coverage, inventory | Eligibility and unused window |
| Stale content rate | Refresh events, freshness requirements, inventory | Staleness window |
| Orphaned content rate | Ownership and identity evidence | Orphan eligibility |
| Access and sharing KPIs | Roles, permissions, exceptions, workspace type | Policy rates |
| Refresh failure and duration | Refresh events and completeness | Failure and duration rates |
| Model reuse | Report-to-model bindings | Reuse rate |
| Gateway dependency and availability | Gateway references and intervals | Dependency and availability rates |
| Incident frequency | Incidents | Qualifying count |
| Capacity throttling and utilization | Capacity telemetry | Thresholded rates |
| Adoption KPIs | Classified activity and coverage | Users, ratios, concentration |
| FinOps KPIs | Expenditure, utilization, licenses, active users | Cost and alignment calculations |

Silver does not calculate these KPIs.
