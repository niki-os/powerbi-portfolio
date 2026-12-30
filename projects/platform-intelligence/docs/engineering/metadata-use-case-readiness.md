# Metadata use-case readiness

Acquisition readiness is not implemented functionality. No downstream use case was implemented in this phase.

| Use case | Evidence currently acquired | Evidence currently missing | Future Silver work | XMLA optional value |
| --- | --- | --- | --- | --- |
| Workspace discovery and recommendation | Workspace inventory and Scanner workspace observations | Live tenant confirmation | Stable workspace identity and history | None required |
| Report discovery | Report inventory and optional definitions | Get Pages unattended confirmation | Report, page, and visual identity | None required |
| Semantic model discovery | Model inventory and optional definitions | Live tenant confirmation | Model object identity | Runtime statistics only |
| Content reuse | Shared model identifiers and duplicate names | Usage telemetry | Cross-workspace binding history | None required |
| Table and field discovery | Scanner schema and model definitions | Production parsers | Parsed tables and columns | Measured cardinality |
| Measure discovery | Scanner measures and definition expressions | Production DAX parsing | Measure identity and expression storage | Calculation dependencies |
| Report-to-model lineage | Scanner dataset bindings, including cross-workspace | None for direct binding | Historical binding validity | None required |
| Report-to-field references | Definition visual bindings | Production report parser | Visual-to-field relationships | None required |
| Change impact analysis | Historical definition fingerprints | Derived dependency graph | Change and dependency history | Optional dependency confirmation |
| Semantic model optimization | Definitions and Scanner expressions | Runtime memory and VertiPaq statistics | Restricted expression handling | High optional value |
| Report optimization | Report definitions | Usage and performance telemetry | Visual inventory | None required |
| Content governance | Inventory, access, and definitions | Domain and pipeline sources | Ownership and policy joins | None required |
| Security analysis | Role definitions in Scanner and model definitions | Effective access evaluation | Role versus membership separation | Limited |
| Capacity and operational intelligence | Existing capacity, refresh, and activity sources | Capacity telemetry completeness | Operational joins | Runtime model statistics |
| AI-assisted report authoring | Report definitions when enabled | Sanitized authoring views | Format-aware parsing | None required |
| AI-assisted semantic model authoring | TMDL or TMSL when enabled | Sanitized authoring views | Format-aware parsing | Optional runtime context |
| Platform Observability | Existing analytical baseline remains separate | Metadata is not yet a Silver input to the 22 KPIs | Reusable operational model | Not a prerequisite |

XMLA is optional future enrichment. It is not required for these use cases to begin Silver design.
