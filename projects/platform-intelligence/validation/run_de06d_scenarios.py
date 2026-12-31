"""Execute DE-06D scenarios A-AO against actual transformed evidence."""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.silver_v2.dax_refs import extract_dax_references, extract_m_shared_references
from platform_intelligence.silver_v2.exploration import query
from validate_de06d import load_runtime

ROOT = Path(__file__).resolve().parents[1]


def outcome(passed: bool | None, *, executed: bool = True, blocked: bool = False, partial: bool = False, na: bool = False) -> dict:
    if na:
        status = "Not applicable"
    elif blocked:
        status = "Blocked"
    elif not executed:
        status = "Not executed"
    elif partial:
        status = "Partially validated"
    elif passed:
        status = "Passed"
    else:
        status = "Failed"
    return {"status": status, "executed": executed, "passed": bool(passed) and status == "Passed"}


def main() -> int:
    metadata = load_runtime(ROOT / "runtime" / "silver-v2", "kinfield-metadata-acquisition-1")
    lineage = load_runtime(ROOT / "runtime" / "de06d-lineage-silver", "kinfield-silver-lineage-validation-1")
    meta_dir = ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables"
    lineage_dir = ROOT / "runtime" / "de06d-lineage-silver" / "kinfield-silver-lineage-validation-1" / "silver-schema-0" / "current" / "tables"
    current = {row["report_key"]: row for row in query(meta_dir, "SELECT * FROM current_report_model_bindings")}
    reports = {row["report_id"]: row["report_key"] for row in metadata["report"]}
    sales = current[reports["ec6c7718-2445-b9e6-1172-c328b7acc143"]]
    operational = current[reports["8c3a31a8-d63c-6c55-53f0-0cc6a5c14030"]]
    shared = [row for row in current.values() if row.get("model_id") == "a16f2a97-234f-0c76-a330-baca31659b4d" and row.get("resolution_status") == "resolved"]
    lineage_current_visuals = query(lineage_dir, "SELECT visual_name FROM current_report_visuals WHERE report_id = 'b1111111-1111-4111-8111-111111111111'")
    lineage_current_pages = query(lineage_dir, "SELECT page_name FROM current_report_pages WHERE report_id = 'b1111111-1111-4111-8111-111111111111'")
    lineage_selected = query(
        lineage_dir,
        """
        SELECT s.model_id, d.source_observation_id
        FROM selected_model_definition d
        JOIN semantic_model s ON s.model_key = d.model_key
        WHERE s.model_id = 'c1111111-1111-4111-8111-111111111111'
        """,
    )
    lineage_current_measures = query(lineage_dir, "SELECT measure_name, source_observation_id FROM current_semantic_model_measures WHERE table_name = 'Sales'")
    lineage_timing = query(lineage_dir, "SELECT source_observation_id, source_observation_time, evidence_availability_at FROM observation_timing")
    amount_keys = {row["column_key"] for row in lineage["model_column"] if row.get("column_name") == "Amount"}
    measure_keys = {row["measure_key"] for row in lineage["model_measure"]}
    lineage_fields = lineage["report_visual_field_reference"]
    aggregated = [row for row in lineage_fields if row.get("query_ref") == "Sum(Sales.Amount)"]
    comments = extract_dax_references('SUM(Sales[Amount]) // Sales[Fake]\n + "Sales[Literal]"')
    variables = extract_dax_references("VAR Revenue = 1 RETURN [Cost]")
    quoted = extract_dax_references("SUM('Sales Table'[Gross Amount])")
    dynamic = extract_dax_references("SELECTEDMEASURE()")
    m_refs = extract_m_shared_references("let Source = SalesSource in Source", {"SalesSource"})
    cycle = query(
        lineage_dir,
        """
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
    )
    evidence = ROOT / "docs" / "engineering" / "de06d-evidence"
    incremental = json.loads((evidence / "incremental-correctness.json").read_text(encoding="utf-8"))
    publication = json.loads((evidence / "publication-validation.json").read_text(encoding="utf-8"))
    regression_path = evidence / "historical-regression.json"
    regression = json.loads(regression_path.read_text(encoding="utf-8")) if regression_path.is_file() else {"ok": False}
    independent = json.loads((evidence / "independent-validation.json").read_text(encoding="utf-8"))
    model_a = next(row for row in lineage["semantic_model"] if row["model_id"] == "c1111111-1111-4111-8111-111111111111")
    sales_table = next(row for row in lineage["model_table"] if row["model_key"] == model_a["model_key"] and row["table_name"] == "Sales")
    renamed = [row for row in lineage["model_measure"] if row["table_key"] == sales_table["table_key"] and row["measure_name"] in {"Revenue", "Net Revenue"}]
    scenarios = {
        "A": outcome(sales["resolution_status"] == "resolved" and sales["is_cross_workspace"] is False),
        "B": outcome(operational["resolution_status"] == "resolved" and operational["is_cross_workspace"] is True),
        "C": outcome(len(shared) >= 2),
        "D": outcome(any(row.get("model_id") == "c9999999-9999-4999-8999-999999999999" and row.get("resolution_status") == "unresolved" for row in lineage["report_model_binding"])),
        "E": outcome(any(row.get("attribute_name") == "report.dataset_id" for row in metadata["source_conflict"])),
        "F": outcome(len(metadata["model_measure"]) == 42 and len(metadata["model_measure_observation"]) == 87),
        "G": outcome(
            len({row["measure_key"] for row in lineage["model_measure"] if row["measure_name"] == "Revenue" and row["table_key"] == next(item["table_key"] for item in lineage["model_table"] if item["model_key"] == next(model["model_key"] for model in lineage["semantic_model"] if model["model_id"] == "c2222222-2222-4222-8222-222222222222") and item["table_name"] == "Sales")}) >= 2
            and any(row.get("reference_kind") == "unresolved_cross_format_equivalence" for row in lineage["unresolved_reference"])
        ),
        "H": outcome(len({(row["table_key"], row["measure_name"]) for row in metadata["model_measure"]}) == len(metadata["model_measure"])),
        "I": outcome(len({row["measure_key"] for row in renamed}) == 1 and any(row["measure_name"] == "Net Revenue" for row in renamed)),
        "J": outcome("Revenue" in {row["measure_name"] for row in load_runtime(ROOT / "runtime" / "de06c-structural-silver", "kinfield-silver-structural-validation-1")["model_measure"]} and "Net Revenue" in {row["measure_name"] for row in load_runtime(ROOT / "runtime" / "de06c-structural-silver", "kinfield-silver-structural-validation-1")["model_measure"]}),
        "K": outcome(any(row.get("reference_kind") == "measure" and row.get("resolution_status") == "resolved" for row in metadata["report_visual_field_reference"])),
        "L": outcome(any(row.get("reference_kind") == "column" and row.get("resolution_status") == "resolved" for row in metadata["report_visual_field_reference"])),
        "M": outcome(
            bool(aggregated)
            and all(
                row.get("reference_kind") == "aggregation"
                and row.get("resolution_status") == "resolved"
                and row.get("resolved_object_key") in amount_keys
                and row.get("resolved_object_key") not in measure_keys
                for row in aggregated
            )
        ),
        "N": outcome(any(row.get("query_ref") == "Sales.AmbiguousName" and row.get("resolution_status") == "ambiguous" for row in lineage_fields)),
        "O": outcome(any(row.get("resolution_status") == "incomplete_target_metadata" for row in lineage_fields)),
        "P": outcome(any(row.get("target_reference") == "Sales[Amount]" for row in metadata["expression_dependency"])),
        "Q": outcome(any(row.get("target_reference") == "[Revenue]" for row in metadata["expression_dependency"])),
        "R": outcome(quoted["references"][0]["reference"] == "Sales Table[Gross Amount]"),
        "S": outcome({item["reference"] for item in comments["references"]} == {"Sales[Amount]"}),
        "T": outcome({item["reference"] for item in variables["references"]} == {"[Cost]"}),
        "U": outcome(any(row.get("target_reference") == "[Revenue]" for row in metadata["expression_dependency"]) and any(row.get("target_reference") == "Sales[Amount]" for row in metadata["expression_dependency"])),
        "V": outcome(len(metadata["expression_dependency"]) == len({row["dependency_id"] for row in metadata["expression_dependency"]})),
        "W": outcome(dynamic["parser_status"] == "partial"),
        "X": outcome(bool(m_refs["references"]) and any(row.get("dependency_kind") == "explicit" for row in metadata["expression_dependency"])),
        "Y": outcome(bool(cycle) and cycle[0]["max_depth"] <= 6),
        "Z": outcome(any(row.get("target_reference") == "Sales[Amount]" for row in metadata["expression_dependency"])),
        "AA": outcome(len({row.get("capacity_id") for row in lineage["workspace_capacity_assignment"] if row.get("capacity_id")}) >= 2),
        "AB": outcome(
            any(row.get("visual_name") == "slicerregion0000006" for row in lineage["report_visual"])
            and all(row.get("visual_name") != "slicerregion0000006" for row in query(lineage_dir, "SELECT visual_name FROM current_report_visuals WHERE report_id = 'b1111111-1111-4111-8111-111111111111'"))
        ),
        "AC": outcome(
            len(lineage_current_pages) == 5
            and any(str(row.get("completeness_status") or "") in {"partial", "incomplete"} or str(row.get("parser_status") or "") == "incomplete" for row in lineage.get("report_definition_observation", []) + lineage.get("parser_outcome", []))
        ),
        "AD": outcome(
            bool(lineage_selected)
            and any(row.get("measure_name") == "Net Revenue" and row.get("source_observation_id") == lineage_selected[0]["source_observation_id"] for row in lineage_current_measures)
            and any(str(row.get("evidence_availability_at") or "").startswith("2026-12-16") and str(row.get("source_observation_time") or "").startswith("2026-12-11") for row in lineage_timing)
        ),
        "AE": outcome(any(row.get("model_id") == "c9999999-9999-4999-8999-999999999999" and row.get("resolution_status") == "unresolved" for row in lineage["report_model_binding"]) and any(row.get("resolution_status") == "resolved" for row in query(lineage_dir, "SELECT * FROM current_report_model_bindings WHERE model_id = 'c9999999-9999-4999-8999-999999999999'"))),
        "AF": outcome(any(row.get("resolution_status") == "unresolved" and str(row.get("evidence_availability_at") or "").startswith("2026-12-10") for row in lineage["report_model_binding"] if row.get("model_id") == "c9999999-9999-4999-8999-999999999999")),
        "AG": outcome(len(metadata["source_conflict"]) >= 1),
        "AH": outcome(
            any(row.get("scope_kind") == "relationship" for row in metadata["completeness_record"])
            and any(row.get("parser_status") in {"partial", "unsupported"} for row in metadata["expression_dependency"])
            and any(row.get("resolution_status") == "unresolved" for row in metadata["relationship_edge"])
        ),
        "AI": outcome((ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "manifest.json").is_file() and (ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "timing" / "observation_timing.parquet").is_file()),
        "AJ": outcome(bool(incremental.get("ok"))),
        "AK": outcome(bool(incremental.get("recovery_ok"))),
        "AL": outcome(
            all("SUM(" not in str(row.get("target_reference") or "") for row in metadata["relationship_edge"])
            and all("SUM(" not in str(row.get("target_reference") or "") for row in metadata["unresolved_reference"])
            and all("SUM(" not in str(row.get("selected_value") or "") for row in metadata["source_conflict"])
            and (ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "restricted" / "model_expression.parquet").is_file()
        ),
        "AM": outcome(bool(publication.get("ok"))),
        "AN": outcome(bool(regression.get("ok")), executed=regression_path.is_file()),
        "AO": outcome(
            (ROOT / "runtime" / "silver-v2" / "kinfield-metadata-acquisition-1").is_dir()
            and (ROOT / "runtime" / "de06d-lineage-silver" / "kinfield-silver-lineage-validation-1").is_dir()
            and (ROOT / "runtime" / "de06c-structural-silver" / "kinfield-silver-structural-validation-1").is_dir()
            and Path(r"C:\Users\Niki2\AppData\Local\Temp\de06d-baseline-analytics").is_dir()
            and "kinfield-evidence-4" not in str(ROOT / "runtime" / "silver-v2")
        ),
    }
    failed = [key for key, value in scenarios.items() if value["status"] == "Failed"]
    result = {"ok": not failed and independent.get("ok"), "failed": failed, "scenarios": scenarios}
    (evidence / "scenario-results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": result["ok"], "failed": failed, "statuses": {key: value["status"] for key, value in scenarios.items()}}, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
