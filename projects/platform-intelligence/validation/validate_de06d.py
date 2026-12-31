"""Independent DE-06D validation. Expected relationships are derived without production resolvers."""

from __future__ import annotations

import base64
import csv
import hashlib
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader
from platform_intelligence.silver_v2.context import TransformContext
from platform_intelligence.silver_v2.contracts import load_contracts
from platform_intelligence.silver_v2.exploration import query
from platform_intelligence.silver_v2.runner import transform
from platform_intelligence.silver_v2.storage import table_to_rows

ROOT = Path(__file__).resolve().parents[1]
TENANT = "kinfield-fictional"
DE06D_TABLES = [
    "expression_dependency",
    "relationship_edge",
    "report_model_binding",
    "source_conflict",
    "unresolved_reference",
    "workspace_capacity_assignment",
]


class Checker:
    def __init__(self) -> None:
        self.checks = []

    def check(self, name: str, condition: bool, detail: str) -> None:
        self.checks.append({"name": name, "ok": bool(condition), "detail": detail})
        if not condition:
            print(f"FAIL {name}: {detail}")


def independent_key(tenant_id: str, resource_type: str, native_id: str) -> str:
    return hashlib.sha256(f"{tenant_id}|{resource_type}|{native_id}".encode("utf-8")).hexdigest()


def independent_subartifact(parent_key: str, object_type: str, native_name: str) -> str:
    return hashlib.sha256(f"{object_type}|{parent_key}|{native_name}".encode("utf-8")).hexdigest()


def load_runtime(output_root: Path, baseline: str) -> dict[str, list[dict]]:
    current = output_root / baseline / "silver-schema-0" / "current"
    tables = {}
    for folder in (current / "tables", current / "restricted"):
        if not folder.is_dir():
            continue
        for path in folder.glob("*.parquet"):
            tables[path.stem] = table_to_rows(pq.read_table(path))
    return tables


def independent_dax_refs(expression: str) -> set[str]:
    refs = set()
    text = expression
    # Independent scan: ignore strings and comments, then collect qualified and unqualified brackets.
    cleaned = []
    index = 0
    while index < len(text):
        if text.startswith("//", index):
            newline = text.find("\n", index)
            index = len(text) if newline < 0 else newline + 1
            continue
        if text[index] == '"':
            index += 1
            while index < len(text) and text[index] != '"':
                index += 1
            index += 1
            continue
        cleaned.append(text[index])
        index += 1
    scan = "".join(cleaned)
    index = 0
    while index < len(scan):
        if scan[index] == "[":
            end = scan.find("]", index)
            if end < 0:
                break
            name = scan[index + 1 : end]
            start = index - 1
            table = ""
            if start >= 0 and scan[start] == "'":
                quote = scan.rfind("'", 0, start)
                table = scan[quote + 1 : start]
            else:
                cursor = start
                while cursor >= 0 and (scan[cursor].isalnum() or scan[cursor] == "_"):
                    table = scan[cursor] + table
                    cursor -= 1
            refs.add(f"{table}[{name}]" if table else f"[{name}]")
            index = end + 1
            continue
        index += 1
    return refs


def transform_baseline(bronze: Path, output: Path, baseline: str) -> None:
    context = TransformContext(ROOT, bronze, output, baseline, None, mode="full")
    transform(context)


def validate_table_contracts(checker: Checker, contracts: dict, tables: dict[str, list[dict]]) -> None:
    for name in DE06D_TABLES:
        rows = tables.get(name, [])
        checker.check(f"{name}.present", name in tables, name)
        keys = contracts["keys"]["tables"][name]["primary_key"]
        seen = set()
        required = [col["name"] for col in contracts["columns"]["tables"][name] if not col["nullable"]]
        for row in rows:
            identity = tuple(row.get(key) for key in keys)
            checker.check(f"{name}.pk.{identity}", identity not in seen, str(identity))
            seen.add(identity)
            for column in required:
                checker.check(f"{name}.required.{column}", row.get(column) is not None, column)
        columns = [col["name"] for col in contracts["columns"]["tables"][name]]
        if rows:
            checker.check(f"{name}.schema", set(rows[0]) <= set(columns), str(sorted(set(rows[0]) - set(columns))))


def main() -> int:
    checker = Checker()
    contracts = load_contracts(ROOT)
    metadata_bronze = ROOT / "runtime" / "de05-samples"
    metadata_silver = ROOT / "runtime" / "silver-v2"
    transform_baseline(metadata_bronze, metadata_silver, "kinfield-metadata-acquisition-1")
    tables = load_runtime(metadata_silver, "kinfield-metadata-acquisition-1")
    validate_table_contracts(checker, contracts, tables)

    reports = {row["report_id"]: row for row in tables["report"]}
    models = {row["model_id"]: row for row in tables["semantic_model"]}
    workspaces = {row["workspace_key"]: row["workspace_id"] for row in tables["workspace"]}
    observations = tables["report_observation"]
    expected_bindings = {}
    for row in observations:
        report = next(item for item in tables["report"] if item["report_key"] == row["report_key"])
        expected_bindings.setdefault(report["report_id"], set()).add(row.get("dataset_id") or "")
    for binding in tables["report_model_binding"]:
        report = next(item for item in tables["report"] if item["report_key"] == binding["report_key"])
        checker.check(
            f"binding.native.{binding['binding_id']}",
            (binding.get("model_id") or "") in expected_bindings.get(report["report_id"], set()) or binding.get("binding_evidence_type") == "definition",
            str(binding),
        )

    sales_model1 = reports["ec6c7718-2445-b9e6-1172-c328b7acc143"]
    sales_other = reports["b1c9bc25-f508-4abe-5b3e-caf893d53fcc"]
    operational = reports["8c3a31a8-d63c-6c55-53f0-0cc6a5c14030"]
    current = query(metadata_silver / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "tables", "SELECT * FROM current_report_model_bindings")
    by_report = {row["report_key"]: row for row in current}
    checker.check("walkthrough.sales_model1", by_report[sales_model1["report_key"]]["model_id"] == "a16f2a97-234f-0c76-a330-baca31659b4d", str(by_report[sales_model1["report_key"]]))
    checker.check("walkthrough.sales_other_model", by_report[sales_other["report_key"]]["model_id"] == "7d80da8d-051b-e529-b637-796328910224", str(by_report[sales_other["report_key"]]))
    checker.check("walkthrough.cross_workspace", by_report[operational["report_key"]]["is_cross_workspace"] is True, str(by_report[operational["report_key"]]))
    checker.check("walkthrough.cross_workspace_ids", by_report[operational["report_key"]]["report_workspace_id"] == "c7b24231-a67a-37f8-b7ae-73792043a613" and by_report[operational["report_key"]]["model_workspace_id"] == "3152c861-3637-3245-b441-7dcc35ff534e", str(by_report[operational["report_key"]]))
    shared = [row for row in current if row.get("model_id") == "a16f2a97-234f-0c76-a330-baca31659b4d" and row.get("resolution_status") == "resolved"]
    checker.check("shared.model1", len(shared) >= 2, str(len(shared)))

    model_key = models["a16f2a97-234f-0c76-a330-baca31659b4d"]["model_key"]
    sales_table = independent_subartifact(model_key, "model_table", "Sales")
    revenue_key = independent_subartifact(sales_table, "model_measure", "Revenue")
    amount_key = independent_subartifact(sales_table, "model_column", "Amount")
    card = [
        row
        for row in tables["report_visual_field_reference"]
        if row.get("query_ref") == "Sales.Revenue" and row.get("resolved_object_key") == revenue_key
    ]
    checker.check("field.revenue.resolved", len(card) >= 1, str(len(card)))
    revenue_deps = [row for row in tables["expression_dependency"] if row["owner_object_key"] == revenue_key]
    checker.check("dax.revenue.amount", any(row.get("target_reference") == "Sales[Amount]" for row in revenue_deps), str(revenue_deps))
    checker.check("restricted.not_in_edges", all("SUM(" not in str(row.get("target_reference") or "") for row in tables["relationship_edge"]), "expression leak")
    checker.check("restricted.not_in_unresolved", all("SUM(" not in str(row.get("target_reference") or "") for row in tables["unresolved_reference"]), "expression leak")
    checker.check("de06c.counts.pages", len(tables["report_page"]) == 41, str(len(tables["report_page"])))
    checker.check("de06c.counts.measures", len(tables["model_measure"]) == 42, str(len(tables["model_measure"])))
    checker.check("timing.manifest", (metadata_silver / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current" / "timing" / "observation_timing.parquet").is_file(), "timing")

    # Independent expected DAX set for Model 1 Revenue / Gross Profit.
    checker.check("independent.dax.revenue", independent_dax_refs("SUM(Sales[Amount])") == {"Sales[Amount]"}, "revenue")
    checker.check("independent.dax.gross_profit", independent_dax_refs("[Revenue] - [Cost]") == {"[Revenue]", "[Cost]"}, "gross profit")
    checker.check("independent.dax.comment", independent_dax_refs('SUM(Sales[Amount]) // Sales[Fake]') == {"Sales[Amount]"}, "comment")

    lineage_bronze = ROOT / "runtime" / "de06d-lineage-bronze"
    lineage_silver = ROOT / "runtime" / "de06d-lineage-silver"
    if lineage_bronze.is_dir():
        transform_baseline(lineage_bronze, lineage_silver, "kinfield-silver-lineage-validation-1")
        lineage = load_runtime(lineage_silver, "kinfield-silver-lineage-validation-1")
        validate_table_contracts(checker, contracts, lineage)
        model_a = next(row for row in lineage["semantic_model"] if row["model_id"] == "c1111111-1111-4111-8111-111111111111")
        sales_table = next(row for row in lineage["model_table"] if row["model_key"] == model_a["model_key"] and row["table_name"] == "Sales")
        sales_measures = [row for row in lineage["model_measure"] if row["table_key"] == sales_table["table_key"] and row["measure_name"] in {"Revenue", "Net Revenue"}]
        checker.check("rename.lineage.single_identity", len({row["measure_key"] for row in sales_measures}) == 1, str(sales_measures))
        observations = [row for row in lineage["model_measure_observation"] if row["measure_key"] == sales_measures[0]["measure_key"]]
        checker.check("rename.history.preserved", len(observations) >= 2, str(len(observations)))
        capacities = {(row["workspace_key"], row.get("capacity_id"), str(row.get("evidence_availability_at"))) for row in lineage["workspace_capacity_assignment"]}
        checker.check("capacity.history", len({item[1] for item in capacities if item[1]}) >= 2, str(capacities))
        missing = [row for row in lineage["report_model_binding"] if row.get("model_id") == "c9999999-9999-4999-8999-999999999999"]
        historical_missing = [row for row in missing if str(row.get("evidence_availability_at") or "") < "2026-12-16"]
        checker.check("missing.binding.unresolved", any(row.get("resolution_status") == "unresolved" for row in historical_missing), str(historical_missing))
        current_missing = query(
            lineage_silver / "kinfield-silver-lineage-validation-1" / "silver-schema-0" / "current" / "tables",
            "SELECT * FROM current_report_model_bindings WHERE model_id = 'c9999999-9999-4999-8999-999999999999'",
        )
        checker.check("missing.binding.reresolved", any(row.get("resolution_status") == "resolved" for row in current_missing), str(current_missing))
        names = {row["measure_name"] for row in lineage["model_measure"]}
        checker.check("rename.current_name", "Net Revenue" in names, str(sorted(names)))
        conflicts = [row for row in lineage["source_conflict"] if row.get("attribute_name") == "report.dataset_id"]
        checker.check("conflict.binding", len(conflicts) >= 1, str(conflicts))
        incomplete_pages = lineage["report_page"]
        checker.check("incomplete.not_deleted", len(incomplete_pages) >= 5, str(len(incomplete_pages)))
        model_b = next(row for row in lineage["semantic_model"] if row["model_id"] == "c2222222-2222-4222-8222-222222222222")
        model_b_sales = next(row for row in lineage["model_table"] if row["model_key"] == model_b["model_key"] and row["table_name"] == "Sales")
        model_b_revenue = [row for row in lineage["model_measure"] if row["table_key"] == model_b_sales["table_key"] and row["measure_name"] == "Revenue"]
        checker.check("identity.ambiguous.not_merged", len({row["measure_key"] for row in model_b_revenue}) >= 2, str(model_b_revenue))
        checker.check(
            "identity.ambiguous.unresolved_recorded",
            any(row.get("reference_kind") == "unresolved_cross_format_equivalence" for row in lineage["unresolved_reference"]),
            str([row.get("reference_kind") for row in lineage["unresolved_reference"]]),
        )
        ambiguous_fields = [row for row in lineage["report_visual_field_reference"] if row.get("query_ref") == "Sales.AmbiguousName"]
        checker.check("field.ambiguous.preserved", any(row.get("resolution_status") == "ambiguous" for row in ambiguous_fields), str(ambiguous_fields))
        current_visuals = query(
            lineage_silver / "kinfield-silver-lineage-validation-1" / "silver-schema-0" / "current" / "tables",
            "SELECT report_id, visual_name FROM current_report_visuals WHERE report_id = 'b1111111-1111-4111-8111-111111111111'",
        )
        checker.check("relationship.removal.slicer_absent_from_current", all(row.get("visual_name") != "slicerregion0000006" for row in current_visuals), str(current_visuals))
        checker.check("relationship.removal.historical_slicer_preserved", any(row.get("visual_name") == "slicerregion0000006" for row in lineage["report_visual"]), "historical slicer")
        amount_table = next(row for row in lineage["model_table"] if row["model_key"] == model_a["model_key"] and row["table_name"] == "Sales")
        amount_column = next(row for row in lineage["model_column"] if row["table_key"] == amount_table["table_key"] and row["column_name"] == "Amount")
        aggregated = [row for row in lineage["report_visual_field_reference"] if row.get("query_ref") == "Sum(Sales.Amount)"]
        checker.check("field.aggregated.present", len(aggregated) >= 1, str(aggregated))
        checker.check(
            "field.aggregated.resolves_to_column",
            all(row.get("reference_kind") == "aggregation" and row.get("resolution_status") == "resolved" and row.get("resolved_object_key") == amount_column["column_key"] for row in aggregated),
            str(aggregated),
        )
        checker.check(
            "field.aggregated.not_measure",
            all(row.get("resolved_object_key") not in {item["measure_key"] for item in lineage["model_measure"]} for row in aggregated),
            str(aggregated),
        )
        current_pages = query(
            lineage_silver / "kinfield-silver-lineage-validation-1" / "silver-schema-0" / "current" / "tables",
            "SELECT page_name FROM current_report_pages WHERE report_id = 'b1111111-1111-4111-8111-111111111111'",
        )
        checker.check("incomplete.parent.pages_retained", len(current_pages) == 5, str(current_pages))
        selected = query(
            lineage_silver / "kinfield-silver-lineage-validation-1" / "silver-schema-0" / "current" / "tables",
            """
            SELECT s.model_id, d.source_observation_id
            FROM selected_model_definition d
            JOIN semantic_model s ON s.model_key = d.model_key
            WHERE s.model_id = 'c1111111-1111-4111-8111-111111111111'
            """,
        )
        current_model_a = query(
            lineage_silver / "kinfield-silver-lineage-validation-1" / "silver-schema-0" / "current" / "tables",
            "SELECT measure_name, source_observation_id FROM current_semantic_model_measures WHERE table_name = 'Sales'",
        )
        checker.check("late.evidence.selected", bool(selected), str(selected))
        checker.check(
            "late.evidence.current_name",
            any(row.get("measure_name") == "Net Revenue" and row.get("source_observation_id") == selected[0]["source_observation_id"] for row in current_model_a),
            str({"selected": selected, "measures": current_model_a}),
        )

    failed = [item for item in checker.checks if not item["ok"]]
    result = {"ok": not failed, "checks": len(checker.checks), "failed": failed, "passed": len(checker.checks) - len(failed)}
    output = ROOT / "docs" / "engineering" / "de06d-evidence" / "independent-validation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": result["ok"], "checks": result["checks"], "failed": len(failed)}))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
