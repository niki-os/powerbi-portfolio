"""Validate the DE-04.1A metadata acquisition matrix without adding runtime dependencies."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "config" / "contracts" / "metadata-acquisition-matrix-1.json"
SCHEMA = ROOT / "config" / "contracts" / "metadata-acquisition-matrix.schema.json"
CATALOG = ROOT / "config" / "contracts" / "source-catalog-2.json"


def main() -> int:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    errors: list[str] = []

    required_root = schema["required"]
    for key in required_root:
        if key not in matrix:
            errors.append(f"missing root field {key}")

    attr_schema = schema["$defs"]["attribute"]
    required = attr_schema["required"]
    enums = {
        key: set(value["enum"])
        for key, value in schema["$defs"].items()
        if isinstance(value, dict) and "enum" in value
    }
    property_enums = {
        "metadata_domain": enums["domain"],
        "cardinality": enums["cardinality"],
        "primary_source_status": enums["sourceStatus"],
        "direct_versus_derived": enums["directDerived"],
        "ga_status": enums["gaStatus"],
        "service_principal_compatibility": enums["spCompat"],
        "availability_scope": enums["scope"],
        "incremental_acquisition_support": enums["yesNoUnknown"],
        "full_snapshot_requirement": enums["yesNoUnknown"],
        "asynchronous_operation": enums["yesNoUnknown"],
        "stable_identifier_availability": enums["stableId"],
        "sensitivity_classification": enums["sensitivity"],
        "current_catalog_coverage": enums["catalogCoverage"],
        "current_extractor_coverage": enums["extractorCoverage"],
        "current_simulator_coverage": enums["simulatorCoverage"],
        "current_bronze_preservation_coverage": enums["bronzeCoverage"],
        "existing_historical_evidence_coverage": enums["historicalCoverage"],
        "recommended_future_implementation_phase": enums["phase"],
        "implementation_priority": enums["priority"],
        "core_versus_optional": enums["coreOptional"],
        "confidence_level": enums["confidence"],
        "evidence_class": enums["evidenceClass"],
    }

    catalog_ids = {source["id"] for source in catalog["sources"]}
    proposed_ids = {source["id"] for source in matrix.get("proposed_sources", [])}
    seen: set[str] = set()

    for source in matrix.get("proposed_sources", []):
        if source.get("status") != "proposed" or not str(source.get("id", "")).startswith("proposed."):
            errors.append(f"proposed source is not marked proposed: {source.get('id')}")
        if source.get("id") in catalog_ids:
            errors.append(f"proposed source collides with executable catalog: {source.get('id')}")

    for item in matrix.get("attributes", []):
        attr_id = item.get("id", "<missing>")
        if attr_id in seen:
            errors.append(f"duplicate attribute id {attr_id}")
        seen.add(attr_id)
        for key in required:
            if key not in item:
                errors.append(f"{attr_id} missing {key}")
            elif item[key] in ("", None, []):
                if key != "alternative_acquisition_interfaces":
                    errors.append(f"{attr_id} empty {key}")
        for key, allowed in property_enums.items():
            if key in item and item[key] not in allowed:
                errors.append(f"{attr_id} invalid {key}={item[key]}")
        source_id = item.get("primary_source_id")
        status = item.get("primary_source_status")
        if status == "implemented" and source_id not in catalog_ids:
            errors.append(f"{attr_id} implemented source {source_id} is not in source-catalog-2")
        if status == "cataloged_not_implemented" and source_id not in catalog_ids:
            errors.append(f"{attr_id} cataloged source {source_id} is not in source-catalog-2")
        if status == "proposed" and source_id not in proposed_ids and not str(source_id).startswith("derived."):
            errors.append(f"{attr_id} proposed source {source_id} is not listed in proposed_sources")
        if status == "proposed" and source_id in catalog_ids:
            errors.append(f"{attr_id} proposed source {source_id} already exists in executable catalog")
        refs = item.get("documentation_references") or []
        if not refs or any(not str(ref).startswith("https://") for ref in refs):
            errors.append(f"{attr_id} missing documentation references")
        if item.get("research_date") != "2026-12-29":
            errors.append(f"{attr_id} unexpected research date")
        if item.get("evidence_class") == "unresolved_or_conflicting" and item.get("open_questions") in {"", "None beyond later live validation."}:
            errors.append(f"{attr_id} unresolved claim lacks an open question")

    if errors:
        print("\n".join(errors))
        return 1
    print(f"validated {len(seen)} attributes and {len(proposed_ids)} proposed sources")
    return 0


if __name__ == "__main__":
    sys.exit(main())
