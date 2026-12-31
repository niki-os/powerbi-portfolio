"""Unit tests for DE-06C parsers, identity, and parser safety."""

from __future__ import annotations

from platform_intelligence.report_definition_fixtures import pbir_definition, pbir_legacy_definition
from platform_intelligence.semantic_model_definition_fixtures import tmdl_definition, tmsl_definition
from platform_intelligence.silver_v2.identity import subartifact_key
from platform_intelligence.silver_v2.parsers import parse_definition


def test_subartifact_identity_is_parent_scoped():
    sales = subartifact_key("model-a", "model_table", "Sales")
    finance = subartifact_key("model-a", "model_table", "Finance")
    other_model = subartifact_key("model-b", "model_table", "Sales")
    assert sales != finance
    assert sales != other_model
    assert subartifact_key("table-sales", "model_measure", "Revenue") != subartifact_key("table-finance", "model_measure", "Revenue")


def test_pbir_parser_extracts_pages_visuals_and_filters():
    parsed = parse_definition(pbir_definition("Sales Performance", "model-1"), artifact_kind="report", completeness="complete")
    assert parsed["parser_status"] == "partial"
    assert [page["page_name"] for page in parsed["report"]["pages"]] == [
        "salespage000000000001",
        "detailpage00000000002",
        "hiddenpage00000000003",
        "tooltippage0000000004",
        "drillpage000000000005",
    ]
    assert any(page["visibility_state"] == "HiddenInViewMode" for page in parsed["report"]["pages"])
    assert any(visual["visual_type"] == "slicer" for visual in parsed["report"]["visuals"])
    assert any(item["filter_name"] == "ReportRegion" for item in parsed["report"]["filters"])
    assert any(item["referenced_property_name"] == "Revenue" for item in parsed["report"]["field_references"])


def test_pbir_legacy_parser_is_distinct():
    parsed = parse_definition(pbir_legacy_definition("model-1"), artifact_kind="report", completeness="complete")
    assert parsed["definition_format"] == "PBIR-Legacy"
    assert parsed["report"]["pages"][0]["page_name"] == "legacysection0000001"
    assert "legacy_format:PBIR-Legacy" in parsed["unsupported"]


def test_tmdl_and_tmsl_parsers_extract_model_objects():
    tmdl = parse_definition(tmdl_definition("Model 1"), artifact_kind="model", completeness="complete")
    tmsl = parse_definition(tmsl_definition("Model 1"), artifact_kind="model", completeness="complete")
    assert "Sales" in [item["table_name"] for item in tmdl["model"]["tables"]]
    assert any(item["column_name"] == "Gross Amount" and item["is_calculated"] for item in tmdl["model"]["columns"])
    assert any(item["relationship_name"] == "sales-ship-date" and item["is_active"] is False for item in tmdl["model"]["relationships"])
    assert any(item["calculation_item_name"] == "Current" for item in tmdl["model"]["calculation_items"])
    assert tmsl["parser_status"] == "parsed"
    assert any(item["is_active"] is False for item in tmsl["model"]["relationships"])


def test_parser_safety_rejects_unauthorized_and_unsafe_parts():
    unauthorized = parse_definition(None, artifact_kind="report", completeness="unauthorized")
    assert unauthorized["parser_status"] == "unauthorized"
    unsafe = parse_definition(tmdl_definition("Broken", malformed=True, unsafe=True), artifact_kind="model", completeness="complete")
    assert unsafe["parser_status"] in {"partial", "failed"}
    assert any("unsafe_path" in item or "traversal" in item or "part:" in item for item in unsafe["unsupported"] + unsafe["limitations"])
    malformed = parse_definition({"definition": {"format": "PBIR", "parts": [{"path": "definition/report.json", "payload": "%%%", "payloadType": "InlineBase64"}]}}, artifact_kind="report", completeness="complete")
    assert malformed["parser_status"] in {"partial", "failed", "incomplete"}
