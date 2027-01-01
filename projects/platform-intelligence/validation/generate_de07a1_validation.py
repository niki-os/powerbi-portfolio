"""Persist isolated kinfield-silver-de07a1-validation-1 Bronze fixtures."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from generate_silver_validation_1 import TENANT, FixtureWriter

BASELINE_ID = "kinfield-silver-de07a1-validation-1"

T_BIND = "2026-12-10T10:00:00Z"
T_EVENT = "2026-12-12T10:00:00Z"
T_LATE = "2026-12-15T12:00:00Z"
T_AFTER = "2026-12-16T10:00:00Z"
T_CUTOFF_EARLY = "2026-12-13T00:00:00Z"

WS_A = "a1111111-1111-4111-8111-111111111111"
WS_B = "a2222222-2222-4222-8222-222222222222"
RPT_EVENT = "b1111111-1111-4111-8111-111111111111"
RPT_BIND = "b2222222-2222-4222-8222-222222222222"
RPT_CONFLICT = "b3333333-3333-4333-8333-333333333333"
RPT_CHANGE = "b4444444-4444-4444-8444-444444444444"
RPT_CROSS = "b5555555-5555-4555-8555-555555555555"
RPT_LATE = "b6666666-6666-4666-8666-666666666666"
RPT_EFFECTIVE = "b7777777-7777-4777-8777-777777777777"
RPT_MISSING = "b8888888-8888-4888-8888-888888888888"
MDL_A = "c1111111-1111-4111-8111-111111111111"
MDL_B = "c2222222-2222-4222-8222-222222222222"
MDL_C = "c3333333-3333-4333-8333-333333333333"
MDL_UNKNOWN = "c9999999-9999-4999-8999-999999999999"
CAP_1 = "e1111111-1111-4111-8111-111111111111"
USER_ACTIVE = "f1111111-1111-4111-8111-111111111111"
USER_DEPARTED = "f2222222-2222-4222-8222-222222222222"
USER_DISABLED = "f3333333-3333-4333-8333-333333333333"
USER_ADMIN = "f4444444-4444-4444-8444-444444444444"
USER_UNKNOWN = "f5555555-5555-4555-8555-555555555555"
GROUP_1 = "11111111-aaaa-4111-8111-111111111111"
SP_1 = "99999999-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
SKU_PRO = "6cd5ca0b-6712-9451-4bec-b7f20a95c08c"


def supplementary(source_id: str, records: list[dict] | None = None, document: dict | None = None) -> dict:
    payload = {"source_id": source_id, "classification": "supplementary_operational", "contract": "de07a1_validation"}
    if document is not None:
        payload["document"] = document
        payload["classification"] = "configuration"
    else:
        payload["records"] = records or []
    return payload


def scanner(*, change_model: str = MDL_A, include_late: bool = False, conflict: bool = False, conflict_model: str = MDL_B) -> dict:
    reports_a = [
        {"id": RPT_EVENT, "name": "Event Model Report", "datasetId": MDL_A, "datasetWorkspaceId": WS_A},
        {"id": RPT_BIND, "name": "Binding Fallback Report", "datasetId": MDL_A, "datasetWorkspaceId": WS_A},
        {"id": RPT_CHANGE, "name": "Binding Change Report", "datasetId": change_model, "datasetWorkspaceId": WS_A},
        {
            "id": RPT_EFFECTIVE,
            "name": "Later Evidence Earlier Effective",
            "datasetId": MDL_A,
            "datasetWorkspaceId": WS_A,
            "datasetEffectiveStart": "2026-12-01T00:00:00Z",
        },
    ]
    if include_late:
        reports_a.append({"id": RPT_LATE, "name": "Later Evidence No Effective", "datasetId": MDL_A, "datasetWorkspaceId": WS_A})
    if conflict:
        reports_a.append({"id": RPT_CONFLICT, "name": "Conflicting Binding Report", "datasetId": conflict_model, "datasetWorkspaceId": WS_A})
    return {
        "workspaces": [
            {
                "id": WS_A,
                "name": "DE07A1 Workspace A",
                "type": "Workspace",
                "state": "Active",
                "capacityId": CAP_1,
                "isOnDedicatedCapacity": True,
                "reports": reports_a,
                "datasets": [
                    {"id": MDL_A, "name": "Model A", "isRefreshable": True},
                    {"id": MDL_B, "name": "Model B", "isRefreshable": True},
                    {"id": MDL_C, "name": "Model C", "isRefreshable": False},
                ],
            },
            {
                "id": WS_B,
                "name": "DE07A1 Workspace B",
                "type": "Workspace",
                "state": "Active",
                "capacityId": CAP_1,
                "isOnDedicatedCapacity": False,
                "reports": [
                    {"id": RPT_CROSS, "name": "Cross Workspace Report", "datasetId": MDL_A, "datasetWorkspaceId": WS_A},
                    {"id": RPT_MISSING, "name": "Unbound Report"},
                ],
                "datasets": [],
            },
        ]
    }


def persist_suite(runtime: Path) -> dict:
    if runtime.exists():
        shutil.rmtree(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    writer = FixtureWriter(runtime)
    writer.payload("powerbi.capacities", {"value": [{"id": CAP_1, "displayName": "DE07A1 F64", "sku": "F64", "state": "Active", "region": "East US"}]}, T_BIND)
    writer.payload(
        "graph.users",
        {
            "value": [
                {"id": USER_ACTIVE, "displayName": "Active Owner", "userPrincipalName": "active.owner@kinfield.example", "accountEnabled": True},
                {"id": USER_DEPARTED, "displayName": "Departed Owner", "userPrincipalName": "departed.owner@kinfield.example", "accountEnabled": True},
                {"id": USER_DISABLED, "displayName": "Disabled Owner", "userPrincipalName": "disabled.owner@kinfield.example", "accountEnabled": False},
                {"id": USER_ADMIN, "displayName": "External Admin", "userPrincipalName": "external.admin@kinfield.example", "accountEnabled": True, "userType": "Guest"},
                {"id": USER_UNKNOWN, "displayName": "Unknown Status", "userPrincipalName": "unknown.owner@kinfield.example", "accountEnabled": True},
            ]
        },
        T_BIND,
    )
    writer.payload("graph.groups", {"value": [{"id": GROUP_1, "displayName": "Owner Group", "securityEnabled": True}]}, T_BIND)
    writer.payload("graph.service_principals", {"value": [{"id": SP_1, "displayName": "Approved Service", "servicePrincipalType": "Application"}]}, T_BIND)
    writer.payload(
        "fabric.admin_workspaces",
        {
            "workspaces": [
                {"id": WS_A, "displayName": "DE07A1 Workspace A", "type": "Workspace", "state": "Active", "capacityId": CAP_1},
                {"id": WS_B, "displayName": "DE07A1 Workspace B", "type": "Workspace", "state": "Active"},
            ]
        },
        T_BIND,
    )
    writer.payload("powerbi.workspace_scanner", scanner(), T_BIND)
    writer.payload(
        "graph.subscribed_skus",
        {"value": [{"skuId": SKU_PRO, "skuPartNumber": "POWER_BI_PRO", "capabilityStatus": "Enabled", "consumedUnits": 2, "prepaidUnits": {"enabled": 4}}]},
        T_BIND,
    )
    writer.payload(
        "graph.user_license_assignments",
        {
            "value": [
                {
                    "id": USER_ACTIVE,
                    "assignedLicenses": [{"skuId": SKU_PRO}],
                    "licenseAssignmentStates": [
                        {"skuId": SKU_PRO, "assignedByGroup": None, "state": "Active", "error": "None"},
                        {"skuId": SKU_PRO, "assignedByGroup": GROUP_1, "state": "Active", "error": "None"},
                    ],
                }
            ]
        },
        T_BIND,
    )
    writer.payload(
        "supplementary.ownership_registry",
        supplementary(
            "supplementary.ownership_registry",
            [
                {"item_id": RPT_EVENT, "item_type": "report", "owner_principal_id": USER_ACTIVE, "owner_kind": "user", "owner_status": "active", "effective_from": "2026-12-01"},
                {"item_id": RPT_EVENT, "item_type": "report", "owner_principal_id": GROUP_1, "owner_kind": "group", "owner_status": "active", "effective_from": "2026-12-01"},
                {"item_id": RPT_BIND, "item_type": "report", "owner_principal_id": USER_DEPARTED, "owner_kind": "user", "owner_status": "departed", "effective_from": "2026-11-01", "effective_to": "2026-12-05"},
                {"item_id": RPT_BIND, "item_type": "report", "owner_principal_id": USER_ACTIVE, "owner_kind": "user", "owner_status": "active", "effective_from": "2026-12-06"},
                {"item_id": MDL_A, "item_type": "semantic_model", "owner_principal_id": SP_1, "owner_kind": "service", "owner_status": "active", "effective_from": "2026-12-01"},
                {"item_id": MDL_B, "item_type": "semantic_model", "owner_principal_id": USER_DISABLED, "owner_kind": "user", "owner_status": "disabled", "effective_from": "2026-12-01"},
                {"item_id": RPT_CROSS, "item_type": "report", "owner_principal_id": None, "owner_kind": "none", "owner_status": "absent", "effective_from": "2026-12-01"},
                {"item_id": RPT_MISSING, "item_type": "report", "owner_principal_id": USER_UNKNOWN, "owner_kind": "user", "owner_status": "unknown", "effective_from": "2026-12-01"},
            ],
        ),
        T_BIND,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.content_lifecycle",
        supplementary(
            "supplementary.content_lifecycle",
            [
                {"content_id": RPT_EVENT, "content_type": "report", "workspace_id": WS_A, "created_at": "2026-09-01T00:00:00Z", "lifecycle_status": "active", "effective_from": "2026-09-01", "observed_at": "2026-12-10T00:00:00Z", "source_classification": "explicit_creation"},
                {"content_id": RPT_BIND, "content_type": "report", "workspace_id": WS_A, "created_at": "2026-08-01T00:00:00Z", "deleted_at": "2026-12-14T00:00:00Z", "lifecycle_status": "deleted", "effective_from": "2026-12-14", "observed_at": "2026-12-14T00:00:00Z", "source_classification": "explicit_deletion"},
                {"content_id": RPT_CHANGE, "content_type": "report", "workspace_id": WS_A, "lifecycle_status": "active", "effective_from": "2026-12-01", "observed_at": "2026-12-10T00:00:00Z", "source_classification": "unknown_creation"},
                {"content_id": MDL_C, "content_type": "semantic_model", "workspace_id": WS_A, "created_at": "2026-12-11T00:00:00Z", "lifecycle_status": "active", "effective_from": "2026-12-11", "source_classification": "explicit_creation"},
            ],
        ),
        T_BIND,
        origin="supplementary",
    )
    writer.outcome("powerbi.workspace_scanner", T_EVENT, resource_id="incomplete-scan", completeness="partial", status_code=200)
    writer.payload(
        "supplementary.freshness_requirements",
        supplementary(
            "supplementary.freshness_requirements",
            [
                {"model_id": MDL_A, "refresh_dependent": True, "freshness_class": "daily", "max_age_hours": 24, "duration_threshold_minutes": 30, "effective_from": "2026-12-01", "effective_to": "2026-12-10"},
                {"model_id": MDL_B, "refresh_dependent": True, "freshness_class": "weekly", "max_age_hours": 168, "duration_threshold_minutes": 90, "effective_from": "2026-12-01"},
                {"model_id": MDL_C, "refresh_dependent": False, "freshness_class": "not_applicable", "effective_from": "2026-12-01"},
            ],
        ),
        T_BIND,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.freshness_requirements",
        supplementary(
            "supplementary.freshness_requirements",
            [
                {"model_id": MDL_A, "refresh_dependent": True, "freshness_class": "daily", "max_age_hours": 24, "duration_threshold_minutes": 45, "effective_from": "2026-12-11"},
                {"model_id": MDL_UNKNOWN, "freshness_class": "unknown", "effective_from": "2026-12-11"},
            ],
        ),
        T_LATE,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.governance_policy",
        supplementary("supplementary.governance_policy", document={"policy_id": "de07a1-policy", "version": "de07a1-policy", "max_direct_users": 10}),
        T_BIND,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.governance_exceptions",
        supplementary(
            "supplementary.governance_exceptions",
            [
                {"exception_id": "EX-APPROVED", "exception_type": "direct_user_limit", "policy_id": "de07a1-policy", "workspace_id": WS_A, "approval_status": "approved", "effective_from": "2026-12-01", "effective_to": "2026-12-31", "reason": "Approved sharing", "approval_reference": "APR-1"},
                {"exception_id": "EX-OTHER-POLICY", "exception_type": "workload_placement", "policy_id": "other-policy", "workspace_id": WS_A, "approval_status": "approved", "effective_from": "2026-12-01", "reason": "Unrelated policy"},
                {"exception_id": "EX-OTHER-WS", "exception_type": "direct_user_limit", "policy_id": "de07a1-policy", "workspace_id": WS_B, "approval_status": "approved", "effective_from": "2026-12-01", "reason": "Unrelated resource"},
                {"exception_id": "EX-EXPIRED", "exception_type": "direct_user_limit", "policy_id": "de07a1-policy", "workspace_id": WS_A, "approval_status": "approved", "effective_from": "2026-11-01", "effective_to": "2026-11-30", "reason": "Expired"},
                {"exception_id": "EX-REVOKED", "exception_type": "elevated_access", "policy_id": "de07a1-policy", "workspace_id": WS_A, "approval_status": "revoked", "effective_from": "2026-12-01", "effective_to": "2026-12-08", "reason": "Revoked"},
                {"exception_id": "EX-PENDING", "exception_type": "personal_workspace_sharing", "policy_id": "de07a1-policy", "workspace_id": WS_A, "approval_status": "pending", "effective_from": "2026-12-01", "reason": "Pending"},
                {"exception_id": "EX-UNKNOWN", "exception_type": "workspace_compliance", "policy_id": "de07a1-policy", "workspace_id": WS_A, "approval_status": "unknown", "effective_from": "2026-12-01", "reason": "Unknown approval"},
            ],
        ),
        T_BIND,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.approved_external_admins",
        supplementary(
            "supplementary.approved_external_admins",
            [
                {"principal_id": USER_ADMIN, "workspace_id": WS_A, "role_scope": "Admin", "approval_status": "approved", "effective_from": "2026-12-01", "effective_to": "2026-12-31"},
                {"principal_id": USER_ADMIN, "workspace_id": WS_B, "role_scope": "Admin", "approval_status": "expired", "effective_from": "2026-11-01", "effective_to": "2026-11-30"},
                {"principal_id": USER_UNKNOWN, "workspace_id": WS_A, "role_scope": "Admin", "approval_status": "revoked", "effective_from": "2026-12-01", "effective_to": "2026-12-05"},
                {"principal_id": USER_DEPARTED, "workspace_id": WS_A, "approval_status": "unknown", "effective_from": "2026-12-01"},
            ],
        ),
        T_BIND,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.workload_requirements",
        supplementary(
            "supplementary.workload_requirements",
            [
                {"workspace_id": WS_A, "license_requirement": "named_user_power_bi", "capacity_placement": "dedicated", "effective_from": "2026-12-01"},
                {"workspace_id": WS_B, "license_requirement": "capacity_consumer", "capacity_placement": "shared_or_dedicated", "effective_from": "2026-12-01"},
            ],
        ),
        T_BIND,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.workload_requirements",
        supplementary(
            "supplementary.workload_requirements",
            [{"workspace_id": WS_B, "license_requirement": "capacity_consumer", "capacity_placement": "shared_only", "effective_from": "2026-12-14"}],
        ),
        T_LATE,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.capacity_expenditure",
        supplementary(
            "supplementary.capacity_expenditure",
            [
                {"capacity_id": CAP_1, "period_start": "2026-11-01", "period_end": "2026-11-30", "amount_demonstration_dollars": 250.0, "expenditure_category": "capacity"},
                {"capacity_id": CAP_1, "period_start": "2026-12-01", "period_end": "2026-12-15", "amount_demonstration_dollars": 0.0, "expenditure_category": "capacity"},
                {"capacity_id": CAP_1, "period_start": "2026-12-01", "period_end": "2026-12-31", "amount_demonstration_dollars": 125.0, "expenditure_category": "capacity"},
            ],
        ),
        T_BIND,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.license_expenditure",
        supplementary(
            "supplementary.license_expenditure",
            [
                {"period_start": "2026-11-01", "period_end": "2026-11-30", "sku_part_number": "POWER_BI_PRO", "amount_demonstration_dollars": 100.0},
                {"period_start": "2026-12-01", "period_end": "2026-12-15", "sku_part_number": "POWER_BI_PRO", "amount_demonstration_dollars": 40.0},
            ],
        ),
        T_BIND,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.item_permissions",
        supplementary(
            "supplementary.item_permissions",
            [
                {"item_id": RPT_EVENT, "workspace_id": WS_A, "principal_id": USER_ACTIVE, "permission": "Read", "effective_from": "2026-12-01", "observation_kind": "direct"},
            ],
        ),
        T_BIND,
        origin="supplementary",
    )
    writer.payload(
        "supplementary.adoption_targets",
        supplementary(
            "supplementary.adoption_targets",
            document={
                "version": "de07a1-adoption",
                "full_month_active_users": 12,
                "months": [{"period_start": "2026-12-01", "period_end": "2026-12-15", "full_month_active_users": 12}],
            },
        ),
        T_BIND,
        origin="supplementary",
    )
    writer.payload(
        "powerbi.activity_events",
        {
            "activityEventEntities": [
                {"Id": "evt-view-verified", "CreationTime": "2026-12-11T02:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_EVENT, "DatasetId": MDL_A},
                {"Id": "evt-download-unverified", "CreationTime": "2026-12-11T03:00:00Z", "Operation": "DownloadReport", "Activity": "DownloadReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_BIND, "DatasetId": MDL_A},
                {"Id": "evt-refresh-nonconsumption", "CreationTime": "2026-12-11T04:00:00Z", "Operation": "RefreshDataset", "Activity": "RefreshDataset", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "DatasetId": MDL_A},
                {"Id": "evt-analyze-dataset", "CreationTime": "2026-12-11T05:00:00Z", "Operation": "AnalyzeInExcelDataset", "Activity": "AnalyzeInExcelDataset", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "DatasetId": MDL_A},
                {"Id": "evt-cross", "CreationTime": "2026-12-11T06:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_B, "ReportId": RPT_CROSS, "DatasetId": MDL_A},
                {"Id": "evt-missing-bind", "CreationTime": "2026-12-11T07:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_B, "ReportId": RPT_MISSING, "DatasetId": MDL_A},
                {"Id": "evt-unknown-model", "CreationTime": "2026-12-11T08:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_EVENT, "DatasetId": MDL_UNKNOWN},
                {"Id": "evt-no-dataset", "CreationTime": "2026-12-11T09:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_BIND},
                {"Id": "evt-unsupported", "CreationTime": "2026-12-11T10:00:00Z", "Operation": "KinfieldUnknownOperation", "Activity": "KinfieldUnknownOperation", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_EVENT, "DatasetId": MDL_A},
                {"Id": "evt-change-before", "CreationTime": "2026-12-11T11:00:00Z", "Operation": "DownloadReport", "Activity": "DownloadReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_CHANGE, "DatasetId": MDL_A},
                {"Id": "evt-effective", "CreationTime": "2026-12-11T12:00:00Z", "Operation": "DownloadReport", "Activity": "DownloadReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_EFFECTIVE, "DatasetId": MDL_A},
                {"Id": "evt-late", "CreationTime": "2026-12-11T13:00:00Z", "Operation": "DownloadReport", "Activity": "DownloadReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_LATE, "DatasetId": MDL_A},
                {"Id": "evt-dup", "CreationTime": "2026-12-11T14:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_EVENT, "DatasetId": MDL_A},
            ]
        },
        T_EVENT,
    )
    writer.payload(
        "powerbi.activity_events",
        {
            "activityEventEntities": [
                {"Id": "evt-dup", "CreationTime": "2026-12-11T14:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_EVENT, "DatasetId": MDL_A},
            ]
        },
        T_EVENT,
    )
    writer.payload("powerbi.workspace_scanner", scanner(change_model=MDL_B, include_late=True, conflict=True, conflict_model=MDL_B), T_LATE)
    writer.payload("powerbi.workspace_scanner", scanner(change_model=MDL_B, include_late=True, conflict=True, conflict_model=MDL_A), T_LATE)
    writer.payload(
        "powerbi.activity_events",
        {
            "activityEventEntities": [
                {"Id": "evt-conflict", "CreationTime": "2026-12-15T14:00:00Z", "Operation": "DownloadReport", "Activity": "DownloadReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_CONFLICT, "DatasetId": MDL_A},
                {"Id": "evt-change-after", "CreationTime": "2026-12-15T15:00:00Z", "Operation": "DownloadReport", "Activity": "DownloadReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_CHANGE, "DatasetId": MDL_B},
                {"Id": "evt-disagree", "CreationTime": "2026-12-15T16:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_CHANGE, "DatasetId": MDL_A},
            ]
        },
        T_AFTER,
    )
    writer.payload(
        "powerbi.activity_events",
        {
            "activityEventEntities": [
                {"Id": "evt-after-cutoff", "CreationTime": "2026-12-16T08:00:00Z", "Operation": "ViewReport", "Activity": "ViewReport", "UserId": USER_ACTIVE, "WorkspaceId": WS_A, "ReportId": RPT_EVENT, "DatasetId": MDL_A},
            ]
        },
        "2026-12-17T10:00:00Z",
    )
    return {"baseline": BASELINE_ID, "runtime": str(runtime), "tenant": TENANT, "early_cutoff": T_CUTOFF_EARLY}


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    runtime = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else project / "runtime" / "de07a1-validation-bronze"
    print(json.dumps(persist_suite(runtime)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
