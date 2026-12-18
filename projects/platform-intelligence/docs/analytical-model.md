# Analytical model

Bronze remains the raw evidence. Silver normalizes it. Gold stores dimensions, facts, and KPI actuals. Scoring is not part of this phase.

```text
Bronze manifests and payloads
        -> Silver tables
        -> Gold facts and KPI actuals
```

The Bronze reader verifies artifact checksums, keeps complete extractions, and uses the execution log to recover the request URL. Access, refresh, and license responses do not carry the workspace, model, or user id in the payload. A duplicate logical commit is kept when the request URL differs, because two workspaces can return the same payload bytes.

Silver deduplicates activity by event id and refreshes by model and request id. Duplicate source rows stay counted in the Silver summary. Conflicting refresh observations keep the later snapshot.

Historical state uses the latest snapshot on or before the assessment date. Ownership, endorsement, access, and capacity assignment are not taken from a later snapshot.

Gold dimensions describe the 15 Dec identity of workspaces, content, models, capacities, gateways, and users. Historical attributes stay on snapshot facts. Facts do not join to each other in the proposed semantic model. That model is Prompt 27.

Assessment rows are version `kinfield-assessment-1`, published at `2026-12-16T00:00:00Z`. A later correction would be a new assessment version. This phase writes one version.

## Known limitations

- Transformations are Python over Parquet. DuckDB is used to check Gold row counts. Set-based SQL files are not the execution path.
- Model created dates are inferred from first snapshot appearance.
- Governance exceptions in the ingested contract have no effective dates, so they apply to every assessment.
- The policy document is a single version.
- Scan results omit `gatewayId` when no gateway is bound. That omission is treated as observed absence for cloud-preferred models.
- Official actuals stay withheld where ownership, personal-permission, or license extracts are missing.
- No KPI score is calculated.
