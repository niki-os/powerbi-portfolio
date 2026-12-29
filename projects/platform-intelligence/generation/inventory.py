"""Point-in-time API-shaped inventory snapshots."""

from __future__ import annotations

from datetime import date, datetime

from generation.population import eid


def parse_day(value: str) -> date:
    return date.fromisoformat(value[:10])


def active_enabled(person: dict, day: date) -> bool:
    until = person.get("enabled_until")
    if until is None:
        return True
    return day <= parse_day(until)


def capacity_key(workspace: dict, day: date) -> str:
    until = workspace.get("capacity_until")
    if until and day > parse_day(until):
        return workspace["capacity_after"]
    return workspace["capacity"]


def workspace_state(workspace: dict, day: date) -> str:
    deleted = workspace.get("deleted_on")
    if deleted and day >= parse_day(deleted):
        return "Deleted"
    return "Active"


def value_on(rows: list[dict], day: date, default=None):
    current = default
    for row in rows:
        if parse_day(row["from"]) <= day:
            current = row.get("value", row.get("model"))
    return current


def binding_on(report: dict, day: date) -> str:
    current = report["bindings"][0]["model"]
    for row in report["bindings"]:
        if parse_day(row["from"]) <= day:
            current = row["model"]
    return current


def endorsement_on(report: dict, day: date):
    current = None
    for row in report["endorsements"]:
        if parse_day(row["from"]) <= day:
            current = row["value"]
    return current


def visible(created: str, day: date, deleted_on: str | None = None) -> bool:
    if parse_day(created) > day:
        return False
    if deleted_on and day >= parse_day(deleted_on):
        return False
    return True


def _pages(rows: list, size: int, collection: str, link: str) -> dict:
    chunks = [rows[index : index + size] for index in range(0, len(rows), size)] or [[]]
    pages = []
    for index, chunk in enumerate(chunks):
        last = index == len(chunks) - 1
        token = None if last else f"page-{index + 2}"
        pages.append(
            {
                collection: chunk,
                "continuationToken": token,
                "continuationUri": None if token is None else f"{link}?continuationToken={token}",
            }
        )
    return {"pages": pages}


def _odata(rows: list, size: int) -> dict:
    chunks = [rows[index : index + size] for index in range(0, len(rows), size)] or [[]]
    pages = []
    for index, chunk in enumerate(chunks):
        page = {"value": chunk}
        if index < len(chunks) - 1:
            page["@odata.nextLink"] = f"https://graph.microsoft.com/v1.0/users?$skiptoken=page{index + 2}"
        pages.append(page)
    return {"pages": pages}


def access_for(workspace: dict, world: dict, day: date) -> list[dict]:
    people = {row["key"]: row for row in world["people"]}
    group = world["groups"][0]

    def user_row(key: str, right: str) -> dict:
        person = people[key]
        return {
            "emailAddress": person["email"],
            "groupUserAccessRight": right,
            "identifier": person["id"],
            "principalType": "User",
        }

    key = workspace["key"]
    if key == "ws-missing-admin":
        return [user_row("owen", "Member"), user_row("giles", "Viewer")]
    if key == "ws-multi-violation":
        return [user_row("cora", "Member")]
    if key == "ws-excess-access":
        if date(2026, 7, 15) <= day < date(2026, 9, 15):
            chosen = world["people"][:12]
        elif day >= date(2026, 9, 15):
            chosen = world["people"][:5]
        else:
            chosen = world["people"][:9]
        return [user_row(person["key"], "Viewer" if index else "Admin") for index, person in enumerate(chosen)]
    if key == "ws-group-access":
        return [
            user_row("ada", "Admin"),
            {
                "emailAddress": group["name"].replace(" ", ".").lower() + "@kinfield.example",
                "groupUserAccessRight": "Viewer",
                "identifier": group["id"],
                "principalType": "Group",
            },
        ]
    if key == "ws-exception-access":
        return [user_row(person["key"], "Viewer" if index else "Admin") for index, person in enumerate(world["people"][:12])]
    rows = []
    if workspace["type"] == "Personal":
        rows.append(user_row(workspace["owner"], "Admin"))
        if key in {"ws-personal-ws", "ws-personal-both"} and day < date(2026, 12, 1):
            rows.append(user_row("farah", "Viewer"))
        if key == "ws-personal-exception":
            rows.append(user_row("giles", "Viewer"))
        return rows
    admin = {
        "ws-finance-prod": "ada",
        "ws-finance-dev": "priya",
        "ws-operations-prod": "ben",
        "ws-operations-sandbox": "owen",
        "ws-people-prod": "cora",
        "ws-commercial-prod": "dev",
        "ws-commercial-dev": "hana",
        "ws-platform-prod": "ellie",
        "ws-platform-admin": "ellie",
        "ws-missing-tag": "dev",
        "ws-exception-structure": "ellie",
        "ws-deleted": "dev",
        "ws-either": "ravi",
    }[key]
    rows.append(user_row(admin, "Admin"))
    if key == "ws-finance-prod":
        rows.append(user_row("priya", "Member"))
        rows.append(user_row("ravi", "Viewer"))
    if key == "ws-platform-prod" and date(2026, 7, 15) <= day < date(2026, 9, 10):
        rows.append(user_row("idris", "Admin"))
    if key == "ws-commercial-prod":
        rows.append(user_row("nico", "Admin"))
    return rows


def build_snapshot(world: dict, day: date) -> dict:
    capacities = {row["key"]: row for row in world["capacities"]}
    models = {row["key"]: row for row in world["models"]}
    workspaces = []
    for workspace in world["workspaces"]:
        state = workspace_state(workspace, day)
        capacity = capacities[capacity_key(workspace, day)]
        suspended = capacity["suspended_from"] and day >= parse_day(capacity["suspended_from"])
        record = {
            "capacityId": capacity["id"],
            "id": workspace["id"],
            "name": workspace["name"],
            "state": "Deleted" if state == "Deleted" else "Active",
            "type": workspace["type"],
        }
        if workspace["tagged"] and state == "Active":
            record["tags"] = [{"displayName": "Kinfield-Governed", "id": eid("tag-governed")}]
        if suspended:
            record["capacityId"] = capacity["id"]
        workspaces.append(record)
    datasets_by_workspace: dict[str, list] = {row["key"]: [] for row in world["workspaces"]}
    reports_by_workspace: dict[str, list] = {row["key"]: [] for row in world["workspaces"]}
    for model in world["models"]:
        if not visible(model["created"], day):
            continue
        dataset = {
            "configuredBy": "svc-refresh@kinfield.example",
            "id": model["id"],
            "name": model["name"],
        }
        hide_gateway = model["key"] == "model-missing-source" and day.month == 8 and day.year == 2026
        if model["gateway"] and not hide_gateway:
            dataset["gatewayId"] = eid(model["gateway"])
        datasets_by_workspace[model["workspace"]].append(dataset)
    for report in world["reports"]:
        if not visible(report["created"], day, report.get("deleted_on")):
            continue
        model_key = binding_on(report, day)
        model = models[model_key]
        endorsement = endorsement_on(report, day)
        record = {
            "createdDateTime": report["created"],
            "datasetId": model["id"],
            "id": report["id"],
            "modifiedBy": "hana@kinfield.example",
            "name": report["name"],
        }
        if endorsement:
            record["endorsementDetails"] = {"endorsement": endorsement}
        owner_key = next(row["owner"] for row in world["workspaces"] if row["key"] == report["workspace"]) or "hana"
        owner = next(row for row in world["people"] if row["key"] == (owner_key or "hana"))
        users = [{"emailAddress": owner["email"], "identifier": owner["id"], "reportUserAccessRight": "Owner"}]
        if report["key"] in {"report-personal-item", "report-personal-both"} and day < date(2026, 12, 1):
            giles = next(row for row in world["people"] if row["key"] == "giles")
            users.append({"emailAddress": giles["email"], "identifier": giles["id"], "reportUserAccessRight": "Read"})
        record["users"] = users
        reports_by_workspace[report["workspace"]].append(record)
    scan_workspaces = []
    for workspace in world["workspaces"]:
        scan_workspaces.append(
            {
                "capacityId": capacities[capacity_key(workspace, day)]["id"],
                "datasets": sorted(datasets_by_workspace[workspace["key"]], key=lambda row: row["id"]),
                "id": workspace["id"],
                "name": workspace["name"],
                "reports": sorted(reports_by_workspace[workspace["key"]], key=lambda row: row["id"]),
                "state": workspace_state(workspace, day),
                "type": workspace["type"],
            }
        )
    capacity_rows = []
    for capacity in world["capacities"]:
        state = "Active"
        if capacity["suspended_from"] and day >= parse_day(capacity["suspended_from"]):
            state = "Suspended"
        capacity_rows.append(
            {
                "admins": ["ellie@kinfield.example"],
                "displayName": capacity["name"],
                "id": capacity["id"],
                "region": capacity["region"],
                "sku": capacity["sku"],
                "state": state,
            }
        )
    users = []
    for person in world["people"]:
        users.append(
            {
                "accountEnabled": active_enabled(person, day),
                "displayName": person["name"],
                "id": person["id"],
                "userPrincipalName": person["email"],
                "userType": person["user_type"],
            }
        )
    licensed = [person for person in world["people"] if person["licensed"] and active_enabled(person, day)]
    tagged = {row["id"]: row["tagged"] for row in world["workspaces"]}
    fabric_rows = []
    for row in scan_workspaces:
        fabric = {"capacityId": row["capacityId"], "id": row["id"], "name": row["name"], "state": row["state"], "type": row["type"]}
        if tagged[row["id"]] and row["state"] == "Active":
            fabric["tags"] = [{"displayName": "Kinfield-Governed", "id": eid("tag-governed")}]
        fabric_rows.append(fabric)
    return {
        "modified": [{"id": row["id"]} for row in scan_workspaces],
        "submit": {"createdDateTime": datetime.combine(day, datetime.min.time()).strftime("%Y-%m-%dT00:00:00Z"), "id": eid(f"scan-{day.isoformat()}"), "status": "NotStarted"},
        "result": {"workspaces": scan_workspaces},
        "fabric_workspaces": _pages(fabric_rows, 12, "workspaces", "https://api.fabric.microsoft.com/v1/admin/workspaces"),
        "items": {
            workspace["id"]: _pages(_items(workspace, reports_by_workspace, datasets_by_workspace), 8, "value", f"https://api.fabric.microsoft.com/v1/workspaces/{workspace['id']}/items")
            for workspace in world["workspaces"]
        },
        "access": {workspace["id"]: {"value": access_for(workspace, world, day)} for workspace in world["workspaces"]},
        "users": _odata(users, 10),
        "capacities": {"value": capacity_rows},
        "gateways": {
            "value": [
                {"gatewayStatus": "Live", "id": gateway["id"], "name": gateway["name"], "type": "Resource"}
                for gateway in world["gateways"]
            ]
        },
        "skus": {
            "value": [
                {
                    "consumedUnits": len(licensed),
                    "prepaidUnits": {"enabled": 20, "suspended": 0, "warning": 0},
                    "skuId": eid("sku-pro"),
                    "skuPartNumber": "POWER_BI_PRO",
                }
            ]
        },
    }


def _items(workspace: dict, reports_by_workspace: dict, datasets_by_workspace: dict) -> list[dict]:
    rows = []
    for report in reports_by_workspace[workspace["key"]]:
        rows.append(
            {
                "description": report["name"],
                "displayName": report["name"],
                "folderId": eid("folder-" + workspace["key"]),
                "id": report["id"],
                "type": "Report",
            }
        )
    for dataset in datasets_by_workspace[workspace["key"]]:
        rows.append(
            {
                "description": dataset["name"],
                "displayName": dataset["name"],
                "folderId": eid("folder-" + workspace["key"]),
                "id": dataset["id"],
                "type": "SemanticModel",
            }
        )
    return sorted(rows, key=lambda row: row["id"])
