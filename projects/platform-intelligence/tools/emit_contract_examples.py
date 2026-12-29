"""Emit independently authored API contract examples for DE-02.

Examples use fictional identifiers. They are not Kinfield canonical evidence
and they are not live Microsoft responses.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "fixtures" / "contracts"


def write(relative: str, payload: object) -> None:
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def documented(source_id: str, name: str, request: dict, response: dict, notes: str) -> None:
    write(
        f"{source_id}/{name}.json",
        {
            "source_id": source_id,
            "example_class": "documented_schema",
            "notes": notes,
            "request": request,
            "response": response,
        },
    )


def fault(source_id: str, name: str, request: dict, response: dict, notes: str) -> None:
    write(
        f"{source_id}/{name}.json",
        {
            "source_id": source_id,
            "example_class": "framework_fault_injection",
            "notes": notes,
            "request": request,
            "response": response,
        },
    )


def main() -> None:
    documented(
        "powerbi.activity_events",
        "success-page",
        {
            "method": "GET",
            "url": "https://api.powerbi.com/v1.0/myorg/admin/activityevents?startDateTime='2026-12-15T00:00:00.000Z'&endDateTime='2026-12-15T23:59:59.999Z'",
        },
        {
            "status": 200,
            "body": {
                "activityEventEntities": [
                    {
                        "Id": "11111111-1111-1111-1111-111111111111",
                        "CreationTime": "2026-12-15T08:15:10",
                        "Operation": "ViewReport",
                        "Activity": "ViewReport",
                        "UserId": "alex.rivera@kinfield.example",
                        "WorkspaceId": "aaaaaaaa-0000-1111-2222-bbbbbbbbbbbb",
                        "ReportId": "cccccccc-0000-1111-2222-dddddddddddd",
                        "DatasetId": "eeeeeeee-0000-1111-2222-ffffffffffff",
                    }
                ],
                "continuationUri": "https://api.powerbi.com/v1.0/myorg/admin/activityevents?continuationToken='demo-token-1'",
                "continuationToken": "demo-token-1",
            },
        },
        "Documented envelope: activityEventEntities, continuationUri, continuationToken. lastResultSet is omitted.",
    )
    documented(
        "powerbi.activity_events",
        "continuation",
        {
            "method": "GET",
            "url": "https://api.powerbi.com/v1.0/myorg/admin/activityevents?continuationToken=demo-token-1",
        },
        {
            "status": 200,
            "body": {
                "activityEventEntities": [],
                "continuationUri": None,
                "continuationToken": None,
            },
        },
        "Empty final page is a complete empty continuation, not a missing day.",
    )
    documented(
        "powerbi.activity_events",
        "empty-day",
        {
            "method": "GET",
            "url": "https://api.powerbi.com/v1.0/myorg/admin/activityevents?startDateTime='2026-12-16T00:00:00.000Z'&endDateTime='2026-12-16T23:59:59.999Z'",
        },
        {"status": 200, "body": {"activityEventEntities": [], "continuationUri": None, "continuationToken": None}},
        "Successful empty day.",
    )
    fault(
        "powerbi.activity_events",
        "unauthorized",
        {"method": "GET", "url": "https://api.powerbi.com/v1.0/myorg/admin/activityevents"},
        {"status": 401, "body": {"error": {"code": "Unauthorized", "message": "Framework fault scenario. Live error body requires integration validation."}}},
        "Framework-generated authentication failure. Not a captured live body.",
    )
    documented(
        "powerbi.workspace_scanner",
        "submit",
        {
            "method": "POST",
            "url": "https://api.powerbi.com/v1.0/myorg/admin/workspaces/getInfo?lineage=False&datasourceDetails=True&datasetSchema=False&datasetExpressions=False&getArtifactUsers=True",
            "body": {"workspaces": ["aaaaaaaa-0000-1111-2222-bbbbbbbbbbbb"]},
        },
        {
            "status": 202,
            "headers": {"Location": "https://api.powerbi.com/v1.0/myorg/admin/workspaces/scanStatus/99999999-0000-1111-2222-333333333333"},
            "body": {"id": "99999999-0000-1111-2222-333333333333", "createdDateTime": "2026-12-15T16:46:28.0487687Z", "status": "NotStarted"},
        },
        "Documented 202 scan request. Location header is documented by the run guide.",
    )
    documented(
        "powerbi.workspace_scanner",
        "status-succeeded",
        {"method": "GET", "url": "https://api.powerbi.com/v1.0/myorg/admin/workspaces/scanStatus/99999999-0000-1111-2222-333333333333"},
        {"status": 200, "body": {"id": "99999999-0000-1111-2222-333333333333", "createdDateTime": "2026-12-15T16:46:28.0487687Z", "status": "Succeeded"}},
        "Documented sample status value Succeeded.",
    )
    documented(
        "powerbi.modified_workspaces",
        "success",
        {"method": "GET", "url": "https://api.powerbi.com/v1.0/myorg/admin/workspaces/modified"},
        {"status": 200, "body": [{"id": "aaaaaaaa-0000-1111-2222-bbbbbbbbbbbb"}]},
        "Documented array of workspace ids.",
    )
    documented(
        "powerbi.refreshables",
        "success",
        {"method": "GET", "url": "https://api.powerbi.com/v1.0/myorg/admin/capacities/refreshables?$top=100"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "id": "eeeeeeee-0000-1111-2222-ffffffffffff",
                        "name": "Kinfield Sales Model",
                        "kind": "Dataset",
                        "refreshCount": 4,
                        "refreshFailures": 1,
                        "lastRefresh": {
                            "refreshType": "ViaApi",
                            "startTime": "2026-12-15T09:25:43.153Z",
                            "endTime": "2026-12-15T09:31:43.153Z",
                            "status": "Completed",
                            "requestId": "9399bb89-25d1-44f8-8576-136d7e9014b1",
                        },
                    }
                ]
            },
        },
        "Aggregate refreshable inventory. Not a full execution history.",
    )
    documented(
        "powerbi.refresh_history",
        "failed-refresh",
        {
            "method": "GET",
            "url": "https://api.powerbi.com/v1.0/myorg/groups/aaaaaaaa-0000-1111-2222-bbbbbbbbbbbb/datasets/eeeeeeee-0000-1111-2222-ffffffffffff/refreshes?$top=1",
        },
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "refreshType": "ViaApi",
                        "startTime": "2026-12-15T09:25:43.153Z",
                        "endTime": "2026-12-15T09:31:43.153Z",
                        "serviceExceptionJson": "{\"errorCode\":\"ModelRefreshFailed_CredentialsNotSpecified\"}",
                        "status": "Failed",
                        "requestId": "11bf290a-346b-48b7-8973-c5df149337ff",
                    }
                ]
            },
        },
        "Documented failed refresh shape.",
    )
    documented(
        "powerbi.gateways",
        "caller-visible",
        {"method": "GET", "url": "https://api.powerbi.com/v1.0/myorg/gateways"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "id": "1f69e798-5852-4fdd-ab01-33bb14b6e934",
                        "name": "Kinfield Gateway",
                        "type": "Resource",
                        "gatewayStatus": "Live",
                        "publicKey": {"exponent": "AQAB", "modulus": "demo-modulus"},
                    }
                ]
            },
        },
        "Caller-scoped inventory. gatewayStatus has no published enum on the reviewed page.",
    )
    documented(
        "powerbi.capacities",
        "success",
        {"method": "GET", "url": "https://api.powerbi.com/v1.0/myorg/admin/capacities"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "id": "0f084df7-c13d-451b-af5f-ed0c466403b2",
                        "displayName": "Kinfield Capacity",
                        "admins": ["admin@kinfield.example"],
                        "sku": "F64",
                        "state": "Active",
                        "region": "West Central US",
                    }
                ]
            },
        },
        "Inventory only. No utilization fields.",
    )
    documented(
        "powerbi.workspace_access",
        "success",
        {"method": "GET", "url": "https://api.powerbi.com/v1.0/myorg/admin/groups/aaaaaaaa-0000-1111-2222-bbbbbbbbbbbb/users"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "displayName": "Alex Rivera",
                        "emailAddress": "alex.rivera@kinfield.example",
                        "groupUserAccessRight": "Admin",
                        "identifier": "alex.rivera@kinfield.example",
                        "graphId": "3fadb6e4-130c-4a8f-aeac-416e38b66756",
                        "principalType": "User",
                    }
                ]
            },
        },
        "Workspace role assignment. Not item-level permission.",
    )
    documented(
        "powerbi.admin_datasources",
        "gateway-bound",
        {"method": "GET", "url": "https://api.powerbi.com/v1.0/myorg/admin/datasets/eeeeeeee-0000-1111-2222-ffffffffffff/datasources"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "datasourceType": "Sql",
                        "datasourceId": "16a54ccd-620d-4af3-9197-0b8c779a9a6d",
                        "gatewayId": "1f69e798-5852-4fdd-ab01-33bb14b6e934",
                        "connectionDetails": {"server": "sql.kinfield.example", "database": "Sales"},
                    }
                ]
            },
        },
        "gatewayId is empty when unbound.",
    )
    documented(
        "fabric.admin_workspaces",
        "page-1",
        {"method": "GET", "url": "https://api.fabric.microsoft.com/v1/admin/workspaces"},
        {
            "status": 200,
            "body": {
                "workspaces": [
                    {
                        "id": "aaaaaaaa-0000-1111-2222-bbbbbbbbbbbb",
                        "name": "Kinfield Shared",
                        "type": "Workspace",
                        "state": "Active",
                        "capacityId": "0f084df7-c13d-451b-af5f-ed0c466403b2",
                    }
                ],
                "continuationUri": "https://api.fabric.microsoft.com/v1/admin/workspaces?continuationToken=demo-ws-2",
                "continuationToken": "demo-ws-2",
            },
        },
        "Documented workspaces envelope and continuationToken.",
    )
    documented(
        "fabric.items",
        "success",
        {"method": "GET", "url": "https://api.fabric.microsoft.com/v1/workspaces/aaaaaaaa-0000-1111-2222-bbbbbbbbbbbb/items"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "id": "12121212-0000-1111-2222-343434343434",
                        "displayName": "Kinfield Lakehouse",
                        "type": "Lakehouse",
                        "workspaceId": "aaaaaaaa-0000-1111-2222-bbbbbbbbbbbb",
                    }
                ]
            },
        },
        "Core items include workspaceId. folderId is not workspace identity.",
    )
    documented(
        "fabric.admin_items",
        "preview-page",
        {"method": "GET", "url": "https://api.fabric.microsoft.com/v1/admin/items?type=Lakehouse"},
        {
            "status": 200,
            "body": {
                "itemEntities": [
                    {
                        "id": "12121212-0000-1111-2222-343434343434",
                        "type": "Lakehouse",
                        "name": "Kinfield Lakehouse",
                        "state": "Active",
                        "workspaceId": "aaaaaaaa-0000-1111-2222-bbbbbbbbbbbb",
                        "capacityId": "0f084df7-c13d-451b-af5f-ed0c466403b2",
                    }
                ],
                "continuationUri": None,
                "continuationToken": None,
            },
        },
        "Preview API. Envelope is itemEntities, not value.",
    )
    documented(
        "fabric.tenant_settings",
        "success",
        {"method": "GET", "url": "https://api.fabric.microsoft.com/v1/admin/tenantsettings"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "settingName": "AdminApisIncludeDetailedMetadata",
                        "title": "Enhance admin APIs responses with detailed metadata",
                        "enabled": True,
                        "canSpecifySecurityGroups": True,
                        "tenantSettingGroup": "AdminApiSettings",
                    }
                ]
            },
        },
        "Documented tenant setting fields.",
    )
    documented(
        "graph.users",
        "page-1",
        {"method": "GET", "url": "https://graph.microsoft.com/v1.0/users?$select=id,displayName,userPrincipalName,userType,accountEnabled"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "id": "55555555-5555-5555-5555-555555555555",
                        "displayName": "Alex Rivera",
                        "userPrincipalName": "alex.rivera@kinfield.example",
                        "userType": "Member",
                        "accountEnabled": True,
                    }
                ],
                "@odata.nextLink": "https://graph.microsoft.com/v1.0/users?$skiptoken=demo-user-2",
            },
        },
        "accountEnabled is not employment status.",
    )
    documented(
        "graph.user_license_assignments",
        "success",
        {"method": "GET", "url": "https://graph.microsoft.com/v1.0/users?$select=id,assignedLicenses,licenseAssignmentStates"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "id": "55555555-5555-5555-5555-555555555555",
                        "assignedLicenses": [{"skuId": "c7df2760-2c81-4ef7-b578-5b5392b571df", "disabledPlans": []}],
                        "licenseAssignmentStates": [
                            {
                                "skuId": "c7df2760-2c81-4ef7-b578-5b5392b571df",
                                "assignedByGroup": None,
                                "state": "Active",
                            }
                        ],
                    }
                ]
            },
        },
        "Application-compatible license assignment projection. Not licenseDetails service-plan provisioning.",
    )
    documented(
        "graph.license_details",
        "delegated-only-documented-shape",
        {"method": "GET", "url": "https://graph.microsoft.com/v1.0/users/55555555-5555-5555-5555-555555555555/licenseDetails"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "id": "demo-license-detail",
                        "skuId": "c7df2760-2c81-4ef7-b578-5b5392b571df",
                        "skuPartNumber": "ENTERPRISEPREMIUM",
                        "servicePlans": [
                            {
                                "servicePlanId": "113feb6c-3fe4-4440-bddc-54d774bf0318",
                                "servicePlanName": "EXCHANGE_S_FOUNDATION",
                                "provisioningStatus": "Success",
                                "appliesTo": "Company",
                            }
                        ],
                    }
                ]
            },
        },
        "Documented delegated response shape. This example must not be treated as unattended service principal support.",
    )
    documented(
        "graph.subscribed_skus",
        "success",
        {"method": "GET", "url": "https://graph.microsoft.com/v1.0/subscribedSkus"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "skuId": "c7df2760-2c81-4ef7-b578-5b5392b571df",
                        "skuPartNumber": "ENTERPRISEPREMIUM",
                        "consumedUnits": 14,
                        "prepaidUnits": {"enabled": 25, "lockedOut": 0, "suspended": 0, "warning": 0},
                    }
                ]
            },
        },
        "Tenant subscription inventory. Not an invoice.",
    )
    documented(
        "graph.groups",
        "success",
        {"method": "GET", "url": "https://graph.microsoft.com/v1.0/groups"},
        {"status": 200, "body": {"value": [{"id": "77777777-7777-7777-7777-777777777777", "displayName": "Kinfield Analysts"}]}},
        "Group inventory.",
    )
    documented(
        "graph.group_members",
        "direct-members",
        {"method": "GET", "url": "https://graph.microsoft.com/v1.0/groups/77777777-7777-7777-7777-777777777777/members"},
        {
            "status": 200,
            "body": {
                "value": [
                    {
                        "@odata.type": "#microsoft.graph.user",
                        "id": "55555555-5555-5555-5555-555555555555",
                        "displayName": "Alex Rivera",
                    }
                ]
            },
        },
        "v1.0 known issue: service principals are not listed as group members.",
    )
    documented(
        "graph.service_principals",
        "success",
        {"method": "GET", "url": "https://graph.microsoft.com/v1.0/servicePrincipals"},
        {"status": 200, "body": {"value": [{"id": "88888888-8888-8888-8888-888888888888", "appId": "99999999-9999-9999-9999-999999999999", "displayName": "Kinfield Ingestion App"}]}},
        "Application identity inventory.",
    )
    documented(
        "graph.deleted_users",
        "success",
        {"method": "GET", "url": "https://graph.microsoft.com/v1.0/directory/deletedItems/microsoft.graph.user"},
        {"status": 200, "body": {"value": [{"id": "12121212-1212-1212-1212-121212121212", "displayName": "Former User", "deletedDateTime": "2026-12-01T16:56:36Z"}]}},
        "OData cast is required.",
    )
    readme = ROOT / "README.md"
    readme.parent.mkdir(parents=True, exist_ok=True)
    readme.write_text(
        "# API contract examples\n\n"
        "These files are independently authored DE-02 examples for simulator and contract testing.\n"
        "They use fictional identifiers. They are not Kinfield canonical evidence and they are not live Microsoft responses.\n\n"
        "`example_class` values:\n\n"
        "- `documented_schema`: structure taken from public Microsoft documentation.\n"
        "- `framework_fault_injection`: local test scenario. Live error bodies require later integration validation.\n",
        encoding="utf-8",
    )
    print(f"Wrote examples under {ROOT}")


if __name__ == "__main__":
    main()
