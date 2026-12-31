"""Source-specific extraction. Nested definition contents are parsed by silver_v2.parsers."""

from __future__ import annotations

ARTIFACT_TYPE_MAP = {
    "Report": "Report",
    "PowerBIReport": "Report",
    "PaginatedReport": "Report",
    "SemanticModel": "SemanticModel",
    "Dataset": "SemanticModel",
    "Dashboard": "Dashboard",
    "Dataflow": "Dataflow",
}


def scanner_result(payload: object) -> dict | None:
    if isinstance(payload, dict) and isinstance(payload.get("workspaces"), list):
        return payload
    return None


def values(payload: object) -> list[dict]:
    if isinstance(payload, dict) and isinstance(payload.get("value"), list):
        return [item for item in payload["value"] if isinstance(item, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("workspaces"), list):
        return [item for item in payload["workspaces"] if isinstance(item, dict)]
    return []


def records(payload: object) -> list[dict]:
    if isinstance(payload, dict) and isinstance(payload.get("records"), list):
        return [item for item in payload["records"] if isinstance(item, dict)]
    return []


def artifact_type(raw: str | None) -> str:
    if not raw:
        return "Unknown"
    return ARTIFACT_TYPE_MAP.get(raw, raw)


def workspace_tags(workspace: dict) -> str | None:
    tags = workspace.get("tags")
    if tags is None:
        return None
    if isinstance(tags, list):
        return ",".join(str(item) for item in tags)
    return str(tags)


def graph_member_type(item: dict) -> str:
    odata = str(item.get("@odata.type") or "")
    if odata.endswith(".user"):
        return "User"
    if odata.endswith(".group"):
        return "Group"
    if odata.endswith(".servicePrincipal"):
        return "ServicePrincipal"
    return "Unknown"
