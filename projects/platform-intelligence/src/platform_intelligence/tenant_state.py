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
    version: str = "kinfield-tenant-state-5",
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
    _attach_scanner_metadata(seed, workspaces, reports, datasets, users, groups, service_principals)
    _attach_report_definitions(seed, workspaces, reports, datasets)
    _attach_semantic_model_definitions(seed, workspaces, datasets)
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
            "Enhance admin APIs responses with detailed metadata": True,
            "Enhance admin APIs responses with DAX and mashup expressions": True,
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
        datasources=_scanner_datasources(seed),
        unused_artifacts=[{"artifactId": reports[-1]["id"], "artifactType": "Report", "workspaceId": workspaces[-1]["id"]}],
        page_size=2,
    )


def _scanner_datasources(seed: int) -> list[dict]:
    return [
        {
            "datasourceId": _id(seed, "datasource", 1),
            "datasourceType": "Sql",
            "gatewayId": _id(seed, "gateway", 1),
            "connectionDetails": {"server": "sentinel-sql.kinfield.example", "database": "KinfieldSales"},
        },
        {
            "datasourceId": _id(seed, "datasource", 2),
            "datasourceType": "Sql",
            "gatewayId": _id(seed, "gateway", 1),
            "connectionDetails": {"server": "sentinel-sql.kinfield.example", "database": "KinfieldFinance"},
        },
    ]


def _attach_scanner_metadata(seed, workspaces, reports, datasets, users, groups, service_principals) -> None:
    dataflow_id = _id(seed, "dataflow", 1)
    shared_model = datasets[0]
    if len(reports) > 1 and len(workspaces) > 1:
        reports.append(
            {
                "id": _id(seed, "report-shared", 1),
                "name": "Report 1",
                "workspaceId": workspaces[1]["id"],
                "datasetId": shared_model["id"],
                "datasetWorkspaceId": workspaces[0]["id"],
                "createdDateTime": workspaces[1]["createdDateTime"],
                "reportType": "PowerBIReport",
                "format": "PBIR",
            }
        )
    orphan_id = _id(seed, "dataset-orphan", 1)
    datasets.append(
        {
            "id": orphan_id,
            "name": "Model 1",
            "workspaceId": workspaces[0]["id"],
            "configuredBy": users[0]["userPrincipalName"],
            "createdDate": workspaces[0]["createdDateTime"],
        }
    )
    for index, dataset in enumerate(datasets):
        dataset.setdefault("description", f"Fictional semantic model {dataset['name']}")
        dataset.setdefault("targetStorageMode", "Abf")
        dataset["tables"] = _model_tables(index)
        dataset["expressions"] = [
            {
                "name": "SalesSource",
                "description": "Fictional shared sales query",
                "expression": 'let Source = Sql.Database("sentinel-sql.kinfield.example", "KinfieldSales") in Source',
            }
        ]
        dataset["roles"] = [
            {
                "name": "RegionReaders",
                "modelPermission": "Read",
                "members": [{"memberName": users[1]["userPrincipalName"], "memberId": users[1]["id"], "memberType": "User", "identityProvider": "AzureAD"}],
                "tablePermissions": [{"name": "Sales", "filterExpression": '[Region] = "North"'}],
            }
        ]
        dataset["upstreamDataflows"] = [{"targetDataflowId": dataflow_id, "groupId": dataset["workspaceId"]}]
        dataset["datasourceUsages"] = [{"datasourceInstanceId": _id(seed, "datasource", 1 if index % 2 == 0 else 2)}]
        dataset["users"] = [
            {
                "displayName": users[0]["displayName"],
                "emailAddress": users[0]["mail"],
                "datasetUserAccessRight": "ReadWrite",
                "identifier": users[0]["userPrincipalName"],
                "graphId": users[0]["id"],
                "principalType": "User",
            },
            {
                "displayName": groups[0]["displayName"],
                "datasetUserAccessRight": "Read",
                "identifier": groups[0]["id"],
                "graphId": groups[0]["id"],
                "principalType": "Group",
            },
        ]
        dataset["relationships"] = []
        if index == len(datasets) - 1:
            dataset["schemaRetrievalError"] = "Unsupported request. RealTime dataset are not supported."
            dataset.pop("tables", None)
            dataset.pop("expressions", None)
        elif index == 1:
            dataset["schemaMayNotBeUpToDate"] = True
    for report in reports:
        report.setdefault("reportType", "PowerBIReport")
        report.setdefault("format", "PBIR")
        report.setdefault("modifiedDateTime", report.get("createdDateTime"))
        report["users"] = [
            {
                "displayName": users[0]["displayName"],
                "emailAddress": users[0]["mail"],
                "reportUserAccessRight": "ReadWrite",
                "identifier": users[0]["userPrincipalName"],
                "graphId": users[0]["id"],
                "principalType": "User",
            },
            {
                "displayName": service_principals[0]["displayName"],
                "reportUserAccessRight": "Read",
                "identifier": service_principals[0]["id"],
                "graphId": service_principals[0]["id"],
                "principalType": "App",
            },
        ]


def _model_tables(index: int) -> list[dict]:
    return [
        {
            "name": "Sales",
            "description": "Fictional sales facts",
            "isHidden": False,
            "source": [{"expression": 'let Source = SalesSource, Filtered = Table.SelectRows(Source, each [Amount] <> null) in Filtered'}],
            "columns": [
                {"name": "OrderId", "dataType": "Int64", "isHidden": True, "formatString": "0", "summarizeBy": "none"},
                {"name": "Amount", "dataType": "Double", "isHidden": False, "formatString": "$#,##0.00", "dataCategory": None, "summarizeBy": "sum"},
                {"name": "Region", "dataType": "String", "isHidden": False, "summarizeBy": "none"},
                {"name": "OrderDate", "dataType": "DateTime", "isHidden": False, "formatString": "yyyy-mm-dd", "summarizeBy": "none"},
                {"name": "ShipDate", "dataType": "DateTime", "isHidden": False, "formatString": "yyyy-mm-dd", "summarizeBy": "none"},
            ],
            "measures": [
                {"name": "Revenue", "expression": "SUM(Sales[Amount])", "description": "Fictional revenue", "formatString": "$#,##0.00", "isHidden": False},
                {"name": "Cost", "expression": "SUM(Sales[Amount]) * 0.6", "description": "Fictional cost", "formatString": "$#,##0.00", "isHidden": False},
                {"name": "Gross Profit", "expression": "[Revenue] - [Cost]", "description": "Revenue less cost", "formatString": "$#,##0.00", "isHidden": False},
                {"name": "Gross Margin", "expression": "DIVIDE([Gross Profit], [Revenue])", "description": "Gross profit divided by revenue", "formatString": "0.00%", "isHidden": False},
                {"name": "Order Count", "expression": "DISTINCTCOUNT(Sales[OrderId])", "description": "Distinct fictional orders", "formatString": "#,##0", "isHidden": False},
                {"name": "Prior Period Revenue", "expression": "CALCULATE([Revenue], DATEADD(Sales[OrderDate], -1, MONTH))", "description": "Prior month revenue", "formatString": "$#,##0.00", "isHidden": False},
            ],
        },
        {
            "name": "Calendar",
            "description": "Fictional calendar",
            "isHidden": True,
            "columns": [
                {"name": "Date", "dataType": "DateTime", "isHidden": False, "formatString": "yyyy-mm-dd", "summarizeBy": "none"},
            ],
            "measures": [],
        },
    ]


def _attach_report_definitions(seed, workspaces, reports, datasets) -> None:
    from platform_intelligence.report_definition_fixtures import pbir_definition, pbir_legacy_definition

    if len(workspaces) < 2 or not datasets:
        return
    model = datasets[0]
    other_model = datasets[1] if len(datasets) > 1 else model
    extras = [
        ("Sales Performance", workspaces[0]["id"], model["id"], "pbir", "immediate"),
        ("Profitability Analysis", workspaces[0]["id"], model["id"], "pbir", "async"),
        ("Customer Overview", workspaces[0]["id"], model["id"], "pbir-legacy", "immediate"),
        ("Operational Performance", workspaces[1]["id"], model["id"], "pbir", "immediate"),
        ("Report 1", workspaces[1]["id"], other_model["id"], "pbir", "immediate"),
        ("Restricted Report", workspaces[0]["id"], model["id"], "pbir", "unauthorized"),
        ("Paginated Inventory", workspaces[0]["id"], model["id"], "unsupported", "unsupported"),
        ("Malformed Definition", workspaces[0]["id"], model["id"], "malformed", "immediate"),
        ("Unsafe Path Report", workspaces[0]["id"], model["id"], "unsafe", "immediate"),
    ]
    existing_names = {item["name"] for item in reports}
    for name, workspace_id, dataset_id, kind, response in extras:
        report_id = next((item["id"] for item in reports if item["name"] == name and item["workspaceId"] == workspace_id), None)
        if report_id is None:
            report_id = _id(seed, "report-def", len(reports) + 1)
            report = {
                "id": report_id,
                "name": name,
                "workspaceId": workspace_id,
                "datasetId": dataset_id,
                "datasetWorkspaceId": model["workspaceId"] if workspace_id != model["workspaceId"] else None,
                "createdDateTime": workspaces[0]["createdDateTime"],
                "reportType": "PaginatedReport" if kind == "unsupported" else "PowerBIReport",
                "format": "RDL" if kind == "unsupported" else "PBIR",
            }
            if report["datasetWorkspaceId"] is None:
                report.pop("datasetWorkspaceId")
            reports.append(report)
        profile = {"kind": kind, "response": response, "datasetId": dataset_id, "changed": False}
        if kind == "pbir":
            profile["definition"] = pbir_definition(name, dataset_id)
        elif kind == "pbir-legacy":
            profile["definition"] = pbir_legacy_definition(dataset_id)
        elif kind == "malformed":
            profile["definition"] = {
                "definition": {
                    "format": "PBIR",
                    "parts": [
                        {"path": "definition/report.json", "payload": "not-base64", "payloadType": "InlineBase64"},
                        {"path": "definition/binary.bin", "payload": "QQ==", "payloadType": "ExternalFile"},
                    ],
                }
            }
        elif kind == "unsafe":
            profile["definition"] = {
                "definition": {
                    "format": "PBIR",
                    "parts": [{"path": "../outside.json", "payload": "e30=", "payloadType": "InlineBase64"}],
                }
            }
        for report in reports:
            if report["id"] == report_id:
                report["definitionProfile"] = profile
                if kind == "unsupported":
                    report["reportType"] = "PaginatedReport"
                    report["format"] = "RDL"
    duplicate_id = _id(seed, "report-def", 99)
    reports.append(
        {
            "id": duplicate_id,
            "name": "Sales Performance",
            "workspaceId": workspaces[1]["id"],
            "datasetId": other_model["id"],
            "createdDateTime": workspaces[1]["createdDateTime"],
            "reportType": "PowerBIReport",
            "format": "PBIR",
            "definitionProfile": {
                "kind": "pbir",
                "response": "immediate",
                "datasetId": other_model["id"],
                "changed": False,
                "definition": pbir_definition("Sales Performance", other_model["id"]),
            },
        }
    )
    for report in reports:
        if report.get("definitionProfile"):
            continue
        dataset_id = report.get("datasetId") or model["id"]
        report["reportType"] = report.get("reportType") or "PowerBIReport"
        report["format"] = report.get("format") or "PBIR"
        report["definitionProfile"] = {
            "kind": "pbir",
            "response": "immediate",
            "datasetId": dataset_id,
            "changed": False,
            "definition": pbir_definition(report["name"], dataset_id),
        }
    _ = existing_names


def _attach_semantic_model_definitions(seed, workspaces, datasets) -> None:
    from platform_intelligence.semantic_model_definition_fixtures import tmdl_definition, tmsl_definition

    if not datasets or not workspaces:
        return
    datasets.append(
        {
            "id": _id(seed, "dataset-restricted", 1),
            "name": "Restricted Model",
            "workspaceId": workspaces[0]["id"],
            "configuredBy": "restricted",
            "createdDate": workspaces[0]["createdDateTime"],
            "description": "Fictional restricted semantic model",
            "tables": [],
        }
    )
    datasets.append(
        {
            "id": _id(seed, "dataset-malformed", 1),
            "name": "Malformed Model",
            "workspaceId": workspaces[0]["id"],
            "configuredBy": "malformed",
            "createdDate": workspaces[0]["createdDateTime"],
            "description": "Fictional malformed semantic model",
            "tables": [],
        }
    )
    datasets.append(
        {
            "id": _id(seed, "dataset-unsafe", 1),
            "name": "Unsafe Model",
            "workspaceId": workspaces[0]["id"],
            "configuredBy": "unsafe",
            "createdDate": workspaces[0]["createdDateTime"],
            "description": "Fictional unsafe-path semantic model",
            "tables": [],
        }
    )
    datasets.append(
        {
            "id": _id(seed, "dataset-unbound", 1),
            "name": "Unbound Model",
            "workspaceId": workspaces[0]["id"],
            "configuredBy": "unbound",
            "createdDate": workspaces[0]["createdDateTime"],
            "description": "Fictional semantic model with no associated reports",
            "tables": [],
        }
    )
    if len(workspaces) > 1:
        datasets.append(
            {
                "id": _id(seed, "dataset-duplicate-name", 1),
                "name": "Model 1",
                "workspaceId": workspaces[1]["id"],
                "configuredBy": "duplicate",
                "createdDate": workspaces[1]["createdDateTime"],
                "description": "Fictional duplicate-name semantic model",
                "tables": [],
            }
        )
    for index, dataset in enumerate(datasets):
        name = dataset.get("name") or "Model"
        tmdl = tmdl_definition(name)
        tmsl = tmsl_definition(name)
        representations = {"TMDL": tmdl, "TMSL": tmsl}
        if dataset.get("schemaRetrievalError"):
            dataset["contentProviderType"] = "RealTime"
            dataset["definitionProfile"] = {"format": "TMDL", "response": "unsupported", "definition": tmdl, "representations": representations}
        elif name == "Restricted Model":
            dataset["definitionProfile"] = {"format": "TMDL", "response": "unauthorized", "definition": tmdl, "representations": representations}
        elif name == "Malformed Model":
            malformed = tmdl_definition(name, malformed=True)
            dataset["definitionProfile"] = {"format": "TMDL", "response": "immediate", "definition": malformed, "representations": {"TMDL": malformed}}
        elif name == "Unsafe Model":
            unsafe = tmdl_definition(name, unsafe=True)
            dataset["definitionProfile"] = {"format": "TMDL", "response": "immediate", "definition": unsafe, "representations": {"TMDL": unsafe}}
        elif index == 1:
            dataset["definitionProfile"] = {"format": "TMSL", "response": "immediate", "definition": tmsl, "representations": representations}
        elif index == 2:
            dataset["definitionProfile"] = {"format": "TMDL", "response": "async", "definition": tmdl, "representations": representations}
        else:
            dataset["definitionProfile"] = {"format": "TMDL", "response": "immediate", "definition": tmdl, "representations": representations}


def revise_semantic_model_definition(state: TenantState, model_name: str, *, workspace_id: str | None = None, changed: bool = True, touch_workspace: bool = False) -> dict:
    from platform_intelligence.semantic_model_definition_fixtures import tmdl_definition, tmsl_definition

    for dataset in state.datasets:
        if dataset.get("name") != model_name:
            continue
        if workspace_id and dataset.get("workspaceId") != workspace_id:
            continue
        profile = dataset.setdefault("definitionProfile", {})
        profile["changed"] = changed
        tmdl = tmdl_definition(model_name, changed=changed)
        profile["definition"] = tmdl
        profile["representations"] = {"TMDL": tmdl, "TMSL": tmsl_definition(model_name)}
        if touch_workspace:
            for workspace in state.workspaces:
                if workspace["id"] == dataset["workspaceId"]:
                    workspace["modifiedDateTime"] = state.simulation_time
        return dataset
    raise KeyError(model_name)


def revise_report_definition(state: TenantState, report_name: str, *, workspace_id: str | None = None, changed: bool = True, touch_workspace: bool = False) -> dict:
    from platform_intelligence.report_definition_fixtures import pbir_definition

    for report in state.reports:
        if report.get("name") != report_name:
            continue
        if workspace_id and report.get("workspaceId") != workspace_id:
            continue
        profile = report.setdefault("definitionProfile", {})
        dataset_id = profile.get("datasetId") or report.get("datasetId")
        profile["changed"] = changed
        profile["definition"] = pbir_definition(report_name, dataset_id, changed=changed)
        if touch_workspace:
            for workspace in state.workspaces:
                if workspace["id"] == report["workspaceId"]:
                    workspace["modifiedDateTime"] = state.simulation_time
        return report
    raise KeyError(report_name)
