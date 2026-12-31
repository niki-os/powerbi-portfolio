"""Persist isolated kinfield-silver-integration-validation-1 Bronze fixtures."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from generate_silver_validation_1 import TENANT, FixtureWriter

BASELINE_ID = "kinfield-silver-integration-validation-1"

T_BIND = "2026-12-10T10:00:00Z"
T_EVENT = "2026-12-12T10:00:00Z"
T_STATE = "2026-12-13T10:00:00Z"
T_LATE_BIND = "2026-12-15T12:00:00Z"
T_REOPEN = "2026-12-16T10:00:00Z"
T_OLDER = "2026-12-11T08:00:00Z"

WS_A = "a1111111-1111-4111-8111-111111111111"
WS_B = "a2222222-2222-4222-8222-222222222222"
RPT_BEFORE = "b1111111-1111-4111-8111-111111111111"
RPT_EFFECTIVE = "b2222222-2222-4222-8222-222222222222"
RPT_LATE = "b3333333-3333-4333-8333-333333333333"
RPT_CHANGE = "b4444444-4444-4444-8444-444444444444"
RPT_CROSS = "b5555555-5555-4555-8555-555555555555"
MDL_A = "c1111111-1111-4111-8111-111111111111"
MDL_B = "c2222222-2222-4222-8222-222222222222"
CAP_1 = "e1111111-1111-4111-8111-111111111111"
USER_1 = "f1111111-1111-4111-8111-111111111111"
USER_2 = "f2222222-2222-4222-8222-222222222222"
GROUP_1 = "11111111-aaaa-4111-8111-111111111111"
SKU_PRO = "6cd5ca0b-6712-9451-4bec-b7f20a95c08c"
PLAN_PRO = "70d33638-9c74-4d01-bfd3-562de28bd4c4"
PLAN_DISABLED = "8c7d2df8-86f0-4902-b2ed-a0458298f3b3"


def supplementary(source_id: str, records: list[dict]) -> dict:
    return {"source_id": source_id, "classification": "supplementary_operational", "contract": "integration_validation", "records": records}


def scanner(*, change_model: str = MDL_A, include_late: bool = False, include_effective: bool = False) -> dict:
    reports_a = [
        {"id": RPT_BEFORE, "name": "Binding Before Event", "datasetId": MDL_A, "datasetWorkspaceId": WS_A},
        {"id": RPT_CHANGE, "name": "Binding Change", "datasetId": change_model, "datasetWorkspaceId": WS_A},
    ]
    if include_effective:
        reports_a.append({
            "id": RPT_EFFECTIVE,
            "name": "Later Evidence Earlier Effective",
            "datasetId": MDL_A,
            "datasetWorkspaceId": WS_A,
            "datasetEffectiveStart": "2026-12-01T00:00:00Z",
        })
    if include_late:
        reports_a.append({"id": RPT_LATE, "name": "Later Evidence No Effective", "datasetId": MDL_A, "datasetWorkspaceId": WS_A})
    return {
        "workspaces": [
            {
                "id": WS_A,
                "name": "Integration Workspace A",
                "type": "Workspace",
                "state": "Active",
                "capacityId": CAP_1,
                "isOnDedicatedCapacity": True,
                "reports": reports_a,
                "datasets": [
                    {"id": MDL_A, "name": "Integration Model A", "isRefreshable": True},
                    {"id": MDL_B, "name": "Integration Model B", "isRefreshable": True},
                ],
            },
            {
                "id": WS_B,
                "name": "Integration Workspace B",
                "type": "Workspace",
                "state": "Active",
                "capacityId": CAP_1,
                "isOnDedicatedCapacity": True,
                "reports": [{"id": RPT_CROSS, "name": "Cross Workspace Report", "datasetId": MDL_A, "datasetWorkspaceId": WS_A}],
                "datasets": [],
            },
        ]
    }


def persist_integration_suite(runtime: Path) -> dict:
    if runtime.exists():
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    writer = FixtureWriter(runtime)
    writer.payload("powerbi.capacities", {"value": [{"id": CAP_1, "displayName": "Integration F64", "sku": "F64", "state": "Active", "region": "East US"}]}, T_BIND)
    writer.payload("graph.users", {"value": [
        {"id": USER_1, "displayName": "Alex Owner", "userPrincipalName": "alex.owner@kinfield.example", "accountEnabled": True},
        {"id": USER_2, "displayName": "Blair Analyst", "userPrincipalName": "blair.analyst@kinfield.example", "accountEnabled": True},
    ]}, T_BIND)
    writer.payload("graph.groups", {"value": [{"id": GROUP_1, "displayName": "License Group", "securityEnabled": True}]}, T_BIND)
    writer.payload("fabric.admin_workspaces", {"workspaces": [
        {"id": WS_A, "displayName": "Integration Workspace A", "type": "Workspace", "state": "Active", "capacityId": CAP_1},
        {"id": WS_B, "displayName": "Integration Workspace B", "type": "Workspace", "state": "Active", "capacityId": CAP_1},
    ]}, T_BIND)
    writer.payload("powerbi.workspace_scanner", scanner(), T_BIND)
    writer.payload("graph.subscribed_skus", {"value": [{
        "skuId": SKU_PRO,
        "skuPartNumber": "POWER_BI_PRO",
        "capabilityStatus": "Enabled",
        "consumedUnits": 2,
        "prepaidUnits": {"enabled": 4},
        "servicePlans": [
            {"servicePlanId": PLAN_PRO, "servicePlanName": "POWER_BI_PRO", "provisioningStatus": "Success", "appliesTo": "User"},
            {"servicePlanId": PLAN_DISABLED, "servicePlanName": "POWER_BI_STANDARD", "provisioningStatus": "Success", "appliesTo": "User"},
        ],
    }]}, T_BIND)
    writer.payload("graph.user_license_assignments", {"value": [
        {
            "id": USER_1,
            "assignedLicenses": [{"skuId": SKU_PRO, "disabledPlans": [PLAN_DISABLED]}],
            "licenseAssignmentStates": [
                {"skuId": SKU_PRO, "assignedByGroup": None, "state": "Active", "error": "None"},
                {"skuId": SKU_PRO, "assignedByGroup": GROUP_1, "state": "Active", "error": "None"},
            ],
        },
        {
            "id": USER_2,
            "assignedLicenses": [{"skuId": SKU_PRO}],
            "licenseAssignmentStates": [{"skuId": SKU_PRO, "assignedByGroup": None, "state": "Error", "error": "MutuallyExclusiveViolation"}],
        },
    ]}, T_BIND)
    writer.outcome("graph.license_details", T_BIND, resource_id=USER_1, completeness="unsupported", status_code=403)
    writer.payload("supplementary.capacity_performance", supplementary("supplementary.capacity_performance", [
        {"capacity_id": CAP_1, "hour_start": "2026-12-10T00:00:00Z", "provisioned_minutes": 60, "observed_minutes": 0, "utilization_pct": 0, "interactive_operations": 0, "background_operations": 0, "eligible_operations": 10, "normal_operations": 10, "delayed_operations": 0, "rejected_operations": 0, "telemetry_observed": True, "sku_name": "F64"},
        {"capacity_id": CAP_1, "hour_start": "2026-12-10T01:00:00Z", "provisioned_minutes": 60, "observed_minutes": 24, "utilization_pct": 40, "interactive_operations": 8, "background_operations": 4, "eligible_operations": 12, "normal_operations": 9, "delayed_operations": 2, "rejected_operations": 1, "telemetry_observed": True, "sku_name": "F64"},
        {"capacity_id": CAP_1, "hour_start": "2026-12-10T02:00:00Z", "provisioned_minutes": 60, "observed_minutes": 0, "utilization_pct": 0, "interactive_operations": 0, "background_operations": 0, "eligible_operations": 0, "normal_operations": 0, "delayed_operations": 0, "rejected_operations": 0, "telemetry_observed": False, "sku_name": "F64"},
    ]), T_BIND, origin="supplementary")
    writer.payload("supplementary.incidents", supplementary("supplementary.incidents", [
        {"incident_id": "INC-INT-1", "opened_time": "2026-12-10T12:00:00Z", "severity": 2, "category": "gateway", "status": "open", "affected_resource_id": CAP_1, "impact": "refresh delay"},
    ]), T_BIND, origin="supplementary")
    writer.payload("powerbi.activity_events", {"activityEventEntities": [
        {"Id": "evt-before", "CreationTime": "2026-12-11T02:00:00Z", "Activity": "ViewReport", "Operation": "ViewReport", "UserId": USER_2, "WorkspaceId": WS_A, "ReportId": RPT_BEFORE, "DatasetId": MDL_A},
        {"Id": "evt-effective", "CreationTime": "2026-12-11T03:00:00Z", "Activity": "ViewReport", "Operation": "ViewReport", "UserId": USER_2, "WorkspaceId": WS_A, "ReportId": RPT_EFFECTIVE, "DatasetId": MDL_A},
        {"Id": "evt-late", "CreationTime": "2026-12-11T04:00:00Z", "Activity": "ViewReport", "Operation": "ViewReport", "UserId": USER_2, "WorkspaceId": WS_A, "ReportId": RPT_LATE, "DatasetId": MDL_A},
        {"Id": "evt-change-before", "CreationTime": "2026-12-11T05:00:00Z", "Activity": "ViewReport", "Operation": "ViewReport", "UserId": USER_2, "WorkspaceId": WS_A, "ReportId": RPT_CHANGE, "DatasetId": MDL_A},
        {"Id": "evt-cross", "CreationTime": "2026-12-11T06:00:00Z", "Activity": "ViewReport", "Operation": "ViewReport", "UserId": USER_2, "WorkspaceId": WS_B, "ReportId": RPT_CROSS, "DatasetId": MDL_A},
    ]}, T_EVENT)
    writer.payload("supplementary.incidents", supplementary("supplementary.incidents", [
        {"incident_id": "INC-INT-1", "opened_time": "2026-12-10T12:00:00Z", "resolved_time": "2026-12-13T09:00:00Z", "severity": 1, "category": "gateway", "status": "resolved", "affected_resource_id": CAP_1, "impact": "refresh delay"},
        {"incident_id": "INC-INT-1", "opened_time": "2026-12-10T12:00:00Z", "resolved_time": "2026-12-13T09:00:00Z", "severity": 1, "category": "gateway", "status": "resolved", "affected_resource_id": CAP_1, "impact": "refresh delay"},
    ]), T_STATE, origin="supplementary")
    writer.payload("powerbi.workspace_scanner", scanner(change_model=MDL_B, include_late=True, include_effective=True), T_LATE_BIND)
    writer.payload("powerbi.activity_events", {"activityEventEntities": [
        {"Id": "evt-change-after", "CreationTime": "2026-12-15T14:00:00Z", "Activity": "ViewReport", "Operation": "ViewReport", "UserId": USER_2, "WorkspaceId": WS_A, "ReportId": RPT_CHANGE, "DatasetId": MDL_B},
        {"Id": "evt-older-late", "CreationTime": "2026-12-11T07:00:00Z", "Activity": "ViewReport", "Operation": "ViewReport", "UserId": USER_2, "WorkspaceId": WS_A, "ReportId": RPT_BEFORE, "DatasetId": MDL_A},
    ]}, T_REOPEN, observed=T_OLDER)
    writer.payload("supplementary.incidents", supplementary("supplementary.incidents", [
        {"incident_id": "INC-INT-1", "opened_time": "2026-12-10T12:00:00Z", "severity": 2, "category": "gateway", "status": "reopened", "reopened": True, "affected_resource_id": CAP_1, "impact": "refresh delay"},
        {"incident_id": "INC-INT-2", "opened_time": "2026-12-16T08:00:00Z", "severity": 3, "category": "content", "status": "", "impact": "unknown"},
    ]), T_REOPEN, origin="supplementary")
    writer.payload("graph.user_license_assignments", {"value": [
        {"id": USER_1, "assignedLicenses": [{"skuId": SKU_PRO, "disabledPlans": []}], "licenseAssignmentStates": [{"skuId": SKU_PRO, "assignedByGroup": None, "state": "Active", "error": "None"}]},
    ]}, T_REOPEN)
    return {"baseline": BASELINE_ID, "runtime": str(runtime), "tenant": TENANT}


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    runtime = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else project / "runtime" / "de06f-integration-bronze"
    persist_integration_suite(runtime)
    print(json.dumps({"baseline": BASELINE_ID, "runtime": str(runtime), "tenant": TENANT}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
