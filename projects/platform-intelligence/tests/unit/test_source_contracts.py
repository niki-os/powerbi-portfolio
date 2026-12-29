import json
from pathlib import Path

import pytest

from platform_intelligence.source_contracts import (
    ContractError,
    load_catalog,
    validate_catalog,
    validate_project_catalog,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_committed_catalog_passes_schema_and_dependency_validation():
    errors = validate_project_catalog(PROJECT_ROOT)
    assert errors == []


def test_catalog_covers_every_executable_source():
    catalog = load_catalog(PROJECT_ROOT)
    executable = {
        entry["id"]
        for entry in json.loads((PROJECT_ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]
    }
    current = {source["id"] for source in catalog["sources"] if source["lifecycle_status"] == "current_executable"}
    assert current == executable
    assert len(executable) == 27


def test_preview_sources_are_optional_and_not_mandatory():
    catalog = load_catalog(PROJECT_ROOT)
    preview = [source for source in catalog["sources"] if source["documentation"]["status"] == "preview"]
    assert preview
    for source in preview:
        assert source["acquisition_viability"] == "optional_preview_api"
        assert source["lifecycle_status"] in {"optional", "disabled_by_default"}
        assert source.get("preview_not_mandatory") is True
        assert source["business_importance"] != "essential_foundation"


def test_license_details_is_not_unattended_acquisition():
    catalog = load_catalog(PROJECT_ROOT)
    source = next(item for item in catalog["sources"] if item["id"] == "graph.license_details")
    assert source["authentication"]["delegated_required"] is True
    assert source["authentication"]["unattended_supported"] is False
    assert source["acquisition_viability"] == "unsupported"


def test_gateways_are_restricted_not_tenant_wide():
    catalog = load_catalog(PROJECT_ROOT)
    source = next(item for item in catalog["sources"] if item["id"] == "powerbi.gateways")
    assert source["acquisition_viability"] == "restricted_or_partial_api"
    assert source["authentication"]["unattended_supported"] is False


def test_supplementary_sources_have_no_api_endpoint():
    catalog = load_catalog(PROJECT_ROOT)
    supplementary = [source for source in catalog["sources"] if source["classification"] == "supplementary"]
    assert len(supplementary) >= 15
    for source in supplementary:
        assert source["family"] == "supplementary"
        assert not source.get("endpoint")


def test_duplicate_identifiers_are_rejected():
    catalog = load_catalog(PROJECT_ROOT)
    catalog["sources"].append(dict(catalog["sources"][0]))
    errors = validate_catalog(catalog)
    assert any("Duplicate source identifier" in error for error in errors)


def test_unknown_dependency_is_rejected():
    catalog = load_catalog(PROJECT_ROOT)
    catalog["sources"][0]["dependencies"]["depends_on"] = ["missing.source"]
    errors = validate_catalog(catalog)
    assert any("depends on unknown source" in error for error in errors)


def test_dependency_cycle_is_rejected():
    catalog = load_catalog(PROJECT_ROOT)
    first = catalog["sources"][0]
    second = catalog["sources"][1]
    first["dependencies"]["depends_on"] = [second["id"]]
    second["dependencies"]["depends_on"] = [first["id"]]
    errors = validate_catalog(catalog)
    assert any(error.startswith("Dependency cycle:") for error in errors)


def test_delegated_source_cannot_be_classified_unattended():
    catalog = load_catalog(PROJECT_ROOT)
    source = next(item for item in catalog["sources"] if item["id"] == "graph.license_details")
    source["acquisition_viability"] = "supported_unattended_api"
    source["authentication"]["unattended_supported"] = True
    errors = validate_catalog(catalog)
    assert any("delegated-only acquisition cannot be classified as supported unattended" in error for error in errors)


def test_missing_catalog_raises(tmp_path: Path):
    with pytest.raises(ContractError, match="Missing source contract catalog"):
        load_catalog(tmp_path)


def test_contract_examples_omit_undocumented_activity_fields():
    examples = list((PROJECT_ROOT / "fixtures" / "contracts").rglob("*.json"))
    assert examples
    for path in examples:
        payload = json.loads(path.read_text(encoding="utf-8"))
        body_text = json.dumps(payload.get("response", {}))
        assert "lastResultSet" not in body_text
        assert "client_secret" not in json.dumps(payload)
        assert "password" not in json.dumps(payload)
        assert payload["example_class"] in {"documented_schema", "framework_fault_injection"}
        if payload["source_id"] == "powerbi.activity_events" and payload["response"]["status"] == 200:
            body = payload["response"]["body"]
            assert "activityEventEntities" in body
            assert "continuationUri" in body
            assert "continuationToken" in body
