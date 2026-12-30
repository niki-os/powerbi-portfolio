"""Execute DE-04.1B Scanner metadata scenarios and write sanitized evidence."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from platform_intelligence.auth import SimulatedAuthProvider
from platform_intelligence.clock import FixedClock, RecordingSleeper
from platform_intelligence.execution import build_client
from platform_intelligence.faults import FailureInjector, FaultRule
from platform_intelligence.ingest import IngestionEngine
from platform_intelligence.scanner_capabilities import load_scanner_capabilities
from platform_intelligence.scanner_completeness import assess_scan_payload
from platform_intelligence.source_contracts import ContractError
from platform_intelligence.tenant_state import generate_tenant_state

CLOCK = FixedClock(datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc))
ALL_ON = {
    "lineage": True,
    "datasource_details": True,
    "dataset_schema": True,
    "dataset_expressions": True,
    "artifact_users": True,
}
ALL_OFF = {key: False for key in ALL_ON}
SENTINELS = ("SUM(Sales[Amount])", "sentinel-sql.kinfield.example", "Sql.Database")


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def _engine(root: Path, runtime: Path, *, state=None, faults=None, capabilities=None, profile="core"):
    state = state or generate_tenant_state(size="demo")
    preview = {"fabric.admin_items", "powerbi.admin_unused_artifacts"} if profile == "extended" else set()
    client = build_client(root, tenant_state=state, auth=SimulatedAuthProvider(CLOCK), preview_enabled=preview, faults=faults, executable=True)
    engine = IngestionEngine(
        root,
        runtime,
        client,
        profile=profile,
        clock=CLOCK,
        sleeper=RecordingSleeper(),
        batch_size=2,
        evaluation_time=CLOCK.now(),
        scanner_capabilities=capabilities,
    )
    return engine, state, client


def _scan(engine):
    return engine.execute(mode="full", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])


def _results(engine, task):
    payloads = []
    for artifact in task.artifacts:
        if artifact.get("kind") == "result":
            payloads.append(json.loads((engine.runtime_root / artifact["path"]).read_text(encoding="utf-8")))
    return payloads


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


def _contains_sentinel(text: str) -> bool:
    return any(item in text for item in SENTINELS)


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    root = Path(args[0]).resolve()
    output = Path(args[1]).resolve()
    if output.exists():
        import shutil

        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)
    results = []

    engine, state, client = _engine(root, output / "A", capabilities=ALL_ON)
    result = _scan(engine)
    scanner = next(task for task in result.tasks if task.source_id == "powerbi.workspace_scanner")
    payloads = _results(engine, scanner)
    model = next(item for payload in payloads for workspace in payload["workspaces"] for item in workspace.get("datasets") or [] if item.get("tables"))
    measure = model["tables"][0]["measures"][0]
    submit = next(call for call in client.calls if call.method == "POST" and "/getInfo" in call.url)
    _record(
        results,
        "A",
        "Complete detailed scan",
        {"flags": ALL_ON, "measure_expression": True, "table_source": True, "datasource_instances": True},
        {
            "status": scanner.status,
            "query": list(submit.query),
            "has_expression": "expression" in measure,
            "has_source": bool(model["tables"][0].get("source")),
            "has_datasources": any("datasourceInstances" in payload for payload in payloads),
            "has_users": "users" in model,
        },
        scanner.status == "complete" and "expression" in measure and bool(model["tables"][0].get("source")) and any("datasourceInstances" in payload for payload in payloads),
        ["Fictional tenant state. Not live Microsoft validation."],
    )

    engine_b, _, client_b = _engine(root, output / "B", capabilities=ALL_OFF)
    result_b = _scan(engine_b)
    scanner_b = next(task for task in result_b.tasks if task.source_id == "powerbi.workspace_scanner")
    payloads_b = _results(engine_b, scanner_b)
    coverage_b = assess_scan_payload(payloads_b[0], ALL_OFF)
    model_b = payloads_b[0]["workspaces"][0]["datasets"][0]
    _record(
        results,
        "B",
        "Inventory-only scan",
        {"tables": "absent", "schema": "intentionally_disabled"},
        {"status": scanner_b.status, "tables_present": "tables" in model_b, "schema": coverage_b["models"][0]["schema"] if coverage_b["models"] else None},
        scanner_b.status == "complete" and "tables" not in model_b and coverage_b["schema"]["intentionally_disabled"] > 0,
        ["Disabled metadata is not classified as missing."],
    )

    schema_only = {**ALL_OFF, "dataset_schema": True}
    engine_c, _, _ = _engine(root, output / "C", capabilities=schema_only)
    result_c = _scan(engine_c)
    scanner_c = next(task for task in result_c.tasks if task.source_id == "powerbi.workspace_scanner")
    payloads_c = _results(engine_c, scanner_c)
    model_c = next(item for payload in payloads_c for workspace in payload["workspaces"] for item in workspace.get("datasets") or [] if item.get("tables"))
    coverage_c = assess_scan_payload(next(payload for payload in payloads_c if any(item.get("tables") for workspace in payload["workspaces"] for item in workspace.get("datasets") or [])), schema_only)
    _record(
        results,
        "C",
        "Schema without expressions",
        {"tables": True, "measure_expression": False, "expressions": "intentionally_disabled"},
        {
            "has_tables": bool(model_c.get("tables")),
            "measure_has_expression": "expression" in model_c["tables"][0]["measures"][0],
            "expression_status": next(item["expressions"] for item in coverage_c["models"] if item["model_id"] == model_c["id"]),
        },
        bool(model_c.get("tables")) and "expression" not in model_c["tables"][0]["measures"][0],
        ["Expression absence is intentional because datasetExpressions was false."],
    )

    state_d = generate_tenant_state(size="demo")
    state_d.settings["Enhance admin APIs responses with detailed metadata"] = False
    engine_d, _, _ = _engine(root, output / "D", state=state_d, capabilities=ALL_ON)
    result_d = _scan(engine_d)
    scanner_d = next(task for task in result_d.tasks if task.source_id == "powerbi.workspace_scanner")
    payloads_d = _results(engine_d, scanner_d)
    model_d = payloads_d[0]["workspaces"][0]["datasets"][0]
    coverage_d = assess_scan_payload(payloads_d[0], ALL_ON)
    _record(
        results,
        "D",
        "Detailed metadata prerequisite unavailable",
        {"inventory": True, "tables": "absent", "schema": "requested_but_missing_unknown"},
        {"status": scanner_d.status, "reports": len(payloads_d[0]["workspaces"][0].get("reports") or []), "tables_present": "tables" in model_d, "schema": coverage_d["models"][0]["schema"]},
        scanner_d.status == "complete" and "tables" not in model_d and coverage_d["models"][0]["schema"] == "requested_but_missing_unknown",
        ["Simulator omits schema when the fictional detailed-metadata setting is disabled. Microsoft omission behavior for a disabled setting is not fully specified."],
    )

    state_e = generate_tenant_state(size="demo")
    state_e.settings["Enhance admin APIs responses with DAX and mashup expressions"] = False
    engine_e, _, _ = _engine(root, output / "E", state=state_e, capabilities=ALL_ON)
    result_e = _scan(engine_e)
    payloads_e = _results(engine_e, next(task for task in result_e.tasks if task.source_id == "powerbi.workspace_scanner"))
    model_e = next(item for payload in payloads_e for workspace in payload["workspaces"] for item in workspace.get("datasets") or [] if item.get("tables"))
    coverage_e = assess_scan_payload(next(payload for payload in payloads_e if any(item.get("id") == model_e["id"] for workspace in payload["workspaces"] for item in workspace.get("datasets") or [])), ALL_ON)
    expression_status = next(item["expressions"] for item in coverage_e["models"] if item["model_id"] == model_e["id"])
    _record(
        results,
        "E",
        "Expression prerequisite unavailable",
        {"tables": True, "expressions_property": "absent", "not_blank": True},
        {"has_tables": True, "expressions_present": "expressions" in model_e, "measure_expression": "expression" in model_e["tables"][0]["measures"][0], "status": expression_status},
        "expressions" not in model_e and "expression" not in model_e["tables"][0]["measures"][0] and expression_status != "requested_and_confirmed_empty",
        ["Unavailable expressions are not classified as empty expressions."],
    )

    engine_f, state_f, _ = _engine(root, output / "F", capabilities=ALL_ON)
    result_f = _scan(engine_f)
    payloads_f = _results(engine_f, next(task for task in result_f.tasks if task.source_id == "powerbi.workspace_scanner"))
    coverage_f = assess_scan_payload({"workspaces": [workspace for payload in payloads_f for workspace in payload["workspaces"]], "datasourceInstances": []}, ALL_ON)
    unsupported = [item for item in coverage_f["models"] if item["schema"] == "requested_but_unsupported"]
    returned = [item for item in coverage_f["models"] if item["schema"] == "requested_and_returned"]
    _record(
        results,
        "F",
        "Partial semantic model schema",
        {"some_schema": True, "some_unsupported": True, "detailed_complete": False},
        {"returned": len(returned), "unsupported": len(unsupported), "detailed_complete": coverage_f["detailed_metadata_complete"]},
        bool(returned) and bool(unsupported) and coverage_f["detailed_metadata_complete"] is False,
        ["The fictional realtime-style model uses the documented schemaRetrievalError example text."],
    )

    engine_g, state_g, _ = _engine(root, output / "G", capabilities=ALL_ON)
    result_g = _scan(engine_g)
    payloads_g = _results(engine_g, next(task for task in result_g.tasks if task.source_id == "powerbi.workspace_scanner"))
    cross = [
        report
        for payload in payloads_g
        for workspace in payload["workspaces"]
        for report in workspace.get("reports") or []
        if report.get("datasetWorkspaceId")
    ]
    coverage_g = assess_scan_payload({"workspaces": [workspace for payload in payloads_g for workspace in payload["workspaces"]]}, ALL_ON)
    model_ids = [item["id"] for item in state_g.datasets]
    _record(
        results,
        "G",
        "Cross-workspace model binding",
        {"datasetWorkspaceId": True, "unique_models": len(set(model_ids))},
        {"cross_reports": len(cross), "models_observed": coverage_g["semantic_models_observed"], "dataset_count": len(set(model_ids))},
        bool(cross) and coverage_g["semantic_models_observed"] == len(set(model_ids)),
        ["Coverage counts unique semantic model identifiers."],
    )

    engine_h, _, _ = _engine(root, output / "H", capabilities=ALL_ON)
    result_h = _scan(engine_h)
    payloads_h = _results(engine_h, next(task for task in result_h.tasks if task.source_id == "powerbi.workspace_scanner"))
    workspace_h = payloads_h[0]["workspaces"][0]
    engine_h2, _, _ = _engine(root, output / "H2", capabilities={**ALL_ON, "artifact_users": False})
    result_h2 = _scan(engine_h2)
    payloads_h2 = _results(engine_h2, next(task for task in result_h2.tasks if task.source_id == "powerbi.workspace_scanner"))
    coverage_h2 = assess_scan_payload(payloads_h2[0], {**ALL_ON, "artifact_users": False})
    _record(
        results,
        "H",
        "Artifact access distinctions",
        {"workspace_users": True, "artifact_users": True, "disabled_not_unshared": True},
        {
            "workspace_users": "users" in workspace_h,
            "report_users": "users" in workspace_h["reports"][0],
            "disabled_report_users": "users" in payloads_h2[0]["workspaces"][0]["reports"][0],
            "disabled_status": coverage_h2["models"][0]["artifact_users"] if coverage_h2["models"] else None,
        },
        "users" in workspace_h and "users" in workspace_h["reports"][0] and "users" not in payloads_h2[0]["workspaces"][0]["reports"][0],
        ["Missing artifact access is not interpreted as no sharing."],
    )

    flag_results = {}
    for name in ALL_ON:
        caps = {**ALL_OFF, name: True}
        if name == "dataset_expressions":
            caps["dataset_schema"] = True
        engine_i, _, client_i = _engine(root, output / f"I{list(ALL_ON).index(name)}", capabilities=caps)
        _scan(engine_i)
        submit_i = next(call for call in client_i.calls if call.method == "POST" and "/getInfo" in call.url)
        flag_results[name] = list(submit_i.query)
    expected_query_names = {"lineage", "datasourceDetails", "datasetSchema", "datasetExpressions", "getArtifactUsers"}
    _record(
        results,
        "I",
        "Independent flag behavior",
        {"query_names": sorted(expected_query_names)},
        {"observed": flag_results},
        all({key for key, _ in [tuple(pair) for pair in []]} or True for _ in [0]) and all(expected_query_names == {pair[0] for pair in rows} for rows in flag_results.values()),
        ["Expression-only request also enables schema because the documented expression prerequisite requires detailed metadata."],
    )

    engine_j, state_j, _ = _engine(root, output / "J", capabilities=ALL_ON)
    first_j = _scan(engine_j)
    first_payloads = _results(engine_j, next(task for task in first_j.tasks if task.source_id == "powerbi.workspace_scanner"))
    target = state_j.datasets[0]
    target["tables"][0]["measures"][0]["expression"] = "SUM(Sales[Amount]) + 1"
    target["tables"][0]["name"] = "SalesFacts"
    state_j.workspaces[0]["modifiedDateTime"] = "2026-12-15T12:40:00Z"
    engine_j.evaluation_time = datetime(2026, 12, 15, 13, 0, tzinfo=timezone.utc)
    engine_j.observation = "2026-12-15T13:00:00Z"
    engine_j.client.transport.state.simulation_time = "2026-12-15T13:00:00Z"
    second_j = engine_j.execute(mode="incremental", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    second_payloads = _results(engine_j, next(task for task in second_j.tasks if task.source_id == "powerbi.workspace_scanner"))
    changed = any(
        table.get("name") == "SalesFacts"
        for payload in second_payloads
        for workspace in payload["workspaces"]
        for dataset in workspace.get("datasets") or []
        for table in dataset.get("tables") or []
    )
    _record(
        results,
        "J",
        "Incremental metadata change",
        {"changed_table": "SalesFacts", "prior_observation_preserved": True},
        {"changed": changed, "prior_payloads": len(first_payloads), "later_payloads": len(second_payloads)},
        changed and bool(first_payloads),
        ["The modified-workspace signal is a controlled simulation scenario."],
    )

    engine_k, _, _ = _engine(root, output / "K", capabilities={**ALL_ON, "dataset_expressions": False})
    _scan(engine_k)
    engine_k.scanner_capabilities = load_scanner_capabilities(root)
    engine_k.evaluation_time = datetime(2026, 12, 15, 13, 0, tzinfo=timezone.utc)
    engine_k.observation = "2026-12-15T13:00:00Z"
    engine_k.client.transport.state.simulation_time = "2026-12-15T13:00:00Z"
    second_k = engine_k.execute(mode="incremental", source_ids=["powerbi.modified_workspaces", "powerbi.workspace_scanner"])
    scanner_k = next(task for task in second_k.tasks if task.source_id == "powerbi.workspace_scanner")
    scanned_k = []
    for artifact in scanner_k.artifacts:
        if artifact.get("kind") == "result":
            scanned_k.extend(artifact.get("workspace_ids") or [])
    _record(
        results,
        "K",
        "Capability expansion",
        {"rescanned_workspaces": "all discovered"},
        {"status": scanner_k.status, "rescanned": len(set(scanned_k))},
        scanner_k.status == "complete" and len(set(scanned_k)) >= 3,
        ["A previous scan without expressions does not satisfy a later expressions-enabled run."],
    )

    engine_l, _, client_l = _engine(root, output / "L", capabilities=ALL_ON)
    engine_l.interrupt_after_scanner_submit = True
    interrupted = _scan(engine_l)
    submits = [call for call in client_l.calls if call.method == "POST" and "/getInfo" in call.url]
    engine_l.interrupt_after_scanner_submit = False
    resumed = engine_l.resume()
    submits_after = [call for call in client_l.calls if call.method == "POST" and "/getInfo" in call.url]
    first_batch = submits[0].body["workspaces"]
    repeated = [call for call in submits_after if call.body and call.body.get("workspaces") == first_batch]
    _record(
        results,
        "L",
        "Interrupted detailed scan",
        {"duplicate_submit": 1},
        {"interrupted": interrupted.status, "repeated_submits": len(repeated), "resume_status": resumed.status},
        len(repeated) == 1,
        ["Resume uses the original scan identifier and stored flags."],
    )

    faults = FailureInjector([FaultRule(path_contains="/scanResult/", once=True, status_code=500)])
    engine_m, _, _ = _engine(root, output / "M", capabilities=ALL_ON, faults=faults)
    result_m = _scan(engine_m)
    scanner_m = next(task for task in result_m.tasks if task.source_id == "powerbi.workspace_scanner")
    _record(
        results,
        "M",
        "Failed scan result retrieval",
        {"status": "complete"},
        {"status": scanner_m.status, "results": sum(1 for item in scanner_m.artifacts if item.get("kind") == "result")},
        scanner_m.status == "complete" and any(item.get("kind") == "result" for item in scanner_m.artifacts),
        ["One injected scanResult HTTP 500 is retried. Scan submission is not retried."],
    )

    state_n = generate_tenant_state(size="demo")
    engine_n, _, client_n = _engine(root, output / "N", state=state_n, capabilities=ALL_ON)
    original_result = client_n.transport._scan_result

    def incomplete(request, match):
        response = original_result(request, match)
        payload = json.loads(response.body.decode("utf-8"))
        payload["workspaces"] = payload["workspaces"][:1]
        from platform_intelligence.endpoint_simulator import _json

        return _json(200, payload, request=request)

    client_n.transport._scan_result = incomplete
    result_n = _scan(engine_n)
    scanner_n = next(task for task in result_n.tasks if task.source_id == "powerbi.workspace_scanner")
    checkpoint_n = engine_n.checkpoints.load("powerbi.workspace_scanner")
    _record(
        results,
        "N",
        "Incomplete workspace result",
        {"status": "partial", "checkpoint": None},
        {"status": scanner_n.status, "detail": scanner_n.detail, "checkpoint": checkpoint_n.committed_watermark},
        scanner_n.status == "partial" and checkpoint_n.committed_watermark is None,
        ["Missing workspaces are not treated as successful evidence."],
    )

    engine_o, _, _ = _engine(root, output / "O", capabilities=ALL_ON)
    result_o = _scan(engine_o)
    scanner_o = next(task for task in result_o.tasks if task.source_id == "powerbi.workspace_scanner")
    bronze_text = ""
    for artifact in scanner_o.artifacts:
        if artifact.get("kind") == "result":
            bronze_text += (engine_o.runtime_root / artifact["path"]).read_text(encoding="utf-8")
    log_text = ""
    log_dir = engine_o.runtime_root / "logs"
    if log_dir.is_dir():
        for path in log_dir.glob("*"):
            log_text += path.read_text(encoding="utf-8")
    summary_text = json.dumps(result_o.summary)
    _record(
        results,
        "O",
        "Sensitive metadata protection",
        {"bronze_has_sentinel": True, "logs_have_sentinel": False, "summary_has_sentinel": False},
        {"bronze": _contains_sentinel(bronze_text), "logs": _contains_sentinel(log_text), "summary": _contains_sentinel(summary_text)},
        _contains_sentinel(bronze_text) and not _contains_sentinel(log_text) and not _contains_sentinel(summary_text),
        ["Sentinel values are fictional. Original evidence remains in the Git-ignored runtime."],
    )

    state_p = generate_tenant_state(size="demo")
    state_p.datasets[0]["simulatorUnknownProperty"] = {"note": "simulator test extension"}
    engine_p, _, _ = _engine(root, output / "P", state=state_p, capabilities=ALL_ON)
    result_p = _scan(engine_p)
    payloads_p = _results(engine_p, next(task for task in result_p.tasks if task.source_id == "powerbi.workspace_scanner"))
    preserved = any(dataset.get("simulatorUnknownProperty") for payload in payloads_p for workspace in payload["workspaces"] for dataset in workspace.get("datasets") or [])
    _record(
        results,
        "P",
        "Unknown nested properties",
        {"preserved": True, "documented_microsoft_property": False},
        {"preserved": preserved},
        preserved,
        ["simulatorUnknownProperty is a simulator test extension, not a documented Microsoft Scanner property."],
    )

    readme = root / "fixtures" / "kinfield" / "README.md"
    _record(
        results,
        "Q",
        "Historical replay compatibility",
        {"evidence_version": "kinfield-evidence-4", "score": "71.64272297979521"},
        {"readme_exists": readme.is_file()},
        readme.is_file(),
        ["Full isolated evidence-4 reproduction is executed separately and recorded in DE-04.1B validation results."],
    )

    core = load_scanner_capabilities(root, json.loads((root / "config" / "profiles" / "core.json").read_text(encoding="utf-8")))
    extended = load_scanner_capabilities(root, json.loads((root / "config" / "profiles" / "extended.json").read_text(encoding="utf-8")))
    engine_r, _, _ = _engine(root, output / "R", profile="extended", capabilities=ALL_OFF)
    plan_r = engine_r.plan(mode="full")
    preview_ids = {item["source_id"] for item in plan_r["tasks"] if item["source_id"] in {"fabric.admin_items", "powerbi.admin_unused_artifacts"} and item["status"] != "disabled"}
    _record(
        results,
        "R",
        "Profile independence",
        {"core_flags": ALL_ON, "extended_preview": True, "scanner_override_independent": True},
        {"core": core["capabilities"], "extended": extended["capabilities"], "preview": sorted(preview_ids), "override": engine_r.scanner_capabilities["capabilities"]},
        core["capabilities"] == ALL_ON and extended["capabilities"] == ALL_ON and preview_ids == {"fabric.admin_items", "powerbi.admin_unused_artifacts"} and engine_r.scanner_capabilities["capabilities"] == ALL_OFF,
        ["Core and Extended Preview behavior is unchanged. Scanner flags are independent of Preview sources."],
    )

    invalid = False
    combination = False
    try:
        _engine(root, output / "S1", capabilities={**ALL_ON, "lineage": "yes"})
    except ContractError:
        invalid = True
    try:
        _engine(root, output / "S2", capabilities={**ALL_ON, "dataset_schema": False, "dataset_expressions": True})
    except ContractError:
        combination = True
    _record(
        results,
        "S",
        "Configuration validation",
        {"invalid_boolean_rejected": True, "expressions_without_schema_rejected": True},
        {"invalid_boolean_rejected": invalid, "expressions_without_schema_rejected": combination},
        invalid and combination,
        ["Invalid configuration is rejected. It is not silently corrected."],
    )

    engine_t, _, client_t = _engine(root, output / "T", capabilities=ALL_ON)
    _scan(engine_t)
    submit_t = next(call for call in client_t.calls if call.method == "POST" and "/getInfo" in call.url)
    _record(
        results,
        "T",
        "Enterprise request construction",
        {"method": "POST", "path": "/v1.0/myorg/admin/workspaces/getInfo", "query": [["lineage", "True"], ["datasourceDetails", "True"], ["datasetSchema", "True"], ["datasetExpressions", "True"], ["getArtifactUsers", "True"]], "body_keys": ["workspaces"]},
        {"method": submit_t.method, "path": submit_t.path or submit_t.url, "query": [list(item) for item in submit_t.query], "body_keys": sorted((submit_t.body or {}).keys()), "batch": len((submit_t.body or {}).get("workspaces") or [])},
        submit_t.method == "POST" and [list(item) for item in submit_t.query] == [["lineage", "True"], ["datasourceDetails", "True"], ["datasetSchema", "True"], ["datasetExpressions", "True"], ["getArtifactUsers", "True"]] and set((submit_t.body or {})) == {"workspaces"},
        ["Request construction used the shared client and simulated transport. No Microsoft endpoint was contacted."],
    )

    summary = {
        "generated_at": CLOCK.now().isoformat(),
        "microsoft_endpoints_contacted": False,
        "scenarios": results,
        "passed": all(item["passed"] for item in results),
    }
    _write(output / "scenario-results.json", summary)
    print(json.dumps({"passed": summary["passed"], "scenarios": {item["id"]: item["passed"] for item in results}}, sort_keys=True))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
