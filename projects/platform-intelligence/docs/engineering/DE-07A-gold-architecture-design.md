# DE-07A Gold architecture design

Contract status: proposed. Not approved, implemented, or validated as production Gold.

## Recorded phase status

DE-06F is accepted because the owner issued DE-07A. Silver development is closed except for targeted corrections required by material defects found in this audit. The DE-07 subdivision is approved:

- DE-07A architecture, compatibility audit, and analytical contracts
- DE-07B Inventory Hygiene and Governance & Security
- DE-07C Semantic Model & Data Health and Reliability & Operations
- DE-07D Usage & Adoption Effectiveness and FinOps & Capacity Management
- DE-07E scoring integration and historical assessment reconciliation
- DE-07F independent validation and controlled Silver v2 cutover
- DE-07P medallion architecture portfolio publication

Physical Gold does not have to mirror the six scoring subjects.

## Architectural separation

Bronze preserves evidence. Silver standardizes evidence. Gold interprets evidence. Scoring evaluates analytical results.

Gold is a reusable analytical foundation for business intelligence, observability, content discovery, governance, capacity planning, FinOps, and future automation. It is not a collection of scorecard calculations.

## Proposed layers

```text
Bronze evidence
    -> Silver v2 standardized evidence
        -> Gold shared assessment context and as-of dimensions
            -> Gold reusable analytical facts and versioned classifications
                -> Gold assessment KPI results
                    -> Scoring outputs
                        -> Presentation-specific Power BI transformations
```

Scoring thresholds, grades, weights, and critical-condition caps stay out of reusable analytical tables.

## Analytical domains

Candidate domains, not mandatory physical schemas:

- Inventory and content lifecycle
- Content inactivity and consumption
- Semantic model freshness
- Ownership and accountability
- Access and governance
- Semantic model reuse and dependencies
- Refresh performance
- Gateway reliability
- Incident analysis
- Capacity utilization and throttling
- Adoption and engagement
- Licensing and entitlement
- Commercial expenditure and efficiency
- Evidence sufficiency and historical assessments

## Design rules

- Prefer reusable analytical grains over KPI-specific duplicated datasets.
- Do not recreate all 89 Silver tables in Gold.
- Do not force unrelated facts into one universal fact table.
- Keep business classifications versioned and distinguishable from measurements.
- Preserve assessment period, assessment date, evidence cutoff, evidence baseline, business-rule version, analytical-contract version, restatement identity, and transformation execution identity.
- A later evidence cutoff must not expand the business measurement period.
- Original and restated August assessments coexist as distinct `assessment_key` values.
- Missing evidence is not zero.
- Unresolved model attribution is not proof of non-consumption.

## Proposed physical catalog

41 proposed tables and 15 consumption views. Table count is a consequence of grain, not a target.

Shared dependencies that must exist before domain implementation:

- `gold_assessment_context`
- `gold_date`
- `gold_transformation_run`
- `gold_business_rule_version`
- as-of dimensions for workspace, content, model, principal, capacity, and gateway

Machine-readable contracts: `config/contracts/gold/`.

## Material Silver findings

DE-07A inspected actual Silver v2 parquet and Bronze supplementary payloads. Several Gold-critical attributes remain in Bronze and legacy Silver but were dropped by Silver v2 transformations. Those are material defects. Targeted Silver correction is required before the affected Gold implementation phase. Silver development is not reopened broadly.

See [existing implementation audit](gold-existing-implementation-audit.md), [ownership investigation](gold-ownership-employment-investigation.md), and [feasibility results](DE-07A-feasibility-validation-results.md).

## What DE-07A did not do

Production Gold transformations were not implemented. Official KPI definitions and scoring definitions were not changed. Gold was not redirected to Silver v2. Power BI models and the portfolio website were not modified. `kinfield-evidence-4` remains the authoritative historical analytical baseline.
