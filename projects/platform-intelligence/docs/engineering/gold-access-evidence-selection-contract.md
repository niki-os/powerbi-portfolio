# Gold access evidence selection contract

Contract status: implemented in DE-07B.1 as parallel Gold v2 migration candidates. Official assessments remain on legacy Gold.

## Distinction

Gold v2 distinguishes two access states.

**Last-known state** is the most recent historically eligible observed access state. It remains available for operational investigation, content discovery, governance diagnostics, follow-up evidence collection, and historical context.

**Assessment-confirmed state** is access evidence that satisfies the approved KPI-specific temporal validity, freshness, completeness, and source-authority requirements. Official KPI eligibility uses assessment-confirmed state only.

A complete older snapshot does not establish continuing validity through a later assessment date. A known assignment is not treated as currently effective solely because no later observation explicitly removes it. Missing evidence is not interpreted as zero assignments.

## Approved temporal requirement

The approved Kinfield access KPI contracts require an assessment-date access extract. Legacy Gold implements this with `_access_present`, which requires a snapshot whose date equals the assessment snapshot date.

Gold v2 therefore treats access as assessment-confirmed only when a complete or complete-empty assessment-date extract is available by the evidence cutoff. An older complete observation remains last-known evidence.

No seven-day, daily, or monthly freshness tolerance was introduced. Silver `workspace_role_assignment` does not preserve `effective_from` or `effective_to`, so Gold cannot treat an older assignment as historically effective-dated coverage of the assessment date.

## Preserved fields

`fact_workspace_access_state` retains:

- source observation timestamp
- assessment timestamp
- evidence availability timestamp
- observation age
- last-known state
- assessment-confirmed state
- assessment evidence status
- assessment eligibility
- selection reason
- completeness status
- evidence insufficiency reason

Complete-empty observations remain distinct from missing, incomplete, unauthorized, and failed extracts.

## August 31 historical case

Workspace `7ba399b7-ccbf-5108-93eb-a564095418b9` has a complete access observation on 24 August 2026 with 12 role assignments and 11 direct non-administrator users. The 31 August access extract is missing. The applicable exception begins 1 December 2026.

The 24 August observation establishes last-known access state. It does not establish confirmed 31 August access state, historically effective-dated coverage of 31 August, or known validity on 31 August.

Observation age at the August assessment is 7 days. That age is diagnostic only.

Original August cutoff remains `2026-09-01T00:00:00Z`. Restated August cutoff remains `2026-09-16T00:00:00Z`. The later activity recovery does not restore the missing August 31 access extract.

## Official KPI effect

After DE-07B.1, original and restated August official populations match the assessment-date contract:

| KPI | Legacy | Starting DE-07B | Corrected DE-07B.1 |
| --- | --- | --- | --- |
| Individual access policy violation rate | 0/15 available | 1/16 available | 0/15 available |
| Non-compliant workspace rate | 3/15 insufficient | 3/16 available | 3/15 insufficient |
| Elevated access sprawl | 1/16 available, official ineligible | 1/17 available | 1/16 insufficient, official ineligible |

Last-known 24 August facts remain in `fact_workspace_access_state` and `vw_workspace_access`. They are not used as confirmed assessment evidence.
