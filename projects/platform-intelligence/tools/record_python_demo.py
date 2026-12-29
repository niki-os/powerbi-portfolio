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


def trim(response, key, fields):
    body = response.json_body()
    rows = body.get(key) or []
    return {
        "status": response.status_code,
        "origin": response.origin,
        "count": len(rows),
        "sample": [{field: row.get(field) for field in fields} for row in rows[:2]],
        "continuation": bool(body.get("continuationUri") or body.get("@odata.nextLink")),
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
                "source_id": "fabric.admin_workspaces",
                "cli": "python -m platform_intelligence simulate-endpoint --source fabric.admin_workspaces",
                "python": (
                    SETUP
                    + "response = client.execute_source(\"fabric.admin_workspaces\")\n"
                    "print(response.status_code)\n"
                    "print(response.json_body())"
                ),
                "result": trim(workspaces, "workspaces", ["id", "displayName", "state", "type"]),
            },
            "activity": {
                "title": "Report activity",
                "family": "Power BI",
                "source_id": "powerbi.activity_events",
                "cli": (
                    "python -m platform_intelligence simulate-endpoint --source powerbi.activity_events "
                    "--query \"startDateTime='2026-12-15T00:00:00Z'\" --query \"endDateTime='2026-12-15T23:59:59Z'\""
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
                "result": trim(activity, "activityEventEntities", ["Id", "Activity", "CreationTime", "UserId", "ReportId", "WorkspaceId"]),
            },
            "users": {
                "title": "Users",
                "family": "Microsoft Graph",
                "source_id": "graph.users",
                "cli": "python -m platform_intelligence simulate-endpoint --source graph.users",
                "python": (
                    SETUP
                    + "response = client.execute_source(\"graph.users\")\n"
                    "print(response.status_code)\n"
                    "print(response.json_body())"
                ),
                "result": trim(users, "value", ["id", "displayName", "userPrincipalName"]),
            },
        },
    }
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(OUT)
    print(json.dumps({key: item["result"] for key, item in payload["examples"].items()}, indent=2))


if __name__ == "__main__":
    main()
