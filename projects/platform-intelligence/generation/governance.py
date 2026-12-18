"""Ownership, permissions, policy, and other original demonstration contracts."""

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
    for report in world["reports"]:
        if report["key"] == "report-personal-incomplete":
            continue
        owner_key, kind, status, start, end = _owner_for_report(report["key"])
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
    for model in world["models"]:
        if model["key"] == "model-unbound":
            continue
        owner_key, kind, status, start = _owner_for_model(model["key"])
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
    permissions = [
        _permission(world, "ws-personal-item", "report-personal-item", "giles", "Read"),
        _permission(world, "ws-personal-both", "report-personal-both", "giles", "Read"),
        _permission(world, "ws-personal-exception", "report-personal-exception", "farah", "Read"),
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
        {"exception_type": "direct_user_limit", "workspace_id": eid("ws-exception-access")},
        {"exception_type": "structural_compliance", "workspace_id": eid("ws-exception-structure")},
        {"exception_type": "personal_sharing", "workspace_id": eid("ws-personal-exception")},
        {"exception_type": "single_report_model", "workspace_id": eid("ws-people-prod")},
        {"exception_type": "workload_placement", "workspace_id": eid("ws-either")},
    ]
    admins = [
        {"principal_id": people["nico"]["id"], "workspace_id": eid("ws-commercial-prod")},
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
    return "ellie", "user", "active", "2026-01-10"


def _permission(world, workspace_key, report_key, person_key, permission) -> dict:
    workspace = next(row for row in world["workspaces"] if row["key"] == workspace_key)
    report = next(row for row in world["reports"] if row["key"] == report_key)
    person = next(row for row in world["people"] if row["key"] == person_key)
    return {
        "effective_from": "2026-04-02",
        "item_id": report["id"],
        "permission": permission,
        "principal_id": person["id"],
        "workspace_id": workspace["id"],
    }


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
