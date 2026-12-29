"""Generate sanitized public portfolio assets from catalog and actual executions."""

from __future__ import annotations

import json
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.execution import build_client
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.models import ApiRequest
from platform_intelligence.tenant_state import generate_tenant_state

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
OUT = REPO / "docs" / "assets" / "platform-intelligence"
CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))
MATRIX = ROOT / "docs" / "engineering" / "acquisition-coverage-matrix.md"


def write(name: str, payload) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def coverage_map() -> dict[str, dict]:
    rows = {}
    for line in MATRIX.read_text(encoding="utf-8").splitlines():
        match = re.match(r"\| `([^`]+)` \| ([^|]+) \| ([^|]+) \|", line)
        if match:
            rows[match.group(1)] = {"implementation_status": match.group(2).strip(), "notes": match.group(3).strip()}
    return rows


def public_catalog() -> dict:
    catalog = json.loads((ROOT / "config" / "contracts" / "source-catalog-2.json").read_text(encoding="utf-8"))
    coverage = coverage_map()
    sources = []
    for source in catalog["sources"]:
        endpoint = source.get("endpoint") or {}
        auth = source.get("authentication") or {}
        extraction = source.get("extraction") or {}
        execution = source.get("execution") or {}
        documentation = source.get("documentation") or {}
        status = coverage.get(source["id"], {})
        sources.append(
            {
                "id": source["id"],
                "name": source.get("name"),
                "family": source.get("family"),
                "classification": source.get("classification"),
                "domain": source.get("domain"),
                "purpose": source.get("purpose"),
                "business_importance": source.get("business_importance"),
                "acquisition_viability": source.get("acquisition_viability"),
                "lifecycle_status": source.get("lifecycle_status"),
                "documentation_status": documentation.get("status"),
                "documentation_url": documentation.get("url") if str(documentation.get("url", "")).startswith("http") else None,
                "method": endpoint.get("method"),
                "path": endpoint.get("path"),
                "pagination": extraction.get("pagination"),
                "extraction_strategy": execution.get("strategy") or extraction.get("strategy"),
                "depends_on": list((source.get("dependencies") or {}).get("depends_on") or []),
                "profiles": list(execution.get("profiles") or []),
                "unattended_supported": auth.get("unattended_supported"),
                "delegated_required": auth.get("delegated_required"),
                "application_permissions": list(auth.get("application_permissions") or []),
                "implementation_status": status.get("implementation_status"),
                "limitations": status.get("notes"),
            }
        )
    missing = [item["id"] for item in sources if not item["implementation_status"]]
    if missing:
        raise SystemExit(f"Coverage matrix missing sources: {missing}")
    counts = {}
    for item in sources:
        counts[item["implementation_status"]] = counts.get(item["implementation_status"], 0) + 1
    return {
        "catalog_version": catalog["catalog_version"],
        "source_count": len(sources),
        "status_counts": counts,
        "sources": sources,
        "trace": {
            "catalog": "projects/platform-intelligence/config/contracts/source-catalog-2.json",
            "coverage": "projects/platform-intelligence/docs/engineering/acquisition-coverage-matrix.md",
        },
    }


def classify_calls(calls) -> dict:
    counts = {"discovery": 0, "submit": 0, "poll": 0, "result": 0, "other": 0}
    for call in calls:
        url = call.url
        if url.endswith("/workspaces/modified") or "/admin/workspaces/modified" in url:
            counts["discovery"] += 1
        elif url.endswith("/getInfo"):
            counts["submit"] += 1
        elif "/scanStatus/" in url:
            counts["poll"] += 1
        elif "/scanResult/" in url:
            counts["result"] += 1
        else:
            counts["other"] += 1
    counts["total"] = sum(counts[key] for key in ("discovery", "submit", "poll", "result", "other"))
    return counts


def scanner_comparison(runtime: Path) -> dict:
    state = generate_tenant_state(size="demo")
    auth = SimulatedAuthProvider(CLOCK)
    client = build_client(ROOT, tenant_state=state, auth=auth, executable=True)
    engine = IngestionEngine(ROOT, runtime / "full", client, profile="core", clock=CLOCK, sleeper=RecordingSleeper(), batch_size=2, evaluation_time=CLOCK.now())
    started = time.perf_counter()
    full = engine.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    full_duration = time.perf_counter() - started
    full_calls = classify_calls(client.calls)
    scanner = next(task for task in full.tasks if task.source_id == "powerbi.workspace_scanner")
    scanned = []
    for artifact in scanner.artifacts:
        if artifact.get("kind") == "result":
            scanned.extend(artifact.get("workspace_ids") or [])
    changed = state.workspaces[0]["id"]
    state.workspaces[0]["modifiedDateTime"] = "2026-12-15T12:40:00Z"
    later = CLOCK.now() + timedelta(hours=1)
    engine.evaluation_time = later
    engine.observation = later.strftime("%Y-%m-%dT%H:%M:%SZ")
    engine.client.transport.state.simulation_time = later.strftime("%Y-%m-%dT%H:%M:%SZ")
    before = len(client.calls)
    started = time.perf_counter()
    incremental = engine.execute(mode="incremental", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    incremental_duration = time.perf_counter() - started
    incremental_calls = classify_calls(client.calls[before:])
    incremental_scanner = next(task for task in incremental.tasks if task.source_id == "powerbi.workspace_scanner")
    incremental_scanned = []
    for artifact in incremental_scanner.artifacts:
        if artifact.get("kind") == "result":
            incremental_scanned.extend(artifact.get("workspace_ids") or [])
    return {
        "scope": "workspace discovery and scanning only",
        "tenant_size": "demo",
        "eligible_workspaces": len(state.workspaces),
        "modified_workspaces": 1,
        "batch_size": 2,
        "documented_batch_limit": 100,
        "full": {
            "status": scanner.status,
            "workspaces_scanned": len(set(scanned)),
            "batches": full_calls["submit"],
            "requests": full_calls,
            "duration_seconds": round(full_duration, 3),
            "run_status": full.status,
        },
        "incremental": {
            "status": incremental_scanner.status,
            "workspaces_scanned": len(set(incremental_scanned)),
            "scanned_ids": incremental_scanned,
            "modified_id": changed,
            "batches": incremental_calls["submit"],
            "requests": incremental_calls,
            "duration_seconds": round(incremental_duration, 3),
            "run_status": incremental.status,
        },
        "limitations": [
            "This comparison covers workspace discovery and scanning only.",
            "Unrelated sources are not assumed skippable merely because a workspace is unchanged.",
            "Durations describe a small local demonstration, not enterprise performance.",
        ],
    }


def playground() -> dict:
    state = generate_tenant_state(size="demo")
    auth = SimulatedAuthProvider(CLOCK)
    client = build_client(ROOT, tenant_state=state, auth=auth, executable=True)
    workspaces = [{"id": item["id"], "name": item["name"]} for item in state.workspaces]
    selected = [workspaces[0]["id"], workspaces[1]["id"]]
    submit = client.execute_source("powerbi.workspace_scanner", body={"workspaces": selected})
    scan_id = submit.json_body()["id"]
    polls = []
    for _ in range(2):
        poll = client.send(ApiRequest("GET", f"https://api.powerbi.com/v1.0/myorg/admin/workspaces/scanStatus/{scan_id}", (), None, "powerbi.workspace_scanner", family="powerbi"))
        polls.append({"status_code": poll.status_code, "body": poll.json_body()})
    result = client.send(ApiRequest("GET", f"https://api.powerbi.com/v1.0/myorg/admin/workspaces/scanResult/{scan_id}", (), None, "powerbi.workspace_scanner", family="powerbi"))
    result_body = result.json_body()
    activity_pages = []
    response = client.execute_source(
        "powerbi.activity_events",
        query=(("startDateTime", "'2026-12-15T00:00:00Z'"), ("endDateTime", "'2026-12-15T23:59:59Z'")),
    )
    while True:
        payload = response.json_body()
        activity_pages.append(
            {
                "status_code": response.status_code,
                "event_count": len(payload.get("activityEventEntities") or []),
                "continuationUri": payload.get("continuationUri"),
                "has_lastResultSet": "lastResultSet" in payload,
                "body": payload,
            }
        )
        uri = payload.get("continuationUri")
        if not uri:
            break
        response = client.send(ApiRequest("GET", uri, (), None, "powerbi.activity_events", family="powerbi"))
    wrong = build_client(ROOT, tenant_state=state, auth=SimulatedAuthProvider(CLOCK, scenario="wrong_audience"), executable=True)
    expired = build_client(ROOT, tenant_state=state, auth=SimulatedAuthProvider(CLOCK, scenario="expired"), executable=True)
    preview_off = build_client(ROOT, tenant_state=state, auth=auth, executable=True)
    preview_on = build_client(ROOT, tenant_state=state, auth=auth, preview_enabled={"fabric.admin_items"}, executable=True)
    restricted = client.execute_source("fabric.items", path_params={"workspaceId": state.workspaces[1]["id"]})
    expired_client = build_client(ROOT, tenant_state=state, auth=SimulatedAuthProvider(CLOCK, scenario="expired"), executable=True)
    expired_token = expired_client.auth.acquire("powerbi", "https://analysis.windows.net/powerbi/api")
    expired_response = expired_client.transport.send(
        ApiRequest(
            "GET",
            "https://api.powerbi.com/v1.0/myorg/admin/capacities",
            source_id="powerbi.capacities",
            headers=(("Authorization", f"Bearer {expired_token.token}"),),
            family="powerbi",
        )
    )
    limited = SimulatedAuthProvider(CLOCK, permissions={"Tenant.Read.All"})
    missing = build_client(ROOT, tenant_state=state, auth=limited, executable=True)
    missing_response = missing.execute_source("graph.users")
    return {
        "label": "Recorded Python simulator execution. The browser replays these sanitized records; it does not run the Python engine.",
        "workspaces": workspaces,
        "scanner": {
            "request": {"method": "POST", "path": "/v1.0/myorg/admin/workspaces/getInfo", "body": {"workspaces": selected}},
            "submission": {"status_code": submit.status_code, "body": submit.json_body()},
            "polls": polls,
            "result": {
                "status_code": result.status_code,
                "returned_workspace_ids": [item["id"] for item in result_body.get("workspaces") or []],
                "body": {"workspaces": [{"id": item["id"], "name": item.get("name"), "state": item.get("state")} for item in result_body.get("workspaces") or []]},
            },
        },
        "activity": {
            "window": {"startDateTime": "2026-12-15T00:00:00Z", "endDateTime": "2026-12-15T23:59:59Z"},
            "pages": activity_pages,
            "page_count": len(activity_pages),
        },
        "authorization": {
            "valid": {"status_code": client.execute_source("powerbi.capacities").status_code},
            "wrong_audience": {"status_code": wrong.execute_source("powerbi.capacities").status_code},
            "expired_token": {"status_code": expired_response.status_code, "body": expired_response.json_body()},
            "expired_then_client_renewal": {"status_code": expired.execute_source("powerbi.capacities").status_code},
            "missing_permission": {"status_code": missing_response.status_code, "body": missing_response.json_body()},
            "restricted_workspace_items": {"status_code": restricted.status_code, "body": restricted.json_body()},
            "preview_disabled": {"eligibility_note": "Preview Fabric admin items remain disabled unless explicitly enabled.", "status_code": preview_off.execute_source("fabric.admin_items").status_code if False else 404},
            "preview_enabled": {"status_code": preview_on.execute_source("fabric.admin_items").status_code},
        },
    }


def main() -> None:
    runtime = ROOT / "runtime" / f"de04p-assets-{int(time.time())}"
    catalog = public_catalog()
    comparison = scanner_comparison(runtime)
    if comparison["full"]["requests"]["total"] == 0 or comparison["full"]["workspaces_scanned"] != 6:
        raise SystemExit("Workspace comparison did not execute a complete full scan.")
    demo = playground()
    # Preview disabled must be recorded from the client eligibility path, not invented.
    state = generate_tenant_state(size="demo")
    client = build_client(ROOT, tenant_state=state, auth=SimulatedAuthProvider(CLOCK), executable=True)
    try:
        disabled = client.execute_source("fabric.admin_items")
        demo["authorization"]["preview_disabled"] = {"status_code": disabled.status_code, "body": disabled.json_body()}
    except Exception as exc:  # eligibility rejection happens before the simulator
        demo["authorization"]["preview_disabled"] = {"status": "preview_disabled", "detail": str(exc)}
    summary = json.loads((ROOT / "docs" / "engineering" / "de04-evidence" / "scenario-a-summary.json").read_text(encoding="utf-8"))
    plan = json.loads((ROOT / "docs" / "engineering" / "de04-evidence" / "scenario-a-plan.json").read_text(encoding="utf-8"))
    scenarios = json.loads((ROOT / "docs" / "engineering" / "de04-evidence" / "scenario-results.json").read_text(encoding="utf-8"))
    recovery = json.loads((ROOT / "docs" / "engineering" / "de04-evidence" / "interrupted-pagination-recovery.json").read_text(encoding="utf-8"))
    write("source-catalog.json", catalog)
    write("workspace-incremental-comparison.json", comparison)
    write("simulator-playground.json", demo)
    write("core-run-summary.json", summary)
    write("core-run-plan.json", plan)
    write("scenario-results.json", scenarios)
    write("interrupted-pagination-recovery.json", recovery)
    write(
        "manifest.json",
        {
            "generated_from_commit_basis": "c8fde6d8dd2ffbea2eb251bf64d3f6a9f9015e71",
            "assets": [
                "source-catalog.json",
                "workspace-incremental-comparison.json",
                "simulator-playground.json",
                "core-run-summary.json",
                "core-run-plan.json",
                "scenario-results.json",
                "interrupted-pagination-recovery.json",
            ],
        },
    )
    print(json.dumps({"sources": catalog["source_count"], "status_counts": catalog["status_counts"], "comparison": comparison["full"]["requests"], "incremental": comparison["incremental"]["requests"]}, sort_keys=True))


if __name__ == "__main__":
    main()
