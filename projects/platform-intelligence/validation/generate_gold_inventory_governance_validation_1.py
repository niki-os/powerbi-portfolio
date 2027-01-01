"""Persist isolated kinfield-gold-inventory-governance-validation-1 Bronze evidence."""

from __future__ import annotations

import json
import shutil
from datetime import date, timedelta
from pathlib import Path

from generate_silver_validation_1 import TENANT, FixtureWriter

BASELINE_ID = "kinfield-gold-inventory-governance-validation-1"
RUN_ID = "gold-inventory-governance-validation-1"

T_D08 = "2026-12-08T23:59:59Z"
T_D10 = "2026-12-10T23:59:59Z"
T_D12 = "2026-12-12T23:59:59Z"
T_D14 = "2026-12-14T23:59:59Z"
T_D15 = "2026-12-15T23:59:59Z"
T_AFTER = "2026-12-16T12:00:00Z"
T_LATE = "2026-12-17T08:00:00Z"
T_OLD_OBS = "2026-12-09T23:59:59Z"

CAP = "e1000000-0000-4000-8000-000000000001"
ADMIN = "f1000000-0000-4000-8000-000000000001"
USERS = [f"f1000000-0000-4000-8000-{index:012d}" for index in range(2, 16)]
GUEST = "f1000000-0000-4000-8000-000000000099"
GROUP = "11000000-0000-4000-8000-000000000001"
OWNER2 = "f1000000-0000-4000-8000-000000000020"

WS = {
    "core": "a1000000-0000-4000-8000-000000000001",
    "rename": "a1000000-0000-4000-8000-000000000002",
    "same_a": "a1000000-0000-4000-8000-000000000003",
    "same_b": "a1000000-0000-4000-8000-000000000004",
    "stale": "a1000000-0000-4000-8000-000000000005",
    "empty": "a1000000-0000-4000-8000-000000000006",
    "partial": "a1000000-0000-4000-8000-000000000007",
    "unauth": "a1000000-0000-4000-8000-000000000008",
    "removed": "a1000000-0000-4000-8000-000000000009",
    "added": "a1000000-0000-4000-8000-000000000010",
    "t5": "a1000000-0000-4000-8000-000000000011",
    "t7": "a1000000-0000-4000-8000-000000000012",
    "t8": "a1000000-0000-4000-8000-000000000013",
    "t9": "a1000000-0000-4000-8000-000000000014",
    "dup": "a1000000-0000-4000-8000-000000000015",
    "group": "a1000000-0000-4000-8000-000000000016",
    "except": "a1000000-0000-4000-8000-000000000017",
    "noadmin": "a1000000-0000-4000-8000-000000000018",
    "guest_ok": "a1000000-0000-4000-8000-000000000019",
    "guest_absent": "a1000000-0000-4000-8000-000000000020",
    "guest_unknown": "a1000000-0000-4000-8000-000000000021",
    "personal": "a1000000-0000-4000-8000-000000000022",
    "unknown_type": "a1000000-0000-4000-8000-000000000023",
    "cleared": "a1000000-0000-4000-8000-000000000024",
    "partial_attr": "a1000000-0000-4000-8000-000000000025",
    "null_attr": "a1000000-0000-4000-8000-000000000026",
}

RPT = {
    "rename": "b1000000-0000-4000-8000-000000000001",
    "unknown_created": "b1000000-0000-4000-8000-000000000002",
    "gap_before": "b1000000-0000-4000-8000-000000000003",
    "gap_after": "b1000000-0000-4000-8000-000000000004",
    "used_today": "b1000000-0000-4000-8000-000000000005",
    "never_complete": "b1000000-0000-4000-8000-000000000006",
    "never_recent": "b1000000-0000-4000-8000-000000000014",
    "never_limited": "b1000000-0000-4000-8000-000000000007",
    "boundary90": "b1000000-0000-4000-8000-000000000008",
    "multi_owner": "b1000000-0000-4000-8000-000000000009",
    "missing_owner": "b1000000-0000-4000-8000-000000000010",
    "unknown_owner": "b1000000-0000-4000-8000-000000000011",
    "personal": "b1000000-0000-4000-8000-000000000012",
    "unresolved": "b1000000-0000-4000-8000-000000000013",
}

MDL = {
    "fresh": "c1000000-0000-4000-8000-000000000001",
    "missing_hist": "c1000000-0000-4000-8000-000000000002",
    "trunc": "c1000000-0000-4000-8000-000000000003",
    "unknown_dep": "c1000000-0000-4000-8000-000000000004",
    "stale": "c1000000-0000-4000-8000-000000000005",
}


def graph(rows):
    return {"value": rows}


def fabric(rows):
    return {"workspaces": rows, "continuationToken": None, "continuationUri": None}


def access_rows(user_ids, role="Viewer"):
    rows = [{"graphId": ADMIN, "groupUserAccessRight": "Admin", "principalType": "User"}]
    for user_id in user_ids:
        rows.append({"graphId": user_id, "groupUserAccessRight": role, "principalType": "User"})
    return rows


def workspace_row(workspace_id, name, wtype="Workspace", tags=None, omit_type=False, omit_name=False, description="validation"):
    row = {"id": workspace_id, "state": "Active", "capacityId": CAP, "description": description, "tags": tags or ["Kinfield-Governed"]}
    if not omit_name:
        row["displayName"] = name
    if not omit_type:
        row["type"] = wtype
    return row


def scanner_workspace(workspace_id, name, reports, models, wtype="Workspace"):
    return {
        "id": workspace_id,
        "name": name,
        "type": wtype,
        "state": "Active",
        "capacityId": CAP,
        "isOnDedicatedCapacity": True,
        "reports": reports,
        "datasets": models,
        "dataflows": [],
        "dashboards": [],
        "users": [],
    }


def persist_suite(runtime: Path) -> dict:
    if runtime.exists():
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    writer = FixtureWriter(runtime)
    writer.payload("powerbi.capacities", graph([{"id": CAP, "displayName": "Validation F64", "sku": "F64", "state": "Active", "region": "East US"}]), T_D08)
    users = [{"id": ADMIN, "displayName": "Validation Admin", "userPrincipalName": "admin@kinfield.example", "accountEnabled": True, "userType": "Member"}]
    for index, user_id in enumerate(USERS, start=1):
        users.append({"id": user_id, "displayName": f"Validation User {index}", "userPrincipalName": f"user{index}@kinfield.example", "accountEnabled": True, "userType": "Member"})
    users.append({"id": GUEST, "displayName": "Validation Guest", "userPrincipalName": "guest@kinfield.example", "accountEnabled": True, "userType": "Guest"})
    users.append({"id": OWNER2, "displayName": "Second Owner", "userPrincipalName": "owner2@kinfield.example", "accountEnabled": True, "userType": "Member"})
    writer.payload("graph.users", graph(users), T_D08)
    writer.payload("graph.groups", graph([{"id": GROUP, "displayName": "Validation Group", "securityEnabled": True}]), T_D08)
    writer.payload("graph.service_principals", graph([]), T_D08)

    early_workspaces = [
        workspace_row(WS["core"], "Core Workspace"),
        workspace_row(WS["rename"], "Original Rename Workspace"),
        workspace_row(WS["same_a"], "Shared Display Name"),
        workspace_row(WS["same_b"], "Shared Display Name"),
        workspace_row(WS["cleared"], "Cleared Name Workspace", description="keep"),
        workspace_row(WS["partial_attr"], "Partial Attribute Workspace", description="original description"),
        workspace_row(WS["null_attr"], "Null Attribute Workspace", description="keep description"),
    ]
    writer.payload("fabric.admin_workspaces", fabric(early_workspaces), T_D08)
    writer.payload(
        "powerbi.workspace_scanner",
        {"workspaces": [scanner_workspace(row["id"], row.get("displayName") or "unnamed", [], []) for row in early_workspaces]},
        T_D08,
    )

    assess_workspaces = [
        workspace_row(WS["core"], "Core Workspace"),
        workspace_row(WS["rename"], "Renamed Workspace"),
        workspace_row(WS["same_a"], "Shared Display Name"),
        workspace_row(WS["same_b"], "Shared Display Name"),
        workspace_row(WS["stale"], "Stale Access Workspace"),
        workspace_row(WS["empty"], "Empty Access Workspace"),
        workspace_row(WS["partial"], "Partial Access Workspace"),
        workspace_row(WS["unauth"], "Unauthorized Access Workspace"),
        workspace_row(WS["removed"], "Removed Assignment Workspace"),
        workspace_row(WS["added"], "Added After Workspace"),
        workspace_row(WS["t5"], "Threshold Five"),
        workspace_row(WS["t7"], "Threshold Seven"),
        workspace_row(WS["t8"], "Threshold Eight"),
        workspace_row(WS["t9"], "Threshold Nine"),
        workspace_row(WS["dup"], "Duplicate Assignment Workspace"),
        workspace_row(WS["group"], "Group Exclusion Workspace"),
        workspace_row(WS["except"], "Exception Workspace"),
        workspace_row(WS["noadmin"], "Missing Admin Workspace", tags=["other"]),
        workspace_row(WS["guest_ok"], "Approved Guest Workspace"),
        workspace_row(WS["guest_absent"], "Absent Guest Approval Workspace"),
        workspace_row(WS["guest_unknown"], "Unknown Guest Approval Workspace"),
        workspace_row(WS["personal"], "Personal Workspace", wtype="Personal", tags=[]),
        workspace_row(WS["cleared"], "", description=""),
        {**workspace_row(WS["null_attr"], "Null Attribute Workspace"), "description": None},
    ]
    writer.payload(
        "fabric.admin_workspaces",
        fabric([workspace_row(WS["partial_attr"], "Partial Attribute Workspace", omit_name=True, description=None)]),
        T_D15,
        completeness="partial",
    )
    writer.payload("fabric.admin_workspaces", fabric(assess_workspaces), T_D15)
    writer.payload(
        "fabric.admin_workspaces",
        fabric([
            workspace_row(WS["unknown_type"], "Unknown Type Workspace", omit_type=True),
            workspace_row(WS["core"], "Core Workspace"),
            workspace_row(WS["guest_unknown"], "Unknown Guest Approval Workspace"),
        ]),
        T_D12,
        completeness="partial",
    )
    writer.payload(
        "fabric.admin_workspaces",
        fabric([workspace_row(WS["rename"], "Late Older Name")]),
        T_LATE,
        observed=T_OLD_OBS,
        completeness="complete",
    )

    reports = [
        {"id": RPT["rename"], "name": "Rename Report", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-06-01T00:00:00Z", "users": [{"graphId": ADMIN, "reportUserAccessRight": "Read", "principalType": "User"}]},
        {"id": RPT["unknown_created"], "name": "Unknown Creation Report", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "users": []},
        {"id": RPT["gap_before"], "name": "Gap Before Report", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-06-01T00:00:00Z", "users": []},
        {"id": RPT["gap_after"], "name": "Gap After Report", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-06-01T00:00:00Z", "users": []},
        {"id": RPT["used_today"], "name": "Used Today Report", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-06-01T00:00:00Z", "users": []},
        {"id": RPT["never_complete"], "name": "Never Used Complete", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-06-01T00:00:00Z", "users": []},
        {"id": RPT["never_recent"], "name": "Never Used Recent", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-12-13T00:00:00Z", "users": []},
        {"id": RPT["never_limited"], "name": "Never Used Limited", "datasetId": MDL["stale"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-11-20T00:00:00Z", "users": []},
        {"id": RPT["boundary90"], "name": "Boundary Ninety", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-09-16T00:00:00Z", "users": []},
        {"id": RPT["multi_owner"], "name": "Multi Owner Report", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-06-01T00:00:00Z", "users": []},
        {"id": RPT["missing_owner"], "name": "Missing Owner Report", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-06-01T00:00:00Z", "users": []},
        {"id": RPT["unknown_owner"], "name": "Unknown Owner Report", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-06-01T00:00:00Z", "users": []},
        {"id": RPT["unresolved"], "name": "Unresolved Report", "datasetWorkspaceId": WS["core"], "createdDateTime": "2026-06-01T00:00:00Z", "users": []},
    ]
    models = [
        {"id": MDL["fresh"], "name": "Fresh Model", "isRefreshable": True, "targetStorageMode": "Import", "users": []},
        {"id": MDL["missing_hist"], "name": "Missing History Model", "isRefreshable": True, "targetStorageMode": "Import", "users": []},
        {"id": MDL["trunc"], "name": "Truncated History Model", "isRefreshable": True, "targetStorageMode": "Import", "users": []},
        {"id": MDL["unknown_dep"], "name": "Unknown Dependency Model", "isRefreshable": True, "targetStorageMode": "Import", "users": []},
        {"id": MDL["stale"], "name": "Stale Model", "isRefreshable": True, "targetStorageMode": "Import", "users": []},
    ]
    writer.payload(
        "powerbi.workspace_scanner",
        {
            "workspaces": [
                scanner_workspace(WS["core"], "Core Workspace", reports, models),
                scanner_workspace(WS["rename"], "Renamed Workspace", [{"id": RPT["rename"], "name": "Rename Report Renamed", "datasetId": MDL["fresh"], "datasetWorkspaceId": WS["core"], "users": []}], []),
                scanner_workspace(WS["personal"], "Personal Workspace", [{"id": RPT["personal"], "name": "Personal Report", "users": [{"graphId": USERS[0], "reportUserAccessRight": "Read", "principalType": "User"}]}], [], "Personal"),
            ]
        },
        T_D15,
    )
    writer.payload("fabric.items", graph([{"id": item["id"], "displayName": item["name"], "type": "Report", "workspaceId": WS["core"]} for item in reports] + [{"id": item["id"], "displayName": item["name"], "type": "SemanticModel", "workspaceId": WS["core"]} for item in models]), T_D15, resource_id=WS["core"], workspace_id=WS["core"])
    writer.payload("fabric.items", graph([{"id": RPT["rename"], "displayName": "Rename Report Renamed", "type": "Report", "workspaceId": WS["rename"]}]), T_D15, resource_id=WS["rename"], workspace_id=WS["rename"])

    def persist_access(workspace_id, rows, when, completeness="complete"):
        writer.payload("powerbi.workspace_access", graph(rows), when, resource_id=workspace_id, completeness=completeness)

    persist_access(WS["core"], access_rows(USERS[:2]), T_D15)
    persist_access(WS["rename"], access_rows(USERS[:1]), T_D10)
    persist_access(WS["rename"], access_rows(USERS[:1]), T_D15)
    persist_access(WS["same_a"], access_rows(USERS[:1]), T_D15)
    persist_access(WS["same_b"], access_rows(USERS[:1]), T_D15)
    persist_access(WS["stale"], access_rows(USERS[:11]), T_D14)
    persist_access(WS["empty"], [], T_D15)
    persist_access(WS["partial"], access_rows(USERS[:3]), T_D15, completeness="partial")
    writer.outcome("powerbi.workspace_access", T_D15, resource_id=WS["unauth"], completeness="unauthorized", status_code=403)
    persist_access(WS["removed"], access_rows(USERS[:2]), T_D10)
    persist_access(WS["removed"], access_rows(USERS[:1]), T_D15)
    persist_access(WS["added"], access_rows(USERS[:1]), T_D15)
    persist_access(WS["added"], access_rows(USERS[:4]), T_AFTER)
    persist_access(WS["t5"], access_rows(USERS[:5]), T_D15)
    persist_access(WS["t7"], access_rows(USERS[:7]), T_D15)
    persist_access(WS["t8"], access_rows(USERS[:8]), T_D15)
    persist_access(WS["t9"], access_rows(USERS[:9]), T_D15)
    persist_access(WS["dup"], access_rows(USERS[:2]) + [{"graphId": USERS[0], "groupUserAccessRight": "Viewer", "principalType": "User"}], T_D15)
    persist_access(WS["group"], access_rows(USERS[:1]) + [{"graphId": GROUP, "groupUserAccessRight": "Member", "principalType": "Group"}], T_D15)
    persist_access(WS["except"], access_rows(USERS[:9]), T_D15)
    persist_access(WS["noadmin"], [{"graphId": USERS[0], "groupUserAccessRight": "Viewer", "principalType": "User"}], T_D15)
    persist_access(WS["guest_ok"], access_rows([]) + [{"graphId": GUEST, "groupUserAccessRight": "Admin", "principalType": "User"}], T_D15)
    persist_access(WS["guest_absent"], access_rows([]) + [{"graphId": GUEST, "groupUserAccessRight": "Admin", "principalType": "User"}], T_D15)
    persist_access(WS["guest_unknown"], access_rows([]) + [{"graphId": GUEST, "groupUserAccessRight": "Admin", "principalType": "User"}], T_D12)
    persist_access(WS["guest_unknown"], access_rows([]) + [{"graphId": GUEST, "groupUserAccessRight": "Admin", "principalType": "User"}], T_D15)
    persist_access(WS["personal"], [{"graphId": ADMIN, "groupUserAccessRight": "Admin", "principalType": "User"}], T_D15)
    persist_access(WS["cleared"], access_rows(USERS[:1]), T_D15)
    persist_access(WS["partial_attr"], access_rows(USERS[:1]), T_D15)
    persist_access(WS["null_attr"], access_rows(USERS[:1]), T_D15)
    persist_access(WS["core"], access_rows(USERS[:2]), T_D08)
    persist_access(WS["rename"], access_rows(USERS[:1]), T_D08)

    writer.payload("supplementary.item_permissions", {"records": [
        {"item_id": RPT["rename"], "graphId": ADMIN, "permission": "Read", "effective_from": "2026-06-01"},
        {"item_id": RPT["personal"], "graphId": USERS[0], "permission": "Read", "effective_from": "2026-12-01"},
    ]}, T_D15, origin="supplementary")
    writer.payload("supplementary.governance_policy", {"document": {"policy_id": "gold-validation-policy", "version": "kinfield-gold-validation-policy-1", "max_direct_users": 8, "required_workspace_tag": "Kinfield-Governed", "unused_observation_days": 90}}, T_D08, origin="supplementary")
    writer.payload("supplementary.governance_exceptions", {"records": [
        {"exception_id": "ex-direct-9", "exception_type": "direct_user_limit", "workspace_id": WS["except"], "approval_status": "approved", "effective_from": "2026-12-01", "effective_to": "2026-12-31", "policy_id": "gold-validation-policy"},
        {"exception_id": "ex-unknown", "exception_type": "direct_user_limit", "workspace_id": WS["t9"], "approval_status": "unknown", "effective_from": "2026-12-01", "policy_id": "gold-validation-policy"},
        {"exception_id": "ex-expired", "exception_type": "direct_user_limit", "workspace_id": WS["t8"], "approval_status": "approved", "effective_from": "2026-11-01", "effective_to": "2026-11-30", "policy_id": "gold-validation-policy"},
    ]}, T_D08, origin="supplementary")
    writer.payload("supplementary.approved_external_admins", {"records": [
        {"principal_id": GUEST, "workspace_id": WS["guest_ok"], "approval_status": "approved", "effective_from": "2026-12-01"},
    ]}, T_D15, origin="supplementary")
    writer.payload("supplementary.approved_external_admins", {"records": []}, T_D12, origin="supplementary", completeness="partial")
    writer.payload("supplementary.ownership_registry", {"records": [
        {"item_id": RPT["rename"], "owner_principal_id": ADMIN, "owner_kind": "user", "owner_status": "active", "item_type": "report", "effective_from": "2026-06-01"},
        {"item_id": RPT["multi_owner"], "owner_principal_id": ADMIN, "owner_kind": "user", "owner_status": "active", "item_type": "report", "effective_from": "2026-06-01"},
        {"item_id": RPT["multi_owner"], "owner_principal_id": OWNER2, "owner_kind": "user", "owner_status": "active", "item_type": "report", "effective_from": "2026-06-01"},
        {"item_id": RPT["unknown_owner"], "owner_principal_id": USERS[1], "owner_kind": "user", "owner_status": "unknown", "item_type": "report", "effective_from": "2026-06-01"},
        {"item_id": MDL["fresh"], "owner_principal_id": ADMIN, "owner_kind": "user", "owner_status": "active", "item_type": "semantic_model", "effective_from": "2026-06-01"},
    ]}, T_D15, origin="supplementary")
    writer.payload("supplementary.content_lifecycle", {"records": [
        {"content_id": RPT["rename"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["rename"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": RPT["unknown_created"], "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": RPT["gap_before"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": RPT["gap_after"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": RPT["used_today"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": RPT["never_complete"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": RPT["never_recent"], "created_at": "2026-12-13T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-12-13"},
        {"content_id": RPT["never_limited"], "created_at": "2026-11-20T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-11-20"},
        {"content_id": RPT["boundary90"], "created_at": "2026-09-16T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-09-16"},
        {"content_id": RPT["multi_owner"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": RPT["missing_owner"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": RPT["unknown_owner"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": RPT["unresolved"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": RPT["personal"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["personal"], "content_type": "report", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": MDL["fresh"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "semantic_model", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": MDL["missing_hist"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "semantic_model", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": MDL["trunc"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "semantic_model", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": MDL["unknown_dep"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "semantic_model", "lifecycle_status": "active", "effective_from": "2026-06-01"},
        {"content_id": MDL["stale"], "created_at": "2026-06-01T00:00:00Z", "workspace_id": WS["core"], "content_type": "semantic_model", "lifecycle_status": "active", "effective_from": "2026-06-01"},
    ]}, T_D15, origin="supplementary")
    writer.payload("supplementary.freshness_requirements", {"records": [
        {"model_id": MDL["fresh"], "refresh_dependent": True, "max_age_hours": 24, "freshness_class": "daily", "effective_from": "2026-06-01"},
        {"model_id": MDL["missing_hist"], "refresh_dependent": True, "max_age_hours": 24, "freshness_class": "daily", "effective_from": "2026-06-01"},
        {"model_id": MDL["trunc"], "refresh_dependent": True, "max_age_hours": 24, "freshness_class": "daily", "effective_from": "2026-06-01"},
        {"model_id": MDL["unknown_dep"], "max_age_hours": 24, "freshness_class": "daily", "effective_from": "2026-06-01"},
        {"model_id": MDL["stale"], "refresh_dependent": True, "max_age_hours": 168, "freshness_class": "weekly", "effective_from": "2026-06-01"},
    ]}, T_D08, origin="supplementary")
    writer.payload("supplementary.employment_status", {"records": [
        {"principal_id": ADMIN, "employment_status": "active"},
        {"principal_id": OWNER2, "employment_status": "active"},
    ]}, T_D08, origin="supplementary")
    writer.payload("powerbi.refresh_history", graph([{"requestId": "req-fresh", "datasetId": MDL["fresh"], "refreshType": "ViaApi", "startTime": "2026-12-15T01:00:00Z", "endTime": "2026-12-15T01:10:00Z", "status": "Completed"}]), T_D15, resource_id=MDL["fresh"])
    writer.payload("powerbi.refresh_history", graph([]), T_D15, resource_id=MDL["missing_hist"])
    writer.payload("powerbi.refresh_history", {"value": [{"requestId": "req-trunc", "datasetId": MDL["trunc"], "refreshType": "ViaApi", "startTime": "2026-12-01T01:00:00Z", "endTime": "2026-12-01T01:10:00Z", "status": "Completed"}], "@odata.nextLink": "https://example.invalid/next"}, T_D15, resource_id=MDL["trunc"], completeness="partial")
    writer.payload("powerbi.refresh_history", graph([{"requestId": "req-stale", "datasetId": MDL["stale"], "refreshType": "ViaApi", "startTime": "2026-12-01T01:00:00Z", "endTime": "2026-12-01T01:10:00Z", "status": "Completed"}]), T_D15, resource_id=MDL["stale"])
    writer.payload("powerbi.refreshables", graph([]), T_D15)

    start = date(2026, 9, 16)
    end = date(2026, 12, 15)
    cursor = start
    while cursor <= end:
        day = cursor.isoformat()
        events = []
        if day == "2026-12-15":
            events.append({"Id": "evt-gap-before", "CreationTime": "2026-12-15T08:55:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": "admin@kinfield.example", "WorkspaceId": WS["core"], "ReportId": RPT["gap_before"], "DatasetId": MDL["fresh"]})
            events.append({"Id": "evt-used-today", "CreationTime": "2026-12-15T09:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": "admin@kinfield.example", "WorkspaceId": WS["core"], "ReportId": RPT["used_today"], "DatasetId": MDL["fresh"]})
            events.append({"Id": "evt-unresolved", "CreationTime": "2026-12-15T10:00:00Z", "Operation": "ExportReport", "Activity": "ExportReport", "UserId": "admin@kinfield.example", "WorkspaceId": WS["core"], "ReportId": RPT["unresolved"]})
        if day == "2026-12-10":
            events.append({"Id": "evt-gap-after", "CreationTime": "2026-12-10T08:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": "admin@kinfield.example", "WorkspaceId": WS["core"], "ReportId": RPT["gap_after"], "DatasetId": MDL["fresh"]})
        if day in {"2026-10-01", "2026-12-12"}:
            writer.outcome("powerbi.activity_events", f"{day}T23:59:59Z", resource_id=day, completeness="failed", status_code=500)
        else:
            writer.payload("powerbi.activity_events", {"activityEventEntities": events, "continuationToken": None}, f"{day}T23:59:59Z", resource_id=day)
        cursor += timedelta(days=1)

    observations = writer.layer.select()["observations"]
    summary = {
        "baseline_id": BASELINE_ID,
        "observation_count": len(observations),
        "workspaces": WS,
        "reports": RPT,
        "models": MDL,
        "generation": "deterministic fictional Bronze evidence",
    }
    (runtime / "generation-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    runtime = Path(__file__).resolve().parents[1] / "runtime" / "gold-validation-bronze"
    print(json.dumps(persist_suite(runtime), indent=2))


if __name__ == "__main__":
    main()
