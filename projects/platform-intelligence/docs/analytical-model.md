# Analytical model

Bronze remains the raw evidence. Silver normalizes it. Gold stores dimensions, facts, and KPI actuals. Scoring reads those actuals and writes separate assessment facts.

```text
Bronze manifests and payloads
        -> Silver tables
        -> Gold facts and KPI actuals
        -> kinfield-score-1
        -> Gold scoring facts
```

The Bronze reader verifies artifact checksums, keeps complete extractions, and uses the execution log to recover the request URL. Access, refresh, and license responses do not carry the workspace, model, or user id in the payload. A duplicate logical commit is kept when the request URL differs, because two workspaces can return the same payload bytes. A complete empty extraction is trusted. An empty Graph license-details response is an unlicensed observation, not a missing extract.

Silver deduplicates activity by event id and refreshes by model and request id. Duplicate source rows stay counted in the Silver summary. Conflicting refresh observations keep the later snapshot.

Historical state uses the latest snapshot on or before the assessment date. Ownership, endorsement, access, capacity assignment, lifecycle, and governance exceptions are not taken from a later snapshot. An assessment version also applies an evidence cutoff. Recovered activity is ignored until its availability timestamp is on or before that cutoff.

Gold dimensions describe the 15 Dec identity of workspaces, content, models, capacities, gateways, and users. Historical attributes stay on snapshot facts. Inventory Hygiene diagnostics use assessment-relative facts described in `docs/inventory-hygiene-architecture.md`. Item and report workspace filters use `DimAssessmentWorkspace`. Semantic-model workspace filters use the role-playing `DimModelWorkspace`. Neither role relates to `DimAssessment`, so the assessment path stays unambiguous. Official score facts do not relate to those roles.

Original assessments use version `kinfield-assessment-1`. The restated 31 Aug assessment uses `kinfield-assessment-1-restated` and records the superseded version. Official scores use `kinfield-score-1`. Alternative configurations write to a separate directory and do not replace official rows.

## Known limitations

- Transformations are Python over Parquet. DuckDB is used to check Gold row counts. Set-based SQL files are not the execution path.
- Scan results do not carry a semantic-model created date. Unused-content eligibility uses the original lifecycle contract. First snapshot appearance is not treated as a creation date.
- The original 31 Aug excess-access extract remains missing, so that assessment and the restated August assessment stay incomplete.
- The policy document is a single version.
- Scan results omit `gatewayId` when no gateway is bound. That omission is treated as observed absence for cloud-preferred models.
- Scoring does not recalculate KPI actuals. A later what-if calculation in the semantic model must remain separate from stored official scores.
