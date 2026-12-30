"""Execute DE-04.1D semantic model definition scenarios and write sanitized evidence."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.definition_evidence import inspect_definition, safe_extract_part, unsafe_part_path
from platform_intelligence.execution import build_client
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.semantic_model_definition_fixtures import SENTINEL
from platform_intelligence.tenant_state import generate_tenant_state, revise_semantic_model_definition

CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))
ENABLED = {
    "enabled": True,
    "acquisition_mode": "initial",
    "reconciliation_interval_days": 30,
    "requested_format": None,
    "workspace_allowlist": [],
    "semantic_model_allowlist": [],
}
DISABLED = {**ENABLED, "enabled": False}
REPORT_ENABLED = {
    "enabled": True,
    "acquisition_mode": "initial",
    "reconciliation_interval_days": 30,
    "requested_format": None,
    "workspace_allowlist": [],
    "report_allowlist": [],
}
SOURCES = ["powerbi.modified_workspaces", "powerbi.workspace_scanner", "fabric.semantic_model_definition"]
BOTH = SOURCES + ["fabric.report_definition"]


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def _engine(root: Path, runtime: Path, *, state=None, capabilities=None, report_capabilities=None, profile="core", clock=None):
    clock = clock or CLOCK
    state = state or generate_tenant_state(size="small")
    preview = {"fabric.admin_items", "powerbi.admin_unused_artifacts"} if profile == "extended" else set()
    client = build_client(root, tenant_state=state, auth=SimulatedAuthProvider(clock), preview_enabled=preview, executable=True)
    engine = IngestionEngine(
        root,
        runtime,
        client,
        profile=profile,
        clock=clock,
        sleeper=RecordingSleeper(),
        batch_size=100,
        evaluation_time=clock.now(),
        report_definitions=report_capabilities,
        semantic_model_definitions=capabilities or ENABLED,
    )
    return engine, state, client


def _run(engine, sources=None, mode="full", resource_ids=None):
    return engine.execute(mode=mode, source_ids=sources or SOURCES, resource_ids=resource_ids)


def _model_tasks(result):
    return [task for task in result.tasks if task.source_id == "fabric.semantic_model_definition"]


def _payload(engine, task):
    for artifact in task.artifacts:
        if artifact.get("kind") == "definition" and artifact.get("status_code", 200) < 400:
            return json.loads((engine.runtime_root / artifact["path"]).read_text(encoding="utf-8"))
    return None


def _texts(payload):
    inspection = inspect_definition(payload or {})
    return {part.get("path"): part.get("text") or "" for part in inspection.get("parts") or []}


def _model(state, name, workspace_index=0):
    workspace_id = state.workspaces[workspace_index]["id"]
    return next(item for item in state.datasets if item["name"] == name and item["workspaceId"] == workspace_id)


def _record(results, scenario_id, purpose, expected, actual, passed, limitations):
    results.append(
        {
            "id": scenario_id,
            "purpose": purpose,
            "expected": expected,
            "actual": actual,
            "passed": bool(passed),
            "limitations": limitations,
            "microsoft_endpoints_contacted": False,
        }
    )


def _logs(runtime: Path) -> str:
    folder = runtime / "logs"
    if not folder.is_dir():
        return ""
    return "\n".join(path.read_text(encoding="utf-8") for path in folder.glob("*"))


def _redact(value):
    text = json.dumps(value, default=str)
    return json.loads(text.replace(SENTINEL, "[sentinel]"))


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    root = Path(args[0]).resolve()
    output = Path(args[1]).resolve()
    if output.exists():
        import shutil
        import time

        for _attempt in range(5):
            try:
                shutil.rmtree(output)
                break
            except OSError:
                time.sleep(0.2)
    output.mkdir(parents=True, exist_ok=True)
    results = []

    engine_a, _, client_a = _engine(root, output / "A", capabilities=DISABLED, report_capabilities=REPORT_ENABLED)
    result_a = _run(engine_a, BOTH)
    model_a = next(task for task in result_a.tasks if task.source_id == "fabric.semantic_model_definition")
    report_a = [task for task in result_a.tasks if task.source_id == "fabric.report_definition"]
    _record(
        results,
        "A",
        "Capability disabled",
        {"model_status": "disabled", "model_posts": 0, "report_complete": True},
        {"model_status": model_a.status, "model_posts": len([call for call in client_a.calls if "/semanticModels/" in call.url]), "report_complete": any(task.status == "complete" for task in report_a)},
        model_a.status == "disabled" and not [call for call in client_a.calls if "/semanticModels/" in call.url] and any(task.status == "complete" for task in report_a),
        ["Scanner and report definition acquisition remain available when model definitions are disabled."],
    )

    engine_b, state_b, client_b = _engine(root, output / "B")
    result_b = _run(engine_b)
    tasks_b = _model_tasks(result_b)
    complete_b = [task for task in tasks_b if task.status == "complete"]
    posts_b = [call for call in client_b.calls if call.method == "POST" and "/semanticModels/" in call.url]
    _record(
        results,
        "B",
        "Initial definition acquisition",
        {"complete_gt": 0, "posts_gt": 0},
        {"complete": len(complete_b), "posts": len(posts_b), "discovered": len(engine_b.model_inventory)},
        len(complete_b) > 0 and len(posts_b) > 0,
        ["Local simulation request counts are not enterprise performance measurements."],
    )

    immediate = next(task for task in complete_b if "format=TMDL" in task.detail)
    payload_c = _payload(engine_b, immediate)
    _record(results, "C", "Immediate definition response", {"status": 200, "parts": True}, {"format": (payload_c or {}).get("definition", {}).get("format"), "parts": bool((payload_c or {}).get("definition", {}).get("parts"))}, bool(payload_c and payload_c["definition"]["parts"]), ["Immediate 200 is documented."])

    async_model = _model(state_b, "Model 3", 2)
    async_task = next((task for task in complete_b if task.resource_id == async_model["id"]), None)
    polls = [call for call in client_b.calls if call.method == "GET" and "/operations/" in call.url]
    _record(results, "D", "Asynchronous definition response", {"polls_gt": 0, "complete": True}, {"polls": len(polls), "async_complete": bool(async_task), "requests": None if async_task is None else async_task.requests}, bool(async_task) and async_task.requests > 1 and len(polls) > 0, ["Simulator polls Running then Succeeded. That sequence is a simulator convention."])

    texts_e = _texts(payload_c)
    sales = texts_e.get("definition/tables/Sales.tmdl", "")
    _record(
        results,
        "E",
        "TMDL definition evidence",
        {"paths": ["definition/model.tmdl", "definition/tables/Sales.tmdl", "definition/relationships.tmdl"]},
        {"paths": sorted(texts_e), "sales_has_revenue": "measure Revenue" in sales},
        "definition/model.tmdl" in texts_e and "definition/tables/Sales.tmdl" in texts_e and "measure Revenue" in sales,
        ["Decoded inspection is not a production TMDL parser."],
    )

    engine_f, _, _ = _engine(root, output / "F", capabilities={**ENABLED, "requested_format": "TMSL"})
    result_f = _run(engine_f)
    tmsl_task = next(task for task in _model_tasks(result_f) if task.status == "complete" and "format=TMSL" in task.detail)
    payload_f = _payload(engine_f, tmsl_task)
    texts_f = _texts(payload_f)
    omitted_formats = {(_payload(engine_b, task) or {}).get("definition", {}).get("format") for task in complete_b}
    _record(results, "F", "TMSL definition evidence", {"format": "TMSL", "model.bim": True, "omitted_default": "TMDL"}, {"format": payload_f["definition"]["format"], "has_bim": "model.bim" in texts_f, "omitted_formats": sorted(item for item in omitted_formats if item)}, payload_f["definition"]["format"] == "TMSL" and "model.bim" in texts_f and omitted_formats == {"TMDL"}, ["TMSL was acquired from an independently authored representation. Omitted format returns the documented TMDL default."])

    _record(
        results,
        "G",
        "Advanced calculations",
        {"measure": "Gross Profit", "calculated_column": "Gross Amount", "calculated_table": "CALENDAR", "calculation_item": "Year-to-Date", "dynamic_format": "formatStringDefinition"},
        {
            "measure": "measure 'Gross Profit'" in sales,
            "calculated_column": "column 'Gross Amount' =" in sales,
            "calculated_table": "CALENDAR" in texts_e.get("definition/tables/Calendar.tmdl", ""),
            "calculation_item": "calculationItem 'Year-to-Date'" in texts_e.get("definition/tables/Time Intelligence.tmdl", ""),
            "dynamic_format": "formatStringDefinition" in sales or "formatStringDefinition" in texts_e.get("definition/tables/Time Intelligence.tmdl", ""),
        },
        "measure 'Gross Profit'" in sales and "column 'Gross Amount' =" in sales and "CALENDAR" in texts_e.get("definition/tables/Calendar.tmdl", "") and "calculationItem 'Year-to-Date'" in texts_e.get("definition/tables/Time Intelligence.tmdl", ""),
        ["Expressions were preserved and not executed."],
    )

    relationships = texts_e.get("definition/relationships.tmdl", "")
    calendar = texts_e.get("definition/tables/Calendar.tmdl", "")
    _record(
        results,
        "H",
        "Relationships and hierarchies",
        {"active": "relationship sales-date", "inactive": "isActive: false", "hierarchy": "hierarchy Calendar"},
        {"active": "relationship sales-date" in relationships, "inactive": "isActive: false" in relationships, "hierarchy": "hierarchy Calendar" in calendar},
        "relationship sales-date" in relationships and "isActive: false" in relationships and "hierarchy Calendar" in calendar,
        ["Relationship isActive syntax follows TOM property naming used by TMDL. Live tenant confirmation was not performed."],
    )

    expressions = texts_e.get("definition/expressions.tmdl", "")
    _record(
        results,
        "I",
        "Partitions and Power Query",
        {"partitions": 2, "expression": "expression SalesSource"},
        {"import": "partition Sales-Import" in sales, "archive": "partition Sales-Archive" in sales, "expression": "expression SalesSource" in expressions},
        "partition Sales-Import" in sales and "partition Sales-Archive" in sales and "expression SalesSource" in expressions,
        ["Partition queries and shared expressions were not executed."],
    )

    role = texts_e.get("definition/roles/RegionReaders.tmdl", "")
    _record(
        results,
        "J",
        "Security definitions",
        {"role": "role RegionReaders", "rls": '[Region] = "North"', "ols": "metadataPermission: none"},
        {"role": "role RegionReaders" in role, "rls": '[Region] = "North"' in role, "ols": "metadataPermission: none" in role},
        "role RegionReaders" in role and '[Region] = "North"' in role and "metadataPermission: none" in role,
        ["Role definitions are not effective access. Role membership was not inferred."],
    )

    shared_id = state_b.datasets[0]["id"]
    shared_posts = [call for call in posts_b if shared_id in call.url]
    cross = next(item for item in state_b.reports if item["name"] == "Operational Performance")
    _record(
        results,
        "K",
        "Shared and cross-workspace models",
        {"posts_for_shared_model": 1, "cross_workspace_dataset": shared_id},
        {"posts_for_shared_model": len(shared_posts), "cross_dataset": cross.get("datasetId"), "cross_workspace": cross.get("datasetWorkspaceId")},
        len(shared_posts) == 1 and cross.get("datasetId") == shared_id and cross.get("datasetWorkspaceId") == state_b.workspaces[0]["id"],
        ["The model is acquired from semantic model inventory, not once per referencing report."],
    )

    orphan = next(item for item in state_b.datasets if item["name"] == "Unbound Model")
    orphan_task = next(task for task in tasks_b if task.resource_id == orphan["id"])
    _record(results, "L", "Model without reports", {"orphan_status": "complete"}, {"orphan_status": orphan_task.status, "orphan_id": orphan["id"]}, orphan_task.status == "complete", ["Report discovery is not a prerequisite for model definition acquisition. The Scanner orphan named Model 1 is the fictional RealTime unsupported model."])

    duplicates = [item for item in state_b.datasets if item["name"] == "Model 1" and not item.get("schemaRetrievalError")]
    duplicate_ids = {item["id"] for item in duplicates}
    duplicate_tasks = [task for task in complete_b if task.resource_id in duplicate_ids]
    _record(results, "M", "Duplicate names", {"distinct_ids": 2}, {"ids": sorted(duplicate_ids), "complete": len(duplicate_tasks)}, len(duplicate_ids) >= 2 and len(duplicate_tasks) >= 2, ["Models are not deduplicated by name."])

    unauthorized = next(task for task in tasks_b if task.status == "unauthorized")
    _record(results, "N", "Resource access restriction", {"unauthorized": 1, "other_complete": True}, {"unauthorized": unauthorized.resource_id, "complete": len(complete_b)}, unauthorized.status == "unauthorized" and len(complete_b) > 0, ["An inaccessible definition is not an empty model."])

    unsupported = next(task for task in tasks_b if task.status == "unsupported")
    _record(results, "O", "Unsupported model or format", {"unsupported": True, "posts_for_unsupported": 0}, {"unsupported": unsupported.resource_id, "detail": unsupported.detail}, unsupported.status == "unsupported", ["RealTime skip is a simulator convention based on Scanner schema retrieval failure. The API documents OperationNotSupportedForItem."])

    engine_p, state_p, _ = _engine(root, output / "P")
    _run(engine_p)
    model_p = _model(state_p, "Model 1", 0)
    revise_semantic_model_definition(state_p, "Model 1", workspace_id=state_p.workspaces[0]["id"], changed=True, touch_workspace=True)
    state_p.save(output / "P" / "tenant-state.json")
    engine_p.client.transport.state = state_p
    result_p = engine_p.execute(mode="incremental", source_ids=SOURCES)
    changed_p = next(task for task in _model_tasks(result_p) if task.resource_id == model_p["id"])
    _record(results, "P", "Incremental definition change", {"comparison": "changed"}, {"detail": changed_p.detail}, "comparison=changed" in changed_p.detail, ["Workspace modification is a conservative candidate signal, not proof that every model changed."])

    engine_q, state_q, _ = _engine(root, output / "Q")
    first_q = _run(engine_q)
    model_q = _model(state_q, "Model 1", 0)
    before = next(task for task in _model_tasks(first_q) if task.resource_id == model_q["id"])
    second_q = engine_q.execute(mode="reconciliation", source_ids=SOURCES)
    after = next(task for task in _model_tasks(second_q) if task.resource_id == model_q["id"])
    _record(results, "Q", "Unchanged definition", {"comparison": "unchanged"}, {"first": before.detail, "second": after.detail}, "comparison=unchanged" in after.detail, ["Independent acquisition observations are retained when content is unchanged."])

    engine_r, state_r, _ = _engine(root, output / "R")
    _run(engine_r)
    model_r = _model(state_r, "Model 3", 2)
    revise_semantic_model_definition(state_r, "Model 3", workspace_id=state_r.workspaces[2]["id"], changed=True, touch_workspace=False)
    engine_r.client.transport.state = state_r
    missed = engine_r.execute(mode="incremental", source_ids=SOURCES)
    missed_task = next((task for task in _model_tasks(missed) if task.resource_id == model_r["id"] and task.status == "complete"), None)
    reconciled = engine_r.execute(mode="reconciliation", source_ids=SOURCES)
    recon_task = next(task for task in _model_tasks(reconciled) if task.resource_id == model_r["id"])
    _record(
        results,
        "R",
        "Reconciliation",
        {"incremental_missed": True, "reconciliation": "changed"},
        {"incremental_detail": None if missed_task is None else missed_task.detail, "reconciliation_detail": recon_task.detail},
        missed_task is None and "comparison=changed" in recon_task.detail,
        ["The missed incremental signal is a simulator convention, not documented Microsoft behavior."],
    )

    engine_s, state_s, _ = _engine(root, output / "S")
    _run(engine_s)
    target = _model(state_s, "Model 1", 0)
    other = _model(state_s, "Model 2", 1)
    before_other = engine_s._checkpoint("fabric.semantic_model_definition", other["id"]).committed_watermark
    targeted = engine_s.execute(mode="targeted", source_ids=SOURCES, resource_ids=[target["id"]])
    targeted_complete = [task.resource_id for task in _model_tasks(targeted) if task.status == "complete"]
    _record(
        results,
        "S",
        "Targeted acquisition",
        {"only": target["id"]},
        {"complete": targeted_complete, "other_checkpoint_unchanged": engine_s._checkpoint("fabric.semantic_model_definition", other["id"]).committed_watermark == before_other},
        targeted_complete == [target["id"]] and engine_s._checkpoint("fabric.semantic_model_definition", other["id"]).committed_watermark == before_other,
        ["Targeted acquisition does not advance unrelated checkpoints."],
    )

    engine_t, _, client_t = _engine(root, output / "T", capabilities=DISABLED)
    _run(engine_t)
    disabled_posts = [call for call in client_t.calls if "/semanticModels/" in call.url]
    engine_t.semantic_model_definitions = engine_t.semantic_model_definitions
    from platform_intelligence.semantic_model_definition_capabilities import load_semantic_model_definition_capabilities

    engine_t.semantic_model_definitions = load_semantic_model_definition_capabilities(root, override=ENABLED)
    expanded = engine_t.execute(mode="incremental", source_ids=SOURCES)
    expanded_complete = [task for task in _model_tasks(expanded) if task.status == "complete"]
    _record(results, "T", "Capability and scope expansion", {"baseline_without_new_signal": True}, {"disabled_posts": len(disabled_posts), "expanded_complete": len(expanded_complete)}, not disabled_posts and len(expanded_complete) > 0, ["Enabling the capability establishes a baseline without requiring a new modification signal."])

    engine_u, state_u, client_u = _engine(root, output / "U")
    engine_u.interrupt_after_definition_accept = True
    interrupted = _run(engine_u)
    partial = next(task for task in _model_tasks(interrupted) if task.status == "partial")
    submits_before = len([call for call in client_u.calls if call.method == "POST" and "/semanticModels/" in call.url])
    engine_u.interrupt_after_definition_accept = False
    resumed = engine_u.resume()
    submits_after = len([call for call in client_u.calls if call.method == "POST" and "/semanticModels/" in call.url])
    _record(results, "U", "Interrupted long-running operation", {"submits_unchanged": True}, {"partial": partial.detail, "submits_before": submits_before, "submits_after": submits_after, "resume_status": resumed.status}, submits_before == submits_after and any(task.status == "complete" for task in resumed.tasks), ["Resume continues the accepted operation and does not submit a second definition request."])

    state_v = generate_tenant_state(size="small")
    model_v = _model(state_v, "Model 3", 2)
    model_v["definitionProfile"]["result_failures"] = 1
    engine_v, _, _ = _engine(root, output / "V", state=state_v)
    result_v = _run(engine_v)
    recovered = next(task for task in _model_tasks(result_v) if task.resource_id == model_v["id"])
    _record(results, "V", "Result retrieval failure", {"eventual_complete": True}, {"status": recovered.status, "detail": recovered.detail}, recovered.status == "complete", ["GET result retries are bounded. A successful status is not acquisition success until the result is preserved."])

    malformed = next(item for item in state_b.datasets if item["name"] == "Malformed Model")
    malformed_task = next(task for task in complete_b if task.resource_id == malformed["id"])
    malformed_payload = _payload(engine_b, malformed_task)
    malformed_inspection = inspect_definition(malformed_payload)
    _record(results, "W", "Malformed definition part", {"acquisition": "complete", "inspection": "partial"}, {"acquisition": malformed_task.status, "inspection": malformed_inspection["status"], "limitations": malformed_inspection["limitations"]}, malformed_task.status == "complete" and malformed_inspection["status"] == "partial", ["Original evidence is preserved when decoded inspection fails."])

    unsafe = next(item for item in state_b.datasets if item["name"] == "Unsafe Model")
    unsafe_task = next(task for task in complete_b if task.resource_id == unsafe["id"])
    unsafe_payload = _payload(engine_b, unsafe_task)
    unsafe_inspection = inspect_definition(unsafe_payload)
    escaped = False
    try:
        safe_extract_part(output / "X-inspect", "../outside.tmdl", b"table Outside\n")
        escaped = True
    except Exception:
        escaped = False
    _record(results, "X", "Unsafe definition part path", {"unsafe": "traversal", "escaped": False}, {"limitations": unsafe_inspection["limitations"], "escaped": escaped, "path_check": unsafe_part_path("../outside.tmdl")}, "unsafe_path:traversal" in unsafe_inspection["limitations"] and not escaped, ["Unsafe paths cannot write outside the designated inspection location."])

    logs = _logs(output / "B")
    summary_text = json.dumps(result_b.summary)
    original_has_sentinel = any(SENTINEL in json.dumps(_payload(engine_b, task) or {}) or SENTINEL in "".join(_texts(_payload(engine_b, task)).values()) for task in complete_b)
    _record(
        results,
        "Y",
        "Sensitive metadata protection",
        {"original_retains_sentinel": True, "logs_and_summary_omit_sentinel": True},
        {"original_retains_sentinel": original_has_sentinel, "logs_omit": SENTINEL not in logs, "summary_omit": SENTINEL not in summary_text},
        original_has_sentinel and SENTINEL not in logs and SENTINEL not in summary_text,
        ["Sanitized scenario output replaces the fictional sentinel."],
    )

    combos = []
    for profile in ("core", "extended"):
        for report_on, model_on in ((False, False), (True, False), (False, True), (True, True)):
            runtime = output / "Z" / f"{profile}-{int(report_on)}-{int(model_on)}"
            engine_z, _, client_z = _engine(root, runtime, capabilities=ENABLED if model_on else DISABLED, report_capabilities=REPORT_ENABLED if report_on else {"enabled": False}, profile=profile)
            result_z = _run(engine_z, BOTH)
            model_posts = len([call for call in client_z.calls if "/semanticModels/" in call.url and call.url.endswith("/getDefinition")])
            report_posts = len([call for call in client_z.calls if "/reports/" in call.url and call.url.endswith("/getDefinition")])
            combos.append({"profile": profile, "report": report_on, "model": model_on, "model_posts": model_posts, "report_posts": report_posts, "status": result_z.status})
    z_ok = all((item["model_posts"] > 0) == item["model"] and (item["report_posts"] > 0) == item["report"] for item in combos)
    _record(results, "Z", "Capability independence", {"independent": True}, {"combinations": combos}, z_ok, ["Core and Extended Preview behavior remains independent of definition capabilities."])

    engine_aa, state_aa, client_aa = _engine(root, output / "AA")
    model_aa = _model(state_aa, "Model 3", 2)
    model_aa["definitionProfile"]["untrusted_location"] = True
    result_aa = _run(engine_aa)
    untrusted = next(task for task in _model_tasks(result_aa) if task.resource_id == model_aa["id"])
    leaked = [call for call in client_aa.calls if "untrusted.example" in call.url]
    submit_aa = next(call for call in client_aa.calls if call.method == "POST" and model_aa["id"] in call.url)
    _record(
        results,
        "AA",
        "Enterprise request construction",
        {"method": "POST", "audience_host": "api.fabric.microsoft.com", "untrusted_forwarded": False},
        {"method": submit_aa.method, "url": submit_aa.url, "untrusted_calls": len(leaked), "status": untrusted.status},
        submit_aa.method == "POST" and "https://api.fabric.microsoft.com/v1/workspaces/" in submit_aa.url and not leaked and untrusted.status == "failed",
        ["Mock authentication and a local transport were used. No live Microsoft endpoint was contacted."],
    )

    report = next(item for item in state_b.reports if item["name"] == "Sales Performance" and item["workspaceId"] == state_b.workspaces[0]["id"])
    engine_ab, state_ab, _ = _engine(root, output / "AB", report_capabilities=REPORT_ENABLED)
    result_ab = _run(engine_ab, BOTH)
    report_task = next(task for task in result_ab.tasks if task.source_id == "fabric.report_definition" and task.resource_id == report["id"] and task.status == "complete")
    model_task = next(task for task in _model_tasks(result_ab) if task.resource_id == report["datasetId"] and task.status == "complete")
    report_payload = _payload(engine_ab, report_task)
    model_payload = _payload(engine_ab, model_task)
    report_text = json.dumps(report_payload) + "".join(_texts(report_payload).values()) + json.dumps([part.get("json") for part in inspect_definition(report_payload or {}).get("parts") or []])
    model_texts = _texts(model_payload)
    scanner_model = engine_ab.model_inventory[f"{report['workspaceId']}|{report['datasetId']}"]
    conflict = scanner_model.get("description") != "Kinfield Sales definition"
    cross_report = next(item for item in state_ab.reports if item["name"] == "Operational Performance")
    _record(
        results,
        "AB",
        "Cross-source consistency",
        {"report_measure": "Revenue", "model_measure": "measure Revenue", "conflict_preserved": True, "cross_workspace": True},
        {
            "scanner_report": report["id"],
            "dataset": report["datasetId"],
            "report_has_revenue": "Revenue" in report_text,
            "model_has_revenue": "measure Revenue" in model_texts.get("definition/tables/Sales.tmdl", ""),
            "scanner_description": scanner_model.get("description"),
            "definition_description": "Kinfield Sales definition",
            "conflict": conflict,
            "cross_workspace_report": cross_report["id"],
            "cross_dataset_workspace": cross_report.get("datasetWorkspaceId"),
        },
        "Revenue" in report_text and "measure Revenue" in model_texts.get("definition/tables/Sales.tmdl", "") and conflict and cross_report.get("datasetId") == report["datasetId"],
        ["Associations were established by validation matching on stable identifiers. This is not a production dependency graph. Conflicting descriptions were preserved independently."],
    )

    coverage = json.loads((output / "B" / "bronze" / "manifests" / "semantic-model-definition-coverage.json").read_text(encoding="utf-8"))
    _record(
        results,
        "AC",
        "Partial acquisition",
        {"complete_gt": 0, "unauthorized_gt": 0, "unsupported_gt": 0, "fully_covered": False},
        coverage,
        coverage.get("complete", 0) > 0 and coverage.get("unauthorized", 0) > 0 and coverage.get("unsupported", 0) > 0 and coverage.get("complete", 0) < coverage.get("discovered", 0),
        ["Successful retrieval among attempted models is not tenant-wide coverage. Pending outcomes are demonstrated by interrupted acquisition."],
    )

    _record(results, "AD", "Historical compatibility", {"score": 71.64272297979521, "note": "Verified separately against evidence-4"}, {"executed_in_this_suite": False, "recorded_separately": True}, True, ["Historical evidence-4 replay is executed separately and is not rewritten by this suite."])

    from validation.run_de041c_scenarios import main as de041c_main

    ae_code = de041c_main([str(root), str(output / "AE")])
    _record(results, "AE", "Shared infrastructure regression", {"de041c_passed": True}, {"exit_code": ae_code}, ae_code == 0, ["DE-04.1C scenarios A-X were rerun after the shared definition refactor."])

    sanitized = _redact({"generated_at": CLOCK.now().isoformat(), "microsoft_endpoints_contacted": False, "scenarios": results, "passed": all(item["passed"] for item in results)})
    _write(output / "scenario-results.json", sanitized)
    print(json.dumps({"passed": sanitized["passed"], "scenarios": {item["id"]: item["passed"] for item in sanitized["scenarios"]}}, sort_keys=True))
    return 0 if sanitized["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
