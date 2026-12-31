"""Persist isolated kinfield-silver-operational-validation-1 Bronze fixtures."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from generate_silver_validation_1 import TENANT, FixtureWriter

BASELINE_ID = "kinfield-silver-operational-validation-1"
RUN_ID = "silver-operational-validation-1"
T0 = "2026-08-14T10:00:00Z"
T1 = "2026-12-10T10:00:00Z"
T2 = "2026-12-12T10:00:00Z"
T3 = "2026-12-14T10:00:00Z"
T4 = "2026-12-16T10:00:00Z"
T_LATE = "2026-12-11T08:00:00Z"
T_RECOVERY = "2026-12-18T10:00:00Z"

WS_A = "a1111111-1111-4111-8111-111111111111"
WS_B = "a2222222-2222-4222-8222-222222222222"
RPT_A = "b1111111-1111-4111-8111-111111111111"
RPT_CROSS = "b2222222-2222-4222-8222-222222222222"
RPT_MISSING = "b3333333-3333-4333-8333-333333333333"
MDL_A = "c1111111-1111-4111-8111-111111111111"
MDL_B = "c2222222-2222-4222-8222-222222222222"
MDL_FAIL = "c3333333-3333-4333-8333-333333333333"
MDL_EMPTY = "c4444444-4444-4444-8444-444444444444"
MDL_UNAUTH = "c5555555-5555-4555-8555-555555555555"
MDL_TRUNC = "c6666666-6666-4666-8666-666666666666"
CAP_1 = "e1111111-1111-4111-8111-111111111111"
GW_1 = "d1111111-1111-4111-8111-111111111111"
GW_UNKNOWN = "d2222222-2222-4222-8222-222222222222"
USER_1 = "f1111111-1111-4111-8111-111111111111"
USER_2 = "f2222222-2222-4222-8222-222222222222"
USER_3 = "f3333333-3333-4333-8333-333333333333"
GROUP_1 = "11111111-aaaa-4111-8111-111111111111"
SKU_PRO = "6cd5ca0b-6712-9451-4bec-b7f20a95c08c"
SKU_PPU = "f8a1db68-be16-40ed-86d5-cb42ce701560"
UNRESOLVED_REPORT = "b9999999-9999-4999-8999-999999999999"


def scanner(reports_a_model: str = MDL_A) -> dict:
    return {
        "workspaces": [
            {
                "id": WS_A,
                "name": "Operational Workspace A",
                "type": "Workspace",
                "state": "Active",
                "capacityId": CAP_1,
                "isOnDedicatedCapacity": True,
                "reports": [
                    {
                        "id": RPT_A,
                        "name": "Operational Report A",
                        "datasetId": reports_a_model,
                        "datasetWorkspaceId": WS_A,
                        "endorsementDetails": {"endorsement": "Promoted"},
                    }
                ],
                "datasets": [
                    {"id": MDL_A, "name": "Operational Model A", "gatewayId": GW_1, "isRefreshable": True, "targetStorageMode": "Import"},
                    {"id": MDL_FAIL, "name": "Failing Model", "isRefreshable": True},
                    {"id": MDL_EMPTY, "name": "Empty History Model", "isRefreshable": True},
                    {"id": MDL_UNAUTH, "name": "Unauthorized History Model", "isRefreshable": True},
                    {"id": MDL_TRUNC, "name": "Truncated History Model", "isRefreshable": True},
                ],
            },
            {
                "id": WS_B,
                "name": "Operational Workspace B",
                "type": "Workspace",
                "state": "Active",
                "capacityId": CAP_1,
                "isOnDedicatedCapacity": True,
                "reports": [
                    {
                        "id": RPT_CROSS,
                        "name": "Cross Workspace Report",
                        "datasetId": MDL_A,
                        "datasetWorkspaceId": WS_A,
                    },
                    {"id": RPT_MISSING, "name": "Unbound Report"},
                ],
                "datasets": [{"id": MDL_B, "name": "Operational Model B", "targetStorageMode": "DirectQuery", "isRefreshable": False}],
            },
        ]
    }


def activity(events: list[dict], continuation: str | None = None) -> dict:
    return {"activityEventEntities": events, "continuationToken": continuation, "continuationUri": None}


def event(event_id: str, operation: str, created: str, user: str, workspace: str, report: str | None = None, model: str | None = None) -> dict:
    row = {
        "Id": event_id,
        "CreationTime": created,
        "Activity": operation,
        "Operation": operation,
        "UserId": user,
        "WorkspaceId": workspace,
    }
    if report:
        row["ReportId"] = report
    if model:
        row["DatasetId"] = model
    return row


def supplementary(source_id: str, records: list[dict] | None = None, document: dict | None = None) -> dict:
    payload = {"source_id": source_id, "classification": "supplementary_operational", "contract": "operational_validation"}
    if document is not None:
        payload["document"] = document
        payload["classification"] = "configuration"
    else:
        payload["records"] = records or []
    return payload


def persist_operational_suite(runtime: Path, through: str = T_RECOVERY) -> dict:
    if runtime.exists():
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    writer = FixtureWriter(runtime)
    writer.payload("powerbi.capacities", {"value": [{"id": CAP_1, "displayName": "Operational F64", "sku": "F64", "state": "Active", "region": "East US"}]}, T1)
    writer.payload(
        "graph.users",
        {"value": [
            {"id": USER_1, "displayName": "Alex Owner", "userPrincipalName": "alex.owner@kinfield.example", "accountEnabled": True},
            {"id": USER_2, "displayName": "Blair Analyst", "userPrincipalName": "blair.analyst@kinfield.example", "accountEnabled": True},
            {"id": USER_3, "displayName": "Casey Departed", "userPrincipalName": "casey.departed@kinfield.example", "accountEnabled": False},
        ]},
        T1,
    )
    writer.payload("graph.groups", {"value": [{"id": GROUP_1, "displayName": "License Group", "securityEnabled": True}]}, T1)
    writer.payload("fabric.admin_workspaces", {"workspaces": [
        {"id": WS_A, "displayName": "Operational Workspace A", "type": "Workspace", "state": "Active", "capacityId": CAP_1},
        {"id": WS_B, "displayName": "Operational Workspace B", "type": "Workspace", "state": "Active", "capacityId": CAP_1},
    ]}, T1)
    writer.payload("powerbi.workspace_scanner", scanner(), T1)
    writer.payload("graph.subscribed_skus", {"value": [
        {"skuId": SKU_PRO, "skuPartNumber": "POWER_BI_PRO", "capabilityStatus": "Enabled", "consumedUnits": 2, "prepaidUnits": {"enabled": 4}},
        {"skuId": SKU_PPU, "skuPartNumber": "POWER_BI_PREMIUM_PER_USER", "capabilityStatus": "Enabled", "consumedUnits": 1, "prepaidUnits": {"enabled": 2}},
    ]}, T1)
    writer.payload(
        "graph.user_license_assignments",
        {"value": [
            {
                "id": USER_1,
                "assignedLicenses": [{"skuId": SKU_PRO, "disabledPlans": []}, {"skuId": SKU_PPU, "disabledPlans": []}],
                "licenseAssignmentStates": [
                    {"skuId": SKU_PRO, "assignedByGroup": None, "state": "Active", "error": "None"},
                    {"skuId": SKU_PRO, "assignedByGroup": GROUP_1, "state": "Active", "error": "None"},
                    {"skuId": SKU_PPU, "assignedByGroup": None, "state": "Active", "error": "None"},
                ],
            },
            {
                "id": USER_2,
                "assignedLicenses": [{"skuId": SKU_PRO, "disabledPlans": []}],
                "licenseAssignmentStates": [{"skuId": SKU_PRO, "assignedByGroup": GROUP_1, "state": "Active", "error": "None"}],
            },
            {
                "id": USER_3,
                "assignedLicenses": [{"skuId": SKU_PRO, "disabledPlans": []}],
                "licenseAssignmentStates": [{"skuId": SKU_PRO, "assignedByGroup": None, "state": "Error", "error": "MutuallyExclusiveViolation"}],
            },
        ]},
        T1,
    )
    writer.outcome("graph.license_details", T1, resource_id=USER_1, completeness="unsupported", status_code=403)
    writer.payload("fabric.tenant_settings", {"tenantSettings": [{"settingName": "Service principals can use Fabric APIs", "enabled": True}]}, T1)
    writer.payload("supplementary.gateway_inventory", supplementary("supplementary.gateway_inventory", [
        {"gateway_id": GW_1, "gateway_name": "Operational Gateway", "gateway_status": "Live"},
        {"gateway_id": GW_UNKNOWN, "gateway_name": "Unknown State Gateway", "gateway_status": "Unknown"},
    ]), T1, origin="supplementary")
    writer.payload("supplementary.gateway_availability", supplementary("supplementary.gateway_availability", [
        {"gateway_id": GW_1, "interval_start": "2026-12-10T00:00:00Z", "interval_end": "2026-12-10T01:00:00Z", "state": "available"},
        {"gateway_id": GW_1, "interval_start": "2026-12-10T01:00:00Z", "interval_end": "2026-12-10T02:00:00Z", "state": "unavailable"},
        {"gateway_id": GW_1, "interval_start": "2026-12-10T02:00:00Z", "interval_end": "2026-12-10T03:00:00Z", "state": "maintenance"},
        {"gateway_id": GW_UNKNOWN, "interval_start": "2026-12-10T00:00:00Z", "interval_end": "2026-12-10T01:00:00Z", "state": "unknown"},
        {"gateway_id": GW_1, "interval_start": "2026-12-10T00:00:00Z", "interval_end": "2026-12-10T01:00:00Z", "state": "unavailable"},
    ]), T1, origin="supplementary")
    writer.payload("supplementary.gateway_architecture", supplementary("supplementary.gateway_architecture", [{"model_id": MDL_A, "architecture_class": "gateway_required"}]), T1, origin="supplementary")
    writer.payload("supplementary.capacity_performance", supplementary("supplementary.capacity_performance", [
        {"capacity_id": CAP_1, "hour_start": "2026-12-10T00:00:00Z", "eligible_operations": 10, "normal_operations": 10, "delayed_operations": 0, "rejected_operations": 0, "utilization_pct": 0, "telemetry_observed": True},
        {"capacity_id": CAP_1, "hour_start": "2026-12-10T01:00:00Z", "eligible_operations": 12, "normal_operations": 9, "delayed_operations": 2, "rejected_operations": 1, "utilization_pct": 40, "telemetry_observed": True},
        {"capacity_id": CAP_1, "hour_start": "2026-12-10T02:00:00Z", "telemetry_observed": False},
        {"capacity_id": CAP_1, "hour_start": "2026-12-10T03:00:00Z", "eligible_operations": 5, "normal_operations": 1, "delayed_operations": 1, "rejected_operations": 1, "telemetry_observed": True},
    ]), T1, origin="supplementary")
    writer.payload("supplementary.ownership_registry", supplementary("supplementary.ownership_registry", [
        {"item_id": RPT_A, "item_type": "report", "owner_principal_id": USER_1, "owner_kind": "user", "effective_from": "2026-12-01"},
        {"item_id": RPT_A, "item_type": "report", "owner_principal_id": GROUP_1, "owner_kind": "group", "effective_from": "2026-12-01"},
        {"item_id": MDL_A, "item_type": "semantic_model", "owner_principal_id": USER_1, "owner_kind": "user", "effective_from": "2026-12-01"},
    ]), T1, origin="supplementary")
    writer.payload("supplementary.employment_status", supplementary("supplementary.employment_status", [
        {"principal_id": USER_1, "employment_status": "active_employee"},
        {"principal_id": USER_3, "employment_status": "departed_employee"},
    ]), T1, origin="supplementary")
    writer.payload("supplementary.content_lifecycle", supplementary("supplementary.content_lifecycle", [
        {"content_id": RPT_A, "lifecycle_status": "active", "endorsement": "Promoted"},
        {"content_id": RPT_CROSS, "lifecycle_status": "active"},
    ]), T1, origin="supplementary")
    writer.payload("supplementary.freshness_requirements", supplementary("supplementary.freshness_requirements", [{"model_id": MDL_A, "max_age_hours": 24}]), T1, origin="supplementary")
    writer.payload("supplementary.governance_policy", supplementary("supplementary.governance_policy", document={"policy_id": "ops-policy-1", "version": "ops-policy-1", "max_direct_users": 10}), T1, origin="supplementary")
    writer.payload("supplementary.governance_exceptions", supplementary("supplementary.governance_exceptions", [
        {"exception_id": "EX-EFFECTIVE", "workspace_id": WS_A, "reason": "Approved temporary sharing", "effective_from": "2026-12-01", "effective_to": "2026-12-31", "approval_status": "approved"},
        {"exception_id": "EX-EXPIRED", "workspace_id": WS_B, "reason": "Expired exception", "effective_from": "2026-11-01", "effective_to": "2026-11-30", "approval_status": "approved"},
    ]), T1, origin="supplementary")
    writer.payload("supplementary.approved_external_admins", supplementary("supplementary.approved_external_admins", [{"principal_id": USER_2, "workspace_id": WS_A}]), T1, origin="supplementary")
    writer.payload("supplementary.adoption_targets", supplementary("supplementary.adoption_targets", document={"version": "ops-adoption-1", "full_month_active_users": 8}), T1, origin="supplementary")
    writer.payload("supplementary.workload_requirements", supplementary("supplementary.workload_requirements", [{"workspace_id": WS_A, "license_requirement": "named_user_power_bi"}]), T1, origin="supplementary")
    writer.payload("supplementary.license_expenditure", supplementary("supplementary.license_expenditure", [{"period_start": "2026-12-01", "sku_part_number": "POWER_BI_PRO", "amount": 20.00, "currency_code": "USD"}]), T1, origin="supplementary")
    writer.payload("supplementary.capacity_expenditure", supplementary("supplementary.capacity_expenditure", [{"capacity_id": CAP_1, "period_start": "2026-12-01", "amount": 250.00, "currency_code": "USD"}]), T1, origin="supplementary")
    writer.payload("supplementary.incidents", supplementary("supplementary.incidents", [{"incident_id": "INC-OPS-1", "opened_time": "2026-12-10T12:00:00Z", "severity": 2, "category": "gateway", "status": "open"}]), T1, origin="supplementary")
    writer.outcome("powerbi.activity_events", T0, resource_id="2026-08-15", completeness="failed", status_code=500)
    if through == T1:
        return {"baseline": BASELINE_ID, "through": through}

    writer.payload(
        "powerbi.activity_events",
        activity([
            event("evt-view-a", "ViewReport", "2026-12-11T02:15:00Z", USER_2, WS_A, RPT_A, MDL_A),
            event("evt-create-a", "CreateReport", "2026-12-11T03:00:00Z", USER_1, WS_A, RPT_A),
            event("evt-refresh-a", "RefreshDataset", "2026-12-11T04:00:00Z", USER_1, WS_A, model=MDL_A),
            event("evt-share-a", "ShareReport", "2026-12-11T05:00:00Z", USER_1, WS_A, RPT_A),
            event("evt-unknown-a", "KinfieldUnknownOperation", "2026-12-11T06:00:00Z", USER_2, WS_A, RPT_A),
            event("evt-cross", "ViewReport", "2026-12-11T07:00:00Z", USER_2, WS_B, RPT_CROSS, MDL_A),
            event("evt-unresolved", "ViewReport", "2026-12-11T08:00:00Z", USER_2, WS_A, UNRESOLVED_REPORT),
            event("evt-same-attrs-1", "ViewReport", "2026-12-11T09:00:00Z", USER_2, WS_A, RPT_A, MDL_A),
            event("evt-same-attrs-2", "ViewReport", "2026-12-11T09:00:00Z", USER_2, WS_A, RPT_A, MDL_A),
        ]),
        T2,
    )
    writer.payload(
        "powerbi.activity_events",
        activity([
            event("evt-view-a", "ViewReport", "2026-12-11T02:15:00Z", USER_2, WS_A, RPT_A, MDL_A),
            event("evt-download-a", "DownloadReport", "2026-12-11T10:00:00Z", USER_2, WS_A, RPT_A, MDL_A),
        ]),
        T2,
    )
    writer.payload("powerbi.activity_events", activity([]), T2)
    writer.outcome("powerbi.activity_events", T2, resource_id="2026-12-13", completeness="unauthorized", status_code=403)
    writer.payload("powerbi.refresh_history", {"value": [{"requestId": "ref-complete", "refreshType": "ViaApi", "startTime": "2026-12-11T01:00:00Z", "endTime": "2026-12-11T01:04:00Z", "status": "Completed", "datasetId": MDL_A}]}, T2, resource_id=MDL_A)
    writer.payload("powerbi.refresh_history", {"value": [{"requestId": "ref-failed", "refreshType": "Scheduled", "startTime": "2026-12-11T02:00:00Z", "endTime": "2026-12-11T02:10:00Z", "status": "Failed", "datasetId": MDL_FAIL}]}, T2, resource_id=MDL_FAIL)
    writer.payload("powerbi.refresh_history", {"value": [{"requestId": "ref-progress", "refreshType": "ViaApi", "startTime": "2026-12-11T03:00:00Z", "status": "Unknown", "datasetId": MDL_A}]}, T2, resource_id=MDL_A)
    writer.payload("powerbi.refresh_history", {"value": [{"requestId": "ref-cancel", "refreshType": "ViaApi", "startTime": "2026-12-11T03:30:00Z", "endTime": "2026-12-11T03:31:00Z", "status": "Cancelled", "datasetId": MDL_A}]}, T2, resource_id=MDL_A)
    writer.payload("powerbi.refresh_history", {"value": [{"requestId": "ref-bad-time", "refreshType": "ViaApi", "startTime": "2026-12-11T05:00:00Z", "endTime": "2026-12-11T04:00:00Z", "status": "Completed", "datasetId": MDL_A}]}, T2, resource_id=MDL_A)
    writer.payload("powerbi.refresh_history", {"value": []}, T2, resource_id=MDL_EMPTY)
    writer.outcome("powerbi.refresh_history", T2, resource_id=MDL_UNAUTH, completeness="unauthorized", status_code=403)
    writer.payload("powerbi.refresh_history", {"value": [{"requestId": "ref-trunc", "refreshType": "ViaApi", "startTime": "2026-12-11T06:00:00Z", "endTime": "2026-12-11T06:04:00Z", "status": "Completed", "datasetId": MDL_TRUNC}], "@odata.nextLink": "https://api.powerbi.com/next"}, T2, resource_id=MDL_TRUNC, completeness="partial")
    writer.payload("powerbi.refreshables", {"value": [{"id": MDL_A, "kind": "Dataset", "refreshCount": 3, "refreshFailures": 0, "averageDuration": 240}]}, T2)
    if through == T2:
        return {"baseline": BASELINE_ID, "through": through}

    writer.payload("powerbi.workspace_scanner", scanner(reports_a_model=MDL_B), T3)
    writer.payload("powerbi.refresh_history", {"value": [{"requestId": "ref-progress", "refreshType": "ViaApi", "startTime": "2026-12-11T03:00:00Z", "endTime": "2026-12-11T03:20:00Z", "status": "Completed", "datasetId": MDL_A}]}, T3, resource_id=MDL_A)
    writer.payload("supplementary.incidents", supplementary("supplementary.incidents", [{"incident_id": "INC-OPS-1", "opened_time": "2026-12-10T12:00:00Z", "severity": 2, "category": "gateway", "status": "closed", "resolved_time": "2026-12-13T12:00:00Z"}]), T3, origin="supplementary")
    writer.payload(
        "graph.user_license_assignments",
        {"value": [{"id": USER_2, "assignedLicenses": [], "licenseAssignmentStates": []}]},
        T3,
    )
    writer.payload("supplementary.content_lifecycle", supplementary("supplementary.content_lifecycle", [{"content_id": RPT_A, "lifecycle_status": "active", "endorsement": "Certified"}]), T3, origin="supplementary")
    writer.payload("fabric.admin_workspaces", {"workspaces": [
        {"id": WS_A, "displayName": "Operational Workspace A", "type": "Workspace", "state": "Active", "capacityId": CAP_1},
        {"id": WS_B, "displayName": "Operational Workspace B", "type": "Workspace", "state": "Active"},
    ]}, T3)
    if through == T3:
        return {"baseline": BASELINE_ID, "through": through}

    writer.payload(
        "powerbi.activity_events",
        activity([event("evt-late", "ViewReport", "2026-12-11T11:00:00Z", USER_2, WS_A, RPT_A, MDL_A)]),
        T4,
        observed=T_LATE,
    )
    writer.payload(
        "powerbi.activity_events",
        activity([event("evt-aug15", "ViewReport", "2026-08-15T12:00:00Z", USER_2, WS_A, RPT_A, MDL_A)]),
        T_RECOVERY,
    )
    return {"baseline": BASELINE_ID, "through": through}


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    runtime = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else project / "runtime" / "de06e-operational-bronze"
    persist_operational_suite(runtime)
    print(json.dumps({"baseline": BASELINE_ID, "runtime": str(runtime), "tenant": TENANT}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
