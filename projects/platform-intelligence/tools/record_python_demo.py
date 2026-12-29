"""Record fictional-tenant Python results for the portfolio demonstration."""

from __future__ import annotations

import json
from pathlib import Path

from platform_intelligence.execution import build_client
from platform_intelligence.tenant_state import generate_tenant_state

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parents[1] / "docs" / "assets" / "platform-intelligence" / "python-demo.json"
SETUP = (
    "from pathlib import Path\n"
    "from platform_intelligence.execution import build_client\n"
    "from platform_intelligence.tenant_state import generate_tenant_state\n\n"
    "state = generate_tenant_state(size=\"demo\")\n"
    "client = build_client(Path(\".\"), tenant_state=state, executable=True)\n"
)


def page_result(response, key):
    body = response.json_body()
    rows = body.get(key) or []
    return {
        "status": response.status_code,
        "origin": response.origin,
        "count": len(rows),
        "continuation": bool(body.get("continuationUri") or body.get("@odata.nextLink")),
        "sample": rows[:2],
        "raw": body,
    }


def main() -> None:
    state = generate_tenant_state(size="demo")
    client = build_client(ROOT, tenant_state=state, executable=True)
    workspaces = client.execute_source("fabric.admin_workspaces")
    activity = client.execute_source(
        "powerbi.activity_events",
        query=(
            ("startDateTime", "'2026-12-15T00:00:00Z'"),
            ("endDateTime", "'2026-12-15T23:59:59Z'"),
        ),
    )
    users = client.execute_source("graph.users")
    payload = {
        "label": "Recorded Python results from a fictional tenant. The website does not execute Python or contact Microsoft APIs.",
        "tenant_size": "demo",
        "catalog": "executable",
        "examples": {
            "workspaces": {
                "title": "Workspace inventory",
                "family": "Microsoft Fabric",
                "display_name": "Microsoft Fabric — List Workspaces",
                "source_id": "fabric.admin_workspaces",
                "method": "GET",
                "path": "/v1/admin/workspaces",
                "endpoint": "https://api.fabric.microsoft.com/v1/admin/workspaces",
                "preview_fields": [
                    {"key": "displayName", "label": "Workspace name"},
                    {"key": "state", "label": "State"},
                    {"key": "type", "label": "Type"},
                ],
                "excerpt": (
                    "response = client.execute_source(\"fabric.admin_workspaces\")\n"
                    "print(response.json_body())"
                ),
                "python": (
                    SETUP
                    + "response = client.execute_source(\"fabric.admin_workspaces\")\n"
                    "print(response.status_code)\n"
                    "print(response.json_body())"
                ),
                "result": page_result(workspaces, "workspaces"),
            },
            "activity": {
                "title": "Report activity",
                "family": "Power BI",
                "display_name": "Power BI — Get Activity Events",
                "source_id": "powerbi.activity_events",
                "method": "GET",
                "path": "/v1.0/myorg/admin/activityevents",
                "endpoint": "https://api.powerbi.com/v1.0/myorg/admin/activityevents",
                "preview_fields": [
                    {"key": "Activity", "label": "Activity"},
                    {"key": "UserId", "label": "User"},
                    {"key": "CreationTime", "label": "Time"},
                ],
                "excerpt": (
                    "response = client.execute_source(\n"
                    "    \"powerbi.activity_events\",\n"
                    "    query=(\n"
                    "        (\"startDateTime\", \"'2026-12-15T00:00:00Z'\"),\n"
                    "        (\"endDateTime\", \"'2026-12-15T23:59:59Z'\"),\n"
                    "    ),\n"
                    ")\n"
                    "print(response.json_body())"
                ),
                "python": (
                    SETUP
                    + "response = client.execute_source(\n"
                    "    \"powerbi.activity_events\",\n"
                    "    query=(\n"
                    "        (\"startDateTime\", \"'2026-12-15T00:00:00Z'\"),\n"
                    "        (\"endDateTime\", \"'2026-12-15T23:59:59Z'\"),\n"
                    "    ),\n"
                    ")\n"
                    "print(response.status_code)\n"
                    "print(response.json_body())"
                ),
                "result": page_result(activity, "activityEventEntities"),
            },
            "users": {
                "title": "Users",
                "family": "Microsoft Graph",
                "display_name": "Microsoft Graph — List Users",
                "source_id": "graph.users",
                "method": "GET",
                "path": "/v1.0/users",
                "endpoint": "https://graph.microsoft.com/v1.0/users",
                "preview_fields": [
                    {"key": "displayName", "label": "Name"},
                    {"key": "userPrincipalName", "label": "User principal name"},
                ],
                "excerpt": (
                    "response = client.execute_source(\"graph.users\")\n"
                    "print(response.json_body())"
                ),
                "python": (
                    SETUP
                    + "response = client.execute_source(\"graph.users\")\n"
                    "print(response.status_code)\n"
                    "print(response.json_body())"
                ),
                "result": page_result(users, "value"),
            },
        },
    }
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(OUT)
    print(json.dumps({
        key: {
            "status": item["result"]["status"],
            "count": item["result"]["count"],
            "continuation": item["result"]["continuation"],
            "preview": [
                {field["label"]: row.get(field["key"]) for field in item["preview_fields"]}
                for row in item["result"]["sample"]
            ],
        }
        for key, item in payload["examples"].items()
    }, indent=2))


if __name__ == "__main__":
    main()
