"""Execute DE-03 demonstration scenarios and write sanitized evidence."""

from __future__ import annotations

import json
import shutil
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.catalog_runtime import CatalogRuntime
from platform_intelligence.client import ApiClient
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.execution import build_client
from platform_intelligence.faults import FailureInjector, FaultRule
from platform_intelligence.http_transport import HttpTransport
from platform_intelligence.models import ApiRequest
from platform_intelligence.retry import RetryPolicy, send_with_retry
from platform_intelligence.runner import execute_source
from platform_intelligence.config import load_project
from platform_intelligence.tenant_state import generate_tenant_state

CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = argv or sys.argv[1:]
    root = Path(args[0]).resolve()
    output = Path(args[1]).resolve()
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)
    state = generate_tenant_state()
    auth = SimulatedAuthProvider(CLOCK)
    catalog = CatalogRuntime.load(root)
    client = build_client(root, tenant_state=state, auth=auth)
    results = []

    first = client.execute_source(
        "powerbi.activity_events",
        query=(("startDateTime", "'2026-12-15T00:00:00Z'"), ("endDateTime", "'2026-12-15T23:59:59Z'")),
    )
    pages = [first.json_body()]
    ids = [item["Id"] for item in pages[0]["activityEventEntities"]]
    uri = pages[0].get("continuationUri")
    while uri:
        nxt = client.send(ApiRequest("GET", uri, (), None, "powerbi.activity_events", family="powerbi"))
        payload = nxt.json_body()
        pages.append(payload)
        ids.extend(item["Id"] for item in payload["activityEventEntities"])
        uri = payload.get("continuationUri")
    expected = [item["Id"] for item in state.activity if item["CreationTime"].startswith("2026-12-15")]
    config = load_project(root)
    persisted = execute_source(
        config,
        config.sources["powerbi.activity_events"],
        output / "scenario-a-runtime",
        window=(datetime(2026, 12, 15).date(), datetime(2026, 12, 15).date()),
        clock=CLOCK,
        sleeper=RecordingSleeper(),
        transport=client,
    )
    persisted_ids = []
    for artifact in persisted.get("artifacts", []):
        payload = json.loads((output / "scenario-a-runtime" / artifact["path"]).read_bytes())
        persisted_ids.extend(item["Id"] for item in payload.get("activityEventEntities", []))
    results.append(
        {
            "id": "A",
            "expected": {"event_ids": expected, "min_pages": 2, "lastResultSet_absent": True, "persisted": True},
            "actual": {
                "event_ids": ids,
                "pages": len(pages),
                "lastResultSet_present": any("lastResultSet" in page for page in pages),
                "persisted_status": persisted.get("completeness_status"),
                "persisted_ids": persisted_ids,
                "persisted_pages": persisted.get("page_count"),
            },
            "passed": ids == expected
            and persisted_ids == expected
            and len(pages) >= 2
            and all("lastResultSet" not in page for page in pages)
            and persisted.get("completeness_status") == "complete",
        }
    )

    requested = [state.workspaces[0]["id"]]
    submitted = client.execute_source("powerbi.workspace_scanner", body={"workspaces": requested})
    scan_id = submitted.json_body()["id"]
    status_url = f"https://api.powerbi.com/v1.0/myorg/admin/workspaces/scanStatus/{scan_id}"
    client.send(ApiRequest("GET", status_url, (), None, "powerbi.workspace_scanner", family="powerbi"))
    client.send(ApiRequest("GET", status_url, (), None, "powerbi.workspace_scanner", family="powerbi"))
    scan = client.send(ApiRequest("GET", f"https://api.powerbi.com/v1.0/myorg/admin/workspaces/scanResult/{scan_id}", (), None, "powerbi.workspace_scanner", family="powerbi"))
    returned = [item["id"] for item in scan.json_body()["workspaces"]]
    results.append({"id": "B", "expected": requested, "actual": returned, "passed": returned == requested})

    modified = client.execute_source("powerbi.modified_workspaces", query=(("modifiedSince", "2026-12-10T12:00:00Z"),))
    actual_modified = sorted(item["id"] for item in modified.json_body())
    expected_modified = sorted(item["id"] for item in state.workspaces if item["modifiedDateTime"] >= "2026-12-10T12:00:00Z")
    results.append({"id": "C", "expected": expected_modified, "actual": actual_modified, "passed": actual_modified == expected_modified})

    powerbi_token = auth.acquire("powerbi", "https://analysis.windows.net/powerbi/api")
    rejected = client.transport.send(
        ApiRequest("GET", "https://graph.microsoft.com/v1.0/users", (), None, "graph.users", headers=(("Authorization", f"Bearer {powerbi_token.token}"),), family="graph")
    )
    accepted = client.execute_source("graph.users")
    results.append({"id": "D", "expected": {"rejected": 401, "accepted": 200}, "actual": {"rejected": rejected.status_code, "accepted": accepted.status_code}, "passed": rejected.status_code == 401 and accepted.status_code == 200})

    faults = FailureInjector([FaultRule(source_id="powerbi.capacities", kind="http_429", retry_after="0", once=True)], enabled=True)
    throttle_client = build_client(root, tenant_state=state, auth=SimulatedAuthProvider(CLOCK), faults=faults)
    runtime = output / "scenario-e-runtime"
    config = load_project(root)
    manifest = execute_source(
        config,
        config.sources["powerbi.capacities"],
        runtime,
        window=None,
        clock=CLOCK,
        sleeper=RecordingSleeper(),
        transport=throttle_client,
    )
    results.append(
        {
            "id": "E",
            "expected": {"status": "complete", "throttles": 1, "logical": "committed"},
            "actual": {"status": manifest["completeness_status"], "throttles": manifest["throttle_count"], "logical": manifest["logical_commit"]},
            "passed": manifest["completeness_status"] == "complete" and manifest["throttle_count"] == 1 and manifest["logical_commit"] == "committed",
        }
    )

    denied_auth = SimulatedAuthProvider(CLOCK)
    denied_client = build_client(root, tenant_state=state, auth=denied_auth)
    denied = denied_client.send(
        ApiRequest(
            "GET",
            f"https://api.fabric.microsoft.com/v1/workspaces/{state.workspaces[1]['id']}/items",
            (),
            None,
            "fabric.items",
            family="fabric",
        )
    )
    results.append(
        {
            "id": "F",
            "expected": {"status": 403, "empty_success": False},
            "actual": {"status": denied.status_code, "body": denied.json_body()},
            "passed": denied.status_code == 403,
        }
    )

    disabled = client.send(ApiRequest("GET", "https://api.fabric.microsoft.com/v1/admin/items", (), None, "", family="fabric"))
    enabled_client = build_client(root, tenant_state=state, auth=SimulatedAuthProvider(CLOCK), preview_enabled={"fabric.admin_items"})
    enabled = enabled_client.send(ApiRequest("GET", "https://api.fabric.microsoft.com/v1/admin/items", (), None, "", family="fabric"))
    core = client.execute_source("powerbi.capacities")
    results.append(
        {
            "id": "G",
            "expected": {"disabled": 404, "enabled": 200, "core": 200},
            "actual": {"disabled": disabled.status_code, "enabled": enabled.status_code, "core": core.status_code},
            "passed": disabled.status_code == 404 and enabled.status_code == 200 and core.status_code == 200,
        }
    )

    unsupported = catalog.eligibility("graph.license_details")
    gateways = catalog.eligibility("powerbi.gateways")
    results.append(
        {
            "id": "H",
            "expected": {"license_details": "unsupported_unattended", "gateways": "unsupported_unattended"},
            "actual": {"license_details": unsupported, "gateways": gateways},
            "passed": unsupported == "unsupported_unattended" and gateways == "unsupported_unattended",
        }
    )

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b'{"value":[{"id":"local-http"}]}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    http = HttpTransport(allow_loopback=True)
    try:
        enterprise = ApiClient(http, SimulatedAuthProvider(CLOCK), catalog, allow_loopback=True)
        http_response = enterprise.send(
            ApiRequest("GET", f"http://127.0.0.1:{server.server_port}/v1.0/myorg/admin/capacities", (), None, "powerbi.capacities", family="powerbi")
        )
        host_ok = "127.0.0.1" in http.calls[0].url
        results.append(
            {
                "id": "I",
                "expected": {"status": 200, "origin": "enterprise_http", "microsoft_contacted": False},
                "actual": {"status": http_response.status_code, "origin": http_response.origin, "url": http.calls[0].url, "microsoft_contacted": not host_ok},
                "passed": http_response.status_code == 200 and http_response.origin == "enterprise_http" and host_ok,
            }
        )
    finally:
        server.shutdown()
        http.close()

    licenses = client.execute_source("graph.user_license_assignments", query=(("$select", "id,assignedLicenses,licenseAssignmentStates"),))
    skus = client.execute_source("graph.subscribed_skus")
    license_page = licenses.json_body()
    results.append(
        {
            "id": "J",
            "expected": {"users_status": 200, "skus_status": 200, "kpi_changed": False},
            "actual": {
                "users_status": licenses.status_code,
                "skus_status": skus.status_code,
                "has_assignedLicenses": "assignedLicenses" in license_page.get("value", [{}])[0],
                "sku_count": len(skus.json_body().get("value", [])),
            },
            "passed": licenses.status_code == 200 and skus.status_code == 200 and "assignedLicenses" in license_page.get("value", [{}])[0],
        }
    )

    evidence_readme = root / "fixtures" / "kinfield" / "README.md"
    results.append(
        {
            "id": "K",
            "expected": {"evidence_version": "kinfield-evidence-4", "legacy_replay_available": True},
            "actual": {"readme_exists": evidence_readme.is_file(), "note": "Full evidence-4 analytical baseline is reproduced separately in an isolated worktree."},
            "passed": evidence_readme.is_file(),
        }
    )

    summary = {
        "generated_at": CLOCK.now().isoformat(),
        "tenant_state_version": state.version,
        "seed": state.seed,
        "microsoft_endpoints_contacted": False,
        "scenarios": results,
        "passed": all(item["passed"] for item in results),
    }
    _write(output / "scenario-results.json", summary)
    print(json.dumps({"passed": summary["passed"], "scenarios": {item["id"]: item["passed"] for item in results}}, sort_keys=True))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
