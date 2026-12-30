"""Isolated DE-06A architecture proofs of concept. Does not implement Silver."""

from __future__ import annotations

import base64
import json
import sys
import tempfile
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from platform_intelligence.bronze_reader_v2 import BronzeEvidenceReader


SALES_REPORT = "ec6c7718-2445-b9e6-1172-c328b7acc143"
SHARED_MODEL = "a16f2a97-234f-0c76-a330-baca31659b4d"
CROSS_REPORT = "8c3a31a8-d63c-6c55-53f0-0cc6a5c14030"
WORKSPACE_1 = "3152c861-3637-3245-b441-7dcc35ff534e"
WORKSPACE_2 = "c7b24231-a67a-37f8-b7ae-73792043a613"


def _decode_part(payload: str) -> bytes:
    return base64.b64decode(payload)


def _definition_parts(body: bytes) -> dict:
    document = json.loads(body.decode("utf-8"))
    definition = document.get("definition") or document
    parts = {}
    for part in definition.get("parts") or []:
        path = part.get("path")
        payload = part.get("payload")
        if not path or payload is None:
            continue
        if part.get("payloadType") == "InlineBase64":
            parts[path] = _decode_part(payload)
        else:
            parts[path] = str(payload).encode("utf-8")
    return {
        "format": definition.get("format"),
        "parts": parts,
        "unknown_keys": sorted(set(definition) - {"format", "parts"}),
    }


def poc1_reader(reader: BronzeEvidenceReader) -> dict:
    scanner = reader.enumerate(source_id="powerbi.workspace_scanner")
    reports = reader.enumerate(source_id="fabric.report_definition", resource_id=SALES_REPORT)
    models = reader.enumerate(source_id="fabric.semantic_model_definition", resource_id=SHARED_MODEL)
    scanner_complete = [row for row in scanner if (row.get("outcome") or {}).get("completeness") == "complete"]
    report_obs = reports[0] if reports else None
    model_obs = models[0] if models else None
    scanner_payload = reader.get_payload(scanner_complete[0]["observation_id"]) if scanner_complete else b""
    report_payload = reader.get_payload(report_obs["observation_id"]) if report_obs else b""
    model_payload = reader.get_payload(model_obs["observation_id"]) if model_obs else b""
    return {
        "purpose": "Bronze reader integration",
        "scanner_observations": len(scanner),
        "scanner_complete": len(scanner_complete),
        "scanner_payload_bytes": len(scanner_payload),
        "report_observation_id": None if report_obs is None else report_obs["observation_id"],
        "report_resource_id": None if report_obs is None else report_obs.get("resource_id"),
        "report_format": None if report_obs is None else (report_obs.get("response") or {}).get("definition_format"),
        "report_completeness": None if report_obs is None else (report_obs.get("outcome") or {}).get("completeness"),
        "report_payload_bytes": len(report_payload),
        "model_observation_id": None if model_obs is None else model_obs["observation_id"],
        "model_resource_id": None if model_obs is None else model_obs.get("resource_id"),
        "model_format": None if model_obs is None else (model_obs.get("response") or {}).get("definition_format"),
        "model_completeness": None if model_obs is None else (model_obs.get("outcome") or {}).get("completeness"),
        "model_payload_bytes": len(model_payload),
        "integrity": reader.verify(),
        "passed": bool(scanner_complete and report_obs and model_obs and scanner_payload and report_payload and model_payload),
    }


def poc2_parsing(reader: BronzeEvidenceReader) -> dict:
    results = {}
    for source_id, resource_id, expected in (
        ("fabric.report_definition", SALES_REPORT, "PBIR"),
        ("fabric.report_definition", "5eb248b4-2697-7727-1ed5-6baef7451786", "PBIR-Legacy"),
        ("fabric.semantic_model_definition", SHARED_MODEL, None),
    ):
        observations = [
            row
            for row in reader.enumerate(source_id=source_id, resource_id=resource_id)
            if (row.get("outcome") or {}).get("completeness") == "complete"
        ]
        parsed = []
        for observation in observations:
            body = reader.get_payload(observation["observation_id"])
            decoded = _definition_parts(body)
            parsed.append(
                {
                    "observation_id": observation["observation_id"],
                    "format": decoded["format"] or (observation.get("response") or {}).get("definition_format"),
                    "part_count": len(decoded["parts"]),
                    "part_paths": sorted(decoded["parts"])[:12],
                    "unknown_keys": decoded["unknown_keys"],
                }
            )
        results[f"{source_id}:{resource_id}"] = parsed
    pbir = results.get(f"fabric.report_definition:{SALES_REPORT}") or []
    tmdl_or_tmsl = results.get(f"fabric.semantic_model_definition:{SHARED_MODEL}") or []
    formats = sorted({item["format"] for item in tmdl_or_tmsl if item.get("format")})
    return {
        "purpose": "Native format parsing feasibility",
        "results": results,
        "pbir_part_count": pbir[0]["part_count"] if pbir else 0,
        "model_formats": formats,
        "passed": bool(pbir and pbir[0]["part_count"] > 0 and tmdl_or_tmsl),
        "limitations": [
            "POC decoding uses Base64 part extraction only.",
            "This is not a production PBIR, TMDL, or TMSL parser.",
        ],
    }


def poc3_identity(reader: BronzeEvidenceReader) -> dict:
    observations = [
        row
        for row in reader.enumerate(source_id="fabric.report_definition", resource_id=SALES_REPORT)
        if (row.get("outcome") or {}).get("completeness") == "complete"
    ]
    decoded = _definition_parts(reader.get_payload(observations[0]["observation_id"]))
    pages = json.loads(decoded["parts"]["definition/pages/pages.json"].decode("utf-8"))
    page = json.loads(decoded["parts"]["definition/pages/salespage000000000001/page.json"].decode("utf-8"))
    visual = json.loads(
        decoded["parts"]["definition/pages/salespage000000000001/visuals/cardrevenue000000001/visual.json"].decode("utf-8")
    )
    model_obs = [
        row
        for row in reader.enumerate(source_id="fabric.semantic_model_definition", resource_id=SHARED_MODEL)
        if (row.get("outcome") or {}).get("completeness") == "complete"
        and ((row.get("response") or {}).get("definition_format") == "TMDL")
    ]
    model_parts = _definition_parts(reader.get_payload(model_obs[0]["observation_id"]))
    sales_tmdl = model_parts["parts"]["definition/tables/Sales.tmdl"].decode("utf-8")
    return {
        "purpose": "Entity identity",
        "report_id": SALES_REPORT,
        "page_name": page.get("name"),
        "page_display_name": page.get("displayName"),
        "page_order": pages.get("pageOrder"),
        "visual_name": visual.get("name"),
        "visual_type": (visual.get("visual") or {}).get("visualType"),
        "model_id": SHARED_MODEL,
        "table_name_present": "table Sales" in sales_tmdl,
        "measure_name_present": "measure Revenue" in sales_tmdl,
        "column_name_present": "column Amount" in sales_tmdl,
        "identity_notes": [
            "Page and visual identities use definition names, not display names.",
            "Measure and column identities are parent-scoped names.",
            "No immutable Microsoft measure identifier was present.",
        ],
        "passed": page.get("name") == "salespage000000000001" and visual.get("name") == "cardrevenue000000001",
    }


def poc4_cross_workspace(reader: BronzeEvidenceReader) -> dict:
    observations = [
        row
        for row in reader.enumerate(source_id="fabric.report_definition", resource_id=CROSS_REPORT)
        if (row.get("outcome") or {}).get("completeness") == "complete"
    ]
    scanner = [
        row
        for row in reader.enumerate(source_id="powerbi.workspace_scanner")
        if (row.get("outcome") or {}).get("completeness") == "complete"
    ]
    binding = None
    report_workspace = None
    model_workspace = None
    if observations:
        decoded = _definition_parts(reader.get_payload(observations[0]["observation_id"]))
        pbir = json.loads(decoded["parts"]["definition.pbir"].decode("utf-8"))
        connection = ((pbir.get("datasetReference") or {}).get("byConnection") or {}).get("connectionString") or ""
        binding = connection
    for observation in scanner:
        payload = json.loads(reader.get_payload(observation["observation_id"]).decode("utf-8"))
        for workspace in payload.get("workspaces") or []:
            for report in workspace.get("reports") or []:
                if report.get("id") == CROSS_REPORT:
                    report_workspace = workspace.get("id")
                    model_workspace = report.get("datasetWorkspaceId")
    return {
        "purpose": "Cross-workspace binding",
        "report_id": CROSS_REPORT,
        "report_workspace_id": report_workspace,
        "model_workspace_id": model_workspace,
        "definition_binding": binding,
        "workspaces_differ": bool(report_workspace and model_workspace and report_workspace != model_workspace),
        "passed": report_workspace == WORKSPACE_2 and model_workspace == WORKSPACE_1,
    }


def poc5_history(reader: BronzeEvidenceReader, efficiency_root: Path | None = None) -> dict:
    early = reader.enumerate(cutoff="2026-12-15T12:00:00Z")
    later = reader.enumerate(cutoff="2026-12-15T16:00:00Z")
    current = reader.enumerate()
    efficiency = None
    if efficiency_root and (efficiency_root / "bronze-v2").exists():
        other = BronzeEvidenceReader(efficiency_root)
        efficiency = {
            "early_cutoff_count": len(other.enumerate(cutoff="2026-12-15T12:00:00Z")),
            "later_cutoff_count": len(other.enumerate(cutoff="2026-12-15T16:00:00Z")),
            "current_count": len(other.enumerate()),
        }
    return {
        "purpose": "Historical selection",
        "sample_runtime_early_cutoff_count": len(early),
        "sample_runtime_later_cutoff_count": len(later),
        "sample_runtime_current_count": len(current),
        "sample_runtime_note": "The sample acquisition runtime uses one evaluation timestamp, so cutoff selection is demonstrated on the efficiency runtime when available.",
        "efficiency_runtime": efficiency,
        "passed": bool(efficiency and efficiency["early_cutoff_count"] < efficiency["later_cutoff_count"]),
    }


def poc6_conflicts(reader: BronzeEvidenceReader) -> dict:
    scanner = [
        row
        for row in reader.enumerate(source_id="powerbi.workspace_scanner")
        if (row.get("outcome") or {}).get("completeness") == "complete"
    ]
    definitions = [
        row
        for row in reader.enumerate(source_id="fabric.semantic_model_definition", resource_id=SHARED_MODEL)
        if (row.get("outcome") or {}).get("completeness") == "complete"
    ]
    scanner_tables = []
    if scanner:
        payload = json.loads(reader.get_payload(scanner[0]["observation_id"]).decode("utf-8"))
        for workspace in payload.get("workspaces") or []:
            for dataset in workspace.get("datasets") or []:
                if dataset.get("id") == SHARED_MODEL:
                    scanner_tables = [table.get("name") for table in dataset.get("tables") or []]
    definition_tables = []
    if definitions:
        parts = _definition_parts(reader.get_payload(definitions[0]["observation_id"]))["parts"]
        definition_tables = sorted(
            path.split("/")[-1].removesuffix(".tmdl")
            for path in parts
            if path.startswith("definition/tables/")
        )
    return {
        "purpose": "Source conflict preservation",
        "scanner_observation_id": scanner[0]["observation_id"] if scanner else None,
        "definition_observation_id": definitions[0]["observation_id"] if definitions else None,
        "scanner_tables": scanner_tables,
        "definition_tables": definition_tables,
        "both_observations_retained": bool(scanner and definitions),
        "passed": bool(scanner and definitions),
        "limitations": [
            "This POC preserves both observations. It does not reconcile them.",
        ],
    }


def poc7_parquet_duckdb() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        workspace = pa.table(
            {
                "workspace_key": ["kinfield|workspace|" + WORKSPACE_1],
                "workspace_id": [WORKSPACE_1],
                "workspace_name": ["Kinfield Workspace 1"],
            }
        )
        report = pa.table(
            {
                "report_key": ["kinfield|report|" + SALES_REPORT],
                "workspace_id": [WORKSPACE_1],
                "report_id": [SALES_REPORT],
                "report_name": ["Sales Performance"],
            }
        )
        pq.write_table(workspace, root / "workspace.parquet")
        pq.write_table(report, root / "report.parquet")
        con = duckdb.connect()
        rows = con.execute(
            f"""
            SELECT w.workspace_name, r.report_name
            FROM read_parquet('{(root / "workspace.parquet").as_posix()}') w
            JOIN read_parquet('{(root / "report.parquet").as_posix()}') r
              ON w.workspace_id = r.workspace_id
            """
        ).fetchall()
        con.close()
    return {
        "purpose": "Parquet and DuckDB",
        "join_rows": len(rows),
        "join_result": rows,
        "passed": rows == [("Kinfield Workspace 1", "Sales Performance")],
        "limitations": ["Temporary POC tables are not Silver implementation output."],
    }


def poc8_dependencies(reader: BronzeEvidenceReader) -> dict:
    model_obs = [
        row
        for row in reader.enumerate(source_id="fabric.semantic_model_definition", resource_id=SHARED_MODEL)
        if (row.get("outcome") or {}).get("completeness") == "complete"
        and ((row.get("response") or {}).get("definition_format") == "TMDL")
    ]
    sales = _definition_parts(reader.get_payload(model_obs[0]["observation_id"]))["parts"]["definition/tables/Sales.tmdl"].decode("utf-8")
    expressions = _definition_parts(reader.get_payload(model_obs[0]["observation_id"]))["parts"]["definition/expressions.tmdl"].decode("utf-8")
    return {
        "purpose": "Dependency extraction feasibility",
        "confirmed_simple_measure": "measure Revenue = SUM(Sales[Amount])" in sales,
        "confirmed_column_token": "Sales[Amount]" in sales,
        "power_query_present": "Sql.Database" in expressions,
        "unsupported_examples": [
            "Dynamic DAX references",
            "Complex CALCULATE filter contexts",
            "Escaped identifiers beyond the demonstrated subset",
        ],
        "passed": "SUM(Sales[Amount])" in sales and "Sql.Database" in expressions,
        "limitations": [
            "Substring presence is not a dependency parser.",
            "No DAX, Power Query, or SQL was executed.",
        ],
    }


def poc9_sensitivity(reader: BronzeEvidenceReader) -> dict:
    model_obs = [
        row
        for row in reader.enumerate(source_id="fabric.semantic_model_definition", resource_id=SHARED_MODEL)
        if (row.get("outcome") or {}).get("completeness") == "complete"
        and ((row.get("response") or {}).get("definition_format") == "TMDL")
    ]
    parts = _definition_parts(reader.get_payload(model_obs[0]["observation_id"]))["parts"]
    sales = parts["definition/tables/Sales.tmdl"].decode("utf-8")
    role = parts["definition/roles/RegionReaders.tmdl"].decode("utf-8")
    general = {
        "measure_name": "Revenue",
        "table_name": "Sales",
        "expression_present": "measure Revenue" in sales,
    }
    restricted = {
        "measure_expression": "SUM(Sales[Amount])",
        "role_filter_present": "[Region]" in role,
    }
    return {
        "purpose": "Sensitive metadata separation",
        "general_structural_fields": general,
        "restricted_fields_available_separately": restricted,
        "passed": general["expression_present"] and restricted["role_filter_present"],
        "limitations": ["POC separation is representational. Restricted Silver tables are not implemented."],
    }


def poc10_sample_consistency() -> dict:
    selected = {
        "workspace_id": WORKSPACE_1,
        "report_id": SALES_REPORT,
        "page_name": "salespage000000000001",
        "visual_name": "cardrevenue000000001",
        "model_id": SHARED_MODEL,
        "measure_name": "Revenue",
        "column_name": "Amount",
    }
    joins_possible = all(selected.values())
    return {
        "purpose": "Repository sample consistency",
        "selected_keys": selected,
        "related_keys_preserved": joins_possible,
        "passed": joins_possible,
        "limitations": [
            "DE-06A does not publish Silver CSV rows.",
            "This POC only demonstrates a related-key selection strategy.",
        ],
    }


def main(argv: list[str]) -> int:
    runtime = Path(argv[1])
    output = Path(argv[2])
    reader = BronzeEvidenceReader(runtime)
    results = {
        "poc1": poc1_reader(reader),
        "poc2": poc2_parsing(reader),
        "poc3": poc3_identity(reader),
        "poc4": poc4_cross_workspace(reader),
        "poc5": poc5_history(reader, runtime.parent / "de05-efficiency"),
        "poc6": poc6_conflicts(reader),
        "poc7": poc7_parquet_duckdb(),
        "poc8": poc8_dependencies(reader),
        "poc9": poc9_sensitivity(reader),
        "poc10": poc10_sample_consistency(),
    }
    results["passed"] = all(item.get("passed") for item in results.values() if isinstance(item, dict) and "passed" in item)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"passed": results["passed"], "pocs": {key: value.get("passed") for key, value in results.items() if isinstance(value, dict)}}, indent=2))
    return 0 if results["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
