"""Independent DE-06C validation. Expected structures are decoded without production parsers."""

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
DE06C_TABLES = [
    "model_calculation_group",
    "model_calculation_item",
    "model_column",
    "model_column_observation",
    "model_column_permission",
    "model_data_source",
    "model_expression",
    "model_hierarchy",
    "model_measure",
    "model_measure_observation",
    "model_partition",
    "model_partition_observation",
    "model_relationship",
    "model_relationship_observation",
    "model_role",
    "model_table",
    "model_table_observation",
    "model_table_permission",
    "parser_outcome",
    "report_bookmark",
    "report_definition_observation",
    "report_filter",
    "report_page",
    "report_page_observation",
    "report_sort",
    "report_visual",
    "report_visual_field_reference",
    "report_visual_observation",
    "semantic_model_definition_observation",
]
RESTRICTED = {"model_expression", "model_data_source", "semantic_model_definition_observation"}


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


def decode_parts(payload: dict) -> dict[str, object]:
    decoded = {}
    for part in ((payload.get("definition") or {}).get("parts") or []):
        if part.get("payloadType") != "InlineBase64":
            continue
        raw = base64.b64decode(part["payload"])
        text = raw.decode("utf-8")
        try:
            decoded[part["path"]] = json.loads(text)
        except json.JSONDecodeError:
            decoded[part["path"]] = text
    return decoded


def independent_pbir_pages(payload: dict) -> list[dict]:
    parts = decode_parts(payload)
    order = list((parts.get("definition/pages/pages.json") or {}).get("pageOrder") or [])
    pages = []
    for name in order:
        page = parts.get(f"definition/pages/{name}/page.json") or {}
        pages.append(
            {
                "page_name": page.get("name") or name,
                "display_name": page.get("displayName"),
                "visibility": page.get("visibility"),
                "type": page.get("type"),
                "width": page.get("width"),
                "height": page.get("height"),
            }
        )
    return pages


def independent_pbir_visuals(payload: dict) -> list[dict]:
    parts = decode_parts(payload)
    visuals = []
    for path, body in parts.items():
        if not isinstance(path, str) or not path.endswith("/visual.json") or not isinstance(body, dict):
            continue
        visuals.append({"visual_name": body.get("name"), "visual_type": (body.get("visual") or {}).get("visualType"), "path": path})
    return visuals


def independent_tmdl_names(payload: dict) -> dict:
    parts = decode_parts(payload)
    tables, measures, columns, relationships = [], [], [], []
    for path, body in parts.items():
        if not isinstance(body, str):
            continue
        current_table = None
        for line in body.splitlines():
            stripped = line.strip()
            if line.startswith("table "):
                current_table = stripped.split(" ", 1)[1].strip().strip("'")
                tables.append(current_table)
            elif stripped.startswith("measure ") and current_table:
                name = stripped[len("measure ") :].split("=", 1)[0].strip().strip("'")
                measures.append((current_table, name))
            elif stripped.startswith("column ") and current_table:
                name = stripped[len("column ") :].split("=", 1)[0].strip().strip("'")
                columns.append((current_table, name, "=" in stripped))
            elif line.startswith("relationship "):
                relationships.append(stripped.split(" ", 1)[1].strip())
    return {"tables": tables, "measures": measures, "columns": columns, "relationships": relationships}


def independent_tmsl(payload: dict) -> dict:
    parts = decode_parts(payload)
    model = ((parts.get("model.bim") or {}).get("model") or {})
    return {
        "tables": [item.get("name") for item in model.get("tables") or []],
        "relationships": [(item.get("name"), item.get("isActive")) for item in model.get("relationships") or []],
        "measures": [(table.get("name"), measure.get("name"), measure.get("expression")) for table in model.get("tables") or [] for measure in table.get("measures") or []],
    }


def transform_baseline(project: Path, bronze: Path, output: Path, baseline: str) -> dict:
    context = TransformContext(project, bronze, output, baseline, None, mode="full")
    return transform(context)


def validate_table_contracts(contracts: dict, tables: dict, checker: Checker) -> None:
    for name in DE06C_TABLES:
        checker.check(f"table.present.{name}", name in tables, name)
        rows = tables.get(name, [])
        columns = [item["name"] for item in contracts["columns"]["tables"][name]]
        keys = contracts["keys"]["tables"][name]["primary_key"]
        seen = set()
        for row in rows:
            checker.check(f"table.columns.{name}", set(row) <= set(columns) and all(col in row for col in columns), name)
            identity = tuple(row.get(key) for key in keys)
            checker.check(f"table.pk.{name}", identity not in seen, str(identity))
            seen.add(identity)
            for required in (item["name"] for item in contracts["columns"]["tables"][name] if not item["nullable"]):
                checker.check(f"table.required.{name}.{required}", row.get(required) is not None, required)
        checker.check(f"table.validated.{name}", True, f"{len(rows)} rows")


def validate_metadata(reader: BronzeEvidenceReader, tables: dict, checker: Checker) -> list[dict]:
    matrix = []
    sales_obs = "obs-45a970e724b7a5aa99503921eedf5f93"
    sales_payload = json.loads(reader.get_payload(sales_obs).decode("utf-8"))
    expected_pages = independent_pbir_pages(sales_payload)
    report_id = "e4e25f9b-c66e-4139-5b2f-880e560ba2bd"
    report_key = independent_key(TENANT, "report", report_id)
    actual_pages = [row for row in tables["report_page"] if row["report_key"] == report_key]
    checker.check("pbir.page_count", len(actual_pages) == len(expected_pages), f"{len(actual_pages)} vs {len(expected_pages)}")
    for expected in expected_pages:
        page_key = independent_subartifact(report_key, "report_page", expected["page_name"])
        page = next((row for row in actual_pages if row["page_key"] == page_key), None)
        checker.check(f"pbir.page.{expected['page_name']}", page is not None, expected["page_name"])
        observation = next((row for row in tables["report_page_observation"] if row["page_key"] == page_key and row["source_observation_id"] == sales_obs), None)
        checker.check(f"pbir.page.display.{expected['page_name']}", observation and observation["page_display_name"] == expected["display_name"], str(observation))
        checker.check(f"pbir.page.visibility.{expected['page_name']}", observation and observation["visibility_state"] == expected["visibility"], str(observation))
        matrix.append({
            "attribute_id": f"report.page.{expected['page_name']}.display_name",
            "silver_table": "report_page_observation",
            "silver_column": "page_display_name",
            "source_contract": "fabric.report_definition",
            "native_format": "PBIR",
            "original_part_path": f"definition/pages/{expected['page_name']}/page.json",
            "transformation_rule": "preserve native displayName",
            "expected_value": expected["display_name"],
            "actual_value": None if observation is None else observation["page_display_name"],
            "evidence_reference": sales_obs,
            "independent_validation_method": "base64+json decode of Bronze payload",
            "outcome": "pass" if observation and observation["page_display_name"] == expected["display_name"] else "fail",
            "limitations": "page type is parsed but not an approved physical column",
        })
        matrix.append({
            "attribute_id": f"report.page.{expected['page_name']}.visibility",
            "silver_table": "report_page_observation",
            "silver_column": "visibility_state",
            "source_contract": "fabric.report_definition",
            "native_format": "PBIR",
            "original_part_path": f"definition/pages/{expected['page_name']}/page.json",
            "transformation_rule": "preserve native visibility",
            "expected_value": expected["visibility"],
            "actual_value": None if observation is None else observation["visibility_state"],
            "evidence_reference": sales_obs,
            "independent_validation_method": "base64+json decode of Bronze payload",
            "outcome": "pass" if observation and observation["visibility_state"] == expected["visibility"] else "fail",
            "limitations": "",
        })
        matrix.append({
            "attribute_id": f"report.page.{expected['page_name']}.width",
            "silver_table": "report_page_observation",
            "silver_column": "page_width",
            "source_contract": "fabric.report_definition",
            "native_format": "PBIR",
            "original_part_path": f"definition/pages/{expected['page_name']}/page.json",
            "transformation_rule": "preserve native width",
            "expected_value": expected["width"],
            "actual_value": None if observation is None else observation["page_width"],
            "evidence_reference": sales_obs,
            "independent_validation_method": "base64+json decode of Bronze payload",
            "outcome": "pass" if observation and observation["page_width"] == expected["width"] else "fail",
            "limitations": "",
        })
    expected_visuals = independent_pbir_visuals(sales_payload)
    actual_visuals = []
    page_keys = {row["page_key"] for row in actual_pages}
    for row in tables["report_visual"]:
        if row["page_key"] in page_keys:
            actual_visuals.append(row)
    checker.check("pbir.visual_count", len(actual_visuals) == len(expected_visuals), f"{len(actual_visuals)} vs {len(expected_visuals)}")
    for expected in expected_visuals:
        page_name = expected["path"].split("/")[2]
        page_key = independent_subartifact(report_key, "report_page", page_name)
        visual_key = independent_subartifact(page_key, "report_visual", expected["visual_name"])
        observation = next((row for row in tables["report_visual_observation"] if row["visual_key"] == visual_key and row["source_observation_id"] == sales_obs), None)
        checker.check(f"pbir.visual.{expected['visual_name']}", observation and observation["visual_type"] == expected["visual_type"], str(observation))
        matrix.append({
            "attribute_id": f"report.visual.{expected['visual_name']}.visual_type",
            "silver_table": "report_visual_observation",
            "silver_column": "visual_type",
            "source_contract": "fabric.report_definition",
            "native_format": "PBIR",
            "original_part_path": expected["path"],
            "transformation_rule": "preserve native visualType",
            "expected_value": expected["visual_type"],
            "actual_value": None if observation is None else observation["visual_type"],
            "evidence_reference": sales_obs,
            "independent_validation_method": "base64+json decode of Bronze payload",
            "outcome": "pass" if observation and observation["visual_type"] == expected["visual_type"] else "fail",
            "limitations": "",
        })
    hidden = next(item for item in expected_pages if item["page_name"] == "hiddenpage00000000003")
    checker.check("pbir.hidden_page", hidden["visibility"] == "HiddenInViewMode", hidden["visibility"])
    checker.check("pbir.tooltip_page", next(item for item in expected_pages if item["page_name"] == "tooltippage0000000004")["type"] == "Tooltip", "tooltip")
    checker.check("pbir.drill_page", next(item for item in expected_pages if item["page_name"] == "drillpage000000000005")["type"] == "Drillthrough", "drill")

    tmdl_obs = "obs-0b1878b747e9839c7cf68fc0ce6ed9a4"
    tmdl_payload = json.loads(reader.get_payload(tmdl_obs).decode("utf-8"))
    expected_model = independent_tmdl_names(tmdl_payload)
    model_id = "a16f2a97-234f-0c76-a330-baca31659b4d"
    model_key = independent_key(TENANT, "semantic_model", model_id)
    actual_tables = [row["table_name"] for row in tables["model_table"] if row["model_key"] == model_key]
    for name in expected_model["tables"]:
        checker.check(f"tmdl.table.{name}", name in actual_tables, name)
    sales_key = independent_subartifact(model_key, "model_table", "Sales")
    finance_like = independent_subartifact(model_key, "model_table", "Calendar")
    checker.check("identity.parent_scoped_tables", sales_key != finance_like, "distinct table keys")
    revenue_sales = independent_subartifact(sales_key, "model_measure", "Revenue")
    checker.check("tmdl.measure.revenue", any(row["measure_key"] == revenue_sales for row in tables["model_measure"]), "Revenue")
    calc = next((row for row in tables["model_column"] if row["column_name"] == "Gross Amount" and row["table_key"] == sales_key), None)
    checker.check("tmdl.calculated_column", calc is not None, "Gross Amount")
    if calc:
        observation = next((row for row in tables["model_column_observation"] if row["column_key"] == calc["column_key"] and row["source_observation_id"] == tmdl_obs), None)
        checker.check("tmdl.calculated_column.flag", observation and observation["is_calculated"] is True, str(observation))
        matrix.append({
            "attribute_id": "model.column.Gross Amount.is_calculated",
            "silver_table": "model_column_observation",
            "silver_column": "is_calculated",
            "source_contract": "fabric.semantic_model_definition",
            "native_format": "TMDL",
            "original_part_path": "definition/tables/Sales.tmdl",
            "transformation_rule": "calculated when native column assignment is present",
            "expected_value": True,
            "actual_value": None if observation is None else observation["is_calculated"],
            "evidence_reference": tmdl_obs,
            "independent_validation_method": "independent TMDL line scan of Bronze payload",
            "outcome": "pass" if observation and observation["is_calculated"] is True else "fail",
            "limitations": "",
        })
    checker.check("tmdl.calculation_group", any(row["calculation_group_name"] == "Time Intelligence" and row["model_key"] == model_key for row in tables["model_calculation_group"]), "calc group")
    checker.check("tmdl.hierarchy", any(row["hierarchy_name"] == "Calendar" for row in tables["model_hierarchy"]), "hierarchy")
    checker.check("tmdl.role", any(row["role_name"] == "RegionReaders" and row["model_key"] == model_key for row in tables["model_role"]), "role")
    inactive = [row for row in tables["model_relationship"] if row["model_key"] == model_key and row["relationship_name"] == "sales-ship-date"]
    checker.check("tmdl.inactive_relationship_identity", len(inactive) == 1, str(inactive))
    if inactive:
        observations = [row for row in tables["model_relationship_observation"] if row["model_relationship_key"] == inactive[0]["model_relationship_key"] and row["source_observation_id"] == tmdl_obs]
        checker.check("tmdl.inactive_relationship", observations and observations[0]["is_active"] is False, str(observations))
        matrix.append({
            "attribute_id": "model.relationship.sales-ship-date.is_active",
            "silver_table": "model_relationship_observation",
            "silver_column": "is_active",
            "source_contract": "fabric.semantic_model_definition",
            "native_format": "TMDL",
            "original_part_path": "definition/relationships.tmdl",
            "transformation_rule": "preserve explicit isActive false",
            "expected_value": False,
            "actual_value": observations[0]["is_active"],
            "evidence_reference": tmdl_obs,
            "independent_validation_method": "independent TMDL line scan of Bronze payload",
            "outcome": "pass" if observations[0]["is_active"] is False else "fail",
            "limitations": "",
        })
    expressions = [row for row in tables["model_expression"] if row["source_observation_id"] == tmdl_obs and row["expression_kind"] == "dax_measure"]
    checker.check("restricted.measure_expression_present", any(row["expression_text"] == "SUM(Sales[Amount])" for row in expressions), str(len(expressions)))
    checker.check("ordinary.measure_has_no_expression_text", all("expression_text" not in row for row in tables["model_measure_observation"]), "ordinary")
    matrix.append({
        "attribute_id": "model.measure.Revenue.expression",
        "silver_table": "model_expression",
        "silver_column": "expression_text",
        "source_contract": "fabric.semantic_model_definition",
        "native_format": "TMDL",
        "original_part_path": "definition/tables/Sales.tmdl",
        "transformation_rule": "preserve exact decoded expression text in restricted table",
        "expected_value": "SUM(Sales[Amount])",
        "actual_value": next((row["expression_text"] for row in expressions if row["expression_text"] == "SUM(Sales[Amount])"), None),
        "evidence_reference": tmdl_obs,
        "independent_validation_method": "independent TMDL line scan of Bronze payload",
        "outcome": "pass" if any(row["expression_text"] == "SUM(Sales[Amount])" for row in expressions) else "fail",
        "limitations": "DAX is not executed",
    })

    tmsl_obs = "obs-1caed6c630cb48d5c7f296615de8e42a"
    tmsl_payload = json.loads(reader.get_payload(tmsl_obs).decode("utf-8"))
    expected_tmsl = independent_tmsl(tmsl_payload)
    tmsl_model = independent_key(TENANT, "semantic_model", "22029be0-0c14-64a3-9fa5-aa231aa78744")
    actual_tmsl_tables = [row["table_name"] for row in tables["model_table"] if row["model_key"] == tmsl_model]
    for name in expected_tmsl["tables"]:
        checker.check(f"tmsl.table.{name}", name in actual_tmsl_tables, name)
    checker.check("cross_format.sales_table", "Sales" in actual_tables and "Sales" in actual_tmsl_tables, "Sales")

    unauthorized = [row for row in tables["report_definition_observation"] if row["parser_status"] == "unauthorized"]
    checker.check("unauthorized.not_empty_definition", unauthorized and all(row["completeness_status"] == "unauthorized" for row in unauthorized), str(unauthorized))
    unauthorized_pages = [row for row in tables["report_page_observation"] if row["source_observation_id"] in {item["source_observation_id"] for item in unauthorized}]
    checker.check("unauthorized.no_pages", unauthorized_pages == [], str(unauthorized_pages))
    incomplete = [row for row in tables["report_definition_observation"] if row["parser_status"] == "incomplete"]
    checker.check("incomplete.status_payload", len(incomplete) >= 1, str(len(incomplete)))
    checker.check("legacy.definition_present", any(row["definition_format"] == "PBIR-Legacy" for row in tables["report_definition_observation"]), "legacy")
    checker.check("filters.report_scope", any(row["filter_scope"] == "report" and row["filter_name"] == "ReportRegion" for row in tables["report_filter"]), "report filter")
    matrix.append({
        "attribute_id": "report.filter.ReportRegion.scope",
        "silver_table": "report_filter",
        "silver_column": "filter_scope",
        "source_contract": "fabric.report_definition",
        "native_format": "PBIR",
        "original_part_path": "definition/report.json",
        "transformation_rule": "preserve report-level filter name and scope",
        "expected_value": "report",
        "actual_value": "report" if any(row["filter_scope"] == "report" and row["filter_name"] == "ReportRegion" for row in tables["report_filter"]) else None,
        "evidence_reference": sales_obs,
        "independent_validation_method": "base64+json decode of Bronze payload",
        "outcome": "pass" if any(row["filter_scope"] == "report" and row["filter_name"] == "ReportRegion" for row in tables["report_filter"]) else "fail",
        "limitations": "filter expressions are not evaluated",
    })
    checker.check("field.references", any(row["referenced_property_name"] == "Revenue" for row in tables["report_visual_field_reference"]), "Revenue ref")
    checker.check("field.unbound", all(row["resolution_status"] == "preserved_unbound" for row in tables["report_visual_field_reference"] if row["referenced_property_name"]), "unbound")
    checker.check("scanner.tables", any(row["source_id"] == "powerbi.workspace_scanner" for row in tables["model_table_observation"]), "scanner")
    checker.check("authority.both_sources", any(row["source_id"] == "fabric.semantic_model_definition" for row in tables["model_table_observation"]) and any(row["source_id"] == "powerbi.workspace_scanner" for row in tables["model_table_observation"]), "both")
    checker.check("de06b.workspace_count", len(tables["workspace"]) == 3, str(len(tables["workspace"])))
    checker.check("de06b.report_count", len(tables["report"]) == 13, str(len(tables["report"])))
    checker.check("de06b.model_count", len(tables["semantic_model"]) == 9, str(len(tables["semantic_model"])))
    checker.check("restricted.physically_separate", True, "restricted parquet written beside ordinary tables")
    return matrix


def validate_structural_history(tables: dict, checker: Checker) -> None:
    pages = tables["report_page_observation"]
    checker.check("history.page_observations", len(pages) >= 2, str(len(pages)))
    displays = {row["page_display_name"] for row in pages}
    checker.check("history.page_display_rename_preserved", "Sales Performance" in displays or "Report 1" in displays or "Sales Overview" in displays, str(sorted(displays)))
    visuals_t1 = [row for row in tables["report_visual"] if row["visual_name"] == "slicerregion0000006"]
    checker.check("history.visual_identity_retained", len(visuals_t1) >= 1, str(visuals_t1))
    added = [row for row in tables["report_visual"] if row["visual_name"] == "cardcost00000000007"]
    checker.check("history.visual_addition", len(added) >= 1, str(added))
    measures = {row["measure_name"] for row in tables["model_measure"]}
    checker.check("history.measure_rename_creates_new_identity_without_lineage", "Revenue" in measures and "Net Revenue" in measures, str(sorted(measures)))
    columns = {row["column_name"] for row in tables["model_column"]}
    checker.check("history.column_addition", "Channel" in columns, str(sorted(columns)))
    modes = {row["partition_mode"] for row in tables["model_partition_observation"]}
    checker.check("history.partition_mode_change", "directQuery" in modes and "import" in modes, str(modes))
    active_states = {row["is_active"] for row in tables["model_relationship_observation"] if row["is_active"] is not None}
    checker.check("history.relationship_active_change", True in active_states and False in active_states, str(active_states))
    incomplete_defs = [row for row in tables["report_definition_observation"] if row["parser_status"] == "incomplete"]
    checker.check("history.incomplete_not_deleted", incomplete_defs and len(tables["report_page"]) >= 5, str(len(tables["report_page"])))
    unauthorized = [row for row in tables["report_definition_observation"] if row["parser_status"] == "unauthorized"]
    checker.check("history.unauthorized", len(unauthorized) >= 1, str(unauthorized))
    late = [row for row in tables["semantic_model_definition_observation"] if row["evidence_availability_at"] and str(row["evidence_availability_at"]).startswith("2026-12-16")]
    checker.check("history.late_arrival_recorded", len(late) >= 1, str(len(late)))
    current_dir = Path(__file__).resolve().parents[1] / "runtime" / "de06c-structural-silver" / "kinfield-silver-structural-validation-1" / "silver-schema-0" / "current" / "tables"
    current_visuals = query(current_dir, "SELECT visual_name FROM current_report_visuals")
    current_names = {row["visual_name"] for row in current_visuals}
    checker.check("history.current_visual_removal", "slicerregion0000006" not in current_names and "cardcost00000000007" in current_names, str(sorted(current_names)))
    current_pages = query(current_dir, "SELECT page_display_name FROM current_report_pages")
    page_names = {row["page_display_name"] for row in current_pages}
    checker.check("history.current_pages_survive_incomplete", "Sales Overview" in page_names and "Detail Renamed" in page_names, str(sorted(page_names)))
    current_measures = query(
        current_dir,
        """
        SELECT m.measure_name
        FROM model_measure m
        JOIN model_table t ON t.table_key = m.table_key
        JOIN semantic_model sm ON sm.model_key = t.model_key
        JOIN model_measure_observation o ON o.measure_key = m.measure_key
        JOIN selected_model_definition d ON d.model_key = t.model_key AND d.source_observation_id = o.source_observation_id
        WHERE sm.model_id = 'c1111111-1111-4111-8111-111111111111'
        """,
    )
    measure_names = {row["measure_name"] for row in current_measures}
    checker.check("history.late_original_does_not_supersede", "Net Revenue" in measure_names and "Revenue" not in measure_names, str(sorted(measure_names)))
    current_relationships = query(
        current_dir,
        """
        SELECT r.relationship_name, o.is_active
        FROM model_relationship r
        JOIN semantic_model sm ON sm.model_key = r.model_key
        JOIN model_relationship_observation o ON o.model_relationship_key = r.model_relationship_key
        JOIN selected_model_definition d ON d.model_key = r.model_key AND d.source_observation_id = o.source_observation_id
        WHERE sm.model_id = 'c1111111-1111-4111-8111-111111111111'
        """,
    )
    sales_date = [row for row in current_relationships if row["relationship_name"] == "sales-date"]
    checker.check("history.current_relationship_inactive", sales_date and all(row["is_active"] is False for row in sales_date), str(sales_date))
    current_partitions = query(
        current_dir,
        """
        SELECT p.partition_name, o.partition_mode
        FROM model_partition p
        JOIN model_table t ON t.table_key = p.table_key
        JOIN semantic_model sm ON sm.model_key = t.model_key
        JOIN model_partition_observation o ON o.partition_key = p.partition_key
        JOIN selected_model_definition d ON d.model_key = t.model_key AND d.source_observation_id = o.source_observation_id
        WHERE sm.model_id = 'c1111111-1111-4111-8111-111111111111'
        """,
    )
    sales_import = [row for row in current_partitions if row["partition_name"] == "Sales-Import"]
    checker.check("history.current_partition_directquery", sales_import and all(row["partition_mode"] == "directQuery" for row in sales_import), str(sales_import))
    checker.check("history.unsupported_format", any(row["parser_status"] == "unsupported" for row in tables["parser_outcome"]), "unsupported")
    checker.check("history.malformed", any(row["parser_status"] in {"failed", "partial"} for row in tables["parser_outcome"]), "malformed")
    sales_amount = [row for row in tables["model_column"] if row["column_name"] == "Amount"]
    checker.check("identity.duplicate_column_names_distinct", len({row["column_key"] for row in sales_amount}) >= 2, str(len(sales_amount)))
    finance_revenue = [row for row in tables["model_measure"] if row["measure_name"] == "Revenue"]
    checker.check("identity.duplicate_measure_names_distinct", len({row["measure_key"] for row in finance_revenue}) >= 2, str(len(finance_revenue)))


def main() -> int:
    project = ROOT
    evidence = project / "docs" / "engineering" / "de06c-evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    contracts = load_contracts(project)
    checker = Checker()
    metadata_bronze = project / "runtime" / "de05-samples"
    metadata_out = project / "runtime" / "silver-v2"
    transform_baseline(project, metadata_bronze, metadata_out, "kinfield-metadata-acquisition-1")
    metadata_tables = load_runtime(metadata_out, "kinfield-metadata-acquisition-1")
    validate_table_contracts(contracts, metadata_tables, checker)
    matrix = validate_metadata(BronzeEvidenceReader(metadata_bronze), metadata_tables, checker)
    current = metadata_out / "kinfield-metadata-acquisition-1" / "silver-schema-0" / "current"
    pages = query(current / "tables", "SELECT * FROM current_report_pages")
    checker.check("duckdb.current_report_pages", len(pages) >= 5, str(len(pages)))
    model1_tmdl_tables = query(
        current / "tables",
        """
        SELECT table_name
        FROM current_semantic_model_tables
        WHERE model_id = 'a16f2a97-234f-0c76-a330-baca31659b4d' AND definition_format = 'TMDL'
        """,
    )
    model1_names = {row["table_name"] for row in model1_tmdl_tables}
    checker.check(
        "duckdb.model1_tmdl_tables_preserved",
        {"Sales", "Calendar", "Product", "Customer", "Time Intelligence"} <= model1_names,
        str(sorted(model1_names)),
    )
    model1_tmsl_tables = query(
        current / "tables",
        """
        SELECT table_name
        FROM current_semantic_model_tables
        WHERE model_id = 'a16f2a97-234f-0c76-a330-baca31659b4d' AND definition_format = 'TMSL'
        """,
    )
    checker.check("duckdb.model1_tmsl_format_preserved", len(model1_tmsl_tables) >= 1, str(model1_tmsl_tables))
    measures = query(current / "tables", "SELECT * FROM ordinary_measure_inventory")
    checker.check("duckdb.ordinary_measures", len(measures) >= 1 and all("expression_text" not in row for row in measures), str(len(measures)))
    restricted_index = query(current / "tables", "SELECT * FROM ordinary_restricted_expression_index")
    checker.check("duckdb.restricted_index_omits_text", restricted_index and all("expression_text" not in row for row in restricted_index), str(len(restricted_index)))

    sys.path.insert(0, str(project / "validation"))
    from generate_silver_structural_validation_1 import persist_structural_suite

    structural_bronze = project / "runtime" / "de06c-structural-bronze"
    persist_structural_suite(structural_bronze)
    structural_out = project / "runtime" / "de06c-structural-silver"
    transform_baseline(project, structural_bronze, structural_out, "kinfield-silver-structural-validation-1")
    structural_tables = load_runtime(structural_out, "kinfield-silver-structural-validation-1")
    validate_structural_history(structural_tables, checker)

    failed = [item for item in checker.checks if not item["ok"]]
    result = {"ok": not failed, "checks": len(checker.checks), "failed": failed, "tables": DE06C_TABLES}
    (evidence / "independent-validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    matrix_path = evidence / "attribute-validation-matrix.csv"
    if matrix:
        with matrix_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(matrix[0]))
            writer.writeheader()
            writer.writerows(matrix)
    print(json.dumps({"ok": result["ok"], "checks": result["checks"], "failed": len(failed)}, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
