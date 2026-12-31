"""Attribute-level source authority for DE-06B domains."""

from __future__ import annotations

from platform_intelligence.silver_v2.history import latest_by


AUTHORITY = {
    "workspace.name": {"preferred": "fabric.admin_workspaces", "fallback": "powerbi.workspace_scanner"},
    "workspace.capacity_id": {"preferred": "fabric.admin_workspaces", "fallback": "powerbi.workspace_scanner"},
    "workspace.type": {"preferred": "fabric.admin_workspaces", "fallback": "powerbi.workspace_scanner"},
    "workspace.state": {"preferred": "fabric.admin_workspaces", "fallback": "powerbi.workspace_scanner"},
    "workspace.description": {"preferred": "fabric.admin_workspaces", "fallback": "powerbi.workspace_scanner"},
    "workspace.domain_id": {"preferred": "fabric.admin_workspaces", "fallback": None},
    "workspace.tags": {"preferred": "fabric.admin_workspaces", "fallback": None},
    "workspace.is_on_dedicated_capacity": {"preferred": "powerbi.workspace_scanner", "fallback": "fabric.admin_workspaces"},
    "capacity.name": {"preferred": "powerbi.capacities", "fallback": None},
    "capacity.sku": {"preferred": "powerbi.capacities", "fallback": None},
    "artifact.name": {"preferred": "fabric.items", "fallback": "powerbi.workspace_scanner"},
    "report.name": {"preferred": "fabric.admin_items", "fallback": "powerbi.workspace_scanner"},
    "report.dataset_id": {"preferred": "fabric.report_definition", "fallback": "powerbi.workspace_scanner"},
    "report.endorsement": {"preferred": "fabric.admin_items", "fallback": "powerbi.workspace_scanner"},
    "semantic_model.name": {"preferred": "fabric.items", "fallback": "powerbi.workspace_scanner"},
    "directory.account_enabled": {"preferred": "graph.users", "fallback": None},
    "workspace.access.role": {"preferred": "powerbi.workspace_access", "fallback": "powerbi.workspace_scanner"},
    "artifact.permission": {"preferred": "powerbi.admin_item_permissions", "fallback": "supplementary.item_permissions"},
    "report.page.structure": {"preferred": "fabric.report_definition", "fallback": None},
    "model.schema.objects": {"preferred": "fabric.semantic_model_definition", "fallback": "powerbi.workspace_scanner"},
    "table.name": {"preferred": "fabric.semantic_model_definition", "fallback": "powerbi.workspace_scanner"},
    "measure.expression": {"preferred": "fabric.semantic_model_definition", "fallback": "powerbi.workspace_scanner"},
}


def _complete(row: dict | None) -> bool:
    return bool(row) and row.get("completeness_status") in {"complete", "complete_empty"}


def _present(value) -> bool:
    return value is not None and value != ""


def select_attribute(preferred: dict | None, fallback: dict | None, field: str) -> dict:
    preferred_value = None if preferred is None else preferred.get(field)
    fallback_value = None if fallback is None else fallback.get(field)
    if _complete(preferred) and _present(preferred_value):
        status = "authoritative"
        if _complete(fallback) and _present(fallback_value) and fallback_value != preferred_value:
            status = "conflicting"
        return {
            "value": preferred_value,
            "source_id": preferred.get("source_id"),
            "source_observation_id": preferred.get("source_observation_id"),
            "lineage_id": preferred.get("lineage_id"),
            "reconciliation_status": status,
            "competing_value": fallback_value if status == "conflicting" else None,
            "competing_source_id": fallback.get("source_id") if status == "conflicting" else None,
        }
    if _complete(fallback) and _present(fallback_value):
        return {
            "value": fallback_value,
            "source_id": fallback.get("source_id"),
            "source_observation_id": fallback.get("source_observation_id"),
            "lineage_id": fallback.get("lineage_id"),
            "reconciliation_status": "fallback",
            "competing_value": None,
            "competing_source_id": None,
        }
    chosen = preferred or fallback
    return {
        "value": preferred_value if preferred is not None else fallback_value,
        "source_id": None if chosen is None else chosen.get("source_id"),
        "source_observation_id": None if chosen is None else chosen.get("source_observation_id"),
        "lineage_id": None if chosen is None else chosen.get("lineage_id"),
        "reconciliation_status": "unresolved" if chosen is None else "missing",
        "competing_value": None,
        "competing_source_id": None,
    }


def _latest_source(rows: list[dict], source_id: str | None, cutoff: str | None) -> dict | None:
    if not source_id:
        return None
    matched = [row for row in rows if row.get("source_id") == source_id]
    selected = latest_by(matched, ("source_id",), cutoff)
    return selected[0] if selected else None


def reconcile_workspace_current(observations: list[dict], cutoff: str | None = None) -> list[dict]:
    latest = latest_by(observations, ("workspace_key", "source_id"), cutoff)
    by_workspace: dict[str, list[dict]] = {}
    for row in latest:
        by_workspace.setdefault(row["workspace_key"], []).append(row)
    current = []
    for workspace_key, rows in by_workspace.items():
        preferred = _latest_source(rows, "fabric.admin_workspaces", cutoff)
        fallback = _latest_source(rows, "powerbi.workspace_scanner", cutoff)
        chosen = dict(preferred or fallback or rows[0])
        name = select_attribute(preferred, fallback, "workspace_name")
        capacity = select_attribute(preferred, fallback, "capacity_id")
        workspace_type = select_attribute(preferred, fallback, "workspace_type")
        state = select_attribute(preferred, fallback, "workspace_state")
        description = select_attribute(preferred, fallback, "workspace_description")
        domain = select_attribute(preferred, None, "domain_id")
        tags = select_attribute(preferred, None, "workspace_tags")
        dedicated = select_attribute(fallback, preferred, "is_on_dedicated_capacity")
        chosen["workspace_key"] = workspace_key
        chosen["workspace_name"] = name["value"]
        chosen["capacity_id"] = capacity["value"]
        chosen["workspace_type"] = workspace_type["value"]
        chosen["workspace_state"] = state["value"]
        chosen["workspace_description"] = description["value"]
        chosen["domain_id"] = domain["value"]
        chosen["workspace_tags"] = tags["value"]
        chosen["is_on_dedicated_capacity"] = dedicated["value"]
        chosen["name_source_id"] = name["source_id"]
        chosen["name_source_observation_id"] = name["source_observation_id"]
        chosen["capacity_source_id"] = capacity["source_id"]
        chosen["capacity_source_observation_id"] = capacity["source_observation_id"]
        statuses = {name["reconciliation_status"], capacity["reconciliation_status"]}
        if "conflicting" in statuses:
            chosen["reconciliation_status"] = "conflicting"
        elif preferred and _complete(preferred):
            chosen["reconciliation_status"] = "authoritative"
        elif fallback:
            chosen["reconciliation_status"] = "fallback"
        else:
            chosen["reconciliation_status"] = "unresolved"
        current.append(chosen)
    return current


def reconcile_named_current(observations: list[dict], key_field: str, name_field: str, preferred_sources: tuple[str, ...], fallback_source: str, cutoff: str | None = None) -> list[dict]:
    latest = latest_by(observations, (key_field, "source_id"), cutoff)
    grouped: dict[str, list[dict]] = {}
    for row in latest:
        grouped.setdefault(row[key_field], []).append(row)
    current = []
    for key, rows in grouped.items():
        preferred = None
        for source_id in preferred_sources:
            preferred = _latest_source(rows, source_id, cutoff)
            if preferred:
                break
        fallback = _latest_source(rows, fallback_source, cutoff)
        chosen = dict(preferred or fallback or rows[0])
        selected = select_attribute(preferred, fallback, name_field)
        chosen[key_field] = key
        chosen[name_field] = selected["value"]
        chosen["name_source_id"] = selected["source_id"]
        chosen["name_source_observation_id"] = selected["source_observation_id"]
        chosen["reconciliation_status"] = selected["reconciliation_status"]
        chosen["competing_name"] = selected["competing_value"]
        current.append(chosen)
    return current
