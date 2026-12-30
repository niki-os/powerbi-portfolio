"""Attribute-level source authority."""

from __future__ import annotations

from platform_intelligence.silver_v2.history import latest_by


AUTHORITY = {
    "workspace.name": {"preferred": "fabric.admin_workspaces", "fallback": "powerbi.workspace_scanner"},
    "workspace.capacity_id": {"preferred": "fabric.admin_workspaces", "fallback": "powerbi.workspace_scanner"},
    "report.dataset_id": {"preferred": "fabric.report_definition", "fallback": "powerbi.workspace_scanner"},
    "artifact.name": {"preferred": "fabric.items", "fallback": "powerbi.workspace_scanner"},
}


def reconcile_workspace_current(observations: list[dict], cutoff: str | None = None) -> list[dict]:
    latest = latest_by(observations, ("workspace_key", "source_id"), cutoff)
    by_workspace: dict[str, list[dict]] = {}
    for row in latest:
        by_workspace.setdefault(row["workspace_key"], []).append(row)
    current = []
    for workspace_key, rows in by_workspace.items():
        preferred = next((row for row in rows if row.get("source_id") == "fabric.admin_workspaces" and row.get("completeness_status") == "complete"), None)
        fallback = next((row for row in rows if row.get("source_id") == "powerbi.workspace_scanner"), None)
        chosen = dict(preferred or fallback or rows[0])
        if preferred and fallback:
            if not chosen.get("workspace_name"):
                chosen["workspace_name"] = fallback.get("workspace_name")
            if not chosen.get("capacity_id"):
                chosen["capacity_id"] = fallback.get("capacity_id")
            if chosen.get("is_on_dedicated_capacity") is None:
                chosen["is_on_dedicated_capacity"] = fallback.get("is_on_dedicated_capacity")
            if not chosen.get("workspace_type"):
                chosen["workspace_type"] = fallback.get("workspace_type")
            if not chosen.get("workspace_state"):
                chosen["workspace_state"] = fallback.get("workspace_state")
            if chosen.get("workspace_name") and fallback.get("workspace_name") and chosen["workspace_name"] != fallback["workspace_name"]:
                chosen["reconciliation_status"] = "conflicting"
            else:
                chosen["reconciliation_status"] = "authoritative"
        elif preferred:
            chosen["reconciliation_status"] = "authoritative"
        elif fallback:
            chosen["reconciliation_status"] = "fallback"
        else:
            chosen["reconciliation_status"] = "unresolved"
        chosen["workspace_key"] = workspace_key
        current.append(chosen)
    return current
