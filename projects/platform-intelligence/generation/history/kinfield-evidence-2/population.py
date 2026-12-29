"""Stable Kinfield population. Identifiers come from uuid5, not from the clock."""

from __future__ import annotations

import uuid

NAMESPACE = uuid.UUID("6f0c2a1e-7b44-5d18-9c31-0a0b0c0d0e0f")


def eid(name: str) -> str:
    return str(uuid.uuid5(NAMESPACE, "kinfield:" + name))


def _person(key: str, name: str, role: str, enabled_until: str | None = None, user_type: str = "Member", licensed: bool = True) -> dict:
    return {
        "key": key,
        "id": eid(key),
        "name": name,
        "email": f"{key}@kinfield.example",
        "role": role,
        "user_type": user_type,
        "enabled_until": enabled_until,
        "licensed": licensed,
    }


def build_population() -> dict:
    people = [
        _person("ada", "Ada Fenwick", "Finance admin"),
        _person("ben", "Ben Harlow", "Operations analyst", licensed=False),
        _person("cora", "Cora Ibarra", "People analyst"),
        _person("dev", "Dev Okonkwo", "Commercial analyst"),
        _person("ellie", "Ellie Marsh", "Platform admin"),
        _person("farah", "Farah Quinn", "Finance viewer"),
        _person("giles", "Giles Navarro", "Operations viewer"),
        _person("hana", "Hana Petrov", "Report author"),
        _person("idris", "Idris Holm", "Guest analyst", user_type="Guest", licensed=False),
        _person("jules", "Jules Adeyemi", "Former finance owner", enabled_until="2026-06-30"),
        _person("ken", "Ken Sato", "Disabled account", enabled_until="2026-03-01", licensed=False),
        _person("lina", "Lina Ortega", "Cross-unit analyst"),
        _person("mina", "Mina Blake", "No consumption"),
        _person("nico", "Nico Berg", "Approved external admin", user_type="Guest"),
        _person("owen", "Owen Clarke", "Capacity consumer", licensed=False),
        _person("priya", "Priya Raman", "Finance member"),
        _person("quinn", "Quinn Adler", "License extract gap", licensed=False),
        _person("ravi", "Ravi Shah", "Unlicensed author", licensed=False),
    ]
    services = [
        {"key": "svc-refresh", "id": eid("svc-refresh"), "name": "Kinfield Refresh", "email": "svc-refresh@kinfield.example"},
        {"key": "svc-deploy", "id": eid("svc-deploy"), "name": "Kinfield Deploy", "email": "svc-deploy@kinfield.example"},
    ]
    groups = [{"key": "grp-finance-readers", "id": eid("grp-finance-readers"), "name": "Kinfield Finance Readers"}]
    capacities = [
        {"key": "cap-finance", "id": eid("cap-finance"), "name": "kf-finance", "sku": "F64", "region": "eastus", "suspended_from": None},
        {"key": "cap-operations", "id": eid("cap-operations"), "name": "kf-operations", "sku": "F32", "region": "eastus", "suspended_from": None},
        {"key": "cap-commercial", "id": eid("cap-commercial"), "name": "kf-commercial", "sku": "F8", "region": "eastus", "suspended_from": "2026-12-01"},
        {"key": "cap-platform", "id": eid("cap-platform"), "name": "kf-platform", "sku": "F16", "region": "eastus", "suspended_from": None},
    ]
    gateways = [
        {"key": "gw-east", "id": eid("gw-east"), "name": "kf-prod-east"},
        {"key": "gw-west", "id": eid("gw-west"), "name": "kf-prod-west"},
    ]
    workspaces = [
        _workspace("ws-finance-prod", "Kinfield | Finance | Close", "Finance", "cap-finance", "Workspace"),
        _workspace("ws-finance-dev", "Kinfield | Finance | Working", "Finance", "cap-finance", "Workspace"),
        _workspace("ws-operations-prod", "Kinfield | Operations | Daily", "Operations", "cap-operations", "Workspace"),
        _workspace("ws-operations-sandbox", "Kinfield | Operations | Sandbox", "Operations", "cap-operations", "Workspace"),
        _workspace("ws-people-prod", "Kinfield | People | Insights", "People", "cap-operations", "Workspace"),
        _workspace("ws-commercial-prod", "Kinfield | Commercial | Pipeline", "Commercial", "cap-commercial", "Workspace"),
        _workspace("ws-commercial-dev", "Kinfield | Commercial | Drafts", "Commercial", "cap-commercial", "Workspace"),
        _workspace("ws-platform-prod", "Kinfield | Platform | Production", "Platform", "cap-platform", "Workspace"),
        _workspace("ws-platform-admin", "Kinfield | Platform | Administration", "Platform", "cap-platform", "Workspace"),
        _workspace("ws-excess-access", "Kinfield | Commercial | Direct access", "Commercial", "cap-commercial", "Workspace"),
        _workspace("ws-group-access", "Kinfield | Finance | Group access", "Finance", "cap-finance", "Workspace"),
        _workspace("ws-exception-access", "Kinfield | People | Access exception", "People", "cap-operations", "Workspace"),
        _workspace("ws-missing-admin", "Kinfield | Operations | No administrator", "Operations", "cap-operations", "Workspace", tagged=True),
        _workspace("ws-missing-tag", "Kinfield | Commercial | No tag", "Commercial", "cap-commercial", "Workspace", tagged=False),
        _workspace("ws-multi-violation", "Kinfield | People | Multiple gaps", "People", "cap-operations", "Workspace", tagged=False),
        _workspace("ws-exception-structure", "Kinfield | Platform | Structure exception", "Platform", "cap-platform", "Workspace", tagged=False),
        _workspace("ws-personal-owner", "Kinfield | Personal | Ada", "Finance", "cap-finance", "Personal", owner="ada"),
        _workspace("ws-personal-ws", "Kinfield | Personal | Shared workspace", "Finance", "cap-finance", "Personal", owner="hana"),
        _workspace("ws-personal-item", "Kinfield | Personal | Shared item", "Operations", "cap-operations", "Personal", owner="owen"),
        _workspace("ws-personal-both", "Kinfield | Personal | Shared both", "Commercial", "cap-commercial", "Personal", owner="dev"),
        _workspace("ws-personal-exception", "Kinfield | Personal | Sharing exception", "People", "cap-operations", "Personal", owner="cora"),
        _workspace("ws-personal-incomplete", "Kinfield | Personal | Incomplete extract", "Platform", "cap-platform", "Personal", owner="ellie"),
        _workspace("ws-deleted", "Kinfield | Commercial | Retired", "Commercial", "cap-commercial", "Workspace", deleted_on="2026-08-20"),
        _workspace("ws-either", "Kinfield | Platform | Either placement", "Platform", "cap-finance", "Workspace", capacity_until="2026-09-30", capacity_after="cap-platform"),
    ]
    models = [
        _model("model-fresh", "Close freshness", "ws-finance-prod", "import", "daily", 24, 30, "cloud_preferred", None),
        _model("model-stale", "Collections freshness", "ws-finance-prod", "import", "daily", 24, 30, "cloud_preferred", None),
        _model("model-reused", "Shared finance model", "ws-finance-prod", "import", "daily", 24, 45, "cloud_preferred", None),
        _model("model-downstream", "Downstream finance model", "ws-finance-prod", "import", "weekly", 168, 60, "cloud_preferred", None),
        _model("model-long", "Long close model", "ws-finance-prod", "import", "daily", 24, 30, "cloud_preferred", None),
        _model("model-short", "Short close model", "ws-finance-prod", "import", "daily", 24, 30, "cloud_preferred", None),
        _model("model-truncated", "Operations history", "ws-operations-prod", "import", "daily", 24, 20, "gateway_required", "gw-east"),
        _model("model-unknown", "Operations current", "ws-operations-prod", "import", "daily", 24, 20, "gateway_required", "gw-east"),
        _model("model-failed-long", "Operations recovery", "ws-operations-prod", "import", "daily", 24, 20, "either", None),
        _model("model-gateway-required", "Plant gateway model", "ws-operations-prod", "import", "daily", 24, 40, "gateway_required", "gw-west"),
        _model("model-single", "People one report", "ws-people-prod", "import", "weekly", 168, 30, "cloud_preferred", None),
        _model("model-single-exception", "People exception model", "ws-people-prod", "import", "weekly", 168, 30, "cloud_preferred", None),
        _model("model-cloud-clean", "People cloud model", "ws-people-prod", "import", "weekly", 168, 30, "cloud_preferred", None),
        _model("model-cloud-gateway", "Commercial cloud with gateway", "ws-commercial-prod", "import", "daily", 24, 30, "cloud_preferred", "gw-east"),
        _model("model-missing-source", "Commercial source gap", "ws-commercial-prod", "import", "daily", 24, 30, "gateway_required", "gw-west"),
        _model("model-unbound", "Commercial unbound", "ws-commercial-prod", "import", "weekly", 168, 30, "either", None),
        _model("model-direct", "Commercial live", "ws-commercial-prod", "directquery", "not_applicable", None, None, "cloud_preferred", None),
    ]
    for index in range(1, 12):
        models.append(
            _model(
                f"model-bg-{index:02d}",
                f"Platform background {index}",
                "ws-platform-prod",
                "import",
                "weekly",
                168,
                45,
                "either",
                None,
            )
        )
    reports = _named_reports()
    for index in range(1, 21):
        model_key = f"model-bg-{(index - 1) % 11 + 1:02d}"
        reports.append(
            {
                "key": f"report-bg-{index:02d}",
                "id": eid(f"report-bg-{index:02d}"),
                "name": f"Kinfield background report {index}",
                "workspace": "ws-platform-prod",
                "created": "2026-01-15T00:00:00Z",
                "bindings": [{"from": "2026-01-15", "model": model_key}],
                "endorsements": [],
                "fill": True,
            }
        )
    if len(people) != 18 or len(services) != 2 or len(workspaces) != 24 or len(models) != 28 or len(reports) != 48:
        raise RuntimeError(
            f"Population counts drifted: people={len(people)} services={len(services)} "
            f"workspaces={len(workspaces)} models={len(models)} reports={len(reports)}"
        )
    return {
        "people": people,
        "services": services,
        "groups": groups,
        "capacities": capacities,
        "gateways": gateways,
        "workspaces": workspaces,
        "models": models,
        "reports": reports,
    }


def _workspace(key, name, unit, capacity, kind, tagged=True, owner=None, deleted_on=None, capacity_until=None, capacity_after=None) -> dict:
    return {
        "key": key,
        "id": eid(key),
        "name": name,
        "unit": unit,
        "capacity": capacity,
        "capacity_until": capacity_until,
        "capacity_after": capacity_after,
        "type": kind,
        "tagged": tagged,
        "owner": owner,
        "deleted_on": deleted_on,
    }


def _model(key, name, workspace, mode, freshness, max_age, duration, architecture, gateway) -> dict:
    return {
        "key": key,
        "id": eid(key),
        "name": name,
        "workspace": workspace,
        "mode": mode,
        "freshness": freshness,
        "max_age_hours": max_age,
        "duration_threshold_minutes": duration,
        "architecture": architecture,
        "gateway": gateway,
        "created": "2026-01-10T00:00:00Z",
    }


def _report(key, name, workspace, created, model, endorsements=None, binding_change=None, fill=True) -> dict:
    bindings = [{"from": created[:10], "model": model}]
    if binding_change:
        bindings.append(binding_change)
    return {
        "key": key,
        "id": eid(key),
        "name": name,
        "workspace": workspace,
        "created": created,
        "bindings": bindings,
        "endorsements": endorsements or [],
        "fill": fill,
    }


def _named_reports() -> list[dict]:
    return [
        _report("report-age-91", "Aged 91 day report", "ws-finance-prod", "2026-03-31T00:00:00Z", "model-downstream", fill=False),
        _report("report-age-90", "Aged 90 day report", "ws-finance-prod", "2026-04-01T00:00:00Z", "model-downstream", fill=False),
        _report("report-age-89", "Aged 89 day report", "ws-finance-prod", "2026-04-02T00:00:00Z", "model-downstream", fill=False),
        _report("report-old-used", "Established finance report", "ws-finance-prod", "2026-03-01T00:00:00Z", "model-fresh"),
        _report("report-late-use", "Later discovered report", "ws-finance-prod", "2026-04-01T00:00:00Z", "model-fresh", fill=False),
        _report("report-certified", "Certified close report", "ws-finance-prod", "2026-02-01T00:00:00Z", "model-reused", [{"from": "2026-02-01", "value": "Certified"}]),
        _report("report-reused-1", "Shared finance one", "ws-finance-prod", "2026-02-02T00:00:00Z", "model-reused"),
        _report("report-reused-2", "Shared finance two", "ws-finance-prod", "2026-02-03T00:00:00Z", "model-reused"),
        _report("report-reused-3", "Shared finance three", "ws-finance-dev", "2026-02-04T00:00:00Z", "model-reused"),
        _report("report-downstream", "Downstream consumption report", "ws-finance-prod", "2026-02-05T00:00:00Z", "model-downstream"),
        _report("report-new-unused", "December unused report", "ws-finance-prod", "2026-12-01T00:00:00Z", "model-short", fill=False),
        _report("report-new-used", "December used report", "ws-finance-prod", "2026-12-02T00:00:00Z", "model-short", fill=False),
        _report("report-promoted", "Promoted pipeline report", "ws-commercial-prod", "2026-03-01T00:00:00Z", "model-cloud-gateway", [{"from": "2026-07-01", "value": "Promoted"}]),
        _report("report-plain", "Unendorsed pipeline report", "ws-commercial-prod", "2026-03-02T00:00:00Z", "model-cloud-gateway"),
        _report("report-endorse-later", "Endorsed in September", "ws-commercial-prod", "2026-03-03T00:00:00Z", "model-missing-source", [{"from": "2026-09-15", "value": "Certified"}]),
        _report("report-concentrated", "Concentrated commercial report", "ws-commercial-prod", "2026-03-04T00:00:00Z", "model-cloud-gateway", fill=True),
        _report("report-single", "Single people report", "ws-people-prod", "2026-03-01T00:00:00Z", "model-single"),
        _report("report-exception", "Excepted single report", "ws-people-prod", "2026-03-02T00:00:00Z", "model-single-exception"),
        _report("report-rebound", "Rebound binding report", "ws-people-prod", "2026-03-03T00:00:00Z", "model-cloud-clean", binding_change={"from": "2026-10-01", "model": "model-reused"}),
        _report("report-tied-a", "Tied attention one", "ws-people-prod", "2026-03-04T00:00:00Z", "model-single", fill=False),
        _report("report-tied-b", "Tied attention two", "ws-operations-prod", "2026-03-05T00:00:00Z", "model-truncated", fill=False),
        _report("report-retired", "Retired commercial report", "ws-deleted", "2026-03-01T00:00:00Z", "model-direct", fill=False),
        _report("report-personal-owner", "Ada personal report", "ws-personal-owner", "2026-04-01T00:00:00Z", "model-short", fill=False),
        _report("report-personal-ws", "Workspace shared personal report", "ws-personal-ws", "2026-04-01T00:00:00Z", "model-short", fill=False),
        _report("report-personal-item", "Item shared personal report", "ws-personal-item", "2026-04-01T00:00:00Z", "model-short", fill=False),
        _report("report-personal-both", "Both shared personal report", "ws-personal-both", "2026-04-01T00:00:00Z", "model-short", fill=False),
        _report("report-personal-exception", "Excepted personal report", "ws-personal-exception", "2026-04-01T00:00:00Z", "model-short", fill=False),
        _report("report-personal-incomplete", "Incomplete personal report", "ws-personal-incomplete", "2026-04-01T00:00:00Z", "model-short", fill=False),
    ]
