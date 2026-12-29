"""Emit the DE-04 executable source catalog from the DE-02 specification."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "config" / "contracts" / "source-catalog-1.json"
TARGET = ROOT / "config" / "contracts" / "source-catalog-2.json"

PLACEHOLDERS = {
    "group_id": "groupId",
    "dataset_id": "datasetId",
    "workspace_id": "workspaceId",
    "report_id": "reportId",
    "user_id": "id",
}

STRATEGY_MAP = {
    "incremental_change_discovery": "modified_discovery",
    "async_scan": "async_scan",
    "time_window": "time_window",
    "per_resource": "resource_scoped",
    "full_inventory_snapshot": "paginated_snapshot",
}

RATE_LIMITS = {
    "powerbi.modified_workspaces": "powerbi.modified_workspaces",
    "powerbi.workspace_scanner": "powerbi.scanner",
    "powerbi.activity_events": "powerbi.activity_events",
    "powerbi.workspace_access": "powerbi.admin_group_users",
    "fabric.admin_workspaces": "fabric.admin_workspaces",
    "fabric.items": "fabric.items",
    "fabric.tenant_settings": "fabric.tenant_settings",
}

CORE = {
    "powerbi.modified_workspaces",
    "powerbi.workspace_scanner",
    "powerbi.activity_events",
    "powerbi.capacities",
    "powerbi.workspace_access",
    "powerbi.refreshables",
    "fabric.admin_workspaces",
    "fabric.items",
    "graph.users",
    "graph.groups",
    "graph.group_members",
    "graph.user_license_assignments",
    "graph.subscribed_skus",
    "graph.group_transitive_members",
    "graph.service_principals",
    "fabric.tenant_settings",
    "powerbi.refresh_history",
    "powerbi.admin_datasets",
    "powerbi.admin_reports",
}

EXTENDED_EXTRA = {"fabric.admin_items", "powerbi.admin_unused_artifacts"}

SUPPLEMENTARY_FILES = {
    "supplementary.ownership_registry": "fixtures/smoke/supplementary/ownership_registry.json",
    "supplementary.item_permissions": "fixtures/smoke/supplementary/item_permissions.json",
    "supplementary.freshness_requirements": "fixtures/smoke/supplementary/freshness_requirements.json",
    "supplementary.gateway_architecture": "fixtures/smoke/supplementary/gateway_architecture.json",
    "supplementary.gateway_availability": "fixtures/smoke/supplementary/gateway_availability.json",
    "supplementary.incidents": "fixtures/smoke/supplementary/incidents.json",
    "supplementary.capacity_performance": "fixtures/smoke/supplementary/capacity_performance.json",
    "supplementary.license_expenditure": "fixtures/smoke/supplementary/license_expenditure.json",
    "supplementary.capacity_expenditure": "fixtures/smoke/supplementary/capacity_expenditure.json",
    "supplementary.workload_requirements": "fixtures/smoke/supplementary/workload_requirements.json",
    "supplementary.governance_policy": "fixtures/smoke/supplementary/governance_policy.json",
    "supplementary.governance_exceptions": "fixtures/smoke/supplementary/governance_exceptions.json",
    "supplementary.approved_external_admins": "fixtures/smoke/supplementary/approved_external_admins.json",
    "supplementary.adoption_targets": "fixtures/smoke/supplementary/adoption_targets.json",
    "supplementary.content_lifecycle": "fixtures/smoke/supplementary/content_lifecycle.json",
}


def normalize_path(path: str) -> str:
    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        return "{" + PLACEHOLDERS.get(name, name) + "}"

    return re.sub(r"\{([^}]+)\}", replace, path)


def execution_for(source: dict) -> dict:
    source_id = source["id"]
    classification = source["classification"]
    extraction = source.get("extraction") or {}
    dependencies = source.get("dependencies") or {}
    fanout = dependencies.get("fanout", "none")
    depends_on = list(dependencies.get("depends_on") or [])
    if classification == "supplementary":
        strategy = "supplementary_intake"
        discovery_role = "independent"
    elif classification == "telemetry":
        strategy = "external_intake"
        discovery_role = "none"
    elif source_id in {"graph.license_details", "powerbi.gateways"}:
        strategy = "unsupported"
        discovery_role = "none"
    else:
        strategy = STRATEGY_MAP.get(extraction.get("strategy"), extraction.get("strategy") or "paginated_snapshot")
        discovery_role = "dependent" if depends_on else "root"
    profiles = []
    if source_id in CORE or (classification == "supplementary" and source.get("lifecycle_status") == "current_executable"):
        profiles.extend(["core", "extended"])
    if source_id in EXTENDED_EXTRA:
        profiles.append("extended")
    resource_type = "none"
    if "workspace" in fanout:
        resource_type = "workspace"
    elif "dataset" in fanout:
        resource_type = "dataset"
    elif "report" in fanout:
        resource_type = "report"
    elif source_id.startswith("graph.group_"):
        resource_type = "group"
    required = []
    path = ((source.get("endpoint") or {}).get("path") or "")
    required.extend(re.findall(r"\{([^}]+)\}", path))
    payload = {
        "contract_version": "source-catalog-2",
        "strategy": strategy,
        "discovery_role": discovery_role,
        "resource_type": resource_type,
        "fanout": fanout,
        "required_parameters": required,
        "checkpoint_strategy": extraction.get("checkpoint_unit") or "snapshot",
        "rate_limit_policy": RATE_LIMITS.get(source_id, f"{source.get('family', 'framework')}.default"),
        "profiles": profiles,
        "optional": source.get("acquisition_viability") == "optional_preview_api" or source.get("lifecycle_status") in {"optional", "disabled_by_default"},
        "completeness": (source.get("persistence") or {}).get("missing_is_not_empty", True),
    }
    if source_id in SUPPLEMENTARY_FILES:
        payload["file"] = SUPPLEMENTARY_FILES[source_id]
    if source_id == "graph.user_license_assignments":
        payload["query"] = {"$select": "id,assignedLicenses,licenseAssignmentStates"}
    if source_id == "powerbi.refreshables":
        payload["query"] = {"$top": "100"}
    if source_id == "powerbi.activity_events":
        payload["retention_days"] = 28
        payload["overlap_days"] = 1
    if source_id == "powerbi.workspace_scanner":
        payload["batch_size"] = 100
        payload["documented_batch_limit"] = 100
    if source_id == "powerbi.modified_workspaces":
        payload["modified_since_min_minutes"] = 30
        payload["modified_since_max_days"] = 30
    return payload


def main() -> None:
    catalog = json.loads(SOURCE.read_text(encoding="utf-8"))
    catalog["catalog_version"] = "source-catalog-2"
    catalog["executable_registry"] = "config/contracts/source-catalog-2.json"
    catalog["historical_specification"] = "config/contracts/source-catalog-1.json"
    catalog["legacy_compatibility_registry"] = "config/sources.json"
    catalog["notes"] = [
        "This catalog is the DE-04 authoritative executable acquisition registry.",
        "source-catalog-1 remains the DE-02 specification.",
        "config/sources.json is a frozen historical compatibility artifact for evidence-4 replay.",
        "Preview sources remain disabled by default.",
        "Path placeholders use the catalog convention, for example {groupId}.",
    ]
    for source in catalog["sources"]:
        endpoint = source.get("endpoint")
        if isinstance(endpoint, dict) and endpoint.get("path"):
            endpoint["path"] = normalize_path(endpoint["path"])
        source["execution"] = execution_for(source)
    TARGET.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {TARGET} sources={len(catalog['sources'])}")


if __name__ == "__main__":
    main()
