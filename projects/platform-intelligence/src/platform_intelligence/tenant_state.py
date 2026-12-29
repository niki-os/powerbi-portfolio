"""Deterministic fictional tenant state for contract-faithful simulation."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _id(seed: int, kind: str, index: int) -> str:
    digest = hashlib.sha256(f"{seed}:{kind}:{index}".encode("utf-8")).hexdigest()
    return f"{digest[:8]}-{digest[8:12]}-{digest[12:16]}-{digest[16:20]}-{digest[20:32]}"


@dataclass
class TenantState:
    version: str
    seed: int
    simulation_time: str
    tenant_id: str
    tenant_name: str
    settings: dict
    workspaces: list[dict] = field(default_factory=list)
    capacities: list[dict] = field(default_factory=list)
    reports: list[dict] = field(default_factory=list)
    datasets: list[dict] = field(default_factory=list)
    dashboards: list[dict] = field(default_factory=list)
    dataflows: list[dict] = field(default_factory=list)
    items: list[dict] = field(default_factory=list)
    users: list[dict] = field(default_factory=list)
    groups: list[dict] = field(default_factory=list)
    memberships: list[dict] = field(default_factory=list)
    service_principals: list[dict] = field(default_factory=list)
    workspace_access: list[dict] = field(default_factory=list)
    item_permissions: list[dict] = field(default_factory=list)
    skus: list[dict] = field(default_factory=list)
    activity: list[dict] = field(default_factory=list)
    refreshes: list[dict] = field(default_factory=list)
    refreshables: list[dict] = field(default_factory=list)
    gateways: list[dict] = field(default_factory=list)
    datasources: list[dict] = field(default_factory=list)
    unused_artifacts: list[dict] = field(default_factory=list)
    page_size: int = 2

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict) -> "TenantState":
        return cls(**payload)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "TenantState":
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))


def generate_tenant_state(
    *,
    seed: int = 20261229,
    size: str = "small",
    simulation_time: str = "2026-12-15T12:00:00Z",
    version: str = "kinfield-tenant-state-1",
) -> TenantState:
    workspace_count = 3 if size == "small" else 6
    user_count = 4 if size == "small" else 8
    now = datetime.fromisoformat(simulation_time.replace("Z", "+00:00"))
    capacities = [
        {
            "id": _id(seed, "capacity", 1),
            "displayName": "Kinfield Shared",
            "sku": "F64",
            "state": "Active",
            "region": "East US",
        }
    ]
    workspaces = []
    for index in range(workspace_count):
        modified = now - timedelta(days=index * 3, hours=index)
        workspaces.append(
            {
                "id": _id(seed, "workspace", index + 1),
                "name": f"Kinfield Workspace {index + 1}",
                "type": "Workspace",
                "state": "Active",
                "isOnDedicatedCapacity": True,
                "capacityId": capacities[0]["id"],
                "modifiedDateTime": modified.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "createdDateTime": (now - timedelta(days=120 + index)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
    users = []
    sku_id = _id(seed, "sku", 1)
    for index in range(user_count):
        licensed = index < user_count - 1
        users.append(
            {
                "id": _id(seed, "user", index + 1),
                "displayName": f"Kinfield User {index + 1}",
                "userPrincipalName": f"user{index + 1}@kinfield.example",
                "mail": f"user{index + 1}@kinfield.example",
                "accountEnabled": True,
                "assignedLicenses": [{"skuId": sku_id, "disabledPlans": []}] if licensed else [],
                "licenseAssignmentStates": (
                    [
                        {
                            "skuId": sku_id,
                            "assignedByGroup": None,
                            "state": "Active",
                            "error": "None",
                        }
                    ]
                    if licensed
                    else []
                ),
            }
        )
    groups = [
        {"id": _id(seed, "group", 1), "displayName": "Kinfield Analysts", "mailEnabled": False, "securityEnabled": True},
        {"id": _id(seed, "group", 2), "displayName": "Kinfield Nested", "mailEnabled": False, "securityEnabled": True},
    ]
    service_principals = [
        {
            "id": _id(seed, "sp", 1),
            "appId": _id(seed, "app", 1),
            "displayName": "Kinfield Ingestion App",
            "servicePrincipalType": "Application",
        }
    ]
    memberships = [
        {"groupId": groups[0]["id"], "memberId": users[0]["id"], "memberType": "user"},
        {"groupId": groups[0]["id"], "memberId": users[1]["id"], "memberType": "user"},
        {"groupId": groups[0]["id"], "memberId": groups[1]["id"], "memberType": "group"},
        {"groupId": groups[1]["id"], "memberId": users[2]["id"], "memberType": "user"},
        {"groupId": groups[0]["id"], "memberId": service_principals[0]["id"], "memberType": "servicePrincipal"},
    ]
    reports = []
    datasets = []
    items = []
    workspace_access = []
    for index, workspace in enumerate(workspaces):
        dataset_id = _id(seed, "dataset", index + 1)
        report_id = _id(seed, "report", index + 1)
        datasets.append(
            {
                "id": dataset_id,
                "name": f"Model {index + 1}",
                "workspaceId": workspace["id"],
                "configuredBy": users[0]["userPrincipalName"],
                "createdDate": workspace["createdDateTime"],
            }
        )
        reports.append(
            {
                "id": report_id,
                "name": f"Report {index + 1}",
                "workspaceId": workspace["id"],
                "datasetId": dataset_id,
                "createdDateTime": workspace["createdDateTime"],
            }
        )
        items.append(
            {
                "id": report_id,
                "displayName": f"Report {index + 1}",
                "type": "Report",
                "workspaceId": workspace["id"],
            }
        )
        items.append(
            {
                "id": dataset_id,
                "displayName": f"Model {index + 1}",
                "type": "SemanticModel",
                "workspaceId": workspace["id"],
            }
        )
        workspace_access.append(
            {
                "workspaceId": workspace["id"],
                "identifier": users[0]["userPrincipalName"],
                "principalType": "User",
                "groupUserAccessRight": "Admin",
            }
        )
        workspace_access.append(
            {
                "workspaceId": workspace["id"],
                "identifier": service_principals[0]["id"],
                "principalType": "App",
                "groupUserAccessRight": "Admin" if index == 0 else "None",
            }
        )
    activity = []
    for day_offset in range(3):
        day = (now - timedelta(days=day_offset)).date().isoformat()
        for index, workspace in enumerate(workspaces):
            activity.append(
                {
                    "Id": _id(seed, "activity", day_offset * 10 + index + 1),
                    "CreationTime": f"{day}T0{index + 1}:15:00",
                    "Activity": "ViewReport",
                    "Operation": "ViewReport",
                    "UserId": users[index % len(users)]["userPrincipalName"],
                    "WorkspaceId": workspace["id"],
                    "ReportId": reports[index]["id"],
                    "DatasetId": datasets[index]["id"],
                }
            )
            activity.append(
                {
                    "Id": _id(seed, "activity-create", day_offset * 10 + index + 1),
                    "CreationTime": f"{day}T1{index}:05:00",
                    "Activity": "CreateReport",
                    "Operation": "CreateReport",
                    "UserId": users[0]["userPrincipalName"],
                    "WorkspaceId": workspace["id"],
                    "ReportId": reports[index]["id"],
                }
            )
    refreshes = []
    refreshables = []
    for index, dataset in enumerate(datasets):
        refreshes.append(
            {
                "requestId": _id(seed, "refresh", index + 1),
                "id": index + 1,
                "refreshType": "ViaApi",
                "startTime": (now - timedelta(hours=index + 1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "endTime": (now - timedelta(hours=index + 1) + timedelta(minutes=4)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "status": "Completed",
                "datasetId": dataset["id"],
                "workspaceId": dataset["workspaceId"],
            }
        )
        refreshables.append(
            {
                "id": dataset["id"],
                "name": dataset["name"],
                "kind": "Dataset",
                "startTime": refreshes[-1]["startTime"],
                "endTime": refreshes[-1]["endTime"],
                "refreshCount": 1,
                "refreshFailures": 0,
                "averageDuration": 240,
            }
        )
    return TenantState(
        version=version,
        seed=seed,
        simulation_time=simulation_time,
        tenant_id=_id(seed, "tenant", 1),
        tenant_name="Kinfield Demonstration Tenant",
        settings={
            "Service principals can access read-only admin APIs": True,
            "Service principals can use Fabric APIs": True,
            "preview_admin_items": False,
            "preview_unused_artifacts": False,
        },
        workspaces=workspaces,
        capacities=capacities,
        reports=reports,
        datasets=datasets,
        dashboards=[{"id": _id(seed, "dashboard", 1), "displayName": "Ops Dashboard", "workspaceId": workspaces[0]["id"]}],
        dataflows=[{"objectId": _id(seed, "dataflow", 1), "name": "Prep Flow", "workspaceId": workspaces[0]["id"]}],
        items=items,
        users=users,
        groups=groups,
        memberships=memberships,
        service_principals=service_principals,
        workspace_access=workspace_access,
        item_permissions=[],
        skus=[
            {
                "id": _id(seed, "subscribed-sku", 1),
                "skuId": sku_id,
                "skuPartNumber": "POWER_BI_PRO",
                "capabilityStatus": "Enabled",
                "consumedUnits": user_count - 1,
                "prepaidUnits": {"enabled": user_count, "suspended": 0, "warning": 0},
            }
        ],
        activity=activity,
        refreshes=refreshes,
        refreshables=refreshables,
        gateways=[
            {
                "id": _id(seed, "gateway", 1),
                "name": "Kinfield Gateway",
                "type": "Resource",
                "visibleTo": [service_principals[0]["id"]],
            }
        ],
        datasources=[{"datasourceId": _id(seed, "datasource", 1), "datasourceType": "Sql", "gatewayId": _id(seed, "gateway", 1)}],
        unused_artifacts=[{"artifactId": reports[-1]["id"], "artifactType": "Report", "workspaceId": workspaces[-1]["id"]}],
        page_size=2,
    )
