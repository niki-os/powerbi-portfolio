"""Ownership, permissions, policy, lifecycle, and other original demonstration contracts."""

from __future__ import annotations

from generation.population import eid


def _record(source_id: str, classification: str, records: list[dict]) -> dict:
    return {
        "classification": classification,
        "contract": "original_demonstration",
        "records": records,
        "source_id": source_id,
    }


def _document(source_id: str, classification: str, document: dict) -> dict:
    return {
        "classification": classification,
        "contract": "original_demonstration",
        "document": document,
        "source_id": source_id,
    }


def build_governance(world: dict, policy: dict) -> dict[str, dict]:
    people = {row["key"]: row for row in world["people"]}
    groups = world["groups"][0]
    services = {row["key"]: row for row in world["services"]}
    ownership = []
    lifecycle = []
    for report in world["reports"]:
        owner_key, kind, status, start, end = _owner_for_report(report["key"])
        if report["created"][:10] > start:
            start = report["created"][:10]
        principal = _principal(owner_key, kind, people, groups, services)
        row = {
            "effective_from": start,
            "item_id": report["id"],
            "item_type": "report",
            "owner_kind": kind,
            "owner_principal_id": principal,
            "owner_status": status,
        }
        if end:
            row["effective_to"] = end
        ownership.append(row)
        if report["key"] == "report-old-used":
            ownership.append(
                {
                    "effective_from": "2026-10-01",
                    "item_id": report["id"],
                    "item_type": "report",
                    "owner_kind": "user",
                    "owner_principal_id": people["ada"]["id"],
                    "owner_status": "active",
                }
            )
        if report["key"] == "report-plain":
            ownership[-1]["effective_to"] = "2026-10-31"
            ownership.append(
                {
                    "effective_from": "2026-11-01",
                    "item_id": report["id"],
                    "item_type": "report",
                    "owner_kind": "user",
                    "owner_principal_id": people["jules"]["id"],
                    "owner_status": "departed",
                }
            )
        workspace = next(item for item in world["workspaces"] if item["key"] == report["workspace"])
        life = {
            "content_id": report["id"],
            "content_type": "report",
            "created_at": report["created"],
            "effective_from": report["created"][:10],
            "lifecycle_status": "deleted" if workspace.get("deleted_on") or report.get("deleted_on") else "active",
            "observed_at": "2026-12-15T23:59:59Z",
            "source_classification": "original_demonstration",
            "workspace_id": workspace["id"],
        }
        deleted_on = report.get("deleted_on") or workspace.get("deleted_on")
        if deleted_on:
            life["deleted_at"] = f"{deleted_on}T00:00:00Z"
        lifecycle.append(life)
    for model in world["models"]:
        owner_key, kind, status, start = _owner_for_model(model["key"])
        if model["created"][:10] > start:
            start = model["created"][:10]
        ownership.append(
            {
                "effective_from": start,
                "item_id": model["id"],
                "item_type": "semantic_model",
                "owner_kind": kind,
                "owner_principal_id": _principal(owner_key, kind, people, groups, services),
                "owner_status": status,
            }
        )
        workspace = next(item for item in world["workspaces"] if item["key"] == model["workspace"])
        lifecycle.append(
            {
                "content_id": model["id"],
                "content_type": "semantic_model",
                "created_at": model["created"],
                "effective_from": model["created"][:10],
                "lifecycle_status": "active",
                "observed_at": "2026-12-15T23:59:59Z",
                "source_classification": "original_demonstration",
                "workspace_id": workspace["id"],
            }
        )
    permissions = [
        _permission(world, "ws-personal-item", "report-personal-item", "giles", "Read", "2026-11-30"),
        _permission(world, "ws-personal-both", "report-personal-both", "giles", "Read", "2026-11-30"),
        _permission(world, "ws-personal-exception", "report-personal-exception", "farah", "Read", None),
        _empty_permission(world, "ws-personal-owner", "report-personal-owner"),
        _empty_permission(world, "ws-personal-ws", "report-personal-ws"),
        _empty_permission(world, "ws-personal-incomplete", "report-personal-incomplete"),
        _empty_permission(world, "ws-personal-item", "report-personal-item", "2026-12-01"),
        _empty_permission(world, "ws-personal-both", "report-personal-both", "2026-12-01"),
    ]
    freshness = []
    architecture = []
    for model in world["models"]:
        dependent = model["mode"] == "import"
        freshness.append(
            {
                "duration_threshold_minutes": model["duration_threshold_minutes"] or 0,
                "freshness_class": model["freshness"],
                "max_age_hours": model["max_age_hours"] or 0,
                "model_id": model["id"],
                "refresh_dependent": dependent,
            }
        )
        architecture.append({"architecture_class": model["architecture"], "model_id": model["id"]})
    workload = []
    for workspace in world["workspaces"]:
        if workspace["key"] == "ws-operations-sandbox":
            continue
        license_requirement, placement = _workload(workspace["key"])
        workload.append(
            {
                "capacity_placement": placement,
                "license_requirement": license_requirement,
                "workspace_id": workspace["id"],
            }
        )
    exceptions = [
        _exception("EX-001", "direct_user_limit", "ws-exception-access", "approved", "2026-04-01", None, "Standing access exception"),
        _exception("EX-002", "structural_compliance", "ws-exception-structure", "approved", "2026-04-01", None, "Standing structure exception"),
        _exception("EX-003", "personal_sharing", "ws-personal-exception", "approved", "2026-04-01", None, "Approved personal share"),
        _exception("EX-004", "single_report_model", "ws-people-prod", "approved", "2026-04-01", None, "Single-report exception"),
        _exception("EX-005", "workload_placement", "ws-either", "approved", "2026-04-01", None, "Either placement allowed"),
        _exception("EX-006", "direct_user_limit", "ws-excess-access", "approved", "2026-12-01", None, "Future approval after remediation"),
        _exception("EX-007", "direct_user_limit", "ws-finance-prod", "approved", "2026-04-01", "2026-06-30", "Expired finance exception"),
        _exception("EX-008", "structural_compliance", "ws-missing-tag", "revoked", "2026-05-01", "2026-08-31", "Revoked tag exception"),
        _exception("EX-009", "direct_user_limit", "ws-excess-access", "approved", "2026-10-01", "2026-10-31", "Approval after the July violation"),
    ]
    admins = [
        {
            "effective_from": "2026-04-01",
            "principal_id": people["nico"]["id"],
            "workspace_id": eid("ws-commercial-prod"),
        }
    ]
    months = []
    for month, last in ((4, 30), (5, 31), (6, 30), (7, 31), (8, 31), (9, 30), (10, 31), (11, 30), (12, 15)):
        months.append(
            {
                "full_month_active_users": policy["full_month_active_user_target"],
                "period_end": f"2026-{month:02d}-{last:02d}",
                "period_start": f"2026-{month:02d}-01",
            }
        )
    return {
        "ownership_registry.json": _record("supplementary.ownership_registry", "supplementary_operational", ownership),
        "item_permissions.json": _record("supplementary.item_permissions", "supplementary_operational", permissions),
        "content_lifecycle.json": _record("supplementary.content_lifecycle", "supplementary_operational", lifecycle),
        "freshness_requirements.json": _record("supplementary.freshness_requirements", "configuration", freshness),
        "gateway_architecture.json": _record("supplementary.gateway_architecture", "configuration", architecture),
        "workload_requirements.json": _record("supplementary.workload_requirements", "configuration", workload),
        "governance_policy.json": _document(
            "supplementary.governance_policy",
            "configuration",
            {
                "full_month_days_december": policy["full_month_days_december"],
                "gateway_outage_hours": policy["gateway_outage_hours"],
                "max_direct_users": policy["max_direct_users"],
                "observed_days_december": policy["observed_days_december"],
                "rejected_operations_month": policy["rejected_operations_month"],
                "required_workspace_tag": policy["required_workspace_tag"],
                "unused_observation_days": policy["unused_observation_days"],
                "version": policy["version"],
            },
        ),
        "governance_exceptions.json": _record("supplementary.governance_exceptions", "configuration", exceptions),
        "approved_external_admins.json": _record("supplementary.approved_external_admins", "configuration", admins),
        "adoption_targets.json": _document(
            "supplementary.adoption_targets",
            "configuration",
            {"full_month_active_users": policy["full_month_active_user_target"], "months": months, "version": "kinfield-adoption-1"},
        ),
    }


def _principal(owner_key: str, kind: str, people: dict, groups: dict, services: dict) -> str:
    if kind == "none":
        return eid("owner-none")
    if kind == "group":
        return groups["id"]
    if kind == "service":
        return services[owner_key]["id"]
    return people[owner_key]["id"]


def _owner_for_report(key: str):
    if key == "report-old-used":
        return "jules", "user", "departed", "2026-03-01", "2026-09-30"
    if key == "report-certified":
        return "ken", "user", "disabled", "2026-02-01", None
    if key == "report-reused-1":
        return "svc-refresh", "service", "active", "2026-02-02", None
    if key == "report-reused-2":
        return "grp-finance-readers", "group", "active", "2026-02-03", None
    if key == "report-age-91":
        return "none", "none", "absent", "2026-03-31", None
    if key.startswith("report-personal-"):
        return "hana", "user", "active", "2026-04-01", None
    return "ada", "user", "active", "2026-01-15", None


def _owner_for_model(key: str):
    if key == "model-stale":
        return "jules", "user", "departed", "2026-01-10"
    if key == "model-long":
        return "ken", "user", "disabled", "2026-01-10"
    if key == "model-short":
        return "svc-deploy", "service", "active", "2026-01-10"
    if key == "model-fresh":
        return "grp-finance-readers", "group", "active", "2026-01-10"
    if key == "model-unbound":
        return "svc-refresh", "service", "active", "2026-01-10"
    return "ellie", "user", "active", "2026-01-10"


def _permission(world, workspace_key, report_key, person_key, permission, effective_to) -> dict:
    workspace = next(row for row in world["workspaces"] if row["key"] == workspace_key)
    report = next(row for row in world["reports"] if row["key"] == report_key)
    person = next(row for row in world["people"] if row["key"] == person_key)
    row = {
        "effective_from": "2026-04-02",
        "item_id": report["id"],
        "observation_kind": "grant",
        "permission": permission,
        "principal_id": person["id"],
        "workspace_id": workspace["id"],
    }
    if effective_to:
        row["effective_to"] = effective_to
    return row


def _empty_permission(world, workspace_key, report_key, effective_from: str = "2026-04-02") -> dict:
    workspace = next(row for row in world["workspaces"] if row["key"] == workspace_key)
    report = next(row for row in world["reports"] if row["key"] == report_key)
    return {
        "effective_from": effective_from,
        "item_id": report["id"],
        "observation_kind": "empty",
        "workspace_id": workspace["id"],
    }


def _exception(exception_id, kind, workspace_key, status, start, end, reason) -> dict:
    row = {
        "approval_reference": exception_id,
        "approval_status": status,
        "effective_from": start,
        "exception_id": exception_id,
        "exception_type": kind,
        "observed_at": f"{start}T00:00:00Z",
        "policy_id": "kinfield-policy-1",
        "reason": reason,
        "workspace_id": eid(workspace_key),
    }
    if end:
        row["effective_to"] = end
    return row


def _workload(key: str) -> tuple[str, str]:
    if key == "ws-people-prod":
        return "named_user_power_bi", "shared_only"
    if key == "ws-either":
        return "capacity_consumer", "shared_or_dedicated"
    if key in {"ws-commercial-prod", "ws-commercial-dev", "ws-excess-access"}:
        return "capacity_consumer", "dedicated"
    if key == "ws-platform-prod":
        return "named_user_power_bi", "dedicated"
    return "named_user_power_bi", "dedicated"
