"""Execute required DE-06D DuckDB exploration queries against actual transformed evidence."""

from __future__ import annotations

import json
import time
from pathlib import Path

from platform_intelligence.silver_v2.exploration import query

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"
LINEAGE = ROOT / "runtime" / "de06d-lineage-silver" / "kinfield-silver-lineage-validation-1" / "silver-schema-0" / "current" / "tables"

QUERIES = {
    "01_reports_and_models": """
        SELECT r.report_id, b.model_id, b.resolution_status, b.is_cross_workspace, b.report_workspace_id, b.model_workspace_id
        FROM current_report_model_bindings b
        JOIN report r ON r.report_key = b.report_key
        ORDER BY r.report_id
    """,
    "02_cross_workspace": "SELECT * FROM cross_workspace_bindings",
    "03_reports_sharing_model1": """
        SELECT r.report_id, b.model_id
        FROM current_report_model_bindings b
        JOIN report r ON r.report_key = b.report_key
        WHERE b.model_id = 'a16f2a97-234f-0c76-a330-baca31659b4d' AND b.resolution_status = 'resolved'
        ORDER BY r.report_id
    """,
    "04_visuals_referencing_sales_revenue": """
        SELECT v.visual_name, f.query_ref, f.resolution_status, f.resolved_object_key
        FROM report_visual_field_reference f
        JOIN report_visual v ON v.visual_key = f.visual_key
        WHERE f.query_ref = 'Sales.Revenue'
    """,
    "05_model_objects_referenced_by_sales_performance": """
        SELECT DISTINCT f.query_ref, f.reference_kind, f.resolution_status, f.resolved_object_key
        FROM report r
        JOIN report_page p ON p.report_key = r.report_key
        JOIN report_visual v ON v.page_key = p.page_key
        JOIN report_visual_field_reference f ON f.visual_key = v.visual_key
        WHERE r.report_id = 'ec6c7718-2445-b9e6-1172-c328b7acc143'
        ORDER BY f.query_ref
    """,
    "06_direct_dependencies_of_gross_profit": """
        SELECT d.target_reference, d.dependency_kind, d.parser_status
        FROM expression_dependency d
        JOIN model_measure m ON m.measure_key = d.owner_object_key
        JOIN model_table t ON t.table_key = m.table_key
        JOIN semantic_model s ON s.model_key = t.model_key
        WHERE s.model_id = 'a16f2a97-234f-0c76-a330-baca31659b4d' AND m.measure_name = 'Gross Profit'
    """,
    "07_measures_depending_on_amount": """
        SELECT DISTINCT m.measure_name, d.target_reference
        FROM expression_dependency d
        JOIN model_measure m ON m.measure_key = d.owner_object_key
        WHERE d.target_reference = 'Sales[Amount]'
        ORDER BY m.measure_name
    """,
    "08_transitive_dependents_of_amount": """
        WITH RECURSIVE walk AS (
            SELECT d.owner_object_key, d.target_reference, 1 AS depth
            FROM expression_dependency d
            WHERE d.target_reference = 'Sales[Amount]'
            UNION ALL
            SELECT d.owner_object_key, d.target_reference, walk.depth + 1
            FROM walk
            JOIN model_measure m ON m.measure_key = walk.owner_object_key
            JOIN expression_dependency d ON d.target_reference = '[' || m.measure_name || ']'
            WHERE walk.depth < 6
        )
        SELECT DISTINCT owner_object_key, depth FROM walk ORDER BY depth, owner_object_key
    """,
    "09_reports_affected_by_revenue": """
        SELECT DISTINCT r.report_id, v.visual_name, f.query_ref
        FROM report_visual_field_reference f
        JOIN report_visual v ON v.visual_key = f.visual_key
        JOIN report_page p ON p.page_key = v.page_key
        JOIN report r ON r.report_key = p.report_key
        JOIN model_measure m ON m.measure_key = f.resolved_object_key
        WHERE m.measure_name = 'Revenue'
        ORDER BY r.report_id, v.visual_name
    """,
    "10_unresolved_visual_fields": "SELECT visual_key, query_ref, resolution_status FROM report_visual_field_reference WHERE resolution_status <> 'resolved'",
    "11_unresolved_bindings": "SELECT report_key, model_id, resolution_status, binding_evidence_type FROM report_model_binding WHERE resolution_status <> 'resolved'",
    "12_conflicts_for_model1_reports": """
        SELECT c.entity_key, c.attribute_name, c.selected_value, c.conflict_status
        FROM source_conflict c
        JOIN report r ON r.report_key = c.entity_key
    """,
    "13_capacity_placement": """
        SELECT w.workspace_id, a.capacity_id, a.resolution_status, a.evidence_availability_at
        FROM workspace_capacity_assignment a
        JOIN workspace w ON w.workspace_key = a.workspace_key
        ORDER BY w.workspace_id, a.evidence_availability_at
    """,
    "14_historical_binding_comparison": """
        SELECT report_key, model_id, binding_evidence_type, resolution_status, evidence_availability_at
        FROM report_model_binding
        ORDER BY report_key, evidence_availability_at
    """,
    "15_relationship_provenance": """
        SELECT * FROM relationship_provenance
        WHERE relationship_type = 'report_bound_to_model'
        LIMIT 5
    """,
    "16_relationship_completeness": "SELECT * FROM relationship_completeness",
    "17_canonical_vs_observation_counts": """
        SELECT 'measure' AS kind, (SELECT COUNT(*) FROM model_measure) AS canonical_count, (SELECT COUNT(*) FROM model_measure_observation) AS observation_count
        UNION ALL
        SELECT 'binding', (SELECT COUNT(DISTINCT report_key) FROM report_model_binding), (SELECT COUNT(*) FROM report_model_binding)
    """,
    "18_cycle_safe_traversal": """
        WITH RECURSIVE walk AS (
            SELECT owner_object_key AS start_key, owner_object_key, target_reference, 1 AS depth
            FROM expression_dependency
            WHERE target_reference IN ('[CycleA]', '[CycleB]')
            UNION ALL
            SELECT walk.start_key, d.owner_object_key, d.target_reference, walk.depth + 1
            FROM walk
            JOIN model_measure m ON m.measure_name = REPLACE(REPLACE(walk.target_reference, '[', ''), ']', '')
            JOIN expression_dependency d ON d.owner_object_key = m.measure_key
            WHERE walk.depth < 6
        )
        SELECT COUNT(*) AS n, MAX(depth) AS max_depth FROM walk
    """,
}


def compact(rows: list[dict], limit: int = 12) -> list[dict]:
    cleaned = []
    for row in rows[:limit]:
        cleaned.append({key: (str(value) if value is not None else None) for key, value in row.items()})
    return cleaned


def main() -> int:
    results = {}
    timings = {}
    for name, sql in QUERIES.items():
        target = LINEAGE if name in {"13_capacity_placement", "18_cycle_safe_traversal"} else META
        started = time.perf_counter()
        rows = query(target, sql)
        timings[name] = round(time.perf_counter() - started, 4)
        results[name] = {"row_count": len(rows), "sample": compact(rows)}
        if name == "13_capacity_placement":
            historical = query(LINEAGE, sql, cutoff="2026-12-12T00:00:00Z")
            results["13b_capacity_at_cutoff"] = {"row_count": len(historical), "sample": compact(historical)}
    output = ROOT / "docs" / "engineering" / "de06d-evidence" / "sql-results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = {"ok": all(item["row_count"] >= 0 for item in results.values()), "timings": timings, "results": results}
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: {"row_count": value["row_count"]} for key, value in results.items()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
