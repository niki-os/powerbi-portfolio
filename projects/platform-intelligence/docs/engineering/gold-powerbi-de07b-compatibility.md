# Power BI compatibility protection for DE-07B

Existing Platform Intelligence semantic models and reports were not modified.

Gold v2 tables could later support:

- Inventory Hygiene subject page from lifecycle, inactivity, freshness, and ownership facts
- Governance & Security subject page from access, exception, and compliance facts
- Content inactivity distribution from `vw_content_inactivity_distribution`
- Stale content diagnostics from `vw_stale_models_and_reports`
- Orphaned content diagnostics from `vw_orphaned_content`
- Governance diagnostic views from access and exception views
- Assessment-specific candidate KPI results from `fact_assessment_kpi`

Migration implications:

- Power BI currently consumes legacy Gold exports.
- Gold v2 assessment keys, as-of dimensions, and candidate KPI dispositions are parallel migration candidates.
- Report development remains suspended until the approved engineering phases are complete.
- No PBIP, TMDL, PBIR, DAX, export, or report page was changed.
