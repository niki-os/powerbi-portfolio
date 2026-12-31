"""Unit tests for DE-06E taxonomy classification."""

from pathlib import Path

from platform_intelligence.silver_v2.taxonomy import classify_operation, taxonomy_rows

ROOT = Path(__file__).resolve().parents[2]


def test_known_consumption_and_creation_are_distinct():
    view = classify_operation(ROOT, "ViewReport")
    create = classify_operation(ROOT, "CreateReport")
    refresh = classify_operation(ROOT, "RefreshDataset")
    assert view["activity_category"] == "consumption"
    assert create["activity_category"] == "creation_and_authoring"
    assert refresh["activity_category"] == "maintenance_and_upkeep"
    assert view["taxonomy_version"] == "kinfield-activity-ops-1"


def test_unknown_operation_remains_unclassified():
    unknown = classify_operation(ROOT, "KinfieldUnknownOperation")
    assert unknown["activity_category"] == "unclassified"
    assert unknown["classification_status"] == "unclassified"
    assert unknown["classification_rule"] == "unknown_operation"


def test_taxonomy_rows_preserve_original_operation_names():
    rows = taxonomy_rows(ROOT)
    names = {row["operation_name"] for row in rows}
    assert "ViewReport" in names
    assert "ShareReport" in names
    assert all(row["taxonomy_version"] == "kinfield-activity-ops-1" for row in rows)
