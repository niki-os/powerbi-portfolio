"""Persist the isolated kinfield-silver-validation-1 Bronze fixture suite."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from platform_intelligence.bronze_layer import BronzeEvidenceLayer
from platform_intelligence.bronze_observations import build_observation

BASELINE_ID = "kinfield-silver-validation-1"
RUN_ID = "silver-validation-1"
TENANT = "kinfield-fictional"

T1 = "2026-12-10T10:00:00Z"
T2 = "2026-12-12T10:00:00Z"
T3 = "2026-12-14T10:00:00Z"
T4 = "2026-12-16T10:00:00Z"
T5 = "2026-12-17T10:00:00Z"
T6 = "2026-12-18T10:00:00Z"
T_LATE_OBSERVED = "2026-12-11T10:00:00Z"

WS_A = "a1111111-1111-4111-8111-111111111111"
WS_B = "a2222222-2222-4222-8222-222222222222"
WS_C = "a3333333-3333-4333-8333-333333333333"
RPT_A = "b1111111-1111-4111-8111-111111111111"
RPT_B = "b2222222-2222-4222-8222-222222222222"
MDL_A = "c1111111-1111-4111-8111-111111111111"
MDL_B = "c2222222-2222-4222-8222-222222222222"
LH_A = "d4444444-4444-4444-8444-444444444444"
DF_A = "d5555555-5555-4555-8555-555555555555"
CAP_1 = "e1111111-1111-4111-8111-111111111111"
CAP_2 = "e2222222-2222-4222-8222-222222222222"
USER_1 = "f1111111-1111-4111-8111-111111111111"
USER_2 = "f2222222-2222-4222-8222-222222222222"
USER_DUP = "f3333333-3333-4333-8333-333333333333"
SP_1 = "99999999-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
APP_1 = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
GRP_MEMBERS = "11111111-aaaa-4111-8111-111111111111"
GRP_EMPTY = "22222222-aaaa-4222-8222-222222222222"
GRP_PARTIAL = "33333333-aaaa-4333-8333-333333333333"
GRP_MISSING = "44444444-aaaa-4444-8444-444444444444"
GRP_UNAUTH = "55555555-aaaa-4555-8555-555555555555"
PLACEHOLDER_ITEM = "22222222-2222-4222-8222-222222222222"
UNRESOLVED = "66666666-6666-4666-8666-666666666666"


class FixtureWriter:
    def __init__(self, runtime: Path):
        self.layer = BronzeEvidenceLayer(runtime)
        self.sequence = 0

    def payload(self, source_id: str, body: dict, available: str, *, resource_id: str = "", completeness: str = "complete", status_code: int = 200, origin: str = "simulated_api", observed: str | None = None, workspace_id: str | None = None) -> dict:
        self.sequence += 1
        encoded = json.dumps(body, sort_keys=True).encode("utf-8")
        metadata = {
            "extracted_at": available,
            "acquired_at": available,
            "evidence_availability_time": available,
            "source_observation_time": observed or available,
            "tenant_id": TENANT,
            "evidence_origin": origin,
            "origin": origin,
            "resource_id": resource_id,
            "workspace_id": workspace_id,
            "period": "validation",
        }
        return self.layer.persist_payload(
            source_id=source_id,
            period="validation",
            run_id=RUN_ID,
            sequence=self.sequence,
            body=encoded,
            metadata=metadata,
            status_code=status_code,
            resource_id=resource_id,
            completeness=completeness,
        )

    def outcome(self, source_id: str, available: str, *, resource_id: str, completeness: str, status_code: int, observed: str | None = None) -> dict:
        self.sequence += 1
        metadata = {
            "extracted_at": available,
            "acquired_at": available,
            "evidence_availability_time": available,
            "source_observation_time": observed or available,
            "tenant_id": TENANT,
            "evidence_origin": "simulated_api",
            "origin": "simulated_api",
            "resource_id": resource_id,
            "period": "validation",
        }
        observation = build_observation(
            run_id=RUN_ID,
            source_id=source_id,
            sequence=self.sequence,
            body=None,
            metadata=metadata,
            payload_ref=None,
            status_code=status_code,
            completeness=completeness,
            resource_id=resource_id,
            origin="simulated_api",
        )
        self.layer.persist_outcome(observation)
        return observation


def fabric_workspaces(rows: list[dict]) -> dict:
    return {"workspaces": rows, "continuationToken": None, "continuationUri": None}


def scanner(workspaces: list[dict]) -> dict:
    return {"workspaces": workspaces}


def graph(rows: list[dict]) -> dict:
    return {"value": rows}


def persist_suite(runtime: Path, through: str = T6) -> dict:
    if runtime.exists():
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    writer = FixtureWriter(runtime)

    writer.payload("powerbi.capacities", graph([
        {"id": CAP_1, "displayName": "Kinfield Validation F64", "sku": "F64", "state": "Active", "region": "East US"},
        {"id": CAP_2, "displayName": "Kinfield Validation F32", "sku": "F32", "state": "Active", "region": "West US"},
    ]), T1)
    writer.payload("graph.users", graph([
        {"id": USER_1, "displayName": "Alex Shared", "userPrincipalName": "alex.shared@kinfield.example", "mail": "alex.shared@kinfield.example", "accountEnabled": True},
        {"id": USER_2, "displayName": "Blair Member", "userPrincipalName": "blair.member@kinfield.example", "mail": "blair.member@kinfield.example", "accountEnabled": True},
        {"id": USER_DUP, "displayName": "Alex Shared", "userPrincipalName": "alex.duplicate@kinfield.example", "mail": "alex.duplicate@kinfield.example", "accountEnabled": True},
    ]), T1)
    writer.payload("graph.groups", graph([
        {"id": GRP_MEMBERS, "displayName": "Validation Members", "securityEnabled": True, "mailEnabled": False},
        {"id": GRP_EMPTY, "displayName": "Validation Empty", "securityEnabled": True, "mailEnabled": False},
        {"id": GRP_PARTIAL, "displayName": "Validation Partial", "securityEnabled": True, "mailEnabled": False},
        {"id": GRP_MISSING, "displayName": "Validation Missing", "securityEnabled": True, "mailEnabled": False},
        {"id": GRP_UNAUTH, "displayName": "Validation Unauthorized", "securityEnabled": True, "mailEnabled": False},
    ]), T1)
    writer.payload("graph.service_principals", graph([
        {"id": SP_1, "displayName": "Validation App", "appId": APP_1, "servicePrincipalType": "Application", "accountEnabled": True},
    ]), T1)
    writer.payload("fabric.admin_workspaces", fabric_workspaces([
        {"id": WS_A, "displayName": "Alpha Workspace", "type": "Workspace", "state": "Active", "capacityId": CAP_1, "description": "Original alpha", "domainId": "domain-alpha", "tags": ["finance", "validation"]},
        {"id": WS_B, "displayName": "Alpha Workspace", "type": "Workspace", "state": "Active", "description": "Duplicate display name", "domainId": "domain-beta", "tags": ["ops"]},
        {"id": WS_C, "displayName": "Gamma Workspace", "type": "Workspace", "state": "Active", "capacityId": CAP_1, "description": "Will be deleted", "domainId": "domain-gamma", "tags": []},
    ]), T1)
    writer.payload("powerbi.workspace_scanner", scanner([
        {
            "id": WS_A,
            "name": "Alpha Workspace",
            "type": "Workspace",
            "state": "Active",
            "capacityId": CAP_1,
            "isOnDedicatedCapacity": True,
            "description": "Original alpha",
            "reports": [{
                "id": RPT_A,
                "name": "Shared Report",
                "datasetId": MDL_A,
                "datasetWorkspaceId": WS_A,
                "reportType": "PowerBIReport",
                "format": "PBIR",
                "createdBy": "alex.shared@kinfield.example",
                "createdDateTime": "2026-12-01T00:00:00Z",
                "modifiedBy": "alex.shared@kinfield.example",
                "endorsementDetails": {"endorsement": "Promoted"},
                "sensitivityLabel": {"labelId": "label-internal"},
                "users": [{"graphId": USER_1, "reportUserAccessRight": "Read", "principalType": "User"}],
            }],
            "datasets": [{
                "id": MDL_A,
                "name": "Alpha Model",
                "description": "Alpha semantic model",
                "configuredBy": "alex.shared@kinfield.example",
                "targetStorageMode": "Import",
                "schemaRetrievalError": None,
                "schemaMayNotBeUpToDate": False,
                "users": [{"graphId": USER_1, "datasetUserAccessRight": "Read", "principalType": "User"}],
            }],
            "dataflows": [{"objectId": DF_A, "name": "Alpha Flow"}],
            "dashboards": [],
            "users": [
                {"graphId": USER_1, "groupUserAccessRight": "Admin", "principalType": "User"},
                {"graphId": GRP_MEMBERS, "groupUserAccessRight": "Member", "principalType": "Group"},
            ],
        },
        {
            "id": WS_B,
            "name": "Alpha Workspace",
            "type": "Workspace",
            "state": "Active",
            "capacityId": CAP_1,
            "isOnDedicatedCapacity": True,
            "reports": [{
                "id": RPT_B,
                "name": "Shared Report",
                "datasetId": MDL_A,
                "datasetWorkspaceId": WS_A,
                "reportType": "PowerBIReport",
                "createdBy": "blair.member@kinfield.example",
                "createdDateTime": "2026-12-02T00:00:00Z",
                "modifiedBy": "blair.member@kinfield.example",
                "users": [{"graphId": UNRESOLVED, "reportUserAccessRight": "Read", "principalType": "User"}],
            }],
            "datasets": [{
                "id": MDL_B,
                "name": "Beta Model",
                "configuredBy": "blair.member@kinfield.example",
                "targetStorageMode": "DirectQuery",
                "users": [],
            }],
            "dataflows": [],
            "dashboards": [],
            "users": [{"graphId": USER_2, "groupUserAccessRight": "Contributor", "principalType": "User"}],
        },
        {
            "id": WS_C,
            "name": "Gamma Workspace",
            "type": "Workspace",
            "state": "Active",
            "capacityId": CAP_1,
            "isOnDedicatedCapacity": True,
            "reports": [],
            "datasets": [],
            "dataflows": [],
            "dashboards": [],
            "users": [{"graphId": USER_1, "groupUserAccessRight": "Admin", "principalType": "User"}],
        },
        {
            "name": "Nameless Workspace",
            "type": "Workspace",
            "state": "Active",
            "reports": [],
            "datasets": [],
            "users": [],
        },
    ]), T1)
    writer.payload("fabric.items", graph([
        {"id": RPT_A, "displayName": "Shared Report", "type": "Report", "workspaceId": WS_A},
        {"id": MDL_A, "displayName": "Alpha Model", "type": "SemanticModel", "workspaceId": WS_A, "description": "Alpha semantic model"},
        {"id": LH_A, "displayName": "Alpha Lakehouse", "type": "Lakehouse", "workspaceId": WS_A},
        {"id": DF_A, "displayName": "Alpha Flow", "type": "Dataflow", "workspaceId": WS_A},
    ]), T1, resource_id=WS_A, workspace_id=WS_A)
    writer.payload("fabric.items", graph([
        {"id": RPT_B, "displayName": "Shared Report", "type": "Report", "workspaceId": WS_B},
        {"id": MDL_B, "displayName": "Beta Model", "type": "SemanticModel", "workspaceId": WS_B},
    ]), T1, resource_id=WS_B, workspace_id=WS_B)
    writer.payload("powerbi.workspace_access", graph([
        {"graphId": USER_1, "groupUserAccessRight": "Admin", "principalType": "User"},
        {"graphId": GRP_MEMBERS, "groupUserAccessRight": "Member", "principalType": "Group"},
        {"graphId": USER_1, "workspaceRole": "UnknownRole", "principalType": "User"},
    ]), T1, resource_id=WS_A)
    writer.payload("powerbi.workspace_access", graph([
        {"graphId": USER_2, "groupUserAccessRight": "Contributor", "principalType": "User"},
    ]), T1, resource_id=WS_B)
    writer.payload("graph.group_members", graph([
        {"id": USER_1, "displayName": "Alex Shared", "@odata.type": "#microsoft.graph.user"},
    ]), T1, resource_id=GRP_MEMBERS)
    writer.payload("graph.group_transitive_members", graph([
        {"id": USER_1, "displayName": "Alex Shared", "@odata.type": "#microsoft.graph.user"},
    ]), T1, resource_id=GRP_MEMBERS)
    writer.payload("graph.group_members", graph([]), T1, resource_id=GRP_EMPTY)
    writer.payload("graph.group_members", graph([
        {"id": USER_2, "displayName": "Blair Member", "@odata.type": "#microsoft.graph.user"},
    ]), T1, resource_id=GRP_PARTIAL, completeness="partial")
    writer.outcome("graph.group_members", T1, resource_id=GRP_UNAUTH, completeness="unauthorized", status_code=403)
    writer.payload("supplementary.item_permissions", {"records": [
        {"item_id": RPT_A, "graphId": USER_1, "permission": "Read"},
        {"item_id": PLACEHOLDER_ITEM, "graphId": USER_2, "permission": "Read"},
        {"item_id": RPT_B, "graphId": UNRESOLVED, "permission": "UnexpectedRight"},
    ]}, T1, origin="supplementary")

    if through < T2:
        return _summary(runtime, writer)

    writer.payload("powerbi.capacities", graph([
        {"id": CAP_1, "displayName": "Kinfield Validation F64", "sku": "F64", "state": "Active", "region": "East US"},
        {"id": CAP_2, "displayName": "Kinfield Validation F32", "sku": "F32", "state": "Active", "region": "West US"},
    ]), T2)
    writer.payload("fabric.admin_workspaces", fabric_workspaces([
        {"id": WS_A, "displayName": "Alpha Workspace Renamed", "type": "Workspace", "state": "Active", "capacityId": CAP_1, "description": "Renamed alpha", "domainId": "domain-alpha", "tags": ["finance", "renamed"]},
        {"id": WS_B, "displayName": "Alpha Workspace", "type": "Workspace", "state": "Active", "capacityId": None, "description": "Duplicate display name", "domainId": "domain-beta", "tags": ["ops"]},
        {"id": WS_C, "displayName": "Gamma Workspace", "type": "Workspace", "state": "Active", "capacityId": CAP_1, "description": "Will be deleted", "domainId": "domain-gamma", "tags": []},
    ]), T2)
    writer.payload("powerbi.workspace_scanner", scanner([
        {
            "id": WS_A,
            "name": "Alpha Workspace Scanner Name",
            "type": "Workspace",
            "state": "Active",
            "capacityId": CAP_1,
            "isOnDedicatedCapacity": True,
            "reports": [{
                "id": RPT_A,
                "name": "Shared Report Renamed",
                "datasetId": MDL_A,
                "datasetWorkspaceId": WS_A,
                "reportType": "PowerBIReport",
                "users": [{"graphId": USER_1, "reportUserAccessRight": "ReadWrite", "principalType": "User"}],
            }],
            "datasets": [{"id": MDL_A, "name": "Alpha Model", "configuredBy": "alex.shared@kinfield.example", "targetStorageMode": "Import", "users": []}],
            "dataflows": [{"objectId": DF_A, "name": "Alpha Flow"}],
            "users": [{"graphId": USER_1, "groupUserAccessRight": "Member", "principalType": "User"}],
        },
        {
            "id": WS_B,
            "name": "Alpha Workspace",
            "type": "Workspace",
            "state": "Active",
            "capacityId": CAP_2,
            "isOnDedicatedCapacity": True,
            "reports": [{"id": RPT_B, "name": "Shared Report", "datasetId": MDL_A, "datasetWorkspaceId": WS_A, "users": []}],
            "datasets": [{"id": MDL_B, "name": "Beta Model", "users": []}],
            "users": [{"graphId": USER_2, "groupUserAccessRight": "Contributor", "principalType": "User"}],
        },
        {
            "id": WS_C,
            "name": "Gamma Workspace",
            "type": "Workspace",
            "state": "Active",
            "capacityId": CAP_1,
            "isOnDedicatedCapacity": True,
            "reports": [],
            "datasets": [],
            "users": [],
        },
    ]), T2)
    writer.payload("fabric.items", graph([
        {"id": RPT_A, "displayName": "Shared Report Renamed", "type": "Report", "workspaceId": WS_A},
        {"id": MDL_A, "displayName": "Alpha Model", "type": "SemanticModel", "workspaceId": WS_A},
        {"id": LH_A, "displayName": "Alpha Lakehouse", "type": "Lakehouse", "workspaceId": WS_A},
    ]), T2, resource_id=WS_A, workspace_id=WS_A)
    writer.payload("graph.group_members", graph([
        {"id": USER_1, "displayName": "Alex Shared", "@odata.type": "#microsoft.graph.user"},
        {"id": USER_2, "displayName": "Blair Member", "@odata.type": "#microsoft.graph.user"},
    ]), T2, resource_id=GRP_MEMBERS)
    writer.payload("powerbi.workspace_access", graph([
        {"graphId": USER_1, "groupUserAccessRight": "Member", "principalType": "User"},
        {"graphId": GRP_MEMBERS, "groupUserAccessRight": "Member", "principalType": "Group"},
    ]), T2, resource_id=WS_A)

    if through < T3:
        return _summary(runtime, writer)

    writer.payload("graph.users", graph([
        {"id": USER_1, "displayName": "Alex Shared", "userPrincipalName": "alex.shared@kinfield.example", "mail": "alex.shared@kinfield.example", "accountEnabled": False},
        {"id": USER_2, "displayName": "Blair Member", "userPrincipalName": "blair.member@kinfield.example", "mail": "blair.member@kinfield.example", "accountEnabled": True},
        {"id": USER_DUP, "displayName": "Alex Shared", "userPrincipalName": "alex.duplicate@kinfield.example", "mail": "alex.duplicate@kinfield.example", "accountEnabled": True},
    ]), T3)
    writer.payload("fabric.admin_workspaces", fabric_workspaces([
        {"id": WS_A, "displayName": "Alpha Workspace Renamed", "type": "Workspace", "state": "Active", "capacityId": CAP_2, "description": "Renamed alpha", "domainId": "domain-alpha", "tags": ["finance", "renamed"]},
        {"id": WS_B, "displayName": "Alpha Workspace", "type": "Workspace", "state": "Active", "description": "Duplicate display name", "domainId": "domain-beta", "tags": ["ops"]},
        {"id": WS_C, "displayName": "Gamma Workspace", "type": "Workspace", "state": "Deleted", "capacityId": CAP_1, "description": "Deleted workspace", "domainId": "domain-gamma", "tags": []},
    ]), T3)
    writer.payload("powerbi.workspace_scanner", scanner([
        {
            "id": WS_A,
            "name": "Alpha Workspace Renamed",
            "type": "Workspace",
            "state": "Active",
            "capacityId": CAP_2,
            "isOnDedicatedCapacity": True,
            "reports": [{"id": RPT_A, "name": "Shared Report Renamed", "datasetId": MDL_A, "datasetWorkspaceId": WS_A, "users": []}],
            "datasets": [{"id": MDL_A, "name": "Alpha Model", "users": []}],
            "users": [{"graphId": USER_1, "groupUserAccessRight": "Member", "principalType": "User"}],
        }
    ]), T3, completeness="partial")
    writer.payload("powerbi.workspace_access", graph([
        {"graphId": USER_2, "groupUserAccessRight": "Admin", "principalType": "User"},
    ]), T3, resource_id=WS_B)
    writer.payload("supplementary.item_permissions", {"records": [
        {"item_id": RPT_A, "graphId": USER_2, "permission": "ReadWrite"},
    ]}, T3, origin="supplementary")

    if through < T4:
        return _summary(runtime, writer)

    writer.payload("fabric.admin_workspaces", fabric_workspaces([
        {"id": WS_A, "displayName": "Alpha Workspace Late Observed", "type": "Workspace", "state": "Active", "capacityId": CAP_1, "description": "Late arriving earlier observation", "domainId": "domain-alpha", "tags": ["late"]},
    ]), T4, observed=T_LATE_OBSERVED)
    writer.payload("powerbi.capacities", graph([
        {"id": CAP_1, "displayName": "Kinfield Validation F64 Restated", "sku": "F64", "state": "Active", "region": "East US"},
    ]), T4, observed=T_LATE_OBSERVED)

    if through < T5:
        return _summary(runtime, writer)

    writer.outcome("graph.group_members", T5, resource_id=GRP_MEMBERS, completeness="unauthorized", status_code=403)
    if through < T6:
        return _summary(runtime, writer)
    writer.payload("graph.group_members", graph([]), T6, resource_id=GRP_MEMBERS)
    return _summary(runtime, writer)


def _summary(runtime: Path, writer: FixtureWriter) -> dict:
    observations = writer.layer.store.list_observations()
    return {
        "baseline_id": BASELINE_ID,
        "runtime": str(runtime),
        "observations": len(observations),
        "payloads": len(writer.layer.store.list_payloads()),
        "timestamps": [T1, T2, T3, T4, T5, T6],
    }


def main(argv=None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    runtime = Path(args[0]).resolve() if args else Path("runtime/silver-validation-1").resolve()
    summary = persist_suite(runtime)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
