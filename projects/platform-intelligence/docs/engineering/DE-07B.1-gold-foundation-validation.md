# DE-07B.1 Gold foundation validation and analytical contract hardening

Status: implemented as targeted validation and correction of the existing Gold v2 shared foundation, Inventory Hygiene, and Governance & Security domains. Official assessments remain on legacy Gold. DE-07C remains deferred until owner acceptance.

## Owner approvals

| Identifier | Decision | Status |
| --- | --- | --- |
| D-07B.1-01 | Conditionally accept DE-07B, subject to targeted validation | Approved |
| D-07B.1-02 | Accept the implementation of 24 Gold tables rather than the original 19 assigned to DE-07B | Approved |
| D-07B.1-03 | Authorize DE-07B.1 and require execution of all outstanding validation scenarios using isolated fictional evidence | Approved |
| D-07B.1-04 | Require explicit distinction between last-known access state and assessment-confirmed access state | Approved |
| D-07B.1-05 | Reconcile KPI contract discrepancies without changing official thresholds or historical definitions | Approved |
| D-07B.1-06 | Validate historical attribute backfilling and separate inactivity evidence from official KPI eligibility | Approved |
| D-07B.1-07 | Carry attribution storage amplification and historical query performance into DE-10 | Approved |
| D-07B.1-08 | Preserve the authoritative historical baseline and defer DE-07C until DE-07B.1 is accepted | Approved |

Previous DE-07A, DE-07A.1, and DE-07B architectural approvals remain in force.

## Starting baseline

- Continuation branch: `feature/de-04.1`
- Continuation worktree: `C:\Users\Niki2\AppData\Local\Temp\de04.1-continue`
- Accepted DE-07A.1 commit: `3bb510ba4ffe659f2846c963359d61abd25d8f96`
- DE-07B implementation commit: `401af2c00caf04ee07040912df2cbf83defbb7c6`
- Starting Gold run: `gv2-e9e8e9bda9749219`
- Corrected historical Gold run: `gv2-aaf235276ef07a09`
- Authoritative evidence baseline: `kinfield-evidence-4`

The DE-07B commit is a descendant of the accepted DE-07A.1 commit. The primary checkout was inspected read-only and left unchanged.

## Architecture retained

- 24 physical tables
- Six consumption views
- Eight historical assessment contexts
- Seven implemented KPI contracts
- 56 candidate KPI-assessment dispositions
- Approved catalog remains 41 physical tables and 15 consumption views

No additional permanent Gold tables or views were introduced. Gold v2 continues to consume Silver v2 exclusively as its production analytical input.

## Corrections

1. Last-known access state is retained for diagnostics. Official KPI eligibility requires assessment-confirmed access evidence.
2. Historical attribute selection is source-aware. Omission, explicit clear, complete null, and unknown evidence are distinguished.
3. Exact inactivity is evaluated independently from official unused-content eligibility.
4. KPI threshold documentation now references the verified Kinfield contracts. Thresholds were not changed.
5. Isolated fixture `kinfield-gold-inventory-governance-validation-1` executes the previously outstanding scenarios through generation, Bronze, Silver v2, Gold v2, and independent validation.

## Related documents

- [Access evidence selection](gold-access-evidence-selection-contract.md)
- [KPI contract reconciliation](gold-kpi-contract-reconciliation.md)
- [Historical attribute selection](gold-historical-attribute-selection.md)
- [Inactivity evidence reconciliation](gold-inactivity-evidence-reconciliation.md)
- [Validation fixture](gold-de07b-validation-fixture.md)
- [KPI reconciliation results](gold-de07b1-kpi-reconciliation-results.md)
- [Independent validation results](gold-de07b1-independent-validation-results.md)
- [Incremental validation](gold-de07b1-incremental-validation.md)
- [Validation results](DE-07B.1-validation-results.md)
- [DE-10 performance investigation](gold-de10-performance-investigation.md)

## Out of scope

DE-07C, scoring, official cutover, attribution storage redesign, Databricks deployment, Power BI changes, and portfolio website changes were not started.
