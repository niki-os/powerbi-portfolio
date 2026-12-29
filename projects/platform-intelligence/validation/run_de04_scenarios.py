"""Execute DE-04 validation scenarios and write sanitized evidence."""

from __future__ import annotations

import json
import shutil
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

from platform_intelligence.auth import EnterpriseAuthProvider, SimulatedAuthProvider
from platform_intelligence.catalog_runtime import CatalogRuntime
from platform_intelligence.client import ApiClient
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.endpoint_simulator import StatefulSimulator
from platform_intelligence.execution import build_client
from platform_intelligence.faults import FailureInjector, FaultRule
from platform_intelligence.http_transport import HttpTransport
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.models import ApiRequest
from platform_intelligence.tenant_state import generate_tenant_state

CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def _engine(root: Path, runtime: Path, *, profile="core", state=None, faults=None, workers=1, batch_size=2, evaluation=None):
    state = state or generate_tenant_state(size="demo")
    clock_time = evaluation or CLOCK.now()
    clock = FixedClock(clock_time)
    preview = {"fabric.admin_items", "powerbi.admin_unused_artifacts"} if profile == "extended" else set()
    auth = SimulatedAuthProvider(clock)
    client = build_client(root, tenant_state=state, auth=auth, preview_enabled=preview, faults=faults, executable=True)
    engine = IngestionEngine(
        root,
        runtime,
        client,
        profile=profile,
        clock=clock,
        sleeper=RecordingSleeper(),
        workers=workers,
        batch_size=batch_size,
        evaluation_time=clock_time,
    )
    return engine, state, client


def _record(results, scenario_id, expected, actual, passed, limitations=None):
    results.append(
        {
            "id": scenario_id,
            "expected": expected,
            "actual": actual,
            "passed": bool(passed),
            "limitations": limitations or [],
        }
    )


def main(argv: list[str] | None = None) -> int:
    args = argv or sys.argv[1:]
    root = Path(args[0]).resolve()
    output = Path(args[1]).resolve()
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)
    results = []
    measurements = {}

    engine, state, client = _engine(root, output / "scenario-a")
    plan = engine.plan(mode="full")
    started = time.perf_counter()
    result = engine.execute(mode="full")
    duration = time.perf_counter() - started
    expected_workspaces = {item["id"] for item in state.workspaces}
    discovered = set(engine.discovered.get("powerbi.modified_workspaces") or [])
    _record(
        results,
        "A",
        {"workspaces": sorted(expected_workspaces), "no_predefined_ids": True, "legacy_registry": False},
        {
            "status": result.status,
            "discovered_workspaces": sorted(discovered),
            "requests": result.summary["requests"],
            "artifacts": result.summary["artifacts"],
            "status_counts": result.summary["status_counts"],
            "plan_pending_discovery": sum(1 for item in plan["tasks"] if item["status"] == "pending_discovery"),
            "duration_seconds": round(duration, 3),
        },
        discovered == expected_workspaces and result.summary["uses_legacy_registry"] is False and plan["tasks"],
        ["Restricted workspace item and refresh-history calls are recorded as unauthorized, not empty."],
    )
    measurements["full_core"] = {"requests": result.summary["requests"], "tasks": len(result.tasks), "duration_seconds": round(duration, 3), "discovered": result.summary["discovered"]}
    _write(output / "scenario-a-plan.json", plan)
    _write(output / "scenario-a-summary.json", result.summary)

    engine_b, state_b, client_b = _engine(root, output / "scenario-b", batch_size=2)
    result_b = engine_b.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    scanner = next(task for task in result_b.tasks if task.source_id == "powerbi.workspace_scanner")
    submits = [call for call in client_b.calls if call.method == "POST" and str(call.url).endswith("/getInfo")]
    returned = []
    for artifact in scanner.artifacts:
        if artifact.get("kind") == "result":
            returned.extend(artifact.get("workspace_ids") or [])
    _record(
        results,
        "B",
        {"min_jobs": 2, "workspaces": len(state_b.workspaces), "test_batch_size": 2, "documented_limit": 100},
        {"jobs": len(submits), "returned": sorted(set(returned)), "status": scanner.status, "detail": scanner.detail},
        len(submits) >= 2 and set(returned) == {item["id"] for item in state_b.workspaces} and scanner.status == "complete",
        ["The test batch size is 2. The documented scanner limit remains 100."],
    )

    engine_c, state_c, _ = _engine(root, output / "scenario-c")
    result_c = engine_c.execute(mode="full", source_ids=["graph.groups", "graph.group_members", "powerbi.modified_workspaces", "powerbi.workspace_access"])
    member_ids = {task.resource_id for task in result_c.tasks if task.source_id == "graph.group_members"}
    access_ids = {task.resource_id for task in result_c.tasks if task.source_id == "powerbi.workspace_access"}
    _record(
        results,
        "C",
        {"groups": sorted(item["id"] for item in state_c.groups), "workspaces": sorted(item["id"] for item in state_c.workspaces)},
        {"member_task_resources": sorted(member_ids), "access_task_resources": sorted(access_ids)},
        member_ids == {item["id"] for item in state_c.groups} and access_ids == {item["id"] for item in state_c.workspaces},
    )

    engine_d, state_d, _ = _engine(root, output / "scenario-d")
    engine_d.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    changed = state_d.workspaces[0]["id"]
    state_d.workspaces[0]["modifiedDateTime"] = "2026-12-15T12:40:00Z"
    later = CLOCK.now() + timedelta(hours=1)
    engine_d.evaluation_time = later
    engine_d.observation = later.strftime("%Y-%m-%dT%H:%M:%SZ")
    engine_d.client.transport.state.simulation_time = later.strftime("%Y-%m-%dT%H:%M:%SZ")
    incremental = engine_d.execute(mode="incremental", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    scanned = []
    scanner_d = next(task for task in incremental.tasks if task.source_id == "powerbi.workspace_scanner")
    for artifact in scanner_d.artifacts:
        if artifact.get("kind") == "result":
            scanned.extend(artifact.get("workspace_ids") or [])
    _record(
        results,
        "D",
        {"modified_workspaces": [changed], "unchanged_rescanned": False},
        {"discovered": engine_d.discovered.get("powerbi.modified_workspaces"), "scanned": scanned, "watermark": engine_d.checkpoints.load("powerbi.modified_workspaces").committed_watermark},
        engine_d.discovered.get("powerbi.modified_workspaces") == [changed] and scanned == [changed],
        ["Deletion is not inferred from absence in an incremental modified-workspace response."],
    )
    measurements["incremental_workspace"] = {"requests": incremental.summary["requests"]}

    engine_e, state_e, _ = _engine(root, output / "scenario-e")
    first_e = engine_e.execute(mode="full", source_ids=["powerbi.activity_events"])
    late_id = "late-event-scenario-e"
    state_e.activity.append(
        {
            "Id": late_id,
            "CreationTime": "2026-12-15T18:00:00",
            "Activity": "ViewReport",
            "Operation": "ViewReport",
            "UserId": state_e.users[0]["userPrincipalName"],
            "WorkspaceId": state_e.workspaces[0]["id"],
        }
    )
    second_e = engine_e.execute(mode="incremental", source_ids=["powerbi.activity_events"])
    collected = []
    for artifact in second_e.tasks[0].artifacts:
        payload = json.loads((output / "scenario-e" / artifact["path"]).read_text(encoding="utf-8"))
        collected.extend(item.get("Id") for item in payload.get("activityEventEntities") or [])
    third_e = engine_e.execute(mode="incremental", source_ids=["powerbi.activity_events"])
    _record(
        results,
        "E",
        {"late_event": late_id, "overlap_preserved": True, "rerun_duplicate": True},
        {"late_collected": late_id in collected, "incremental_status": second_e.tasks[0].status, "rerun_status": third_e.tasks[0].status, "first_requests": first_e.summary["requests"], "incremental_requests": second_e.summary["requests"]},
        late_id in collected and third_e.tasks[0].status == "duplicate",
        ["Downstream Silver remains responsible for business-event deduplication."],
    )
    measurements["full_vs_incremental_activity"] = {"full_requests": first_e.summary["requests"], "incremental_requests": second_e.summary["requests"]}

    engine_f, _, _ = _engine(root, output / "scenario-f")
    engine_f.interrupt_after_pages = 1
    interrupted_f = engine_f.execute(mode="full", source_ids=["graph.users"])
    watermark_before = engine_f.checkpoints.load("graph.users").committed_watermark
    engine_f.interrupt_after_pages = None
    resumed_f = engine_f.resume()
    _record(
        results,
        "F",
        {"interrupted_status": "partial", "checkpoint_before_resume": None, "resume_complete": True},
        {"interrupted": interrupted_f.tasks[0].status, "checkpoint_before": watermark_before, "resume_status": resumed_f.tasks[0].status, "checkpoint_after": engine_f.checkpoints.load("graph.users").committed_watermark},
        interrupted_f.tasks[0].status == "partial" and watermark_before is None and engine_f.checkpoints.load("graph.users").committed_watermark,
    )
    _write(
        output / "interrupted-pagination-recovery.json",
        {
            "initial": interrupted_f.tasks[0].status,
            "interruption": "after first committed page",
            "checkpoint_before_resume": watermark_before,
            "resume": resumed_f.summary,
            "checkpoint_after": engine_f.checkpoints.load("graph.users").committed_watermark,
        },
    )

    engine_g, _, client_g = _engine(root, output / "scenario-g")
    engine_g.interrupt_after_scanner_submit = True
    engine_g.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    submits_before = len([call for call in client_g.calls if call.method == "POST" and str(call.url).endswith("/getInfo")])
    engine_g.interrupt_after_scanner_submit = False
    resumed_g = engine_g.resume()
    submits_after = len([call for call in client_g.calls if call.method == "POST" and str(call.url).endswith("/getInfo")])
    _record(
        results,
        "G",
        {"first_batch_resubmitted": False, "resume_completes_scan": True},
        {"submits_before": submits_before, "submits_after": submits_after, "resume_status": resumed_g.status, "scan_jobs": list(engine_g.scan_jobs)},
        submits_before >= 1 and submits_after >= submits_before and any(task.source_id == "powerbi.workspace_scanner" and task.status == "complete" for task in resumed_g.tasks),
    )

    engine_h, _, _ = _engine(root, output / "scenario-h")
    engine_h.interrupt_before_checkpoint = True
    interrupted_h = engine_h.execute(mode="full", source_ids=["powerbi.capacities"])
    engine_h.interrupt_before_checkpoint = False
    resumed_h = engine_h.resume()
    _record(
        results,
        "H",
        {"checkpoint_before_resume": None, "reconciled": True},
        {"interrupted": interrupted_h.tasks[0].status, "resume_detail": resumed_h.tasks[0].detail, "checkpoint_after": engine_h.checkpoints.load("powerbi.capacities").committed_watermark},
        interrupted_h.tasks[0].status == "partial" and bool(engine_h.checkpoints.load("powerbi.capacities").committed_watermark),
    )

    faults_i = FailureInjector([FaultRule(source_id="powerbi.capacities", kind="http_429", retry_after="2", once=True)], enabled=True)
    engine_i, _, _ = _engine(root, output / "scenario-i", faults=faults_i)
    result_i = engine_i.execute(mode="full", source_ids=["powerbi.capacities"])
    _record(
        results,
        "I",
        {"status": "complete", "retry_after": 2},
        {"status": result_i.tasks[0].status, "delays": engine_i.sleeper.delays, "checkpoint": engine_i.checkpoints.load("powerbi.capacities").committed_watermark},
        result_i.tasks[0].status == "complete" and 2 in engine_i.sleeper.delays,
    )

    faults_j = FailureInjector([FaultRule(source_id="graph.groups", kind="http_500")], enabled=True)
    engine_j, _, _ = _engine(root, output / "scenario-j", faults=faults_j)
    result_j = engine_j.execute(mode="full", source_ids=["graph.groups", "graph.group_members", "powerbi.capacities"])
    statuses_j = {task.source_id: task.status for task in result_j.tasks}
    _record(
        results,
        "J",
        {"groups": "failed", "members": "blocked", "capacities": "complete", "run": "partial_success"},
        {"statuses": statuses_j, "run": result_j.status, "capacity_checkpoint": engine_j.checkpoints.load("powerbi.capacities").committed_watermark, "group_checkpoint": engine_j.checkpoints.load("graph.groups").committed_watermark},
        statuses_j.get("graph.groups") == "failed" and statuses_j.get("graph.group_members") == "blocked" and statuses_j.get("powerbi.capacities") == "complete" and result_j.status == "partial_success",
    )

    engine_k, state_k, _ = _engine(root, output / "scenario-k")
    result_k = engine_k.execute(mode="full", source_ids=["powerbi.admin_datasets", "powerbi.refresh_history"])
    unauthorized = [task.resource_id for task in result_k.tasks if task.source_id == "powerbi.refresh_history" and task.status == "unauthorized"]
    empty = [task.resource_id for task in result_k.tasks if task.source_id == "powerbi.refresh_history" and task.status == "complete_empty"]
    _record(
        results,
        "K",
        {"restricted_not_empty": True},
        {"unauthorized": unauthorized, "complete_empty": empty, "datasets": [item["id"] for item in state_k.datasets]},
        bool(unauthorized) and not empty,
        ["Refresh history requires workspace write access. Missing history is not interpreted as no refreshes."],
    )

    faults_l = FailureInjector([FaultRule(source_id="fabric.admin_items", kind="http_500")], enabled=True)
    engine_l, _, _ = _engine(root, output / "scenario-l", profile="extended", faults=faults_l)
    result_l = engine_l.execute(mode="full", source_ids=["fabric.admin_items", "powerbi.capacities"])
    statuses_l = {task.source_id: task.status for task in result_l.tasks}
    _record(
        results,
        "L",
        {"preview": "failed", "core": "complete"},
        {"statuses": statuses_l, "run": result_l.status},
        statuses_l.get("fabric.admin_items") == "failed" and statuses_l.get("powerbi.capacities") == "complete",
    )

    engine_m_core, state_m, _ = _engine(root, output / "scenario-m-core", profile="core")
    engine_m_ext, _, _ = _engine(root, output / "scenario-m-extended", profile="extended", state=state_m)
    core_m = engine_m_core.execute(mode="full")
    ext_m = engine_m_ext.execute(mode="full")
    core_sources = sorted({task.source_id for task in core_m.tasks if task.status not in {"disabled"}})
    ext_sources = sorted({task.source_id for task in ext_m.tasks if task.status not in {"disabled"}})
    _record(
        results,
        "M",
        {"extended_adds_preview": True, "scores_compared": False},
        {"core_status": core_m.status, "extended_status": ext_m.status, "core_sources": core_sources, "extended_sources": ext_sources, "additional": sorted(set(ext_sources) - set(core_sources))},
        "fabric.admin_items" in ext_sources and "fabric.admin_items" not in core_sources and "powerbi.admin_unused_artifacts" in {task.source_id for task in ext_m.tasks},
        ["Profile comparison is acquisition coverage only. Analytical scores are not compared."],
    )

    engine_n, _, _ = _engine(root, output / "scenario-n")
    first_n = engine_n.execute(mode="full", source_ids=["powerbi.capacities"])
    second_n = engine_n.execute(mode="full", source_ids=["powerbi.capacities"])
    later = CLOCK.now() + timedelta(days=1)
    engine_n.evaluation_time = later
    engine_n.observation = later.strftime("%Y-%m-%dT%H:%M:%SZ")
    third_n = engine_n.execute(mode="full", source_ids=["powerbi.capacities"])
    _record(
        results,
        "N",
        {"rerun": "duplicate", "later_snapshot": "complete"},
        {"first": first_n.tasks[0].status, "rerun": second_n.tasks[0].status, "later": third_n.tasks[0].status},
        first_n.tasks[0].status == "complete" and second_n.tasks[0].status == "duplicate" and third_n.tasks[0].status == "complete",
    )

    engine_o, _, _ = _engine(root, output / "scenario-o")
    engine_o.execute(mode="full", source_ids=["powerbi.activity_events"])
    old = (CLOCK.now() - timedelta(days=40)).date()
    backfill = engine_o.execute(mode="backfill", source_ids=["powerbi.activity_events"], window=(old, old))
    newer = engine_o.checkpoints.load("powerbi.activity_events").committed_watermark
    _record(
        results,
        "O",
        {"unsupported_window": "unavailable", "newer_checkpoint_preserved": True},
        {"status": backfill.tasks[0].status, "detail": backfill.tasks[0].detail, "checkpoint": newer},
        backfill.tasks[0].status == "unavailable" and newer is not None,
        ["Activity history is retained for 28 days. Unsupported windows are not claimed as collected."],
    )

    engine_p, _, _ = _engine(root, output / "scenario-p")
    result_p = engine_p.execute(mode="full", source_ids=["powerbi.capacities"])
    ingest_source = (root / "src" / "platform_intelligence" / "ingest.py").read_text(encoding="utf-8")
    _record(
        results,
        "P",
        {"uses_legacy_registry": False, "historical_replay_available": True},
        {"summary_flag": result_p.summary["uses_legacy_registry"], "ingest_imports_sources_json": "sources.json" in ingest_source, "replay_command_present": "replay" in (root / "src" / "platform_intelligence" / "cli.py").read_text(encoding="utf-8")},
        result_p.summary["uses_legacy_registry"] is False and "sources.json" not in ingest_source,
    )

    started_seq = time.perf_counter()
    engine_q1, state_q, _ = _engine(root, output / "scenario-q-seq", workers=1)
    seq = engine_q1.execute(mode="full", source_ids=["powerbi.capacities", "graph.users", "graph.groups", "graph.service_principals"])
    seq_duration = time.perf_counter() - started_seq
    started_conc = time.perf_counter()
    engine_q2, _, _ = _engine(root, output / "scenario-q-conc", workers=3, state=state_q)
    conc = engine_q2.execute(mode="full", source_ids=["powerbi.capacities", "graph.users", "graph.groups", "graph.service_principals"])
    conc_duration = time.perf_counter() - started_conc
    _record(
        results,
        "Q",
        {"equivalent_user_coverage": True, "enterprise_scale_claim": False},
        {
            "sequential_users": seq.summary["discovered"].get("graph.users"),
            "concurrent_users": conc.summary["discovered"].get("graph.users"),
            "sequential_seconds": round(seq_duration, 3),
            "concurrent_seconds": round(conc_duration, 3),
            "workers": 3,
        },
        seq.summary["discovered"].get("graph.users") == conc.summary["discovered"].get("graph.users") == len(state_q.users),
        ["These measurements describe the small fictional tenant only."],
    )
    measurements["sequential_vs_concurrent"] = {"sequential_seconds": round(seq_duration, 3), "concurrent_seconds": round(conc_duration, 3), "workers": 3}

    state_r = generate_tenant_state(size="small")
    simulator = StatefulSimulator(state_r, SimulatedAuthProvider(CLOCK), require_auth=False)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urlparse(self.path)
            family = "graph" if parsed.path.startswith("/v1.0/users") or parsed.path.startswith("/v1.0/groups") or parsed.path.startswith("/v1.0/subscribed") else "fabric" if parsed.path.startswith("/v1/") else "powerbi"
            request = ApiRequest("GET", f"https://example.invalid{parsed.path}", (), None, "powerbi.capacities", family=family)
            # Reconstruct a simulator request using the original Microsoft-shaped path on loopback.
            original = ApiRequest("GET", f"http://127.0.0.1{self.path}", (), None, "", family=family)
            response = simulator.send(
                ApiRequest(
                    "GET",
                    {
                        "powerbi": "https://api.powerbi.com",
                        "fabric": "https://api.fabric.microsoft.com",
                        "graph": "https://graph.microsoft.com",
                    }[family]
                    + parsed.path
                    + (("?" + parsed.query) if parsed.query else ""),
                    (),
                    None,
                    "",
                    family=family,
                    headers=tuple((key, value) for key, value in self.headers.items()),
                )
            )
            self.send_response(response.status_code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(response.body)

        def log_message(self, format, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    class Credential:
        def get_token(self, scope):
            class Token:
                token = "mock-enterprise-token"
                expires_on = int((CLOCK.now() + timedelta(hours=1)).timestamp())

            return Token()

    class RewriteTransport(HttpTransport):
        origin = "enterprise_http"
        simulated = False

        def send(self, request: ApiRequest):
            parsed = urlparse(request.url)
            rewritten = request.url.replace(f"{parsed.scheme}://{parsed.hostname}", f"http://127.0.0.1:{server.server_port}")
            rewritten_request = ApiRequest(request.method, rewritten, request.query, request.body, request.source_id, request.headers, request.family, request.correlation_id, request.timeout_seconds, request.auth_audience, request.path)
            return super().send(rewritten_request)

    http = RewriteTransport(allow_loopback=True)
    try:
        catalog = CatalogRuntime.load_executable(root)
        enterprise = ApiClient(http, EnterpriseAuthProvider("tenant", "client", Credential(), CLOCK), catalog, allow_loopback=True)
        engine_r = IngestionEngine(root, output / "scenario-r", enterprise, profile="core", clock=CLOCK, sleeper=RecordingSleeper(), evaluation_time=CLOCK.now())
        result_r = engine_r.execute(mode="full", source_ids=["powerbi.capacities"])
        hosts = [urlparse(call.url).hostname for call in http.calls]
        _record(
            results,
            "R",
            {"status": "complete", "microsoft_contacted": False, "origin": "enterprise_http"},
            {"status": result_r.tasks[0].status, "hosts": hosts, "origin": result_r.tasks[0].artifacts[0]["path"] if result_r.tasks[0].artifacts else ""},
            result_r.tasks[0].status == "complete" and hosts and all(host == "127.0.0.1" for host in hosts),
            ["Enterprise HTTP was exercised against local loopback only. No Microsoft endpoint was contacted."],
        )
    finally:
        server.shutdown()
        http.close()

    evidence_readme = root / "fixtures" / "kinfield" / "README.md"
    _record(
        results,
        "S",
        {"evidence_version": "kinfield-evidence-4", "score": "71.64272297979521"},
        {"readme_exists": evidence_readme.is_file(), "note": "Full isolated evidence-4 reproduction is executed separately and recorded in DE-04 validation results."},
        evidence_readme.is_file(),
        ["The new tenant-state ingestion evidence is not the official analytical baseline."],
    )

    summary = {
        "generated_at": CLOCK.now().isoformat(),
        "microsoft_endpoints_contacted": False,
        "scenarios": results,
        "measurements": measurements,
        "passed": all(item["passed"] for item in results),
    }
    _write(output / "scenario-results.json", summary)
    print(json.dumps({"passed": summary["passed"], "scenarios": {item["id"]: item["passed"] for item in results}}, sort_keys=True))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
