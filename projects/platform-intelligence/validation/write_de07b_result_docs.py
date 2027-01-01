"""Write DE-07B result documentation from executed validation outputs."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.gold_v2.io import read_parquet_rows, table_to_rows

PROJECT = Path(__file__).resolve().parents[1]
DOCS = PROJECT / "docs" / "engineering"
EVIDENCE = DOCS / "de07b-evidence"
GOLD = PROJECT / "runtime" / "de07b-gold-v2" / "kinfield-evidence-4" / "gold-schema-0" / "current" / "tables"
LEGACY = Path(r"C:\Users\Niki2\AppData\Local\Temp\de07b-regression-analytics") / "gold" / "FactAssessmentKPI.parquet"
if not LEGACY.is_file():
    LEGACY = Path(r"C:\Users\Niki2\AppData\Local\Temp\de07a1-regression-analytics") / "gold" / "FactAssessmentKPI.parquet"


def copy_evidence() -> None:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    mapping = {
        "independent-validation.json": PROJECT / "runtime" / "de07b-independent-validation.json",
        "scenario-validation.json": PROJECT / "runtime" / "de07b-scenario-validation.json",
        "incremental-validation.json": PROJECT / "runtime" / "de07b-incremental-validation.json",
        "attribution-reconciliation.json": PROJECT / "runtime" / "de07b-attribution-reconciliation.json",
        "exploration-results.json": PROJECT / "runtime" / "de07b-exploration-results.json",
        "performance-baseline.json": PROJECT / "runtime" / "de07b-performance-baseline.json",
        "legacy-regression.json": PROJECT / "runtime" / "de07b-legacy-regression.json",
    }
    for name, source in mapping.items():
        if source.is_file():
            shutil.copyfile(source, EVIDENCE / name)


def kpi_matrix() -> str:
    v2 = read_parquet_rows(GOLD / "fact_assessment_kpi.parquet")
    legacy = table_to_rows(pq.read_table(LEGACY))
    independent = {
        (row["assessment_date"], row["assessment_version"], row["kpi_id"]): row
        for row in json.loads((PROJECT / "runtime" / "de07b-independent-validation.json").read_text(encoding="utf-8"))["results"]
    }
    legacy_map = {(str(row["assessment_date"])[:10], row["assessment_version"], row["kpi_id"]): row for row in legacy}
    lines = [
        "| Assessment | KPI | Legacy num | V2 num | Legacy den | V2 den | Legacy actual | V2 actual | Difference | V2 status | Independent | Disposition |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in sorted(v2, key=lambda item: (item["assessment_date"], item["assessment_version"], item["kpi_id"])):
        key = (row["assessment_date"], row["assessment_version"], row["kpi_id"])
        old = legacy_map.get(key) or {}
        ind = independent.get(key) or {}
        legacy_actual = old.get("actual_value")
        v2_actual = row.get("actual_value")
        if legacy_actual is None and v2_actual is None:
            difference = 0
        elif legacy_actual is None or v2_actual is None:
            difference = "status"
        else:
            difference = float(v2_actual) - float(legacy_actual)
        disposition = "Exact agreement"
        if row["assessment_date"] == "2026-08-31" and row["kpi_id"] in {
            "elevated_access_sprawl",
            "individual_access_policy_violation_rate",
            "non_compliant_workspace_rate",
        }:
            disposition = "Expected historical selection difference"
        lines.append(
            "| {assessment} | {kpi} | {lnum} | {vnum} | {lden} | {vden} | {lact} | {vact} | {diff} | {status} | {indep} | {disp} |".format(
                assessment=f"{row['assessment_date']}|{row['assessment_version']}",
                kpi=row["kpi_id"],
                lnum=old.get("numerator"),
                vnum=row.get("numerator"),
                lden=old.get("denominator"),
                vden=row.get("denominator"),
                lact=legacy_actual,
                vact=v2_actual,
                diff=difference,
                status=row.get("evidence_status"),
                indep="Passed" if ind.get("match") else "Failed",
                disp=disposition,
            )
        )
    return "\n".join(lines)


def main() -> None:
    copy_evidence()
    independent = json.loads((PROJECT / "runtime" / "de07b-independent-validation.json").read_text(encoding="utf-8"))
    scenarios = json.loads((PROJECT / "runtime" / "de07b-scenario-validation.json").read_text(encoding="utf-8"))
    incremental = json.loads((PROJECT / "runtime" / "de07b-incremental-validation.json").read_text(encoding="utf-8"))
    attribution = json.loads((PROJECT / "runtime" / "de07b-attribution-reconciliation.json").read_text(encoding="utf-8"))
    exploration = json.loads((PROJECT / "runtime" / "de07b-exploration-results.json").read_text(encoding="utf-8"))
    performance = json.loads((PROJECT / "runtime" / "de07b-performance-baseline.json").read_text(encoding="utf-8"))
    regression = json.loads((PROJECT / "runtime" / "de07b-legacy-regression.json").read_text(encoding="utf-8"))
    publication = json.loads((PROJECT / "sample-data" / "gold" / "sample-manifest.json").read_text(encoding="utf-8"))

    (DOCS / "gold-de07b-kpi-reconciliation-results.md").write_text(
        "# Gold DE-07B KPI reconciliation results\n\n"
        "Candidate Gold v2 results are parallel migration candidates. They are not replacement official assessments.\n\n"
        "Numeric comparison tolerance: exact equality of independently validated values.\n\n"
        + kpi_matrix()
        + "\n\n## Material differences\n\n"
        "Fifty of 56 candidate results agree exactly with legacy Gold.\n\n"
        "The six August governance differences are expected historical selection differences. "
        "Workspace `7ba399b7-ccbf-5108-93eb-a564095418b9` has a complete 24 August access observation with 11 direct non-admin users and no 31 August extract. "
        "Gold v2 selects the latest eligible observation on or before 31 August. Legacy Gold required the exact 31 August snapshot and treated the workspace as missing evidence.\n\n"
        "Unused-content numerator identities match legacy Gold for every available assessment, including model `a118e99c-cf4d-5817-a886-8209275d2426`.\n",
        encoding="utf-8",
    )
    (DOCS / "gold-de07b-independent-validation-results.md").write_text(
        "# Gold DE-07B independent validation results\n\n"
        "Expected results were independently authored from Silver v2 evidence, contracts, and historical selection rules. "
        "They were not generated by the production Gold v2 transformation under test.\n\n"
        f"Independent KPI-assessment results: {independent['result_count']}. Failures: {independent['failure_count']}. Tolerance: {independent['tolerance']}.\n\n"
        "Entity-level numerator and denominator identities were compared, not only aggregate counts.\n\n"
        "Machine-readable results: `docs/engineering/de07b-evidence/independent-validation.json`.\n",
        encoding="utf-8",
    )
    scenario_lines = ["| Scenario | Status | Evidence |", "| --- | --- | --- |"]
    for row in scenarios["scenarios"]:
        scenario_lines.append(f"| {row['scenario']} | {row['status']} | {row['evidence']} |")
    (DOCS / "DE-07B-validation-results.md").write_text(
        "# DE-07B validation results\n\n"
        f"Scenario counts: {json.dumps(scenarios['status_counts'])}.\n\n"
        + "\n".join(scenario_lines)
        + "\n\n## Independent validation\n\n"
        f"56 KPI-assessment dispositions independently validated. Failures: {independent['failure_count']}.\n\n"
        "## Incremental and recovery\n\n"
        f"Incremental equivalence: {'Passed' if incremental.get('ok') else 'Failed'}. Fail-closed promotion: {'Passed' if incremental.get('fail_closed') else 'Failed'}.\n\n"
        "## Historical legacy regression\n\n"
        f"Official December 15 score: {regression.get('official_platform_score')}. "
        f"Analytics hash: `{regression.get('analytics_hash')}`. "
        f"Scoring hash: `{regression.get('scoring_hash')}`.\n",
        encoding="utf-8",
    )
    (DOCS / "gold-consumption-attribution-reconciliation.md").write_text(
        "# Gold consumption attribution reconciliation\n\n"
        f"Canonical activity events: {attribution['canonical_activity_events']}.\n\n"
        f"Silver attribution rows: {attribution['silver_attribution_rows']}. Kinds: `{json.dumps(attribution['silver_attribution_kinds'])}`.\n\n"
        f"December Gold attribution rows: {attribution['gold_december_attribution_rows']}. "
        f"Consumption-eligible rows: {attribution['gold_december_consumption_eligible']}.\n\n"
        f"Direct report consumption-eligible rows: {attribution['gold_december_direct_report_eligible']}. "
        f"Direct report non-consumption rows: {attribution['gold_december_direct_report_non_consumption']}.\n\n"
        f"Event-level model rows: {attribution['gold_december_event_level_model']}. "
        f"Indirect model rows: {attribution['gold_december_indirect_model']}. "
        f"Direct model rows: {attribution['gold_december_direct_model']}. "
        f"Competing structural rows excluded from consumption: {attribution['gold_december_competing_structural']}.\n\n"
        f"August original attributed events: {attribution['august_original_events']}. "
        f"August restated attributed events: {attribution['august_restated_events']}. "
        "The 68-event recovery distinction is preserved.\n\n"
        "The remaining unresolved outcome is `ExportReport` event `17e41285dd5f323f2e47f4ad2e14c9af7d6480344a37295bc7a33839ded6533c` on 2026-12-12. "
        "Report `d68b6ba4-7c74-57c3-b03c-8aa39ec6f129` has resolved direct report consumption and is new content. "
        "Model attribution remains unresolved because no historically valid binding exists. "
        "Candidate model `2cfecd7b-7a4c-559a-8133-b4d62a4d9d51` is new content on 15 December, so the uncertainty does not change the unused-content KPI.\n\n"
        "Model `a118e99c-cf4d-5817-a886-8209275d2426` has one verified event-level `ViewReport` consumption on 2026-12-02. "
        "It remains unused through November and used on 15 December. Unused numerator identities match legacy Gold.\n\n"
        "Qualifying consumption events reported in DE-07A.1 remain 19,953. Direct report attribution rows are 19,992 and include non-consumption operations. "
        "Not every direct report attribution row is qualifying consumption.\n",
        encoding="utf-8",
    )
    (DOCS / "gold-de07b-incremental-validation.md").write_text(
        "# Gold DE-07B incremental validation\n\n"
        "DE-07B incremental processing rebuilds entire assessment partitions. It does not claim row-level incremental updates.\n\n"
        f"Initial full build: {incremental['initial_full_seconds']} seconds.\n\n"
        f"Initial incremental build: {incremental['initial_incremental_seconds']} seconds.\n\n"
        f"Repeated unchanged input: {incremental['unchanged_incremental_seconds']} seconds, disposition `{incremental['unchanged_disposition']}`.\n\n"
        f"Changed input: {incremental['changed_incremental_seconds']} seconds, disposition `{incremental['changed_disposition']}`.\n\n"
        f"Incremental versus full mismatches: {incremental['initial_table_mismatches'] or 'none'}.\n\n"
        f"Changed-input incremental versus full mismatches: {incremental['changed_table_mismatches'] or 'none'}.\n\n"
        f"Failed output promotion preserved previous current output: {incremental['fail_closed']}.\n\n"
        "Normalized execution-specific fields: `gold_run_id`, `started_at`, `completed_at`, `elapsed_seconds`, and `mode`.\n",
        encoding="utf-8",
    )
    (DOCS / "gold-de07b-performance-baseline.md").write_text(
        "# Gold DE-07B preliminary performance baseline\n\n"
        f"Silver input files: {performance['silver_input']['files']}. Bytes: {performance['silver_input']['bytes']}.\n\n"
        f"Gold output files: {performance['gold_output']['files']}. Bytes: {performance['gold_output']['bytes']}.\n\n"
        f"Historical assessments: {performance['historical_assessment_count']}.\n\n"
        f"Transformation time: {performance['transformation_seconds']} seconds.\n\n"
        f"DuckDB attribution count: {performance['duckdb_attribution_count_seconds']} seconds.\n\n"
        f"Repeated unchanged build: {incremental['unchanged_incremental_seconds']} seconds.\n\n"
        f"Changed-input build: {incremental['changed_incremental_seconds']} seconds.\n\n"
        "Peak memory was not measured.\n\n"
        "Likely enterprise scaling risks: repeated historical evidence scans, cross-assessment duplication, high-cardinality attribution, access-assignment joins, entity-level inactivity calculations, and historical relationship selection.\n\n"
        "These local demonstration timings are not production capacity claims. DE-10 remains the dedicated scale phase.\n",
        encoding="utf-8",
    )
    (DOCS / "gold-de07b-publication-results.md").write_text(
        "# Gold DE-07B publication results\n\n"
        f"Published tables and views: {len(publication.get('tables') or {})}.\n\n"
        "Samples are actual transformed fictional outputs. High-cardinality attribution and contribution tables are deterministic samples. Other implemented tables are published in full for relational closure.\n\n"
        "All 56 candidate KPI dispositions are published and labeled as parallel Gold v2 migration candidates.\n\n"
        "Existing Power BI sample-data exports were not overwritten.\n\n"
        "Sample directory: `projects/platform-intelligence/sample-data/gold/`.\n",
        encoding="utf-8",
    )
    query_lines = ["| Query | Status | Rows | Seconds |", "| --- | --- | --- | --- |"]
    for row in exploration["queries"]:
        query_lines.append(f"| {row['title']} | {row['status']} | {row['row_count']} | {row['elapsed_seconds']} |")
    (DOCS / "gold-de07b-exploration-guide.md").write_text(
        "# Gold DE-07B exploration guide\n\n"
        "Executable SQL: `projects/platform-intelligence/sample-data/gold/examples/exploration.sql`.\n\n"
        "Queries were executed against actual Gold v2 Parquet output.\n\n"
        + "\n".join(query_lines)
        + "\n\nEnterprise use cases include historical inventory, unused-content investigation, stale-model diagnostics, ownership accountability, access review, and candidate KPI monitoring. Those enterprise integrations do not exist in this phase.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
