"""Load and validate the versioned source contract catalog.

This module does not replace `config/sources.json`. The executable ingestion
registry remains authoritative for the current pipeline until a later phase.
"""

from __future__ import annotations

import json
from pathlib import Path

BUSINESS_IMPORTANCE = {
    "essential_foundation",
    "high_value_enhancement",
    "optional_extension",
    "out_of_scope",
}
ACQUISITION_VIABILITY = {
    "supported_unattended_api",
    "supported_unattended_with_prerequisites",
    "optional_preview_api",
    "restricted_or_partial_api",
    "supported_export_or_external_system",
    "supplementary_evidence_required",
    "derived_information",
    "unsupported",
    "unresolved",
}
LIFECYCLE = {
    "current_executable",
    "proposed",
    "optional",
    "disabled_by_default",
    "unsupported_for_unattended",
    "supplementary",
}
API_FAMILIES = {"powerbi", "fabric", "graph", "supplementary", "telemetry", "derived"}
API_CLASSIFICATIONS = {"api", "supplementary", "telemetry", "derived"}
PREVIEW_STATUSES = {"generally_available", "preview", "deprecated", "retired", "not_applicable"}
UNATTENDED_OK = {
    "supported_unattended_api",
    "supported_unattended_with_prerequisites",
    "optional_preview_api",
}
REQUIRED_SOURCE_KEYS = (
    "id",
    "name",
    "family",
    "domain",
    "purpose",
    "business_importance",
    "acquisition_viability",
    "lifecycle_status",
    "classification",
    "documentation",
    "authentication",
    "extraction",
    "dependencies",
    "persistence",
    "simulator",
    "validation",
)


class ContractError(Exception):
    """The source contract catalog cannot be used."""


def catalog_path(project_root: Path) -> Path:
    return project_root / "config" / "contracts" / "source-catalog-1.json"


def schema_path(project_root: Path) -> Path:
    return project_root / "config" / "contracts" / "source-catalog.schema.json"


def load_catalog(project_root: Path) -> dict:
    path = catalog_path(project_root)
    if not path.is_file():
        raise ContractError(f"Missing source contract catalog: {path.name}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ContractError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ContractError("source-catalog-1.json must contain a JSON object")
    return payload


def _require(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def _cycle(graph: dict[str, list[str]]) -> list[str] | None:
    visiting: set[str] = set()
    visited: set[str] = set()
    stack: list[str] = []

    def walk(node: str) -> list[str] | None:
        visiting.add(node)
        stack.append(node)
        for parent in graph.get(node, []):
            if parent in visiting:
                return stack[stack.index(parent) :] + [parent]
            if parent not in visited:
                found = walk(parent)
                if found:
                    return found
        visiting.remove(node)
        stack.pop()
        visited.add(node)
        return None

    for node in graph:
        if node not in visited:
            found = walk(node)
            if found:
                return found
    return None


def validate_catalog(catalog: dict, executable_source_ids: set[str] | None = None) -> list[str]:
    errors: list[str] = []
    _require(catalog.get("catalog_version") == "source-catalog-1", "catalog_version must be source-catalog-1", errors)
    _require(catalog.get("documentation_access_date") == "2026-12-29", "documentation_access_date must be 2026-12-29", errors)
    sources = catalog.get("sources")
    _require(isinstance(sources, list) and sources, "sources must be a non-empty array", errors)
    if not isinstance(sources, list):
        return errors

    ids: list[str] = []
    by_id: dict[str, dict] = {}
    for index, source in enumerate(sources):
        prefix = f"sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for key in REQUIRED_SOURCE_KEYS:
            _require(key in source, f"{prefix} is missing {key}", errors)
        source_id = source.get("id")
        _require(isinstance(source_id, str) and source_id, f"{prefix} requires a string id", errors)
        if isinstance(source_id, str) and source_id:
            ids.append(source_id)
            by_id[source_id] = source
        _require(source.get("family") in API_FAMILIES, f"{source_id} has unsupported family", errors)
        _require(source.get("business_importance") in BUSINESS_IMPORTANCE, f"{source_id} has unsupported business_importance", errors)
        _require(source.get("acquisition_viability") in ACQUISITION_VIABILITY, f"{source_id} has unsupported acquisition_viability", errors)
        _require(source.get("lifecycle_status") in LIFECYCLE, f"{source_id} has unsupported lifecycle_status", errors)
        _require(source.get("classification") in API_CLASSIFICATIONS, f"{source_id} has unsupported classification", errors)

        documentation = source.get("documentation") or {}
        _require(isinstance(documentation, dict), f"{source_id} documentation must be an object", errors)
        _require(bool(documentation.get("url")), f"{source_id} is missing documentation.url", errors)
        _require(documentation.get("access_date") == "2026-12-29", f"{source_id} documentation.access_date must be 2026-12-29", errors)
        _require(documentation.get("status") in PREVIEW_STATUSES, f"{source_id} has unsupported documentation.status", errors)

        authentication = source.get("authentication") or {}
        _require(isinstance(authentication, dict), f"{source_id} authentication must be an object", errors)
        _require("unattended_supported" in authentication, f"{source_id} authentication.unattended_supported is required", errors)
        _require("delegated_required" in authentication, f"{source_id} authentication.delegated_required is required", errors)
        if source.get("classification") == "api":
            _require(bool(authentication.get("token_audience")), f"{source_id} API source requires authentication.token_audience", errors)
            endpoint = source.get("endpoint") or {}
            _require(isinstance(endpoint, dict), f"{source_id} endpoint must be an object", errors)
            for key in ("base_url", "api_version", "method", "path"):
                _require(bool(endpoint.get(key)), f"{source_id} endpoint.{key} is required", errors)
        if source.get("classification") == "supplementary":
            _require(source.get("family") == "supplementary", f"{source_id} supplementary classification requires family supplementary", errors)
            _require("endpoint" not in source or not source.get("endpoint"), f"{source_id} supplementary source must not declare an API endpoint", errors)

        if authentication.get("delegated_required") is True:
            _require(
                source.get("acquisition_viability") in {"unsupported", "restricted_or_partial_api", "unresolved"},
                f"{source_id} delegated-only acquisition cannot be classified as supported unattended",
                errors,
            )
            _require(authentication.get("unattended_supported") is False, f"{source_id} delegated-only source must set unattended_supported false", errors)

        if documentation.get("status") == "preview":
            _require(source.get("acquisition_viability") == "optional_preview_api", f"{source_id} Preview API must use optional_preview_api", errors)
            _require(source.get("lifecycle_status") in {"optional", "disabled_by_default"}, f"{source_id} Preview API must be optional or disabled by default", errors)
            _require(source.get("business_importance") != "essential_foundation" or source.get("preview_not_mandatory") is True, f"{source_id} Preview API cannot be a mandatory essential dependency", errors)

        if source.get("acquisition_viability") == "unsupported":
            _require(
                source.get("lifecycle_status") in {"unsupported_for_unattended", "disabled_by_default", "current_executable"},
                f"{source_id} unsupported source must be disabled, marked unsupported, or retained only as a current executable demonstration source",
                errors,
            )
            if source.get("lifecycle_status") == "current_executable":
                _require(authentication.get("unattended_supported") is False, f"{source_id} current executable unsupported source must not claim unattended support", errors)

        if source.get("acquisition_viability") in UNATTENDED_OK:
            _require(authentication.get("unattended_supported") is True, f"{source_id} unattended viability requires unattended_supported true", errors)

        extraction = source.get("extraction") or {}
        _require(isinstance(extraction, dict) and extraction.get("strategy"), f"{source_id} extraction.strategy is required", errors)
        dependencies = source.get("dependencies") or {}
        _require(isinstance(dependencies, dict), f"{source_id} dependencies must be an object", errors)
        parents = dependencies.get("depends_on") or []
        _require(isinstance(parents, list), f"{source_id} dependencies.depends_on must be an array", errors)

        if executable_source_ids is not None and source.get("lifecycle_status") == "current_executable":
            _require(source_id in executable_source_ids, f"{source_id} is marked current_executable but is absent from sources.json", errors)

    duplicates = sorted({item for item in ids if ids.count(item) > 1})
    for item in duplicates:
        errors.append(f"Duplicate source identifier: {item}")

    graph = {source_id: list((by_id[source_id].get("dependencies") or {}).get("depends_on") or []) for source_id in by_id}
    for source_id, parents in graph.items():
        for parent in parents:
            _require(parent in by_id, f"{source_id} depends on unknown source {parent}", errors)
            _require(parent != source_id, f"{source_id} cannot depend on itself", errors)
    cycle = _cycle(graph)
    if cycle:
        errors.append("Dependency cycle: " + " -> ".join(cycle))

    if executable_source_ids is not None:
        catalog_current = {source_id for source_id, source in by_id.items() if source.get("lifecycle_status") == "current_executable"}
        missing = sorted(executable_source_ids - catalog_current)
        extra = sorted(catalog_current - executable_source_ids)
        for item in missing:
            errors.append(f"Executable source {item} is missing from the catalog as current_executable")
        for item in extra:
            errors.append(f"Catalog source {item} is current_executable but is not in sources.json")

    return errors


def validate_project_catalog(project_root: Path) -> list[str]:
    catalog = load_catalog(project_root)
    sources_payload = json.loads((project_root / "config" / "sources.json").read_text(encoding="utf-8"))
    executable = {entry["id"] for entry in sources_payload.get("sources", []) if isinstance(entry, dict) and entry.get("id")}
    schema = schema_path(project_root)
    errors = []
    if not schema.is_file():
        errors.append("Missing source-catalog.schema.json")
    errors.extend(validate_catalog(catalog, executable))
    return errors
