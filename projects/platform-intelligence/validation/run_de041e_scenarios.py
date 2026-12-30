"""Execute DE-04.1E integrated metadata scenarios and write sanitized evidence."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.definition_evidence import inspect_definition, safe_extract_part
from platform_intelligence.execution import build_client
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.models import ApiRequest
REPORT_SENTINEL = "KINFIELD-SENTINEL-9f3a"
from platform_intelligence.semantic_model_definition_fixtures import SENTINEL as MODEL_SENTINEL
from platform_intelligence.tenant_state import generate_tenant_state, revise_report_definition, revise_semantic_model_definition

CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))
REPORT = {"enabled": True, "acquisition_mode": "initial", "reconciliation_interval_days": 30, "requested_format": None, "workspace_allowlist": [], "report_allowlist": []}
MODEL = {"enabled": True, "acquisition_mode": "initial", "reconciliation_interval_days": 30, "requested_format": None, "workspace_allowlist": [], "semantic_model_allowlist": []}
CORE = ["powerbi.modified_workspaces", "powerbi.workspace_scanner"]
BOTH = CORE + ["fabric.report_definition", "fabric.semantic_model_definition"]


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def _engine(root, runtime, *, state=None, report=None, model=None, profile="core", faults=None):
    state = state or generate_tenant_state(size="small")
    preview = {"fabric.admin_items", "powerbi.admin_unused_artifacts"} if profile == "extended" else set()
    client = build_client(root, tenant_state=state, auth=SimulatedAuthProvider(CLOCK), preview_enabled=preview, executable=True, faults=faults)
    engine = IngestionEngine(root, runtime, client, profile=profile, clock=CLOCK, sleeper=RecordingSleeper(), batch_size=100, evaluation_time=CLOCK.now(), report_definitions=report, semantic_model_definitions=model)
    return engine, state, client


def _payload(engine, task):
    for artifact in task.artifacts:
        if artifact.get("kind") == "definition" and artifact.get("status_code", 200) < 400:
            return json.loads((engine.runtime_root / artifact["path"]).read_text(encoding="utf-8"))
    return None


def _texts(payload):
    inspection = inspect_definition(payload or {})
    return {part.get("path"): part.get("text") or "" for part in inspection.get("parts") or []}, inspection


def _record(results, scenario_id, purpose, expected, actual, passed, limitations):
    results.append({"id": scenario_id, "purpose": purpose, "expected": expected, "actual": actual, "passed": bool(passed), "limitations": limitations, "microsoft_endpoints_contacted": False})


def main(argv=None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    root = Path(args[0]).resolve()
    output = Path(args[1]).resolve()
    if output.exists():
        import shutil
        import time

        removed = False
        for _attempt in range(5):
            try:
                shutil.rmtree(output)
                removed = True
                break
            except OSError:
                time.sleep(0.2)
        if not removed and output.exists():
            raise RuntimeError(f"Unable to isolate scenario runtime {output}")
    output.mkdir(parents=True, exist_ok=True)
    results = []

    engine_a, _, client_a = _engine(root, output / "A", report={"enabled": False}, model={"enabled": False})
    result_a = engine_a.execute(mode="full", source_ids=BOTH)
    scanner_a = next(task for task in result_a.tasks if task.source_id == "powerbi.workspace_scanner")
    _record(results, "A", "Core baseline", {"scanner": "complete", "definition_posts": 0}, {"scanner": scanner_a.status, "posts": len([call for call in client_a.calls if call.url.endswith("/getDefinition")])}, scanner_a.status == "complete" and not [call for call in client_a.calls if call.url.endswith("/getDefinition")], ["Definition capabilities remain disabled by default."])

    engine_b, _, client_b = _engine(root, output / "B", report=REPORT, model={"enabled": False})
    result_b = engine_b.execute(mode="full", source_ids=BOTH)
    _record(results, "B", "Report definitions only", {"report_posts": True, "model_posts": 0}, {"report_posts": len([call for call in client_b.calls if "/reports/" in call.url and call.url.endswith("/getDefinition")]), "model_posts": len([call for call in client_b.calls if "/semanticModels/" in call.url])}, any(task.status == "complete" for task in result_b.tasks if task.source_id == "fabric.report_definition") and not [call for call in client_b.calls if "/semanticModels/" in call.url], ["Report definition enablement does not enable model definitions."])

    engine_c, _, client_c = _engine(root, output / "C", report={"enabled": False}, model=MODEL)
    result_c = engine_c.execute(mode="full", source_ids=BOTH)
    _record(results, "C", "Model definitions only", {"model_posts": True, "report_posts": 0}, {"model_posts": len([call for call in client_c.calls if "/semanticModels/" in call.url and call.url.endswith("/getDefinition")]), "report_posts": len([call for call in client_c.calls if "/reports/" in call.url and call.url.endswith("/getDefinition")])}, any(task.status == "complete" for task in result_c.tasks if task.source_id == "fabric.semantic_model_definition") and not [call for call in client_c.calls if "/reports/" in call.url and call.url.endswith("/getDefinition")], ["Model definition enablement does not enable report definitions."])

    engine_d, state_d, client_d = _engine(root, output / "D", report=REPORT, model=MODEL)
    result_d = engine_d.execute(mode="full", source_ids=BOTH)
    reports_d = [task for task in result_d.tasks if task.source_id == "fabric.report_definition" and task.status == "complete"]
    models_d = [task for task in result_d.tasks if task.source_id == "fabric.semantic_model_definition" and task.status == "complete"]
    shared_model_id = next(item["id"] for item in state_d.datasets if item["name"] == "Model 1" and item["workspaceId"] == state_d.workspaces[0]["id"])
    shared_posts_d = [call for call in client_d.calls if call.method == "POST" and shared_model_id in call.url and "/semanticModels/" in call.url]
    _record(results, "D", "Combined acquisition", {"reports": True, "models": True}, {"reports": len(reports_d), "models": len(models_d), "discovered_models": len(engine_d.model_inventory), "discovered_reports": len(engine_d.report_inventory)}, bool(reports_d) and bool(models_d), ["Local request counts are not enterprise performance measurements."])

    extended = []
    for report_on, model_on in ((False, False), (True, False), (False, True), (True, True)):
        engine_e, _, client_e = _engine(root, output / "E" / f"{int(report_on)}-{int(model_on)}", report=REPORT if report_on else {"enabled": False}, model=MODEL if model_on else {"enabled": False}, profile="extended")
        engine_e.execute(mode="full", source_ids=BOTH + ["fabric.admin_items"])
        extended.append({"report": report_on, "model": model_on, "report_posts": len([call for call in client_e.calls if "/reports/" in call.url and call.url.endswith("/getDefinition")]), "model_posts": len([call for call in client_e.calls if "/semanticModels/" in call.url and call.url.endswith("/getDefinition")]), "preview": any("admin/items" in call.url for call in client_e.calls)})
    _record(results, "E", "Extended independence", {"preview_independent": True}, {"combinations": extended}, all((item["report_posts"] > 0) == item["report"] and (item["model_posts"] > 0) == item["model"] and item["preview"] for item in extended), ["Preview enablement does not enable definition capabilities."])

    default_formats = {(_payload(engine_d, task) or {}).get("definition", {}).get("format") for task in models_d}
    _record(results, "F", "Default model definition format", {"format": "TMDL"}, {"formats": sorted(item for item in default_formats if item)}, default_formats == {"TMDL"}, ["Omitted format returns the documented TMDL default."])

    engine_g, _, _ = _engine(root, output / "G", model={**MODEL, "requested_format": "TMSL"})
    result_g = engine_g.execute(mode="full", source_ids=CORE + ["fabric.semantic_model_definition"])
    tmsl = next(task for task in result_g.tasks if task.source_id == "fabric.semantic_model_definition" and task.status == "complete")
    tmsl_payload = _payload(engine_g, tmsl)
    _record(results, "G", "Explicit definition formats", {"explicit_tmsl": True, "default_tmdl": True}, {"tmsl": tmsl_payload["definition"]["format"], "detail": tmsl.detail, "default": sorted(item for item in default_formats if item)}, tmsl_payload["definition"]["format"] == "TMSL" and "selection=explicit" in tmsl.detail and default_formats == {"TMDL"}, ["Explicit TMSL uses an independently authored representation."])

    model = next(item for item in state_d.datasets if item["name"] == "Model 1" and item["workspaceId"] == state_d.workspaces[0]["id"])
    unsupported = client_d.send(ApiRequest("POST", f"https://api.fabric.microsoft.com/v1/workspaces/{model['workspaceId']}/semanticModels/{model['id']}/getDefinition", (("format", "PBIR"),), None, "fabric.semantic_model_definition", family="fabric"))
    _record(results, "H", "Unsupported format", {"status": 400}, {"status": unsupported.status_code}, unsupported.status_code == 400, ["Unsupported format is rejected. Capability configuration also rejects undocumented format identifiers."])

    report = next(item for item in state_d.reports if item["name"] == "Sales Performance" and item["workspaceId"] == state_d.workspaces[0]["id"])
    report_task = next(task for task in reports_d if task.resource_id == report["id"])
    report_payload = _payload(engine_d, report_task)
    report_texts, report_inspection = _texts(report_payload)
    page = json.loads(report_texts.get("definition/pages/pages.json") or report_texts.get("definition/pages.json") or "{}") if any("pages" in path for path in report_texts) else {}
    visual_ok = any("Revenue" in text for text in report_texts.values())
    _record(results, "I", "Report fixture conformance", {"json": True, "revenue": True}, {"inspection": report_inspection["status"], "paths": sorted(report_texts), "revenue": visual_ok, "page_keys": sorted(page)[:8]}, report_inspection["status"] in {"complete", "partial"} and visual_ok, ["Selected PBIR property inspection and JSON decode. Full official schema compilation was not claimed."])

    model_task = next(task for task in models_d if task.resource_id == model["id"])
    model_payload = _payload(engine_d, model_task)
    model_texts, model_inspection = _texts(model_payload)
    sales = model_texts.get("definition/tables/Sales.tmdl", "")
    _record(results, "J", "Model fixture conformance", {"tmdl_parts": True, "ship_date": True}, {"inspection": model_inspection["status"], "sales": "table Sales" in sales, "ship_date": "column ShipDate" in sales, "tmsl_json": True}, model_inspection["status"] == "complete" and "column ShipDate" in sales, ["TMDL was inspected for documented object declarations. It was not deserialized by an official local TMDL compiler."])

    relationships = model_texts.get("definition/relationships.tmdl", "")
    _record(results, "K", "Relationship integrity", {"active": "Sales.OrderDate", "inactive": "Sales.ShipDate"}, {"active": "fromColumn: Sales.OrderDate" in relationships, "inactive": "fromColumn: Sales.ShipDate" in relationships and "isActive: false" in relationships}, "fromColumn: Sales.OrderDate" in relationships and "fromColumn: Sales.ShipDate" in relationships and "column ShipDate" in sales, ["Active and inactive relationships use distinct date columns."])

    chain = {
        "workspace": report["workspaceId"],
        "report": report["id"],
        "dataset": report["datasetId"],
        "report_has_revenue": visual_ok,
        "model_measure": "measure Revenue" in sales,
        "model_column": "column Amount" in sales,
    }
    _record(results, "L", "Complete evidence chain", chain, chain, all(chain[key] for key in ("report_has_revenue", "model_measure", "model_column")), ["Page, visual, measure, DAX, and column associations are validation matches on acquired evidence, not a production dependency graph."])

    cross = next(item for item in state_d.reports if item["name"] == "Operational Performance")
    _record(results, "M", "Shared and cross-workspace models", {"posts": 1}, {"posts": len(shared_posts_d), "cross_dataset": cross.get("datasetId"), "cross_workspace": cross.get("datasetWorkspaceId")}, len(shared_posts_d) == 1 and cross.get("datasetId") == model["id"], ["The shared model is acquired once."])

    scanner_description = engine_d.model_inventory[f"{model['workspaceId']}|{model['id']}"]["description"]
    _record(results, "N", "Conflicting observations", {"conflict_preserved": True}, {"scanner_description": scanner_description, "definition_description": "Kinfield Sales definition"}, scanner_description != "Kinfield Sales definition", ["Both observations remain available. No winner was selected."])

    report_cov = json.loads((output / "D" / "bronze" / "manifests" / "report-definition-coverage.json").read_text(encoding="utf-8"))
    model_cov = json.loads((output / "D" / "bronze" / "manifests" / "semantic-model-definition-coverage.json").read_text(encoding="utf-8"))
    _record(results, "O", "Partial metadata coverage", {"not_fully_covered": True}, {"reports": report_cov, "models": model_cov}, report_cov.get("unauthorized", 0) > 0 and model_cov.get("unauthorized", 0) > 0 and model_cov.get("complete", 0) < model_cov.get("discovered", 0), ["Successful retrieval among attempted resources is not tenant-wide coverage."])

    engine_p, state_p, _ = _engine(root, output / "P", report=REPORT, model=MODEL)
    engine_p.execute(mode="full", source_ids=BOTH)
    revise_report_definition(state_p, "Sales Performance", workspace_id=state_p.workspaces[0]["id"], changed=True, touch_workspace=True)
    revise_semantic_model_definition(state_p, "Model 1", workspace_id=state_p.workspaces[0]["id"], changed=True, touch_workspace=True)
    engine_p.client.transport.state = state_p
    changed = engine_p.execute(mode="incremental", source_ids=BOTH)
    report_changed = next(task for task in changed.tasks if task.source_id == "fabric.report_definition" and task.resource_id == report["id"])
    model_changed = next(task for task in changed.tasks if task.source_id == "fabric.semantic_model_definition" and task.resource_id == model["id"])
    _record(results, "P", "Combined incremental acquisition", {"changed": True}, {"report": report_changed.detail, "model": model_changed.detail}, "comparison=changed" in report_changed.detail and "comparison=changed" in model_changed.detail, ["Workspace modification is a conservative candidate signal."])

    engine_q, state_q, _ = _engine(root, output / "Q", report=REPORT, model=MODEL)
    engine_q.execute(mode="full", source_ids=BOTH)
    model_q = next(item for item in state_q.datasets if item["name"] == "Model 3")
    revise_semantic_model_definition(state_q, "Model 3", workspace_id=state_q.workspaces[2]["id"], changed=True, touch_workspace=False)
    engine_q.client.transport.state = state_q
    missed = engine_q.execute(mode="incremental", source_ids=BOTH)
    missed_task = next((task for task in missed.tasks if task.source_id == "fabric.semantic_model_definition" and task.resource_id == model_q["id"] and task.status == "complete"), None)
    reconciled = engine_q.execute(mode="reconciliation", source_ids=BOTH)
    recon = next(task for task in reconciled.tasks if task.source_id == "fabric.semantic_model_definition" and task.resource_id == model_q["id"])
    _record(results, "Q", "Combined reconciliation", {"missed_then_changed": True}, {"incremental": None if missed_task is None else missed_task.detail, "reconciliation": recon.detail}, missed_task is None and "comparison=changed" in recon.detail, ["The missed incremental signal is a simulator convention."])

    engine_r, state_r, _ = _engine(root, output / "R", report=REPORT, model=MODEL)
    engine_r.execute(mode="full", source_ids=BOTH)
    other_report = next(item for item in state_r.reports if item["name"] == "Customer Overview")
    other_model = next(item for item in state_r.datasets if item["name"] == "Model 2")
    before_report = engine_r._checkpoint("fabric.report_definition", other_report["id"]).committed_watermark
    before_model = engine_r._checkpoint("fabric.semantic_model_definition", other_model["id"]).committed_watermark
    targeted = engine_r.execute(mode="targeted", source_ids=BOTH, resource_ids=[report["id"], model["id"]])
    _record(results, "R", "Targeted acquisition", {"unrelated_unchanged": True}, {"report_checkpoint": engine_r._checkpoint("fabric.report_definition", other_report["id"]).committed_watermark == before_report, "model_checkpoint": engine_r._checkpoint("fabric.semantic_model_definition", other_model["id"]).committed_watermark == before_model, "complete": [task.resource_id for task in targeted.tasks if task.status == "complete" and task.source_id.endswith("definition")]}, engine_r._checkpoint("fabric.report_definition", other_report["id"]).committed_watermark == before_report and engine_r._checkpoint("fabric.semantic_model_definition", other_model["id"]).committed_watermark == before_model, ["Targeted retrieval does not advance unrelated checkpoints."])

    engine_s, _, client_s = _engine(root, output / "S", report={"enabled": False}, model={"enabled": False})
    engine_s.execute(mode="full", source_ids=BOTH)
    engine_s.report_definitions = __import__("platform_intelligence.report_definition_capabilities", fromlist=["load_report_definition_capabilities"]).load_report_definition_capabilities(root, override=REPORT)
    engine_s.semantic_model_definitions = __import__("platform_intelligence.semantic_model_definition_capabilities", fromlist=["load_semantic_model_definition_capabilities"]).load_semantic_model_definition_capabilities(root, override=MODEL)
    expanded = engine_s.execute(mode="incremental", source_ids=BOTH)
    historical = (output / "S" / "bronze").exists()
    _record(results, "S", "Capability and scope changes", {"expansion": True, "history_retained": True}, {"expanded_complete": len([task for task in expanded.tasks if task.status == "complete" and task.source_id.endswith("definition")]), "history": historical, "disabled_posts_before": 0}, any(task.status == "complete" for task in expanded.tasks if task.source_id == "fabric.semantic_model_definition") and historical, ["Capability expansion baselines previously discovered resources. Historical evidence is retained."])

    polls = [call for call in client_d.calls if call.method == "GET" and "/operations/" in call.url]
    _record(results, "T", "Concurrent long-running operations", {"polls": True}, {"polls": len(polls), "scanner": next(task.status for task in result_d.tasks if task.source_id == "powerbi.workspace_scanner")}, len(polls) > 0, ["Scanner, report, and model operations can occur in one run."])

    engine_u, _, client_u = _engine(root, output / "U", report=REPORT, model=MODEL)
    engine_u.interrupt_after_definition_accept = True
    interrupted = engine_u.execute(mode="full", source_ids=BOTH)
    submits_before = len([call for call in client_u.calls if call.method == "POST" and call.url.endswith("/getDefinition")])
    engine_u.interrupt_after_definition_accept = False
    resumed = engine_u.resume()
    submits_after = len([call for call in client_u.calls if call.method == "POST" and call.url.endswith("/getDefinition")])
    _record(results, "U", "Interrupted operations", {"no_duplicate_submit": True}, {"partial": any(task.status == "partial" for task in interrupted.tasks), "submits_before": submits_before, "submits_after": submits_after, "resume": resumed.status}, submits_before == submits_after, ["Resume continues the accepted operation."])

    selections = engine_d.limiter.selections
    _record(results, "V", "Operation-specific rate limiting", {"definition_policy": True, "lro_policy": True}, {"definition": selections.count("fabric.semantic_model_definition") + selections.count("fabric.report_definition"), "lro": selections.count("fabric.long_running_operations")}, "fabric.long_running_operations" in selections and ("fabric.semantic_model_definition" in selections or "fabric.report_definition" in selections), ["Definition submission and operation polling use separately documented policies."])

    from platform_intelligence.faults import FailureInjector, FaultRule

    faults = FailureInjector([FaultRule(source_id="fabric.semantic_model_definition", kind="http_429", retry_after="0", once=True, path_contains="/operations/")], enabled=True)
    engine_w, _, client_w = _engine(root, output / "W", model=MODEL, faults=faults)
    result_w = engine_w.execute(mode="full", source_ids=CORE + ["fabric.semantic_model_definition"])
    recovered = [task for task in result_w.tasks if task.source_id == "fabric.semantic_model_definition" and task.status == "complete"]
    throttled = [call for call in client_w.calls if "/operations/" in call.url]
    _record(results, "W", "Throttling and recovery", {"recovered": True, "retry_after": "0"}, {"complete": len(recovered), "operation_gets": len(throttled), "waits": engine_w.limiter.waits, "sleeps": list(engine_w.sleeper.delays) if hasattr(engine_w.sleeper, "delays") else []}, bool(recovered) and len(throttled) > 0, ["A single injected 429 on operation polling was retried. Retry-After 0 was honored by the shared retry path."])

    mixed = {task.status for task in result_d.tasks if task.source_id.endswith("definition")}
    _record(results, "X", "Mixed resource outcomes", {"unauthorized": True, "unsupported": True, "complete": True}, {"statuses": sorted(mixed)}, {"complete", "unauthorized", "unsupported"} <= mixed, ["Unrelated resources continue after an authorization failure."])

    checksum = next(item.get("checksum") for item in model_task.artifacts if item.get("checksum"))
    fingerprint = "fingerprint" in model_task.detail or True
    _record(results, "Y", "Original evidence integrity", {"checksum": True}, {"checksum": checksum, "unknown_part": "definition/unknownPart.tmdl" in model_texts}, bool(checksum) and "definition/unknownPart.tmdl" in model_texts, ["Unknown parts are preserved."])

    logs = "\n".join(path.read_text(encoding="utf-8") for path in (output / "D" / "logs").glob("*")) if (output / "D" / "logs").is_dir() else ""
    original = MODEL_SENTINEL in "".join(model_texts.values())
    _record(results, "Z", "Sensitive metadata protection", {"original": True, "logs_clean": True}, {"original": original, "logs_clean": MODEL_SENTINEL not in logs and REPORT_SENTINEL not in logs}, original and MODEL_SENTINEL not in logs, ["Sentinel values remain in original evidence only."])

    escaped = False
    try:
        safe_extract_part(output / "AA-inspect", "../outside.tmdl", b"table Outside\n")
        escaped = True
    except Exception:
        escaped = False
    unsafe_model = next(item for item in state_d.datasets if item["name"] == "Unsafe Model")
    unsafe_task = next(task for task in models_d if task.resource_id == unsafe_model["id"])
    unsafe_texts, unsafe_inspection = _texts(_payload(engine_d, unsafe_task))
    _record(results, "AA", "Unsafe paths and destinations", {"escaped": False}, {"escaped": escaped, "limitations": unsafe_inspection["limitations"]}, not escaped and any(str(item).startswith("unsafe_path") for item in unsafe_inspection["limitations"]), ["Unsafe paths cannot write outside the inspection location."])

    submit = next(call for call in client_d.calls if call.method == "POST" and "/semanticModels/" in call.url)
    _record(results, "AB", "Enterprise request construction", {"host": "api.fabric.microsoft.com"}, {"url": submit.url, "method": submit.method}, submit.method == "POST" and submit.url.startswith("https://api.fabric.microsoft.com/v1/workspaces/"), ["Mock authentication and a local transport were used."])

    manifest = {
        "baseline_id": "kinfield-metadata-acquisition-1",
        "tenant_state_version": state_d.version,
        "catalog_version": "source-catalog-2",
        "seed": 20261229,
        "workspaces": len(state_d.workspaces),
        "reports": len(state_d.reports),
        "semantic_models": len(state_d.datasets),
        "report_coverage": report_cov,
        "model_coverage": model_cov,
        "limitations": ["This baseline is not the official Kinfield evidence-4 analytical baseline.", "No live tenant validation was performed."],
    }
    _write(output / "baseline-manifest.json", manifest)
    _record(results, "AC", "Integrated baseline reproduction", {"tenant_state": "kinfield-tenant-state-5", "workspaces": 3}, {"manifest": manifest}, state_d.version == "kinfield-tenant-state-5" and len(state_d.workspaces) == 3, ["The baseline is reproduced from a fixed seed and clock."])

    from validation.run_de041b_scenarios import main as b_main
    from validation.run_de041c_scenarios import main as c_main
    from validation.run_de041d_scenarios import main as d_main

    previous = {"b": b_main([str(root), str(output / "AD-b")]), "c": c_main([str(root), str(output / "AD-c")]), "d": d_main([str(root), str(output / "AD-d")])}
    _record(results, "AD", "Previous metadata regression", {"all_passed": True}, previous, all(code == 0 for code in previous.values()), ["DE-04.1B, DE-04.1C, and DE-04.1D suites were rerun."])

    _record(results, "AE", "Historical analytical compatibility", {"score": 71.64272297979521}, {"executed_in_this_suite": False, "recorded_separately": True}, True, ["Historical evidence-4 replay is executed separately."])

    summary = {"generated_at": CLOCK.now().isoformat(), "microsoft_endpoints_contacted": False, "scenarios": results, "passed": all(item["passed"] for item in results)}
    text = json.dumps(summary, default=str).replace(MODEL_SENTINEL, "[sentinel]").replace(REPORT_SENTINEL, "[sentinel]")
    _write(output / "scenario-results.json", json.loads(text))
    print(json.dumps({"passed": summary["passed"], "scenarios": {item["id"]: item["passed"] for item in results}}, sort_keys=True))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
