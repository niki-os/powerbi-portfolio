"""Unit tests for DE-06D DAX reference extraction and identity."""

from platform_intelligence.silver_v2.dax_refs import extract_dax_references, extract_m_shared_references
from platform_intelligence.silver_v2.identity import structural_object_key, subartifact_key
from platform_intelligence.silver_v2.parsers import _field_parts


def test_qualified_and_unqualified_dax_references():
    parsed = extract_dax_references("[Revenue] - [Cost] + SUM(Sales[Amount])")
    refs = {item["reference"] for item in parsed["references"]}
    assert refs == {"[Revenue]", "[Cost]", "Sales[Amount]"}


def test_comments_and_strings_are_not_dependencies():
    parsed = extract_dax_references('SUM(Sales[Amount]) // Sales[Fake]\n + "Sales[Literal]"')
    refs = {item["reference"] for item in parsed["references"]}
    assert refs == {"Sales[Amount]"}


def test_variables_are_not_model_references():
    parsed = extract_dax_references("VAR Revenue = 1 RETURN [Revenue] + Revenue")
    refs = {item["reference"] for item in parsed["references"]}
    assert refs == {"[Revenue]"}


def test_quoted_table_and_escaped_identifier():
    parsed = extract_dax_references("SUM('Sales Table'[Gross Amount])")
    refs = {item["reference"] for item in parsed["references"]}
    assert refs == {"Sales Table[Gross Amount]"}


def test_dynamic_selectedmeasure_is_partial():
    parsed = extract_dax_references("SELECTEDMEASURE()")
    assert parsed["parser_status"] == "partial"
    assert parsed["dynamic"] is True


def test_m_shared_reference_requires_known_name():
    parsed = extract_m_shared_references("let Source = SalesSource in Source", {"SalesSource"})
    assert parsed["references"][0]["object_name"] == "SalesSource"
    ignored = extract_m_shared_references("let Source = UnknownThing in Source", {"SalesSource"})
    assert ignored["references"] == []


def test_aggregated_column_is_not_classified_as_measure():
    kind, entity, prop = _field_parts(
        {
            "Aggregation": {
                "Expression": {
                    "Column": {
                        "Expression": {"SourceRef": {"Entity": "Sales"}},
                        "Property": "Amount",
                    }
                },
                "Function": 0,
            }
        }
    )
    assert kind == "aggregation"
    assert entity == "Sales"
    assert prop == "Amount"


def test_lineage_tag_identity_survives_rename():
    first = structural_object_key("table-sales", "model_measure", "Revenue", "tag-1")
    renamed = structural_object_key("table-sales", "model_measure", "Net Revenue", "tag-1")
    fallback = structural_object_key("table-sales", "model_measure", "Net Revenue")
    assert first == renamed
    assert first != fallback
    assert subartifact_key("table-sales", "model_measure", "Revenue") != subartifact_key("table-sales", "model_measure", "Net Revenue")
